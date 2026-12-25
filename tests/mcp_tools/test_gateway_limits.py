"""Gateway limits-enforcement tests (PLAN-M3-03 · TEST LAW 2, end-to-end).

The ONE limits gate (``apps.agent_ops.limits_gate``) is enforced at the ONE
MCP dispatch point (``apps.mcp.gateway.invoke_tool``): over-quota dispatches
are DENY'd fail-closed with a denial receipt and **zero result leakage** — the
tool handler never runs.  Alarm-only alerting paths block nothing (proven
below: alarm-only ≠ enforcement).
"""

from __future__ import annotations

from decimal import Decimal

import pytest

from apps.agent_ops.limits_gate import LIMITS_DENY_ACTION, record_spend
from apps.agent_ops.models import LimitPolicy
from apps.core.alerting_models import AlertRule
from apps.core.models import AuditLog
from apps.governance.models_receipts import Receipt
from apps.mcp.gateway import INVOKE_AUDIT_ACTION, invoke_tool
from tests.mcp_tools.test_gateway_common import MARKER, build_callers, call_count, unique_tenant

pytestmark = pytest.mark.django_db


def deny_receipts(tenant: str):
    return Receipt.objects.filter(
        tenant_id=tenant, kind=Receipt.Kind.DENIAL, action=LIMITS_DENY_ACTION
    )


class TestGatewayLimitsEnforcement:
    def test_over_rate_dispatch_denied_with_receipt_and_zero_leakage(self):
        tenant = unique_tenant()
        callers = build_callers(tenant)
        ops = callers["ops"]
        LimitPolicy.objects.create(
            tenant_id=tenant, agent_id=ops.subject, calls_per_minute=1, burst=1
        )

        # call_count is process-wide (shared handler counter): measure the delta.
        calls_before = call_count("gwtest.echo")
        first = invoke_tool(ops, "gwtest.echo", {"message": "within-limits"})
        assert first.allowed is True
        assert first.result["marker"] == MARKER + "gwtest.echo"

        second = invoke_tool(ops, "gwtest.echo", {"message": "over-quota"})
        assert second.status == "denied"
        assert second.outcome == "denied"
        assert second.result is None  # zero result leakage — the handler never ran
        assert MARKER not in str(second.as_dict())
        assert call_count("gwtest.echo") - calls_before == 1  # denied never ran
        assert second.receipt_id
        (denial,) = deny_receipts(tenant)
        assert str(denial.id) == second.receipt_id
        assert denial.resource_id == "gwtest.echo"
        assert AuditLog.objects.filter(
            id=second.audit_id,
            tenant_id=tenant,
            action=INVOKE_AUDIT_ACTION,
            outcome="denied",
        ).exists()

    def test_guardrail_denied_class_is_denied_before_execution(self):
        tenant = unique_tenant()
        callers = build_callers(tenant)
        ops = callers["ops"]
        LimitPolicy.objects.create(
            tenant_id=tenant, agent_id=ops.subject, denied_tool_classes=["delete"]
        )

        denied = invoke_tool(ops, "voyant.sources.delete", {"source_id": "src-1"})
        assert denied.status == "denied"
        assert denied.result is None
        assert MARKER not in str(denied.as_dict())
        assert denied.receipt_id
        (denial,) = deny_receipts(tenant)
        assert denial.details["limit_kind"] == "guardrail"

        allowed = invoke_tool(ops, "gwtest.echo", {"message": "read-ish"})
        assert allowed.allowed is True

    def test_over_budget_dispatch_denied_while_alarm_only_allows(self):
        """TEST LAW: alarm-only ≠ enforcement at the dispatch point too."""
        tenant = unique_tenant()
        callers = build_callers(tenant)
        ops = callers["ops"]
        AlertRule.objects.create(
            tenant_id=tenant,
            name="budget alarm (alert-only)",
            condition={"metric": "llm_spend_usd", "operator": ">", "threshold": 10},
            channels=[{"type": "email", "target": "finops@example.com"}],
        )
        record_spend(
            tenant,
            agent_id=ops.subject,
            cost_usd=Decimal("11.00"),
            source="llm_completion",
            realm="realm-test",
        )

        # Alarm-only: the alarm fires on paper and blocks nothing.
        assert invoke_tool(ops, "gwtest.echo", {"message": "alarm-only"}).allowed is True

        # The ONE limits policy turns the same over-budget state into a block.
        LimitPolicy.objects.create(
            tenant_id=tenant,
            agent_id=ops.subject,
            budget_usd=Decimal("10.00"),
            budget_period="month",
        )
        denied = invoke_tool(ops, "gwtest.echo", {"message": "over-budget"})
        assert denied.status == "denied"
        assert denied.result is None
        assert denied.receipt_id
        (denial,) = deny_receipts(tenant)
        assert denial.details["code"] == "budget_exceeded"

    def test_within_limits_dispatch_is_unchanged(self):
        tenant = unique_tenant()
        callers = build_callers(tenant)
        ops = callers["ops"]
        LimitPolicy.objects.create(
            tenant_id=tenant,
            agent_id=ops.subject,
            calls_per_minute=10,
            burst=10,
            tokens_per_day=1000,
            budget_usd=Decimal("100.00"),
            denied_tool_classes=["delete"],
        )

        result = invoke_tool(ops, "gwtest.echo", {"message": "all-green"})
        assert result.allowed is True
        assert result.result["marker"] == MARKER + "gwtest.echo"
        assert result.receipt_id == ""
        assert not deny_receipts(tenant).exists()
