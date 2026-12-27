"""Voyant Scraper REST API endpoints."""

import logging
from typing import Any

from django.shortcuts import get_object_or_404
from ninja import Router, Schema
from ninja.errors import HttpError

from apps.core.api_utils import run_async
from apps.core.config import get_settings
from apps.core.events import publish_scraper_event
from apps.core.middleware import get_tenant_id
from apps.core.security.auth import require_permission
from apps.governance.models_receipts import Receipt
from apps.governance.receipts import ReceiptLedger

logger = logging.getLogger(__name__)

# Lazy imports - avoid importing Django models at module level
# This prevents AppRegistryNotReady errors when module is loaded
# Models are imported inside functions that use them

settings = get_settings()
scrape_router = Router(tags=["scrape"], auth=require_permission("read:*"))


# ============================================================================
# Schemas (Pure Execution - No LLM)
# ============================================================================


class ScrapeStartSchema(Schema):
    """Request schema for starting a scrape job."""

    urls: list[str]
    selectors: dict[str, Any] | None = None  # Agent-provided selectors
    options: dict[str, Any] | None = None


class ScrapeExtractSchema(Schema):
    """Request schema for extracting data from HTML."""

    html: str
    selectors: dict[str, Any]  # Agent-provided CSS/XPath


class ScrapeOcrSchema(Schema):
    """Request schema for OCR processing."""

    image_url: str
    language: str = settings.scraper_default_ocr_language


class ScrapePdfSchema(Schema):
    """Request schema for PDF parsing."""

    pdf_url: str
    extract_tables: bool = False


class ScrapeTranscribeSchema(Schema):
    """Request schema for audio transcription."""

    media_url: str
    language: str = settings.scraper_default_transcribe_language


class ScrapeFetchSchema(Schema):
    """Request schema for fetching a web page."""

    url: str
    engine: str = settings.scraper_default_engine
    wait_for: str | None = None
    scroll: bool = False
    timeout: int = settings.scraper_default_timeout_seconds
    wait_until: str | None = None
    settle_ms: int | None = None
    block_resources: bool | None = None
    capture_json: bool = False
    capture_url_contains: list[str] | None = None
    capture_max_bytes: int | None = None
    capture_max_items: int | None = None


class ScrapeDeepArchiveSchema(Schema):
    """Request schema for generic deep archival scraping."""

    url: str
    interaction_selectors: list[str] = []
    download_patterns: list[str] = []
    target_dir: str
    wait_settle_ms: int = 2000
    timeout_ms: int = 60000


class ScrapeJobSchema(Schema):
    """Response schema for scrape job."""

    job_id: str
    status: str
    pages_fetched: int
    bytes_processed: int
    artifact_count: int
    error_count: int
    created_at: str
    started_at: str | None = None
    finished_at: str | None = None
    error_message: str | None = None


class ScrapeArtifactSchema(Schema):
    """Response schema for scrape artifact."""

    artifact_id: str
    artifact_type: str
    format: str
    storage_path: str
    size_bytes: int | None = None
    content_hash: str | None = None


class ScrapeResultSchema(Schema):
    """Response schema for scrape results."""

    job_id: str
    status: str
    artifacts: list[ScrapeArtifactSchema]


class ScrapeErrorSchema(Schema):
    """Error response body for scrape execution endpoints."""

    error: str


class ScrapeUnavailableSchema(Schema):
    """Response body when a scrape capability is disabled."""

    error_code: str


# ============================================================================
# Helper Functions (Lazy Imports)
# ============================================================================


def _get_models():
    from .models import ScrapeArtifact, ScrapeJob

    return ScrapeJob, ScrapeArtifact


def _get_security():
    from .security import SSRFError, validate_url, validate_urls

    return validate_url, validate_urls, SSRFError


def _start_scrape_workflow(
    job_id: str,
    urls: list[str],
    selectors: dict | None,
    options: dict,
    tenant_id: str,
    run_id: str = "",
):
    """Start Temporal workflow for scraping (pure execution).

    Identity law: ``job_id`` is the ``ScrapeJob`` PK (the key every
    activity-side bookkeeping row writes against) and ``run_id`` — when the
    start comes from the scheduler — is the per-firing ``ScrapeRun`` PK the
    workflow completes exactly once (``finalize_job``). They are never
    interchangeable. The workflow id keys on the run when present so repeated
    firings of one stored job never collide; the API path (``run_id=""``) keeps
    ``scrape-<job_id>``, which ``cancel_scrape`` resolves by.
    """
    from apps.core.lib.temporal_client import get_temporal_client

    from .workflow import ScrapeWorkflow

    client = run_async(get_temporal_client)
    run_async(
        client.start_workflow,
        ScrapeWorkflow.run,
        {
            "job_id": job_id,
            "run_id": run_id,
            "urls": urls,
            "selectors": selectors,  # Agent-provided, not LLM-generated
            "options": options,
            "tenant_id": tenant_id,
        },
        id=f"scrape-{run_id or job_id}",
        task_queue=settings.temporal_task_queue,
    )


