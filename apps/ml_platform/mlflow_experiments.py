"""MLflow-Compatible API — experiment endpoints.

Endpoint functions moved verbatim from apps/ml_platform/mlflow_api.py.
"""

from __future__ import annotations

from typing import Any

from ninja import Body
from ninja.errors import HttpError

from apps.core.middleware import get_tenant_id
from apps.core.security.auth import require_permission
from apps.ml_platform.mlflow_helpers import (
    _experiment_to_mlflow,
    _mlflow_tags_to_dict,
    _parse_filter,
)
from apps.ml_platform.mlflow_router import mlflow_router
from apps.ml_platform.models import (
    Experiment,
)

# ── Experiment Endpoints ─────────────────────────────────────────────────────


@mlflow_router.post(
    "/experiments/create",
    auth=require_permission("write:ml"),
)
def mlflow_create_experiment(request, payload: dict[str, Any] = Body(...)):
    """Create an experiment (MLflow-compatible)."""
    tenant_id = get_tenant_id(request)
    name = payload.get("name")
    if not name:
        raise HttpError(400, "Experiment name is required")

    if Experiment.objects.filter(tenant_id=tenant_id, name=name).exists():
        raise HttpError(400, f"Experiment '{name}' already exists")

    exp = Experiment.objects.create(
        tenant_id=tenant_id,
        name=name,
        artifact_location=payload.get("artifact_location", ""),
        tags=_mlflow_tags_to_dict(payload.get("tags")),
    )
    return {"experiment_id": str(exp.id)}


@mlflow_router.get("/experiments/get")
def mlflow_get_experiment(
    request,
    experiment_id: str = None,
    experiment_name: str = None,  # type: ignore[reportArgumentType]
):
    """Get experiment by ID or name (MLflow-compatible)."""
    tenant_id = get_tenant_id(request)

    if experiment_id:
        exp = Experiment.objects.filter(id=experiment_id, tenant_id=tenant_id).first()
    elif experiment_name:
        exp = Experiment.objects.filter(name=experiment_name, tenant_id=tenant_id).first()
    else:
        raise HttpError(400, "Either experiment_id or experiment_name is required")

    if not exp:
        raise HttpError(404, "Experiment not found")

    return {"experiment": _experiment_to_mlflow(exp)}


@mlflow_router.get("/experiments/search")
def mlflow_search_experiments(
    request,
    filter: str = None,  # type: ignore[reportArgumentType]
    max_results: int = 1000,
    order_by: str = None,  # type: ignore[reportArgumentType]
    page_token: str = None,  # type: ignore[reportArgumentType]
):
    """Search experiments (MLflow-compatible)."""
    tenant_id = get_tenant_id(request)
    qs = Experiment.objects.filter(tenant_id=tenant_id)

    # Apply filter
    q = _parse_filter(filter)
    if q:
        qs = qs.filter(q)

    # Apply ordering
    if order_by:
        for ob in order_by.split(","):
            ob = ob.strip()
            if ob.startswith("name"):
                qs = qs.order_by("name")
            elif ob.startswith("creation_time"):
                qs = qs.order_by("created_at")
            elif ob.startswith("last_update_time"):
                qs = qs.order_by("updated_at")
    else:
        qs = qs.order_by("name")

    # Pagination via offset from page_token
    offset = 0
    if page_token:
        try:
            offset = int(page_token)
        except (ValueError, TypeError):
            offset = 0

    experiments = list(qs[offset : offset + max_results])
    next_token = str(offset + max_results) if len(experiments) == max_results else None

    result: dict[str, Any] = {
        "experiments": [_experiment_to_mlflow(e) for e in experiments],
    }
    if next_token:
        result["next_page_token"] = next_token

    return result


@mlflow_router.post(
    "/experiments/update",
    auth=require_permission("write:ml"),
)
def mlflow_update_experiment(request, payload: dict[str, Any] = Body(...)):
    """Update an experiment (MLflow-compatible)."""
    tenant_id = get_tenant_id(request)
    exp_id = payload.get("experiment_id")
    if not exp_id:
        raise HttpError(400, "experiment_id is required")

    exp = Experiment.objects.filter(id=exp_id, tenant_id=tenant_id).first()
    if not exp:
        raise HttpError(404, "Experiment not found")

    if "new_name" in payload:
        new_name = payload["new_name"]
        if (
            Experiment.objects.filter(tenant_id=tenant_id, name=new_name)
            .exclude(id=exp.id)
            .exists()
        ):
            raise HttpError(400, f"Experiment '{new_name}' already exists")
        exp.name = new_name

    if "tags" in payload:
        exp.tags = _mlflow_tags_to_dict(payload["tags"])

    exp.save()
    return {}


@mlflow_router.post(
    "/experiments/delete",
    auth=require_permission("write:ml"),
)
def mlflow_delete_experiment(request, payload: dict[str, Any] = Body(...)):
    """Delete (soft-delete) an experiment (MLflow-compatible)."""
    tenant_id = get_tenant_id(request)
    exp_id = payload.get("experiment_id")
    if not exp_id:
        raise HttpError(400, "experiment_id is required")

    deleted, _ = Experiment.objects.filter(id=exp_id, tenant_id=tenant_id).delete()
    if not deleted:
        raise HttpError(404, "Experiment not found")
    return {}
