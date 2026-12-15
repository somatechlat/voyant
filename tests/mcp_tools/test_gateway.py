"""M3.b exit check for the MCP gateway (DB-backed): discovery filtering, audit
trail, lineage per call, failure surfacing and fail-closed identity/policy
paths — all against real DB rows (``AuditLog`` + ``apps.lineage`` tables).

Run through the isolated sqlite Django runner (see the session's
``mcp_gw_run_db_tests.py``): a throwaway sqlite file, never the shared DB.
Permission-matrix rows live in ``test_gateway_matrix.py``.
"""

from __future__ import annotations

import pytest
from django.db import connection

from apps.core.models import AuditLog
from apps.governance.abac import ABACPolicy
from apps.lineage.models import LineageEdge
from apps.mcp.discovery import ToolRegistry
from apps.mcp.gateway import (
    IDENTITY_AUDIT_ACTION,
    INVOKE_AUDIT_ACTION,
    POLICY_GAP_AUDIT_ACTION,
    Caller,
    CallerResolutionError,
    UnknownToolError,
    audit_unresolved_identity,
    discover_tools,
    invoke_tool,
)
from tests.mcp_tools.test_gateway_common import (
    MARKER,
    add_clearance_policy,
    add_quarantine_policy,
    build_callers,
    call_count,
    unique_tenant,
)

# Every test here builds real governance/audit/lineage rows.
pytestmark = pytest.mark.django_db


def assert_discovery_shape(entry: dict) -> None:
    assert set(entry) == {"name", "description", "inputSchema"}
    assert isinstance(entry["name"], str) and entry["name"]
    assert isinstance(entry["description"], str)
    assert isinstance(entry["inputSchema"], dict)
    assert entry["inputSchema"].get("type") == "object"


class TestDiscoveryFiltering:
    def test_unpermitted_tool_invisible_permitted_visible(self):
        tenant = unique_tenant()
        callers = build_callers(tenant)
        viewer_tools = discover_tools(callers["viewer"])
        assert [entry["name"] for entry in viewer_tools] == ["gwtest.count"]
        assert "gwtest.render" not in [entry["name"] for entry in viewer_tools]

        ops_names = [entry["name"] for entry in discover_tools(callers["ops"])]
        assert ops_names == sorted(
            [
                "gwtest.echo",
                "gwtest.sum",
                "gwtest.write",
                "voyant.sources.delete",
                "voyant.sources.list",
            ]
        )

    def test_admin_discovery_includes_real_catalog_with_schemas(self):
        tenant = unique_tenant()
        callers = build_callers(tenant)
        tools = discover_tools(callers["admin"])
        assert len(tools) == len(ToolRegistry().specs())
        by_name = {entry["name"]: entry for entry in tools}
        assert "voyant.sql" in by_name
        assert "voyant.sources.list" in by_name
        for entry in tools:
            assert_discovery_shape(entry)
        assert "tenant_id" in by_name["voyant.sources.list"]["inputSchema"]["properties"]

    def test_discovery_is_deterministic(self):
        tenant = unique_tenant()
        callers = build_callers(tenant)
        assert discover_tools(callers["ops"]) == discover_tools(callers["ops"])

    def test_marking_policy_hides_tool_from_low_clearance_caller(self):
        tenant = unique_tenant()
        callers = build_callers(tenant)
        add_clearance_policy(tenant, "gwtest.classified", 2)
        analyst_names = [entry["name"] for entry in discover_tools(callers["analyst"])]
        assert "gwtest.classified" not in analyst_names
        cleared_names = [entry["name"] for entry in discover_tools(callers["analyst_cleared"])]
        assert "gwtest.classified" in cleared_names

    def test_quarantined_caller_sees_nothing_despite_wildcard(self):
        tenant = unique_tenant()
        callers = build_callers(tenant)
        add_quarantine_policy(tenant)
        assert discover_tools(callers["quarantined"]) == []


