"""[R2] ml-evals — annex `08-ml-evals.md` AC register bindings (round-2 binding batch, 2026-12-16).

This lane is static-source (PLAN-VV-01/06) + real behavioral/e2e nodes: a live
criterion binds its genuine test nodes (behavioral pytest nodes, Playwright
titles, or shared-law parity shares — the AC-06E-007 pattern); a gap/deferred
criterion is xfail-marked (strict) with its honest reason and asserts the
not-yet-built surface exists (it does not). AC text is binding truth and is
quoted verbatim in each node docstring; the canonical store is
``ANNEX = annex_ac_records(...)`` below.
"""

from __future__ import annotations

import pytest

from tests.ac_registry.ac_support import (
    annex_ac_records,
    concat_apps,
    concat_dashboard,
    concat_named,
    read_source,
)

ANNEX = dict(annex_ac_records("docs/design/screens/08-ml-evals.md"))


@pytest.mark.xfail(
    strict=True,
    reason="spec-only · gap: the 08 Tune-panel row `Generar datos sintéticos` (Tune ★) is marked `spec-only · gap` (folds into `POST /evals/suites/{id}/cases`)",
)
def test_ac_08_901_the_tune_panel_renders_failing_cases_with():
    """AC-08-901 — verbatim obligation of ANNEX["AC-08-901"].

    The Tune panel renders failing cases with synthetic-data generation and proposed prompt/config adjustments, every element marked `spec-only · gap` until the tuning backend exists.

    Disclosed gap — asserts the annex spec-only surface exists (it does not; the xfail reason quotes the annex own gap marker).
    """
    assert "Generar datos sintéticos" in concat_named("eval"), (
        "AC-08-901: the criterion surface must render 'Generar datos sintéticos' — it does not"
    )


@pytest.mark.xfail(
    strict=True,
    reason="spec-only · gap: the 08 Tune-panel row `Ejecutar tuning` (Tune ★) is marked `spec-only · gap` — the tuning-run surface folds into `POST /evals/suites/{id}/cases`",
)
def test_ac_08_902_ejecutar_tuning_produces_a_new_eval_run():
    """AC-08-902 — verbatim obligation of ANNEX["AC-08-902"].

    `Ejecutar tuning` produces a NEW eval run record (distinct run id, `triggered_by`) — it never mutates the failed run (both runs are immutable evidence) and a fabricated score cannot exist (constructed invariant).

    Disclosed gap — asserts the annex spec-only surface exists (it does not; the xfail reason quotes the annex own gap marker).
    """
    assert "Ejecutar tuning" in concat_named("eval"), (
        "AC-08-902: the criterion surface must render 'Ejecutar tuning' — it does not"
    )


@pytest.mark.xfail(
    strict=True,
    reason="spec-only · gap: the 08 feedback row `Rate output 1–5` + `Convertir en caso de regresión` is marked `spec-only · gap`",
)
def test_ac_08_904_stakeholder_feedback_renders_a_1_5_rating():
    """AC-08-904 — verbatim obligation of ANNEX["AC-08-904"].

    Stakeholder feedback renders a 1–5 rating + comment and converts a rated output into a regression case (input/expected prefilled); agent writes to the rating surface are hidden and denied `fail-closed`.

    Disclosed gap — asserts the annex spec-only surface exists (it does not; the xfail reason quotes the annex own gap marker).
    """
    assert "Rate output" in concat_dashboard(), (
        "AC-08-904: the criterion surface must render 'Rate output' — it does not"
    )
    assert "Convertir en caso de regresión" in concat_dashboard(), (
        "AC-08-904: the criterion surface must render 'Convertir en caso de regresión' — it does not"
    )


@pytest.mark.xfail(
    strict=True,
    reason="spec-only · gap: the 08 Tune-panel row `Proponer ajuste` (Tune ★) is marked `spec-only · gap` — tuning proposals write no receipt because the surface does not exist",
)
def test_ac_08_905_every_tuning_proposal_tuning_run_rating_and():
    """AC-08-905 — verbatim obligation of ANNEX["AC-08-905"].

    Every tuning proposal, tuning run, rating and derived case writes exactly one receipt (actor, lane, before/after, undo handle); undo is a new receipt; policy-store outage disables tuning + feedback writes with the degraded banner.

    Disclosed gap — asserts the annex spec-only surface exists (it does not; the xfail reason quotes the annex own gap marker).
    """
    assert "Proponer ajuste" in concat_dashboard(), (
        "AC-08-905: the criterion surface must render 'Proponer ajuste' — it does not"
    )


