"""ML Platform API — Prediction and deployment-monitoring endpoints.

Endpoint functions moved verbatim from apps/ml_platform/api.py.
"""

from __future__ import annotations

import logging
from typing import Any

from ninja.errors import HttpError

from apps.core.middleware import get_tenant_id
from apps.core.security.auth import require_permission
from apps.ml_platform.api_router import ml_router
from apps.ml_platform.models import (
    ModelEndpoint,
    ModelVersion,
    ServingMetric,
)

logger = logging.getLogger("apps.ml_platform.api")

# ── Prediction Endpoints ────────────────────────────────────────────────────


@ml_router.post("/predict/{endpoint_name}", auth=require_permission("write:ml"))
def predict(request, endpoint_name: str, payload: dict[str, Any]):
    """
    Real-time prediction endpoint.

    Accepts input data and routes to the loaded model for the named endpoint.
    Returns prediction results with latency information.

    Body::

        {"input_data": [1, 2, 3, 4]}  or  {"input_data": {"features": [...]}}
    """
    tenant_id = get_tenant_id(request)
    endpoint = ModelEndpoint.objects.filter(
        name=endpoint_name, tenant_id=tenant_id
    ).first()
    if not endpoint:
        raise HttpError(404, f"Endpoint '{endpoint_name}' not found")

    input_data = payload.get("input_data")
    if input_data is None:
        raise HttpError(400, "input_data is required in the request body")

    try:
        from apps.ml_platform.serving import get_serving_engine

        engine = get_serving_engine()
        result = engine.predict(str(endpoint.id), input_data)
        return result
    except ValueError as exc:
        raise HttpError(404, str(exc))
    except RuntimeError as exc:
        raise HttpError(422, str(exc))
    except Exception as exc:
        logger.exception("Prediction failed for endpoint %s", endpoint_name)
        raise HttpError(500, f"Prediction failed: {exc}")


@ml_router.post("/predict-batch/{endpoint_name}", auth=require_permission("write:ml"))
def predict_batch(request, endpoint_name: str, payload: dict[str, Any]):
    """
    Batch prediction.

    Scores every item in ``input_dataset`` through the serving engine's
    single-predict path and returns the aggregated predictions.

    Body::

        {"input_dataset": [{"features": [1,2]}, {"features": [3,4]}, ...]}
    """
    tenant_id = get_tenant_id(request)
    endpoint = ModelEndpoint.objects.filter(
        name=endpoint_name, tenant_id=tenant_id
    ).first()
    if not endpoint:
        raise HttpError(404, f"Endpoint '{endpoint_name}' not found")

    input_dataset = payload.get("input_dataset")
    if not input_dataset or not isinstance(input_dataset, list):
        raise HttpError(400, "input_dataset (list) is required in the request body")

    try:
        from apps.ml_platform.serving import get_serving_engine

        engine = get_serving_engine()
        result = engine.batch_predict(str(endpoint.id), input_dataset)
        return result
    except ValueError as exc:
        raise HttpError(404, str(exc))
    except Exception as exc:
        logger.exception("Batch prediction failed for endpoint %s", endpoint_name)
        raise HttpError(500, f"Batch prediction failed: {exc}")


# ── Deployment Monitoring & Management ───────────────────────────────────────


@ml_router.get("/deployments/{deployment_id}/metrics")
def get_deployment_metrics(request, deployment_id: str):
    """
    Get serving performance metrics for a deployment.

    Returns latency percentiles (p50/p95/p99), throughput, error rate,
    and request counts from the most recent metric buckets.
    """
    tenant_id = get_tenant_id(request)
    endpoint = ModelEndpoint.objects.filter(
        id=deployment_id, tenant_id=tenant_id
    ).first()
    if not endpoint:
        raise HttpError(404, "Deployment not found")

    metrics = ServingMetric.objects.filter(
        deployment=endpoint
    ).order_by("-timestamp")[:60]  # Last 60 minutes

    return {
        "deployment_id": str(endpoint.id),
        "deployment_name": endpoint.name,
        "total_invocations": endpoint.invocation_count,
        "avg_latency_ms": endpoint.avg_latency_ms,
        "metrics": [
            {
                "timestamp": m.timestamp.isoformat(),
                "latency_p50": m.latency_p50,
                "latency_p95": m.latency_p95,
                "latency_p99": m.latency_p99,
                "throughput_rps": m.throughput_rps,
                "error_rate": m.error_rate,
                "request_count": m.request_count,
            }
            for m in metrics
        ],
    }


@ml_router.post(
    "/deployments/{deployment_id}/rollback", auth=require_permission("write:ml")
)
def rollback_deployment(request, deployment_id: str, payload: dict[str, Any] | None = None):
    """
    Rollback a deployment to the previous model version.

    Finds the current production version, demotes it, and promotes the
    previous version. Updates the endpoint to point to the new version.

    Body (optional)::

        {"target_version_id": "uuid-of-specific-version"}  — if omitted, auto-detects previous
    """
    tenant_id = get_tenant_id(request)
    endpoint = ModelEndpoint.objects.filter(
        id=deployment_id, tenant_id=tenant_id
    ).first()
    if not endpoint:
        raise HttpError(404, "Deployment not found")

    if not endpoint.model_version_id:
        raise HttpError(400, "Deployment has no model version to rollback from")

    current_mv = endpoint.model_version
    payload = payload or {}

    # Determine target version
    target_version_id = payload.get("target_version_id")
    if target_version_id:
        target_mv = ModelVersion.objects.filter(
            id=target_version_id,
            registered_model=current_mv.registered_model,
            tenant_id=tenant_id,
        ).first()
        if not target_mv:
            raise HttpError(404, "Target model version not found")
    else:
        # Auto-find the previous version
        target_mv = (
            ModelVersion.objects.filter(
                registered_model=current_mv.registered_model,
                version__lt=current_mv.version,
                tenant_id=tenant_id,
            )
            .order_by("-version")
            .first()
        )
        if not target_mv:
            raise HttpError(
                400, "No previous version available for rollback"
            )

    # Demote current version
    current_mv.stage = ModelVersion.STAGE_ARCHIVED
    current_mv.save(update_fields=["stage", "updated_at"])

    # Promote target version
    target_mv.stage = ModelVersion.STAGE_PRODUCTION
    target_mv.save(update_fields=["stage", "updated_at"])

    # Update endpoint
    endpoint.model_version = target_mv
    endpoint.save(update_fields=["model_version", "updated_at"])

    # Evict old model from serving cache (best-effort)
    try:
        from apps.ml_platform.serving import get_serving_engine

        engine = get_serving_engine()
        from apps.ml_platform.serving import _model_cache

        _model_cache.remove(str(current_mv.id))
        # Pre-load the rollback target
        engine.load_model(str(target_mv.id))
    except Exception:
        logger.debug("Cache management during rollback failed", exc_info=True)

    return {
        "deployment_id": str(endpoint.id),
        "deployment_name": endpoint.name,
        "action": "rollback",
        "from_version": current_mv.version,
        "to_version": target_mv.version,
        "to_version_id": str(target_mv.id),
    }


