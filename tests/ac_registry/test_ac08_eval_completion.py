"""AC registry — screen 08 eval completion (Phase 1.4): AC-08-002 full clause
(details drawer render), AC-08-010 eval→lineage, AC-08-011 regression gate,
AC-08-012 grid ranking.

Each test quotes its acceptance criterion verbatim in the docstring. These are
real-stack nodes: the Django ORM, the eval runner, the API serializer and the
lineage emitter all run for real against the test database.
"""

from __future__ import annotations

import uuid

import pytest
from django.test import Client

from apps.evals.lineage import eval_run_urn, eval_suite_urn
from apps.evals.models import EvalMetric, EvalRun, EvalSuite, EvalTestCase, Evaluator
from apps.evals.ranking import rank_suite_runs
from apps.evals.regression_gate import (
    CODE_BASELINE_INVALID,
    CODE_BELOW_THRESHOLD,
    CODE_DROP,
    CODE_PASS,
    CODE_RUN_NOT_COMPLETED,
    evaluate_regression,
)
from apps.evals.runner import SuiteRunner
from apps.governance.markings_service import attach_marking, effective_marking
from apps.lineage.markings_facet import MARKINGS_FACET
from apps.lineage.models import LineageEdge, LineageNode
from tests.auth_support import TokenSession, jwks_patched
from tests.evals.support import ScriptedJudgeClient, verdict

pytestmark = pytest.mark.django_db

_TOKENS = TokenSession()


@pytest.fixture(autouse=True)
def _identity():
    with jwks_patched():
        yield
        _TOKENS.unbind()


def _tenant() -> str:
    return f"tenant-ac08-{uuid.uuid4().hex[:8]}"


def _build_suite(tenant: str, *, evaluators=(), cases=()) -> EvalSuite:
    suite = EvalSuite.objects.create(
        tenant_id=tenant, realm="ac-realm", name=f"suite-{uuid.uuid4().hex[:6]}"
    )
    for order, (name, case_input, expected) in enumerate(cases):
        EvalTestCase.objects.create(
            tenant_id=tenant,
            realm="ac-realm",
            suite=suite,
            name=name,
            input=case_input,
            expected=expected,
            order=order,
        )
    for order, (key, label, params) in enumerate(evaluators):
        Evaluator.objects.create(
            tenant_id=tenant,
            realm="ac-realm",
            suite=suite,
            key=key,
            label=label,
            params=params,
            order=order,
        )
    return suite


def _client_get(tenant: str, path: str):
    headers = _TOKENS.headers(tenant=tenant, uid="u-ac08", roles=("voyant-admin",))
    return Client().get(path, headers=headers)


# AC-08-002 — "`llm_judge` cells expose the judge's reasoning + verdict JSON in
# the details drawer; an unreachable judge renders `not-evaluated`, never
# `pass`."


def test_ac_08_002_metrics_api_exposes_real_case_result_json_for_the_drawer():
    tenant = _tenant()
    suite = _build_suite(
        tenant,
        cases=(
            ("loyalty_case_04", {"question": "Saldo?"}, "100 puntos"),
            ("pricing_case_01", {"question": "Precio?"}, "USD 10"),
        ),
        evaluators=(
            (
                "llm_judge",
                "judge",
                {"rubric": "Answer matches the expected value", "pass_threshold": 0.5},
            ),
        ),
    )
    judge = ScriptedJudgeClient(
        verdict(0.9, True, "The answer matches 100 puntos."),
        verdict(0.2, False, "Wrong price."),
    )

    def target(case_input):
        return "100 puntos" if "Saldo" in str(case_input) else "USD 999"

    run = SuiteRunner(target, judge_client=judge).run(
        suite,
        target_label="llm_completion",
        tenant_id=tenant,
        realm="ac-realm",
        triggered_by="u-ac08",
    )
    # A judge outage leaves the metric verdict NULL (not-evaluated, never pass).
    outage_case = suite.test_cases.order_by("order").last()
    EvalMetric.objects.create(
        run=run,
        test_case=outage_case,
        tenant_id=tenant,
        realm="ac-realm",
        evaluator_key="llm_judge",
        evaluator_label="judge-outage",
        scope=EvalMetric.Scope.CASE,
        score=None,
        passed=None,
        output="USD 999",
        details={"error": "judge unreachable", "state": "not-evaluated"},
    )

    resp = _client_get(tenant, f"/v1/evals/runs/{run.id}/metrics?scope=case")
    assert resp.status_code == 200
    rows = resp.json()
    assert len(rows) == 3
    passing = next(
        r for r in rows if r["evaluator_label"] == "judge" and r["case_name"] == "loyalty_case_04"
    )
    assert passing["case_input"] == {"question": "Saldo?"}
    assert passing["case_expected"] == "100 puntos"
    assert passing["output"] == "100 puntos"
    assert passing["score"] == 0.9 and passing["passed"] is True
    assert passing["details"]["reasoning"] == "The answer matches 100 puntos."
    assert passing["details"]["judge_passed"] is True
    outage = next(r for r in rows if r["evaluator_label"] == "judge-outage")
    assert outage["passed"] is None and outage["score"] is None
    assert outage["details"]["state"] == "not-evaluated"


