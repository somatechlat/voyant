"""
Voyant MCP — Scraper Template, Task & Workflow tools (tools 1-7).

Extracted from tools_scraper_ops.py (650-line structural split — definitions
moved byte-verbatim; only module-level glue differs).
"""

import json
import logging

from django_mcp import mcp_app

from apps.core.api_utils import run_async
from apps.core.config import get_settings
from apps.core.lib.temporal_client import get_temporal_client
from apps.mcp.tools_core import _tenant

logger = logging.getLogger("apps.mcp.tools_scraper_ops")
settings = get_settings()


# ---------------------------------------------------------------------------
# 1. voyant.scraper.template.list
# ---------------------------------------------------------------------------


@mcp_app.tool(name="voyant.scraper.template.list")
def tool_scraper_template_list(
    category: str = "",
    limit: int = 100,
    tenant_id: str | None = None,
):
    """
    List available scraper templates, optionally filtered by category.

    Delegates to the ScrapeTemplate model to return a curated list of
    registered scraping templates that agents can invoke.

    Args:
        category: Optional category filter (e.g. 'ecommerce', 'social', 'news').
        limit: Maximum number of templates to return (default 100).
        tenant_id: Tenant ID for data isolation.

    Returns:
        List of template summaries with id, name, category, site_pattern,
        description, engine, use_count, and success_rate.
    """
    from apps.scraper.models import ScrapeTemplate

    tid = _tenant(tenant_id)
    try:
        qs = ScrapeTemplate.objects.filter(tenant_id=tid, status="active")
        if category:
            qs = qs.filter(category=category)
        templates = qs.order_by("category", "name")[:limit]
        return [
            {
                "id": str(t.id),
                "name": t.name,
                "category": t.category,
                "site_pattern": t.site_pattern,
                "description": t.description,
                "engine": t.engine,
                "use_count": t.use_count,
                "success_rate": t.success_rate,
                "parameters": t.parameters,
            }
            for t in templates
        ]
    except Exception as exc:
        logger.error("scraper.template.list failed: %s", exc)
        return {"error": str(exc)}


# ---------------------------------------------------------------------------
# 2. voyant.scraper.template.run
# ---------------------------------------------------------------------------


@mcp_app.tool(name="voyant.scraper.template.run")
def tool_scraper_template_run(
    template_id: str,
    parameters: dict | None = None,
    tenant_id: str | None = None,
):
    """
    Run a scraper template with the given parameters.

    Resolves parameter substitutions in the template workflow, creates a
    ScrapeJob, and dispatches execution via the Temporal workflow engine.

    Args:
        template_id: UUID of the ScrapeTemplate to execute.
        parameters: Dict of parameter values for {{param}} substitution.
        tenant_id: Tenant ID for data isolation.

    Returns:
        Dict with job_id, template name, resolved workflow, and status.
    """
    from apps.scraper.models import ScrapeJob, ScrapeTemplate

    tid = _tenant(tenant_id)
    try:
        t = ScrapeTemplate.objects.filter(id=template_id, tenant_id=tid).first()
        if not t:
            return {"error": "Template not found", "template_id": template_id}

        params = parameters or {}

        # Resolve {{param}} substitutions in workflow
        workflow = t.workflow or []
        workflow_str = json.dumps(workflow)
        for key, value in params.items():
            workflow_str = workflow_str.replace(f"{{{{{key}}}}}", str(value))
        resolved_workflow = json.loads(workflow_str)

        # Create ScrapeJob (tenant already resolved — stamps the caller's tenant)
        # Derive URLs from resolved workflow
        urls = []
        for step in resolved_workflow:
            if step.get("action") == "navigate" and step.get("url"):
                urls.append(step["url"])

        if not urls:
            urls = [t.site_pattern]

        job = ScrapeJob.objects.create(
            tenant_id=tid,
            urls=urls,
            selectors=t.selectors,
            options={"template_id": str(t.id), "workflow": resolved_workflow},
        )

        # Dispatch via Temporal
        try:
            client = run_async(get_temporal_client)
            from apps.scraper.workflow import ScrapeWorkflow

            run_async(
                client.start_workflow,
                ScrapeWorkflow.run,
                {
                    "job_id": str(job.job_id),
                    "urls": urls,
                    "selectors": t.selectors,
                    "options": job.options,
                    "tenant_id": tid,
                },
                id=f"scrape-{job.job_id}",
                task_queue=settings.temporal_task_queue,
            )
            job.status = ScrapeJob.Status.RUNNING
            job.save(update_fields=["status"])
        except Exception as wf_exc:
            job.status = ScrapeJob.Status.FAILED
            job.error_message = str(wf_exc)
            job.save(update_fields=["status", "error_message"])

        # Update template usage
        t.use_count = (t.use_count or 0) + 1
        t.save(update_fields=["use_count"])

        return {
            "job_id": str(job.job_id),
            "template": t.name,
            "template_id": str(t.id),
            "workflow": resolved_workflow,
            "status": job.status,
        }
    except Exception as exc:
        logger.error("scraper.template.run failed: %s", exc)
        return {"error": str(exc)}


