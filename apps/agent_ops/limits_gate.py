"""The ONE limits gate — spend / rate / guardrail enforcement (PLAN-M3-03).

Over-quota behavior is not configurable — it is fail-closed by law
(``docs/design/screens/24-agent-ops.md`` §5): excess usage is DENY'd with a
DENIAL receipt and zero result leakage, at-or-below the limit allows.  Exactly
one gate exists per concern (RFP-CL-004), consulted at the ONE MCP dispatch
point (``apps.mcp.gateway.invoke_tool``).

Limit classes and their vocabulary (24 §5 · VOY-24-002/003/014):

* **guardrail** — allow/deny tool classes (``destructive · delete · secrets``)
  and egress host globs; a denied class or non-matching egress host is refused
  fail-closed before the tool runs (AC-24-003);
* **rate** — ``calls/min`` · ``burst`` per acting agent, metered through a
  persisted token bucket (AC-24-002);
* **spend** — ``tokens/day`` and budget USD (per tenant + purpose and
  per-agent budgets): when metered spend exceeds the limit the next dispatch
  is DENY'd — **block-usage**, never just alarmed (AC-24-014 · AC-12-013).

Unified boundary law: a usage event is refused iff ``observed + event >
limit`` — the event landing exactly at the limit is allowed.

What the OLD code did (honest pre-fix record): breaches only fired
``apps.core.alerting_engine`` notifications — ``/alerting`` rules alarm and
block nothing; ``apps.core.lib.tenant_quotas.require_quota`` enforced scraper
job quotas only.  This gate is the first dispatcher-side enforcement.

Spend metering: :func:`record_spend` is the ONE write path into the metered
agent/LLM-dimension spend ledger (O-07).  Production billing telemetry does
not exist yet (gap G8 — "never an estimate as measured"), so enforcement reads
recorded spend only; the same path consumes real token telemetry when it
lands.
"""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass
from datetime import datetime, timedelta
from decimal import Decimal
from fnmatch import fnmatchcase
from typing import Any
from urllib.parse import urlparse

from django.db import transaction
from django.db.models import Q, Sum
from django.utils import timezone as tz

from apps.agent_ops.models import LimitPolicy, RateBucket, SpendEntry
from apps.agent_ops.tool_classes import ToolClass, classify_tool
from apps.governance.models_receipts import Receipt
from apps.governance.receipts import ReceiptLedger

__all__ = [
    "LIMITS_DENY_ACTION",
    "ActorRequiredError",
    "LimitsDecision",
    "evaluate_limits",
    "extract_hosts",
    "record_spend",
    "require_actor",
]

logger = logging.getLogger(__name__)

LIMITS_DENY_ACTION = "agent_ops.limit.denied"
TOOL_RESOURCE_TYPE = "tool"

# ── Decision codes (fail-closed: only CODE_OK may dispatch) ────────────────

CODE_OK = "ok"
CODE_DENIED_TOOL_CLASS = "denied_tool_class"
CODE_DENIED_EGRESS = "denied_egress"
CODE_RATE_EXCEEDED = "rate_exceeded"
CODE_TOKENS_EXCEEDED = "tokens_exceeded"
CODE_BUDGET_EXCEEDED = "budget_exceeded"
CODE_STATE_UNRESOLVABLE = "limits_state_unresolvable"

KIND_GUARDRAIL = "guardrail"
KIND_RATE = "rate"
KIND_SPEND = "spend"

_URL_RE = re.compile(r"https?://[^\s\"'<>\\]+", re.IGNORECASE)


class ActorRequiredError(ValueError):
    """A receipt-writing sink was handed an empty actor — programming error.

    VOY-ARCH-LAW-00: a sink NEVER invents an actor.  Callers name their actor
    explicitly at the source (a genuinely system-initiated dispatch passes its
    system label explicitly, e.g. ``agent_id="system"``); an empty/missing
    actor raises here instead of being silently replaced and receipted under
    an invented identity.
    """


