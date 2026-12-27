"""
Voyant MCP — Scraper Export & Stream tools (tools 10-11).

Extracted from tools_scraper_ops.py (650-line structural split — definitions
moved byte-verbatim; only module-level glue differs).
"""

import json
import logging

from django_mcp import mcp_app
from openpyxl import Workbook

from apps.mcp.tools_core import _tenant

logger = logging.getLogger("apps.mcp.tools_scraper_ops")


def _authorize_export(tenant_id: str, *, resource_type: str, resource_id: str):
    """Run the Phase 1.6 export gate for a scraper export tool.

    Returns an error dict when the caller is denied; ``None`` when allowed.
    """
    from apps.governance.export_service import ExportDenied, authorize_download
    from apps.mcp.caller_context import current_caller

    caller = current_caller()
    roles = list(getattr(caller, "roles", ()) or ())
    actor = str(getattr(caller, "subject", "") or "unknown")
    try:
        authorize_download(
            tenant_id,
            resource_type=resource_type,
            resource_id=resource_id,
            actor=actor,
            roles=roles,
        )
    except ExportDenied as exc:
        return {
            "error": f"export denied: {exc}",
            "code": exc.code,
            "resource_type": resource_type,
            "resource_id": resource_id,
        }
    return None


# ---------------------------------------------------------------------------
# 10. voyant.scraper.export
# ---------------------------------------------------------------------------


@mcp_app.tool(name="voyant.scraper.export")
def tool_scraper_export(
    job_id: str,
    format: str = "json",
    tenant_id: str | None = None,
):
    """
    Export scraping results in the specified format.

    Retrieves artifacts from a completed scrape job and formats them
    for export. Supports JSON, CSV, and XLSX output formats.

    Args:
        job_id: UUID of the completed ScrapeJob.
        format: Export format — 'json', 'csv', or 'xlsx'.
        tenant_id: Tenant ID for data isolation.

    Returns:
        Dict with export data, format metadata, and artifact count.
    """
    from apps.scraper.models import ScrapeArtifact, ScrapeJob

    tid = _tenant(tenant_id)
    try:
        job = ScrapeJob.objects.filter(job_id=job_id, tenant_id=tid).first()
        if not job:
            return {"error": "Job not found", "job_id": job_id}

        denied = _authorize_export(tid, resource_type="scrape_job", resource_id=job_id)
        if denied is not None:
            return denied

        artifacts = ScrapeArtifact.objects.filter(job=job).order_by("-created_at")
        if not artifacts.exists():
            return {"error": "No artifacts found for this job", "job_id": job_id}

        # Collect all extracted data from artifacts
        all_data = []
        for art in artifacts:
            if art.metadata:
                all_data.append(art.metadata)
            elif art.format == "json" and art.storage_path:
                all_data.append(
                    {
                        "artifact_id": art.artifact_id,
                        "type": art.artifact_type,
                        "storage_path": art.storage_path,
                        "size_bytes": art.size_bytes,
                    }
                )

        if format == "json":
            content = json.dumps(all_data, indent=2, default=str)
            return {
                "format": "json",
                "job_id": str(job.job_id),
                "artifact_count": len(all_data),
                "content": content,
                "size_bytes": len(content.encode()),
            }

        if format == "csv":
            import csv
            import io

            output = io.StringIO()
            if all_data and isinstance(all_data[0], dict):
                # Flatten nested dicts for CSV
                flat_data = []
                for row in all_data:
                    flat = {}
                    for k, v in row.items():
                        if isinstance(v, (dict, list)):
                            flat[k] = json.dumps(v, default=str)
                        else:
                            flat[k] = v
                    flat_data.append(flat)

                if flat_data:
                    writer = csv.DictWriter(output, fieldnames=flat_data[0].keys())
                    writer.writeheader()
                    writer.writerows(flat_data)

            content = output.getvalue()
            return {
                "format": "csv",
                "job_id": str(job.job_id),
                "artifact_count": len(all_data),
                "content": content,
                "size_bytes": len(content.encode()),
            }

        if format == "xlsx":
            # openpyxl is REQUIRED (requirements.txt) and imported
            # unconditionally at module level — a broken install fails at
            # import/boot; this export never degrades (VOY-ARCH-LAW-00 §7).
            import io

            wb = Workbook()
            ws = wb.active
            ws.title = "Scrape Results"  # type: ignore[reportOptionalMemberAccess]

            if all_data and isinstance(all_data[0], dict):
                # Flatten nested dicts
                flat_data = []
                for row in all_data:
                    flat = {}
                    for k, v in row.items():
                        if isinstance(v, (dict, list)):
                            flat[k] = json.dumps(v, default=str)
                        else:
                            flat[k] = v
                    flat_data.append(flat)

                if flat_data:
                    headers = list(flat_data[0].keys())
                    ws.append(headers)  # type: ignore[reportOptionalMemberAccess]
                    for row in flat_data:
                        ws.append([row.get(h) for h in headers])  # type: ignore[reportOptionalMemberAccess]

            buffer = io.BytesIO()
            wb.save(buffer)
            content_bytes = buffer.getvalue()

            return {
                "format": "xlsx",
                "job_id": str(job.job_id),
                "artifact_count": len(all_data),
                "content_base64": __import__("base64").b64encode(content_bytes).decode(),
                "size_bytes": len(content_bytes),
                "filename": f"scrape_{job_id[:8]}.xlsx",
            }

        return {"error": f"Unsupported format: {format}. Use 'json', 'csv', or 'xlsx'."}
    except Exception as exc:
        logger.error("scraper.export failed: %s", exc)
        return {"error": str(exc)}


