"""ScrapeSchedule and ScrapeExport endpoints for the v4.0 scraper API."""

from django.shortcuts import get_object_or_404
from ninja import Schema

from apps.core.security.auth import require_permission

from .api_core import scraper_v2_router
from .tenant_scope import require_tenant_id

# ---------------------------------------------------------------------------
# ScrapeSchedule Schemas & Endpoints
# ---------------------------------------------------------------------------


class ScheduleCreateSchema(Schema):
    task_id: str
    cron_expr: str
    timezone: str = "UTC"
    enabled: bool = True


class ScheduleUpdateSchema(Schema):
    cron_expr: str | None = None
    timezone: str | None = None
    enabled: bool | None = None


class ScheduleResponseSchema(Schema):
    id: str
    task_id: str
    cron_expr: str
    timezone: str
    enabled: bool
    created_at: str
    updated_at: str


@scraper_v2_router.post(
    "/schedules",
    response={201: ScheduleResponseSchema},
    auth=require_permission("write:jobs"),
)
def create_schedule(request, payload: ScheduleCreateSchema):
    from .models import ScrapeJob, ScrapeSchedule

    tenant_id = require_tenant_id(request)
    task = get_object_or_404(
        ScrapeJob, job_id=payload.task_id, tenant_id=tenant_id
    )
    schedule = ScrapeSchedule.objects.create(
        task=task,
        tenant_id=tenant_id,
        cron_expr=payload.cron_expr,
        timezone=payload.timezone,
        enabled=payload.enabled,
    )
    return 201, {
        "id": str(schedule.id),
        "task_id": str(schedule.task_id),  # type: ignore[attr-defined]
        "cron_expr": schedule.cron_expr,
        "timezone": schedule.timezone,
        "enabled": schedule.enabled,
        "created_at": schedule.created_at.isoformat(),
        "updated_at": schedule.updated_at.isoformat(),
    }


@scraper_v2_router.get("/schedules")
def list_schedules(request, enabled: bool | None = None, limit: int = 100):
    from .models import ScrapeSchedule

    tenant_id = require_tenant_id(request)
    qs = ScrapeSchedule.objects.filter(tenant_id=tenant_id)
    if enabled is not None:
        qs = qs.filter(enabled=enabled)
    return [
        {
            "id": str(s.id),
            "task_id": str(s.task_id),  # type: ignore[attr-defined]
            "cron_expr": s.cron_expr,
            "timezone": s.timezone,
            "enabled": s.enabled,
            "created_at": s.created_at.isoformat(),
            "updated_at": s.updated_at.isoformat(),
        }
        for s in qs[:limit]
    ]


@scraper_v2_router.get("/schedules/{schedule_id}", response=ScheduleResponseSchema)
def get_schedule(request, schedule_id: str):
    from .models import ScrapeSchedule

    tenant_id = require_tenant_id(request)
    schedule = get_object_or_404(
        ScrapeSchedule, id=schedule_id, tenant_id=tenant_id
    )
    return {
        "id": str(schedule.id),
        "task_id": str(schedule.task_id),  # type: ignore[attr-defined]
        "cron_expr": schedule.cron_expr,
        "timezone": schedule.timezone,
        "enabled": schedule.enabled,
        "created_at": schedule.created_at.isoformat(),
        "updated_at": schedule.updated_at.isoformat(),
    }


@scraper_v2_router.put(
    "/schedules/{schedule_id}",
    response=ScheduleResponseSchema,
    auth=require_permission("write:jobs"),
)
def update_schedule(request, schedule_id: str, payload: ScheduleUpdateSchema):
    from .models import ScrapeSchedule

    tenant_id = require_tenant_id(request)
    schedule = get_object_or_404(
        ScrapeSchedule, id=schedule_id, tenant_id=tenant_id
    )
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(schedule, field, value)
    schedule.save()
    return {
        "id": str(schedule.id),
        "task_id": str(schedule.task_id),  # type: ignore[attr-defined]
        "cron_expr": schedule.cron_expr,
        "timezone": schedule.timezone,
        "enabled": schedule.enabled,
        "created_at": schedule.created_at.isoformat(),
        "updated_at": schedule.updated_at.isoformat(),
    }