@pytest.mark.xfail(
    strict=True,
    reason="not-implemented · milestone M3 · PKG-Ax: the scorer dialog 7-built-ins listing + human-authored-parameter + no-invented-scorer-keys law is unproven (zero `7 built-ins` strings in the scorer/eval views, verified 2026-12-16)",
)
def test_ac_08_906_the_scorer_dialog_lists_the_built_in():
    """AC-08-906 — verbatim obligation of ANNEX["AC-08-906"].

    The scorer dialog lists the built-in judge/evaluator set (7 built-ins incl. `llm_judge`) and applies human-authored scorer parameters; a custom scorer renders only after `register_evaluator` registration — no invented scorer keys.

    Milestone-deferred — asserts the criterion surface ships (it does not; the xfail reason names the owed milestone + the code fact).
    """
    assert "7 built-ins" in concat_named("eval", "judge", "scorer"), (
        "AC-08-906: the criterion surface must render '7 built-ins' — it does not"
    )


@pytest.mark.xfail(
    strict=True,
    reason="spec-only · gap: 08 §7 — compare+diff is tagged `spec-only` (no `/evals/runs/compare` endpoint exists)",
)
def test_ac_08_908_compare_renders_the_pass_rate_delta_per():
    """AC-08-908 — verbatim obligation of ANNEX["AC-08-908"].

    Compare renders the pass-rate delta (Δ per suite, Δ per evaluator) between run A and run B with regressions first, alongside the per-case diff and suite-mutation banner.

    Disclosed gap — asserts the annex spec-only surface exists (it does not; the xfail reason quotes the annex own gap marker).
    """
    assert "pass-rate delta" in concat_dashboard(), (
        "AC-08-908: the criterion surface must render 'pass-rate delta' — it does not"
    )


@pytest.mark.xfail(
    strict=True,
    reason="not-implemented · milestone M3 · PKG-Ax: the case×evaluator matrix endpoint `GET /evals/runs/{id}/metrics` ships nowhere (zero `{id}/metrics` strings in `apps/`, verified 2026-12-16)",
)
def test_ac_08_001_a_run_s_matrix_renders_exactly_get():
    """AC-08-001 — verbatim obligation of ANNEX["AC-08-001"].

    A run's matrix renders exactly `GET /evals/runs/{id}/metrics` rows — one per case × evaluator — with `score` ∈ [0,1] and explicit `passed`.

    Milestone-deferred — asserts the criterion surface ships (it does not; the xfail reason names the owed milestone + the code fact).
    """
    assert "{id}/metrics" in concat_apps(), (
        "AC-08-001: the criterion surface must render '{id}/metrics' — it does not"
    )


@pytest.mark.xfail(
    strict=True,
    reason="spec-only · gap: 08 §7 — no `/evals/runs/compare` endpoint (compare+diff is a UI composition over two runs `/metrics` and is tagged `spec-only`)",
)
def test_ac_08_003_compare_diff_lists_regressions_first_shows_e():
    """AC-08-003 — verbatim obligation of ANNEX["AC-08-003"].

    Compare+diff lists regressions first, shows expected-vs-actual per differing case, and flags suite mutations between the two runs.

    Disclosed gap — asserts the annex spec-only surface exists (it does not; the xfail reason quotes the annex own gap marker).
    """
    assert "expected-vs-actual" in concat_dashboard(), (
        "AC-08-003: the criterion surface must render 'expected-vs-actual' — it does not"
    )
    assert "suite mutations" in concat_dashboard(), (
        "AC-08-003: the criterion surface must render 'suite mutations' — it does not"
    )


@pytest.mark.xfail(
    strict=True,
    reason="not-implemented · milestone M3 · PKG-Ax: the cross-tenant denial/404 render is unproven on the eval surfaces (zero `404` strings in the eval views, verified 2026-12-16)",
)
def test_ac_08_004_cross_tenant_suite_run_metric_access_renders():
    """AC-08-004 — verbatim obligation of ANNEX["AC-08-004"].

    Cross-tenant suite/run/metric access renders the denial/404 state — never another tenant's data (shipped tenant-scoping contract).

    Milestone-deferred — asserts the criterion surface ships (it does not; the xfail reason names the owed milestone + the code fact).
    """
    assert "404" in concat_named("eval"), (
        "AC-08-004: the criterion surface must render '404' — it does not"
    )


