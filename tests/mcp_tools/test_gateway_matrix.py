"""M3.b permission matrix: caller roles/markings × tools, real handlers.

Every row runs a real gateway invocation against the real AEGIS gate and the
real registered handlers (``tests/mcp_tools.test_gateway_common``): sufficient
callers are ALLOWED and the handler really executes (``CALL_LOG`` + tagged
payload), insufficient callers are DENIED with an audit record and provably
never execute (call counter unchanged, tagged payload absent from the response
— zero handler-output leakage).  Real catalog tools (``voyant.*``) are covered
too, including a destructive one whose denial must leave the row intact.
"""

from __future__ import annotations

import json

import pytest

from apps.core.models import AuditLog
from apps.discovery.models import Source
from apps.mcp.gateway import INVOKE_AUDIT_ACTION, Caller, invoke_tool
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

# (caller, tool, arguments, expected status) — expected ∈ {"allowed", "denied"}.
MATRIX: list[tuple[str, str, dict, str]] = [
    ("admin", "gwtest.echo", {}, "allowed"),
    ("admin", "gwtest.strict", {"required": "x"}, "allowed"),
    ("admin", "gwtest.restricted", {}, "allowed"),
    ("ops", "gwtest.echo", {"message": "hi"}, "allowed"),
    ("ops", "gwtest.sum", {"a": 2, "b": 3}, "allowed"),
    ("ops", "gwtest.write", {"label": "l1"}, "allowed"),
    ("ops", "gwtest.count", {}, "denied"),
    ("ops", "gwtest.render", {}, "denied"),
    ("ops", "gwtest.export", {}, "denied"),
    ("ops", "gwtest.classified", {}, "denied"),
    ("ops", "gwtest.plain", {}, "denied"),
    ("ops", "gwtest.status", {"job_id": "j1"}, "denied"),
    ("analyst", "gwtest.count", {}, "allowed"),
    ("analyst", "gwtest.render", {"name": "sla"}, "allowed"),
    ("analyst", "gwtest.echo", {}, "denied"),
    ("analyst", "gwtest.sum", {}, "denied"),
    ("analyst", "gwtest.export", {}, "denied"),
    ("analyst", "gwtest.status", {"job_id": "j1"}, "denied"),
    ("analyst", "gwtest.plain", {}, "denied"),
    ("viewer", "gwtest.count", {}, "allowed"),
    ("viewer", "gwtest.render", {}, "denied"),
    ("viewer", "gwtest.echo", {}, "denied"),
    ("viewer", "gwtest.plain", {}, "denied"),
    ("bare", "gwtest.echo", {}, "denied"),
    ("bare", "gwtest.plain", {}, "denied"),
    ("bare", "gwtest.classified", {}, "denied"),
    ("bare", "gwtest.strict", {"required": "x"}, "denied"),
    ("bare", "gwtest.restricted", {}, "denied"),
    ("quarantined", "gwtest.echo", {}, "denied"),
    ("quarantined", "gwtest.count", {}, "denied"),
    ("quarantined", "gwtest.restricted", {}, "denied"),
    ("analyst", "gwtest.classified", {}, "denied"),
    ("analyst_cleared", "gwtest.classified", {}, "allowed"),
]

#: Real catalog tools the insufficient caller must be denied on — including
#: network/DB-writing handlers whose *denial must not execute anything*.
REAL_DENIED: list[tuple[str, str, dict]] = [
    ("bare", "voyant.sql", {"sql": "SELECT 1"}),
    ("bare", "voyant.lineage", {"urn": "dataset:x"}),
    ("bare", "voyant.governance.schema", {"urn": "dataset:x"}),
    ("bare", "voyant.vector.index", {"text": "x"}),
    ("bare", "voyant.search", {"query": "x"}),
    ("bare", "voyant.kpi", {"kpis": [{"sql": "SELECT 1"}]}),
    ("bare", "voyant.connect", {"name": "n", "source_type": "postgres", "connection_config": {}}),
    ("bare", "voyant.ingest", {"source_id": "s1"}),
    ("bare", "voyant.jobs.cancel", {"job_id": "j1"}),
    ("bare", "voyant.quotas.set_tier", {"tier": "standard"}),
    ("bare", "voyant.presets.get", {"job_id": "j1"}),
    ("bare", "voyant.artifact", {"artifact_id": "a1"}),
]