def require_actor(actor: str) -> str:
    """Validate the named actor of a write path (the source must state it)."""
    if not (actor or "").strip():
        raise ActorRequiredError(
            "actor is required: the caller must name its actor explicitly at "
            "the source (a sink never invents one — VOY-ARCH-LAW-00)"
        )
    return actor


@dataclass(frozen=True)
class LimitsDecision:
    """The verdict of one limits-gate evaluation.

    Denials always carry ``receipt_id`` — the DENIAL receipt is written first
    (the ``apps.approvals.decision_gate`` pattern), so a denied dispatch is
    never a silent no.
    """

    allowed: bool
    code: str
    limit_kind: str
    reason: str
    observed: Any = None
    limit: Any = None
    receipt_id: str = ""

    def as_dict(self) -> dict[str, Any]:
        return {
            "allowed": self.allowed,
            "code": self.code,
            "limit_kind": self.limit_kind,
            "reason": self.reason,
            "observed": self.observed,
            "limit": self.limit,
            "receipt_id": self.receipt_id,
        }


# ── Egress host extraction (guardrails) ────────────────────────────────────


def extract_hosts(arguments: Any) -> tuple[str, ...]:
    """Every URL host reachable from a tool call's arguments.

    Conservative by law: every URL in the arguments is treated as an egress
    target — nested dict/list values are walked, hosts are lowercased and
    deduplicated in sorted order (deterministic receipts).
    """
    hosts: set[str] = set()

    def walk(value: Any) -> None:
        if isinstance(value, str):
            for match in _URL_RE.findall(value):
                host = (urlparse(match).hostname or "").lower()
                if host:
                    hosts.add(host)
        elif isinstance(value, dict):
            for item in value.values():
                walk(item)
        elif isinstance(value, (list, tuple, set)):
            for item in value:
                walk(item)

    walk(arguments)
    return tuple(sorted(hosts))


# ── Metering (O-07: the ONE agent/LLM spend truth) ─────────────────────────


def _require_realm(realm: str, surface: str) -> str:
    """Resolve a non-empty stated realm identity — fail-closed.

    VOY-ARCH-LAW-00 §7 (no fallbacks): a realm is never invented. The caller
    states the realm of the metered fact; a blank realm cannot be attributed
    and is REFUSED with a named reason — the spend ledger drives limit
    decisions and is never stamped on an unclaimed realm.
    """
    resolved = (realm or "").strip()
    if not resolved:
        raise ValueError(
            f"{surface}: realm identity required — state the caller's realm "
            "claim; a realm is never invented and a limit decision is never "
            "made on an unclaimed realm"
        )
    return resolved


def record_spend(
    tenant_id: str,
    *,
    agent_id: str = "",
    purpose: str = "",
    tokens: int = 0,
    cost_usd: Decimal | float | int | str = 0,
    source: str,
    realm: str = "",
) -> SpendEntry:
    """Append one metered spend event to the ONE spend ledger (O-07).

    Entries are facts, never estimates (24 §1.3): ``tokens``/``cost_usd`` must
    be the metered values.  Enforcement reads this ledger at dispatch; no
    surface composes an independent spend number (AC-24-013).
    """
    realm = _require_realm(realm, "record_spend")
    if not tenant_id:
        raise ValueError("tenant_id is required to record spend")
    if not source:
        raise ValueError("source is required to record spend")
    if tokens < 0:
        raise ValueError(f"tokens must be >= 0, got {tokens}")
    cost = Decimal(str(cost_usd))
    if cost < 0:
        raise ValueError(f"cost_usd must be >= 0, got {cost}")
    return SpendEntry.objects.create(
        tenant_id=tenant_id,
        realm=realm,
        agent_id=agent_id,
        purpose=purpose,
        tokens=tokens,
        cost_usd=cost,
        source=source,
    )


# ── Policy resolution ──────────────────────────────────────────────────────


def _effective_policies(tenant_id: str, agent_id: str) -> list[LimitPolicy]:
    """Every policy row that binds this acting identity (tenant-wide + own)."""
    return list(
        LimitPolicy.objects.filter(tenant_id=tenant_id)
        .filter(Q(agent_id="") | Q(agent_id=agent_id))
        .order_by("created_at")
    )