def test_ac_08_005_rollback_affordance_and_endpoint_ship():
    """AC-08-005 — verbatim obligation of ANNEX["AC-08-005"].

    Model deployment renders `pending-approval` until the `model_deployment` approval resolves; rollback creates a new deployment record (history preserved).

    Live binding (partial — the honest ceiling of this mixed row): the rollback
    affordance and its previous-version endpoint are asserted present. The
    `pending-approval` gating render is the paired xfail node.
    """
    src = read_source("dashboard/src/views/view-models.ts")
    assert "rollbackDeployment" in src, "AC-08-005: the rollback affordance must ship"
    assert "/deployments/${endpointId}/rollback" in src, "AC-08-005: the rollback binding must ship"
    assert "/deployments/{deployment_id}/rollback" in concat_apps(), (
        "AC-08-005: the rollback endpoint must ship"
    )


@pytest.mark.xfail(
    strict=True,
    reason="not-implemented · milestone M3 · PKG-Ax: the `pending-approval` deployment gating render is absent — zero `pending-approval` strings in `view-models.ts` (the deployment surface; the only console hit is the scraper publish-queue message `scraper.templates.publishPending`, a different surface — probe narrowed 2026-12-16 22:3x); the rollback half ships (`view-models.ts:154-156` button + `apps/ml_platform/api_predict.py:144` `/deployments/{deployment_id}/rollback`)",
)
def test_ac_08_005_model_deployment_renders_pending_approval_un():
    """AC-08-005 — verbatim obligation of ANNEX["AC-08-005"].

    Model deployment renders `pending-approval` until the `model_deployment` approval resolves; rollback creates a new deployment record (history preserved).

    Milestone-deferred — asserts the criterion surface ships (it does not; the xfail reason names the owed milestone + the code fact).
    """
    assert "pending-approval" in read_source("dashboard/src/views/view-models.ts"), (
        "AC-08-005: the criterion surface must render 'pending-approval' — it does not"
    )


@pytest.mark.xfail(
    strict=True,
    reason="not-implemented · milestone M3 · PKG-Ax: the feature-statistics/online-lookup UI ships nowhere in `dashboard/src` (zero `/features/online` strings, verified 2026-12-16) — the lookup endpoint itself ships (`apps/features`)",
)
def test_ac_08_006_feature_group_statistics_and_online_lookup_f():
    """AC-08-006 — verbatim obligation of ANNEX["AC-08-006"].

    Feature group statistics and online lookup (`/features/online/{entity_key_value}`) render with fetch timestamps; compute failures show per-feature errors.

    Milestone-deferred — asserts the criterion surface ships (it does not; the xfail reason names the owed milestone + the code fact).
    """
    assert "/features/online" in concat_dashboard(), (
        "AC-08-006: the criterion surface must render '/features/online' — it does not"
    )


@pytest.mark.xfail(
    strict=True,
    reason="not-implemented · milestone M3 · PKG-Ax: the trust-rating + failure-taxonomy render is absent (zero `trust rating`/`failure taxonomy` strings, verified 2026-12-16; 08 §7 — no scorecard/trust-rating/drift API)",
)
def test_ac_08_007_the_agent_scorecard_shows_per_agent_eval():
    """AC-08-007 — verbatim obligation of ANNEX["AC-08-007"].

    The agent scorecard shows per-agent eval history (CRUCIBLE runs + `/ml/agents/{id}/evaluations`), failure taxonomy buckets, drift alerts and human trust ratings — with trust ratings never writable by an agent.

    Milestone-deferred — asserts the criterion surface ships (it does not; the xfail reason names the owed milestone + the code fact).
    """
    assert "trust rating" in concat_dashboard(), (
        "AC-08-007: the criterion surface must render 'trust rating' — it does not"
    )
    assert "failure taxonomy" in concat_dashboard(), (
        "AC-08-007: the criterion surface must render 'failure taxonomy' — it does not"
    )