# ---------------------------------------------------------------------------
# 3. voyant.scraper.task.create
# ---------------------------------------------------------------------------


@mcp_app.tool(name="voyant.scraper.task.create")
def tool_scraper_task_create(
    urls: list[str],
    selectors: dict | None = None,
    options: dict | None = None,
    tenant_id: str | None = None,
):
    """
    Create a scraping task (ScrapeJob) without immediately executing it.

    Registers the task in the database with agent-provided URLs, selectors,
    and options. Use voyant.scraper.task.run to execute it afterward.

    Args:
        urls: List of URLs to scrape (SSRF-validated).
        selectors: Optional dict mapping field names to CSS/XPath selectors.
        options: Execution options (engine, timeout, scroll, etc.).
        tenant_id: Tenant ID for data isolation.

    Returns:
        Dict with job_id, status, and created_at timestamp.
    """
    from apps.scraper.models import ScrapeJob
    from apps.scraper.security import SSRFError, validate_urls

    tid = _tenant(tenant_id)
    try:
        validated_urls = validate_urls(urls)
    except SSRFError as exc:
        return {"error": f"SSRF validation failed: {exc}"}

    try:
        job = ScrapeJob.objects.create(
            tenant_id=tid,
            urls=validated_urls,
            selectors=selectors,
            options=options or {},
        )
        return {
            "job_id": str(job.job_id),
            "status": job.status,
            "created_at": job.created_at.isoformat(),
        }
    except Exception as exc:
        logger.error("scraper.task.create failed: %s", exc)
        return {"error": str(exc)}


# ---------------------------------------------------------------------------
# 4. voyant.scraper.task.run
# ---------------------------------------------------------------------------


@mcp_app.tool(name="voyant.scraper.task.run")
def tool_scraper_task_run(
    job_id: str,
    tenant_id: str | None = None,
):
    """
    Execute an existing scraping task via the Temporal workflow engine.

    Looks up the ScrapeJob by ID and dispatches the ScrapeWorkflow to
    Temporal for durable, retryable execution.

    Args:
        job_id: UUID of the ScrapeJob to execute.
        tenant_id: Tenant ID for data isolation.

    Returns:
        Dict with job_id, status, and message.
    """
    from apps.scraper.models import ScrapeJob
    from apps.scraper.workflow import ScrapeWorkflow

    tid = _tenant(tenant_id)
    try:
        job = ScrapeJob.objects.filter(job_id=job_id, tenant_id=tid).first()
        if not job:
            return {"error": "Job not found", "job_id": job_id}

        if job.status == ScrapeJob.Status.RUNNING:
            return {
                "error": "Job already running",
                "job_id": job_id,
                "status": job.status,
            }

        client = run_async(get_temporal_client)
        run_async(
            client.start_workflow,
            ScrapeWorkflow.run,
            {
                "job_id": str(job.job_id),
                "urls": job.urls,
                "selectors": job.selectors,
                "options": job.options,
                "tenant_id": tid,
            },
            id=f"scrape-{job.job_id}",
            task_queue=settings.temporal_task_queue,
        )
        job.status = ScrapeJob.Status.RUNNING
        job.save(update_fields=["status"])

        return {
            "job_id": str(job.job_id),
            "status": job.status,
            "message": "Task dispatched to Temporal workflow engine.",
        }
    except Exception as exc:
        logger.error("scraper.task.run failed: %s", exc)
        return {"error": str(exc)}


