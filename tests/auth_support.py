"""VOY-ARCH-LAW-00 test posture support: TLS transport + real-token auth.

There is no auth or tenancy bypass in the test suite. Every guarded surface is
enforced in tests exactly as in production:

-   **Authentication is real.** Tokens are genuinely signed (RS256, a locally
    generated key) and validated by the real ``KeycloakAuth.validate_token`` —
    signature, issuer, expiry and realm checks all run. The only stand-in is
    the JWKS document itself (the external IdP boundary), which is the fixture
    pattern of ``tests/unit/core/test_tenant_no_fallback.py``. A test either
    authenticates with one of these real tokens or asserts the named 401/403
    refusal. There is no third way: no disabled gate, no fabricated principal.
-   **Transport is TLS.** ``SECURE_SSL_REDIRECT`` / ``SESSION_COOKIE_SECURE`` /
    ``CSRF_COOKIE_SECURE`` are unconditional in every environment (the
    deployment contract), so the Django test client speaks HTTPS
    (:class:`TlsTestClient`). This disables nothing: ``SecurityMiddleware``
    runs on every request and passes because the request really is secure; a
    deliberately plain-HTTP request is still redirected to HTTPS (asserted in
    ``tests/security/test_no_dev_bypass.py``).

Typical use (pytest)::

    def test_thing(signed_token_env):
        headers = signed_token_env.headers(tenant="t1")
        assert client.get("/v1/thing", headers=headers).status_code == 200

Typical use (unittest ``TestCase``, where pytest fixtures cannot inject)::

    with jwks_patched():
        headers = TokenSession().headers(tenant="t1")

``headers()`` returns ``Authorization`` + ``X-Tenant-ID`` in one shape that
both Django's test client (``client.get(..., headers=...)``) and django-ninja's
``TestClient`` accept. When the test drives a route WITHOUT the middleware
stack (django-ninja ``TestClient``, ``RequestFactory``, direct view calls),
``headers()`` propagates the validated principal into ``current_user_var``
exactly as ``RBACMiddleware`` does in production — the binding machinery then
runs for real against a genuinely authenticated principal.
"""

from __future__ import annotations

import base64
import time
from collections.abc import Iterator, Sequence
from contextlib import contextmanager
from functools import lru_cache
from typing import Any

KEY_ID = "voyant-test-key"
DEFAULT_ROLES: tuple[str, ...] = ("voyant-admin",)
DEFAULT_TTL = 300


# ---------------------------------------------------------------------------
# TLS transport — the deployment contract (VOY-ARCH-LAW-00)
# ---------------------------------------------------------------------------


def _make_tls_client_class() -> tuple[type, type]:
    """Build the TLS-speaking subclass of Django's test client.

    Returns ``(TlsTestClient, PlainHttpClient)``. Django 5.2's
    ``Client.request(**request)`` merges request environ overrides over its
    defaults, so forcing the scheme covers every entry path
    (``get``/``post``/``generic``/``request``).
    """
    from django.test import Client as _DjangoTestClient

    class TlsTestClient(_DjangoTestClient):
        """Django test client whose requests arrive over TLS.

        Settings make ``SECURE_SSL_REDIRECT`` / ``SESSION_COOKIE_SECURE`` /
        ``CSRF_COOKIE_SECURE`` unconditional True in every environment, so the
        test suite must run the production transport. Enforcement is NOT
        disabled: ``SecurityMiddleware`` evaluates the redirect gate on every
        request and passes because the transport IS TLS — a plain-HTTP request
        is still redirected (see
        ``tests/security/test_no_dev_bypass.py::TestTlsPostureUnconditional``).
        """

        def request(self, **request: Any) -> Any:
            request["wsgi.url_scheme"] = "https"
            request["SERVER_PORT"] = "443"
            return super().request(**request)

    return TlsTestClient, _DjangoTestClient


TlsTestClient, PlainHttpClient = _make_tls_client_class()


def install_tls_transport() -> None:
    """Route the whole test suite's HTTP transport through :class:`TlsTestClient`.

    Covers Django ``TestCase``'s auto-built ``self.client`` (via the documented
    ``client_class`` hook) and every ``from django.test import Client`` /
    ``from django.test.client import Client`` imported after this call.
    """
    import django.test
    import django.test.client
    import django.test.testcases

    django.test.Client = TlsTestClient
    django.test.client.Client = TlsTestClient
    django.test.testcases.SimpleTestCase.client_class = TlsTestClient


# ---------------------------------------------------------------------------
# Real RS256 token minting against the real validation gate
# ---------------------------------------------------------------------------


