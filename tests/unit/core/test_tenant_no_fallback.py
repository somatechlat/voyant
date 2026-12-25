"""VOY-ARCH-LAW-00 (tenant-fallback purge, wave P0 lane P0-A) — unit tests.

Every removal ships a test asserting the failure now FAILS:

-   the middleware tenant context var is an honest empty when unscoped — never
    a substituted ``"default"`` tenant;
-   RBACManager refuses a principal with no realm/tenant claim (named 403)
    instead of filtering by ``"default"``;
-   policy enforcement refuses an unscoped context (named error) instead of
    evaluating under ``"default"``;
-   ``KeycloakAuth.validate_token`` never invents a tenant claim (empty
    pass-through feeds the binding's named 403) and never invents a realm.

The token-crypto boundary is not mocked: the JWTs here are genuinely signed
(RS256, locally generated key) and run through the real ``validate_token``.
The only stand-in is the JWKS document itself (the external IdP boundary).
"""

from __future__ import annotations

import asyncio
import base64
import contextvars
import time

import pytest
from ninja.errors import HttpError

from apps.core.middleware import (
    SomaContextMiddleware,  # noqa: F401  (import sanity of middleware surface)
    TenantMiddleware,
    current_user_var,
    soma_session_id_var,
    soma_user_id_var,
    tenant_id_var,
)
from apps.core.security.auth import KeycloakAuth, User
from apps.core.security.tenant_binding import bind_tenant


class FakeRequest:
    def __init__(self, headers=None):
        self.headers = headers or {}
        self.path = "/api/v1/test"


class FakeResponse:
    status_code = 200
    headers = {}


def _user(tenant: str, realm: str = "voyant") -> User:
    return User(
        user_id="u-1",
        email="u@example.com",
        username="u",
        tenant_id=tenant,
        realm=realm,
        roles=[],
        permissions=[],
        token="real-jwt",
    )


@pytest.fixture(autouse=True)
def clean_context():
    current_user_var.set(None)
    tenant_id_var.set("")
    yield
    current_user_var.set(None)
    tenant_id_var.set("")


# ---------------------------------------------------------------------------
# Middleware: honest empty, never a default tenant
# ---------------------------------------------------------------------------


class TestMiddlewareHonestEmpty:
    def test_context_var_default_is_unscoped_empty(self):
        # A fresh Context sees the declared default — it must be "" (unscoped),
        # never a shared "default" tenant.
        ctx = contextvars.Context()
        assert ctx.run(tenant_id_var.get) == ""
        assert ctx.run(tenant_id_var.get) != "default"

    def test_unscoped_request_binds_honest_empty(self):
        seen = {}

        def handler(request):
            seen["tenant"] = tenant_id_var.get()
            return FakeResponse()

        mw = TenantMiddleware(handler)
        assert mw(FakeRequest({})).status_code == 200
        assert seen["tenant"] == ""
        assert seen["tenant"] != "default"

    def test_unbound_background_tenant_is_empty_not_default(self):
        tenant_id_var.set("")
        assert tenant_id_var.get() != "default"


# ---------------------------------------------------------------------------
# RBACManager: an unclaimed principal is refused, not filtered by "default"
# ---------------------------------------------------------------------------


class TestRBACManagerRefusesUnclaimedPrincipal:
    def test_missing_tenant_claim_refused_with_named_reason(self):
        from apps.scraper.models import ScrapeWorkflow

        current_user_var.set(_user("", "voyant"))
        with pytest.raises(HttpError) as exc:
            ScrapeWorkflow.objects.get_queryset()
        assert exc.value.status_code == 403
        assert "tenant claim" in exc.value.message

    def test_missing_realm_claim_refused_with_named_reason(self):
        from apps.scraper.models import ScrapeWorkflow

        current_user_var.set(_user("tenant-a", ""))
        with pytest.raises(HttpError) as exc:
            ScrapeWorkflow.objects.get_queryset()
        assert exc.value.status_code == 403
        assert "realm" in exc.value.message

    def test_claimed_principal_still_scopes(self):
        from apps.scraper.models import ScrapeWorkflow

        current_user_var.set(_user("tenant-a", "voyant"))
        qs = ScrapeWorkflow.objects.get_queryset()
        sql, params = qs.query.sql_with_params()
        assert "tenant-a" in params and "voyant" in params


# ---------------------------------------------------------------------------
# Policy: an unscoped context is refused, never evaluated under "default"
# ---------------------------------------------------------------------------