# ============================================================================
# Endpoints (Pure Execution Tools)
# ============================================================================


@scrape_router.post(
    "/start",
    response={202: ScrapeJobSchema, 400: ScrapeErrorSchema},
    auth=require_permission("write:jobs"),
)
def start_scrape(request, payload: ScrapeStartSchema):
    """
    Start a new web scraping job.

    Pure execution - Agent provides URLs and optional selectors.

    Options:
    - engine: playwright | scrapy | httpx (default: playwright)
    - timeout: seconds (default: 30)
    - scroll: true/false - Scroll page before capture
    - wait_for: CSS selector to wait for
    - ocr: true/false - Enable OCR for images found
    - transcribe: true/false - Enable transcription for media
    """
    ScrapeJob, _ = _get_models()
    validate_url, validate_urls, SSRFError = _get_security()

    tenant_id = get_tenant_id(request)

    # Validate all URLs (SSRF protection - Security Auditor)
    try:
        validated_urls = validate_urls(payload.urls)
    except SSRFError as e:
        return 400, {"error": str(e)}

    job = ScrapeJob.objects.create(
        tenant_id=tenant_id,
        urls=validated_urls,
        selectors=payload.selectors,
        options=payload.options or {},
    )

    # Start Temporal workflow
    try:
        _start_scrape_workflow(
            job_id=str(job.job_id),
            urls=validated_urls,
            selectors=payload.selectors,
            options=payload.options or {},
            tenant_id=tenant_id,
        )
        job.status = ScrapeJob.Status.RUNNING
        job.save(update_fields=["status"])
        publish_scraper_event(tenant_id, "scrape.started", data={"job_id": str(job.job_id)})
    except Exception as e:
        job.status = ScrapeJob.Status.FAILED
        job.error_message = str(e)
        job.save(update_fields=["status", "error_message"])
        publish_scraper_event(
            tenant_id,
            "scrape.failed",
            data={"job_id": str(job.job_id), "error": str(e)},
        )

    return 202, {
        "job_id": str(job.job_id),
        "status": job.status,
        "pages_fetched": 0,
        "bytes_processed": 0,
        "artifact_count": 0,
        "error_count": 0,
        "created_at": job.created_at.isoformat(),
    }


@scrape_router.post(
    "/extract",
    response={200: dict[str, Any], 400: ScrapeErrorSchema},
    auth=require_permission("write:jobs"),
)
def extract_data(request, payload: ScrapeExtractSchema):
    """
    Extract data from HTML using agent-provided selectors.

    Pure execution - no LLM, just CSS/XPath parsing.
    """
    from lxml import html as lxml_html
    from lxml.cssselect import CSSSelector

    try:
        tree = lxml_html.fromstring(payload.html)
    except Exception as e:
        return 400, {"error": f"Invalid HTML: {e}"}

    result = {}
    for field, selector in payload.selectors.items():
        try:
            if isinstance(selector, str):
                if selector.startswith("//"):
                    # XPath
                    result[field] = tree.xpath(selector)
                else:
                    # CSS
                    sel = CSSSelector(selector)
                    elements = sel(tree)
                    result[field] = [el.text_content().strip() for el in elements]
        except Exception as e:
            result[field] = {"error": str(e)}

    return result


@scrape_router.post("/fetch", auth=require_permission("write:jobs"))
def fetch_page(request, payload: ScrapeFetchSchema):
    from .activities import ScrapeActivities

    activity_runner = ScrapeActivities()
    return run_async(
        activity_runner.fetch_page,
        {
            "url": payload.url,
            "engine": payload.engine,
            "wait_for": payload.wait_for,
            "scroll": payload.scroll,
            "timeout": payload.timeout,
            "wait_until": payload.wait_until,
            "settle_ms": payload.settle_ms,
            "block_resources": payload.block_resources,
            "capture_json": payload.capture_json,
            "capture_url_contains": payload.capture_url_contains,
            "capture_max_bytes": payload.capture_max_bytes,
            "capture_max_items": payload.capture_max_items,
        },
    )


@scrape_router.post("/deep_archive", auth=require_permission("write:jobs"))
def deep_archive(request, payload: ScrapeDeepArchiveSchema):
    from .activities import ScrapeActivities

    activity_runner = ScrapeActivities()
    return run_async(
        activity_runner.deep_archive,
        {
            "url": payload.url,
            "interaction_selectors": payload.interaction_selectors,
            "download_patterns": payload.download_patterns,
            "target_dir": payload.target_dir,
            "wait_settle_ms": payload.wait_settle_ms,
            "timeout_ms": payload.timeout_ms,
        },
    )


@scrape_router.post("/ocr", auth=require_permission("write:jobs"))
def process_ocr(request, payload: ScrapeOcrSchema):
    from .activities import ScrapeActivities

    activity_runner = ScrapeActivities()
    return run_async(
        activity_runner.process_ocr,
        {"images": [payload.image_url], "language": payload.language},
    )


