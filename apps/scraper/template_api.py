"""Scraper v4.0 — Template API endpoints. All operations are real, not mocked."""

from __future__ import annotations

import logging
from typing import Any

from ninja import Router, Schema
from ninja.errors import HttpError

from apps.core.middleware import get_tenant_id
from apps.core.security.auth import require_permission
from apps.scraper.models import ScrapeTemplate


class RunTemplatePayload(Schema):
    parameters: dict[str, Any] = {}


logger = logging.getLogger(__name__)

template_router = Router(tags=["scraper-templates"], auth=require_permission("read:*"))


@template_router.get("/templates")
def list_templates(
    request,
    category: str | None = None,
    status: str | None = None,
    limit: int = 100,
):
    """List all scraping templates."""
    qs = ScrapeTemplate.objects.filter(status="active")
    if category:
        qs = qs.filter(category=category)
    if status:
        qs = qs.filter(status=status)

    return [
        {
            "id": str(t.id),
            "name": t.name,
            "site_pattern": t.site_pattern,
            "category": t.category,
            "description": t.description,
            "engine": t.engine,
            "language": t.language,
            "parameters": t.parameters,
            "output_fields": t.output_fields,
            "use_count": t.use_count,
            "success_rate": t.success_rate,
        }
        for t in qs[:limit]
    ]


@template_router.get("/templates/categories")
def list_categories(request):
    """List all template categories with counts."""
    from django.db.models import Count

    categories = (
        ScrapeTemplate.objects.filter(status="active")
        .values("category")
        .annotate(count=Count("id"))
        .order_by("-count")
    )
    return [{"category": c["category"], "count": c["count"]} for c in categories]


@template_router.get("/templates/search")
def search_templates(
    request, q: str = "", category: str | None = None, limit: int = 50
):
    """Search templates by name, description, or site pattern."""
    qs = ScrapeTemplate.objects.filter(status="active")
    if q:
        from django.db.models import Q

        qs = qs.filter(
            Q(name__icontains=q)
            | Q(description__icontains=q)
            | Q(site_pattern__icontains=q)
            | Q(category__icontains=q)
        )
    if category:
        qs = qs.filter(category=category)

    return [
        {
            "id": str(t.id),
            "name": t.name,
            "site_pattern": t.site_pattern,
            "category": t.category,
            "description": t.description,
            "engine": t.engine,
            "use_count": t.use_count,
            "success_rate": t.success_rate,
            "output_fields": t.output_fields,
        }
        for t in qs[:limit]
    ]


@template_router.get("/templates/validate")
def validate_templates(request):
    """Validate that all templates load correctly. Returns count and any errors."""
    from apps.scraper.templates.definitions import TEMPLATES

    errors = []
    for i, tpl in enumerate(TEMPLATES):
        if not tpl.get("name"):
            errors.append(f"Template #{i}: missing name")
        if not tpl.get("category"):
            errors.append(f"Template #{i} ({tpl.get('name')}): missing category")
        if not tpl.get("site_pattern"):
            errors.append(f"Template #{i} ({tpl.get('name')}): missing site_pattern")
        if not tpl.get("workflow"):
            errors.append(f"Template #{i} ({tpl.get('name')}): missing workflow")

    # Count categories
    categories: dict[str, int] = {}
    for tpl in TEMPLATES:
        cat = tpl.get("category", "unknown")
        categories[cat] = categories.get(cat, 0) + 1

    return {
        "total_definitions": len(TEMPLATES),
        "total_in_db": ScrapeTemplate.objects.filter(status="active").count(),
        "categories": categories,
        "errors": errors,
        "valid": len(errors) == 0,
    }


@template_router.get("/templates/{template_id}")
def get_template(request, template_id: str):
    """Get template details including selectors and workflow."""
    t = ScrapeTemplate.objects.filter(id=template_id).first()
    if not t:
        raise HttpError(404, "Template not found")

    return {
        "id": str(t.id),
        "name": t.name,
        "site_pattern": t.site_pattern,
        "category": t.category,
        "description": t.description,
        "engine": t.engine,
        "language": t.language,
        "selectors": t.selectors,
        "workflow": t.workflow,
        "options": t.options,
        "parameters": t.parameters,
        "output_fields": t.output_fields,
        "use_count": t.use_count,
        "success_rate": t.success_rate,
        "created_at": t.created_at.isoformat(),
    }


