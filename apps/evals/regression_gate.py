"""Regression gate — a quality drop fails with a named reason (Phase 1.4).

Implements VOY-F-066 acceptance criterion (a): "A regression eval fails the
build when quality drops below threshold." Quality of a run is the mean of its
per-case metric scores (``scope="case"``). The gate returns a named code +
human-readable reason for every failure — never a bare boolean:

* ``run_not_completed`` — a failed/running run has no measured quality;
* ``no_metrics`` — a completed run carries no per-case score;
* ``quality_below_threshold`` — mean score is below the configured threshold;
* ``baseline_missing`` — a drop tolerance was given with no baseline run;
* ``baseline_invalid`` — the baseline run is not a completed scored run;
* ``quality_drop_exceeds_tolerance`` — mean score dropped more than allowed.

Thresholds may come from the suite metadata ``regression`` mapping
(``{"threshold": 0.7, "max_drop": 0.05}``) or explicit arguments (arguments win).
"""

from __future__ import annotations

import statistics
from dataclasses import dataclass
from typing import Any

from apps.evals.errors import EvalRunError
from apps.evals.models import EvalMetric, EvalRun

__all__ = [
    "CODE_BASELINE_INVALID",
    "CODE_BASELINE_MISSING",
    "CODE_BELOW_THRESHOLD",
    "CODE_DROP",
    "CODE_NO_METRICS",
    "CODE_PASS",
    "CODE_RUN_NOT_COMPLETED",
    "RegressionVerdict",
    "evaluate_regression",
]

CODE_PASS = "regression_pass"
CODE_RUN_NOT_COMPLETED = "run_not_completed"
CODE_NO_METRICS = "no_metrics"
CODE_BELOW_THRESHOLD = "quality_below_threshold"
CODE_BASELINE_MISSING = "baseline_missing"
CODE_BASELINE_INVALID = "baseline_invalid"
CODE_DROP = "quality_drop_exceeds_tolerance"


@dataclass(frozen=True)
class RegressionVerdict:
    """Named verdict of one regression-gate evaluation."""

    passed: bool
    code: str
    reasons: tuple[str, ...]
    current_score: float | None = None
    baseline_score: float | None = None
    threshold: float | None = None
    max_drop: float | None = None

    def as_dict(self) -> dict[str, Any]:
        return {
            "passed": self.passed,
            "code": self.code,
            "reasons": list(self.reasons),
            "current_score": self.current_score,
            "baseline_score": self.baseline_score,
            "threshold": self.threshold,
            "max_drop": self.max_drop,
        }


def _mean_case_score(run: EvalRun) -> float | None:
    """Mean of the run's per-case scores, or ``None`` when it has none."""
    scores = [
        float(score)
        for score in run.metrics.filter(scope=EvalMetric.Scope.CASE).values_list("score", flat=True)
        if score is not None
    ]
    if not scores:
        return None
    return statistics.fmean(scores)


def _suite_config(run: EvalRun) -> dict[str, Any]:
    metadata = run.suite.metadata
    if not isinstance(metadata, dict):
        return {}
    cfg = metadata.get("regression")
    return dict(cfg) if isinstance(cfg, dict) else {}


def _number(value: Any, name: str) -> float | None:
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise EvalRunError(f"regression gate: {name} must be a number, got {value!r}")
    return float(value)