@scrape_router.post("/parse_pdf", auth=require_permission("write:jobs"))
def parse_pdf(request, payload: ScrapePdfSchema):
    from .activities import ScrapeActivities

    activity_runner = ScrapeActivities()
    return run_async(
        activity_runner.parse_pdf,
        {"pdf_url": payload.pdf_url, "extract_tables": payload.extract_tables},
    )


@scrape_router.post(
    "/transcribe",
    response={200: dict[str, Any], 503: ScrapeUnavailableSchema},
    auth=require_permission("write:jobs"),
)
def transcribe_media(request, payload: ScrapeTranscribeSchema):
    from .activities import ScrapeActivities

    if not settings.scraper_enable_transcribe:
        return 503, {"error_code": "TRANSCRIPTION_DISABLED"}

    activity_runner = ScrapeActivities()
    return run_async(
        activity_runner.transcribe_media,
        {"media_urls": [payload.media_url], "language": payload.language},
    )


@scrape_router.get("/status/{job_id}", response=ScrapeJobSchema)
def get_scrape_status(request, job_id: str):
    ScrapeJob, _ = _get_models()
    tenant_id = get_tenant_id(request)
    job = get_object_or_404(ScrapeJob, job_id=job_id, tenant_id=tenant_id)

    return {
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


@scrape_router.post("/cancel", auth=require_permission("write:jobs"))
def cancel_scrape(request, job_id: str):
    ScrapeJob, _ = _get_models()
    tenant_id = get_tenant_id(request)
    job = get_object_or_404(ScrapeJob, job_id=job_id, tenant_id=tenant_id)

    # Cancel workflow execution when a running scrape is stopped.
    try:
        from apps.core.lib.temporal_client import get_temporal_client

        client = run_async(get_temporal_client)
        handle = client.get_workflow_handle(f"scrape-{job_id}")
        run_async(handle.cancel)
    except Exception as exc:
        logger.warning("Failed to cancel Temporal workflow for scrape-%s: %s", job_id, exc)

    job.status = ScrapeJob.Status.CANCELLED
    job.save()
    publish_scraper_event(tenant_id, "scrape.cancelled", data={"job_id": job_id})

    actor = getattr(getattr(request, "auth", None), "user_id", None)
    if not isinstance(actor, str) or not actor.strip():
        raise HttpError(403, "Cancel requires an authenticated principal")
    ReceiptLedger.write(
        tenant_id,
        kind=Receipt.Kind.MUTATION,
        action="scrape.cancelled",
        actor=actor,
        resource_type="ScrapeJob",
        resource_id=str(job.job_id),
        outcome=Receipt.Outcome.SUCCESS,
        before={"status": "running"},
        after={"status": "cancelled"},
        details={"job_id": str(job.job_id)},
    )

    return {"status": "cancelled", "job_id": str(job.job_id)}


@scrape_router.get("/result/{job_id}", response=ScrapeResultSchema)
def get_scrape_result(request, job_id: str):
    ScrapeJob, ScrapeArtifact = _get_models()
    tenant_id = get_tenant_id(request)
    job = get_object_or_404(ScrapeJob, job_id=job_id, tenant_id=tenant_id)
    artifacts = ScrapeArtifact.objects.filter(job=job)

    return {
        "job_id": str(job.job_id),
        "status": job.status,
        "artifacts": [
            {
                "artifact_id": a.artifact_id,
                "artifact_type": a.artifact_type,
                "format": a.format,
                "storage_path": a.storage_path,
                "size_bytes": a.size_bytes,
                "content_hash": a.content_hash,
            }
            for a in artifacts
        ],
    }


@scrape_router.get("/metrics/{job_id}")
def get_scrape_metrics(request, job_id: str):
    ScrapeJob, _ = _get_models()
    tenant_id = get_tenant_id(request)
    job = get_object_or_404(ScrapeJob, job_id=job_id, tenant_id=tenant_id)

    return {
        "job_id": str(job.job_id),
        "pages_fetched": job.pages_fetched,
        "bytes_processed": job.bytes_processed,
        "artifact_count": job.artifact_count,
        "error_count": job.error_count,
        "retry_count": job.retry_count,
    }


@scrape_router.get("/health")
def scraper_health(request):
    """
    Scraper service health check.

    Reports operational status of the scraper subsystem including
    default engine and feature flags.
    """
    return {
        "status": "healthy",
        "service": "scraper",
        "defaults": {
            "engine": settings.scraper_default_engine,
            "timeout_seconds": settings.scraper_default_timeout_seconds,
            "ocr_language": settings.scraper_default_ocr_language,
            "transcribe_language": settings.scraper_default_transcribe_language,
        },
        "features": {
            "ocr": True,
            "transcribe": settings.scraper_enable_transcribe,
            "pdf_parse": True,
            "deep_archive": True,
        },
    }


# ============================================================================
# v4.0 Scraper Octopus — New Endpoints
# ============================================================================

# New router for v4.0 scraper models
scraper_v2_router = Router(tags=["scraper-v2"], auth=require_permission("read:*"))