def assert_matrix_row(caller: Caller, tool_name: str, arguments: dict, expected: str) -> None:
    before = call_count(tool_name)
    result = invoke_tool(caller, tool_name, arguments)
    payload = json.dumps(result.as_dict(), default=str)
    assert result.status == expected, f"{caller.subject} × {tool_name}: {result.as_dict()}"
    audit_row = (
        AuditLog.objects.filter(
            tenant_id=caller.tenant_id,
            action=INVOKE_AUDIT_ACTION,
            resource_id=tool_name,
            actor=caller.subject,
        )
        .order_by("-created_at")
        .first()
    )
    assert audit_row is not None, f"missing attempt audit for {caller.subject} × {tool_name}"
    assert audit_row.tenant_id == caller.tenant_id
    assert audit_row.details["marking_context"] == caller.marking_context()
    if expected == "allowed":
        assert MARKER in payload, f"allowed call must return handler output: {payload}"
        assert result.result is not None
        assert call_count(tool_name) == before + 1, f"{tool_name} must really have executed"
        assert audit_row.outcome == "success"
    else:
        assert MARKER not in payload, f"denied response leaked handler output: {payload}"
        assert result.result is None, "denied responses carry no tool result data"
        assert call_count(tool_name) == before, f"{tool_name} must NOT have executed"
        assert audit_row.outcome == "denied"
        assert audit_row.details["reasons"], "denial audit must record a reason"
        assert audit_row.details["required_permission"] == f"execute:tool:{tool_name}"


class TestPermissionMatrix:
    def test_matrix_shape_meets_m3b_requirements(self):
        tools = {row[1] for row in MATRIX} | {row[1] for row in REAL_DENIED}
        assert len(MATRIX) >= 20
        assert len(tools) >= 10

    def test_role_and_marking_matrix(self):
        tenant = unique_tenant()
        callers = build_callers(tenant)
        add_quarantine_policy(tenant)
        add_clearance_policy(tenant, "gwtest.classified", 2)
        for caller_key, tool_name, arguments, expected in MATRIX:
            assert_matrix_row(callers[caller_key], tool_name, arguments, expected)

    def test_real_catalog_tools_denied_without_permission(self):
        tenant = unique_tenant()
        callers = build_callers(tenant)
        for caller_key, tool_name, arguments in REAL_DENIED:
            assert_matrix_row(callers[caller_key], tool_name, arguments, "denied")

    def test_denied_delete_leaves_resource_intact(self):
        """A denied real destructive tool must not execute — the row survives."""
        tenant = unique_tenant()
        callers = build_callers(tenant)
        source = Source.objects.create(
            tenant_id=tenant,
            name="keep-me",
            source_type="postgres",
            status="active",
            connection_config={},
        )
        assert_matrix_row(
            callers["bare"], "voyant.sources.delete", {"source_id": str(source.id)}, "denied"
        )
        assert Source.objects.filter(pk=source.pk).count() == 1, "denied delete must not execute"

    def test_allowed_real_catalog_calls_execute_handlers(self):
        tenant = unique_tenant()
        callers = build_callers(tenant)
        listed = invoke_tool(callers["ops"], "voyant.sources.list", {})
        assert listed.status == "allowed"
        assert isinstance(listed.result, list)

        tiers = invoke_tool(callers["analyst"], "voyant.quotas.tiers", {})
        assert tiers.status == "allowed"
        assert "tier" in json.dumps(tiers.result, default=str)

        source = Source.objects.create(
            tenant_id=tenant,
            name="delete-me",
            source_type="postgres",
            status="active",
            connection_config={},
        )
        deleted = invoke_tool(
            callers["ops"], "voyant.sources.delete", {"source_id": str(source.id)}
        )
        assert deleted.status == "allowed"
        assert deleted.result == {"source_id": str(source.id), "status": "deleted"}
        assert Source.objects.filter(pk=source.pk).count() == 0

    def test_denied_responses_have_no_tool_result_keys(self):
        tenant = unique_tenant()
        callers = build_callers(tenant)
        for tool_name in ("gwtest.echo", "gwtest.export", "gwtest.render"):
            result = invoke_tool(callers["bare"], tool_name, {})
            assert result.status == "denied"
            body = result.as_dict()
            assert body["result"] is None
            assert body["error_type"] == ""
            assert body["error_message"] == ""
            assert MARKER not in json.dumps(body, default=str)