@template_router.post(
    "/templates/{template_id}/run", auth=require_permission("write:jobs")
)
def run_template(request, template_id: str, payload: RunTemplatePayload):
    """Execute a template with parameter substitution. Starts a real Temporal workflow."""
    tenant_id = get_tenant_id(request) or "default"
    return execute_template(template_id, payload.parameters or {}, tenant_id)


def execute_template(
    template_id: str, parameters: dict[str, Any], tenant_id: str
) -> dict[str, Any]:
    """Execute a scrape template with parameter substitution.

    Starts the real Temporal ``ScrapeWorkflow`` (``apps.scraper.workflow``);
    if Temporal is unavailable, runs the scrape inline with Playwright.
    Shared by the template API and the intent engine's
    ``voyant.scraper.template.run`` tool.
    """
    from apps.scraper.models import ScrapeJob
    from apps.scraper.security import SSRFError, validate_urls

    t = ScrapeTemplate.objects.filter(id=template_id, status="active").first()
    if not t:
        raise HttpError(404, "Template not found")

    params = parameters or {}

    # Substitute parameters into workflow
    workflow = _substitute_workflow(t.workflow or [], params)
    url = _extract_url(workflow)

    if not url:
        raise HttpError(400, "Template workflow has no navigable URL")

    # SSRF validation
    try:
        validated_urls = validate_urls([url])
    except (SSRFError, Exception) as e:
        raise HttpError(400, f"URL validation failed: {e}")

    # Build selectors from template
    selectors = t.selectors or {}
    for step in workflow:
        if step.get("action") == "extract" and step.get("selectors"):
            selectors.update(step["selectors"])

    # Build options from template + workflow
    options = dict(t.options or {})
    options["engine"] = t.engine or "playwright"
    options["workflow"] = workflow

    # Anti-bot settings from template
    for step in workflow:
        if step.get("action") == "anti_bot":
            options.update(step)

    # Create the job
    job = ScrapeJob.objects.create(
        tenant_id=tenant_id,
        urls=validated_urls,
        selectors=selectors,
        options=options,
    )

    # Start Temporal workflow for real execution
    try:
        from apps.core.config import get_settings
        from apps.scraper.workflow import ScrapeWorkflow

        settings = get_settings()
        _start_workflow_sync(
            ScrapeWorkflow.run,
            {
                "job_id": str(job.job_id),
                "urls": validated_urls,
                "selectors": selectors,
                "options": options,
                "tenant_id": tenant_id,
            },
            workflow_id=f"scrape-{job.job_id}",
            task_queue=settings.temporal_task_queue,
        )
        job.status = ScrapeJob.Status.RUNNING
        job.save(update_fields=["status"])
    except Exception as exc:
        # No inline fallback: if Temporal cannot start the workflow, the job
        # FAILED and the caller is told exactly that.
        job.status = ScrapeJob.Status.FAILED
        job.save(update_fields=["status"])
        logger.error("Temporal workflow start failed for job %s: %s", job.job_id, exc)
        raise HttpError(
            503, f"Execution failed to start: Temporal unavailable ({exc})"
        ) from exc

    # Update template stats
    t.use_count = (t.use_count or 0) + 1
    t.save(update_fields=["use_count"])

    return {
        "job_id": str(job.job_id),
        "template_id": str(t.id),
        "template_name": t.name,
        "status": job.status,
        "url": url,
        "selectors": selectors,
    }


@template_router.get("/templates/{template_id}/preview")
def preview_template(request, template_id: str, params: str = ""):
    """Preview what a template would extract without running it. Returns resolved workflow."""
    import json as json_mod

    t = ScrapeTemplate.objects.filter(id=template_id).first()
    if not t:
        raise HttpError(404, "Template not found")

    # Parse params from query string
    param_dict = {}
    if params:
        try:
            param_dict = json_mod.loads(params)
        except Exception:
            for pair in params.split("&"):
                if "=" in pair:
                    k, v = pair.split("=", 1)
                    param_dict[k] = v

    workflow = _substitute_workflow(t.workflow or [], param_dict)

    return {
        "template_id": str(t.id),
        "template_name": t.name,
        "resolved_workflow": workflow,
        "selectors": t.selectors,
        "parameters": t.parameters,
        "output_fields": t.output_fields,
    }


# ── Helpers ─────────────────────────────────────────────────────────────────


def _substitute_workflow(workflow: list[dict], params: dict[str, Any]) -> list[dict]:
    """Substitute ``{{param}}`` template tokens in workflow steps."""
    import json

    workflow_str = json.dumps(workflow)
    for key, value in params.items():
        workflow_str = workflow_str.replace(f"{{{{{key}}}}}", str(value))
    return json.loads(workflow_str)


