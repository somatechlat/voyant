"""Limits-gate tests (PLAN-M3-03 · TEST LAW 2).

Each limit class — spend · rate · guardrail — blocks **with a receipt** when
exceeded, at-or-below allows, and the block is proven to happen at the gate:
alarm-only alerting never enforces anything (alarm-only ≠ enforcement).
"""

from __future__ import annotations

from datetime import timedelta
from decimal import Decimal

import pytest
from django.utils import timezone as tz

from apps.agent_ops.limits_gate import (
    CODE_BUDGET_EXCEEDED,
    CODE_DENIED_EGRESS,
    CODE_DENIED_TOOL_CLASS,
    CODE_OK,
    CODE_RATE_EXCEEDED,
    CODE_STATE_UNRESOLVABLE,
    CODE_TOKENS_EXCEEDED,
    KIND_GUARDRAIL,
    KIND_RATE,
    KIND_SPEND,
    LIMITS_DENY_ACTION,
    evaluate_limits,
    extract_hosts,
    record_spend,
)
from apps.agent_ops.models import LimitPolicy, RateBucket, SpendEntry
from apps.agent_ops.tool_classes import ToolClass, classify_tool, register_tool_class
from apps.core.alerting_models import AlertRule
from apps.governance.models_receipts import Receipt

pytestmark = pytest.mark.django_db

TENANT = "tenant-limits"
AGENT = "agent-42"


def policy(**fields) -> LimitPolicy:
    fields.setdefault("tenant_id", TENANT)
    fields.setdefault("agent_id", AGENT)
    return LimitPolicy.objects.create(**fields)


def deny_receipts():
    return Receipt.objects.filter(
        tenant_id=TENANT, kind=Receipt.Kind.DENIAL, action=LIMITS_DENY_ACTION
    )


def dispatch(**kwargs):
    kwargs.setdefault("tenant_id", TENANT)
    kwargs.setdefault("agent_id", AGENT)
    kwargs.setdefault("tool_name", "voyant.sources.list")
    return evaluate_limits(**kwargs)


class TestGuardrailLimits:
    def test_denied_tool_class_blocks_with_receipt(self):
        policy(denied_tool_classes=["delete"])

        decision = dispatch(tool_name="voyant.sources.delete")
        assert decision.allowed is False
        assert decision.code == CODE_DENIED_TOOL_CLASS
        assert decision.limit_kind == KIND_GUARDRAIL
        assert decision.receipt_id  # DENIAL receipt written first
        (denial,) = deny_receipts()
        assert denial.outcome == Receipt.Outcome.DENIED
        assert denial.resource_id == "voyant.sources.delete"
        assert denial.details["observed"] == "delete"
        assert str(denial.id) == decision.receipt_id

    def test_non_denied_class_at_limit_allows(self):
        policy(denied_tool_classes=["delete"])

        decision = dispatch(tool_name="voyant.sources.list")
        assert decision.allowed is True
        assert decision.code == CODE_OK
        assert not deny_receipts().exists()

    def test_allow_list_blocks_non_listed_class(self):
        policy(allowed_tool_classes=["read"])

        denied = dispatch(tool_name="voyant.ingest")  # write class
        assert denied.allowed is False
        assert denied.code == CODE_DENIED_TOOL_CLASS
        allowed = dispatch(tool_name="voyant.sql")  # read class
        assert allowed.allowed is True

    def test_egress_host_outside_globs_blocks_with_receipt(self):
        policy(allowed_egress_hosts=["*.acme.ec"])

        decision = dispatch(
            tool_name="scrape.fetch",
            arguments={"url": "https://evil.example.com/data"},
        )
        assert decision.allowed is False
        assert decision.code == CODE_DENIED_EGRESS
        assert decision.limit_kind == KIND_GUARDRAIL
        assert decision.observed == "evil.example.com"
        (denial,) = deny_receipts()
        assert denial.details["hosts"] == ["evil.example.com"]

    def test_egress_host_matching_glob_allows(self):
        policy(allowed_egress_hosts=["*.acme.ec"])

        decision = dispatch(
            tool_name="scrape.fetch",
            arguments={"url": "https://data.acme.ec/table"},
        )
        assert decision.allowed is True
        assert extract_hosts({"url": "https://data.acme.ec/x"}) == ("data.acme.ec",)

    def test_secrets_class_is_denyable(self):
        policy(denied_tool_classes=["secrets"])

        decision = dispatch(tool_name="voyant.connect")
        assert decision.allowed is False
        assert decision.code == CODE_DENIED_TOOL_CLASS


