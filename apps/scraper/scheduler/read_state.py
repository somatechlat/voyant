"""Read-only render state — the served half of the scheduler↔UI read contract.

The scheduler's UI contract (the timing contract in ``scheduler/__init__``,
AC-19-015 · AC-06E-007) used to be prose only: nothing served the firing
ledger, the next fire time or the enable-approval state, so a dashboard
could not render firing state honestly (architecture audit 2026-12-16,
crack C4). This module derives those values from the engine's own records
and the real cron parser. Read-only — nothing here writes — and never a
guessed or placeholder value:

*   :func:`next_fire_utc` — the next cron slot as computed by
    ``CronExpression.next_after`` — ONLY while the enable is in effect
    (AC-19-015: "next-fire renders ``—`` until the tick applies the enable;
    no firing claim without a human decision"), ``None`` otherwise and
    ``None`` when the config has no computable future slot.
*   :func:`enable_approval_state` — the state of the ONE enable-approval
    linkage (the ``request_enable``/``apply_enable`` chain):
    ``none`` | ``pending`` | ``approved`` | ``rejected``. Fail-closed:
    ``approved`` is claimed ONLY for a live, applied, human-decided grant —
    decided by the firing gate :func:`service.is_enable_granted` itself, so
    the rendered state and the runner's verdict can never disagree.
*   :func:`firing_row` — one ``ScheduleFiring`` ledger row exactly as the
    API serves it.

Secrets/credentials are never derived or serialized here (redaction law).
"""

from __future__ import annotations

from datetime import datetime

from django.utils import timezone as tz

from apps.approvals.models import ApprovalRequest

from .cron import CronExpression, CronExpressionError, InvalidTimezoneError
from .service import SCHEDULE_RESOURCE_TYPE, find_enable_grant, is_enable_granted

__all__ = [
    "ENABLE_APPROVAL_STATES",
    "enable_approval_state",
    "firing_row",
    "next_fire_utc",
]

#: The frozen ``enable_approval`` enum — the FE renders exactly these.
ENABLE_APPROVAL_STATES = ("none", "pending", "approved", "rejected")


def next_fire_utc(schedule, now: datetime | None = None) -> str | None:
    """The next fire time of ``schedule`` — computed, never guessed.

    Returns the ISO-8601 UTC instant of the first cron slot strictly after
    ``now`` (default: wall clock) per ``CronExpression.next_after`` — the
    SAME parser and DST policy the runner fires with (a skipped wall time
    never fires; a repeated one fires once, at its first occurrence).

    ``None`` when no next fire can be honestly promised:

    *   the enable is not in effect — the schedule is disabled, or its
        enable grant is absent/invalid/not human-decided (AC-19-015:
        next-fire stays ``—`` until the tick applies the enable; legacy
        ``enabled`` rows and DB-surgery enables never fire — the firing
        gate answers False and the runner denies the slot);
    *   the cron config is invalid or has no slot within the search
        horizon — the slot is uncomputable, so no value is invented.
    """
    if not is_enable_granted(schedule):
        return None
    try:
        expr = CronExpression.parse(schedule.cron_expr, schedule.timezone)
        slot = expr.next_after(now or tz.now())
    except (CronExpressionError, InvalidTimezoneError):
        return None
    return slot.isoformat()


def enable_approval_state(schedule) -> str:
    """The state of the schedule's ONE enable-approval linkage.

    One of :data:`ENABLE_APPROVAL_STATES`, derived from the
    ``request_enable``/``apply_enable`` chain and its approval items:

    *   ``approved`` — the grant is approved, human-decided AND applied (the
        schedule is enabled and the firing gate passes). Claimed only here,
        and only via :func:`service.is_enable_granted` (the runner's own
        verdict) — never approved without the approved grant.
    *   ``pending`` — an enable is requested but not yet in effect: either a
        pending approval item, or an approved human-decided grant the
        runner tick has not applied yet. The timing contract renders this
        window ``pending-approval`` (the schedule is still ``disabled`` and
        next-fire stays ``—`` until the tick applies the enable).
    *   ``rejected`` — no enable is in flight or in effect and the most
        recent decided enable item was rejected.
    *   ``none`` — nothing open and nothing live: never requested, a paused
        schedule whose consumed grant can never re-grant (re-enabling opens
        a NEW item, VOY-19-013), an item only a rule auto-approved
        (auto-approve/self decisions never enable — fail-closed), or any
        unverifiable linkage. Unverifiable is never ``approved``.
    """
    if is_enable_granted(schedule):
        return "approved"
    items = list(_enable_items(schedule))
    if any(i.status == ApprovalRequest.Status.PENDING for i in items):
        return "pending"
    # A decided, human-approved grant not yet applied lands at the next
    # runner tick — until then the enable is requested but not in effect.
    grant = find_enable_grant(
        str(schedule.tenant_id),
        str(schedule.id),
        exclude_request_id=schedule.enable_approval_id,
    )
    if grant is not None:
        return "pending"
    decided = [i for i in items if i.status != ApprovalRequest.Status.PENDING]
    if decided:
        newest = max(decided, key=lambda i: i.created_at)
        if newest.status == ApprovalRequest.Status.REJECTED:
            return "rejected"
    return "none"


def firing_row(firing) -> dict:
    """One ``ScheduleFiring`` ledger row exactly as the API serves it.

    ``slot_utc`` is the claimed cron slot (UTC); ``fired_at`` is the ledger
    row's terminal-transition timestamp — the moment the outcome
    (executed/denied/failed) was recorded. A slot still claimed-but-
    unexecuted (``pending``) has NO fire time: ``None`` — never the slot,
    never guessed. ``run_id`` is the per-firing ``ScrapeRun`` PK (identity
    law: ``job_id`` is the stored ``ScrapeJob`` PK and travels separately);
    it is ``None`` until a run record exists.
    """
    from apps.scraper.models import ScheduleFiring

    terminal = firing.status != ScheduleFiring.Status.PENDING
    return {
        "slot_utc": firing.due_at.isoformat(),
        "status": firing.status,
        "fired_at": firing.updated_at.isoformat() if terminal else None,
        "run_id": firing.run_id or None,
        "job_id": str(firing.schedule.task.job_id),
    }


def _enable_items(schedule):
    """Every enable-approval item of this schedule (the chain's full history).

    Mirrors :func:`service.find_enable_grant`'s lookup filter exactly — same
    queue, same resource keys — so the rendered state and the grant search
    can never look at different item sets.
    """
    return ApprovalRequest.objects.filter(
        tenant_id=schedule.tenant_id,
        request_type=ApprovalRequest.RequestType.ACTION_EXECUTION,
        resource_type=SCHEDULE_RESOURCE_TYPE,
        resource_id=str(schedule.id),
    ).order_by("-created_at")
