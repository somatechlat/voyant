"""VOY-ARCH-LAW-00 (NO-FALLBACK law) — DEV-MODE BYPASS class evidence.

Every removal ships a test asserting the failure now FAILS:

-   an unauthenticated request to a guarded endpoint gets the named 401 —
    never a fabricated ``local-dev`` wildcard super-admin principal;
-   the ``security_enabled`` false switch does not exist (absent attribute,
    ignored env knob) and security headers are unconditional;
-   ``SECURE_SSL_REDIRECT`` / ``SESSION_COOKIE_SECURE`` /
    ``CSRF_COOKIE_SECURE`` are True in every environment;
-   the permission check with no principal DENIES (fail-closed) — no
    principal means no permission;
-   the tenant realm is the REAL stored value or honest ``None`` — never
    invented.

The token-crypto boundary is not mocked: the JWTs here are genuinely signed
(RS256, locally generated key) and run through the real ``validate_token``.
The only stand-in is the JWKS document itself (the external IdP boundary) —
the fixture pattern of tests/unit/core/test_tenant_no_fallback.py.
"""

from __future__ import annotations

import base64
import json
import time

import pytest
from ninja.errors import HttpError

from apps.core.middleware import current_user_var
from apps.core.security.auth import (
    KeycloakAuth,
    User,
    require_permission,
    require_realm,
    require_role,
)
from apps.ontology.action_handlers import default_permission_check


class FakeRequest:
    def __init__(self, headers=None):
        self.headers = headers or {}
        self.path = "/api/v1/test"


# ---------------------------------------------------------------------------
# 1. Unauthenticated → named 401; no fabricated principal
# ---------------------------------------------------------------------------


class TestUnauthenticatedGetsNamed401:
    @pytest.mark.parametrize(
        "checker_factory",
        [
            lambda: require_permission("read:sources"),
            lambda: require_role("voyant-admin"),
            lambda: require_realm("voyant"),
        ],
        ids=["permission", "role", "realm"],
    )
    def test_no_token_is_named_401(self, checker_factory):
        # The former `_auth_disabled()` path fabricated a wildcard
        # super-admin (`local-dev`); the failure now FAILS — 401 with the
        # named reason and NO principal returned.
        with pytest.raises(HttpError) as exc:
            checker_factory()(FakeRequest())
        assert exc.value.status_code == 401
        assert "Authentication required" in exc.value.message

    def test_garbage_token_is_named_401_not_a_dev_principal(self):
        with pytest.raises(HttpError) as exc:
            require_permission("read:sources")(FakeRequest({"Authorization": "Bearer x.y.z"}))
        assert exc.value.status_code in (401, 503)
        assert "local-dev" not in str(exc.value.message)

    def test_fabricated_principal_is_gone_from_the_auth_module(self):
        import inspect

        import apps.core.security.auth as auth_mod

        src = inspect.getsource(auth_mod)
        assert "local-dev" not in src, "the fabricated dev principal must be deleted"
        assert "_auth_disabled" not in src, "the kill switch must be deleted"


class TestEnforcementWorksBothWays:
    """With a REAL signed token the gate still enforces (not just refuses)."""

    @pytest.fixture
    def signed_token_env(self, monkeypatch):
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

    @staticmethod
    def _token(claims: dict, pem: bytes) -> str:
        from jose import jwt as jose_jwt

        return jose_jwt.encode(claims, pem, algorithm="RS256", headers={"kid": "test-key"})

    @staticmethod
    def _headers(token: str) -> FakeRequest:
        return FakeRequest({"Authorization": f"Bearer {token}"})

    def test_real_token_without_permission_is_named_403(self, signed_token_env):
        auth = KeycloakAuth()
        token = self._token(
            {
                "iss": auth._issuer,
                "sub": "u-1",
                "preferred_username": "u",
                "exp": int(time.time()) + 300,
                "tenant_id": "tenant-a",
                "realm_access": {"roles": []},
            },
            signed_token_env,
        )
        with pytest.raises(HttpError) as exc:
            require_permission("read:sources")(self._headers(token))
        assert exc.value.status_code == 403
        assert "read:sources" in exc.value.message

    def test_real_token_with_role_passes(self, signed_token_env):
        auth = KeycloakAuth()
        token = self._token(
            {
                "iss": auth._issuer,
                "sub": "u-1",
                "preferred_username": "u",
                "exp": int(time.time()) + 300,
                "tenant_id": "tenant-a",
                "realm_access": {"roles": ["voyant-admin"]},
            },
            signed_token_env,
        )
        user = require_role("voyant-admin")(self._headers(token))
        assert isinstance(user, User)
        assert user.user_id == "u-1"
        assert user.tenant_id == "tenant-a"


