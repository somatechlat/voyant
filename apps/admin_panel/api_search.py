"""
Admin panel endpoints — search index, scraper jobs & tenants.

Extracted from api.py (650-line structural split — definitions moved
byte-verbatim; only module-level glue differs).
"""

from __future__ import annotations

from ninja.errors import HttpError

from apps.admin_panel.api_base import admin_router
from apps.admin_panel.schemas import (
    ScraperJobListItem,
    SearchIndexItem,
    SearchIndexRequest,
    TenantInfo,
)

# ── Search Index ─────────────────────────────────────────────────────────────


@admin_router.post("/search/index", response=dict)
def index_document(request, payload: SearchIndexRequest):
    """Index a document for semantic search."""
    import uuid

    from apps.core.security.tenant_binding import require_request_tenant
    from apps.search.lib.embeddings import get_embedding_extractor, get_sparse_embedder
    from apps.search.lib.milvus_store import get_vector_store

    # The write is tenant-scoped via the verified binding; an unscoped request
    # is refused (400, named reason) — never indexed under a default tenant.
    tenant_id = require_request_tenant(request)
    store = get_vector_store()
    dense = get_embedding_extractor(model="dense", dimensions=1536)
    sparse = get_sparse_embedder()

    dense_vec = dense.embed([payload.text])
    if not dense_vec.embeddings:
        raise HttpError(400, "Embedding extraction failed")

    sparse_vec = sparse.embed([payload.text])[0]
    item_id = payload.item_id or str(uuid.uuid4())
    metadata = payload.metadata or {}
    metadata["tenant_id"] = tenant_id
    metadata["text_preview"] = payload.text[:200]

    store.add(
        id=item_id,
        vector=dense_vec.embeddings[0],
        metadata=metadata,
        sparse_vector=sparse_vec,
    )
    return {"id": item_id, "status": "indexed"}


@admin_router.get("/search/query", response=list[SearchIndexItem])
def search_index(request, q: str, limit: int = 10):
    """Search the vector index."""
    from apps.search.lib.embeddings import get_embedding_extractor, get_sparse_embedder
    from apps.search.lib.milvus_store import get_vector_store

    store = get_vector_store()
    dense = get_embedding_extractor(model="dense", dimensions=1536)
    sparse = get_sparse_embedder()

    dense_vec = dense.embed([q])
    if not dense_vec.embeddings:
        return []

    sparse_vec = sparse.embed([q])[0]
    results = store.search(
        query_vector=dense_vec.embeddings[0],
        k=limit,
        query_sparse_vector=sparse_vec,
    )

    return [
        SearchIndexItem(
            id=item.id,
            score=round(score, 6),
            metadata=item.metadata,
            text_preview=item.metadata.get("text_preview", "")[:200],
        )
        for item, score in results
    ]


@admin_router.delete("/search/{item_id}")
def delete_index_item(request, item_id: str):
    """Delete an item from the search index."""
    from apps.search.lib.milvus_store import get_vector_store

    store = get_vector_store()
    store.delete(item_id)
    return {"status": "deleted", "id": item_id}


# ── Scraper ──────────────────────────────────────────────────────────────────


@admin_router.get("/scraper/jobs", response=list[ScraperJobListItem])
def list_scraper_jobs(request, status: str | None = None, limit: int = 50):
    """List scrape jobs."""
    from apps.scraper.models import ScrapeJob

    qs = ScrapeJob.objects.all()
    if status:
        qs = qs.filter(status=status)

    return [
        ScraperJobListItem(
            job_id=str(j.job_id),
            status=j.status,
            tenant_id=j.tenant_id,
            pages_fetched=j.pages_fetched,
            bytes_processed=j.bytes_processed,
            artifact_count=j.artifact_count,
            error_count=j.error_count,
            created_at=j.created_at.isoformat(),
            started_at=j.started_at.isoformat() if j.started_at else None,
            finished_at=j.finished_at.isoformat() if j.finished_at else None,
        )
        for j in qs.order_by("-created_at")[:limit]
    ]


# ── Tenants ──────────────────────────────────────────────────────────────────


@admin_router.get("/tenants", response=list[TenantInfo])
def list_tenants(request):
    """List all known tenants with activity summary."""
    from apps.discovery.models import Source
    from apps.workflows.models import Artifact, Job

    tenant_ids = list(Job.objects.values_list("tenant_id", flat=True).distinct()[:100])

    result = []
    for tid in tenant_ids:
        job_count = Job.objects.filter(tenant_id=tid).count()
        source_count = Source.objects.filter(tenant_id=tid).count()
        artifact_count = Artifact.objects.filter(tenant_id=tid).count()
        last_job = Job.objects.filter(tenant_id=tid).order_by("-created_at").first()

        # The tenant's REAL realm: the realm of its stored rows. Exactly one
        # distinct non-blank realm → that value; zero or several → None
        # (honest unavailable). Never a fabricated "default" (VOY-ARCH-LAW-00).
        realms = {
            r
            for r in Job.objects.filter(tenant_id=tid).values_list("realm", flat=True)
            if r and r.strip()
        }
        realm = realms.pop() if len(realms) == 1 else None

        result.append(
            TenantInfo(
                tenant_id=tid,
                realm=realm,
                job_count=job_count,
                source_count=source_count,
                artifact_count=artifact_count,
                last_activity=last_job.created_at.isoformat() if last_job else None,
            )
        )

    return result
