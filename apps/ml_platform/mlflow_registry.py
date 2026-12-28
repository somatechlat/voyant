"""MLflow-Compatible API — registered-model and model-version endpoints.

Endpoint functions moved verbatim from apps/ml_platform/mlflow_api.py.
"""

from __future__ import annotations

from typing import Any

from ninja import Body
from ninja.errors import HttpError

from apps.core.middleware import get_tenant_id
from apps.core.security.auth import require_permission
from apps.ml_platform.mlflow_helpers import (
    _mlflow_tags_to_dict,
    _model_version_to_mlflow,
    _parse_filter,
    _registered_model_to_mlflow,
)
from apps.ml_platform.mlflow_router import mlflow_router
from apps.ml_platform.models import (
    ModelVersion,
    RegisteredModel,
    Run,
)

# ── Registered Model Endpoints ───────────────────────────────────────────────


@mlflow_router.post(
    "/registered-models/create",
    auth=require_permission("write:ml"),
)
def mlflow_create_registered_model(request, payload: dict[str, Any] = Body(...)):
    """Create a registered model (MLflow-compatible)."""
    tenant_id = get_tenant_id(request)
    name = payload.get("name")
    if not name:
        raise HttpError(400, "Model name is required")

    if RegisteredModel.objects.filter(tenant_id=tenant_id, name=name).exists():
        raise HttpError(400, f"Registered model '{name}' already exists")

    model = RegisteredModel.objects.create(
        tenant_id=tenant_id,
        name=name,
        description=payload.get("description", ""),
        tags=_mlflow_tags_to_dict(payload.get("tags")),
    )
    return {"registered_model": _registered_model_to_mlflow(model)}


@mlflow_router.get("/registered-models/get")
def mlflow_get_registered_model(request, name: str = None):  # type: ignore[reportArgumentType]
    """Get a registered model by name (MLflow-compatible)."""
    if not name:
        raise HttpError(400, "name query parameter is required")

    tenant_id = get_tenant_id(request)
    model = RegisteredModel.objects.filter(name=name, tenant_id=tenant_id).first()
    if not model:
        raise HttpError(404, f"Registered model '{name}' not found")

    return {"registered_model": _registered_model_to_mlflow(model)}


@mlflow_router.get("/registered-models/search")
def mlflow_search_registered_models(
    request,
    filter: str = None,  # type: ignore[reportArgumentType]
    max_results: int = 100,
    order_by: str = None,  # type: ignore[reportArgumentType]
    page_token: str = None,  # type: ignore[reportArgumentType]
):
    """Search registered models (MLflow-compatible)."""
    tenant_id = get_tenant_id(request)
    qs = RegisteredModel.objects.filter(tenant_id=tenant_id)

    q = _parse_filter(filter)
    if q:
        qs = qs.filter(q)

    if order_by:
        for ob in order_by.split(","):
            ob = ob.strip()
            if "name" in ob:
                qs = qs.order_by("name")
    else:
        qs = qs.order_by("name")

    offset = 0
    if page_token:
        try:
            offset = int(page_token)
        except (ValueError, TypeError):
            offset = 0

    models = list(qs[offset : offset + max_results])
    next_token = str(offset + max_results) if len(models) == max_results else None

    result: dict[str, Any] = {
        "registered_models": [_registered_model_to_mlflow(m) for m in models],
    }
    if next_token:
        result["next_page_token"] = next_token

    return result


# ── Model Version Endpoints ──────────────────────────────────────────────────


@mlflow_router.post(
    "/model-versions/create",
    auth=require_permission("write:ml"),
)
def mlflow_create_model_version(request, payload: dict[str, Any] = Body(...)):
    """Create a model version (MLflow-compatible)."""
    tenant_id = get_tenant_id(request)
    name = payload.get("name")
    if not name:
        raise HttpError(400, "Registered model name is required")

    model = RegisteredModel.objects.filter(name=name, tenant_id=tenant_id).first()
    if not model:
        raise HttpError(404, f"Registered model '{name}' not found")

    last_version = ModelVersion.objects.filter(registered_model=model).order_by("-version").first()
    new_version = (last_version.version + 1) if last_version else 1

    # Resolve run_id if provided
    run_id = payload.get("run_id")
    run_obj = None
    if run_id:
        run_obj = Run.objects.filter(id=run_id, tenant_id=tenant_id).first()

    mv = ModelVersion.objects.create(
        tenant_id=tenant_id,
        registered_model=model,
        version=new_version,
        run=run_obj,
        storage_path=payload.get("source", ""),
        description=payload.get("description", ""),
    )
    return {"model_version": _model_version_to_mlflow(mv)}


@mlflow_router.get("/model-versions/get")
def mlflow_get_model_version(
    request,
    name: str = None,  # type: ignore[reportArgumentType]
    version: str = None,  # type: ignore[reportArgumentType]
):
    """Get a model version (MLflow-compatible)."""
    if not name or not version:
        raise HttpError(400, "Both name and version query parameters are required")

    tenant_id = get_tenant_id(request)
    model = RegisteredModel.objects.filter(name=name, tenant_id=tenant_id).first()
    if not model:
        raise HttpError(404, f"Registered model '{name}' not found")

    try:
        ver_int = int(version)
    except (ValueError, TypeError):
        raise HttpError(400, "version must be an integer")

    mv = ModelVersion.objects.filter(
        registered_model=model, version=ver_int, tenant_id=tenant_id
    ).first()
    if not mv:
        raise HttpError(404, f"Model version {version} not found for '{name}'")

    return {"model_version": _model_version_to_mlflow(mv)}


@mlflow_router.post(
    "/model-versions/update",
    auth=require_permission("write:ml"),
)
def mlflow_update_model_version(request, payload: dict[str, Any] = Body(...)):
    """Update a model version (MLflow-compatible)."""
    tenant_id = get_tenant_id(request)
    name = payload.get("name")
    version = payload.get("version")

    if not name or not version:
        raise HttpError(400, "Both name and version are required")

    model = RegisteredModel.objects.filter(name=name, tenant_id=tenant_id).first()
    if not model:
        raise HttpError(404, f"Registered model '{name}' not found")

    try:
        ver_int = int(version)
    except (ValueError, TypeError):
        raise HttpError(400, "version must be an integer")

    mv = ModelVersion.objects.filter(
        registered_model=model, version=ver_int, tenant_id=tenant_id
    ).first()
    if not mv:
        raise HttpError(404, f"Model version {version} not found for '{name}'")

    if "description" in payload:
        mv.description = payload["description"]

    if "stage" in payload:
        stage_map = {
            "None": "none",
            "Staging": "staging",
            "Production": "production",
            "Archived": "archived",
        }
        new_stage = stage_map.get(payload["stage"], payload["stage"].lower())
        mv.stage = new_stage

    mv.save()
    return {"model_version": _model_version_to_mlflow(mv)}
