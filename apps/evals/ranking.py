"""Grid-search ranking with per-case breakdown (Phase 1.4 · VOY-F-066.02).

Each completed run of a suite is one configuration (the run's ``config`` knob
values); the ranking orders configurations by a computed quality metric and
carries the per-case breakdown (case × evaluator score + verdict) next to every
ranked configuration. A run with no per-case metrics is never given an invented
value: it is listed with ``rank=None`` and an empty breakdown.
"""

from __future__ import annotations

from typing import Any

from apps.evals.models import EvalMetric, EvalRun

__all__ = ["RANKING_METRICS", "rank_suite_runs"]

RANKING_METRICS = ("pass_rate", "mean_score")
_ORDERS = ("desc", "asc")


def _per_case(run: EvalRun) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    metrics = run.metrics.filter(scope=EvalMetric.Scope.CASE).select_related("test_case")
    for metric in metrics.order_by("created_at", "evaluator_label"):
        rows.append(
            {
                "case_id": str(metric.test_case_id) if metric.test_case_id else None,
                "case_name": metric.test_case.name if metric.test_case else None,
                "evaluator_key": metric.evaluator_key,
                "evaluator_label": metric.evaluator_label,
                "score": metric.score,
                "passed": metric.passed,
            }
        )
    return rows


def _values(per_case: list[dict[str, Any]]) -> tuple[float | None, float | None, int]:
    """Return ``(pass_rate, mean_score, case_count)`` from per-case rows."""
    rows = [row for row in per_case if row.get("passed") is not None]
    scores = [float(row["score"]) for row in per_case if row.get("score") is not None]
    pass_rate = sum(1 for row in rows if row["passed"] is True) / len(rows) if rows else None
    mean_score = sum(scores) / len(scores) if scores else None
    return pass_rate, mean_score, len(per_case)


def rank_suite_runs(
    tenant_id: str,
    suite_id: Any,
    *,
    metric: str = "pass_rate",
    order: str = "desc",
    limit: int = 50,
) -> list[dict[str, Any]]:
    """Rank a suite's completed runs by ``metric`` with per-case breakdowns."""
    if metric not in RANKING_METRICS:
        raise ValueError(f"metric must be one of {RANKING_METRICS}, got {metric!r}")
    if order not in _ORDERS:
        raise ValueError(f"order must be one of {_ORDERS}, got {order!r}")
    if limit < 1 or limit > 500:
        raise ValueError("limit must be between 1 and 500")

    runs = list(
        EvalRun.objects.filter(
            tenant_id=tenant_id,
            suite_id=suite_id,
            status=EvalRun.Status.COMPLETED,
        ).order_by("-finished_at", "-started_at")[:500]
    )
    scored: list[dict[str, Any]] = []
    unscored: list[dict[str, Any]] = []
    for run in runs:
        per_case = _per_case(run)
        pass_rate, mean_score, case_count = _values(per_case)
        value = pass_rate if metric == "pass_rate" else mean_score
        entry: dict[str, Any] = {
            "run_id": str(run.id),
            "suite_id": str(run.suite_id),
            "target_label": run.target_label,
            "triggered_by": run.triggered_by,
            "config": run.config,
            "metric": metric,
            "value": value,
            "pass_rate": pass_rate,
            "mean_score": mean_score,
            "case_count": case_count,
            "per_case": per_case,
        }
        if value is None:
            entry["rank"] = None
            unscored.append(entry)
        else:
            scored.append(entry)

    reverse = order == "desc"
    scored.sort(key=lambda e: (-e["value"] if reverse else e["value"], e["run_id"]))
    ranked: list[dict[str, Any]] = []
    for index, entry in enumerate(scored, start=1):
        entry["rank"] = index
        ranked.append(entry)
    return (ranked + unscored)[:limit]
