"""CRUCIBLE eval gate tests (PLAN-M3-02 · AC-07-006 · TEST LAW 1).

A failing or unrun gate blocks activation and emits a denial receipt
(not-evaluated fail-closed), and a passing gate allows activation.  These
tests cover the ONE gate (``apps.evals.gate.evaluate_gate``); the activation
service + API half lives in ``tests/ml_platform/test_activation.py``.
"""

from __future__ import annotations

import pytest

from apps.evals.gate import (
    CODE_FAILED,
    CODE_NO_SUITES,
    CODE_NOT_EVALUATED,
    CODE_PASS,
    CODE_UNRUN,
    REASON_FAILED,
    REASON_NOT_EVALUATED,
    bind_suite,
    evaluate_gate,
)
from apps.evals.models import EvalMetric, EvalRun
from apps.evals.runner import SuiteRunner

pytestmark = pytest.mark.django_db

TENANT = "tenant-gate"
AGENT = "11111111-2222-3333-4444-555555555555"
TARGET = "agent-build-a"


def build_suite(cases, evaluators, name):
    """Real suite + cases + evaluator configs (the tests/evals runner style)."""
    from apps.evals.models import EvalSuite, EvalTestCase, Evaluator

    suite = EvalSuite.objects.create(tenant_id=TENANT, name=name)
    for order, (case_name, case_input, expected) in enumerate(cases):
        EvalTestCase.objects.create(
            tenant_id=TENANT,
            suite=suite,
            name=case_name,
            input=case_input,
            expected=expected,
            order=order,
        )
    for order, (key, label, params) in enumerate(evaluators):
        Evaluator.objects.create(
            tenant_id=TENANT,
            suite=suite,
            key=key,
            label=label,
            params=params,
            order=order,
        )
    return suite


PASSING_SUITE = (("c1", "alpha", "alpha"), ("c2", "beta", "beta"))
ONE_EVALUATOR = (("exact_match", "exact", {}),)


def run_passing(suite, *, target_label=TARGET):
    return SuiteRunner(lambda case_input: case_input).run(
        suite, target_label=target_label, tenant_id=TENANT, realm="realm-a"
    )


def run_failing_on_c2(suite, *, target_label=TARGET):
    """Real run where c2's target output differs from expected (exact fails)."""
    outputs = {"alpha": "alpha", "beta": "BETA"}
    return SuiteRunner(lambda case_input: outputs[case_input]).run(
        suite, target_label=target_label, tenant_id=TENANT, realm="realm-a"
    )


