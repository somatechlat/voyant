"""Route-resolution tests for the scraper v2 API.

Regression coverage for the route-order shadowing bug: ``POST
/v1/scraper/v2/fingerprints/generate`` used to resolve to the earlier
``/fingerprints/{fingerprint_id}`` URL pattern and always return 405 Method
Not Allowed. django-ninja registers one URL pattern per path in registration
order, and the matched path's view answers 405 when it has no operation for
the request method — so a literal path must be registered before the
parameterised path that would capture its last segment.
"""

from __future__ import annotations

import uuid

import pytest
from django.test import Client
from django.urls import resolve

from tests.auth_support import TokenSession, jwks_patched

BASE = "/v1/scraper/v2"
TENANT = "tenant-a-routes"

#: Real RS256 identity (VOY-ARCH-LAW-00): the bare X-Tenant-ID header-trust
#: convention is gone — the request authenticates with a genuinely signed,
#: genuinely validated token whose tenant claim matches its header.
_TOKENS = TokenSession()


@pytest.fixture(autouse=True)
def _real_identity_boundary():
    """The IdP key-document stand-in is active for every test here; minted
    principals are unbound at teardown (tests/auth_support.py)."""
    with jwks_patched():
        yield
        _TOKENS.unbind()


def _identity(tenant: str) -> dict[str, str]:
    return _TOKENS.headers(tenant=tenant, uid=f"u-{tenant}", bind_context=False)


# Every key of the generate payload: the declared FingerprintGeneratedSchema
# and the handler's returned dict must match exactly (nothing stripped,
# nothing undeclared).
GENERATED_KEYS = {
    "id",
    "user_agent",
    "viewport_width",
    "viewport_height",
    "webgl_vendor",
    "webgl_renderer",
    "platform",
    "languages",
    "hardware_concurrency",
    "device_memory",
    "color_depth",
    "pixel_depth",
    "device_pixel_ratio",
    "canvas_noise_seed",
    "audio_noise_seed",
    "created_at",
    "updated_at",
}

pytestmark = pytest.mark.django_db


def test_generate_resolves_to_literal_path_not_id_parameter():
    """The literal /fingerprints/generate path must win over {fingerprint_id}."""
    match = resolve(f"{BASE}/fingerprints/generate")
    assert match.route.endswith("fingerprints/generate")
    assert "fingerprint_id" not in match.route


def test_detail_paths_still_resolve_to_id_parameter():
    """The reordering must not break the parameterised detail routes."""
    match = resolve(f"{BASE}/fingerprints/{uuid.uuid4()}")
    assert "fingerprint_id" in match.route


def test_generate_endpoint_is_reachable_and_not_405():
    """POST .../fingerprints/generate must reach the generate endpoint."""
    from apps.scraper.models import ScrapeFingerprint

    client = Client()
    resp = client.post(
        f"{BASE}/fingerprints/generate",
        headers=_identity(TENANT),
    )
    assert resp.status_code != 405, "generate route is still shadowed (405)"
    assert resp.status_code == 201, resp.content

    body = resp.json()
    assert body["id"]
    assert body["user_agent"]
    assert body["viewport_width"] > 0
    assert body["viewport_height"] > 0

    # The declared 201 response schema must match the returned payload
    # exactly: every key is declared (nothing silently stripped).
    assert set(body) == GENERATED_KEYS

    # The generated fingerprint is persisted under the caller's tenant.
    fp = ScrapeFingerprint.objects.get(id=body["id"])
    assert fp.tenant_id == TENANT
