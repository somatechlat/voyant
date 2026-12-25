"""SuiteRunner tests: full-suite metrics, aggregates, and fail-closed behavior."""

from __future__ import annotations

import statistics
import uuid

import pytest

from apps.evals.errors import (
    EvalExecutionError,
    EvalRunError,
    UnknownEvaluatorError,
)
from apps.evals.models import EvalMetric, EvalRun
from apps.evals.runner import SuiteRunner
from tests.evals.support import ScriptedJudgeClient, verdict

pytestmark = pytest.mark.django_db


def build_suite(tenant_id="tenant-a", realm="realm-a", cases=(), evaluators=()):
    """Create a suite with the given (name, input, expected) cases and evaluator configs."""
    from apps.evals.models import EvalSuite, EvalTestCase, Evaluator

    suite = EvalSuite.objects.create(
        tenant_id=tenant_id, realm=realm, name=f"suite-{EvalSuite.objects.count()}"
    )
    for order, (name, case_input, expected) in enumerate(cases):
        EvalTestCase.objects.create(
            tenant_id=tenant_id,
            realm=realm,
            suite=suite,
            name=name,
            input=case_input,
            expected=expected,
            order=order,
        )
    for order, (key, label, params) in enumerate(evaluators):
        Evaluator.objects.create(
            tenant_id=tenant_id,
            realm=realm,
            suite=suite,
            key=key,
            label=label,
            params=params,
            order=order,
        )
    return suite


STANDARD_CASES = (
    ("c1", "alpha", "alpha"),
    ("c2", "beta", "beta"),
    ("c3", "gamma", "GAMMA"),
)

STANDARD_EVALUATORS = (
    ("exact_match", "exact", {}),
    ("levenshtein", "fuzzy", {"min_similarity": 0.5}),
)


def target_by_input(mapping):
    return lambda case_input: mapping[case_input]