@lru_cache(maxsize=1)
def _keypair() -> tuple[bytes, dict[str, str]]:
    """One RSA keypair per pytest process: ``(PKCS8 PEM, public JWK)``."""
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
        "kid": KEY_ID,
        "use": "sig",
        "alg": "RS256",
        "n": _b64url_uint(numbers.n),
        "e": _b64url_uint(numbers.e),
    }
    return pem, jwk


@contextmanager
def jwks_patched() -> Iterator[None]:
    """Stand in at the EXTERNAL IdP boundary: the JWKS document, and nothing else.

    The token is genuinely signed (RS256) and ``KeycloakAuth.validate_token``
    verifies signature, issuer, expiry and realm for real — this only supplies
    the public key document a real IdP would serve. (Pattern of
    ``tests/unit/core/test_tenant_no_fallback.py``.)
    """
    from apps.core.security.auth import KeycloakAuth

    _, jwk = _keypair()
    original = KeycloakAuth._get_jwks
    KeycloakAuth._get_jwks = lambda self: {"keys": [jwk]}  # type: ignore[method-assign]
    try:
        yield
    finally:
        KeycloakAuth._get_jwks = original  # type: ignore[method-assign]


class TokenSession:
    """Mints real RS256 tokens and authenticates them through the real gate."""

    def __init__(self) -> None:
        self._context_tokens: list[Any] = []

    def token(
        self,
        *,
        tenant: str,
        roles: Sequence[str] = DEFAULT_ROLES,
        uid: str = "u-1",
        ttl: int = DEFAULT_TTL,
    ) -> str:
        """Genuinely sign a Keycloak-shaped JWT (RS256, real key)."""
        from jose import jwt as jose_jwt

        from apps.core.security.auth import KeycloakAuth

        pem, _ = _keypair()
        now = int(time.time())
        claims = {
            "iss": KeycloakAuth()._issuer,
            "sub": uid,
            "preferred_username": uid,
            "email": f"{uid}@example.com",
            "iat": now,
            "exp": now + ttl,
            "tenant_id": tenant,
            "realm_access": {"roles": list(roles)},
        }
        return jose_jwt.encode(claims, pem, algorithm="RS256", headers={"kid": KEY_ID})

    def principal(
        self,
        *,
        tenant: str,
        roles: Sequence[str] = DEFAULT_ROLES,
        uid: str = "u-1",
        ttl: int = DEFAULT_TTL,
    ) -> Any:
        """Authenticate a minted token through the REAL ``validate_token``."""
        from apps.core.security.auth import get_auth

        return get_auth().validate_token(self.token(tenant=tenant, roles=roles, uid=uid, ttl=ttl))

    def headers(
        self,
        *,
        tenant: str,
        roles: Sequence[str] = DEFAULT_ROLES,
        uid: str = "u-1",
        ttl: int = DEFAULT_TTL,
        bind_context: bool = True,
    ) -> dict[str, str]:
        """Real auth headers: ``Authorization`` + ``X-Tenant-ID``.

        Accepted by Django's test client (``client.get(..., headers=...)``)
        and django-ninja's ``TestClient`` alike.

        With ``bind_context`` (default) the genuinely validated principal is
        propagated into ``current_user_var`` exactly as ``RBACMiddleware``
        does in production — required when the test drives a route or view
        WITHOUT the middleware stack (django-ninja ``TestClient``,
        ``RequestFactory``, direct view calls). Requests through the Django
        test client run ``RBACMiddleware`` for real and resolve the same
        principal from this token themselves.
        """
        token = self.token(tenant=tenant, roles=roles, uid=uid, ttl=ttl)
        if bind_context:
            self._bind_context(token)
        return {"Authorization": f"Bearer {token}", "X-Tenant-ID": tenant}

    def _bind_context(self, token: str) -> None:
        from apps.core.middleware import current_user_var
        from apps.core.security.auth import get_auth

        self._context_tokens.append(current_user_var.set(get_auth().validate_token(token)))

    def unbind(self) -> None:
        """Clear the propagated principals (fixture teardown / ``addCleanup``).

        Mirrors ``RBACMiddleware``'s own reset discipline: the request-scoped
        principal must never leak into later tests.
        """
        from apps.core.middleware import current_user_var

        while self._context_tokens:
            current_user_var.reset(self._context_tokens.pop())
        current_user_var.set(None)


def clear_auth_context() -> None:
    """Reset the auth/tenant context vars to their honest empty state."""
    from apps.core.middleware import current_user_var, tenant_id_var

    current_user_var.set(None)
    tenant_id_var.set("")
