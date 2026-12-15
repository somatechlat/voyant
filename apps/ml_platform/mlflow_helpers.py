"""MLflow-compatible serialization and filter helpers.

Moved verbatim from apps/ml_platform/mlflow_api.py; every name is
re-exported unchanged from ``apps.ml_platform.mlflow_api``.
"""

from __future__ import annotations

import time
from datetime import UTC, datetime
from typing import Any

from django.db.models import Q

from apps.ml_platform.models import (
    Experiment,
    ModelVersion,
    RegisteredModel,
    Run,
)

# ── Helpers ──────────────────────────────────────────────────────────────────


def _ts_ms(dt: datetime | None) -> int | None:
    """Convert a datetime to epoch milliseconds (MLflow convention)."""
    if dt is None:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=UTC)
    return int(dt.timestamp() * 1000)


def _now_ms() -> int:
    return int(time.time() * 1000)


def _experiment_to_mlflow(exp: Experiment) -> dict[str, Any]:
    """Serialize an Experiment to MLflow response format."""
    tags = exp.tags or {}
    tag_list = (
        [{"key": k, "value": v} for k, v in tags.items()]
        if isinstance(tags, dict)
        else tags
    )
    return {
        "experiment_id": str(exp.id),
        "name": exp.name,
        "artifact_location": exp.artifact_location or "",
        "lifecycle_stage": "active",
        "last_update_time": _ts_ms(exp.updated_at),
        "creation_time": _ts_ms(exp.created_at),
        "tags": tag_list,
    }


def _run_info_to_mlflow(run: Run) -> dict[str, Any]:
    """Serialize Run info to MLflow RunInfo format."""
    status_map = {
        "running": "RUNNING",
        "finished": "FINISHED",
        "failed": "FAILED",
        "killed": "KILLED",
    }
    return {
        "run_uuid": str(run.id),
        "run_id": str(run.id),
        "run_name": run.name or "",
        "experiment_id": str(run.experiment_id),  # type: ignore[attr-defined]
        "status": status_map.get(run.status, run.status.upper()),
        "start_time": _ts_ms(run.started_at),
        "end_time": _ts_ms(run.ended_at),
        "artifact_uri": "",
        "lifecycle_stage": "active",
    }


def _run_to_mlflow(run: Run) -> dict[str, Any]:
    """Serialize full Run (info + data) to MLflow format."""
    params = run.params or {}
    metrics = run.metrics or {}
    tags = run.tags or {}

    param_list = [{"key": k, "value": str(v)} for k, v in params.items()]
    metric_list = [
        {"key": k, "value": v, "timestamp": _now_ms(), "step": 0}
        for k, v in metrics.items()
    ]
    tag_list = [{"key": k, "value": str(v)} for k, v in tags.items()]

    return {
        "info": _run_info_to_mlflow(run),
        "data": {
            "params": param_list,
            "metrics": metric_list,
            "tags": tag_list,
        },
    }


def _registered_model_to_mlflow(model: RegisteredModel) -> dict[str, Any]:
    """Serialize RegisteredModel to MLflow format."""
    tags = model.tags or {}
    tag_list = (
        [{"key": k, "value": v} for k, v in tags.items()]
        if isinstance(tags, dict)
        else tags
    )

    versions = ModelVersion.objects.filter(registered_model=model).order_by("version")
    version_list = [_model_version_brief(mv) for mv in versions]

    return {
        "name": model.name,
        "description": model.description or "",
        "creation_timestamp": _ts_ms(model.created_at),
        "last_updated_timestamp": _ts_ms(model.updated_at),
        "tags": tag_list,
        "latest_versions": version_list,
    }


def _model_version_brief(mv: ModelVersion) -> dict[str, Any]:
    """Brief model version for list endpoints."""
    stage_map = {
        "none": "None",
        "staging": "Staging",
        "production": "Production",
        "archived": "Archived",
    }
    return {
        "version": str(mv.version),
        "current_stage": stage_map.get(mv.stage, mv.stage),
        "run_id": str(mv.run_id) if mv.run_id else "",  # type: ignore[attr-defined]
        "status": "READY",
        "name": mv.registered_model.name if hasattr(mv, "registered_model") else "",
    }


def _model_version_to_mlflow(mv: ModelVersion) -> dict[str, Any]:
    """Full model version serialization."""
    stage_map = {
        "none": "None",
        "staging": "Staging",
        "production": "Production",
        "archived": "Archived",
    }
    return {
        "version": str(mv.version),
        "name": mv.registered_model.name,
        "current_stage": stage_map.get(mv.stage, mv.stage),
        "description": mv.description or "",
        "status": "READY",
        "run_id": str(mv.run_id) if mv.run_id else "",  # type: ignore[attr-defined]
        "run_link": "",
        "source": mv.storage_path or "",
        "creation_timestamp": _ts_ms(mv.created_at),
        "last_updated_timestamp": _ts_ms(mv.updated_at),
    }


def _mlflow_tags_to_dict(tags: list[dict] | None) -> dict[str, Any]:
    """Convert MLflow [{key, value}] tag list to a plain dict."""
    if not tags:
        return {}
    return {t["key"]: t["value"] for t in tags if "key" in t and "value" in t}


def _parse_filter(filter_str: str | None) -> Q:
    """Parse a simple MLflow filter string into a Django Q object.

    Supports: `name = 'value'`, `name LIKE '%value%'`
    Returns empty Q (match-all) for unparseable input.
    """
    if not filter_str:
        return Q()

    import re

    # Match patterns like: name = 'value' or name LIKE '%value%'
    exact_match = re.match(r"(\w+)\s*=\s*'([^']*)'", filter_str)
    if exact_match:
        field, value = exact_match.group(1), exact_match.group(2)
        if field == "name":
            return Q(name=value)
        return Q()

    like_match = re.match(r"(\w+)\s+LIKE\s+'([^']*)'", filter_str, re.IGNORECASE)
    if like_match:
        field, pattern = like_match.group(1), like_match.group(2)
        django_pattern = pattern.replace("%", "").replace("_", "?")
        if field == "name":
            return Q(name__icontains=django_pattern)
        return Q()

    return Q()


def _parse_run_filter(filter_str: str | None) -> Q:
    """Parse MLflow run search filter into Django Q object.

    Supports: `status = 'RUNNING'`, `tags.key = 'value'`,
              `params.key = 'value'`, `metrics.key > 0.5`
    """
    if not filter_str:
        return Q()

    import re

    q = Q()
    # Split on AND (case-insensitive)
    clauses = re.split(r"\s+AND\s+", filter_str, flags=re.IGNORECASE)

    for clause in clauses:
        clause = clause.strip()

        # status = 'value'
        m = re.match(r"status\s*=\s*'([^']*)'", clause)
        if m:
            status_map = {
                "RUNNING": "running",
                "FINISHED": "finished",
                "FAILED": "failed",
                "KILLED": "killed",
            }
            q &= Q(status=status_map.get(m.group(1).upper(), m.group(1).lower()))
            continue

        # tags.`key` = 'value' or tags.key = 'value'
        m = re.match(r"tags\.`?([^`']+?)`?\s*=\s*'([^']*)'", clause)
        if m:
            # JSONField containment for tags
            q &= Q(tags__contains={m.group(1): m.group(2)})
            continue

        # params.`key` = 'value'
        m = re.match(r"params\.`?([^`']+?)`?\s*=\s*'([^']*)'", clause)
        if m:
            q &= Q(params__contains={m.group(1): m.group(2)})
            continue

    return q
