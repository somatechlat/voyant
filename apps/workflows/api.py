"""Workflow orchestration and artifact API endpoints."""

from __future__ import annotations

import io
import logging
from typing import Any

from django.http import StreamingHttpResponse
from minio import Minio  # type: ignore[import-untyped]
from ninja import Field, Router, Schema
from ninja.errors import HttpError
from temporalio.service import RPCError, RPCStatusCode

from admin.common.messages import get_message
from apps.analysis.lib.kpi_templates import (
    get_categories as get_kpi_categories,
)
from apps.analysis.lib.kpi_templates import (
    get_template as get_kpi_template,
)
from apps.analysis.lib.kpi_templates import (
    list_templates as list_kpi_templates,
)
from apps.analysis.lib.kpi_templates import (
    render_template as render_kpi_template,
)
from apps.core.api_utils import apply_policy, run_async
from apps.core.config import get_settings
from apps.core.events import publish_job_status
from apps.core.lib.namespace_analyzer import (
    NamespaceViolationError,
    validate_table_access,
)
from apps.core.lib.temporal_client import get_temporal_client
from apps.core.middleware import get_soma_session_id, get_tenant_id
from apps.core.security.auth import require_permission
from apps.worker.workflows.ingest_workflow import IngestDataWorkflow
from apps.worker.workflows.profile_workflow import ProfileWorkflow
from apps.worker.workflows.quality_workflow import QualityWorkflow
from apps.worker.workflows.types import IngestParams
from apps.workflows.models import Artifact, Job, PresetJob

logger = logging.getLogger(__name__)
settings = get_settings()

jobs_router = Router(tags=["jobs"], auth=require_permission("read:*"))
presets_router = Router(tags=["presets"], auth=require_permission("read:*"))
artifacts_router = Router(tags=["artifacts"], auth=require_permission("read:*"))

_minio_client = None


def get_minio_client():
    global _minio_client
    if _minio_client is None:
        # minio is REQUIRED (requirements.txt) and imported unconditionally at
        # module level — a broken install fails at import/boot, never a silent
        # "not installed" degrade (VOY-ARCH-LAW-00 §7).
        try:
            from apps.core.lib.transport import minio_client_kwargs

            _minio_client = Minio(
                settings.minio_endpoint,
                access_key=settings.minio_access_key,
                secret_key=settings.minio_secret_key,
                **minio_client_kwargs(),
            )
        except Exception as exc:
            logger.error("MinIO connection failed: %s", exc)
    return _minio_client


class IngestRequest(Schema):
    source_id: str
    mode: str = "full"
    tables: list[str] | None = None


class ProfileRequest(Schema):
    source_id: str
    table: str | None = None
    sample_size: int = Field(10000, ge=100, le=1_000_000)


class QualityRequest(Schema):
    source_id: str
    table: str | None = None
    checks: list[str] | None = None


class JobResponse(Schema):
    job_id: str
    tenant_id: str
    job_type: str
    status: str
    progress: int
    created_at: str
    started_at: str | None = None
    completed_at: str | None = None
    result_summary: dict[str, Any] | None = None
    error_message: str | None = None


class ArtifactInfo(Schema):
    artifact_id: str
    job_id: str
    artifact_type: str
    format: str
    storage_path: str
    size_bytes: int | None = None
    created_at: str


class PresetInfo(Schema):
    name: str
    category: str
    description: str
    parameters: list[str]
    output_artifacts: list[str]


class KPITemplateInfo(Schema):
    name: str
    category: str
    description: str
    required_columns: list[str]


class RenderKPIRequest(Schema):
    params: dict[str, str]


def _to_job_response(job: Job) -> JobResponse:
    return JobResponse(
        job_id=str(job.job_id),
        tenant_id=job.tenant_id,
        job_type=job.job_type,
        status=job.status,
        progress=job.progress,
        created_at=job.created_at.isoformat(),
        started_at=job.started_at.isoformat() if job.started_at else None,
        completed_at=job.completed_at.isoformat() if job.completed_at else None,
        result_summary=job.result_summary,
        error_message=job.error_message,
    )


def _create_job(request, job_type: str, source_id: str, params: dict[str, Any]) -> Job:
    tenant_id = get_tenant_id(request)
    soma_session_id = get_soma_session_id() or None
    job = Job.objects.create(
        tenant_id=tenant_id,
        job_type=job_type,
        source_id=source_id,
        soma_session_id=soma_session_id,
        status="queued",
        progress=0,
        parameters=params,
    )
    # Realm identity (VOY-ARCH-LAW-00 §7 — no fallbacks): the job's own realm
    # claim is the stated source in chain — stated verbatim, never invented.
    publish_job_status(tenant_id, str(job.job_id), "queued", 0, realm=job.realm)
    return job