@scraper_v2_router.delete(
    "/schedules/{schedule_id}",
    auth=require_permission("write:jobs"),
)
def delete_schedule(request, schedule_id: str):
    from .models import ScrapeSchedule

    tenant_id = require_tenant_id(request)
    schedule = get_object_or_404(
        ScrapeSchedule, id=schedule_id, tenant_id=tenant_id
    )
    schedule.delete()
    return {"deleted": True, "id": schedule_id}


# ---------------------------------------------------------------------------
# ScrapeExport Schemas & Endpoints
# ---------------------------------------------------------------------------


class ExportCreateSchema(Schema):
    task_id: str
    format: str = "json"
    destination: str
    auto_export: bool = False


class ExportUpdateSchema(Schema):
    format: str | None = None
    destination: str | None = None
    auto_export: bool | None = None


class ExportResponseSchema(Schema):
    id: str
    task_id: str
    format: str
    destination: str
    auto_export: bool
    created_at: str
    updated_at: str


@scraper_v2_router.post(
    "/exports",
    response={201: ExportResponseSchema},
    auth=require_permission("write:jobs"),
)
def create_export(request, payload: ExportCreateSchema):
    from .models import ScrapeExport, ScrapeJob

    tenant_id = require_tenant_id(request)
    task = get_object_or_404(
        ScrapeJob, job_id=payload.task_id, tenant_id=tenant_id
    )
    export = ScrapeExport.objects.create(
        task=task,
        tenant_id=tenant_id,
        format=payload.format,
        destination=payload.destination,
        auto_export=payload.auto_export,
    )
    return 201, {
        "id": str(export.id),
        "task_id": str(export.task_id),  # type: ignore[attr-defined]
        "format": export.format,
        "destination": export.destination,
        "auto_export": export.auto_export,
        "created_at": export.created_at.isoformat(),
        "updated_at": export.updated_at.isoformat(),
    }


@scraper_v2_router.get("/exports")
def list_exports(request, task_id: str | None = None, limit: int = 100):
    from .models import ScrapeExport

    tenant_id = require_tenant_id(request)
    qs = ScrapeExport.objects.filter(tenant_id=tenant_id)
    if task_id:
        qs = qs.filter(task_id=task_id)
    return [
        {
            "id": str(e.id),
            "task_id": str(e.task_id),  # type: ignore[attr-defined]
            "format": e.format,
            "destination": e.destination,
            "auto_export": e.auto_export,
            "created_at": e.created_at.isoformat(),
            "updated_at": e.updated_at.isoformat(),
        }
        for e in qs[:limit]
    ]


@scraper_v2_router.get("/exports/{export_id}", response=ExportResponseSchema)
def get_export(request, export_id: str):
    from .models import ScrapeExport

    tenant_id = require_tenant_id(request)
    export = get_object_or_404(ScrapeExport, id=export_id, tenant_id=tenant_id)
    return {
        "id": str(export.id),
        "task_id": str(export.task_id),  # type: ignore[attr-defined]
        "format": export.format,
        "destination": export.destination,
        "auto_export": export.auto_export,
        "created_at": export.created_at.isoformat(),
        "updated_at": export.updated_at.isoformat(),
    }


@scraper_v2_router.put(
    "/exports/{export_id}",
    response=ExportResponseSchema,
    auth=require_permission("write:jobs"),
)
def update_export(request, export_id: str, payload: ExportUpdateSchema):
    from .models import ScrapeExport

    tenant_id = require_tenant_id(request)
    export = get_object_or_404(ScrapeExport, id=export_id, tenant_id=tenant_id)
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(export, field, value)
    export.save()
    return {
        "id": str(export.id),
        "task_id": str(export.task_id),  # type: ignore[attr-defined]
        "format": export.format,
        "destination": export.destination,
        "auto_export": export.auto_export,
        "created_at": export.created_at.isoformat(),
        "updated_at": export.updated_at.isoformat(),
    }


@scraper_v2_router.delete(
    "/exports/{export_id}",
    auth=require_permission("write:jobs"),
)
def delete_export(request, export_id: str):
    from .models import ScrapeExport

    tenant_id = require_tenant_id(request)
    export = get_object_or_404(ScrapeExport, id=export_id, tenant_id=tenant_id)
    export.delete()
    return {"deleted": True, "id": export_id}