# AC-08-010 — "A finished eval run writes a lineage node linking suite, target
# agent/workflow version, evaluator set and score summary; the suite marking is
# the declared input of the run's marking facet and a non-least result marking
# is stored on the run."


def test_ac_08_010_finished_eval_run_writes_lineage_node_and_marking_facet():
    tenant = _tenant()
    suite = _build_suite(
        tenant,
        cases=(("c1", "alpha", "ALPHA"), ("c2", "beta", "BETA")),
        evaluators=(("exact_match", "exact", {"case_sensitive": True}),),
    )
    attach_marking(
        tenant,
        resource_type="eval_suite",
        resource_id=str(suite.id),
        level="CONFIDENTIAL",
        compartments=["EU-PERSONAL"],
        actor="u-ac08",
    )
    run = SuiteRunner(lambda case_input: str(case_input).upper()).run(
        suite,
        target_label="agent-callback-v3",
        tenant_id=tenant,
        realm="ac-realm",
        triggered_by="u-ac08",
    )
    assert run.status == EvalRun.Status.COMPLETED

    node = LineageNode.objects.filter(tenant_id=tenant, urn=eval_run_urn(run.id)).first()
    assert node is not None, "the finished run must write its lineage node"
    assert node.name == f"eval run {run.id}"
    meta = node.metadata
    assert meta["suite_id"] == str(suite.id)
    assert meta["target_label"] == "agent-callback-v3"
    assert meta["evaluator_keys"] == ["exact_match"]
    assert meta["evaluators"][0]["label"] == "exact"
    assert meta["score_summary"]["case_count"] == 2
    assert meta["score_summary"]["aggregates"]["exact"]["pass_rate"] == 1.0

    suite_node = LineageNode.objects.filter(tenant_id=tenant, urn=eval_suite_urn(suite.id)).first()
    assert suite_node is not None
    edge = LineageEdge.objects.get(
        tenant_id=tenant, source=suite_node, target=node, edge_type="derives_from"
    )
    facet = edge.metadata[MARKINGS_FACET]
    assert facet["inputs"] == [{"level": "CONFIDENTIAL", "compartments": ["EU-PERSONAL"]}]
    assert facet["result"] == {"level": "CONFIDENTIAL", "compartments": ["EU-PERSONAL"]}
    assert edge.metadata["evals"]["run_id"] == str(run.id)
    stored = effective_marking(tenant, "eval_run", str(run.id))
    assert stored.level == "CONFIDENTIAL" and stored.compartments == frozenset({"EU-PERSONAL"})


# AC-08-011 — "The regression gate fails with a named reason when a run's mean
# per-case score is below the threshold, when a completed run carries no
# per-case score, or when a baseline comparison drops past the allowed
# tolerance; a run above threshold within tolerance passes."


