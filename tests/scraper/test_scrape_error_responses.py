"""Error-path response tests for the v1 scrape execution endpoints.

Regression coverage for the latent django-ninja response-schema bug: when a
handler returns a status code that is not declared in its ``response=`` map,
django-ninja raises ``ConfigError`` ("Schema for status ... is not set")
which surfaces as HTTP 500 — the intended 4xx/5xx response is lost. Each
endpoint below declares its error statuses so the structured error body is
actually returned.
"""

from __future__ import annotations

import json

import pytest
from django.test import Client

from tests.auth_support import TokenSession, jwks_patched

BASE = "/v1/scrape"
TENANT = "tenant-a-scrape-errors"

pytestmark = pytest.mark.django_db

#: Real RS256 identity (VOY-ARCH-LAW-00): the bare X-Tenant-ID header-trust
#: convention is gone — every request authenticates with a genuinely signed,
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


def _post(client, path, payload):
    return client.post(
        path,
        data=json.dumps(payload),
        content_type="application/json",
        headers=_identity(TENANT),
    )


class TestScrapeErrorResponses:
    def test_start_scrape_blocked_url_returns_400_not_500(self):
        """SSRF-blocked URL must surface as the intended 400 with the reason."""
        client = Client()
        resp = _post(
            client,
            f"{BASE}/start",
            {"urls": ["http://169.254.169.254/latest/meta-data/"]},
        )
        assert resp.status_code == 400, resp.content
        body = resp.json()
        assert "SSRF" in body["error"]

    def test_extract_invalid_html_returns_400_not_500(self):
        client = Client()
        resp = _post(client, f"{BASE}/extract", {"html": "", "selectors": {}})
        assert resp.status_code == 400, resp.content
        assert resp.json()["error"]

    def test_transcribe_disabled_returns_503_not_500(self):
        """Transcription is disabled by default and must answer 503."""
        client = Client()
        resp = _post(
            client,
            f"{BASE}/transcribe",
            {"media_url": "https://example.com/audio.mp3"},
        )
        assert resp.status_code == 503, resp.content
        assert resp.json()["error_code"] == "TRANSCRIPTION_DISABLED"