# ---------------------------------------------------------------------------
# 2. security_enabled does not exist (absent attribute)
# ---------------------------------------------------------------------------


class TestSecurityEnabledSwitchIsGone:
    def test_field_removed_from_the_schema(self):
        from voyant_project.security_settings import SecuritySettings

        assert "security_enabled" not in SecuritySettings.model_fields

    def test_absent_attribute_on_the_live_instance(self):
        from voyant_project.security_settings import security_settings

        assert not hasattr(security_settings, "security_enabled")

    def test_env_knob_is_ignored_not_a_switch(self, monkeypatch):
        from voyant_project.security_settings import SecuritySettings

        monkeypatch.setenv("VOYANT_SECURITY_ENABLED", "false")
        fresh = SecuritySettings(_env_file=None)
        assert not hasattr(fresh, "security_enabled")
        # The knob cannot strip the headers either.
        assert "Content-Security-Policy" in fresh.get_security_headers()


# ---------------------------------------------------------------------------
# 3. Security headers unconditional
# ---------------------------------------------------------------------------


class TestSecurityHeadersUnconditional:
    def test_core_headers_always_present(self):
        from voyant_project.security_settings import security_settings

        headers = security_settings.get_security_headers()
        assert headers["Content-Security-Policy"]
        assert headers["X-Frame-Options"] == "DENY"
        assert headers["X-Content-Type-Options"] == "nosniff"
        assert headers["Referrer-Policy"] == "strict-origin-when-cross-origin"

    def test_hsts_default_on(self):
        from voyant_project.security_settings import security_settings

        headers = security_settings.get_security_headers()
        assert headers["Strict-Transport-Security"].startswith("max-age=")


# ---------------------------------------------------------------------------
# 4. TLS/cookie posture is unconditional True
# ---------------------------------------------------------------------------


class TestTlsPostureUnconditional:
    def test_django_security_settings_are_true(self, settings):
        assert settings.SECURE_SSL_REDIRECT is True
        assert settings.SESSION_COOKIE_SECURE is True
        assert settings.CSRF_COOKIE_SECURE is True
        assert settings.SECURE_CONTENT_TYPE_NOSNIFF is True

    def test_insecure_request_is_still_redirected_to_https(self):
        # The TLS test transport does NOT disable the gate: a plain-HTTP
        # request is refused with the redirect to HTTPS, exactly as in
        # production (VOY-ARCH-LAW-00 — enforcement on, in every environment).
        from django.http import HttpResponse
        from django.middleware.security import SecurityMiddleware
        from django.test import RequestFactory

        mw = SecurityMiddleware(lambda r: HttpResponse(status=204))
        resp = mw(RequestFactory().get("/v1/anything"))
        assert resp.status_code == 301
        assert resp["Location"].startswith("https://")

    def test_tls_test_transport_runs_the_production_path(self):
        # Plain-HTTP client → the gate fires; the suite's TLS client → the
        # request really is secure and passes through to the app.
        from tests.auth_support import PlainHttpClient, TlsTestClient

        insecure = PlainHttpClient().get("/health")
        assert insecure.status_code == 301
        assert insecure["Location"].startswith("https://")

        secure = TlsTestClient().get("/health")
        assert secure.status_code == 200  # past the redirect gate, real app
        assert secure.wsgi_request.scheme == "https"


# ---------------------------------------------------------------------------
# 5. No principal → DENY (fail-closed), never ALLOW
# ---------------------------------------------------------------------------