class TestAuditTrail:
    def test_denial_record_carries_actor_tool_reason_marking_context(self):
        tenant = unique_tenant()
        callers = build_callers(tenant)
        result = invoke_tool(callers["bare"], "gwtest.echo", {})
        assert result.status == "denied"
        row = AuditLog.objects.get(pk=result.audit_id)
        assert row.action == INVOKE_AUDIT_ACTION
        assert row.actor == "bare-1"
        assert row.resource_type == "tool"
        assert row.resource_id == "gwtest.echo"
        assert row.outcome == "denied"
        assert row.details["reasons"]
        assert row.details["marking_context"] == {
            "markings": [],
            "clearance_level": -1,
            "roles": [],
        }
        assert row.details["session"] == "bare-1"
        assert row.details["required_permission"] == "execute:tool:gwtest.echo"

    def test_allow_attempt_record_with_outcome(self):
        tenant = unique_tenant()
        callers = build_callers(tenant)
        result = invoke_tool(callers["admin"], "gwtest.echo", {"message": "m"})
        assert result.status == "allowed"
        row = AuditLog.objects.get(pk=result.audit_id)
        assert row.outcome == "success"
        assert row.actor == "admin-1"
        assert row.details["decision"]["decision"] == "allow"
        assert row.details["marking_context"]["markings"] == ["restricted"]

    def test_gate_decision_records_are_persisted(self):
        tenant = unique_tenant()
        callers = build_callers(tenant)
        invoke_tool(callers["admin"], "gwtest.echo", {})
        invoke_tool(callers["bare"], "gwtest.echo", {})
        decisions = AuditLog.objects.filter(
            tenant_id=tenant, action="access.decision", resource_id="gwtest.echo"
        )
        assert decisions.count() == 2
        granted = [row.details["permission_granted"] for row in decisions]
        assert sorted(granted) == [False, True]
        for row in decisions:
            assert row.resource_type == "tool"
            assert row.details["required_permission"] == "execute:tool:gwtest.echo"

    def test_failure_attempt_record(self):
        tenant = unique_tenant()
        callers = build_callers(tenant)
        result = invoke_tool(callers["admin"], "gwtest.boom", {})
        assert result.status == "error"
        row = AuditLog.objects.get(pk=result.audit_id)
        assert row.outcome == "failure"
        assert row.details["error"] == {"type": "RuntimeError", "message": "boom-detail"}

    def test_audit_rows_are_tenant_scoped(self):
        tenant_a, tenant_b = unique_tenant(), unique_tenant()
        result_a = invoke_tool(build_callers(tenant_a)["admin"], "gwtest.echo", {})
        result_b = invoke_tool(build_callers(tenant_b)["admin"], "gwtest.echo", {})
        assert AuditLog.objects.get(pk=result_a.audit_id).tenant_id == tenant_a
        assert AuditLog.objects.get(pk=result_b.audit_id).tenant_id == tenant_b
        # An attempt row is visible only under its own tenant.
        assert AuditLog.objects.filter(tenant_id=tenant_a, pk=result_a.audit_id).count() == 1
        assert AuditLog.objects.filter(tenant_id=tenant_b, pk=result_a.audit_id).count() == 0
        assert AuditLog.objects.filter(tenant_id=tenant_a, pk=result_b.audit_id).count() == 0
        for tenant, result in ((tenant_a, result_a), (tenant_b, result_b)):
            rows = AuditLog.objects.filter(
                tenant_id=tenant, actor="admin-1", action=INVOKE_AUDIT_ACTION
            )
            assert rows.count() == 1
            for row in rows:
                assert row.tenant_id == tenant
                assert row.details["tool"] == "gwtest.echo"


