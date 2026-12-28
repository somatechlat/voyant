"""ML Platform API — Experiment and Run endpoints.

Endpoint functions moved verbatim from apps/ml_platform/api.py.
"""

from __future__ import annotations

from typing import Any

from ninja import Body
from ninja.errors import HttpError

from apps.core.middleware import get_tenant_id
from apps.core.security.auth import require_permission
from apps.ml_platform.api_router import ml_router
from apps.ml_platform.models import (
    Experiment,
    Run,
)

# ── Experiments ──────────────────────────────────────────────────────────────


@ml_router.get("/experiments")
def list_experiments(request):
    """List all experiments."""
    tenant_id = get_tenant_id(request)
    exps = Experiment.objects.filter(tenant_id=tenant_id).order_by("-created_at")
    return [
        {
            "id": str(e.id),
            "name": e.name,
            "description": e.description,
            "tags": e.tags,
            "run_count": e.runs.count(),  # type: ignore[attr-defined]
            "created_at": e.created_at.isoformat(),
        }
        for e in exps
    ]


@ml_router.post("/experiments", auth=require_permission("write:ml"))
def create_experiment(request, payload: dict[str, Any] = Body(...)):
    """Create a new experiment."""
    tenant_id = get_tenant_id(request)
    exp = Experiment.objects.create(
        tenant_id=tenant_id,
        name=payload["name"],
        description=payload.get("description", ""),
        tags=payload.get("tags", {}),
    )
    return {"id": str(exp.id), "name": exp.name, "status": "created"}


@ml_router.get("/experiments/{experiment_id}")
def get_experiment(request, experiment_id: str):
    """Get experiment with its runs."""
    tenant_id = get_tenant_id(request)
    exp = Experiment.objects.filter(id=experiment_id, tenant_id=tenant_id).first()
    if not exp:
        raise HttpError(404, "Experiment not found")

    runs = Run.objects.filter(experiment=exp).order_by("-started_at")[:50]
    return {
        "id": str(exp.id),
        "name": exp.name,
        "description": exp.description,
        "tags": exp.tags,
        "runs": [
            {
                "id": str(r.id),
                "name": r.name,
                "status": r.status,
                "params": r.params,
                "metrics": r.metrics,
                "started_at": r.started_at.isoformat(),
                "ended_at": r.ended_at.isoformat() if r.ended_at else None,
            }
            for r in runs
        ],
    }


# ── Runs ─────────────────────────────────────────────────────────────────────


@ml_router.post("/experiments/{experiment_id}/runs", auth=require_permission("write:ml"))
def create_run(request, experiment_id: str, payload: dict[str, Any] = Body(...)):
    """Log a new run for an experiment."""
    tenant_id = get_tenant_id(request)
    exp = Experiment.objects.filter(id=experiment_id, tenant_id=tenant_id).first()
    if not exp:
        raise HttpError(404, "Experiment not found")

    run = Run.objects.create(
        tenant_id=tenant_id,
        experiment=exp,
        name=payload.get("name", ""),
        params=payload.get("params", {}),
        metrics=payload.get("metrics", {}),
        tags=payload.get("tags", {}),
    )
    return {"id": str(run.id), "status": run.status}


@ml_router.put("/runs/{run_id}/metrics", auth=require_permission("write:ml"))
def update_run_metrics(request, run_id: str, payload: dict[str, Any] = Body(...)):
    """Update metrics for a run."""
    tenant_id = get_tenant_id(request)
    run = Run.objects.filter(id=run_id, tenant_id=tenant_id).first()
    if not run:
        raise HttpError(404, "Run not found")

    metrics = run.metrics or {}
    metrics.update(payload.get("metrics", {}))
    run.metrics = metrics

    if payload.get("status"):
        run.status = payload["status"]
    if payload.get("status") in ("finished", "failed", "killed"):
        from datetime import UTC, datetime

        run.ended_at = datetime.now(UTC)

    run.save()
    return {"id": str(run.id), "status": run.status, "metrics": run.metrics}
