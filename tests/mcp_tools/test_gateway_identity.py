"""DB-free tests for the MCP gateway identity + registry surface.

No database is touched here: caller resolution (fail-closed), the caller →
AEGIS Viewer mapping (incl. the marking lattice), the permission-string
derivation the gate applies to tool execution, and the tool-registry adapter
over the real registered catalog (``django_mcp`` ``FastMCP`` manager populated
by ``apps.core.apps.CoreConfig.ready``).  Pure gate behaviour is asserted
through the real ``decide_access`` with an empty ``PolicyBundle`` (the gate's
own pure API — no stubs).  DB-backed behaviour (discovery filtering, audit,
lineage, invocation) lives in ``test_gateway.py``.
"""

from __future__ import annotations

from types import SimpleNamespace

from apps.core.security.auth import User
from apps.governance.enforcement import (
    AccessAction,
    PolicyBundle,
    ResourceRef,
    decide_access,
)
from apps.mcp.discovery import (
    TOOL_RESOURCE_TYPE,
    ToolRegistry,
    tool_access_request,
    tool_required_permission,
)
from apps.mcp.gateway import (
    Caller,
    CallerResolutionError,
    UnknownToolError,
    invoke_tool,
    resolve_caller,
)


def make_user(**overrides) -> User:
    base = dict(
        user_id="user-1",
        email="u1@example.com",
        username="u1",
        tenant_id="tenant-a",
        realm="voyant",
        roles=["voyant-analyst"],
        permissions=["execute:tool:gwtest.echo"],
        token="jwt",
    )
    base.update(overrides)
    return User(**base)


def make_request(tenant: str | None = "tenant-a", **headers) -> SimpleNamespace:
    header_map = dict(headers)
    if tenant is not None:
        header_map["X-Tenant-ID"] = tenant
    return SimpleNamespace(headers=header_map, auth=None)


class TestCallerConstruction:
    def test_caller_maps_roles_permissions_markings(self):
        caller = Caller(
            tenant_id="tenant-a",
            subject="user-1",
            roles=("voyant-analyst",),
            permissions=("execute:tool:gwtest.echo",),
            markings=("internal", "confidential"),
        )
        assert caller.subject == "user-1"
        assert caller.marking_context() == {
            "markings": ["internal", "confidential"],
            "clearance_level": 2,
            "roles": ["voyant-analyst"],
        }

    def test_caller_rejects_empty_subject(self):
        try:
            Caller(tenant_id="tenant-a", subject="")
        except ValueError as exc:
            assert "subject" in str(exc)
        else:
            raise AssertionError("empty Caller subject must be rejected")

    def test_caller_rejects_empty_tenant(self):
        try:
            Caller(tenant_id="", subject="user-1")
        except ValueError as exc:
            assert "tenant" in str(exc)
        else:
            raise AssertionError("empty Caller tenant_id must be rejected")

    def test_session_key_defaults_to_subject(self):
        assert Caller(tenant_id="t", subject="u").session_key == "u"
        assert Caller(tenant_id="t", subject="u", session_id="sess-9").session_key == "sess-9"

    def test_clearance_level_fail_closed_for_unknown_markings(self):
        assert Caller(tenant_id="t", subject="u").clearance_level == -1
        assert Caller(tenant_id="t", subject="u", markings=("bogus",)).clearance_level == -1
        assert Caller(tenant_id="t", subject="u", markings=("restricted",)).clearance_level == 3

    def test_viewer_mapping_carries_grants_and_markings(self):
        caller = Caller(
            tenant_id="tenant-a",
            subject="user-1",
            roles=("voyant-engineer",),
            permissions=("*",),
            markings=("confidential",),
            session_id="sess-1",
        )
        viewer = caller.to_viewer()
        assert viewer.user_id == "user-1"
        assert viewer.roles == ("voyant-engineer",)
        assert viewer.permissions == ("*",)
        assert viewer.clearances == ("confidential",)
        assert viewer.attributes["tenant_id"] == "tenant-a"
        assert viewer.attributes["markings"] == ["confidential"]
        assert viewer.attributes["clearance_level"] == 2
        assert viewer.has_permission("execute:tool:anything")