def _validate_table_scope(tenant_id: str, tables: list[str] | None) -> None:
    if not tables:
        return
    for table in tables:
        validate_table_access(tenant_id, table)


@jobs_router.post("/ingest", response=JobResponse, auth=require_permission("write:jobs"))
def trigger_ingest(request, payload: IngestRequest):
    tenant_id = get_tenant_id(request)
    try:
        _validate_table_scope(tenant_id, payload.tables)
    except NamespaceViolationError as exc:
        raise HttpError(403, get_message("ERR_VALIDATION", error=str(exc))) from exc

    policy_prompt = (
        f"voyant ingest source_id={payload.source_id} mode={payload.mode} "
        f"tables={payload.tables or []}"
    )
    apply_policy("ingest", policy_prompt, {"source_id": payload.source_id})

    job = _create_job(
        request,
        "ingest",
        payload.source_id,
        {"mode": payload.mode, "tables": payload.tables},
    )

    try:
        client = run_async(get_temporal_client)
        run_async(
            client.start_workflow,
            IngestDataWorkflow.run,
            IngestParams(
                job_id=str(job.job_id),
                source_id=payload.source_id,
                mode=payload.mode,
                tables=payload.tables,
            ),
            id=f"ingest-{job.job_id}",
            task_queue=settings.temporal_task_queue,
        )
        job.status = "running"
        job.save(update_fields=["status"])
        publish_job_status(tenant_id, str(job.job_id), "running", realm=job.realm)
    except Exception as exc:
        job.status = "failed"
        job.error_message = str(exc)
        job.save(update_fields=["status", "error_message"])
        publish_job_status(
            tenant_id, str(job.job_id), "failed", data={"error": str(exc)}, realm=job.realm
        )

    return _to_job_response(job)


@jobs_router.post("/profile", response=JobResponse, auth=require_permission("write:jobs"))
def trigger_profile(request, payload: ProfileRequest):
    tenant_id = get_tenant_id(request)
    try:
        if payload.table:
            validate_table_access(tenant_id, payload.table)
    except NamespaceViolationError as exc:
        raise HttpError(403, get_message("ERR_VALIDATION", error=str(exc))) from exc

    policy_prompt = (
        f"voyant profile source_id={payload.source_id} table={payload.table} "
        f"sample_size={payload.sample_size}"
    )
    apply_policy("profile", policy_prompt, {"source_id": payload.source_id})

    job = _create_job(
        request,
        "profile",
        payload.source_id,
        {"table": payload.table, "sample_size": payload.sample_size},
    )

    try:
        client = run_async(get_temporal_client)
        run_async(
            client.start_workflow,
            ProfileWorkflow.run,
            {
                "source_id": payload.source_id,
                "table": payload.table,
                "sample_size": payload.sample_size,
                "job_id": str(job.job_id),
                "tenant_id": tenant_id,
            },
            id=f"profile-{job.job_id}",
            task_queue=settings.temporal_task_queue,
        )
        job.status = "running"
        job.save(update_fields=["status"])
        publish_job_status(tenant_id, str(job.job_id), "running", realm=job.realm)
    except Exception as exc:
        job.status = "failed"
        job.error_message = str(exc)
        job.save(update_fields=["status", "error_message"])
        publish_job_status(
            tenant_id, str(job.job_id), "failed", data={"error": str(exc)}, realm=job.realm
        )

    return _to_job_response(job)


@jobs_router.post("/quality", response=JobResponse, auth=require_permission("write:jobs"))
def trigger_quality(request, payload: QualityRequest):
    tenant_id = get_tenant_id(request)
    try:
        if payload.table:
            validate_table_access(tenant_id, payload.table)
    except NamespaceViolationError as exc:
        raise HttpError(403, get_message("ERR_VALIDATION", error=str(exc))) from exc

    policy_prompt = f"voyant quality source_id={payload.source_id} table={payload.table}"
    apply_policy("quality", policy_prompt, {"source_id": payload.source_id})

    job = _create_job(
        request,
        "quality",
        payload.source_id,
        {"table": payload.table, "checks": payload.checks},
    )

    try:
        client = run_async(get_temporal_client)
        run_async(
            client.start_workflow,
            QualityWorkflow.run,
            {
                "source_id": payload.source_id,
                "table": payload.table,
                "checks": payload.checks,
                "job_id": str(job.job_id),
                "tenant_id": tenant_id,
            },
            id=f"quality-{job.job_id}",
            task_queue=settings.temporal_task_queue,
        )
        job.status = "running"
        job.save(update_fields=["status"])
        publish_job_status(tenant_id, str(job.job_id), "running", realm=job.realm)
    except Exception as exc:
        job.status = "failed"
        job.error_message = str(exc)
        job.save(update_fields=["status", "error_message"])
        publish_job_status(
            tenant_id, str(job.job_id), "failed", data={"error": str(exc)}, realm=job.realm
        )

    return _to_job_response(job)


