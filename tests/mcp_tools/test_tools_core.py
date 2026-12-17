"""
Unit tests for apps.mcp.tools_core — Core MCP operational tools.

Tests the _tenant helper function and verifies tool function signatures.
Most tool functions require external services (Temporal, Trino, Milvus)
so we focus on the pure-logic helpers and schema validation.
"""

import inspect

import pytest

# =========================================================================
# _tenant helper — fail-closed tenant law (no shared default namespace)
# =========================================================================


class TestTenantHelper:
    def test_returns_provided_tenant(self):
        from apps.mcp.tools_core import _tenant

        result = _tenant("custom-tenant")
        assert result == "custom-tenant"

    def test_returns_provided_when_nonempty(self):
        from apps.mcp.tools_core import _tenant

        result = _tenant("explicit-id")
        assert result == "explicit-id"

    def test_refuses_missing_tenant(self):
        """A missing tenant is refused — never silently defaulted (the
        fresh-tenant fail-closed law: data planes 400, this resolver raises)."""
        from apps.mcp.tools_core import TenantRequiredError, _tenant

        with pytest.raises(TenantRequiredError) as exc_info:
            _tenant(None)
        message = str(exc_info.value)
        assert "X-Tenant-ID" in message
        assert "tenant" in message

    def test_refuses_blank_tenant(self):
        from apps.mcp.tools_core import TenantRequiredError, _tenant

        for blank in ("", "   ", "\t"):
            with pytest.raises(TenantRequiredError):
                _tenant(blank)

    def test_no_silent_default_tenant_fallback(self):
        """The banned fallback namespace is gone: a missing tenant never
        resolves to settings.default_tenant_id."""
        from apps.core.config import get_settings
        from apps.mcp.tools_core import TenantRequiredError, _tenant

        default_tenant = get_settings().default_tenant_id
        with pytest.raises(TenantRequiredError):
            resolved = _tenant(None)
            raise AssertionError(
                f"missing tenant silently resolved to {resolved!r} "
                f"(default tenant is {default_tenant!r})"
            )


# =========================================================================
# Tool function signatures
# =========================================================================


class TestToolSignatures:
    """Verify that tool functions have the expected parameter signatures."""

    def test_tool_discover_signature(self):
        from apps.mcp.tools_core import tool_discover

        sig = inspect.signature(tool_discover)
        assert "hint" in sig.parameters

    def test_tool_connect_signature(self):
        from apps.mcp.tools_core import tool_connect

        sig = inspect.signature(tool_connect)
        params = set(sig.parameters.keys())
        assert "name" in params
        assert "source_type" in params
        assert "connection_config" in params
        assert "credentials" in params
        assert "tenant_id" in params

    def test_tool_ingest_signature(self):
        from apps.mcp.tools_core import tool_ingest

        sig = inspect.signature(tool_ingest)
        assert "source_id" in sig.parameters
        assert "mode" in sig.parameters
        assert sig.parameters["mode"].default == "full"

    def test_tool_profile_signature(self):
        from apps.mcp.tools_core import tool_profile

        sig = inspect.signature(tool_profile)
        assert sig.parameters["sample_size"].default == 10000

    def test_tool_sql_signature(self):
        from apps.mcp.tools_core import tool_sql

        sig = inspect.signature(tool_sql)
        assert sig.parameters["limit"].default == 1000

    def test_tool_search_signature(self):
        from apps.mcp.tools_core import tool_search

        sig = inspect.signature(tool_search)
        assert sig.parameters["limit"].default == 5

    def test_tool_status_signature(self):
        from apps.mcp.tools_core import tool_status

        sig = inspect.signature(tool_status)
        assert "job_id" in sig.parameters

    def test_tool_artifact_signature(self):
        from apps.mcp.tools_core import tool_artifact

        sig = inspect.signature(tool_artifact)
        assert "artifact_id" in sig.parameters