# ---------------------------------------------------------------------------
# 5. voyant.scraper.task.status
# ---------------------------------------------------------------------------


@mcp_app.tool(name="voyant.scraper.task.status")
def tool_scraper_task_status(
    job_id: str | None = None,
    run_id: str | None = None,
    tenant_id: str | None = None,
):
    """
    Check the status of a scraping task or individual run.

    Provides status for either a ScrapeJob (task) or a ScrapeRun (individual
    execution run). At least one of job_id or run_id must be provided.

    Args:
        job_id: UUID of the ScrapeJob to check.
        run_id: UUID of the ScrapeRun to check.
        tenant_id: Tenant ID for data isolation.

    Returns:
        Dict with status, progress metrics, timestamps, and error details.
    """
    from apps.scraper.models import ScrapeJob, ScrapeRun

    tid = _tenant(tenant_id)
    try:
        if run_id:
            run = ScrapeRun.objects.filter(id=run_id, tenant_id=tid).first()
            if not run:
                return {"error": "Run not found", "run_id": run_id}
            return {
                "run_id": str(run.id),
                "job_id": str(run.task_id),  # type: ignore[attr-defined]
                "status": run.status,
                "rows_extracted": run.rows_extracted,
                "duration_ms": run.duration_ms,
                "trace_id": run.trace_id,
                "started_at": run.started_at.isoformat() if run.started_at else None,
                "completed_at": (run.completed_at.isoformat() if run.completed_at else None),
            }

        if job_id:
            job = ScrapeJob.objects.filter(job_id=job_id, tenant_id=tid).first()
            if not job:
                return {"error": "Job not found", "job_id": job_id}

            # Include latest run if available
            latest_run = (
                ScrapeRun.objects.filter(task=job, tenant_id=tid).order_by("-created_at").first()
            )
            result = {
                "job_id": str(job.job_id),
                "status": job.status,
                "pages_fetched": job.pages_fetched,
                "bytes_processed": job.bytes_processed,
                "artifact_count": job.artifact_count,
                "error_count": job.error_count,
                "created_at": job.created_at.isoformat(),
                "started_at": job.started_at.isoformat() if job.started_at else None,
                "finished_at": job.finished_at.isoformat() if job.finished_at else None,
                "error_message": job.error_message or None,
            }
            if latest_run:
                result["latest_run"] = {
                    "run_id": str(latest_run.id),
                    "status": latest_run.status,
                    "rows_extracted": latest_run.rows_extracted,
                    "duration_ms": latest_run.duration_ms,
                }
            return result

        return {"error": "Provide either job_id or run_id"}
    except Exception as exc:
        logger.error("scraper.task.status failed: %s", exc)
        return {"error": str(exc)}


# ---------------------------------------------------------------------------
# 6. voyant.scraper.workflow.create
# ---------------------------------------------------------------------------


