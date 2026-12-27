"""Suite runner — executes a suite's cases against a target and persists metrics.

Contract (fail-closed, RULES §14):

* A run needs at least one test case and one evaluator configuration, and every
  evaluator key/param set is validated **before** the target is called once —
  authoring errors never burn a half-run.
* The target callback runs once per case; its output is scored by every
  evaluator configuration on the suite. Target/evaluator exceptions abort the
  run: the run row is persisted with ``status="failed"`` and the error text,
  :class:`EvalExecutionError` is raised, and per-case metrics persisted before
  the failure remain readable. Nothing is scored from a failed call.
* Aggregates are computed per evaluator configuration across the run's cases
  (mean/min/max/population-stdev/pass-rate) and persisted as ``aggregate``
  metrics, and mirrored into ``EvalRun.summary``.
"""

from __future__ import annotations

import logging
import statistics
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from django.utils import timezone as tz

from apps.evals.errors import EvalExecutionError, EvalRunError
from apps.evals.models import EvalMetric, EvalRun, EvalSuite
from apps.evals.registry import EvalCall, EvalOutcome, EvalRuntime, EvaluatorSpec

logger = logging.getLogger(__name__)

TargetFn = Callable[[Any], Any]


@dataclass(frozen=True)
class _PlannedEvaluator:
    """One suite evaluator configuration, validated up front."""

    spec: EvaluatorSpec
    label: str
    params: dict[str, Any]


