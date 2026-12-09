"""Direct tool handlers (exact tool names) and the tool handler dispatch registry."""

from __future__ import annotations

from typing import Any

# ── Direct tool handlers ───────────────────────────────────────────────────


def _handle_sql(params: dict, tenant_id: str) -> dict:
    from apps.core.lib.trino import get_trino_client

    client = get_trino_client()
    result = client.execute(params.get("sql", ""), limit=params.get("limit", 1000))
    return {
        "columns": result.columns,
        "rows": result.rows[:100],
        "row_count": result.row_count,
    }


def _handle_search(params: dict, tenant_id: str) -> dict:
    from apps.search.lib.embeddings import DenseEmbedder, SparseEmbedder
    from apps.search.lib.milvus_store import get_vector_store

    store = get_vector_store()
    dense = DenseEmbedder()
    sparse = SparseEmbedder()
    query = params.get("query", "")
    dense_result = dense.embed(query)
    sparse_result = sparse.embed(query)
    query_vector = dense_result.embeddings[0]
    query_sparse = sparse_result.vectors[0] if sparse_result.vectors else None  # type: ignore[attr-defined]
    results = store.search(
        query_vector=query_vector,
        k=params.get("limit", 5),
        query_sparse_vector=query_sparse,
        filter_metadata={"tenant_id": tenant_id},
    )
    return {
        "results": [
            {"id": item.id, "score": score, "metadata": item.metadata}
            for item, score in results
        ],
        "count": len(results),
    }


def _handle_ingest(params: dict, tenant_id: str) -> dict:
    from apps.core.lib.workflow_utils import dispatch_workflow
    from apps.worker.workflows.ingest_workflow import IngestDataWorkflow

    job = dispatch_workflow(
        workflow_cls=IngestDataWorkflow,
        job_type="ingest",
        source_id=params.get("source_id", ""),
        parameters=params,
        tenant_id=tenant_id,
    )
    return {"job_id": str(job.job_id), "status": job.status}


def _handle_profile(params: dict, tenant_id: str) -> dict:
    from apps.core.lib.workflow_utils import dispatch_workflow
    from apps.worker.workflows.profile_workflow import ProfileWorkflow

    job = dispatch_workflow(
        workflow_cls=ProfileWorkflow,
        job_type="profile",
        source_id=params.get("source_id", ""),
        parameters=params,
        tenant_id=tenant_id,
    )
    return {"job_id": str(job.job_id), "status": job.status}


def _handle_quality(params: dict, tenant_id: str) -> dict:
    from apps.core.lib.workflow_utils import dispatch_workflow
    from apps.worker.workflows.quality_workflow import QualityWorkflow

    job = dispatch_workflow(
        workflow_cls=QualityWorkflow,
        job_type="quality",
        source_id=params.get("source_id", ""),
        parameters=params,
        tenant_id=tenant_id,
    )
    return {"job_id": str(job.job_id), "status": job.status}


def _handle_analyze(params: dict, tenant_id: str) -> dict:
    from apps.core.lib.workflow_utils import dispatch_workflow
    from apps.worker.workflows.analyze_workflow import AnalyzeWorkflow

    job = dispatch_workflow(
        workflow_cls=AnalyzeWorkflow,
        job_type="analyze",
        source_id=params.get("source_id", ""),
        parameters=params,
        tenant_id=tenant_id,
    )
    return {"job_id": str(job.job_id), "status": job.status}


def _handle_kpi(params: dict, tenant_id: str) -> dict:
    from apps.core.lib.trino import get_trino_client

    client = get_trino_client()
    kpis = params.get("kpis", [])
    results = []
    for kpi in kpis[:5]:
        sql = kpi.get("sql", "")
        if sql:
            result = client.execute(sql, limit=params.get("limit", 1000))
            results.append(
                {
                    "kpi": kpi.get("name", "unknown"),
                    "rows": result.rows[:10],
                    "columns": result.columns,
                }
            )
    return {"kpis": results, "count": len(results)}


def _handle_discover(params: dict, tenant_id: str) -> dict:
    from apps.discovery.source_detection import SourceDetection  # type: ignore[attr-defined]

    hint = params.get("hint", "")
    return SourceDetection.detect(hint)


def _handle_connect(params: dict, tenant_id: str) -> dict:
    from apps.discovery.models import Source

    source = Source.objects.create(
        tenant_id=tenant_id,
        name=params.get("name", ""),
        source_type=params.get("source_type", ""),
        connection_config=params.get("connection_config", {}),
    )
    return {"source_id": str(source.id), "name": source.name, "status": source.status}


def _handle_status(params: dict, tenant_id: str) -> dict:
    from apps.workflows.models import Job

    job = Job.objects.filter(
        job_id=params.get("job_id", ""), tenant_id=tenant_id
    ).first()
    if not job:
        return {"error": "Job not found"}
    return {"job_id": str(job.job_id), "status": job.status, "progress": job.progress}


def _handle_artifact(params: dict, tenant_id: str) -> dict:
    from apps.workflows.models import Artifact

    artifact = Artifact.objects.filter(
        artifact_id=params.get("artifact_id", "")
    ).first()
    if not artifact:
        return {"error": "Artifact not found"}
    return {
        "artifact_id": str(artifact.artifact_id),
        "type": artifact.artifact_type,
        "format": artifact.format,
        "size": artifact.size_bytes,
    }


# ── Tool handler registry ──────────────────────────────────────────────────

_TOOL_HANDLERS: dict[str, Any] = {
    "voyant.sql": _handle_sql,
    "voyant.sql.execute": _handle_sql,
    "voyant.search": _handle_search,
    "voyant.ingest": _handle_ingest,
    "voyant.profile": _handle_profile,
    "voyant.quality": _handle_quality,
    "voyant.analyze": _handle_analyze,
    "voyant.kpi": _handle_kpi,
    "voyant.discover": _handle_discover,
    "voyant.connect": _handle_connect,
    "voyant.status": _handle_status,
    "voyant.artifact": _handle_artifact,
}
