"""MLflow-Compatible API — run endpoints.

Endpoint functions moved verbatim from apps/ml_platform/mlflow_api.py.
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from ninja import Body
from ninja.errors import HttpError

from apps.core.middleware import get_tenant_id
from apps.core.security.auth import require_permission
from apps.ml_platform.mlflow_helpers import (
    _mlflow_tags_to_dict,
    _parse_run_filter,
    _run_info_to_mlflow,
    _run_to_mlflow,
)
from apps.ml_platform.mlflow_router import mlflow_router
from apps.ml_platform.models import (
    Experiment,
    Run,
)

# ── Run Endpoints ────────────────────────────────────────────────────────────


@mlflow_router.post(
    "/runs/create",
    auth=require_permission("write:ml"),
)
def mlflow_create_run(request, payload: dict[str, Any] = Body(...)):
    """Create a run (MLflow-compatible)."""
    tenant_id = get_tenant_id(request)
    exp_id = payload.get("experiment_id")
    if not exp_id:
        raise HttpError(400, "experiment_id is required")

    exp = Experiment.objects.filter(id=exp_id, tenant_id=tenant_id).first()
    if not exp:
        raise HttpError(404, "Experiment not found")

    run_name = payload.get("run_name", "")
    tags = _mlflow_tags_to_dict(payload.get("tags"))

    run = Run.objects.create(
        tenant_id=tenant_id,
        experiment=exp,
        name=run_name,
        tags=tags,
    )
    return {"run": _run_info_to_mlflow(run)}


@mlflow_router.get("/runs/get")
def mlflow_get_run(request, run_id: str = None, run_uuid: str = None):  # type: ignore[reportArgumentType]
    """Get a run (MLflow-compatible)."""
    rid = run_id or run_uuid
    if not rid:
        raise HttpError(400, "run_id is required")

    tenant_id = get_tenant_id(request)
    run = Run.objects.filter(id=rid, tenant_id=tenant_id).first()
    if not run:
        raise HttpError(404, "Run not found")

    return {"run": _run_to_mlflow(run)}


@mlflow_router.post(
    "/runs/update",
    auth=require_permission("write:ml"),
)
def mlflow_update_run(request, payload: dict[str, Any] = Body(...)):
    """Update a run (MLflow-compatible)."""
    tenant_id = get_tenant_id(request)
    rid = payload.get("run_id") or payload.get("run_uuid")
    if not rid:
        raise HttpError(400, "run_id is required")

    run = Run.objects.filter(id=rid, tenant_id=tenant_id).first()
    if not run:
        raise HttpError(404, "Run not found")

    status_str = payload.get("status")
    if status_str:
        status_map = {
            "RUNNING": "running",
            "FINISHED": "finished",
            "FAILED": "failed",
            "KILLED": "killed",
        }
        run.status = status_map.get(status_str.upper(), status_str.lower())

        if run.status in ("finished", "failed", "killed"):
            end_time = payload.get("end_time")
            if end_time:
                run.ended_at = datetime.fromtimestamp(end_time / 1000, tz=UTC)
            else:
                run.ended_at = datetime.now(UTC)

    if "run_name" in payload:
        run.name = payload["run_name"]

    run.save()
    return {"run_info": _run_info_to_mlflow(run)}


@mlflow_router.post("/runs/search")
def mlflow_search_runs(request, payload: dict[str, Any] = Body(...)):
    """Search runs (MLflow-compatible)."""
    tenant_id = get_tenant_id(request)
    experiment_ids = payload.get("experiment_ids", [])

    if experiment_ids:
        qs = Run.objects.filter(
            experiment_id__in=experiment_ids,
            tenant_id=tenant_id,
        )
    else:
        qs = Run.objects.filter(tenant_id=tenant_id)

    # Apply filter
    filter_str = payload.get("filter")
    q = _parse_run_filter(filter_str)
    if q:
        qs = qs.filter(q)

    # Ordering
    order_by = payload.get("order_by", [])
    if order_by:
        for ob in order_by:
            if ob.startswith("start_time"):
                qs = qs.order_by("-started_at")
            elif ob.startswith("end_time"):
                qs = qs.order_by("-ended_at")
    else:
        qs = qs.order_by("-started_at")

    # Pagination
    max_results = payload.get("max_results", 1000)
    offset = 0
    page_token = payload.get("page_token")
    if page_token:
        try:
            offset = int(page_token)
        except (ValueError, TypeError):
            offset = 0

    runs = list(qs[offset : offset + max_results])
    next_token = str(offset + max_results) if len(runs) == max_results else None

    result: dict[str, Any] = {
        "runs": [_run_to_mlflow(r) for r in runs],
    }
    if next_token:
        result["next_page_token"] = next_token

    return result


@mlflow_router.post(
    "/runs/delete",
    auth=require_permission("write:ml"),
)
def mlflow_delete_run(request, payload: dict[str, Any] = Body(...)):
    """Delete a run (MLflow-compatible)."""
    tenant_id = get_tenant_id(request)
    rid = payload.get("run_id") or payload.get("run_uuid")
    if not rid:
        raise HttpError(400, "run_id is required")

    deleted, _ = Run.objects.filter(id=rid, tenant_id=tenant_id).delete()
    if not deleted:
        raise HttpError(404, "Run not found")
    return {}


@mlflow_router.post(
    "/runs/log-metric",
    auth=require_permission("write:ml"),
)
def mlflow_log_metric(request, payload: dict[str, Any] = Body(...)):
    """Log a single metric for a run (MLflow-compatible)."""
    tenant_id = get_tenant_id(request)
    rid = payload.get("run_id") or payload.get("run_uuid")
    key = payload.get("key")
    value = payload.get("value")

    if not rid:
        raise HttpError(400, "run_id is required")
    if not key:
        raise HttpError(400, "key is required")
    if value is None:
        raise HttpError(400, "value is required")

    run = Run.objects.filter(id=rid, tenant_id=tenant_id).first()
    if not run:
        raise HttpError(404, "Run not found")

    metrics = run.metrics or {}
    metrics[key] = value
    run.metrics = metrics
    run.save(update_fields=["metrics", "updated_at"])
    return {}


@mlflow_router.post(
    "/runs/log-parameter",
    auth=require_permission("write:ml"),
)
def mlflow_log_parameter(request, payload: dict[str, Any] = Body(...)):
    """Log a single parameter for a run (MLflow-compatible)."""
    tenant_id = get_tenant_id(request)
    rid = payload.get("run_id") or payload.get("run_uuid")
    key = payload.get("key")
    value = payload.get("value")

    if not rid:
        raise HttpError(400, "run_id is required")
    if not key:
        raise HttpError(400, "key is required")

    run = Run.objects.filter(id=rid, tenant_id=tenant_id).first()
    if not run:
        raise HttpError(404, "Run not found")

    params = run.params or {}
    params[key] = value
    run.params = params
    run.save(update_fields=["params", "updated_at"])
    return {}


@mlflow_router.post(
    "/runs/log-batch",
    auth=require_permission("write:ml"),
)
def mlflow_log_batch(request, payload: dict[str, Any] = Body(...)):
    """Log metrics, params, and tags in a single batch (MLflow-compatible)."""
    tenant_id = get_tenant_id(request)
    rid = payload.get("run_id") or payload.get("run_uuid")
    if not rid:
        raise HttpError(400, "run_id is required")

    run = Run.objects.filter(id=rid, tenant_id=tenant_id).first()
    if not run:
        raise HttpError(404, "Run not found")

    updated_fields = set()

    # Batch metrics
    batch_metrics = payload.get("metrics", [])
    if batch_metrics:
        metrics = run.metrics or {}
        for m in batch_metrics:
            metrics[m["key"]] = m["value"]
        run.metrics = metrics
        updated_fields.add("metrics")

    # Batch params
    batch_params = payload.get("params", [])
    if batch_params:
        params = run.params or {}
        for p in batch_params:
            params[p["key"]] = p["value"]
        run.params = params
        updated_fields.add("params")

    # Batch tags
    batch_tags = payload.get("tags", [])
    if batch_tags:
        tags = run.tags or {}
        for t in batch_tags:
            tags[t["key"]] = t["value"]
        run.tags = tags
        updated_fields.add("tags")

    if updated_fields:
        updated_fields.add("updated_at")
        run.save(update_fields=list(updated_fields))

    return {}