def test_ac_08_011_regression_gate_fails_with_named_reason():
    tenant = _tenant()
    suite = _build_suite(
        tenant,
        cases=(("c1", "a", "A"), ("c2", "b", "B")),
        evaluators=(("exact_match", "exact", {}),),
    )
    good = SuiteRunner(lambda case_input: str(case_input).upper()).run(
        suite, target_label="t", tenant_id=tenant, realm="ac-realm"
    )
    bad = SuiteRunner(lambda case_input: "WRONG").run(
        suite, target_label="t-2", tenant_id=tenant, realm="ac-realm"
    )

    failed = evaluate_regression(bad, threshold=0.7)
    assert failed.passed is False
    assert failed.code == CODE_BELOW_THRESHOLD
    assert failed.reasons and failed.reasons[0].startswith("quality_below_threshold:")

    passed = evaluate_regression(good, threshold=0.7)
    assert passed.passed is True and passed.code == CODE_PASS

    drop = evaluate_regression(bad, baseline_run=good, threshold=None, max_drop=0.1)
    assert drop.passed is False and drop.code == CODE_DROP
    assert drop.reasons[0].startswith("quality_drop_exceeds_tolerance:")
    improved = evaluate_regression(good, baseline_run=bad, threshold=None, max_drop=0.1)
    assert improved.passed is True and improved.code == CODE_PASS
    same = evaluate_regression(good, baseline_run=good, threshold=None, max_drop=0.1)
    assert same.passed is False and same.code == CODE_BASELINE_INVALID

    # A failed run is never scored and never passes.
    failed_run = EvalRun.objects.create(
        suite=suite,
        tenant_id=tenant,
        realm="ac-realm",
        status=EvalRun.Status.FAILED,
        target_label="t",
        error="boom",
    )
    verdict_failed = evaluate_regression(failed_run, threshold=0.1)
    assert verdict_failed.code == CODE_RUN_NOT_COMPLETED
    assert verdict_failed.reasons[0].startswith("run_not_completed:")

    # The API exposes the gate with the named reason; with no threshold and no
    # suite metadata the gate refuses the request with 400.
    resp = _client_get(tenant, f"/v1/evals/runs/{bad.id}/regression?threshold=0.7")
    assert resp.status_code == 200
    body = resp.json()
    assert body["passed"] is False and body["code"] == CODE_BELOW_THRESHOLD
    assert body["reasons"][0].startswith("quality_below_threshold:")
    bad_resp = _client_get(tenant, f"/v1/evals/runs/{bad.id}/regression")
    assert bad_resp.status_code == 400

    # Suite metadata regression config drives the gate; explicit args win.
    suite.metadata = {"regression": {"threshold": 0.7}}
    suite.save(update_fields=["metadata"])
    assert evaluate_regression(bad).code == CODE_BELOW_THRESHOLD
    assert evaluate_regression(bad, threshold=0.0).passed is True


# AC-08-012 — "Grid-search ranking ranks a suite's completed runs by pass rate
# or mean score and returns each configuration's per-case breakdown; a run with
# no per-case metrics is listed unranked with no invented value, and the API
# refuses unknown metrics or orders with 400."


def test_ac_08_012_grid_ranking_ranks_configurations_with_per_case_breakdown():
    tenant = _tenant()
    suite = _build_suite(
        tenant,
        cases=(("c1", "a", "A"), ("c2", "b", "B")),
        evaluators=(("exact_match", "exact", {}),),
    )
    perfect = SuiteRunner(lambda case_input: str(case_input).upper()).run(
        suite,
        target_label="t",
        tenant_id=tenant,
        realm="ac-realm",
        config={"prompt": "v2", "temperature": 0.0},
    )
    partial = SuiteRunner(lambda case_input: "A" if case_input == "a" else "X").run(
        suite,
        target_label="t",
        tenant_id=tenant,
        realm="ac-realm",
        config={"prompt": "v1", "temperature": 0.7},
    )

    entries = rank_suite_runs(tenant, suite.id, metric="pass_rate", order="desc")
    assert [e["run_id"] for e in entries] == [str(perfect.id), str(partial.id)]
    first, second = entries
    assert first["rank"] == 1 and first["value"] == 1.0
    assert first["config"] == {"prompt": "v2", "temperature": 0.0}
    assert [row["case_name"] for row in first["per_case"]] == ["c1", "c2"]
    assert all(row["passed"] is True for row in first["per_case"])
    assert second["rank"] == 2 and second["value"] == 0.5
    assert [row["passed"] for row in second["per_case"]] == [True, False]

    ascending = rank_suite_runs(tenant, suite.id, metric="mean_score", order="asc")
    assert [e["run_id"] for e in ascending] == [str(partial.id), str(perfect.id)]

    # A completed run with no per-case metrics is listed unranked — never invented.
    empty = EvalRun.objects.create(
        suite=suite,
        tenant_id=tenant,
        realm="ac-realm",
        status=EvalRun.Status.COMPLETED,
        target_label="t-empty",
    )
    all_entries = rank_suite_runs(tenant, suite.id, metric="pass_rate")
    unranked = next(e for e in all_entries if e["run_id"] == str(empty.id))
    assert unranked["rank"] is None and unranked["value"] is None and unranked["per_case"] == []

    resp = _client_get(tenant, f"/v1/evals/suites/{suite.id}/ranking?metric=pass_rate&order=desc")
    assert resp.status_code == 200
    body = resp.json()
    top = body["entries"][0]
    assert top["run_id"] == str(perfect.id)
    assert top["per_case"][0]["case_name"] == "c1"
    bad_metric = _client_get(tenant, f"/v1/evals/suites/{suite.id}/ranking?metric=bogus")
    assert bad_metric.status_code == 400
    bad_order = _client_get(tenant, f"/v1/evals/suites/{suite.id}/ranking?order=sideways")
    assert bad_order.status_code == 400

    # Cross-tenant ranking of the suite is 404.
    other = _tenant()
    assert _client_get(other, f"/v1/evals/suites/{suite.id}/ranking").status_code == 404
