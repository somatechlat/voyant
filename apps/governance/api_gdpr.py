"""GDPR right-to-erasure endpoints (GOV-F-010)."""

from __future__ import annotations

import logging

from ninja.errors import HttpError

from admin.common.messages import get_message
from apps.core.config import get_settings
from apps.core.middleware import get_tenant_id
from apps.core.security.auth import require_permission
from apps.governance.api_base import governance_router
from apps.governance.schemas import GDPRDeleteRequest, GDPRDeleteResponse, GDPRStatusResponse

logger = logging.getLogger("apps.governance.api")
settings = get_settings()

# ---------------------------------------------------------------------------
# GDPR Right-to-Deletion (GOV-F-010)
# ---------------------------------------------------------------------------


@governance_router.post(
    "/gdpr/delete",
    response=GDPRDeleteResponse,
    auth=require_permission("write:governance"),
)
def gdpr_delete(request, payload: GDPRDeleteRequest):
    """Trigger GDPR Article 17 right-to-erasure for a user.

    Starts a Temporal workflow that deletes all user data across ontology,
    scraper, ML, and audit domains, then generates a deletion certificate.
    """
    import uuid as _uuid

    from apps.core.api_utils import run_async
    from apps.core.lib.temporal_client import get_temporal_client
    from apps.worker.workflows.gdpr_deletion import GDPRDeletionWorkflow

    tenant_id = get_tenant_id(request)
    workflow_id = f"gdpr-delete-{_uuid.uuid4().hex[:12]}"

    try:
        client = run_async(get_temporal_client)
        run_async(
            client.start_workflow,
            GDPRDeletionWorkflow.run,
            {"tenant_id": tenant_id, "user_id": payload.user_id},
            id=workflow_id,
            task_queue=settings.temporal_task_queue,
        )
    except Exception as exc:
        logger.error("Failed to start GDPR deletion workflow: %s", exc)
        raise HttpError(500, get_message("ERR_SYSTEM", error=str(exc))) from exc

    return GDPRDeleteResponse(
        workflow_id=workflow_id,
        tenant_id=tenant_id,
        user_id=payload.user_id,
        status="started",
        message="GDPR deletion workflow started. Use GET /v1/governance/gdpr/status/{workflow_id} to track progress.",
    )


@governance_router.get(
    "/gdpr/status/{workflow_id}",
    response=GDPRStatusResponse,
    auth=require_permission("read:governance"),
)
def gdpr_status(request, workflow_id: str):
    """Check the status of a GDPR deletion workflow.

    Returns the current status and, if complete, the deletion report
    including the certificate storage path.
    """
    from apps.core.api_utils import run_async
    from apps.core.lib.temporal_client import get_temporal_client

    try:
        client = run_async(get_temporal_client)
        handle = client.get_workflow_handle(workflow_id)

        try:
            result = run_async(handle.result)
            return GDPRStatusResponse(
                workflow_id=workflow_id,
                status="completed",
                result=result,
            )
        except Exception:
            # Workflow may still be running — try to describe it.
            try:
                desc = run_async(handle.describe)
                status_str = str(desc.status).split(".")[-1].lower()
                return GDPRStatusResponse(
                    workflow_id=workflow_id,
                    status=status_str,
                )
            except Exception as inner:
                return GDPRStatusResponse(
                    workflow_id=workflow_id,
                    status="unknown",
                    error=str(inner),
                )
    except Exception as exc:
        raise HttpError(404, f"Workflow {workflow_id} not found: {exc}") from exc