class TestRateLimits:
    def test_calls_at_the_limit_allow_over_the_limit_blocks_with_receipt(self):
        policy(calls_per_minute=2, burst=2)

        assert dispatch().allowed is True  # call 1 of 2
        assert dispatch().allowed is True  # call 2 — lands exactly at the limit
        decision = dispatch()  # 3rd call would exceed
        assert decision.allowed is False
        assert decision.code == CODE_RATE_EXCEEDED
        assert decision.limit_kind == KIND_RATE
        assert decision.receipt_id
        (denial,) = deny_receipts()
        assert denial.details["limit"] == 2.0
        assert str(denial.id) == decision.receipt_id

    def test_rate_bucket_refills_over_time(self):
        policy(calls_per_minute=60, burst=1)
        assert dispatch().allowed is True
        assert dispatch().allowed is False

        # Real bucket state ages: one minute of refill restores one token.
        bucket = RateBucket.objects.get(tenant_id=TENANT, agent_id=AGENT)
        RateBucket.objects.filter(pk=bucket.pk).update(refilled_at=tz.now() - timedelta(seconds=60))
        assert dispatch().allowed is True

    def test_calls_per_minute_zero_denies_every_call(self):
        policy(calls_per_minute=0)

        decision = dispatch()
        assert decision.allowed is False
        assert decision.code == CODE_RATE_EXCEEDED


class TestSpendLimits:
    def test_tokens_per_day_blocks_when_exceeded_at_or_below_allows(self):
        policy(tokens_per_day=100)
        record_spend(
            TENANT, agent_id=AGENT, tokens=100, source="llm_completion", realm="realm-limits"
        )

        assert dispatch().allowed is True  # exactly at the limit
        record_spend(
            TENANT, agent_id=AGENT, tokens=1, source="llm_completion", realm="realm-limits"
        )
        decision = dispatch()
        assert decision.allowed is False
        assert decision.code == CODE_TOKENS_EXCEEDED
        assert decision.limit_kind == KIND_SPEND
        assert decision.observed == 101.0
        (denial,) = deny_receipts()
        assert denial.details["code"] == CODE_TOKENS_EXCEEDED

    def test_budget_blocks_when_exceeded_at_or_below_allows(self):
        policy(budget_usd=Decimal("10.00"), budget_period="month")
        record_spend(
            TENANT,
            agent_id=AGENT,
            cost_usd=Decimal("10.00"),
            source="llm_completion",
            realm="realm-limits",
        )

        assert dispatch().allowed is True  # exactly at the budget
        record_spend(
            TENANT,
            agent_id=AGENT,
            cost_usd=Decimal("0.50"),
            source="llm_completion",
            realm="realm-limits",
        )
        decision = dispatch()
        assert decision.allowed is False
        assert decision.code == CODE_BUDGET_EXCEEDED
        assert decision.limit_kind == KIND_SPEND
        assert decision.receipt_id

    def test_per_agent_budget_scopes_to_its_agent(self):
        """AC-24-014: per-agent budgets — an exceeded agent is blocked, others are not."""
        policy(budget_usd=Decimal("10.00"), budget_period="month")
        record_spend(
            TENANT,
            agent_id=AGENT,
            cost_usd=Decimal("11.00"),
            source="llm_completion",
            realm="realm-limits",
        )

        assert dispatch().allowed is False
        assert dispatch(agent_id="agent-99").allowed is True

    def test_purpose_scoped_budget_counts_only_its_purpose(self):
        policy(budget_usd=Decimal("5.00"), budget_period="month", purpose="reporting")
        record_spend(
            TENANT,
            agent_id=AGENT,
            purpose="reporting",
            cost_usd=Decimal("6.00"),
            source="llm_completion",
            realm="realm-limits",
        )
        record_spend(
            TENANT,
            agent_id=AGENT,
            purpose="other",
            cost_usd=Decimal("50.00"),
            source="llm_completion",
            realm="realm-limits",
        )

        decision = dispatch()
        assert decision.allowed is False
        assert decision.observed == 6.0  # the 50.00 of another purpose never counts

    def test_spend_outside_the_accrual_window_never_counts(self):
        policy(budget_usd=Decimal("10.00"), budget_period="month")
        entry = record_spend(
            TENANT,
            agent_id=AGENT,
            cost_usd=Decimal("11.00"),
            source="llm_completion",
            realm="realm-limits",
        )
        # Move the metered entry out of the window: real row, prior period.
        SpendEntry.objects.filter(pk=entry.pk).update(created_at=tz.now() - timedelta(days=45))

        assert dispatch().allowed is True