class TestPolicyRefusesUnscopedTenant:
    def test_require_context_refuses_empty_tenant(self):
        from apps.core.lib.policy import (
            PolicyContext,
            SomaContextError,
            _require_context_for_policy,
        )

        ctx = PolicyContext(
            tenant_id="",
            user_id="u1",
            session_id="s1",
            request_id="r1",
            traceparent="",
            authorization="",
        )
        with pytest.raises(SomaContextError, match="X-Tenant-ID"):
            _require_context_for_policy(ctx)

    def test_enforce_policy_refuses_empty_tenant(self, monkeypatch):
        from apps.core.config import get_settings
        from apps.core.lib.policy import SomaContextError, enforce_policy

        monkeypatch.setattr(get_settings(), "soma_policy_url", "http://policy-engine:8080")
        soma_session_id_var.set("s1")
        soma_user_id_var.set("u1")
        tenant_id_var.set("")
        try:
            with pytest.raises(SomaContextError, match="X-Tenant-ID"):
                asyncio.run(enforce_policy("analyze", "Run statistical analysis"))
        finally:
            soma_session_id_var.set("")
            soma_user_id_var.set("")

    def test_enforce_policy_never_defaults_the_tenant_key(self):
        # The payload construction site is a direct read — the banned
        # `or "default"` shape must not reappear there.
        import inspect

        import apps.core.lib.policy as policy_mod

        src = inspect.getsource(policy_mod.enforce_policy)
        assert 'or "default"' not in src
        assert "default_tenant" not in src


# ---------------------------------------------------------------------------
# Token claims: never substituted
# ---------------------------------------------------------------------------


def _make_signed_token(claims: dict, private_key_pem: bytes, kid: str = "test-key") -> str:
    from jose import jwt as jose_jwt

    return jose_jwt.encode(
        claims,
        private_key_pem,
        algorithm="RS256",
        headers={"kid": kid},
    )


@pytest.fixture
def signed_token_env(monkeypatch):
    """Real RS256 keypair + JWKS stand-in at the IdP boundary."""
    from cryptography.hazmat.primitives import serialization
    from cryptography.hazmat.primitives.asymmetric import rsa

    private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    pem = private_key.private_bytes(
        serialization.Encoding.PEM,
        serialization.PrivateFormat.PKCS8,
        serialization.NoEncryption(),
    )
    numbers = private_key.public_key().public_numbers()

    def _b64url_uint(value: int) -> str:
        raw = value.to_bytes((value.bit_length() + 7) // 8, "big")
        return base64.urlsafe_b64encode(raw).rstrip(b"=").decode()

    jwk = {
        "kty": "RSA",
        "kid": "test-key",
        "use": "sig",
        "alg": "RS256",
        "n": _b64url_uint(numbers.n),
        "e": _b64url_uint(numbers.e),
    }
    monkeypatch.setattr(KeycloakAuth, "_get_jwks", lambda self: {"keys": [jwk]})
    return pem


class TestTokenClaimsNotSubstituted:
    def test_tenant_claim_is_used_verbatim(self, signed_token_env):
        auth = KeycloakAuth()
        token = _make_signed_token(
            {
                "iss": auth._issuer,
                "sub": "u-1",
                "preferred_username": "u",
                "exp": int(time.time()) + 300,
                "tenant_id": "tenant-a",
            },
            signed_token_env,
        )
        user = auth.validate_token(token)
        assert user.tenant_id == "tenant-a"

    def test_missing_tenant_claim_is_never_defaulted(self, signed_token_env):
        auth = KeycloakAuth()
        token = _make_signed_token(
            {
                "iss": auth._issuer,
                "sub": "u-1",
                "preferred_username": "u",
                "exp": int(time.time()) + 300,
            },
            signed_token_env,
        )
        user = auth.validate_token(token)
        # The claim is absent: the principal resolves to an empty tenant and
        # is refused downstream — it is NEVER substituted with "default".
        assert user.tenant_id == ""
        assert user.tenant_id != "default"
        with pytest.raises(HttpError) as exc:
            bind_tenant(user, None, token_present=True)
        assert exc.value.status_code == 403
        assert "tenant claim" in exc.value.message

    def test_realm_comes_from_token_or_config_never_invented(self, signed_token_env):
        auth = KeycloakAuth()
        token = _make_signed_token(
            {
                "iss": auth._issuer,
                "sub": "u-1",
                "preferred_username": "u",
                "exp": int(time.time()) + 300,
                "tenant_id": "tenant-a",
            },
            signed_token_env,
        )
        user = auth.validate_token(token)
        assert user.realm == auth.realm
        assert user.realm != ""

    def test_unresolvable_realm_is_refused_401(self, signed_token_env):
        auth = KeycloakAuth()
        auth.realm = ""  # no configured realm: issuer becomes .../realms/
        token = _make_signed_token(
            {
                "iss": auth._issuer,
                "sub": "u-1",
                "preferred_username": "u",
                "exp": int(time.time()) + 300,
                "tenant_id": "tenant-a",
            },
            signed_token_env,
        )
        with pytest.raises(HttpError) as exc:
            auth.validate_token(token)
        assert exc.value.status_code == 401
        assert "Realm could not be resolved" in exc.value.message
