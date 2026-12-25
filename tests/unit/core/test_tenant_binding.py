"""JWT ↔ X-Tenant-ID binding (apps/core/security/tenant_binding.py).

Real contract tests: the pure binding matrix, request resolution, and the
middleware enforcement points. Principals are real ``User`` dataclass
instances; the middleware tests exercise real ``TenantMiddleware`` /
``RBACMiddleware`` instances. The token-crypto boundary is not mocked: the
unvalidated-token case uses a genuinely malformed JWT through the real
``KeycloakAuth.validate_token`` (which rejects it before any network call).

There is no switch to patch: enforcement is unconditional (VOY-ARCH-LAW-00).
The former dev/test opt-out (header trust without a principal, ignored
unvalidated tokens) is deleted; tests below assert the failure now FAILS —
the named 401/403 refusal replaces every former bypass grant.
"""

from __future__ import annotations

import pytest
from ninja.errors import HttpError

from apps.core.middleware import (
    RBACMiddleware,
    TenantMiddleware,
    current_user_var,
    get_tenant_id,
    tenant_id_var,
)
from apps.core.security.auth import User
from apps.core.security.tenant_binding import (
    auth_enforced,
    bind_tenant,
    require_request_tenant,
    resolve_request_tenant,
)


class FakeRequest:
    def __init__(self, headers=None):
        self.headers = headers or {}
        self.path = "/api/v1/test"
        # The real request contract (Django HttpRequest) — method + path are
        # always present (RBACMiddleware's route-auth registry check reads
        # both; apps/core/security/route_auth.py).
        self.method = "GET"


class FakeResponse:
    status_code = 200
    headers = {}


def _user(tenant: str) -> User:
    return User(
        user_id="u-1",
        email="u@example.com",
        username="u",
        tenant_id=tenant,
        realm="default",
        roles=[],
        permissions=[],
        token="real-jwt",
    )


@pytest.fixture(autouse=True)
def clean_context():
    # Honest unscoped empty — never a shared "default" tenant (VOY-ARCH-LAW-00).
    current_user_var.set(None)
    tenant_id_var.set("")
    yield
    current_user_var.set(None)
    tenant_id_var.set("")


class TestAlwaysEnforced:
    def test_auth_enforced_states_the_only_posture(self):
        assert auth_enforced() is True


class TestBindTenantMatrix:
    def test_principal_tenant_is_authoritative_without_header(self):
        assert bind_tenant(_user("tenant-a"), None, token_present=True) == "tenant-a"

    def test_matching_header_accepted(self):
        assert bind_tenant(_user("tenant-a"), "tenant-a", token_present=True) == "tenant-a"

    def test_mismatched_header_rejected(self):
        with pytest.raises(HttpError) as exc:
            bind_tenant(_user("tenant-a"), "tenant-b", token_present=True)
        assert exc.value.status_code == 403

    def test_principal_without_tenant_scopes_nothing(self):
        with pytest.raises(HttpError) as exc:
            bind_tenant(_user(""), "tenant-a", token_present=True)
        assert exc.value.status_code == 403

    def test_unvalidated_token_is_always_refused(self):
        # Formerly ignored under the dev opt-out — now the named 401, always.
        with pytest.raises(HttpError) as exc:
            bind_tenant(None, "tenant-a", token_present=True)
        assert exc.value.status_code == 401

    def test_tenant_claim_without_principal_is_always_refused(self):
        with pytest.raises(HttpError) as exc:
            bind_tenant(None, "tenant-a", token_present=False)
        assert exc.value.status_code == 403

    def test_header_trust_without_principal_is_gone(self):
        # The former dev opt-out granted this; the failure now FAILS.
        with pytest.raises(HttpError) as exc:
            bind_tenant(None, "tenant-a", token_present=False)
        assert exc.value.status_code == 403
        assert "VOY-ARCH-LAW-00" in exc.value.message

    def test_no_identity_at_all_resolves_to_none(self):
        assert bind_tenant(None, None, False) is None
        assert bind_tenant(None, "  ", False) is None


class TestRequestResolution:
    def test_explicit_user_binds_header(self):
        req = FakeRequest({"X-Tenant-ID": "tenant-b"})
        with pytest.raises(HttpError) as exc:
            resolve_request_tenant(req, _user("tenant-a"))
        assert exc.value.status_code == 403

    def test_blank_header_is_absent_header(self):
        req = FakeRequest({"X-Tenant-ID": "   "})
        assert resolve_request_tenant(req, _user("tenant-a")) == "tenant-a"

    def test_unscoped_request_raises_for_data_plane(self):
        req = FakeRequest({})
        with pytest.raises(HttpError) as exc:
            require_request_tenant(req, None)
        assert exc.value.status_code == 400

    def test_require_returns_bound_identity(self):
        req = FakeRequest({"X-Tenant-ID": "tenant-a"})
        assert require_request_tenant(req, _user("tenant-a")) == "tenant-a"


