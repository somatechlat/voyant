"""Tenant-scoping law for the saved-query surface and SQL metadata (CRACK C2).

The law, asserted here as tests against the real route handlers:

-   a saved query belongs to exactly one tenant — create resolves the tenant
    fail-closed (``X-Tenant-ID``, bound to the principal) and never falls back
    to a shared ``"default"`` namespace;
-   every saved-query read/write (list/get/update/delete/share) filters
    ``tenant_id`` — a query of another tenant is indistinguishable from
    absence (404);
-   ``is_public`` means public *within* the tenant — visible to other users of
    the same tenant, invisible to every other tenant;
-   table metadata (``/tables``) is scoped through the namespace contract —
    one tenant never learns another tenant's table names;
-   a request that states no tenant is refused (400) — never a fallback.

Conventions: ``ninja.testing.TestClient`` + ``X-Tenant-ID`` headers (the
``tests/lineage`` · ``tests/versioning`` shape); principals are bound by
monkeypatching ``apps.sql.api.get_optional_user`` the way
``tests/sql/test_api.py`` already does.
"""

from __future__ import annotations

import pytest
from ninja.testing import TestClient

from apps.core.security.auth import User
from apps.sql import api as sql_api
from apps.sql.api import sql_router
from apps.sql.models import SavedQuery

pytestmark = pytest.mark.django_db

TENANT_A = "tenant-scope-a"
TENANT_B = "tenant-scope-b"


def _user(tenant: str, uid: str) -> User:
    return User(
        user_id=uid,
        email=f"{uid}@example.com",
        username=uid,
        tenant_id=tenant,
        realm="realm-1",
        roles=[],
        permissions=["execute:sql"],
        token="",
    )


def _headers(tenant: str) -> dict[str, str]:
    return {"X-Tenant-ID": tenant}


class _Session:
    """TestClient plus a switchable synthetic principal."""

    def __init__(self, monkeypatch: pytest.MonkeyPatch):
        self._current = {"user": None}
        monkeypatch.setattr(sql_api, "get_optional_user", lambda request: self._current["user"])
        self.client = TestClient(sql_router)

    def as_user(self, user: User) -> _Session:
        self._current["user"] = user
        return self

    def as_tenant(self, tenant: str, uid: str) -> _Session:
        return self.as_user(_user(tenant, uid))

    # Thin verbs so every call states its acting principal's tenant.
    def get(self, path: str, tenant: str | None = None, **kwargs):
        headers = kwargs.pop("headers", None)
        return self.client.get(path, headers=headers or _headers(tenant or ""), **kwargs)

    def post(self, path: str, tenant: str | None = None, **kwargs):
        headers = kwargs.pop("headers", None)
        return self.client.post(path, headers=headers or _headers(tenant or ""), **kwargs)

    def put(self, path: str, tenant: str | None = None, **kwargs):
        headers = kwargs.pop("headers", None)
        return self.client.put(path, headers=headers or _headers(tenant or ""), **kwargs)

    def delete(self, path: str, tenant: str | None = None, **kwargs):
        headers = kwargs.pop("headers", None)
        return self.client.delete(path, headers=headers or _headers(tenant or ""), **kwargs)


@pytest.fixture
def session(monkeypatch: pytest.MonkeyPatch) -> _Session:
    return _Session(monkeypatch)


def _payload(name: str = "q", **overrides):
    body = {"name": name, "description": "", "query_text": "SELECT 1", "is_public": False}
    body.update(overrides)
    return body


def _create(session: _Session, tenant: str, uid: str, **overrides) -> dict:
    session.as_tenant(tenant, uid)
    resp = session.post("/saved", tenant=tenant, json=_payload(**overrides))
    assert resp.status_code == 200, resp.json()
    return resp.json()


# ===========================================================================
# Saved queries — the C2 law
# ===========================================================================