class TestLineage:
    def test_allowed_call_emits_exactly_one_event_with_agent_facets(self):
        tenant = unique_tenant()
        callers = build_callers(tenant)
        result = invoke_tool(callers["admin"], "gwtest.echo", {})
        assert result.status == "allowed"
        edges = LineageEdge.objects.filter(tenant_id=tenant)
        assert edges.count() == 1
        edge = edges.get()
        assert edge.source.urn == "action:mcp-tool.gwtest.echo"
        assert edge.source.node_type == "action"
        assert edge.target.urn == "app:mcp-session.admin-1"
        assert edge.target.node_type == "app"
        assert edge.edge_type == "uses"
        assert edge.origin == "apps.mcp.gateway.invoke_tool"
        assert edge.metadata["session"] == "admin-1"
        assert edge.metadata["tool"] == "gwtest.echo"
        assert edge.metadata["actor"] == "admin-1"
        assert edge.metadata["outcome"] == "success"
        assert edge.metadata["call_id"]

    def test_repeated_calls_are_idempotent_per_emitter_contract(self):
        tenant = unique_tenant()
        callers = build_callers(tenant)
        invoke_tool(callers["admin"], "gwtest.echo", {})
        invoke_tool(callers["admin"], "gwtest.echo", {})
        edges = LineageEdge.objects.filter(tenant_id=tenant)
        assert edges.count() == 1
        edge = edges.get()
        edge.refresh_from_db()
        assert edge.emission_count == 2

    def test_failed_handler_emits_failure_marked_event(self):
        tenant = unique_tenant()
        callers = build_callers(tenant)
        result = invoke_tool(callers["admin"], "gwtest.boom", {})
        assert result.status == "error"
        edges = LineageEdge.objects.filter(tenant_id=tenant)
        assert edges.count() == 1
        edge = edges.get()
        assert edge.metadata["tool"] == "gwtest.boom"
        assert edge.metadata["outcome"] == "failed"

    def test_denied_call_emits_no_event(self):
        tenant = unique_tenant()
        callers = build_callers(tenant)
        result = invoke_tool(callers["bare"], "gwtest.echo", {})
        assert result.status == "denied"
        assert LineageEdge.objects.filter(tenant_id=tenant).count() == 0

    def test_lineage_is_tenant_scoped(self):
        tenant_a, tenant_b = unique_tenant(), unique_tenant()
        invoke_tool(build_callers(tenant_a)["admin"], "gwtest.sum", {})
        invoke_tool(build_callers(tenant_b)["admin"], "gwtest.sum", {})
        for tenant in (tenant_a, tenant_b):
            edge = LineageEdge.objects.get(tenant_id=tenant)
            assert edge.source.tenant_id == tenant
            assert edge.target.tenant_id == tenant


class TestFailureSurfacing:
    def test_handler_exception_surfaces_structured_error_and_audit(self):
        tenant = unique_tenant()
        callers = build_callers(tenant)
        result = invoke_tool(callers["admin"], "gwtest.boom", {})
        assert result.status == "error"
        assert result.error_type == "RuntimeError"
        assert result.error_message == "boom-detail"
        assert result.result is None
        assert MARKER not in str(result.as_dict())
        assert "tool execution failed" in result.reasons[0]
        assert AuditLog.objects.get(pk=result.audit_id).outcome == "failure"

    def test_argument_validation_failure_surfaces_structured_error(self):
        tenant = unique_tenant()
        callers = build_callers(tenant)
        result = invoke_tool(callers["admin"], "gwtest.strict", {})
        assert result.status == "error"
        assert result.error_type == "ValidationError"
        assert "argument validation failed" in result.error_message
        row = AuditLog.objects.get(pk=result.audit_id)
        assert row.outcome == "failure"
        assert row.details["error"]["type"] == "ValidationError"


