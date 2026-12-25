"""
Unit tests for apps.core.middleware — ContextVar accessors, middleware
request/response flow, API version extraction, and version info.

Real ContextVar state and middleware instantiation. No mocks.
"""

import uuid

import pytest
from ninja.errors import HttpError

from apps.core.middleware import (
    CURRENT_VERSION,
    DEFAULT_VERSION,
    SUPPORTED_VERSIONS,
    VERSION_PATTERN,
    APIVersionMiddleware,
    RBACMiddleware,
    RequestIdMiddleware,
    SomaContextMiddleware,
    TenantMiddleware,
    api_version_var,
    authorization_var,
    current_user_var,
    get_api_version,
    get_authorization,
    get_current_user,
    get_request_id,
    get_soma_session_id,
    get_soma_user_id,
    get_tenant_id,
    get_traceparent,
    get_version_info,
    request_id_var,
    soma_session_id_var,
    soma_user_id_var,
    tenant_id_var,
    traceparent_var,
)

# ── Helpers ───────────────────────────────────────────────────────────────────


class FakeRequest:
    """Minimal request object for middleware testing."""

    def __init__(self, path="/api/v1/test", headers=None, method="GET"):
        self.path = path
        self.headers = headers or {}
        # The real request contract (Django HttpRequest): method + path are
        # always present — RBACMiddleware's route-auth registry check reads
        # both (apps/core/security/route_auth.py).
        self.method = method

    @property
    def META(self):  # noqa: N802
        return {}


class FakeResponse:
    """Minimal response object for middleware testing."""

    def __init__(self):
        self.headers = {}
        self.status_code = 200

    def __setitem__(self, key, value):
        self.headers[key] = value

    def __getitem__(self, key):
        return self.headers[key]


def _user(tenant: str):
    """A validated principal as RBACMiddleware leaves it in context."""
    from apps.core.security.auth import User

    return User(
        user_id="u-1",
        email="u@example.com",
        username="u",
        tenant_id=tenant,
        realm="voyant",
        roles=[],
        permissions=[],
        token="real-jwt",
    )


def _make_middleware(middleware_class, path="/api/v1/test", headers=None):
    """Create a middleware instance with a simple get_response."""
    response = FakeResponse()

    def get_response(request):
        return response

    mw = middleware_class(get_response)
    return mw, response


# ── Constants ─────────────────────────────────────────────────────────────────


class TestConstants:
    def test_supported_versions(self):
        assert SUPPORTED_VERSIONS == ["v1"]

    def test_default_version(self):
        assert DEFAULT_VERSION == "v1"

    def test_current_version(self):
        assert CURRENT_VERSION == "v1"

    def test_version_pattern(self):
        assert VERSION_PATTERN.pattern == r"application/vnd\.voyant\.v(\d+)\+json"


# ── ContextVar Accessors ─────────────────────────────────────────────────────