class TestGateFailClosed:
    def test_no_policy_means_no_limits(self):
        assert dispatch().allowed is True
        assert not deny_receipts().exists()

    def test_tenant_wide_row_binds_every_caller(self):
        policy(agent_id="", calls_per_minute=1, burst=1)
        assert dispatch(agent_id="any-agent").allowed is True
        assert dispatch(agent_id="any-agent").allowed is False

    def test_unresolvable_limits_state_denies_fail_closed(self, monkeypatch):
        """RFP-DM-015: a policy/usage read fault is DENY, never "no policies"."""

        def boom(*_args, **_kwargs):
            raise RuntimeError("policy store unreachable")

        monkeypatch.setattr("apps.agent_ops.limits_gate._effective_policies", boom)
        decision = dispatch()
        assert decision.allowed is False
        assert decision.code == CODE_STATE_UNRESOLVABLE
        assert "fail-closed" in decision.reason

    def test_record_spend_is_a_fact_ledger_never_an_estimate(self):
        entry = record_spend(
            TENANT,
            agent_id=AGENT,
            purpose="reporting",
            tokens=42,
            cost_usd=Decimal("0.01"),
            source="llm_completion",
            realm="realm-limits",
        )
        assert entry.tokens == 42
        assert entry.cost_usd == Decimal("0.0100")
        with pytest.raises(ValueError):
            record_spend(TENANT, agent_id=AGENT, tokens=-1, source="x", realm="realm-limits")
        with pytest.raises(ValueError):
            record_spend(
                TENANT, agent_id=AGENT, cost_usd=Decimal("-1"), source="x", realm="realm-limits"
            )


class TestAlarmIsNotEnforcement:
    def test_budget_alarm_blocks_nothing_the_gate_blocks(self):
        """TEST LAW: alarm-only ≠ enforcement — the block is the gate's alone."""
        AlertRule.objects.create(
            tenant_id=TENANT,
            name="budget alarm (alert-only)",
            condition={"metric": "llm_spend_usd", "operator": ">", "threshold": 10},
            channels=[{"type": "email", "target": "finops@example.com"}],
        )
        record_spend(
            TENANT,
            agent_id=AGENT,
            cost_usd=Decimal("11.00"),
            source="llm_completion",
            realm="realm-limits",
        )

        # Alarm-only state: over budget, yet nothing blocks (the pre-fix world).
        assert not LimitPolicy.objects.exists()
        assert dispatch().allowed is True

        # The same over-budget state with the ONE limits policy: now it blocks.
        policy(budget_usd=Decimal("10.00"), budget_period="month")
        decision = dispatch()
        assert decision.allowed is False
        assert decision.code == CODE_BUDGET_EXCEEDED
        assert decision.receipt_id


class TestToolClasses:
    def test_shipped_catalog_is_classified_explicitly(self):
        assert classify_tool("voyant.sources.delete") == ToolClass.DELETE
        assert classify_tool("voyant.jobs.cancel") == ToolClass.DESTRUCTIVE
        assert classify_tool("voyant.connect") == ToolClass.SECRETS
        assert classify_tool("voyant.sql") == ToolClass.READ
        assert classify_tool("voyant.ingest") == ToolClass.WRITE

    def test_unregistered_names_classify_conservatively_and_overrides_win(self):
        assert classify_tool("partner.do_thing") == ToolClass.WRITE
        register_tool_class("partner.do_thing", ToolClass.DESTRUCTIVE)
        assert classify_tool("partner.do_thing") == ToolClass.DESTRUCTIVE
        with pytest.raises(ValueError):
            register_tool_class("", ToolClass.READ)