@mcp_app.tool(name="voyant.scraper.workflow.create")
def tool_scraper_workflow_create(
    name: str,
    steps: list[dict],
    description: str = "",
    input_schema: dict | None = None,
    output_schema: dict | None = None,
    tenant_id: str | None = None,
):
    """
    Create a visual scraping workflow definition.

    Defines a reusable multi-step workflow with input/output schemas.
    Each step specifies an action type (navigate, click, extract, etc.)
    with its configuration.

    Args:
        name: Human-readable workflow name.
        steps: Ordered list of step definitions, e.g.:
            [{"action": "navigate", "url": "..."}, {"action": "extract", "selectors": {...}}]
        description: Optional description of what the workflow does.
        input_schema: JSON Schema for expected input parameters.
        output_schema: JSON Schema for output structure.
        tenant_id: Tenant ID for data isolation.

    Returns:
        Dict with workflow id, name, steps, and creation status.
    """
    from apps.scraper.models import ScrapeWorkflow

    tid = _tenant(tenant_id)
    try:
        wf = ScrapeWorkflow.objects.create(
            name=name,
            description=description,
            steps=steps,
            input_schema=input_schema or {},
            output_schema=output_schema or {},
            tenant_id=tid,
        )
        return {
            "workflow_id": str(wf.id),
            "name": wf.name,
            "description": wf.description,
            "steps": wf.steps,
            "input_schema": wf.input_schema,
            "output_schema": wf.output_schema,
            "status": "created",
        }
    except Exception as exc:
        logger.error("scraper.workflow.create failed: %s", exc)
        return {"error": str(exc)}


# ---------------------------------------------------------------------------
# 7. voyant.scraper.workflow.run
# ---------------------------------------------------------------------------


@mcp_app.tool(name="voyant.scraper.workflow.run")
def tool_scraper_workflow_run(
    workflow_id: str,
    input_params: dict | None = None,
    tenant_id: str | None = None,
):
    """
    Execute a scraping workflow.

    Loads the workflow definition, resolves input parameter substitutions
    into the steps, creates a ScrapeJob, and dispatches execution via
    the Temporal workflow engine.

    Args:
        workflow_id: UUID of the ScrapeWorkflow to execute.
        input_params: Input parameter values for substitution into steps.
        tenant_id: Tenant ID for data isolation.

    Returns:
        Dict with job_id, workflow name, resolved steps, and status.
    """
    from apps.scraper.models import ScrapeJob, ScrapeWorkflow

    tid = _tenant(tenant_id)
    try:
        wf = ScrapeWorkflow.objects.filter(id=workflow_id, tenant_id=tid).first()
        if not wf:
            return {"error": "Workflow not found", "workflow_id": workflow_id}

        params = input_params or {}

        # Resolve {{param}} substitutions in steps
        steps_str = json.dumps(wf.steps)
        for key, value in params.items():
            steps_str = steps_str.replace(f"{{{{{key}}}}}", str(value))
        resolved_steps = json.loads(steps_str)

        # Derive URLs from resolved workflow steps
        urls = []
        for step in resolved_steps:
            if step.get("action") == "navigate" and step.get("url"):
                urls.append(step["url"])

        if not urls:
            return {
                "error": "Workflow has no navigate step with a URL",
                "workflow_id": workflow_id,
            }

        # Create ScrapeJob
        job = ScrapeJob.objects.create(
            tenant_id=tid,
            urls=urls,
            selectors=None,
            options={"workflow_id": str(wf.id), "workflow_steps": resolved_steps},
        )

        # Dispatch via Temporal
        try:
            from apps.scraper.workflow import ScrapeWorkflow as TemporalScrapeWorkflow

            client = run_async(get_temporal_client)
            run_async(
                client.start_workflow,
                TemporalScrapeWorkflow.run,
                {
                    "job_id": str(job.job_id),
                    "urls": urls,
                    "selectors": None,
                    "options": job.options,
                    "tenant_id": tid,
                },
                id=f"scrape-{job.job_id}",
                task_queue=settings.temporal_task_queue,
            )
            job.status = ScrapeJob.Status.RUNNING
            job.save(update_fields=["status"])
        except Exception as wf_exc:
            job.status = ScrapeJob.Status.FAILED
            job.error_message = str(wf_exc)
            job.save(update_fields=["status", "error_message"])

        return {
            "job_id": str(job.job_id),
            "workflow_id": str(wf.id),
            "workflow_name": wf.name,
            "steps": resolved_steps,
            "status": job.status,
        }
    except Exception as exc:
        logger.error("scraper.workflow.run failed: %s", exc)
        return {"error": str(exc)}