class SuiteRunner:
    """Executes one suite against a target callable and persists the run."""

    def __init__(self, target: TargetFn, *, judge_client: Any | None = None) -> None:
        if not callable(target):
            raise EvalRunError(f"target must be callable, got {type(target).__name__}")
        self._target = target
        self._judge_client = judge_client
        self._runtime = EvalRuntime(judge_client=judge_client)

    # ── Public entry point ────────────────────────────────────────────────

    def run(
        self,
        suite: EvalSuite,
        *,
        target_label: str,
        tenant_id: str,
        realm: str = "",
        triggered_by: str = "",
        config: dict[str, Any] | None = None,
    ) -> EvalRun:
        """Run ``suite`` and return the persisted run (status ``completed``)."""
        if not target_label or not isinstance(target_label, str):
            raise EvalRunError("target_label must be a non-empty string")
        if not tenant_id:
            raise EvalRunError("tenant_id is required to persist a run")
        # VOY-ARCH-LAW-00 §7 (no fallbacks): a realm is never invented. The
        # caller states the realm claim (the API passes the verified realm of
        # the principal); a blank realm cannot scope the run/metric rows and is
        # REFUSED with a named reason.
        if not (realm or "").strip():
            raise EvalRunError(
                "run: realm identity required — state the caller's realm "
                "claim; a realm is never invented and an eval run is never "
                "stamped on an unclaimed realm"
            )

        cases = list(suite.test_cases.order_by("order", "created_at"))
        if not cases:
            raise EvalRunError(f"suite {suite.name!r} has no test cases")

        # The run config may carry an explicit judge_model (governed config id);
        # empty means "resolve from the governed config" (fail-closed if none).
        self._runtime = EvalRuntime(
            judge_client=self._judge_client,
            judge_model=str((config or {}).get("judge_model") or ""),
        )
        planned = self._plan_evaluators(suite)

        run = EvalRun.objects.create(
            suite=suite,
            tenant_id=tenant_id,
            realm=realm,
            status=EvalRun.Status.RUNNING,
            target_label=target_label,
            triggered_by=triggered_by,
            config=config or {},
        )
        outcomes: list[tuple[_PlannedEvaluator, EvalOutcome]] = []
        try:
            for case in cases:
                output = self._call_target(run, case.name, case.input)
                for evaluator in planned:
                    outcome = self._call_evaluator(run, case.name, evaluator, case, output)
                    EvalMetric.objects.create(
                        run=run,
                        test_case=case,
                        tenant_id=tenant_id,
                        realm=realm,
                        evaluator_key=evaluator.spec.key,
                        evaluator_label=evaluator.label,
                        scope=EvalMetric.Scope.CASE,
                        score=outcome.score,
                        passed=outcome.passed,
                        output=output,
                        details=outcome.details,
                    )
                    outcomes.append((evaluator, outcome))
        except Exception as exc:
            self._fail(run, exc)
            raise

        aggregates = self._aggregate(outcomes)
        self._persist_aggregates(run, aggregates, tenant_id, realm)
        run.status = EvalRun.Status.COMPLETED
        run.summary = {
            "case_count": len(cases),
            "evaluator_count": len(planned),
            "metric_count": len(outcomes),
            "aggregates": aggregates,
        }
        run.finished_at = tz.now()
        run.save(update_fields=["status", "summary", "finished_at", "updated_at"])
        # Eval run -> lineage event (Phase 1.4): the finished run writes its
        # lineage node + markings facet (suite, target, evaluator set, score
        # summary; marking inherited from the suite per ADR-006).
        from apps.evals.lineage import emit_eval_run_lineage

        emit_eval_run_lineage(run)
        logger.info(
            "eval run %s completed: suite=%s cases=%d evaluators=%d",
            run.id,
            suite.name,
            len(cases),
            len(planned),
        )
        return run

    # ── Planning / validation ──────────────────────────────────────────────

    @staticmethod
    def _plan_evaluators(suite: EvalSuite) -> list[_PlannedEvaluator]:
        """Validate every evaluator config up front (registry key + params)."""
        from apps.evals.registry import get_evaluator

        planned: list[_PlannedEvaluator] = []
        for evaluator in suite.evaluators.order_by("order", "created_at"):
            spec = get_evaluator(evaluator.key)
            params = spec.validate_params(dict(evaluator.params or {}))
            planned.append(_PlannedEvaluator(spec=spec, label=evaluator.label, params=params))
        if not planned:
            raise EvalRunError(f"suite {suite.name!r} has no evaluator configurations")
        return planned

    # ── Execution ─────────────────────────────────────────────────────────

    def _call_target(self, run: EvalRun, case_name: str, case_input: Any) -> Any:
        try:
            return self._target(case_input)
        except Exception as exc:
            raise EvalExecutionError(
                f"run {run.id}: target {run.target_label!r} raised for case {case_name!r}: {exc}"
            ) from exc

    def _call_evaluator(
        self,
        run: EvalRun,
        case_name: str,
        evaluator: _PlannedEvaluator,
        case: Any,
        output: Any,
    ) -> EvalOutcome:
        call = EvalCall(
            output=output,
            expected=case.expected,
            case_input=case.input,
            params=evaluator.params,
            runtime=self._runtime,
        )
        try:
            outcome = evaluator.spec.fn(call)
        except Exception as exc:
            raise EvalExecutionError(
                f"run {run.id}: evaluator {evaluator.spec.key!r} ({evaluator.label!r}) "
                f"raised for case {case_name!r}: {exc}"
            ) from exc
        if not isinstance(outcome, EvalOutcome):
            raise EvalExecutionError(
                f"run {run.id}: evaluator {evaluator.spec.key!r} ({evaluator.label!r}) "
                f"returned {type(outcome).__name__}, expected EvalOutcome"
            )
        return outcome

    @staticmethod
    def _fail(run: EvalRun, exc: Exception) -> None:
        run.status = EvalRun.Status.FAILED
        run.error = f"{type(exc).__name__}: {exc}"
        run.finished_at = tz.now()
        run.save(update_fields=["status", "error", "finished_at", "updated_at"])

    # ── Aggregation ───────────────────────────────────────────────────────

    @staticmethod
    def _aggregate(
        outcomes: list[tuple[_PlannedEvaluator, EvalOutcome]],
    ) -> dict[str, dict[str, Any]]:
        """Per evaluator-configuration statistics across the run's cases."""
        by_evaluator: dict[str, list[EvalOutcome]] = {}
        for evaluator, outcome in outcomes:
            by_evaluator.setdefault(evaluator.label, []).append(outcome)

        aggregates: dict[str, dict[str, Any]] = {}
        for label, results in by_evaluator.items():
            scores = [o.score for o in results]
            passed_count = sum(1 for o in results if o.passed)
            aggregates[label] = {
                "count": len(scores),
                "mean": statistics.fmean(scores),
                "min": min(scores),
                "max": max(scores),
                "stdev": statistics.pstdev(scores) if len(scores) > 1 else 0.0,
                "passed_count": passed_count,
                "pass_rate": passed_count / len(scores),
            }
        return aggregates

    @staticmethod
    def _persist_aggregates(
        run: EvalRun,
        aggregates: dict[str, dict[str, Any]],
        tenant_id: str,
        realm: str,
    ) -> None:
        key_by_label = {
            m.evaluator_label: m.evaluator_key
            for m in run.metrics.filter(scope=EvalMetric.Scope.CASE).only(
                "evaluator_label", "evaluator_key"
            )
        }
        for label, stats in aggregates.items():
            EvalMetric.objects.create(
                run=run,
                test_case=None,
                tenant_id=tenant_id,
                realm=realm,
                evaluator_key=key_by_label[label],
                evaluator_label=label,
                scope=EvalMetric.Scope.AGGREGATE,
                score=stats["mean"],
                passed=None,
                details=stats,
            )
