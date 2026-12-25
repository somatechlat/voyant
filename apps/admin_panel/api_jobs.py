"""
Admin panel endpoints — jobs & sources.

Extracted from api.py (650-line structural split — definitions moved
byte-verbatim; only module-level glue differs).
"""

from __future__ import annotations

import logging

from ninja.errors import HttpError

from apps.admin_panel.api_base import admin_router
from apps.admin_panel.schemas import (
    JobActionResponse,
    JobDetail,
    JobListItem,
    SourceCreateRequest,
    SourceListItem,
)
from apps.core.security.tenant_binding import require_request_tenant

logger = logging.getLogger("apps.admin_panel.api")


# ── Jobs ─────────────────────────────────────────────────────────────────────


@admin_router.get("/jobs", response=list[JobListItem])
def list_jobs(
    request,
    status: str | None = None,
    job_type: str | None = None,
    tenant_id: str | None = None,
    limit: int = 100,
):
    """List all jobs across all tenants (admin view)."""
    from apps.workflows.models import Job

    qs = Job.objects.all()
    if status:
        qs = qs.filter(status=status)
    if job_type:
        qs = qs.filter(job_type=job_type)
    if tenant_id:
        qs = qs.filter(tenant_id=tenant_id)

    return [
        JobListItem(
            job_id=str(j.job_id),
            tenant_id=j.tenant_id,
            job_type=j.job_type,
            status=j.status,
            progress=j.progress,
            source_id=j.source_id,
            created_at=j.created_at.isoformat(),
            started_at=j.started_at.isoformat() if j.started_at else None,
            completed_at=j.completed_at.isoformat() if j.completed_at else None,
            error_message=j.error_message,
        )
        for j in qs.order_by("-created_at")[:limit]
    ]


@admin_router.get("/jobs/{job_id}", response=JobDetail)
def get_job_detail(request, job_id: str):
    """Get full job details including parameters and artifacts."""
    from apps.workflows.models import Artifact, Job

    job = Job.objects.filter(id=job_id).first()
    if not job:
        raise HttpError(404, "Job not found")

    artifacts = Artifact.objects.filter(job_id=job_id)
    return JobDetail(
        job_id=str(job.job_id),
        tenant_id=job.tenant_id,
        job_type=job.job_type,
        status=job.status,
        progress=job.progress,
        source_id=job.source_id,
        soma_session_id=job.soma_session_id,
        parameters=job.parameters,
        result_summary=job.result_summary,
        error_message=job.error_message,
        created_at=job.created_at.isoformat(),
        started_at=job.started_at.isoformat() if job.started_at else None,
        completed_at=job.completed_at.isoformat() if job.completed_at else None,
        artifacts=[
            {
                "artifact_id": a.artifact_id,
                "artifact_type": a.artifact_type,
                "format": a.format,
                "storage_path": a.storage_path,
                "size_bytes": a.size_bytes,
            }
            for a in artifacts
        ],
    )


@admin_router.post("/jobs/{job_id}/cancel", response=JobActionResponse)
def cancel_job(request, job_id: str):
    """Cancel a running job."""
    from temporalio.service import RPCError, RPCStatusCode

    from apps.core.api_utils import run_async
    from apps.core.lib.temporal_client import get_temporal_client
    from apps.workflows.models import Job

    job = Job.objects.filter(id=job_id).first()
    if not job:
        raise HttpError(404, "Job not found")

    if job.status not in ("running", "queued"):
        return JobActionResponse(
            job_id=job_id,
            action="cancel",
            status="skipped",
            message=f"Job is {job.status}, not cancellable",
        )

    # Cancel Temporal workflow
    try:
        client = run_async(get_temporal_client)
        for prefix in (
            "ingest",
            "profile",
            "quality",
            "analyze",
            "capsule",
            "scrape",
            "streaming",
            "benchmark",
            "segment",
            "regression",
        ):
            try:
                handle = client.get_workflow_handle(f"{prefix}-{job_id}")
                run_async(handle.cancel)
                break
            except RPCError as exc:
                if exc.status != RPCStatusCode.NOT_FOUND:
                    raise
                # No workflow run under this prefix — probe the next one.
                continue
    except Exception as exc:
        # Fail-closed (RULES §14): if Temporal cannot be reached we cannot
        # confirm the cancellation, so the job must NOT be marked cancelled.
        logger.error("Failed to cancel Temporal workflow for %s: %s", job_id, exc)
        raise HttpError(
            502,
            f"Could not reach Temporal to cancel job {job_id}; job status left unchanged.",
        ) from exc

    job.status = "cancelled"
    job.save(update_fields=["status"])

    return JobActionResponse(
        job_id=job_id,
        action="cancel",
        status="cancelled",
    )


@admin_router.post("/jobs/{job_id}/reset", response=JobActionResponse)
def reset_job(request, job_id: str):
    """Reset a failed job back to queued for retry."""
    from apps.workflows.models import Job

    job = Job.objects.filter(id=job_id).first()
    if not job:
        raise HttpError(404, "Job not found")

    if job.status != "failed":
        return JobActionResponse(
            job_id=job_id,
            action="reset",
            status="skipped",
            message=f"Job is {job.status}, only failed jobs can be reset",
        )

    job.status = "queued"
    job.progress = 0
    job.error_message = None
    job.started_at = None
    job.completed_at = None
    job.save()

    return JobActionResponse(
        job_id=job_id,
        action="reset",
        status="queued",
        message="Job reset to queued. It will be picked up by the worker.",
    )


# ── Sources ──────────────────────────────────────────────────────────────────


@admin_router.get("/sources", response=list[SourceListItem])
def list_sources(request, tenant_id: str | None = None):
    """List all data sources across tenants."""
    from apps.discovery.models import Source

    qs = Source.objects.all()
    if tenant_id:
        qs = qs.filter(tenant_id=tenant_id)

    return [
        SourceListItem(
            source_id=str(s.id),
            tenant_id=s.tenant_id,
            name=s.name,
            source_type=s.source_type,
            status=s.status,
            created_at=s.created_at.isoformat(),
            datahub_urn=s.datahub_urn,
            connection_config=s.connection_config,
        )
        for s in qs.order_by("-created_at")
    ]


@admin_router.post("/sources", response=SourceListItem)
def create_source(request, payload: SourceCreateRequest):
    """Create a new data source (admin override — tenant required, not checked
    against the caller's grants).

    The write is tenant-scoped: the tenant comes from the verified binding
    (JWT ↔ X-Tenant-ID) and an unscoped request is refused 400 with a named
    reason — never stamped onto a shared default tenant.
    """
    from apps.discovery.models import Source

    tenant_id = require_request_tenant(request)
    source = Source.objects.create(
        tenant_id=tenant_id,
        name=payload.name,
        source_type=payload.source_type,
        connection_config=payload.connection_config,
        credentials=payload.credentials,
        sync_schedule=payload.sync_schedule,
        status="pending",
    )
    return SourceListItem(
        source_id=str(source.id),
        tenant_id=tenant_id,
        name=source.name,
        source_type=source.source_type,
        status=source.status,
        created_at=source.created_at.isoformat(),
        connection_config=source.connection_config,
    )


@admin_router.delete("/sources/{source_id}")
def delete_source(request, source_id: str):
    """Delete a data source."""
    from apps.discovery.models import Source

    source = Source.objects.filter(id=source_id).first()
    if not source:
        raise HttpError(404, "Source not found")
    source.delete()
    return {"status": "deleted", "source_id": source_id}