class TestPermissionDeniesWithoutPrincipal:
    @pytest.fixture(autouse=True)
    def _clean(self):
        token = current_user_var.set(None)
        yield
        current_user_var.reset(token)

    def test_no_user_denies(self):
        # The former fallback `return _auth_disabled()` ALLOWED without a
        # principal; no principal means no permission — the failure FAILS.
        assert default_permission_check("tenant-a", "eve", "admin.destroy") is False

    def test_user_without_permission_denies(self):
        current_user_var.set(
            User(
                user_id="u-1",
                email="u@example.com",
                username="u",
                tenant_id="tenant-a",
                realm="voyant",
                roles=[],
                permissions=["read:x"],
                token="",
            )
        )
        assert default_permission_check("tenant-a", "eve", "admin.destroy") is False

    def test_user_with_permission_allows(self):
        current_user_var.set(
            User(
                user_id="u-1",
                email="u@example.com",
                username="u",
                tenant_id="tenant-a",
                realm="voyant",
                roles=[],
                permissions=["admin.destroy"],
                token="",
            )
        )
        assert default_permission_check("tenant-a", "eve", "admin.destroy") is True


# ---------------------------------------------------------------------------
# 6. Tenant realm: real value or honest None — never invented
# ---------------------------------------------------------------------------


class TestTenantRealmNeverFabricated:
    def test_schema_realm_defaults_to_honest_unavailable(self):
        from apps.admin_panel.schemas import TenantInfo

        assert TenantInfo(tenant_id="t").realm is None

    @pytest.mark.django_db
    def test_list_tenants_resolves_the_real_realm(self):
        from apps.admin_panel.api_search import list_tenants
        from apps.workflows.models import Job

        Job.objects.create(tenant_id="t-real", realm="voyant", job_type="ingest")
        Job.objects.create(tenant_id="t-multi", realm="voyant", job_type="ingest")
        Job.objects.create(tenant_id="t-multi", realm="other", job_type="ingest")

        rows = {t.tenant_id: t for t in list_tenants(None)}
        assert rows["t-real"].realm == "voyant"
        # Ambiguous across realms → honest unavailable, never invented.
        assert rows["t-multi"].realm is None


# ---------------------------------------------------------------------------
# 7. Full stack: the guarded HTTP surface refuses unauthenticated requests
# ---------------------------------------------------------------------------


class TestHTTPGuardRefusesUnauthenticated:
    @pytest.mark.django_db
    def test_guarded_endpoint_without_token_is_named_refusal(self, client):
        # No identity at all: the request is REFUSED with a named reason and
        # nothing is fabricated (VOY-ARCH-LAW-00).
        #
        # Seam FIXED at the wave gate (lead): the governance middleware now
        # RECEIPTS the named refusal as JSON (400 + verbatim reason), matching
        # TenantMiddleware/RBACMiddleware — it never escapes as an un-receipted
        # 500 at the WSGI boundary. The 400-vs-401 ordering ("whose data"
        # before "who are you") remains an adjudicated follow-up
        # (M4-finish security chapter) — both refusals are fail-closed and
        # named; the reason text names both remedies.
        resp = client.get("/v1/admin/tenants")
        assert resp.status_code == 400
        assert "Tenant identity required" in resp.json().get("detail", "")

    @pytest.mark.django_db
    def test_bare_tenant_header_without_principal_is_403(self, client):
        # The killed header-trust bypass: X-Tenant-ID alone is refused at
        # request entry, before any view runs.
        resp = client.get("/v1/admin/tenants", headers={"X-Tenant-ID": "tenant-x"})
        assert resp.status_code == 403
        assert "principal" in resp.json().get("detail", "")