class TestMiddlewareEnforcement:
    def test_mismatched_header_rejected_at_entry(self):
        current_user_var.set(_user("tenant-a"))
        mw = TenantMiddleware(lambda r: FakeResponse())
        resp = mw(FakeRequest({"X-Tenant-ID": "tenant-b"}))
        assert resp.status_code == 403

    def test_header_matches_principal_passes_and_binds(self):
        current_user_var.set(_user("tenant-a"))
        seen = {}

        def handler(request):
            seen["tenant"] = tenant_id_var.get()
            return FakeResponse()

        mw = TenantMiddleware(handler)
        resp = mw(FakeRequest({"X-Tenant-ID": "tenant-a"}))
        assert resp.status_code == 200
        assert seen["tenant"] == "tenant-a"

    def test_principal_without_header_binds_token_tenant(self):
        current_user_var.set(_user("tenant-a"))
        seen = {}

        def handler(request):
            seen["tenant"] = tenant_id_var.get()
            return FakeResponse()

        mw = TenantMiddleware(handler)
        resp = mw(FakeRequest({}))
        assert resp.status_code == 200
        assert seen["tenant"] == "tenant-a"

    def test_tenant_claim_without_principal_rejected_at_entry(self):
        mw = TenantMiddleware(lambda r: FakeResponse())
        resp = mw(FakeRequest({"X-Tenant-ID": "tenant-b"}))
        assert resp.status_code == 403

    def test_header_trust_without_principal_is_refused_at_entry(self):
        # Formerly the dev opt-out bound the header — now a named 403.
        seen = {}

        def handler(request):
            seen["tenant"] = tenant_id_var.get()
            return FakeResponse()

        mw = TenantMiddleware(handler)
        resp = mw(FakeRequest({"X-Tenant-ID": "tenant-b"}))
        assert resp.status_code == 403
        assert "tenant" not in seen

    def test_malformed_token_rejected(self):
        # Real KeycloakAuth.validate_token rejects the malformed JWT before
        # any network access; the middleware must surface it, never downgrade.
        mw = RBACMiddleware(lambda r: FakeResponse())
        resp = mw(FakeRequest({"Authorization": "Bearer not-a-jwt"}))
        assert resp.status_code == 401

    def test_malformed_token_is_never_ignored(self):
        # Formerly ignored under the dev opt-out — the failure now FAILS.
        mw = RBACMiddleware(lambda r: FakeResponse())
        resp = mw(FakeRequest({"Authorization": "Bearer not-a-jwt"}))
        assert resp.status_code == 401
        assert current_user_var.get() is None

    def test_no_token_passes_through(self):
        mw = RBACMiddleware(lambda r: FakeResponse())
        assert mw(FakeRequest({})).status_code == 200

    def test_tenant_context_is_request_scoped(self):
        # The bound tenant must not leak past the request: background work or
        # later requests on the same thread see the previous context again.
        tenant_id_var.set("outer")
        current_user_var.set(_user("tenant-b"))
        mw = TenantMiddleware(lambda r: FakeResponse())
        assert mw(FakeRequest({})).status_code == 200
        assert tenant_id_var.get() == "outer"
        current_user_var.set(None)

    def test_tenant_context_restored_after_handler_error(self):
        tenant_id_var.set("outer")
        current_user_var.set(_user("tenant-b"))

        def boom(request):
            raise RuntimeError("handler failed")

        mw = TenantMiddleware(boom)
        with pytest.raises(RuntimeError):
            mw(FakeRequest({}))
        assert tenant_id_var.get() == "outer"
        current_user_var.set(None)


class TestGetTenantIdBinding:
    def test_unscoped_request_is_fail_closed(self):
        with pytest.raises(HttpError) as exc:
            get_tenant_id(FakeRequest({}))
        assert exc.value.status_code == 400

    def test_binds_principal_tenant(self):
        current_user_var.set(_user("tenant-a"))
        assert get_tenant_id(FakeRequest({})) == "tenant-a"

    def test_mismatch_raises(self):
        current_user_var.set(_user("tenant-a"))
        with pytest.raises(HttpError) as exc:
            get_tenant_id(FakeRequest({"X-Tenant-ID": "tenant-b"}))
        assert exc.value.status_code == 403

    def test_header_without_principal_is_refused(self):
        # Formerly the dev opt-out header convention — now fail-closed.
        with pytest.raises(HttpError) as exc:
            get_tenant_id(FakeRequest({"X-Tenant-ID": "from-request"}))
        assert exc.value.status_code == 403

    def test_unscoped_request_never_falls_back_to_stale_context(self):
        # Formerly the dev opt-out context fallback — a request with no
        # identity now refuses instead of scoping to a stale thread binding.
        tenant_id_var.set("from-context")
        with pytest.raises(HttpError) as exc:
            get_tenant_id(FakeRequest({}))
        assert exc.value.status_code == 400

    def test_no_request_reads_bound_context(self):
        tenant_id_var.set("tenant-x")
        assert get_tenant_id() == "tenant-x"
