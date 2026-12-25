"""
E2E test conftest — full HTTP stack, Django Ninja test client.

Provides a plain test client and helper headers. There is no auth bypass
(VOY-ARCH-LAW-00): every guarded endpoint enforces real JWT auth in tests
exactly as in production. Callers must either present a genuinely signed
token (the ``signed_token_env`` RS256 fixture pattern in
tests/unit/core/test_tenant_no_fallback.py) or assert the named 401/403
refusal.
"""

import pytest


@pytest.fixture
def api_client(client):
    """Django test client (full middleware stack, no special posture)."""
    return client


@pytest.fixture
def auth_headers():
    """Standard request headers.

    The bearer token below is a placeholder that MUST be replaced by a real
    signed token; a request carrying it to a guarded endpoint is refused
    (401) — that refusal is the correct, tested behavior, not a bypass.
    """
    return {
        "HTTP_AUTHORIZATION": "Bearer test-token",
        "CONTENT_TYPE": "application/json",
    }