class TestContextVarAccessors:
    def test_get_request_id_default(self):
        request_id_var.set("")
        assert get_request_id() == ""

    def test_get_request_id_set(self):
        request_id_var.set("req-123")
        assert get_request_id() == "req-123"
        request_id_var.set("")

    def test_get_tenant_id_default(self):
        # Honest unscoped empty — the context var's default is never a shared
        # "default" tenant (VOY-ARCH-LAW-00).
        tenant_id_var.set("")
        assert get_tenant_id() == ""

    def test_get_tenant_id_set(self):
        tenant_id_var.set("tenant-abc")
        assert get_tenant_id() == "tenant-abc"
        tenant_id_var.set("")

    def test_get_tenant_id_with_request(self):
        """With a request, the tenant binds to the principal's claim.

        The ``X-Tenant-ID`` header is accepted only when it agrees with the
        authenticated principal (VOY-ARCH-LAW-00 — header trust without a
        principal is refused, never granted).
        """
        current_user_var.set(_user("from-request"))
        req = FakeRequest(headers={"X-Tenant-ID": "from-request"})
        assert get_tenant_id(request=req) == "from-request"
        current_user_var.set(None)
        tenant_id_var.set("")

    def test_get_tenant_id_request_bare_header_is_refused(self):
        """The former header-trust fallback FAILS: named 403, no binding."""
        req = FakeRequest(headers={"X-Tenant-ID": "from-request"})
        tenant_id_var.set("from-context")
        with pytest.raises(HttpError) as exc:
            get_tenant_id(request=req)
        assert exc.value.status_code == 403
        tenant_id_var.set("")

    def test_get_tenant_id_request_no_header(self):
        """With a request and no identity at all, fail-closed: named 400.

        The former fallback to the stale context binding is gone
        (VOY-ARCH-LAW-00) — an unscoped request is refused, never re-scoped
        to a leftover thread binding. Background calls (``request=None``)
        still read the context var (``test_get_tenant_id_set``).
        """
        req = FakeRequest(headers={})
        tenant_id_var.set("from-context")
        with pytest.raises(HttpError) as exc:
            get_tenant_id(request=req)
        assert exc.value.status_code == 400
        assert "Tenant identity required" in exc.value.message
        tenant_id_var.set("")

    def test_get_api_version_default(self):
        api_version_var.set("v1")
        assert get_api_version() == "v1"

    def test_get_soma_session_id_default(self):
        soma_session_id_var.set("")
        assert get_soma_session_id() == ""

    def test_get_soma_session_id_set(self):
        soma_session_id_var.set("sess-abc")
        assert get_soma_session_id() == "sess-abc"
        soma_session_id_var.set("")

    def test_get_soma_user_id_default(self):
        soma_user_id_var.set("")
        assert get_soma_user_id() == ""

    def test_get_soma_user_id_set(self):
        soma_user_id_var.set("user-123")
        assert get_soma_user_id() == "user-123"
        soma_user_id_var.set("")

    def test_get_traceparent_default(self):
        traceparent_var.set("")
        assert get_traceparent() == ""

    def test_get_traceparent_set(self):
        traceparent_var.set("00-abc-def-01")
        assert get_traceparent() == "00-abc-def-01"
        traceparent_var.set("")

    def test_get_authorization_default(self):
        authorization_var.set("")
        assert get_authorization() == ""

    def test_get_authorization_set(self):
        authorization_var.set("Bearer token123")
        assert get_authorization() == "Bearer token123"
        authorization_var.set("")

    def test_get_current_user_default(self):
        current_user_var.set(None)
        assert get_current_user() is None

    def test_get_current_user_set(self):
        user = {"id": "u1", "name": "test"}
        current_user_var.set(user)
        assert get_current_user() == user
        current_user_var.set(None)


# ── RequestIdMiddleware ───────────────────────────────────────────────────────


class TestRequestIdMiddleware:
    def test_generates_request_id_when_missing(self):
        mw, response = _make_middleware(RequestIdMiddleware)
        req = FakeRequest(headers={})
        mw(req)
        assert "X-Request-ID" in response.headers
        # Should be a valid UUID
        rid = response.headers["X-Request-ID"]
        uuid.UUID(rid)  # Should not raise

    def test_preserves_existing_request_id(self):
        mw, response = _make_middleware(RequestIdMiddleware)
        req = FakeRequest(headers={"X-Request-ID": "custom-id-123"})
        mw(req)
        assert response.headers["X-Request-ID"] == "custom-id-123"

    def test_sets_context_var(self):
        mw, response = _make_middleware(RequestIdMiddleware)
        req = FakeRequest(headers={"X-Request-ID": "ctx-test"})
        mw(req)
        # Context var should have been set during the call
        # (it's set before get_response, so we check the response header)
        assert response.headers["X-Request-ID"] == "ctx-test"


# ── TenantMiddleware ──────────────────────────────────────────────────────────


