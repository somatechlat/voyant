"""Shared real fixtures for the MCP gateway test modules (no tests in here).

Registers a set of deterministic, instrumented tools into the **real** MCP
registry (``django_mcp.mcp_app`` — the same ``@mcp_app.tool`` path the catalog
uses) so permission-matrix tests can prove execution *and* non-execution, and
provides the caller/policy factories used by ``test_gateway.py`` and
``test_gateway_matrix.py``.  The handlers are ordinary tool functions: the
``CALL_LOG`` instrumentation records real executions (no code under test is
mocked).  Each handler returns a ``SENSITIVE-PAYLOAD-`` marker so denied
responses can be asserted to carry zero handler output.

No ``from __future__ import annotations`` here: FastMCP's ``Tool.from_function``
introspects real annotation objects at registration time (stringified
annotations break ``issubclass`` checks).
"""

from typing import Any
from uuid import uuid4

from django_mcp import mcp_app

from apps.governance.abac import ABACPolicy
from apps.mcp.gateway import Caller

MARKER = "SENSITIVE-PAYLOAD-"

#: Real execution log: (tool_name, {"tenant_id": ..., ...}).
CALL_LOG: list[tuple[str, dict[str, Any]]] = []


def call_count(tool_name: str) -> int:
    return sum(1 for entry in CALL_LOG if entry[0] == tool_name)


def record(tool_name: str, **fields: Any) -> dict[str, Any]:
    payload = {"marker": MARKER + tool_name, **fields}
    CALL_LOG.append((tool_name, dict(fields)))
    return payload


# ---------------------------------------------------------------------------
# Instrumented real tools (registered in the production registry for the tests)
# ---------------------------------------------------------------------------


@mcp_app.tool(name="gwtest.echo")
def gwtest_echo(message: str = "ping", tenant_id=None):
    """Echo a message; returns a tagged payload (gateway permission tests)."""
    return record("gwtest.echo", message=message, tenant_id=tenant_id)


@mcp_app.tool(name="gwtest.sum")
def gwtest_sum(a: int = 1, b: int = 2, tenant_id=None):
    """Add two integers; returns a tagged payload (gateway permission tests)."""
    return record("gwtest.sum", total=a + b, tenant_id=tenant_id)


@mcp_app.tool(name="gwtest.count")
def gwtest_count(tenant_id=None):
    """Report how many gateway test tool calls ran; tagged payload."""
    return record("gwtest.count", calls=len(CALL_LOG), tenant_id=tenant_id)


@mcp_app.tool(name="gwtest.status")
def gwtest_status(job_id: str, tenant_id=None):
    """Return a tagged status payload for a job id (gateway permission tests)."""
    return record("gwtest.status", job_id=job_id, tenant_id=tenant_id)


@mcp_app.tool(name="gwtest.render")
def gwtest_render(name: str = "kpi", params=None, tenant_id=None):
    """Return a tagged render payload (gateway permission tests)."""
    return record("gwtest.render", name=name, params=params, tenant_id=tenant_id)


@mcp_app.tool(name="gwtest.export")
def gwtest_export(fmt: str = "csv", tenant_id=None):
    """Return a tagged export payload (gateway permission tests)."""
    return record("gwtest.export", fmt=fmt, tenant_id=tenant_id)


@mcp_app.tool(name="gwtest.classified")
def gwtest_classified(tenant_id=None):
    """Return a tagged payload behind a marking-clearance policy in tests."""
    return record("gwtest.classified", tenant_id=tenant_id)


@mcp_app.tool(name="gwtest.restricted")
def gwtest_restricted(tenant_id=None):
    """Return a tagged payload used for marking-restriction policy rows."""
    return record("gwtest.restricted", tenant_id=tenant_id)


@mcp_app.tool(name="gwtest.write")
def gwtest_write(label: str = "row", tenant_id=None):
    """Return a tagged write payload (gateway permission tests)."""
    return record("gwtest.write", label=label, tenant_id=tenant_id)


@mcp_app.tool(name="gwtest.plain")
def gwtest_plain(note: str = "n"):
    """Return a tagged payload for a tool that accepts no tenant_id argument."""
    return record("gwtest.plain", note=note)