@jobs_router.get("", response=list[JobResponse])
def list_jobs(
    request,
    status: str | None = None,
    job_type: str | None = None,
    limit: int = 50,
):
    tenant_id = get_tenant_id(request)
    query = Job.objects.filter(tenant_id=tenant_id)
    if status:
        query = query.filter(status=status)
    if job_type:
        query = query.filter(job_type=job_type)
    jobs = query.order_by("-created_at")[:limit]
    return [_to_job_response(job) for job in jobs]


@jobs_router.get("/{job_id}", response=JobResponse)
def get_job(request, job_id: str):
    tenant_id = get_tenant_id(request)
    job = Job.objects.filter(id=job_id, tenant_id=tenant_id).first()
    if not job:
        raise HttpError(404, get_message("ERR_JOB_NOT_FOUND", job_id=job_id))
    return _to_job_response(job)


@jobs_router.post(
    "/{job_id}/cancel", response=dict[str, str], auth=require_permission("write:jobs")
)
def cancel_job(request, job_id: str):
    tenant_id = get_tenant_id(request)
    job = Job.objects.filter(id=job_id, tenant_id=tenant_id).first()
    if not job:
        raise HttpError(404, get_message("ERR_JOB_NOT_FOUND", job_id=job_id))

    try:
        client = run_async(get_temporal_client)
        for prefix in (
            "ingest",
            "profile",
            "quality",
            "analyze",
            "capsule",
            "sandbox",
            "streaming",
            "scrape",
            "research",
            "benchmark",
            "anomaly",
            "sentiment",
            "forecast",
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
        logger.error("Failed to cancel Temporal workflows for %s: %s", job_id, exc)
        raise HttpError(
            502,
            f"Could not reach Temporal to cancel job {job_id}; job status left unchanged.",
        ) from exc

    job.status = "cancelled"
    job.save(update_fields=["status"])
    publish_job_status(tenant_id, str(job.job_id), "cancelled", realm=job.realm)
    return {"status": "cancelled", "job_id": str(job.job_id)}


@artifacts_router.get("/{job_id}", response=dict[str, list[ArtifactInfo]])
def list_artifacts(request, job_id: str):
    tenant_id = get_tenant_id(request)
    apply_policy("artifact_list", f"voyant artifact list job_id={job_id}", {"job_id": job_id})
    rows = Artifact.objects.filter(job_id=job_id, tenant_id=tenant_id).order_by("-created_at")
    artifacts = [
        ArtifactInfo(
            artifact_id=row.artifact_id,
            job_id=row.job_id,
            artifact_type=row.artifact_type,
            format=row.format,
            storage_path=row.storage_path,
            size_bytes=row.size_bytes,
            created_at=row.created_at.isoformat(),
        )
        for row in rows
    ]
    return {"artifacts": artifacts}


@artifacts_router.get("/{job_id}/{artifact_type}/download")
def download_artifact(request, job_id: str, artifact_type: str, format: str = "json"):
    from apps.governance.export_service import ExportDenied, authorize_download

    tenant_id = get_tenant_id(request)
    row = Artifact.objects.filter(
        tenant_id=tenant_id,
        job_id=job_id,
        artifact_type=artifact_type,
        format=format,
    ).first()
    if not row:
        raise HttpError(404, get_message("ERR_ARTIFACT_NOT_FOUND"))

    auth = getattr(request, "auth", None)
    roles = list(getattr(auth, "roles", None) or [])
    actor = str(getattr(auth, "user_id", "") or "")
    try:
        authorize_download(
            tenant_id,
            resource_type="workflow_artifact",
            resource_id=f"{job_id}:{artifact_type}:{format}",
            actor=actor,
            roles=roles,
        )
    except ExportDenied as exc:
        raise HttpError(403, str(exc)) from exc

    client = get_minio_client()
    if not client:
        raise HttpError(503, get_message("ERR_STORAGE_UNAVAILABLE"))

    object_name = row.storage_path
    try:
        response = client.get_object(settings.minio_bucket_name, object_name)
        data = response.read()
        return StreamingHttpResponse(
            io.BytesIO(data),
            content_type="application/octet-stream",
            headers={"Content-Disposition": f"attachment; filename={artifact_type}.{format}"},
        )
    except Exception as exc:
        raise HttpError(404, get_message("ERR_ARTIFACT_DOWNLOAD", error=str(exc))) from exc


PRESETS: dict[str, dict[str, Any]] = {
    "quality.data_profiling": {
        "name": "Data Profiling",
        "category": "quality",
        "description": "Profile table quality and distribution",
        "parameters": ["source_id", "table", "sample_size"],
        "output_artifacts": ["profile"],
        "job_type": "profile",
    },
    "quality.data_checks": {
        "name": "Data Quality Checks",
        "category": "quality",
        "description": "Run quality checks for a table",
        "parameters": ["source_id", "table", "checks"],
        "output_artifacts": ["quality"],
        "job_type": "quality",
    },
}


@presets_router.get("", response=dict[str, list[PresetInfo]])
def list_presets(request, category: str | None = None):
    grouped: dict[str, list[PresetInfo]] = {}
    for preset in PRESETS.values():
        if category and preset["category"] != category:
            continue
        grouped.setdefault(preset["category"], []).append(
            PresetInfo(
                **{
                    "name": preset["name"],
                    "category": preset["category"],
                    "description": preset["description"],
                    "parameters": preset["parameters"],
                    "output_artifacts": preset["output_artifacts"],
                }
            )
        )
    return grouped


@presets_router.get("/{preset_name}", response=PresetInfo)
def get_preset(request, preset_name: str):
    preset = PRESETS.get(preset_name)
    if not preset:
        raise HttpError(404, get_message("ERR_PRESET_NOT_FOUND"))
    return PresetInfo(
        name=preset["name"],
        category=preset["category"],
        description=preset["description"],
        parameters=preset["parameters"],
        output_artifacts=preset["output_artifacts"],
    )


@presets_router.post(
    "/{preset_name}/execute",
    response=dict[str, str],
    auth=require_permission("execute:presets"),
)
def execute_preset(request, preset_name: str, payload: dict[str, Any]):
    preset = PRESETS.get(preset_name)
    if not preset:
        raise HttpError(404, get_message("ERR_PRESET_NOT_FOUND"))

    tenant_id = get_tenant_id(request)
    job_type = preset.get("job_type", preset_name.split(".")[0])

    job = PresetJob.objects.create(
        tenant_id=tenant_id,
        preset_name=preset_name,
        source_id=payload.get("source_id", ""),
        parameters=payload,
        status="running",
    )

    job_type_to_workflow = {
        "profile": ProfileWorkflow,
        "quality": QualityWorkflow,
    }
    workflow_cls = job_type_to_workflow.get(job_type)
    if not workflow_cls:
        job.status = "failed"
        job.save(update_fields=["status"])
        raise HttpError(
            400,
            get_message("ERR_VALIDATION", error=f"No workflow for job_type={job_type}"),
        )

    try:
        client = run_async(get_temporal_client)
        run_async(
            client.start_workflow,
            workflow_cls.run,
            {
                "source_id": payload.get("source_id", ""),
                "table": payload.get("table"),
                "sample_size": payload.get("sample_size", 10000),
                "checks": payload.get("checks"),
                "job_id": str(job.job_id),
                "tenant_id": tenant_id,
            },
            id=f"preset-{job.job_id}",
            task_queue=settings.temporal_task_queue,
        )
    except Exception as exc:
        job.status = "failed"
        job.save(update_fields=["status"])
        raise HttpError(500, get_message("ERR_SYSTEM", error=str(exc))) from exc

    return {"job_id": str(job.job_id), "status": job.status}


@presets_router.get("/kpi-templates", response=list[KPITemplateInfo])
def list_kpi_templates_endpoint(request):
    return [
        KPITemplateInfo(
            name=t["name"],
            category=t["category"],
            description=t["description"],
            required_columns=t["required_columns"],
        )
        for t in list_kpi_templates()
    ]


@presets_router.get("/kpi-templates/categories", response=list[str])
def list_kpi_template_categories(request):
    return get_kpi_categories()


@presets_router.get("/kpi-templates/{template_name}", response=dict[str, Any])
def get_kpi_template_endpoint(request, template_name: str):
    template = get_kpi_template(template_name)
    if not template:
        raise HttpError(404, get_message("ERR_KPI_TEMPLATE_NOT_FOUND"))
    return {
        "name": template.name,
        "category": template.category,
        "description": template.description,
        "required_columns": template.required_columns,
        "optional_columns": template.optional_columns,
        "output_columns": template.output_columns,
        "sql": template.sql,
    }


@presets_router.post(
    "/kpi-templates/{template_name}/render",
    response=dict[str, str],
    auth=require_permission("execute:presets"),
)
def render_kpi_template_endpoint(request, template_name: str, payload: RenderKPIRequest):
    try:
        return {"sql": render_kpi_template(template_name, payload.params)}
    except ValueError as exc:
        raise HttpError(400, get_message("ERR_VALIDATION", error=str(exc))) from exc