class TestFullSuiteRun:
    def test_run_produces_correct_metrics_and_aggregates(self):
        suite = build_suite(cases=STANDARD_CASES, evaluators=STANDARD_EVALUATORS)
        runner = SuiteRunner(target_by_input({"alpha": "alpha", "beta": "beta", "gamma": "gamma"}))
        run = runner.run(suite, target_label="echo-map", tenant_id="tenant-a", realm="realm-a")

        assert run.status == EvalRun.Status.COMPLETED
        assert run.error == ""
        assert run.finished_at is not None

        case_metrics = list(EvalMetric.objects.filter(run=run, scope=EvalMetric.Scope.CASE))
        assert len(case_metrics) == 6  # 3 cases x 2 evaluators

        exact = {
            m.test_case.name: (m.score, m.passed)
            for m in case_metrics
            if m.evaluator_label == "exact"
        }
        assert exact == {"c1": (1.0, True), "c2": (1.0, True), "c3": (0.0, False)}
        fuzzy = {
            m.test_case.name: (m.score, m.passed)
            for m in case_metrics
            if m.evaluator_label == "fuzzy"
        }
        # "gamma" vs "GAMMA": edit distance 5 over length 5 -> similarity 0.0.
        assert fuzzy == {"c1": (1.0, True), "c2": (1.0, True), "c3": (0.0, False)}

        aggregates = {
            m.evaluator_label: m
            for m in EvalMetric.objects.filter(run=run, scope=EvalMetric.Scope.AGGREGATE)
        }
        assert set(aggregates) == {"exact", "fuzzy"}
        exact_agg = aggregates["exact"]
        assert exact_agg.score == pytest.approx(2 / 3)
        assert exact_agg.details["mean"] == pytest.approx(2 / 3)
        assert exact_agg.details["min"] == 0.0
        assert exact_agg.details["max"] == 1.0
        assert exact_agg.details["stdev"] == pytest.approx(statistics.pstdev([1.0, 1.0, 0.0]))
        assert exact_agg.details["pass_rate"] == pytest.approx(2 / 3)
        assert exact_agg.details["passed_count"] == 2
        assert exact_agg.details["count"] == 3
        assert exact_agg.passed is None

        fuzzy_agg = aggregates["fuzzy"]
        assert fuzzy_agg.score == pytest.approx(2 / 3)
        assert fuzzy_agg.details["pass_rate"] == pytest.approx(2 / 3)
        assert fuzzy_agg.details["mean"] == pytest.approx(2 / 3)

        assert run.summary["case_count"] == 3
        assert run.summary["evaluator_count"] == 2
        assert run.summary["metric_count"] == 6
        assert run.summary["aggregates"]["exact"]["mean"] == pytest.approx(2 / 3)

    def test_case_metrics_carry_evaluator_details(self):
        suite = build_suite(
            cases=(("c1", 3.14, 3.0),),
            evaluators=(("numeric_tolerance", "tol", {"tolerance": 0.2}),),
        )
        run = SuiteRunner(lambda _: 3.14).run(
            suite, target_label="const", tenant_id="t1", realm="realm-a"
        )
        metric = run.metrics.get(scope=EvalMetric.Scope.CASE)
        assert metric.evaluator_key == "numeric_tolerance"
        assert metric.test_case.name == "c1"
        assert metric.details["abs_error"] == pytest.approx(0.14, abs=1e-9)

    def test_llm_judge_path_through_runner_with_mocked_provider(self):
        suite = build_suite(
            cases=(("j1", "q1", "a1"), ("j2", "q2", "a2")),
            evaluators=(("llm_judge", "judge", {"rubric": "must answer correctly"}),),
        )
        client = ScriptedJudgeClient(verdict(0.9, True), verdict(0.4, False, "wrong"))
        runner = SuiteRunner(lambda case_input: f"answer to {case_input}", judge_client=client)
        run = runner.run(suite, target_label="agent", tenant_id="t1", realm="realm-a")

        scores = {
            m.test_case.name: m.score for m in run.metrics.filter(scope=EvalMetric.Scope.CASE)
        }
        assert scores == {"j1": 0.9, "j2": 0.4}
        agg = run.metrics.get(scope=EvalMetric.Scope.AGGREGATE)
        assert agg.score == pytest.approx(0.65)
        assert agg.details["pass_rate"] == pytest.approx(0.5)
        assert agg.details["stdev"] == pytest.approx(0.25)
        # One chat call per case, to the mocked provider only.
        assert len(client.calls) == 2

    def test_run_records_target_and_trigger_metadata(self):
        suite = build_suite(cases=(("c1", "x", "x"),), evaluators=(("exact_match", "exact", {}),))
        run = SuiteRunner(lambda i: i).run(
            suite,
            target_label="identity",
            tenant_id="t1",
            realm="r1",
            triggered_by="user-7",
            config={"experiment": "grid-1"},
        )
        assert run.target_label == "identity"
        assert run.triggered_by == "user-7"
        assert run.config == {"experiment": "grid-1"}
        assert run.tenant_id == "t1"
        assert run.realm == "r1"