class TestTenantMiddleware:
    def test_sets_tenant_from_header(self):
        # The tenant is request-scoped: bound for the request (visible to the
        # handler) and restored after it — no leak into later work on the
        # same thread. Binding is the PRINCIPAL's claim; the header must
        # agree with it (VOY-ARCH-LAW-00).
        seen = {}
        response = FakeResponse()

        def get_response(request):
            seen["tenant"] = tenant_id_var.get()
            return response

        mw = TenantMiddleware(get_response)
        tenant_id_var.set("")  # honest unscoped ambient state
        current_user_var.set(_user("tenant-xyz"))
        req = FakeRequest(headers={"X-Tenant-ID": "tenant-xyz"})
        mw(req)
        current_user_var.set(None)
        assert seen["tenant"] == "tenant-xyz"
        # After the request the binding is restored to the honest empty
        # (unscoped) — never a shared "default" tenant.
        assert tenant_id_var.get() == ""

    def test_bare_header_without_principal_is_refused(self):
        # The former dev/test header-trust convention is deleted: the failure
        # FAILS with the named 403 and the handler never runs.
        seen = {}
        response = FakeResponse()

        def get_response(request):
            seen["tenant"] = tenant_id_var.get()
            return response

        mw = TenantMiddleware(get_response)
        tenant_id_var.set("")
        req = FakeRequest(headers={"X-Tenant-ID": "tenant-xyz"})
        result = mw(req)
        assert result.status_code == 403
        assert "tenant" not in seen

    def test_unscoped_request_binds_honest_empty(self):
        # VOY-ARCH-LAW-00: a request with no tenant header is unscoped (""),
        # never silently assigned to a shared default tenant. Downstream
        # consumers that need a tenant refuse on empty (named 400/403).
        seen = {}
        response = FakeResponse()

        def get_response(request):
            seen["tenant"] = tenant_id_var.get()
            return response

        mw = TenantMiddleware(get_response)
        tenant_id_var.set("")  # honest unscoped ambient state
        req = FakeRequest(headers={})
        mw(req)
        assert seen["tenant"] == ""
        assert tenant_id_var.get() == ""


# ── SomaContextMiddleware ─────────────────────────────────────────────────────


class TestSomaContextMiddleware:
    def test_sets_all_context_vars(self):
        mw, response = _make_middleware(SomaContextMiddleware)
        req = FakeRequest(
            headers={
                "X-Soma-Session-ID": "sess-1",
                "X-User-ID": "user-1",
                "traceparent": "00-abc-def-01",
                "Authorization": "Bearer tok",
            }
        )
        mw(req)
        assert soma_session_id_var.get() == "sess-1"
        assert soma_user_id_var.get() == "user-1"
        assert traceparent_var.get() == "00-abc-def-01"
        assert authorization_var.get() == "Bearer tok"
        # Clean up
        soma_session_id_var.set("")
        soma_user_id_var.set("")
        traceparent_var.set("")
        authorization_var.set("")

    def test_defaults_to_empty_strings(self):
        mw, response = _make_middleware(SomaContextMiddleware)
        req = FakeRequest(headers={})
        mw(req)
        assert soma_session_id_var.get() == ""
        assert soma_user_id_var.get() == ""
        assert traceparent_var.get() == ""
        assert authorization_var.get() == ""


# ── APIVersionMiddleware ──────────────────────────────────────────────────────


class TestAPIVersionMiddleware:
    def test_health_path_skips_version_check(self):
        """Health endpoints should bypass version checking."""
        mw, response = _make_middleware(APIVersionMiddleware, path="/health")
        req = FakeRequest(path="/health")
        result = mw(req)
        # Should not return 406
        assert result.status_code == 200

    def test_ready_path_skips_version_check(self):
        mw, response = _make_middleware(APIVersionMiddleware, path="/ready")
        req = FakeRequest(path="/ready")
        result = mw(req)
        assert result.status_code == 200

    def test_healthz_path_skips_version_check(self):
        mw, response = _make_middleware(APIVersionMiddleware, path="/healthz")
        req = FakeRequest(path="/healthz")
        result = mw(req)
        assert result.status_code == 200

    def test_readyz_path_skips_version_check(self):
        mw, response = _make_middleware(APIVersionMiddleware, path="/readyz")
        req = FakeRequest(path="/readyz")
        result = mw(req)
        assert result.status_code == 200

    def test_no_version_defaults_to_v1(self):
        mw, response = _make_middleware(APIVersionMiddleware)
        req = FakeRequest(headers={})
        mw(req)
        assert response.headers.get("X-API-Version") == "v1"

    def test_header_version_v1_accepted(self):
        mw, response = _make_middleware(APIVersionMiddleware)
        req = FakeRequest(headers={"X-API-Version": "v1"})
        mw(req)
        assert response.headers.get("X-API-Version") == "v1"

    def test_unsupported_version_returns_406(self):
        mw, response = _make_middleware(APIVersionMiddleware)
        req = FakeRequest(headers={"X-API-Version": "v2"})
        result = mw(req)
        assert result.status_code == 406

    def test_accept_header_version(self):
        mw, response = _make_middleware(APIVersionMiddleware)
        req = FakeRequest(headers={"Accept": "application/vnd.voyant.v1+json"})
        mw(req)
        assert response.headers.get("X-API-Version") == "v1"

    def test_accept_header_unsupported_version(self):
        mw, response = _make_middleware(APIVersionMiddleware)
        req = FakeRequest(headers={"Accept": "application/vnd.voyant.v3+json"})
        result = mw(req)
        assert result.status_code == 406


