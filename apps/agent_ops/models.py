"""Agent Ops models — the ONE limit policy object, spend ledger and rate buckets.

Vocabulary bound to the corpus (``docs/design/screens/24-agent-ops.md`` §5,
``12-admin-settings.md`` O-09):

* rate — per agent: ``calls/min`` · ``burst`` · ``tokens/day`` (VOY-24-002);
* spend — budget per tenant + purpose and per-agent budgets, block-usage
  over budget (VOY-24-014 · AC-12-013 · AC-12-015);
* guardrails — allow/deny tool classes (``destructive · delete · secrets``)
  and egress host globs, non-matching egress DENY'd (VOY-24-003).

``LimitPolicy`` is the ONE policy object both the agent-ops enforcement and
future policy editors consume (AC-12-015: never a divergent copy).
``SpendEntry`` is the metered agent/LLM-dimension spend truth (O-07).
"""

from __future__ import annotations

from django.db import models

from apps.core.models import TenantModel, UUIDModel


class LimitPolicy(TenantModel, UUIDModel):
    """One limits policy row for a tenant, optionally scoped to one agent.

    ``agent_id`` is the acting agent identity — for gateway traffic the caller
    subject (agent principals carry their agent id as subject); ``""`` scopes
    the row tenant-wide.  ``purpose`` scopes a budget ("per tenant + purpose",
    §5); ``""`` means any purpose.  Unset limit fields mean "no such limit"
    for that row — over-quota behavior itself is never configurable: it is
    fail-closed by law (§5).
    """

    agent_id = models.CharField(
        max_length=128,
        blank=True,
        default="",
        db_index=True,
        help_text="Acting agent identity the row scopes ('' = tenant-wide)",
    )
    purpose = models.CharField(
        max_length=64,
        blank=True,
        default="",
        help_text="Budget purpose ('' = any purpose)",
    )

    # ── Rate (VOY-24-002) ─────────────────────────────────────────────
    calls_per_minute = models.PositiveIntegerField(
        null=True, blank=True, help_text="calls/min refill rate of the token bucket"
    )
    burst = models.PositiveIntegerField(
        null=True,
        blank=True,
        help_text="Token-bucket capacity (short bursts); defaults to calls_per_minute",
    )
    tokens_per_day = models.PositiveBigIntegerField(
        null=True, blank=True, help_text="Metered LLM tokens per calendar day"
    )

    # ── Spend (VOY-24-014 · AC-12-015) ────────────────────────────────
    budget_usd = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        null=True,
        blank=True,
        help_text="Budget cap for the period — over-budget dispatch is DENY'd",
    )
    budget_period = models.CharField(
        max_length=8,
        choices=[("day", "Day"), ("week", "Week"), ("month", "Month")],
        default="month",
        help_text="Budget accrual period",
    )

    # ── Guardrails (VOY-24-003) ───────────────────────────────────────
    allowed_tool_classes = models.JSONField(
        default=list,
        blank=True,
        help_text='Allow-list of tool classes (e.g. ["read", "write"]); empty = all',
    )
    denied_tool_classes = models.JSONField(
        default=list,
        blank=True,
        help_text='Deny-list of tool classes (e.g. ["destructive", "delete", "secrets"])',
    )
    allowed_egress_hosts = models.JSONField(
        default=list,
        blank=True,
        help_text=(
            'Egress host globs (e.g. ["*.acme.ec"]); empty = all hosts, '
            "non-matching hosts are DENY'd fail-closed"
        ),
    )

    class Meta(TenantModel.Meta, UUIDModel.Meta):
        db_table = "agent_ops_limit_policy"
        constraints = [
            models.UniqueConstraint(
                fields=["tenant_id", "agent_id", "purpose"],
                name="uniq_agent_ops_policy_scope",
            ),
        ]
        indexes = [
            models.Index(fields=["tenant_id", "agent_id"], name="idx_agent_ops_policy_agent"),
        ]

    def __str__(self) -> str:
        scope = self.agent_id or "*"
        return f"LimitPolicy({self.tenant_id}:{scope}:{self.purpose or '*'})"


class SpendEntry(TenantModel, UUIDModel):
    """One metered agent/LLM spend event — the ONE agent/LLM spend truth (O-07).

    ``apps.agent_ops.limits_gate.record_spend`` is the only write path: no
    surface composes an independent spend number (AC-24-013).  Entries are
    metered facts — the enforcement decision at dispatch reads them; it never
    estimates spend that was not recorded (24 §1.3 "never an estimate as
    measured").
    """

    agent_id = models.CharField(
        max_length=128,
        blank=True,
        default="",
        db_index=True,
        help_text="Agent that spent ('' = unattributed tenant spend)",
    )
    purpose = models.CharField(max_length=64, blank=True, default="")
    tokens = models.PositiveIntegerField(default=0, help_text="Metered LLM tokens")
    cost_usd = models.DecimalField(
        max_digits=12, decimal_places=4, default=0, help_text="Metered cost in USD"
    )
    source = models.CharField(
        max_length=64,
        help_text="Metering source (e.g. 'llm_completion', 'eval_run')",
    )

    class Meta(TenantModel.Meta, UUIDModel.Meta):
        db_table = "agent_ops_spend_entry"
        indexes = [
            models.Index(
                fields=["tenant_id", "agent_id", "-created_at"],
                name="idx_agent_ops_spend_agent",
            ),
            models.Index(
                fields=["tenant_id", "purpose", "-created_at"],
                name="idx_agent_ops_spend_purpose",
            ),
        ]

    def __str__(self) -> str:
        return (
            f"SpendEntry({self.tenant_id}:{self.agent_id or '*'} "
            f"tokens={self.tokens} usd={self.cost_usd})"
        )


class RateBucket(TenantModel, UUIDModel):
    """Token bucket for one (policy row, acting identity) rate limit.

    Capacity = ``burst`` (default ``calls_per_minute``); refill =
    ``calls_per_minute`` per minute, computed from the elapsed time at each
    check.  The bucket is the rate-limit state: consuming happens only for
    allowed dispatches (VOY-24-002).
    """

    policy = models.ForeignKey(LimitPolicy, on_delete=models.CASCADE, related_name="rate_buckets")
    agent_id = models.CharField(max_length=128, db_index=True)
    tokens = models.FloatField(help_text="Tokens available at refilled_at")
    refilled_at = models.DateTimeField(help_text="Last refill accounting time (timezone-aware)")

    class Meta(TenantModel.Meta, UUIDModel.Meta):
        db_table = "agent_ops_rate_bucket"
        constraints = [
            models.UniqueConstraint(
                fields=["policy", "agent_id"], name="uniq_agent_ops_bucket_policy_agent"
            ),
        ]

    def __str__(self) -> str:
        return f"RateBucket(policy={self.policy_id} agent={self.agent_id} tokens={self.tokens})"
