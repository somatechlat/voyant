"""VOY-ARCH-LAW-00 (tenant-fallback purge, wave P0 lane P0-A) — admin panel tests.

``get_tenant_id(request) or "default"`` is gone from the admin write paths:
a request without a tenant identity is REFUSED with a named reason (400) and
never stamped onto a shared default tenant.
"""

from __future__ import annotations

import json

import pytest
from django.test import Client

from tests.auth_support import TokenSession, jwks_patched

pytestmark = pytest.mark.django_db

TENANT = "tenant-admin-nofallback"

#: Real RS256 identity (VOY-ARCH-LAW-00, P0-E test sweep): the bare
#: X-Tenant-ID header-trust convention is gone — requests authenticate with a
#: genuinely signed, genuinely validated token.
_TOKENS = TokenSession()


@pytest.fixture(autouse=True)
def _real_identity_boundary():
    with jwks_patched():
        yield
        _TOKENS.unbind()


def _identity(tenant: str) -> dict[str, str]:
    return _TOKENS.headers(tenant=tenant, uid=f"u-{tenant}", bind_context=False)


def _post(client: Client, path: str, payload: dict, tenant: str | None = None):
    headers = _identity(tenant) if tenant else {}
    return client.post(
        path,
        data=json.dumps(payload),
        content_type="application/json",
        headers=headers,
    )


class TestCreateSourceTenantRequired:
    _payload = {
        "name": "src",
        "source_type": "postgres",
        "connection_config": {"host": "db"},
    }

    def test_create_source_without_tenant_is_refused_with_named_reason(self):
        # Seam FIXED at the wave gate (lead): the named refusal is RECEIPTED
        # as JSON at the governance middleware seam (400 + verbatim reason) —
        # no raw-escape 500 at the WSGI boundary. The refusal VALUE is
        # unchanged from P0-A's contract (named 400, both remedies named).
        client = Client()
        resp = _post(client, "/v1/admin/sources", self._payload)
        assert resp.status_code == 400
        detail = resp.json().get("detail", "")
        assert "Tenant identity required" in detail
        assert "X-Tenant-ID" in detail

    def test_create_source_with_tenant_stamps_the_bound_tenant(self):
        client = Client()
        resp = _post(client, "/v1/admin/sources", self._payload, tenant=TENANT)
        assert resp.status_code == 200
        assert resp.json()["tenant_id"] == TENANT
        assert resp.json()["tenant_id"] != "default"


class TestIndexDocumentTenantRequired:
    def test_index_without_tenant_is_refused_before_any_storage(self):
        # The refusal fires before the vector store / embedding services are
        # touched: an unscoped request never reaches Milvus. (Same receipted
        # seam surface as above — named 400 with the verbatim reason.)
        client = Client()
        resp = _post(client, "/v1/admin/search/index", {"text": "hello"})
        assert resp.status_code == 400
        detail = resp.json().get("detail", "")
        assert "Tenant identity required" in detail
        assert "X-Tenant-ID" in detail