class TestAPIVersionExtractVersion:
    """Test the _extract_version method directly."""

    def test_from_header(self):
        mw, _ = _make_middleware(APIVersionMiddleware)
        req = FakeRequest(headers={"X-API-Version": "v2"})
        assert mw._extract_version(req) == "2"

    def test_from_accept_header(self):
        mw, _ = _make_middleware(APIVersionMiddleware)
        req = FakeRequest(headers={"Accept": "application/vnd.voyant.v3+json"})
        assert mw._extract_version(req) == "3"

    def test_no_version(self):
        mw, _ = _make_middleware(APIVersionMiddleware)
        req = FakeRequest(headers={})
        assert mw._extract_version(req) is None

    def test_header_without_v_prefix(self):
        mw, _ = _make_middleware(APIVersionMiddleware)
        req = FakeRequest(headers={"X-API-Version": "1"})
        assert mw._extract_version(req) == "1"


# ── VERSION_PATTERN ──────────────────────────────────────────────────────────


class TestVersionPattern:
    def test_matches_valid_accept(self):
        match = VERSION_PATTERN.search("application/vnd.voyant.v1+json")
        assert match is not None
        assert match.group(1) == "1"

    def test_matches_v2(self):
        match = VERSION_PATTERN.search("application/vnd.voyant.v2+json")
        assert match is not None
        assert match.group(1) == "2"

    def test_no_match_plain_accept(self):
        match = VERSION_PATTERN.search("application/json")
        assert match is None

    def test_no_match_wrong_vendor(self):
        match = VERSION_PATTERN.search("application/vnd.other.v1+json")
        assert match is None


# ── RBACMiddleware ────────────────────────────────────────────────────────────


class TestRBACMiddleware:
    def test_no_auth_header_sets_none(self):
        mw, response = _make_middleware(RBACMiddleware)
        req = FakeRequest(headers={})
        mw(req)
        # After the request, current_user should be reset to None
        assert current_user_var.get() is None

    def test_non_bearer_auth_sets_none(self):
        mw, response = _make_middleware(RBACMiddleware)
        req = FakeRequest(headers={"Authorization": "Basic abc123"})
        mw(req)
        assert current_user_var.get() is None

    def test_empty_bearer_sets_none(self):
        mw, response = _make_middleware(RBACMiddleware)
        req = FakeRequest(headers={"Authorization": "Bearer "})
        mw(req)
        assert current_user_var.get() is None

    def test_resolve_user_no_auth(self):
        req = FakeRequest(headers={})
        result = RBACMiddleware._resolve_user(req)
        assert result is None

    def test_resolve_user_non_bearer(self):
        req = FakeRequest(headers={"Authorization": "Basic abc"})
        result = RBACMiddleware._resolve_user(req)
        assert result is None

    def test_resolve_user_empty_bearer(self):
        req = FakeRequest(headers={"Authorization": "Bearer "})
        result = RBACMiddleware._resolve_user(req)
        assert result is None


# ── get_version_info ─────────────────────────────────────────────────────────


class TestGetVersionInfo:
    def test_structure(self):
        info = get_version_info()
        assert info["current_version"] == "v1"
        assert info["supported_versions"] == ["v1"]
        assert info["default_version"] == "v1"
        assert "accept_format" in info

    def test_accept_format_template(self):
        info = get_version_info()
        assert "{version}" in info["accept_format"]
        assert "voyant" in info["accept_format"]
