"""VOY-ARCH-LAW-00 identity law — search index metadata and query scoping.

Index metadata is an access boundary: the document's stated claims are the
source and an unattributed document is REFUSED (never indexed under an
invented ``"default"`` tenant/realm). Query scoping keys follow the same law.
"""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from apps.search.lib.milvus_store import VectorStore

TENANT_REFUSAL = "identity required: state the caller's tenant claim; tenant_id is never invented"
REALM_REFUSAL = "identity required: state the caller's realm claim; realm is never invented"


class _StubClient:
    def __init__(self) -> None:
        self.inserts: list[dict] = []
        self.deletes: list[dict] = []
        self.searches: list[dict] = []

    def delete(self, **kwargs):
        self.deletes.append(kwargs)

    def insert(self, **kwargs):
        self.inserts.append(kwargs)

    def search(self, **kwargs):
        self.searches.append(kwargs)
        return []


class _StubConn:
    """Duck-typed connection double — records writes and counts client() calls."""

    def __init__(self) -> None:
        self.client_calls = 0
        self._client = _StubClient()

    def ensure_collection(self) -> None:
        return None

    def client(self):
        self.client_calls += 1
        return self._client


@pytest.fixture()
def conn():
    return _StubConn()


class TestIndexWriteBoundary:
    """An unattributed document is never indexed; a stated one is verbatim."""

    def test_write_refuses_missing_tenant_before_touching_the_store(self, conn):
        store = VectorStore(conn=conn)
        with pytest.raises(ValueError, match=TENANT_REFUSAL):
            store.add("doc-1", [0.1], metadata={"realm": "realm-beta", "text": "x"})
        assert conn.client_calls == 0
        assert conn._client.inserts == []

    def test_write_refuses_blank_tenant(self, conn):
        store = VectorStore(conn=conn)
        with pytest.raises(ValueError, match=TENANT_REFUSAL):
            store.add("doc-1", [0.1], metadata={"tenant_id": "", "realm": "realm-beta"})
        assert conn._client.inserts == []

    def test_write_refuses_missing_realm(self, conn):
        store = VectorStore(conn=conn)
        with pytest.raises(ValueError, match=REALM_REFUSAL):
            store.add("doc-1", [0.1], metadata={"tenant_id": "tenant-alpha"})
        assert conn.client_calls == 0
        assert conn._client.inserts == []

    def test_stated_identity_proceeds_verbatim(self, conn):
        store = VectorStore(conn=conn)
        store.add(
            "doc-1",
            [0.1],
            metadata={"tenant_id": "tenant-alpha", "realm": "realm-beta", "text": "x"},
        )
        assert len(conn._client.inserts) == 1
        row = conn._client.inserts[0]["data"][0]
        assert row["tenant_id"] == "tenant-alpha"  # VERBATIM
        assert row["realm"] == "realm-beta"  # VERBATIM


class TestQueryBoundary:
    """The query scoping key is the caller's stated claim or the query is refused."""

    def test_query_refuses_missing_tenant_without_touching_the_store(self, conn):
        store = VectorStore(conn=conn)
        with pytest.raises(ValueError, match=TENANT_REFUSAL):
            store.search([0.1], k=1, filter_metadata={"realm": "realm-beta"})
        assert conn.client_calls == 0

    def test_query_refuses_blank_tenant(self, conn):
        store = VectorStore(conn=conn)
        with pytest.raises(ValueError, match=TENANT_REFUSAL):
            store.search([0.1], k=1, filter_metadata={"tenant_id": "  "})
        assert conn.client_calls == 0

    def test_stated_scope_proceeds_verbatim(self, conn):
        store = VectorStore(conn=conn)
        store.search(
            [0.1],
            k=1,
            filter_metadata={"tenant_id": "tenant-alpha", "realm": "realm-beta"},
        )
        assert conn._client.searches
        expr = conn._client.searches[0]["filter"]
        assert 'tenant_id == "tenant-alpha"' in expr  # VERBATIM
        assert 'realm == "realm-beta"' in expr  # VERBATIM


class TestApiCallerResolution:
    """apps/search/api.py threads the chain: (a) the document's stated realm,
    (b) else the principal's stated realm claim — the store refuses blank."""

    @staticmethod
    def _call_index(monkeypatch, metadata: dict | None):
        from apps.search import api as search_api

        added: dict = {}

        class _RecordingStore:
            def add(self, *, id, vector, metadata, sparse_vector):
                added.update(metadata)

        monkeypatch.setattr(search_api, "get_tenant_id", lambda request: "tenant-alpha")
        monkeypatch.setattr(search_api, "get_vector_store", lambda: _RecordingStore())
        monkeypatch.setattr(
            search_api,
            "get_embedding_extractor",
            lambda **kwargs: SimpleNamespace(
                embed=lambda texts: SimpleNamespace(embeddings=[[0.1, 0.2]], dimensions=2)
            ),
        )
        monkeypatch.setattr(
            search_api, "get_sparse_embedder", lambda: SimpleNamespace(embed=lambda texts: [{}])
        )

        request = SimpleNamespace(auth=SimpleNamespace(realm="realm-beta"))
        payload = search_api.IndexRequest(text="hello world", metadata=metadata)
        search_api.index_item(request, payload)
        return added

    def test_unstated_realm_threads_the_principal_claim(self, monkeypatch):
        added = self._call_index(monkeypatch, {"category": "tech"})
        assert added["realm"] == "realm-beta"  # (b) stated claim, verbatim
        assert added["tenant_id"] == "tenant-alpha"

    def test_stated_realm_wins_verbatim(self, monkeypatch):
        added = self._call_index(monkeypatch, {"realm": "realm-stated"})
        assert added["realm"] == "realm-stated"  # (a) caller's stated value, VERBATIM
