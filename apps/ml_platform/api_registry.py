"""ML Platform API — Model Registry endpoints.

Endpoint functions moved verbatim from apps/ml_platform/api.py.
"""

from __future__ import annotations

from typing import Any

from ninja import Body
from ninja.errors import HttpError

from apps.core.middleware import get_tenant_id
from apps.core.security.auth import get_current_user, require_permission
from apps.ml_platform.api_router import ml_router
from apps.ml_platform.models import (
    ModelVersion,
    RegisteredModel,
)

# ── Model Registry ───────────────────────────────────────────────────────────


@ml_router.get("/models")
def list_models(request):
    """List all registered models."""
    tenant_id = get_tenant_id(request)
    models_list = RegisteredModel.objects.filter(tenant_id=tenant_id).order_by("-created_at")
    return [
        {
            "id": str(m.id),
            "name": m.name,
            "description": m.description,
            "version_count": m.versions.count(),  # type: ignore[attr-defined]
            "latest_stage": _get_latest_stage(m),
            "created_at": m.created_at.isoformat(),
        }
        for m in models_list
    ]


@ml_router.post("/models", auth=require_permission("write:ml"))
def register_model(request, payload: dict[str, Any] = Body(...)):
    """Register a new model."""
    tenant_id = get_tenant_id(request)
    model = RegisteredModel.objects.create(
        tenant_id=tenant_id,
        name=payload["name"],
        description=payload.get("description", ""),
        tags=payload.get("tags", {}),
    )
    return {"id": str(model.id), "name": model.name}


@ml_router.get("/models/{model_id}")
def get_model(request, model_id: str):
    """Get model with its versions."""
    tenant_id = get_tenant_id(request)
    model = RegisteredModel.objects.filter(id=model_id, tenant_id=tenant_id).first()
    if not model:
        raise HttpError(404, "Model not found")

    versions = ModelVersion.objects.filter(registered_model=model).order_by("-version")
    return {
        "id": str(model.id),
        "name": model.name,
        "description": model.description,
        "versions": [
            {
                "id": str(v.id),
                "version": v.version,
                "stage": v.stage,
                "status": v.status,
                "metrics": v.metrics,
                "description": v.description,
            }
            for v in versions
        ],
    }


@ml_router.post("/models/{model_id}/versions", auth=require_permission("write:ml"))
def create_model_version(request, model_id: str, payload: dict[str, Any] = Body(...)):
    """Create a new version for a registered model."""
    tenant_id = get_tenant_id(request)
    model = RegisteredModel.objects.filter(id=model_id, tenant_id=tenant_id).first()
    if not model:
        raise HttpError(404, "Model not found")

    last_version = ModelVersion.objects.filter(registered_model=model).order_by("-version").first()
    new_version = (last_version.version + 1) if last_version else 1

    mv = ModelVersion.objects.create(
        tenant_id=tenant_id,
        registered_model=model,
        version=new_version,
        run_id=payload.get("run_id"),
        storage_path=payload.get("storage_path", ""),
        metrics=payload.get("metrics", {}),
        description=payload.get("description", ""),
    )
    return {"id": str(mv.id), "version": new_version}


@ml_router.put("/model-versions/{version_id}/stage", auth=require_permission("write:ml"))
def transition_stage(request, version_id: str, payload: dict[str, Any] = Body(...)):
    """Transition model version stage."""
    tenant_id = get_tenant_id(request)
    mv = ModelVersion.objects.filter(id=version_id, tenant_id=tenant_id).first()
    if not mv:
        raise HttpError(404, "Model version not found")

    new_stage = payload.get("stage")
    valid_transitions = {
        "none": ["staging"],
        "staging": ["production", "archived"],
        "production": ["archived", "staging"],
        "archived": ["none"],
    }

    if new_stage not in valid_transitions.get(mv.stage, []):
        raise HttpError(
            400,
            f"Invalid transition: {mv.stage} → {new_stage}. Valid: {valid_transitions.get(mv.stage, [])}",
        )

    # If transitioning to production, check if approval is needed
    if new_stage == ModelVersion.STAGE_PRODUCTION:
        from apps.approvals.services import ApprovalService

        user = get_current_user(request)
        approval = ApprovalService.request_deployment_approval(
            tenant_id=tenant_id,
            # VOY-ARCH-LAW-00 (P0-F reported, lead-fixed): the deployment item
            # is for THIS model version — the realm is the resource's stated
            # claim, never an invented default.
            realm=mv.realm,
            model_version_id=str(mv.id),
            model_name=mv.registered_model.name,
            version=mv.version,
            requester_id=user.user_id,
            metrics=mv.metrics,
        )

        if approval.status == "pending":
            raise HttpError(
                403,
                f"Production deployment requires approval. "
                f"Approval request {approval.id} has been created.",
            )

    mv.stage = new_stage
    mv.save(update_fields=["stage"])
    return {"id": str(mv.id), "version": mv.version, "stage": mv.stage}


def _get_latest_stage(model: RegisteredModel) -> str:
    """Get the stage of the latest version."""
    latest = model.versions.order_by("-version").first()  # type: ignore[attr-defined]
    return latest.stage if latest else "none"