class TestFailClosed:
    def test_target_exception_fails_run_and_raises(self):
        suite = build_suite(
            cases=(("c1", "a", "a"), ("c2", "b", "b")),
            evaluators=(("exact_match", "exact", {}),),
        )

        def flaky(case_input):
            if case_input == "b":
                raise RuntimeError("target exploded")
            return case_input

        runner = SuiteRunner(flaky)
        with pytest.raises(EvalExecutionError) as excinfo:
            runner.run(suite, target_label="flaky", tenant_id="t1", realm="realm-a")

        assert "target exploded" in str(excinfo.value)
        run = EvalRun.objects.get(suite=suite)
        assert run.status == EvalRun.Status.FAILED
        assert "target exploded" in run.error
        assert "EvalExecutionError" in run.error
        assert run.finished_at is not None
        # The metrics persisted before the failure remain readable.
        assert run.metrics.count() == 1

    def test_evaluator_exception_fails_run_and_raises(self):
        suite = build_suite(
            cases=(("c1", "x", "y"),),
            evaluators=(("numeric_tolerance", "tol", {"tolerance": 1.0}),),
        )
        runner = SuiteRunner(lambda _: "not-a-number-vs-expected")
        with pytest.raises(EvalExecutionError) as excinfo:
            runner.run(suite, target_label="t", tenant_id="t1", realm="realm-a")
        # numeric expected "y" is an authoring error -> evaluator raises.
        assert "numeric" in str(excinfo.value).lower()
        assert EvalRun.objects.get(suite=suite).status == EvalRun.Status.FAILED

    def test_evaluator_returning_junk_fails_run(self):
        from apps.evals.registry import register_evaluator

        key = f"junk_{uuid.uuid4().hex[:8]}"
        register_evaluator(key, lambda call: {"score": 1}, validate_params=dict)
        suite = build_suite(cases=(("c1", "x", "x"),), evaluators=((key, "junk", {}),))
        runner = SuiteRunner(lambda i: i)
        with pytest.raises(EvalExecutionError) as excinfo:
            runner.run(suite, target_label="t", tenant_id="t1", realm="realm-a")
        assert "expected EvalOutcome" in str(excinfo.value)
        assert EvalRun.objects.get(suite=suite).status == EvalRun.Status.FAILED
        # The junk outcome was never converted into a score.
        assert EvalMetric.objects.count() == 0

    def test_unknown_evaluator_key_raises_before_any_run(self):
        suite = build_suite(cases=(("c1", "x", "x"),), evaluators=(("bogus_eval", "bogus", {}),))
        with pytest.raises(UnknownEvaluatorError):
            SuiteRunner(lambda i: i).run(suite, target_label="t", tenant_id="t1", realm="realm-a")
        assert EvalRun.objects.count() == 0

    def test_invalid_evaluator_params_raise_before_any_run(self):
        from apps.evals.errors import EvaluatorParamsError

        suite = build_suite(
            cases=(("c1", "x", "x"),), evaluators=(("regex", "re", {"pattern": "("}),)
        )
        with pytest.raises(EvaluatorParamsError, match="invalid regex"):
            SuiteRunner(lambda i: i).run(suite, target_label="t", tenant_id="t1", realm="realm-a")
        assert EvalRun.objects.count() == 0

    def test_empty_suite_raises_without_run(self):
        suite = build_suite(evaluators=(("exact_match", "exact", {}),))
        with pytest.raises(EvalRunError):
            SuiteRunner(lambda i: i).run(suite, target_label="t", tenant_id="t1", realm="realm-a")
        assert EvalRun.objects.count() == 0

    def test_suite_without_evaluators_raises_without_run(self):
        suite = build_suite(cases=(("c1", "x", "x"),))
        with pytest.raises(EvalRunError):
            SuiteRunner(lambda i: i).run(suite, target_label="t", tenant_id="t1", realm="realm-a")
        assert EvalRun.objects.count() == 0

    def test_non_callable_target_raises(self):
        with pytest.raises(EvalRunError):
            SuiteRunner("not callable")

    def test_missing_tenant_id_raises(self):
        suite = build_suite(cases=(("c1", "x", "x"),), evaluators=(("exact_match", "exact", {}),))
        with pytest.raises(EvalRunError):
            SuiteRunner(lambda i: i).run(suite, target_label="t", tenant_id="", realm="realm-a")

    def test_empty_target_label_raises(self):
        suite = build_suite(cases=(("c1", "x", "x"),), evaluators=(("exact_match", "exact", {}),))
        with pytest.raises(EvalRunError):
            SuiteRunner(lambda i: i).run(suite, target_label="", tenant_id="t1", realm="realm-a")

    def test_judge_client_error_fails_run(self):
        from apps.evals.errors import LLMJudgeError

        class ExplodingClient:
            def complete(self, **kwargs):
                raise LLMJudgeError("provider down")

        suite = build_suite(
            cases=(("c1", "x", "y"),),
            evaluators=(("llm_judge", "judge", {"rubric": "r"}),),
        )
        runner = SuiteRunner(lambda i: i, judge_client=ExplodingClient())
        with pytest.raises(EvalExecutionError):
            runner.run(suite, target_label="t", tenant_id="t1", realm="realm-a")
        run = EvalRun.objects.get(suite=suite)
        assert run.status == EvalRun.Status.FAILED
        assert "provider down" in run.error
        assert EvalMetric.objects.count() == 0