@mcp_app.tool(name="gwtest.boom")
def gwtest_boom(tenant_id=None):
    """Always raises: proves handler exceptions surface structurally."""
    record("gwtest.boom", tenant_id=tenant_id)
    raise RuntimeError("boom-detail")


@mcp_app.tool(name="gwtest.strict")
def gwtest_strict(required: str, tenant_id=None):
    """Requires its argument: proves argument validation surfaces structurally."""
    return record("gwtest.strict", required=required, tenant_id=tenant_id)


# ---------------------------------------------------------------------------
# Caller / policy factories
# ---------------------------------------------------------------------------


def unique_tenant() -> str:
    return f"t-{uuid4().hex}"


def build_callers(tenant: str) -> dict[str, Caller]:
    """The caller matrix: roles + grants + marking contexts used across tests."""
    analyst_grants = (
        "execute:tool:gwtest.count",
        "execute:tool:gwtest.render",
        "execute:tool:gwtest.classified",
        "execute:tool:voyant.quotas.tiers",
    )
    return {
        "admin": Caller(
            tenant_id=tenant,
            realm="realm-stated",
            subject="admin-1",
            roles=("voyant-admin",),
            permissions=("*",),
            markings=("restricted",),
        ),
        "ops": Caller(
            tenant_id=tenant,
            realm="realm-stated",
            subject="ops-1",
            roles=("voyant-engineer",),
            permissions=(
                "execute:tool:gwtest.echo",
                "execute:tool:gwtest.sum",
                "execute:tool:gwtest.write",
                "execute:tool:voyant.sources.list",
                "execute:tool:voyant.sources.delete",
            ),
            markings=("confidential",),
        ),
        "analyst": Caller(
            tenant_id=tenant,
            realm="realm-stated",
            subject="analyst-1",
            roles=("voyant-analyst",),
            permissions=analyst_grants,
            markings=("public",),
        ),
        "analyst_cleared": Caller(
            tenant_id=tenant,
            realm="realm-stated",
            subject="analyst-2",
            roles=("voyant-analyst",),
            permissions=analyst_grants,
            markings=("confidential",),
        ),
        "viewer": Caller(
            tenant_id=tenant,
            realm="realm-stated",
            subject="viewer-1",
            roles=("voyant-viewer",),
            permissions=("execute:tool:gwtest.count",),
            markings=("public",),
        ),
        "quarantined": Caller(
            tenant_id=tenant,
            realm="realm-stated",
            subject="quarantined-1",
            roles=("voyant-admin",),
            permissions=("*",),
            markings=("quarantined",),
        ),
        "bare": Caller(
            tenant_id=tenant,
            realm="realm-stated",
            subject="bare-1",
            roles=(),
            permissions=(),
            markings=(),
        ),
    }


def add_abac_policy(
    tenant: str,
    *,
    label: str,
    subject: dict[str, Any],
    resource: dict[str, Any],
    decision: str = "deny",
    priority: int = 100,
) -> ABACPolicy:
    """Create a real active ABAC policy row (name is globally unique)."""
    return ABACPolicy.objects.create(
        tenant_id=tenant,
        name=f"gw-{label}-{uuid4().hex[:12]}",
        status=ABACPolicy.STATUS_ACTIVE,
        subject_attributes=subject,
        resource_attributes=resource,
        environment_attributes={},
        decision=decision,
        priority=priority,
    )


def add_quarantine_policy(tenant: str) -> ABACPolicy:
    """Deny every tool to callers marked ``quarantined`` (deny-overrides)."""
    return add_abac_policy(
        tenant,
        label="quarantine",
        subject={"markings": {"contains": "quarantined"}},
        resource={"type": "tool"},
        priority=10,
    )


def add_clearance_policy(tenant: str, tool_name: str, minimum_level: int) -> ABACPolicy:
    """Deny *tool_name* to callers below the marking lattice rank *minimum_level*."""
    return add_abac_policy(
        tenant,
        label="clearance",
        subject={"clearance_level": {"lt": minimum_level}},
        resource={"type": "tool", "id": tool_name},
        priority=20,
    )