class TestAuthGuardNoLocalBypass:
    """Adjudication (a), lead-ruled: the ``auth_guard`` local-mode bypass is DEAD.

    The former guard returned ``True`` — a fabricated "authenticated"
    principal — whenever ``env == "local"`` and no token was presented. Every
    guarded endpoint (55 routes under ``/v1/sql``, ``/v1/governance``,
    ``/v1/webhooks``) is now authenticated in every environment by real RS256
    validation (``validate_token``) or refused with the named reason. No
    replacement principal exists on any path (VOY-ARCH-LAW-00).
    """

    @pytest.mark.parametrize("env", ["local", "production", "test"])
    def test_guard_refuses_without_token_in_every_env(self, monkeypatch, env):
        # The killed bypass keyed on `settings.env == "local"`; the guard no
        # longer reads the environment at all — refusal is unconditional.
        from apps.core.api_utils import auth_guard
        from apps.core.config import get_settings

        monkeypatch.setattr(get_settings(), "env", env, raising=False)
        with pytest.raises(HttpError) as exc:
            auth_guard(FakeRequest())
        assert exc.value.status_code == 401
        assert "Authentication required" in exc.value.message

    def test_guard_with_real_token_returns_the_real_principal_never_true(self):
        from apps.core.api_utils import auth_guard
        from tests.auth_support import TokenSession, jwks_patched

        with jwks_patched():
            headers = TokenSession().headers(
                tenant="tenant-guard", roles=("voyant-viewer",), bind_context=True
            )
            try:
                user = auth_guard(FakeRequest(headers))
                assert user is not True  # the fabricated `True` principal is gone
                assert isinstance(user, User)
            finally:
                TokenSession().unbind()

    def test_guard_garbage_token_is_named_401_not_a_bypassed_true(self):
        from apps.core.api_utils import auth_guard

        with pytest.raises(HttpError) as exc:
            auth_guard(FakeRequest({"Authorization": "Bearer x.y.z"}))
        assert exc.value.status_code in (401, 503)
        assert "local-dev" not in str(exc.value.message)

    def test_guarded_route_without_token_is_named_401_at_the_route_gate(self):
        # Router-level (no middleware): this asserts the ROUTE gate's own
        # named 401 from `auth_guard` — not masked by any seam.
        from ninja.testing import TestClient

        from apps.governance.api import governance_router

        resp = TestClient(governance_router).get("/quotas/tiers")
        assert resp.status_code == 401
        assert "Authentication required" in resp.json().get("detail", "")

    def test_guarded_route_with_real_token_passes_the_guard(self):
        from ninja.testing import TestClient

        from apps.governance.api import governance_router
        from tests.auth_support import TokenSession, jwks_patched

        with jwks_patched():
            headers = TokenSession().headers(
                tenant="tenant-guard", roles=("voyant-viewer",), bind_context=True
            )
            try:
                resp = TestClient(governance_router).get("/quotas/tiers", headers=headers)
            finally:
                TokenSession().unbind()
        assert resp.status_code == 200

    @pytest.mark.django_db
    def test_guarded_route_full_stack_without_identity_is_named_refusal(self, client):
        # Full stack: the registered 400-vs-401 ordering seam (governance
        # answers "whose data" before the route gate's "who are you") — the
        # refusal is named and receipted either way; the route gate's own 401
        # is pinned at router level above. Ordering is a registered follow-up
        # (M4-finish security chapter) — not re-litigated here.
        resp = client.get("/v1/governance/quotas/tiers")
        assert resp.status_code == 400
        assert "Tenant identity required" in resp.json().get("detail", "")