class TestEvalGateBlocks:
    def test_no_suites_attached_blocks_fail_closed(self):
        verdict = evaluate_gate(TENANT, AGENT)
        assert verdict.passed is False
        assert verdict.code == CODE_NO_SUITES
        assert "no CRUCIBLE suites attached" in verdict.reasons[0]

    def test_unrun_gate_blocks(self):
        suite = build_suite(PASSING_SUITE, ONE_EVALUATOR, "gate-unrun")
        bind_suite(TENANT, AGENT, suite, target_label=TARGET)

        verdict = evaluate_gate(TENANT, AGENT)
        assert verdict.passed is False
        assert verdict.code == CODE_UNRUN
        assert verdict.suites[0].status == "unrun"
        assert verdict.suites[0].run_id == ""

    def test_run_against_another_target_is_unrun(self):
        """Evidence must be on the bound target build, not any run of the suite."""
        suite = build_suite(PASSING_SUITE, ONE_EVALUATOR, "gate-other-target")
        bind_suite(TENANT, AGENT, suite, target_label=TARGET)
        run_passing(suite, target_label="some-other-target")

        verdict = evaluate_gate(TENANT, AGENT)
        assert verdict.passed is False
        assert verdict.code == CODE_UNRUN

    def test_failed_run_is_not_evidence(self):
        suite = build_suite(PASSING_SUITE, ONE_EVALUATOR, "gate-failed-run")
        bind_suite(TENANT, AGENT, suite, target_label=TARGET)
        run = run_passing(suite)
        run.status = EvalRun.Status.FAILED
        run.error = "target raised"
        run.save(update_fields=["status", "error", "updated_at"])

        verdict = evaluate_gate(TENANT, AGENT)
        assert verdict.passed is False
        assert verdict.code == CODE_UNRUN

    def test_failing_case_blocks_with_per_case_diff(self):
        suite = build_suite(PASSING_SUITE, ONE_EVALUATOR, "gate-failing")
        bind_suite(TENANT, AGENT, suite, target_label=TARGET)
        run_failing_on_c2(suite)

        verdict = evaluate_gate(TENANT, AGENT)
        assert verdict.passed is False
        assert verdict.code == CODE_FAILED
        (diff,) = verdict.case_diffs
        assert diff.case_name == "c2"
        assert diff.reason == REASON_FAILED
        assert diff.expected == "beta"
        assert diff.output == "BETA"  # the per-case diff: expected vs actual
        assert diff.passed is False

    def test_not_evaluated_verdict_blocks_fail_closed(self):
        """O-04 / RFP-S08: passed=NULL (not-evaluated) is never a pass."""
        suite = build_suite(PASSING_SUITE, ONE_EVALUATOR, "gate-not-evaluated")
        bind_suite(TENANT, AGENT, suite, target_label=TARGET)
        run = run_passing(suite)
        run.metrics.filter(scope=EvalMetric.Scope.CASE, test_case__name="c2").update(passed=None)

        verdict = evaluate_gate(TENANT, AGENT)
        assert verdict.passed is False
        assert verdict.code == CODE_NOT_EVALUATED
        (diff,) = verdict.case_diffs
        assert diff.case_name == "c2"
        assert diff.reason == REASON_NOT_EVALUATED
        assert diff.passed is None

    def test_missing_case_metric_is_not_evaluated(self):
        suite = build_suite(PASSING_SUITE, ONE_EVALUATOR, "gate-missing-metric")
        bind_suite(TENANT, AGENT, suite, target_label=TARGET)
        run = run_passing(suite)
        run.metrics.filter(scope=EvalMetric.Scope.CASE, test_case__name="c1").delete()

        verdict = evaluate_gate(TENANT, AGENT)
        assert verdict.passed is False
        assert verdict.code == CODE_NOT_EVALUATED
        assert [d.case_name for d in verdict.case_diffs] == ["c1"]

    def test_one_failing_suite_blocks_the_other_passing(self):
        passing = build_suite(PASSING_SUITE, ONE_EVALUATOR, "gate-multi-pass")
        failing = build_suite(PASSING_SUITE, ONE_EVALUATOR, "gate-multi-fail")
        bind_suite(TENANT, AGENT, passing, target_label=TARGET)
        bind_suite(TENANT, AGENT, failing, target_label=TARGET)
        run_passing(passing)
        run_failing_on_c2(failing)

        verdict = evaluate_gate(TENANT, AGENT)
        assert verdict.passed is False
        assert verdict.code == CODE_FAILED
        assert {s.suite_name: s.status for s in verdict.suites} == {
            "gate-multi-pass": "pass",
            "gate-multi-fail": "failed",
        }


class TestEvalGateAllows:
    def test_passing_gate_allows(self):
        suite = build_suite(PASSING_SUITE, ONE_EVALUATOR, "gate-passing")
        bind_suite(TENANT, AGENT, suite, target_label=TARGET)
        run = run_passing(suite)

        verdict = evaluate_gate(TENANT, AGENT)
        assert verdict.passed is True
        assert verdict.code == CODE_PASS
        assert verdict.suites[0].run_id == str(run.id)
        assert verdict.case_diffs == ()

    def test_every_case_and_evaluator_must_pass(self):
        cases = (("c1", "alpha", "alpha"), ("c2", "beta", "beta"), ("c3", "gamma", "gamma"))
        evaluators = (
            ("exact_match", "exact", {}),
            ("levenshtein", "fuzzy", {"min_similarity": 0.5}),
        )
        suite = build_suite(cases, evaluators, "gate-matrix")
        bind_suite(TENANT, AGENT, suite, target_label=TARGET)
        run_passing(suite)

        verdict = evaluate_gate(TENANT, AGENT)
        assert verdict.passed is True
        run_metrics = EvalMetric.objects.filter(run__suite=suite, scope=EvalMetric.Scope.CASE)
        assert run_metrics.count() == 6  # 3 cases × 2 evaluators — the full matrix passes

    def test_latest_completed_run_is_the_verdict(self):
        suite = build_suite(PASSING_SUITE, ONE_EVALUATOR, "gate-latest")
        bind_suite(TENANT, AGENT, suite, target_label=TARGET)
        run_failing_on_c2(suite)
        assert evaluate_gate(TENANT, AGENT).passed is False

        run_passing(suite)  # the current build re-ran and passed
        verdict = evaluate_gate(TENANT, AGENT)
        assert verdict.passed is True
        assert verdict.code == CODE_PASS
