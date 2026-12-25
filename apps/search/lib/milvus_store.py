"""
Milvus-backed vector store — the sole vector storage engine for Voyant.

Production-grade vector storage with hybrid search (dense + sparse),
tenant isolation via partition keys, and resilient connection management.

No fallback. No legacy JSON store. Milvus is the only backend.
"""

from __future__ import annotations

import logging
import time
from dataclasses import dataclass, field
from typing import Any

from pymilvus import (
    CollectionSchema,
    DataType,
    FieldSchema,
    MilvusClient,
    MilvusException,
)
from pymilvus.client.types import ConsistencyLevel

logger = logging.getLogger(__name__)

_COLLECTION_NAME = "voyant_documents"
_DENSE_DIM = 1536

# ---------------------------------------------------------------------------
# Data types
# ---------------------------------------------------------------------------


@dataclass
class VectorItem:
    """A single document in the vector store."""

    id: str
    vector: list[float]
    metadata: dict[str, Any] = field(default_factory=dict)


# ---------------------------------------------------------------------------
# Schema
# ---------------------------------------------------------------------------

_FIELDS = [
    FieldSchema(name="id", dtype=DataType.INT64, is_primary=True, auto_id=True),
    FieldSchema(name="doc_id", dtype=DataType.VARCHAR, max_length=256),
    FieldSchema(
        name="tenant_id",
        dtype=DataType.VARCHAR,
        max_length=64,
        is_partition_key=True,
    ),
    FieldSchema(name="realm", dtype=DataType.VARCHAR, max_length=64),
    FieldSchema(name="content", dtype=DataType.VARCHAR, max_length=65535),
    FieldSchema(name="embedding", dtype=DataType.FLOAT_VECTOR, dim=_DENSE_DIM),
    FieldSchema(name="sparse_embedding", dtype=DataType.SPARSE_FLOAT_VECTOR),
    FieldSchema(name="metadata", dtype=DataType.JSON),
    FieldSchema(name="source_type", dtype=DataType.VARCHAR, max_length=32),
    FieldSchema(name="created_at", dtype=DataType.INT64),
]

_SCHEMA = CollectionSchema(
    _FIELDS,
    description="Voyant semantic search documents with hybrid vectors",
    enable_dynamic_field=False,
)


# ---------------------------------------------------------------------------
# Resilient Milvus client
# ---------------------------------------------------------------------------


class _MilvusConnection:
    """Lazy, resilient Milvus connection manager."""

    def __init__(self, *, uri: str | None = None) -> None:
        self._client: MilvusClient | None = None
        self._last_fail: float = 0.0
        self._backoff: float = 1.0
        # Optional endpoint override (constructor injection). Production leaves
        # this None so the endpoint comes from settings; resilience tests inject
        # an unreachable URI to drive real connection-failure paths deterministically,
        # independent of whether a live Milvus happens to be running.
        self._uri = uri

    def _settings(self) -> dict[str, Any]:
        # Delayed import so Django settings are ready.
        from apps.core.config import get_settings

        s = get_settings()
        # https:// = gRPC TLS (the deployed stack runs tlsMode=1). An explicit
        # http:// MILVUS_URI is the plaintext opt-out; the default is TLS.
        uri = self._uri or (s.milvus_uri or f"https://{s.milvus_host}:{s.milvus_port}")
        # The Milvus database name is EXPLICIT config (MILVUS_DB_NAME, declared
        # default "voyant" in apps/core/config_services.py) — never a sink
        # fallback to the engine's built-in "default" database. An empty
        # override is refused loudly instead of being guessed (VOY-ARCH-LAW-00).
        if not s.milvus_db_name:
            raise MilvusException(
                message=(
                    "MILVUS_DB_NAME is empty: refusing to guess a Milvus "
                    "database name (declared config default is 'voyant')"
                )
            )
        cfg: dict[str, Any] = {
            "uri": uri,
            "token": s.milvus_token or None,
            "db_name": s.milvus_db_name,
            "auto_create": s.milvus_auto_create,
        }
        if uri.startswith("https://"):
            from apps.core.lib.transport import milvus_tls_kwargs

            cfg["tls"] = milvus_tls_kwargs(uri)
        return cfg

    def client(self) -> MilvusClient:
        """Return a live MilvusClient, reconnecting if necessary."""
        if self._client is not None:
            try:
                _ = self._client.list_collections()
                self._backoff = 1.0
                return self._client
            except Exception:
                self._client = None

        cfg = self._settings()
        now = time.time()
        if now - self._last_fail < self._backoff:
            raise MilvusException(message=f"Milvus connection cooling down ({self._backoff:.1f}s)")

        try:
            self._client = MilvusClient(
                uri=cfg["uri"],
                token=cfg["token"],
                db_name=cfg["db_name"],
                **(cfg.get("tls") or {}),
            )
            # Heartbeat
            _ = self._client.list_collections()
            self._backoff = 1.0
            logger.info("Milvus connected: %s", cfg["uri"])
            return self._client
        except Exception as exc:
            self._last_fail = time.time()
            self._backoff = min(self._backoff * 2, 30.0)
            raise MilvusException(
                message=f"Milvus connection failed ({cfg['uri']}): {exc}"
            ) from exc

    def ensure_collection(self, *, load_timeout: float = 30.0) -> None:
        """Create the collection and indexes if needed, and ensure it is loaded.

        Milvus only serves searches against a *loaded* collection; a freshly
        created or freshly ingested one otherwise lingers in a "recovering"
        state and search fails. Ensuring it is loaded is readiness, not a
        fallback.

        The load is strictly bounded: pymilvus' ``load_collection(timeout=...)``
        both submits the load and waits for it to reach the loaded state,
        raising when it does not within the timeout. A collection that can never
        load (e.g. corrupt segment metadata referencing missing objects) fails
        loudly here instead of hanging every subsequent search.
        """
        client = self.client()
        if not client.has_collection(_COLLECTION_NAME):
            cfg = self._settings()
            if not cfg["auto_create"]:
                raise MilvusException(
                    message=f"Collection '{_COLLECTION_NAME}' does not exist and auto_create=False"
                )

            index_params = client.prepare_index_params()
            index_params.add_index(
                field_name="embedding",
                index_type="HNSW",
                metric_type="COSINE",
                M=16,
                efConstruction=256,
            )
            index_params.add_index(
                field_name="sparse_embedding",
                index_type="SPARSE_INVERTED_INDEX",
                metric_type="IP",
                drop_ratio_build=0.2,
            )

            client.create_collection(
                collection_name=_COLLECTION_NAME,
                schema=_SCHEMA,
                index_params=index_params,
                consistency_level=ConsistencyLevel.Strong,
            )
            logger.info("Created Milvus collection '%s'", _COLLECTION_NAME)

        try:
            client.load_collection(_COLLECTION_NAME, timeout=load_timeout)
        except Exception as exc:
            raise MilvusException(
                message=(
                    f"Collection '{_COLLECTION_NAME}' failed to load within "
                    f"{load_timeout}s — it may reference missing/corrupt segments: {exc}"
                )
            ) from exc