# ---------------------------------------------------------------------------
# 11. voyant.scraper.stream
# ---------------------------------------------------------------------------


@mcp_app.tool(name="voyant.scraper.stream")
def tool_scraper_stream(
    job_id: str,
    limit: int = 1000,
    offset: int = 0,
    tenant_id: str | None = None,
):
    """
    Stream scraping results as JSONL (JSON Lines) format.

    Returns extracted data from a scrape job as newline-delimited JSON,
    suitable for streaming consumption by downstream processors.

    Args:
        job_id: UUID of the ScrapeJob to stream results from.
        limit: Maximum number of records to return (default 1000).
        offset: Number of records to skip (for pagination).
        tenant_id: Tenant ID for data isolation.

    Returns:
        Dict with JSONL content, record count, and pagination info.
    """
    from apps.scraper.models import ScrapeArtifact, ScrapeJob

    tid = _tenant(tenant_id)
    try:
        job = ScrapeJob.objects.filter(job_id=job_id, tenant_id=tid).first()
        if not job:
            return {"error": "Job not found", "job_id": job_id}

        denied = _authorize_export(tid, resource_type="scrape_job", resource_id=job_id)
        if denied is not None:
            return denied

        artifacts = ScrapeArtifact.objects.filter(job=job).order_by("-created_at")[
            offset : offset + limit
        ]
        total = ScrapeArtifact.objects.filter(job=job).count()

        lines = []
        for art in artifacts:
            record = {
                "artifact_id": art.artifact_id,
                "artifact_type": art.artifact_type,
                "format": art.format,
                "source_url": art.source_url,
                "size_bytes": art.size_bytes,
                "content_hash": art.content_hash,
                "metadata": art.metadata,
                "created_at": art.created_at.isoformat(),
            }
            lines.append(json.dumps(record, default=str))

        jsonl_content = "\n".join(lines)

        return {
            "format": "jsonl",
            "job_id": str(job.job_id),
            "record_count": len(lines),
            "total_records": total,
            "offset": offset,
            "limit": limit,
            "has_more": (offset + limit) < total,
            "content": jsonl_content,
        }
    except Exception as exc:
        logger.error("scraper.stream failed: %s", exc)
        return {"error": str(exc)}