class TestDeviceTokenHeaderSeam:
    """The device-token / JWT ``Authorization``-header seam — WORKING, pinned.

    LANE P0-E2 (lead-ruled adjudication (b)): the seam is now a REAL device
    auth path, never a restored bypass. The device plane's ONE auth is the
    real device-hash check (``apps.sensors.auth.authenticate_device`` via
    ``apps.sensors.api_ingest.require_device_identity``); the JWT/IdP gate
    consumes ``Authorization: Bearer`` only on routes that declare JWT auth.
    There is NO fallback chain: a device token is never tried against the IdP
    and a JWT is never tried against the device hash — the source states which
    auth a route uses (``apps/core/security/route_auth.py``, the ONE auditable
    declaration table).

    Wire contract preserved (spec-conformant): the published sensors API pins
    ``Authorization: Bearer <device token>`` for device pushes —
    ``apps/sensors/auth.py``, the shipped device client
    ``docker/mqtt_bridge/bridge.py:20`` and RFP-16-ARTEMIS-V5 IoT-1/IoT-2 +
    "per-device bearer tokens" (docs/rfp/RFP-16-ARTEMIS-V5.md:59,72). The
    dedicated ``X-Device-Token`` header alternative is ruled out by that
    pinned contract.

    These tests run the FULL middleware stack (the real seam): the device
    identity is established at ``RBACMiddleware`` and the authenticated
    device's own claim (``sensor.tenant_id``) is what scopes the write.
    """

    def _register_device(self, external_id="eui-seam-0001", tenant="tenant-device"):
        from apps.sensors.services import register_sensor

        return register_sensor(
            tenant_id=tenant,
            external_id=external_id,
            name="Seam probe",
            sensor_type="soil_moisture",
            # Stated test data (identity law): a realm is never invented.
            realm="default",
        )

    @pytest.mark.django_db
    def test_device_token_on_declared_device_route_is_accepted(self, client):
        # The feature the dev-mode bypass used to hide: a device push WORKS
        # through the real seam — accepted ONLY via the real device-auth path.
        sensor, token = self._register_device()
        resp = client.post(
            "/v1/sensors/eui-seam-0001/readings",
            data=json.dumps({"values": {"soil_moisture": 42.0}}),
            content_type="application/json",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert resp.status_code == 201
        # The write is scoped by the AUTHENTICATED device's own claim — no
        # X-Tenant-ID header was ever stated.
        from apps.sensors.models import SensorReading

        row = SensorReading.objects.get(metric="soil_moisture")
        assert row.tenant_id == sensor.tenant_id

    @pytest.mark.django_db
    def test_bad_hash_device_token_is_named_401(self, client):
        sensor, token = self._register_device()
        assert token != "vdt_not-the-token"
        resp = client.post(
            "/v1/sensors/eui-seam-0001/readings",
            data=json.dumps({"values": {"soil_moisture": 1.0}}),
            content_type="application/json",
            headers={"Authorization": "Bearer vdt_not-the-token"},
        )
        assert resp.status_code == 401
        assert "Device authentication failed" in resp.json().get("detail", "")

    @pytest.mark.django_db
    def test_missing_device_token_is_named_401(self, client):
        self._register_device()
        resp = client.post(
            "/v1/sensors/eui-seam-0001/readings",
            data=json.dumps({"values": {"soil_moisture": 1.0}}),
            content_type="application/json",
        )
        assert resp.status_code == 401
        assert "Device authentication required" in resp.json().get("detail", "")

    @pytest.mark.django_db
    def test_device_shaped_token_on_jwt_route_is_jwt_gate_refusal(self, client):
        # NO fallback chain: a device token on a JWT route is refused by the
        # JWT gate — the device-auth path is never tried as a second chance.
        from tests.auth_support import jwks_patched

        self._register_device()
        with jwks_patched():
            resp = client.post(
                "/v1/sensors",
                data=json.dumps(
                    {
                        "external_id": "eui-seam-0002",
                        "name": "Never registered",
                        "sensor_type": "soil_moisture",
                    }
                ),
                content_type="application/json",
                headers={"Authorization": "Bearer vdt_device-shaped-not-a-jwt"},
            )
        assert resp.status_code == 401
        detail = resp.json().get("detail", "")
        assert "Device authentication" not in detail  # no device fallback on a JWT route

    @pytest.mark.django_db
    def test_jwt_on_device_route_is_device_auth_refusal(self, client):
        # NO fallback chain, the other direction: a real, genuinely signed
        # Keycloak JWT on the declared device route is refused by the device
        # hash check — it is never tried against the IdP as a second chance.
        from tests.auth_support import TokenSession, jwks_patched

        self._register_device()
        with jwks_patched():
            headers = TokenSession().headers(
                tenant="tenant-device", roles=("voyant-admin",), bind_context=False
            )
            resp = client.post(
                "/v1/sensors/eui-seam-0001/readings",
                data=json.dumps({"values": {"soil_moisture": 1.0}}),
                content_type="application/json",
                headers=headers,
            )
        assert resp.status_code == 401
        assert "Device authentication failed" in resp.json().get("detail", "")

    @pytest.mark.django_db
    def test_mismatched_tenant_header_on_device_push_is_403(self, client):
        # The JWT-plane mismatch refusal contract extends to the device
        # claim: a stated header is honoured only when it matches the
        # authenticated device's own claim.
        sensor, token = self._register_device(tenant="tenant-device")
        resp = client.post(
            "/v1/sensors/eui-seam-0001/readings",
            data=json.dumps({"values": {"soil_moisture": 1.0}}),
            content_type="application/json",
            headers={
                "Authorization": f"Bearer {token}",
                "X-Tenant-ID": "tenant-other",
            },
        )
        assert resp.status_code == 403
        detail = resp.json().get("detail", "")
        assert "does not match the authenticated device's tenant" in detail
        assert sensor.tenant_id in detail
