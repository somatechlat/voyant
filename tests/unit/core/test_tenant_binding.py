"""JWT ↔ X-Tenant-ID binding (apps/core/security/tenant_binding.py).

Real contract tests: the pure binding matrix, request resolution, and the
middleware enforcement points. Principals are real ``User`` dataclass
instances; the middleware tests exercise real ``TenantMiddleware`` /
``RBACMiddleware`` instances. The token-crypto boundary is not mocked: the
unvalidated-token case uses a genuinely malformed JWT through the real
``KeycloakAuth.validate_token`` (which rejects it before any network call).
The only switch patched is the environment mode (``_auth_disabled``) —
configuration, not logic.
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
    bind_tenant,
    require_request_tenant,
    resolve_request_tenant,
)


class FakeRequest:
    def __init__(self, headers=None):
        self.headers = headers or {}
        self.path = "/api/v1/test"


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


@pytest.fixture
def enforced(monkeypatch):
    """Force production posture (auth enforcement on)."""
    monkeypatch.setattr(
        "apps.core.security.tenant_binding._auth_disabled", lambda: False
    )


@pytest.fixture
def disabled(monkeypatch):
    """Force the explicit dev/test opt-out (auth enforcement off)."""
    monkeypatch.setattr(
        "apps.core.security.tenant_binding._auth_disabled", lambda: True
    )


@pytest.fixture(autouse=True)
def clean_context():
    current_user_var.set(None)
    tenant_id_var.set("default")
    yield
    current_user_var.set(None)
    tenant_id_var.set("default")


class TestBindTenantMatrix:
    def test_principal_tenant_is_authoritative_without_header(self):
        assert (
            bind_tenant(_user("tenant-a"), None, token_present=True, enforced=True)
            == "tenant-a"
        )

    def test_matching_header_accepted(self):
        assert (
            bind_tenant(
                _user("tenant-a"), "tenant-a", token_present=True, enforced=True
            )
            == "tenant-a"
        )

    @pytest.mark.parametrize("enforced_mode", [True, False])
    def test_mismatched_header_rejected_in_both_modes(self, enforced_mode):
        with pytest.raises(HttpError) as exc:
            bind_tenant(
                _user("tenant-a"),
                "tenant-b",
                token_present=True,
                enforced=enforced_mode,
            )
        assert exc.value.status_code == 403

    def test_principal_without_tenant_scopes_nothing(self):
        with pytest.raises(HttpError) as exc:
            bind_tenant(
                _user(""), "tenant-a", token_present=True, enforced=True
            )
        assert exc.value.status_code == 403

    def test_unvalidated_token_never_downgrades_when_enforced(self):
        with pytest.raises(HttpError) as exc:
            bind_tenant(None, "tenant-a", token_present=True, enforced=True)
        assert exc.value.status_code == 401

    def test_unvalidated_token_ignored_in_dev_opt_out(self):
        assert (
            bind_tenant(None, "tenant-a", token_present=True, enforced=False)
            == "tenant-a"
        )

    def test_tenant_claim_without_principal_rejected_when_enforced(self):
        with pytest.raises(HttpError) as exc:
            bind_tenant(None, "tenant-a", token_present=False, enforced=True)
        assert exc.value.status_code == 403

    def test_header_trust_is_explicit_dev_opt_out(self):
        assert (
            bind_tenant(None, "tenant-a", token_present=False, enforced=False)
            == "tenant-a"
        )

    def test_no_identity_at_all_resolves_to_none(self):
        assert bind_tenant(None, None, False, True) is None
        assert bind_tenant(None, "  ", False, False) is None


class TestRequestResolution:
    def test_explicit_user_binds_header(self, enforced):
        req = FakeRequest({"X-Tenant-ID": "tenant-b"})
        with pytest.raises(HttpError) as exc:
            resolve_request_tenant(req, _user("tenant-a"))
        assert exc.value.status_code == 403

    def test_blank_header_is_absent_header(self, enforced):
        req = FakeRequest({"X-Tenant-ID": "   "})
        assert resolve_request_tenant(req, _user("tenant-a")) == "tenant-a"

    def test_unscoped_request_raises_for_data_plane(self, enforced):
        req = FakeRequest({})
        with pytest.raises(HttpError) as exc:
            require_request_tenant(req, None)
        assert exc.value.status_code == 400

    def test_require_returns_bound_identity(self, enforced):
        req = FakeRequest({"X-Tenant-ID": "tenant-a"})
        assert require_request_tenant(req, _user("tenant-a")) == "tenant-a"


class TestMiddlewareEnforcement:
    def test_mismatched_header_rejected_at_entry(self, enforced):
        current_user_var.set(_user("tenant-a"))
        mw = TenantMiddleware(lambda r: FakeResponse())
        resp = mw(FakeRequest({"X-Tenant-ID": "tenant-b"}))
        assert resp.status_code == 403

    def test_header_matches_principal_passes_and_binds(self, enforced):
        current_user_var.set(_user("tenant-a"))
        seen = {}

        def handler(request):
            seen["tenant"] = tenant_id_var.get()
            return FakeResponse()

        mw = TenantMiddleware(handler)
        resp = mw(FakeRequest({"X-Tenant-ID": "tenant-a"}))
        assert resp.status_code == 200
        assert seen["tenant"] == "tenant-a"

    def test_principal_without_header_binds_token_tenant(self, enforced):
        current_user_var.set(_user("tenant-a"))
        seen = {}

        def handler(request):
            seen["tenant"] = tenant_id_var.get()
            return FakeResponse()

        mw = TenantMiddleware(handler)
        assert mw(FakeRequest({})).status_code == 200
        assert seen["tenant"] == "tenant-a"

    def test_tenant_claim_without_principal_rejected_at_entry(self, enforced):
        mw = TenantMiddleware(lambda r: FakeResponse())
        resp = mw(FakeRequest({"X-Tenant-ID": "tenant-b"}))
        assert resp.status_code == 403

    def test_header_trust_without_principal_is_dev_opt_out(self, disabled):
        seen = {}

        def handler(request):
            seen["tenant"] = tenant_id_var.get()
            return FakeResponse()

        mw = TenantMiddleware(handler)
        resp = mw(FakeRequest({"X-Tenant-ID": "tenant-b"}))
        assert resp.status_code == 200
        assert seen["tenant"] == "tenant-b"

    def test_malformed_token_rejected_when_enforced(self, enforced):
        # Real KeycloakAuth.validate_token rejects the malformed JWT before
        # any network access; the middleware must surface it, not downgrade.
        mw = RBACMiddleware(lambda r: FakeResponse())
        resp = mw(FakeRequest({"Authorization": "Bearer not-a-jwt"}))
        assert resp.status_code == 401

    def test_malformed_token_ignored_in_dev_opt_out(self, disabled):
        mw = RBACMiddleware(lambda r: FakeResponse())
        resp = mw(FakeRequest({"Authorization": "Bearer not-a-jwt"}))
        assert resp.status_code == 200
        assert current_user_var.get() is None

    def test_no_token_passes_through(self, enforced):
        mw = RBACMiddleware(lambda r: FakeResponse())
        assert mw(FakeRequest({})).status_code == 200

    def test_tenant_context_is_request_scoped(self, disabled):
        # The bound tenant must not leak past the request: background work or
        # later requests on the same thread see the previous context again.
        tenant_id_var.set("outer")
        mw = TenantMiddleware(lambda r: FakeResponse())
        assert mw(FakeRequest({"X-Tenant-ID": "tenant-b"})).status_code == 200
        assert tenant_id_var.get() == "outer"

    def test_tenant_context_restored_after_handler_error(self, disabled):
        tenant_id_var.set("outer")

        def boom(request):
            raise RuntimeError("handler failed")

        mw = TenantMiddleware(boom)
        with pytest.raises(RuntimeError):
            mw(FakeRequest({"X-Tenant-ID": "tenant-b"}))
        assert tenant_id_var.get() == "outer"


class TestGetTenantIdBinding:
    def test_enforced_unscoped_request_is_fail_closed(self, enforced):
        with pytest.raises(HttpError) as exc:
            get_tenant_id(FakeRequest({}))
        assert exc.value.status_code == 400

    def test_enforced_binds_principal_tenant(self, enforced):
        current_user_var.set(_user("tenant-a"))
        assert get_tenant_id(FakeRequest({})) == "tenant-a"

    def test_enforced_mismatch_raises(self, enforced):
        current_user_var.set(_user("tenant-a"))
        with pytest.raises(HttpError) as exc:
            get_tenant_id(FakeRequest({"X-Tenant-ID": "tenant-b"}))
        assert exc.value.status_code == 403

    def test_dev_opt_out_keeps_header_convention(self, disabled):
        assert (
            get_tenant_id(FakeRequest({"X-Tenant-ID": "from-request"}))
            == "from-request"
        )

    def test_dev_opt_out_falls_back_to_context(self, disabled):
        tenant_id_var.set("from-context")
        assert get_tenant_id(FakeRequest({})) == "from-context"

    def test_no_request_reads_bound_context(self, enforced):
        tenant_id_var.set("tenant-x")
        assert get_tenant_id() == "tenant-x"