def _extract_url(workflow: list[dict]) -> str:
    """Extract the first URL from a workflow."""
    for step in workflow:
        if step.get("action") == "navigate" and step.get("url"):
            return step["url"]
        if step.get("action") == "fetch" and step.get("url"):
            return step["url"]
    return ""


def _start_workflow_sync(workflow_run, args, workflow_id, task_queue):
    """Start a Temporal workflow synchronously using a background thread."""
    import concurrent.futures

    async def _start():
        from apps.core.lib.temporal_client import get_temporal_client

        client = await get_temporal_client()
        await client.start_workflow(
            workflow_run,
            args,
            id=workflow_id,
            task_queue=task_queue,
        )

    def _run():
        import asyncio

        asyncio.run(_start())

    with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
        pool.submit(_run).result(timeout=15)


@template_router.get("/jobs/{job_id}/audit")
def get_job_audit(request, job_id: str):
    """Get the full audit trail for a scrape job — every step, timing, details."""
    from apps.scraper.audit import get_audit_log
    from apps.scraper.models import ScrapeJob

    # Check active logs first
    active_log = get_audit_log(job_id)
    if active_log:
        return active_log.to_dict()

    # Fall back to persisted log in job options
    job = ScrapeJob.objects.filter(job_id=job_id).first()
    if not job:
        raise HttpError(404, "Job not found")

    audit_data = (job.options or {}).get("audit")
    if audit_data:
        return audit_data

    return {"job_id": job_id, "steps": [], "message": "No audit data available"}


@template_router.get("/jobs/{job_id}/audit/live")
def get_job_audit_live(request, job_id: str):
    """Get live audit feed — human-readable step-by-step progress."""
    from apps.scraper.audit import get_audit_log

    log = get_audit_log(job_id)
    if not log:
        return {"job_id": job_id, "feed": [], "summary": {}}

    return {
        "job_id": job_id,
        "feed": log.to_live_feed(),
        "summary": log.summary(),
    }


# ── Jobs List API ────────────────────────────────────────────────────────────


@template_router.get("/jobs")
def list_scraper_jobs(
    request,
    status: str | None = None,
    limit: int = 50,
):
    """List scraper jobs with optional status filter."""
    from apps.scraper.models import ScrapeJob

    qs = ScrapeJob.objects.all()
    if status:
        qs = qs.filter(status=status)

    return [
        {
            "job_id": str(j.job_id),
            "status": j.status,
            "urls": j.urls,
            "pages_fetched": j.pages_fetched,
            "bytes_processed": j.bytes_processed,
            "artifact_count": j.artifact_count,
            "error_message": j.error_message or "",
            "created_at": j.created_at.isoformat() if j.created_at else "",
            "started_at": j.started_at.isoformat() if j.started_at else "",
            "finished_at": j.finished_at.isoformat() if j.finished_at else "",
        }
        for j in qs[:limit]
    ]


@template_router.get("/jobs/{job_id}/results")
def get_job_results(request, job_id: str):
    """Get extracted results for a job — the actual data payload."""
    from apps.scraper.models import ScrapeArtifact, ScrapeJob

    job = ScrapeJob.objects.filter(job_id=job_id).first()
    if not job:
        raise HttpError(404, "Job not found")

    artifacts = ScrapeArtifact.objects.filter(job=job)
    result_data: dict[str, Any] = {}
    for art in artifacts:
        if art.metadata and art.metadata.get("fields"):
            result_data[art.artifact_type] = art.metadata

    # Also check options for inline results
    options = job.options or {}
    audit = options.get("audit", {})
    steps = audit.get("steps", [])

    # Find extract step results
    for step in steps:
        if step.get("action") == "extract" and step.get("details", {}).get("fields"):
            result_data["extracted_fields"] = step["details"]["fields"]

    return {
        "job_id": str(job.job_id),
        "status": job.status,
        "urls": job.urls,
        "pages_fetched": job.pages_fetched,
        "bytes_processed": job.bytes_processed,
        "results": result_data,
        "artifacts": [
            {
                "artifact_id": str(a.artifact_id),
                "type": a.artifact_type,
                "format": a.format,
                "size_bytes": a.size_bytes,
                "source_url": a.source_url,
            }
            for a in artifacts
        ],
        "finished_at": job.finished_at.isoformat() if job.finished_at else "",
    }