class TestSavedQueryTenantScoping:
    def test_create_binds_row_to_request_tenant_not_default(self, session):
        created = _create(session, TENANT_A, "alice", name="in-a")
        row = SavedQuery.objects.get(id=created["id"])
        assert row.tenant_id == TENANT_A  # never the shared "default" namespace

    def test_query_invisible_to_other_tenant(self, session):
        created = _create(session, TENANT_A, "alice", name="in-a")

        session.as_tenant(TENANT_B, "bob")
        assert session.get("/saved", tenant=TENANT_B).json() == []
        # Cross-tenant reads are indistinguishable from absence.
        assert session.get(f"/saved/{created['id']}", tenant=TENANT_B).status_code == 404

    def test_public_in_tenant_a_invisible_to_tenant_b(self, session):
        created = _create(session, TENANT_A, "alice", name="pub", is_public=True)

        session.as_tenant(TENANT_B, "bob")
        assert session.get("/saved", tenant=TENANT_B).json() == []
        assert session.get(f"/saved/{created['id']}", tenant=TENANT_B).status_code == 404

    def test_public_is_visible_within_tenant_private_is_not(self, session):
        public = _create(session, TENANT_A, "alice", name="pub", is_public=True)
        private = _create(session, TENANT_A, "alice", name="priv", is_public=False)

        session.as_tenant(TENANT_A, "bob")
        listed = session.get("/saved", tenant=TENANT_A).json()
        assert [q["id"] for q in listed] == [public["id"]]
        assert session.get(f"/saved/{public['id']}", tenant=TENANT_A).status_code == 200
        # Another user of the same tenant must not see a private query.
        assert session.get(f"/saved/{private['id']}", tenant=TENANT_A).status_code == 404

        # The owner still sees both.
        session.as_tenant(TENANT_A, "alice")
        assert len(session.get("/saved", tenant=TENANT_A).json()) == 2

    def test_update_cross_tenant_is_404_and_row_unchanged(self, session):
        created = _create(session, TENANT_A, "alice", name="in-a")

        session.as_tenant(TENANT_B, "bob")
        resp = session.put(
            f"/saved/{created['id']}", tenant=TENANT_B, json=_payload(name="hijacked")
        )
        assert resp.status_code == 404
        row = SavedQuery.objects.get(id=created["id"])
        assert row.name == "in-a"

    def test_delete_cross_tenant_is_404_and_row_survives(self, session):
        created = _create(session, TENANT_A, "alice", name="in-a")

        session.as_tenant(TENANT_B, "bob")
        assert session.delete(f"/saved/{created['id']}", tenant=TENANT_B).status_code == 404
        assert SavedQuery.objects.filter(id=created["id"]).exists()

    def test_share_cross_tenant_is_404_and_never_publishes(self, session):
        created = _create(session, TENANT_A, "alice", name="in-a")

        session.as_tenant(TENANT_B, "bob")
        resp = session.post(
            f"/saved/{created['id']}/share",
            tenant=TENANT_B,
            json={"workspace_id": "ws-1", "user_ids": ["mallory"]},
        )
        assert resp.status_code == 404
        row = SavedQuery.objects.get(id=created["id"])
        assert row.is_public is False
        assert row.shared_with == []

    def test_no_tenant_request_is_refused_never_default(self, session):
        session.as_user(_user("tenant-scope-x", "alice"))
        # No X-Tenant-ID at all: every saved-query verb refuses (400),
        # never scopes to a fallback namespace.
        resp = session.client.post("/saved", json=_payload())
        assert resp.status_code == 400
        assert "X-Tenant-ID" in resp.json()["detail"]
        assert session.client.get("/saved").status_code == 400
        assert SavedQuery.objects.count() == 0

    def test_blank_tenant_is_refused(self, session):
        resp = session.client.get("/saved", headers={"X-Tenant-ID": "   "})
        assert resp.status_code == 400
        assert "X-Tenant-ID" in resp.json()["detail"]


# ===========================================================================
# SQL metadata (/tables, /tables/{table}/columns) — unscoped-by-omission sweep
# ===========================================================================


class _TrinoStub:
    """Canned Trino metadata: table names are tenant-owned (PREFIX contract)."""

    schema = "analytics"

    def get_tables(self, schema: str | None = None) -> list[str]:
        return ["t1_orders", "t2_orders", "t1_events"]

    def get_columns(self, table: str, schema: str | None = None) -> list[dict]:
        return [{"name": "id", "type": "bigint"}]


@pytest.fixture
def trino_stub(monkeypatch: pytest.MonkeyPatch):
    stub = _TrinoStub()
    monkeypatch.setattr(sql_api, "get_trino_client", lambda: stub)
    return stub


class TestSqlMetadataTenantScope:
    def test_list_tables_shows_only_own_namespace(self, session, trino_stub):
        session.as_tenant("t1", "alice")
        assert session.get("/tables", tenant="t1").json()["tables"] == [
            "t1_orders",
            "t1_events",
        ]
        session.as_tenant("t2", "bob")
        assert session.get("/tables", tenant="t2").json()["tables"] == ["t2_orders"]

    def test_get_columns_refuses_foreign_table(self, session, trino_stub):
        session.as_tenant("t1", "alice")
        assert session.get("/tables/t2_orders/columns", tenant="t1").status_code == 403
        assert session.get("/tables/t1_orders/columns", tenant="t1").status_code == 200

    def test_metadata_endpoints_refuse_without_tenant(self, session, trino_stub):
        assert session.client.get("/tables").status_code == 400
        assert session.client.get("/tables/t1_orders/columns").status_code == 400
