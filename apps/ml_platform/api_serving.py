"""ML Platform API — Model Serving and deployment endpoints.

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
    Experiment,
    ModelEndpoint,
    ModelVersion,
    RegisteredModel,
    Run,
)

# ── Model Serving ────────────────────────────────────────────────────────────


@ml_router.get("/endpoints")
def list_endpoints(request):
    """List model serving endpoints."""
    tenant_id = get_tenant_id(request)
    endpoints = ModelEndpoint.objects.filter(tenant_id=tenant_id).order_by("-created_at")
    return [
        {
            "id": str(e.id),
            "name": e.name,
            "status": e.status,
            "model_version": str(e.model_version_id) if e.model_version_id else None,  # type: ignore[attr-defined]
            "endpoint_path": e.endpoint_path,
            "invocation_count": e.invocation_count,
            "avg_latency_ms": e.avg_latency_ms,
        }
        for e in endpoints
    ]


@ml_router.post("/endpoints", auth=require_permission("write:ml"))
def create_endpoint(request, payload: dict[str, Any] = Body(...)):
    """Create a model serving endpoint."""
    tenant_id = get_tenant_id(request)
    endpoint = ModelEndpoint.objects.create(
        tenant_id=tenant_id,
        name=payload["name"],
        model_version_id=payload.get("model_version_id"),
        config=payload.get("config", {}),
        endpoint_path=f"/v1/ml/predict/{payload['name']}",
    )
    return {
        "id": str(endpoint.id),
        "name": endpoint.name,
        "path": endpoint.endpoint_path,
    }


@ml_router.get("/experiments/{experiment_id}/runs")
def list_experiment_runs(request, experiment_id: str):
    """List runs for a specific experiment with detailed metrics."""
    tenant_id = get_tenant_id(request)
    exp = Experiment.objects.filter(id=experiment_id, tenant_id=tenant_id).first()
    if not exp:
        raise HttpError(404, "Experiment not found")

    runs = Run.objects.filter(experiment=exp, tenant_id=tenant_id).order_by("-started_at")
    return {
        "experiment_id": str(exp.id),
        "experiment_name": exp.name,
        "runs": [
            {
                "id": str(r.id),
                "name": r.name,
                "status": r.status,
                "params": r.params,
                "metrics": r.metrics,
                "tags": r.tags,
                "started_at": r.started_at.isoformat(),
                "ended_at": r.ended_at.isoformat() if r.ended_at else None,
            }
            for r in runs
        ],
        "total_count": runs.count(),
    }


@ml_router.get("/models/{model_id}/versions")
def list_model_versions(request, model_id: str):
    """List all versions for a registered model."""
    tenant_id = get_tenant_id(request)
    model = RegisteredModel.objects.filter(id=model_id, tenant_id=tenant_id).first()
    if not model:
        raise HttpError(404, "Model not found")

    versions = ModelVersion.objects.filter(registered_model=model, tenant_id=tenant_id).order_by(
        "-version"
    )
    return {
        "model_id": str(model.id),
        "model_name": model.name,
        "versions": [
            {
                "id": str(v.id),
                "version": v.version,
                "stage": v.stage,
                "status": v.status,
                "run_id": str(v.run_id) if v.run_id else None,  # type: ignore[attr-defined]
                "storage_path": v.storage_path,
                "metrics": v.metrics,
                "description": v.description,
                "created_at": v.created_at.isoformat(),
            }
            for v in versions
        ],
        "total_count": versions.count(),
    }


@ml_router.post("/models/{model_id}/deploy", auth=require_permission("write:ml"))
def deploy_model(request, model_id: str, payload: dict[str, Any] = Body(...)):
    """Deploy a model version to a serving endpoint."""
    tenant_id = get_tenant_id(request)
    model = RegisteredModel.objects.filter(id=model_id, tenant_id=tenant_id).first()
    if not model:
        raise HttpError(404, "Model not found")

    version_id = payload.get("version_id")
    if not version_id:
        raise HttpError(400, "version_id is required")

    mv = ModelVersion.objects.filter(
        id=version_id, registered_model=model, tenant_id=tenant_id
    ).first()
    if not mv:
        raise HttpError(404, "Model version not found")

    endpoint_name = payload.get("endpoint_name", model.name)
    config = payload.get("config", {})

    # Create or update serving endpoint
    endpoint, created = ModelEndpoint.objects.update_or_create(
        tenant_id=tenant_id,
        name=endpoint_name,
        defaults={
            "model_version": mv,
            "status": ModelEndpoint.STATUS_ACTIVE,
            "config": config,
            "endpoint_path": f"/v1/ml/predict/{endpoint_name}",
        },
    )

    # Promote version to production if requested — requires approval
    if payload.get("promote_to_production", False):
        from apps.approvals.services import ApprovalService

        user = get_current_user(request)
        approval = ApprovalService.request_deployment_approval(
            tenant_id=tenant_id,
            # VOY-ARCH-LAW-00 (P0-F reported, lead-fixed): the deployment item
            # is for THIS model version — the realm is the resource's stated
            # claim, never an invented default.
            realm=mv.realm,
            model_version_id=str(mv.id),
            model_name=model.name,
            version=mv.version,
            requester_id=user.user_id,
            metrics=mv.metrics,
        )

        if approval.status == "approved":
            mv.stage = ModelVersion.STAGE_PRODUCTION
            mv.save(update_fields=["stage"])
        else:
            return {
                "id": str(endpoint.id),
                "name": endpoint.name,
                "status": endpoint.status,
                "endpoint_path": endpoint.endpoint_path,
                "model_version": mv.version,
                "action": "created" if created else "updated",
                "approval_request_id": str(approval.id),
                "approval_status": approval.status,
                "message": (
                    f"Endpoint created/updated but production deployment "
                    f"requires approval. Request {approval.id} is {approval.status}."
                ),
            }

    return {
        "id": str(endpoint.id),
        "name": endpoint.name,
        "status": endpoint.status,
        "endpoint_path": endpoint.endpoint_path,
        "model_version": mv.version,
        "action": "created" if created else "updated",
    }


@ml_router.get("/endpoints/{endpoint_id}/metrics")
def get_endpoint_metrics(request, endpoint_id: str):
    """Get metrics for a model serving endpoint."""
    tenant_id = get_tenant_id(request)
    endpoint = ModelEndpoint.objects.filter(id=endpoint_id, tenant_id=tenant_id).first()
    if not endpoint:
        raise HttpError(404, "Endpoint not found")

    model_version_info = None
    if endpoint.model_version_id:  # type: ignore[attr-defined]
        mv = endpoint.model_version
        model_version_info = {
            "id": str(mv.id),
            "version": mv.version,
            "stage": mv.stage,
            "model_name": mv.registered_model.name,
        }

    return {
        "id": str(endpoint.id),
        "name": endpoint.name,
        "status": endpoint.status,
        "endpoint_path": endpoint.endpoint_path,
        "invocation_count": endpoint.invocation_count,
        "avg_latency_ms": endpoint.avg_latency_ms,
        "config": endpoint.config,
        "model_version": model_version_info,
        "uptime_info": {
            "created_at": endpoint.created_at.isoformat(),
            "updated_at": endpoint.updated_at.isoformat(),
        },
    }
