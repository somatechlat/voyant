"""ScrapeRun endpoints for the v4.0 scraper API."""

from datetime import datetime

from django.shortcuts import get_object_or_404
from ninja import Schema

from apps.core.security.auth import require_permission

from .api_core import scraper_v2_router
from .tenant_scope import require_tenant_id

# ---------------------------------------------------------------------------
# ScrapeRun Schemas & Endpoints
# ---------------------------------------------------------------------------


class RunCreateSchema(Schema):
    task_id: str
    trace_id: str = ""


class RunUpdateSchema(Schema):
    """PATCH body for a ScrapeRun.

    A Pydantic schema (not a bare ``dict``): django-ninja treats a bare
    ``dict[str, Any]`` parameter as a *query* parameter, so the update body
    must be declared as a schema to arrive as a request body.
    """

    status: str | None = None
    rows_extracted: int | None = None
    duration_ms: int | None = None
    trace_id: str | None = None
    started_at: datetime | None = None
    completed_at: datetime | None = None


class RunResponseSchema(Schema):
    id: str
    task_id: str
    status: str
    rows_extracted: int
    duration_ms: int | None = None
    trace_id: str
    started_at: str | None = None
    completed_at: str | None = None
    created_at: str
    updated_at: str


@scraper_v2_router.post(
    "/runs",
    response={201: RunResponseSchema},
    auth=require_permission("write:jobs"),
)
def create_run(request, payload: RunCreateSchema):
    from .models import ScrapeJob, ScrapeRun

    tenant_id = require_tenant_id(request)
    task = get_object_or_404(
        ScrapeJob, job_id=payload.task_id, tenant_id=tenant_id
    )
    run = ScrapeRun.objects.create(
        task=task,
        tenant_id=tenant_id,
        trace_id=payload.trace_id,
    )
    return 201, {
        "id": str(run.id),
        "task_id": str(run.task_id),  # type: ignore[attr-defined]
        "status": run.status,
        "rows_extracted": run.rows_extracted,
        "duration_ms": run.duration_ms,
        "trace_id": run.trace_id,
        "started_at": run.started_at.isoformat() if run.started_at else None,
        "completed_at": run.completed_at.isoformat() if run.completed_at else None,
        "created_at": run.created_at.isoformat(),
        "updated_at": run.updated_at.isoformat(),
    }


@scraper_v2_router.get("/runs")
def list_runs(
    request,
    task_id: str | None = None,
    status: str | None = None,
    limit: int = 100,
):
    from .models import ScrapeRun

    tenant_id = require_tenant_id(request)
    qs = ScrapeRun.objects.filter(tenant_id=tenant_id)
    if task_id:
        qs = qs.filter(task_id=task_id)
    if status:
        qs = qs.filter(status=status)
    return [
        {
            "id": str(r.id),
            "task_id": str(r.task_id),  # type: ignore[attr-defined]
            "status": r.status,
            "rows_extracted": r.rows_extracted,
            "duration_ms": r.duration_ms,
            "trace_id": r.trace_id,
            "started_at": r.started_at.isoformat() if r.started_at else None,
            "completed_at": r.completed_at.isoformat() if r.completed_at else None,
            "created_at": r.created_at.isoformat(),
            "updated_at": r.updated_at.isoformat(),
        }
        for r in qs[:limit]
    ]


@scraper_v2_router.get("/runs/{run_id}", response=RunResponseSchema)
def get_run(request, run_id: str):
    from .models import ScrapeRun

    tenant_id = require_tenant_id(request)
    run = get_object_or_404(ScrapeRun, id=run_id, tenant_id=tenant_id)
    return {
        "id": str(run.id),
        "task_id": str(run.task_id),  # type: ignore[attr-defined]
        "status": run.status,
        "rows_extracted": run.rows_extracted,
        "duration_ms": run.duration_ms,
        "trace_id": run.trace_id,
        "started_at": run.started_at.isoformat() if run.started_at else None,
        "completed_at": run.completed_at.isoformat() if run.completed_at else None,
        "created_at": run.created_at.isoformat(),
        "updated_at": run.updated_at.isoformat(),
    }


@scraper_v2_router.patch(
    "/runs/{run_id}",
    response=RunResponseSchema,
    auth=require_permission("write:jobs"),
)
def update_run(request, run_id: str, payload: RunUpdateSchema):
    from django.utils import timezone as tz

    from .models import ScrapeRun

    tenant_id = require_tenant_id(request)
    run = get_object_or_404(ScrapeRun, id=run_id, tenant_id=tenant_id)
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(run, field, value)
    # Auto-set timestamps based on status transitions
    if payload.status == ScrapeRun.Status.RUNNING and not run.started_at:
        run.started_at = tz.now()
    if (
        payload.status
        in (
            ScrapeRun.Status.SUCCEEDED,
            ScrapeRun.Status.FAILED,
            ScrapeRun.Status.CANCELLED,
            ScrapeRun.Status.TIMEOUT,
        )
        and not run.completed_at
    ):
        run.completed_at = tz.now()
        if run.started_at:
            run.duration_ms = int(
                (run.completed_at - run.started_at).total_seconds() * 1000
            )
    run.save()
    return {
        "id": str(run.id),
        "task_id": str(run.task_id),  # type: ignore[attr-defined]
        "status": run.status,
        "rows_extracted": run.rows_extracted,
        "duration_ms": run.duration_ms,
        "trace_id": run.trace_id,
        "started_at": run.started_at.isoformat() if run.started_at else None,
        "completed_at": run.completed_at.isoformat() if run.completed_at else None,
        "created_at": run.created_at.isoformat(),
        "updated_at": run.updated_at.isoformat(),
    }


@scraper_v2_router.delete(
    "/runs/{run_id}",
    auth=require_permission("write:jobs"),
)
def delete_run(request, run_id: str):
    from .models import ScrapeRun

    tenant_id = require_tenant_id(request)
    run = get_object_or_404(ScrapeRun, id=run_id, tenant_id=tenant_id)
    run.delete()
    return {"deleted": True, "id": run_id}