def _period_start(now: datetime, period: str) -> datetime:
    midnight = now.replace(hour=0, minute=0, second=0, microsecond=0)
    if period == "week":
        return midnight - timedelta(days=midnight.weekday())
    if period == "month":
        return midnight.replace(day=1)
    return midnight


def _spend_usage(
    tenant_id: str,
    row: LimitPolicy,
    *,
    metric: str,
    now: datetime,
) -> float:
    """Metered usage for one policy row in its accrual window.

    ``metric="tokens"`` → tokens today (``tokens_per_day``); ``metric="cost"``
    → USD in the budget period.  A tenant-wide row sums every agent's spend;
    a per-agent row sums that agent's spend; ``purpose`` filters when set.
    """
    since = _period_start(now, "day" if metric == "tokens" else row.budget_period)
    qs = SpendEntry.objects.filter(tenant_id=tenant_id, created_at__gte=since)
    if row.agent_id:
        qs = qs.filter(agent_id=row.agent_id)
    if row.purpose:
        qs = qs.filter(purpose=row.purpose)
    if metric == "tokens":
        return float(qs.aggregate(total=Sum("tokens"))["total"] or 0)
    return float(qs.aggregate(total=Sum("cost_usd"))["total"] or 0)


# ── Rate token bucket (VOY-24-002) ─────────────────────────────────────────


def _rate_consume(
    row: LimitPolicy,
    *,
    tenant_id: str,
    agent_id: str,
    now: datetime,
) -> tuple[bool, float, float]:
    """Consume one call token from the persisted bucket (allowed?, tokens, capacity)."""
    capacity = float(row.burst or row.calls_per_minute or 0)
    refill_per_sec = float(row.calls_per_minute or 0) / 60.0
    with transaction.atomic():
        bucket, _created = RateBucket.objects.get_or_create(
            policy=row,
            agent_id=agent_id,
            tenant_id=tenant_id,
            defaults={"tokens": capacity, "refilled_at": now},
        )
        bucket = RateBucket.objects.select_for_update().get(pk=bucket.pk)
        elapsed = max((now - bucket.refilled_at).total_seconds(), 0.0)
        tokens = min(capacity, float(bucket.tokens) + elapsed * refill_per_sec)
        if tokens < 1.0:
            bucket.tokens = tokens
            bucket.refilled_at = now
            bucket.save(update_fields=["tokens", "refilled_at", "updated_at"])
            return False, tokens, capacity
        bucket.tokens = tokens - 1.0
        bucket.refilled_at = now
        bucket.save(update_fields=["tokens", "refilled_at", "updated_at"])
        return True, bucket.tokens, capacity


# ── The ONE gate ───────────────────────────────────────────────────────────


def _deny(
    *,
    tenant_id: str,
    agent_id: str,
    tool_name: str,
    code: str,
    limit_kind: str,
    message: str,
    observed: Any,
    limit: Any,
    actor_lane: str,
    request_id: str,
    extra: dict[str, Any] | None = None,
) -> LimitsDecision:
    """Write the DENIAL receipt first (never a silent no), then the decision.

    VOY-ARCH-LAW-00: the receipt's actor is the dispatch subject the CALLER
    passed — an empty ``agent_id`` raises :class:`ActorRequiredError` (the
    sink never invents ``"system"`` for an unnamed principal).
    """
    require_actor(agent_id)
    receipt_id = ""
    try:
        denial = ReceiptLedger.write(
            tenant_id,
            kind=Receipt.Kind.DENIAL,
            action=LIMITS_DENY_ACTION,
            actor=agent_id,
            actor_lane=actor_lane,
            resource_type=TOOL_RESOURCE_TYPE,
            resource_id=tool_name,
            outcome=Receipt.Outcome.DENIED,
            request_id=request_id,
            details={
                "code": code,
                "limit_kind": limit_kind,
                "message": message,
                "agent_id": agent_id,
                "tool": tool_name,
                "observed": observed,
                "limit": limit,
                **(extra or {}),
            },
        )
        receipt_id = str(denial.id)
    except Exception as exc:  # the receipt ledger itself is unreachable
        message = f"{message} (denial receipt could not be written: {type(exc).__name__})"
        logger.error("limits gate denial receipt failed: %s", exc)
    logger.warning(
        "limits gate DENY: tenant=%s agent=%s tool=%s code=%s receipt=%s",
        tenant_id,
        agent_id,
        tool_name,
        code,
        receipt_id,
    )
    return LimitsDecision(
        allowed=False,
        code=code,
        limit_kind=limit_kind,
        reason=message,
        observed=observed,
        limit=limit,
        receipt_id=receipt_id,
    )


