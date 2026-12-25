"""
Capsule API Tests.

Tests Ninja REST endpoints using REAL models — no fakes, no mocks.
DB-dependent tests skip when PostgreSQL is offline.
"""

from __future__ import annotations

import socket

import pytest
from django.test import Client
from ninja.errors import HttpError

# --- Check DB availability at import time (no ORM connection needed) ---
DB_AVAILABLE = False
_db_host = "localhost"
_db_port = 45432
try:
    _sock = socket.create_connection((_db_host, _db_port), timeout=1)
    _sock.close()
    DB_AVAILABLE = True
except OSError:
    # DB not reachable — DB-backed tests are skipped via the DB_AVAILABLE
    # marker, so the degradation is visible in the test report.
    DB_AVAILABLE = False


@pytest.fixture
def client():
    return Client()


def _assert_request_refused(call):
    """Assert the law: the request FAILS and returns no data.

    The named tenant-identity refusal (VOY-ARCH-LAW-00) may surface either as
    a raised ``HttpError`` (today: it escapes the Django middleware) or as an
    HTTP error response (once the auth boundary maps it). Both are the law —
    a failure; what is forbidden is a successful, tenant-scoped answer.
    """
    try:
        response = call()
    except HttpError as exc:
        assert exc.status_code >= 400
        assert exc.message
        return
    assert response.status_code >= 400


@pytest.mark.skipif(not DB_AVAILABLE, reason="Database unavailable")
@pytest.mark.django_db(transaction=True)
class TestCapsuleRegistryAPI:
    def test_list_registry_without_identity_is_refused(self, client):
        # VOY-ARCH-LAW-00 (no fallbacks): a request with no authenticated
        # principal is REFUSED with a named reason — the former local-dev
        # fabricated principal (tenant "default") is gone, so there is no
        # identity to scope a registry listing to. The empty-registry listing
        # itself is covered at service level (tests/capsules/test_registry.py).
        # The request must FAIL — never return a registry listing scoped to
        # an invented tenant. The named refusal is raised at the auth/tenant
        # boundary (400 "Tenant identity required…") before any capsule data
        # is read; its exact HTTP mapping is owned by that boundary (an
        # HttpError escaping Django middleware currently surfaces as an
        # unhandled exception), so assert the law — failure, no data — not
        # one boundary's status code.
        _assert_request_refused(lambda: client.get("/v1/capsules/registry", secure=True))


@pytest.mark.skipif(not DB_AVAILABLE, reason="Database unavailable")
@pytest.mark.django_db(transaction=True)
class TestCapsuleImportExportAPI:
    def test_import_endpoint(self, client):
        # Import requires auth (voyant-engineer role). Enforcement is now
        # unconditional (VOY-ARCH-LAW-00) — the former `_auth_disabled()`
        # switch is gone, so the real require_role() path rejects a request
        # with no token in every environment.
        payload = {
            "capsule": {
                "name": "imported-capsule",
                "version": "1.0.0",
                "tenant": "test",
                "soul": {"system_prompt": "test"},
                "body": {"capsule_type": "voyant.intelligence_recipe"},
            }
        }
        # With enforcement unconditional and no token, the boundary must
        # refuse before any capsule is imported — the request FAILS with a
        # named refusal; nothing is created.
        _assert_request_refused(
            lambda: client.post(
                "/v1/capsules/import",
                data=payload,
                content_type="application/json",
                secure=True,
            )
        )