def evaluate_regression(
    run: EvalRun,
    *,
    baseline_run: EvalRun | None = None,
    threshold: float | None = None,
    max_drop: float | None = None,
) -> RegressionVerdict:
    """Evaluate one run against a quality threshold and/or a baseline run."""
    cfg = _suite_config(run)
    resolved_threshold = (
        _number(threshold, "threshold")
        if threshold is not None
        else _number(cfg.get("threshold"), "threshold")
    )
    resolved_max_drop = (
        _number(max_drop, "max_drop")
        if max_drop is not None
        else _number(cfg.get("max_drop"), "max_drop")
    )
    for name, value in (("threshold", resolved_threshold), ("max_drop", resolved_max_drop)):
        if value is not None and not 0.0 <= value <= 1.0:
            raise EvalRunError(f"regression gate: {name} must be within [0, 1], got {value}")

    if resolved_threshold is None and resolved_max_drop is None:
        raise EvalRunError(
            "regression gate: a threshold or max_drop is required — "
            "set suite metadata.regression or pass an explicit value"
        )
    if resolved_max_drop is not None and baseline_run is None:
        return RegressionVerdict(
            passed=False,
            code=CODE_BASELINE_MISSING,
            reasons=(
                "baseline_missing: a drop tolerance was given but no baseline run "
                "was named — the gate cannot compare quality",
            ),
            threshold=resolved_threshold,
            max_drop=resolved_max_drop,
        )

    if run.status != EvalRun.Status.COMPLETED:
        return RegressionVerdict(
            passed=False,
            code=CODE_RUN_NOT_COMPLETED,
            reasons=(
                f"run_not_completed: run {run.id} status is {run.status!r}; "
                "only a completed run carries measured quality",
            ),
            threshold=resolved_threshold,
            max_drop=resolved_max_drop,
        )
    current = _mean_case_score(run)
    if current is None:
        return RegressionVerdict(
            passed=False,
            code=CODE_NO_METRICS,
            reasons=(
                f"no_metrics: run {run.id} has no per-case scores — an unscored run "
                "never passes the regression gate",
            ),
            threshold=resolved_threshold,
            max_drop=resolved_max_drop,
        )

    failures: list[tuple[str, str]] = []
    if resolved_threshold is not None and current < resolved_threshold:
        failures.append(
            (
                CODE_BELOW_THRESHOLD,
                f"quality_below_threshold: run {run.id} mean score {current:.3f} is below "
                f"threshold {resolved_threshold:.3f}",
            )
        )

    baseline_score: float | None = None
    if baseline_run is not None:
        if baseline_run.id == run.id:
            return RegressionVerdict(
                passed=False,
                code=CODE_BASELINE_INVALID,
                reasons=(f"baseline_invalid: run {run.id} cannot be its own baseline",),
                current_score=current,
                threshold=resolved_threshold,
                max_drop=resolved_max_drop,
            )
        if baseline_run.status != EvalRun.Status.COMPLETED:
            return RegressionVerdict(
                passed=False,
                code=CODE_BASELINE_INVALID,
                reasons=(
                    f"baseline_invalid: baseline run {baseline_run.id} status is "
                    f"{baseline_run.status!r}; only a completed run can be a baseline",
                ),
                current_score=current,
                threshold=resolved_threshold,
                max_drop=resolved_max_drop,
            )
        baseline_score = _mean_case_score(baseline_run)
        if baseline_score is None:
            return RegressionVerdict(
                passed=False,
                code=CODE_BASELINE_INVALID,
                reasons=(
                    f"baseline_invalid: baseline run {baseline_run.id} has no per-case scores",
                ),
                current_score=current,
                threshold=resolved_threshold,
                max_drop=resolved_max_drop,
            )
        if resolved_max_drop is not None:
            drop = baseline_score - current
            if drop > resolved_max_drop:
                failures.append(
                    (
                        CODE_DROP,
                        f"quality_drop_exceeds_tolerance: mean score dropped {drop:.3f} "
                        f"(baseline {baseline_score:.3f} -> current {current:.3f}), "
                        f"tolerance {resolved_max_drop:.3f}",
                    )
                )

    if failures:
        return RegressionVerdict(
            passed=False,
            code=failures[0][0],
            reasons=tuple(reason for _code, reason in failures),
            current_score=current,
            baseline_score=baseline_score,
            threshold=resolved_threshold,
            max_drop=resolved_max_drop,
        )
    return RegressionVerdict(
        passed=True,
        code=CODE_PASS,
        reasons=("regression_pass: mean score meets the threshold and permitted drop",),
        current_score=current,
        baseline_score=baseline_score,
        threshold=resolved_threshold,
        max_drop=resolved_max_drop,
    )