_CONN = _MilvusConnection()


# ---------------------------------------------------------------------------
# Public VectorStore
# ---------------------------------------------------------------------------


class VectorStore:
    """
    Milvus 2.4+ vector store with hybrid search (dense + sparse),
    tenant isolation via partition key, and auto-reconnection.
    """

    def __init__(self, *, conn: _MilvusConnection | None = None) -> None:
        self._conn = conn if conn is not None else _CONN
        self._conn.ensure_collection()

    # -- CRUD ----------------------------------------------------------------

    def add(
        self,
        id: str,
        vector: list[float],
        metadata: dict[str, Any] | None = None,
        sparse_vector: dict[int, float] | None = None,
    ) -> None:
        """Insert or upsert a document.

        Identity law (VOY-ARCH-LAW-00 §7): index metadata is an access
        boundary. The document's stated claims are the source — an
        unattributed document (blank tenant or realm) is REFUSED with a
        named reason and never indexed; a stated identity proceeds verbatim.
        ``ValueError`` is the surface's input-error type (surfaced as a named
        400 by ``apps/search/api.py``).
        """
        meta = metadata or {}
        tenant_id = meta.get("tenant_id") or ""
        if not str(tenant_id).strip():
            raise ValueError(
                "identity required: state the caller's tenant claim; tenant_id is never invented"
            )
        realm = meta.get("realm") or ""
        if not str(realm).strip():
            raise ValueError(
                "identity required: state the caller's realm claim; realm is never invented"
            )
        row: dict[str, Any] = {
            "doc_id": id,
            "tenant_id": str(tenant_id),
            "realm": str(realm),
            "content": str(meta.get("text_preview", ""))[:65535],
            "embedding": vector,
            "sparse_embedding": sparse_vector or {},
            "metadata": meta,
            "source_type": str(meta.get("source_type", "unknown")),
            "created_at": int(time.time()),
        }
        client = self._conn.client()
        # The Milvus primary key `id` is auto-generated (auto_id=True), so a
        # row-based upsert cannot address an existing row by the logical key
        # `doc_id`. Upsert semantics are expressed as delete-by-doc_id + insert:
        # idempotent, one code path, and no masked fallback. All reads key on
        # `doc_id` (get/search/delete).
        client.delete(
            collection_name=_COLLECTION_NAME,
            filter=f'doc_id == "{id}"',
        )
        client.insert(collection_name=_COLLECTION_NAME, data=[row])

    def get(self, id: str) -> VectorItem | None:
        client = self._conn.client()
        results = client.query(
            collection_name=_COLLECTION_NAME,
            filter=f'doc_id == "{id}"',
            output_fields=["doc_id", "embedding", "metadata"],
            limit=1,
        )
        if not results:
            return None
        r = results[0]
        return VectorItem(
            id=r.get("doc_id", ""),
            vector=r.get("embedding", []),
            metadata=r.get("metadata", {}),
        )

    def delete(self, id: str, tenant_id: str | None = None) -> None:
        """Delete by doc_id with optional tenant verification."""
        expr_parts = [f'doc_id == "{id}"']
        if tenant_id:
            expr_parts.append(f'tenant_id == "{tenant_id}"')
        expr = " and ".join(expr_parts)
        self._conn.client().delete(collection_name=_COLLECTION_NAME, filter=expr)

    # -- Search --------------------------------------------------------------

    def search(
        self,
        query_vector: list[float],
        k: int = 5,
        filter_metadata: dict[str, Any] | None = None,
        query_sparse_vector: dict[int, float] | None = None,
    ) -> list[tuple[VectorItem, float]]:
        """
        Hybrid search using dense + sparse vectors with weighted RRF merge.

        Identity law (VOY-ARCH-LAW-00 §7): the tenant scoping key of a query
        filter is an access boundary — it must be the caller's stated claim
        or the query is REFUSED with a named reason (never a default scope,
        which would read another tenant's partition). A stated ``realm``
        filter narrows verbatim; its absence means the caller scoped within
        its stated tenant only (no realm constraint stated — never an
        invented one).
        """
        filters = filter_metadata or {}
        tenant_id = filters.get("tenant_id") or ""
        if not str(tenant_id).strip():
            raise ValueError(
                "identity required: state the caller's tenant claim; tenant_id is never invented"
            )
        realm = filters.get("realm")

        expr_parts = [f'tenant_id == "{tenant_id}"']
        if realm:
            expr_parts.append(f'realm == "{realm}"')
        expr = " and ".join(expr_parts)

        client = self._conn.client()

        def _search(
            data: Any, anns_field: str, metric_type: str, search_params: dict[str, Any]
        ) -> dict[str, tuple[VectorItem, float]]:
            raw = client.search(
                collection_name=_COLLECTION_NAME,
                data=[data],
                anns_field=anns_field,
                search_params=search_params,
                limit=k * 2,
                filter=expr,
                output_fields=["doc_id", "embedding", "metadata"],
                consistency_level=ConsistencyLevel.Strong,
            )
            out: dict[str, tuple[VectorItem, float]] = {}
            for query_result in raw:
                for hit in query_result:
                    entity_data = hit.get("entity", hit)
                    if not isinstance(entity_data, dict):
                        continue
                    score = float(hit.get("distance", 0.0) or 0.0)
                    doc_id = entity_data.get("doc_id", "")
                    if doc_id:
                        out[doc_id] = (
                            VectorItem(
                                id=doc_id,
                                vector=entity_data.get("embedding", []),
                                metadata=entity_data.get("metadata", {}),
                            ),
                            score,
                        )
            return out

        dense_results = _search(
            data=query_vector,
            anns_field="embedding",
            metric_type="COSINE",
            search_params={"metric_type": "COSINE", "params": {"ef": 64}},
        )

        sparse_results: dict[str, tuple[VectorItem, float]] = {}
        if query_sparse_vector:
            sparse_results = _search(
                data=query_sparse_vector,
                anns_field="sparse_embedding",
                metric_type="IP",
                search_params={
                    "metric_type": "IP",
                    "params": {"drop_ratio_search": 0.2},
                },
            )

        # Weighted RRF merge
        merged: dict[str, float] = {}
        DENSE_WEIGHT = 0.7
        SPARSE_WEIGHT = 0.3
        RRF_K = 60

        for rank, (doc_id, _) in enumerate(dense_results.items(), start=1):
            merged[doc_id] = merged.get(doc_id, 0.0) + DENSE_WEIGHT / (RRF_K + rank)
        for rank, (doc_id, _) in enumerate(sparse_results.items(), start=1):
            merged[doc_id] = merged.get(doc_id, 0.0) + SPARSE_WEIGHT / (RRF_K + rank)

        all_items = {**dense_results, **sparse_results}
        sorted_ids = sorted(merged.keys(), key=lambda d: merged[d], reverse=True)

        output: list[tuple[VectorItem, float]] = []
        for doc_id in sorted_ids[:k]:
            item, _ = all_items[doc_id]
            output.append((item, merged[doc_id]))
        return output


# ---------------------------------------------------------------------------
# Global singleton
# ---------------------------------------------------------------------------

_store: VectorStore | None = None


def get_vector_store() -> VectorStore:
    global _store
    if _store is None:
        _store = VectorStore()
    return _store