def evaluate_limits(
    tenant_id: str,
    *,
    agent_id: str,
    tool_name: str,
    arguments: dict[str, Any] | None = None,
    actor_lane: str = Receipt.Lane.AGENT,
    request_id: str = "",
) -> LimitsDecision:
    """The ONE limits gate: guardrail → spend → rate, fail-closed.

    A tool dispatch is refused iff any configured limit is exceeded
    (``observed + event > limit``); a policy/usage state that cannot be read
    denies too (an outage is DENY, never "no policies").  Allowed dispatches
    meter one rate token per rate policy row; spend rows are read against the
    metered ledger (:func:`record_spend`).

    ``agent_id`` is the dispatch subject the CALLER resolved (the gateway's
    ``Caller.subject``) and it names the actor of every denial receipt — an
    empty one is a programming error (:class:`ActorRequiredError`), never a
    silent ``"system"`` label (VOY-ARCH-LAW-00).  It is validated before any
    state is read so the programming error is never disguised as a limits
    denial.
    """
    require_actor(agent_id)
    args = dict(arguments or {})
    try:
        rows = _effective_policies(tenant_id, agent_id)
        tool_class: ToolClass = classify_tool(tool_name)

        # 1. Guardrails — denied tool classes and egress host globs (AC-24-003).
        for row in rows:
            denied = {str(c) for c in (row.denied_tool_classes or [])}
            allowed = {str(c) for c in (row.allowed_tool_classes or [])}
            if tool_class.value in denied:
                return _deny(
                    tenant_id=tenant_id,
                    agent_id=agent_id,
                    tool_name=tool_name,
                    code=CODE_DENIED_TOOL_CLASS,
                    limit_kind=KIND_GUARDRAIL,
                    message=(
                        f"guardrail refused {tool_name!r}: tool class "
                        f"{tool_class.value!r} is denied (zero result leakage)"
                    ),
                    observed=tool_class.value,
                    limit=sorted(denied),
                    actor_lane=actor_lane,
                    request_id=request_id,
                    extra={"policy_id": str(row.id)},
                )
            if allowed and tool_class.value not in allowed:
                return _deny(
                    tenant_id=tenant_id,
                    agent_id=agent_id,
                    tool_name=tool_name,
                    code=CODE_DENIED_TOOL_CLASS,
                    limit_kind=KIND_GUARDRAIL,
                    message=(
                        f"guardrail refused {tool_name!r}: tool class "
                        f"{tool_class.value!r} is not in the allow-list "
                        "(zero result leakage)"
                    ),
                    observed=tool_class.value,
                    limit=sorted(allowed),
                    actor_lane=actor_lane,
                    request_id=request_id,
                    extra={"policy_id": str(row.id)},
                )
        hosts = extract_hosts(args)
        for row in rows:
            globs = [str(g) for g in (row.allowed_egress_hosts or [])]
            if not globs:
                continue
            for host in hosts:
                if not any(fnmatchcase(host, glob.lower()) for glob in globs):
                    return _deny(
                        tenant_id=tenant_id,
                        agent_id=agent_id,
                        tool_name=tool_name,
                        code=CODE_DENIED_EGRESS,
                        limit_kind=KIND_GUARDRAIL,
                        message=(
                            f"guardrail refused {tool_name!r}: egress host "
                            f"{host!r} matches no allowed egress glob "
                            "(zero result leakage)"
                        ),
                        observed=host,
                        limit=globs,
                        actor_lane=actor_lane,
                        request_id=request_id,
                        extra={"policy_id": str(row.id), "hosts": list(hosts)},
                    )

        # 2. Spend — metered tokens/day and budgets, block-usage (AC-24-014).
        now = tz.now()
        for row in rows:
            if row.tokens_per_day is not None:
                usage = _spend_usage(tenant_id, row, metric="tokens", now=now)
                if usage > float(row.tokens_per_day):
                    return _deny(
                        tenant_id=tenant_id,
                        agent_id=agent_id,
                        tool_name=tool_name,
                        code=CODE_TOKENS_EXCEEDED,
                        limit_kind=KIND_SPEND,
                        message=(
                            f"spend refused {tool_name!r}: metered tokens/day "
                            f"{usage:g} exceed the limit {row.tokens_per_day} "
                            "(block-usage, fail-closed)"
                        ),
                        observed=usage,
                        limit=row.tokens_per_day,
                        actor_lane=actor_lane,
                        request_id=request_id,
                        extra={"policy_id": str(row.id), "purpose": row.purpose},
                    )
            if row.budget_usd is not None:
                usage = _spend_usage(tenant_id, row, metric="cost", now=now)
                if usage > float(row.budget_usd):
                    return _deny(
                        tenant_id=tenant_id,
                        agent_id=agent_id,
                        tool_name=tool_name,
                        code=CODE_BUDGET_EXCEEDED,
                        limit_kind=KIND_SPEND,
                        message=(
                            f"spend refused {tool_name!r}: metered budget "
                            f"{usage:.2f} USD/{row.budget_period} exceed the "
                            f"limit {row.budget_usd} USD (block-usage, fail-closed)"
                        ),
                        observed=usage,
                        limit=str(row.budget_usd),
                        actor_lane=actor_lane,
                        request_id=request_id,
                        extra={"policy_id": str(row.id), "purpose": row.purpose},
                    )

        # 3. Rate — calls/min + burst token buckets (AC-24-002).  Consuming is
        #    last: a refused dispatch never burns a rate token.
        for row in rows:
            if row.calls_per_minute is None:
                continue
            consumed, tokens, capacity = _rate_consume(
                row, tenant_id=tenant_id, agent_id=agent_id, now=now
            )
            if not consumed:
                return _deny(
                    tenant_id=tenant_id,
                    agent_id=agent_id,
                    tool_name=tool_name,
                    code=CODE_RATE_EXCEEDED,
                    limit_kind=KIND_RATE,
                    message=(
                        f"rate refused {tool_name!r}: calls/min limit "
                        f"{row.calls_per_minute} (burst {capacity:g}) exceeded — "
                        "fail-closed, never degraded"
                    ),
                    observed=tokens,
                    limit=capacity,
                    actor_lane=actor_lane,
                    request_id=request_id,
                    extra={
                        "policy_id": str(row.id),
                        "calls_per_minute": row.calls_per_minute,
                        "burst": row.burst,
                    },
                )

        return LimitsDecision(
            allowed=True,
            code=CODE_OK,
            limit_kind="",
            reason="within every configured spend/rate/guardrail limit",
        )
    except ActorRequiredError:
        # A programming error (unnamed actor) is not a "limits state" — it is
        # never converted into a denial receipt under an invented identity.
        raise
    except Exception as exc:  # policy/usage state unresolvable — DENY, never allow
        return _deny(
            tenant_id=tenant_id,
            agent_id=agent_id,
            tool_name=tool_name,
            code=CODE_STATE_UNRESOLVABLE,
            limit_kind="",
            message=(
                f"limits state unresolvable — fail-closed denial: {type(exc).__name__}: {exc}"
            ),
            observed=None,
            limit=None,
            actor_lane=actor_lane,
            request_id=request_id,
        )