class TestResolveCallerFailClosed:
    def test_resolves_authenticated_user_with_tenant_header(self):
        caller = resolve_caller(make_request(), make_user(), markings=("internal",))
        assert caller.subject == "user-1"
        assert caller.tenant_id == "tenant-a"
        assert caller.roles == ("voyant-analyst",)
        assert caller.permissions == ("execute:tool:gwtest.echo",)
        assert caller.markings == ("internal",)

    def test_rejects_missing_tenant_header(self):
        try:
            resolve_caller(make_request(tenant=None), make_user())
        except CallerResolutionError as exc:
            assert "X-Tenant-ID" in str(exc)
        else:
            raise AssertionError("missing X-Tenant-ID must deny identity resolution")

    def test_rejects_blank_tenant_header(self):
        try:
            resolve_caller(make_request(tenant="   "), make_user())
        except CallerResolutionError:
            pass
        else:
            raise AssertionError("blank X-Tenant-ID must deny identity resolution")

    def test_rejects_anonymous_auth_none(self):
        try:
            resolve_caller(make_request(), None)
        except CallerResolutionError as exc:
            assert "anonymous" in str(exc)
        else:
            raise AssertionError("anonymous auth must never resolve to a Caller")

    def test_rejects_local_mode_anonymous_sentinel(self):
        try:
            resolve_caller(make_request(), True)
        except CallerResolutionError:
            pass
        else:
            raise AssertionError("auth=True (unauthenticated sentinel) must be denied")

    def test_rejects_non_user_auth_object(self):
        try:
            resolve_caller(make_request(), SimpleNamespace(user_id="x", tenant_id="tenant-a"))
        except CallerResolutionError:
            pass
        else:
            raise AssertionError("non-User auth must not resolve to a Caller")

    def test_rejects_user_without_subject(self):
        try:
            resolve_caller(make_request(), make_user(user_id=""))
        except CallerResolutionError as exc:
            assert "subject" in str(exc)
        else:
            raise AssertionError("identity without a subject must be denied")

    def test_rejects_cross_tenant_identity(self):
        try:
            resolve_caller(make_request(tenant="tenant-b"), make_user(tenant_id="tenant-a"))
        except CallerResolutionError as exc:
            assert "cross-tenant" in str(exc)
        else:
            raise AssertionError("cross-tenant identity must be denied")

    def test_service_identity_rejected_without_request_context(self):
        try:
            resolve_caller(SimpleNamespace(headers={}), make_user())
        except CallerResolutionError:
            pass
        else:
            raise AssertionError("no headers context must be fail-closed")


class TestToolPermissionFormat:
    def test_matches_gate_derivation(self):
        """The gateway's permission string is exactly what AccessRequest derives."""
        request = tool_access_request(
            Caller(tenant_id="t", subject="u").to_viewer(), "voyant.sources.list"
        )
        assert request.permission == "execute:tool:voyant.sources.list"
        assert tool_required_permission("voyant.sources.list") == request.permission

    def test_request_models_execute_on_tool_resource(self):
        request = tool_access_request(Caller(tenant_id="t", subject="u").to_viewer(), "gwtest.echo")
        assert request.action is AccessAction.EXECUTE
        assert request.resource == ResourceRef(
            resource_type=TOOL_RESOURCE_TYPE, resource_id="gwtest.echo"
        )

    def test_default_deny_without_grant_and_allow_with_exact_permission(self):
        """Real gate semantics (pure, empty bundle): no grant → DENY."""
        viewer = Caller(tenant_id="t", subject="u").to_viewer()
        denied = decide_access(
            tool_access_request(viewer, "gwtest.echo"), PolicyBundle(), tenant_id="t"
        )
        assert denied.effect.value == "deny"
        assert not denied.allowed
        assert denied.audit.required_permission == "execute:tool:gwtest.echo"

        permitted = Caller(
            tenant_id="t", subject="u", permissions=("execute:tool:gwtest.echo",)
        ).to_viewer()
        allowed = decide_access(
            tool_access_request(permitted, "gwtest.echo"), PolicyBundle(), tenant_id="t"
        )
        assert allowed.effect.value == "allow"
        assert allowed.allowed

    def test_invoke_requires_explicit_caller(self):
        """Unresolvable identity at the library boundary → denied, no tool surface."""
        try:
            invoke_tool(None, "gwtest.echo", {"message": "x"})
        except CallerResolutionError:
            pass
        else:
            raise AssertionError("invoke_tool without a Caller must be denied")

    def test_invoke_rejects_non_mapping_arguments(self):
        caller = Caller(tenant_id="t", subject="u", realm="realm-stated", permissions=("*",))
        try:
            invoke_tool(caller, "gwtest.echo", "message=x")
        except TypeError as exc:
            assert "mapping" in str(exc)
        else:
            raise AssertionError("non-mapping arguments must be rejected")


class TestToolRegistryAdapter:
    """The adapter reads the real FastMCP registry (the catalog's home)."""

    def test_lists_registered_catalog_tools_deterministically(self):
        specs = ToolRegistry().specs()
        names = [spec.name for spec in specs]
        assert names == sorted(names)
        assert "voyant.sources.list" in names
        assert "voyant.sql" in names

    def test_tool_spec_carries_mcp_shape(self):
        spec = ToolRegistry().get("voyant.sources.list")
        assert spec is not None
        payload = spec.to_mcp_tool()
        assert set(payload) == {"name", "description", "inputSchema"}
        assert payload["name"] == "voyant.sources.list"
        assert "tenant_id" in payload["inputSchema"]["properties"]
        assert spec.required_permission == "execute:tool:voyant.sources.list"

    def test_unknown_tool_lookup_is_none(self):
        assert ToolRegistry().get("no.such.tool") is None
        assert ToolRegistry().raw("no.such.tool") is None

    def test_raw_tool_exposes_handler_and_schema(self):
        tool = ToolRegistry().raw("voyant.quotas.tiers")
        assert tool is not None
        assert callable(tool.fn)
        assert tool.parameters["type"] == "object"

    def test_unknown_tool_error_is_a_clear_lookup_error(self):
        assert issubclass(UnknownToolError, LookupError)