class TestIdentityAndTenantFailClosed:
    def test_unresolved_caller_is_denied_on_every_surface(self):
        for call in (
            lambda: invoke_tool(None, "gwtest.echo", {}),
            lambda: discover_tools(None),
        ):
            try:
                call()
            except CallerResolutionError:
                pass
            else:
                raise AssertionError("unresolvable caller must be denied")

    def test_unresolved_identity_attempt_is_audited(self):
        row = audit_unresolved_identity("no authenticated identity (test)")
        fresh = AuditLog.objects.get(pk=row.pk)
        assert fresh.action == IDENTITY_AUDIT_ACTION
        assert fresh.actor == "unresolved"
        assert fresh.outcome == "denied"
        assert fresh.details["reason"] == "no authenticated identity (test)"

    def test_cross_tenant_arguments_denied_before_execution(self):
        tenant = unique_tenant()
        callers = build_callers(tenant)
        before = call_count("gwtest.echo")
        result = invoke_tool(callers["admin"], "gwtest.echo", {"tenant_id": "other-tenant"})
        assert result.status == "denied"
        assert result.result is None
        assert "cross-tenant" in result.reasons[0]
        assert call_count("gwtest.echo") == before
        row = AuditLog.objects.get(pk=result.audit_id)
        assert row.outcome == "denied"
        assert "cross-tenant" in row.details["reasons"][0]

    def test_caller_tenant_is_injected_into_handlers(self):
        tenant = unique_tenant()
        callers = build_callers(tenant)
        result = invoke_tool(callers["admin"], "gwtest.echo", {})
        assert result.status == "allowed"
        assert result.result["tenant_id"] == tenant


class TestUnknownTool:
    def test_unknown_tool_raises_clear_error_and_is_audited(self):
        tenant = unique_tenant()
        callers = build_callers(tenant)
        try:
            invoke_tool(callers["admin"], "no.such.tool", {})
        except UnknownToolError as exc:
            assert "unknown MCP tool 'no.such.tool'" in str(exc)
        else:
            raise AssertionError("unknown tool must raise a clear typed error")
        row = (
            AuditLog.objects.filter(
                tenant_id=tenant, action=INVOKE_AUDIT_ACTION, resource_id="no.such.tool"
            )
            .order_by("-created_at")
            .first()
        )
        assert row is not None
        assert row.outcome == "failure"
        assert row.details["error"]["type"] == "UnknownToolError"
        assert LineageEdge.objects.filter(tenant_id=tenant).count() == 0


class TestPolicyStoreOutage:
    """A policy store that cannot be read must not masquerade as 'no policies'.

    The outage is real: the governance policy table is dropped and restored.
    """

    @staticmethod
    def _with_abac_table_down(action):
        with connection.schema_editor() as editor:
            editor.delete_model(ABACPolicy)
        try:
            return action()
        finally:
            with connection.schema_editor() as editor:
                editor.create_model(ABACPolicy)

    def test_discovery_fails_closed_and_audits_policy_gaps(self):
        tenant = unique_tenant()
        callers = build_callers(tenant)
        tools = self._with_abac_table_down(lambda: discover_tools(callers["admin"]))
        assert tools == [], "unresolvable policy must make every tool invisible"
        gaps = AuditLog.objects.filter(tenant_id=tenant, action=POLICY_GAP_AUDIT_ACTION)
        assert gaps.count() == len(ToolRegistry().specs())
        for row in gaps:
            assert row.outcome == "denied"
            assert "unresolvable" in row.details["reasons"][0]
            assert row.details["marking_context"] == callers["admin"].marking_context()
        assert "gwtest.echo" in {row.resource_id for row in gaps}

    def test_invocation_fails_closed_during_outage(self):
        tenant = unique_tenant()
        callers = build_callers(tenant)
        before = call_count("gwtest.echo")
        result = self._with_abac_table_down(
            lambda: invoke_tool(callers["admin"], "gwtest.echo", {})
        )
        assert result.status == "denied"
        assert result.error_type == "PolicyStoreError"
        assert result.result is None
        assert call_count("gwtest.echo") == before
        row = (
            AuditLog.objects.filter(
                tenant_id=tenant, action=POLICY_GAP_AUDIT_ACTION, resource_id="gwtest.echo"
            )
            .order_by("-created_at")
            .first()
        )
        assert row is not None
        assert row.outcome == "denied"


class TestCallerConstructionInGateway:
    def test_caller_rejects_unauditable_identity(self):
        for kwargs in ({"tenant_id": "", "subject": "u"}, {"tenant_id": "t", "subject": ""}):
            try:
                Caller(**kwargs)
            except ValueError:
                pass
            else:
                raise AssertionError(f"Caller{kwargs} must be rejected")
