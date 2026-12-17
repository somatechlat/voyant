"""[R2] workflows-scheduler — annex `19-workflows-scheduler.md` AC register bindings (round-2 binding batch, 2026-12-16).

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
    concat_dashboard,
    concat_named,
)

ANNEX = dict(annex_ac_records("docs/design/screens/19-workflows-scheduler.md"))


@pytest.mark.xfail(
    strict=True,
    reason="not-implemented · milestone M5 · PKG-O: the DAG card (ordered steps + per-step status/duration/detail + missing-step-type-blocks-publish) renders nowhere (zero `DAG` strings in the workflow views, verified 2026-12-16)",
)
def test_ac_19_001_the_dag_card_renders_ordered_steps_extract():
    """AC-19-001 — verbatim obligation of ANNEX["AC-19-001"].

    The DAG card renders ordered steps extract (06E) → validate (06B gate) → materialize dataset → notify inbox with per-step status, duration and detail; a missing step type blocks publish.

    Milestone-deferred — asserts the criterion surface ships (it does not; the xfail reason names the owed milestone + the code fact).
    """
    assert "DAG card" in concat_dashboard(), (
        "AC-19-001: the criterion surface must render 'DAG card' — it does not"
    )


@pytest.mark.xfail(
    strict=True,
    reason="not-implemented · milestone M5 · PKG-O: the `attempt x/2` + backoff + terminal-`FAILED`-with-reason render ships nowhere (verified 2026-12-16)",
)
def test_ac_19_002_retry_renders_attempt_x_2_with_backoff():
    """AC-19-002 — verbatim obligation of ANNEX["AC-19-002"].

    Retry renders `attempt x/2` with backoff per step; the final failed attempt renders terminal `FAILED` with its reason — never a silent stop.

    Milestone-deferred — asserts the criterion surface ships (it does not; the xfail reason names the owed milestone + the code fact).
    """
    assert "attempt x/2" in concat_dashboard(), (
        "AC-19-002: the criterion surface must render 'attempt x/2' — it does not"
    )


@pytest.mark.xfail(
    strict=True,
    reason="not-implemented · milestone M5 · PKG-O: the SLA policy surface (`SLA breach` threshold/breach/alert) ships nowhere (verified 2026-12-16)",
)
def test_ac_19_003_sla_policy_renders_threshold_90_min_default():
    """AC-19-003 — verbatim obligation of ANNEX["AC-19-003"].

    SLA policy renders threshold (90 min default), breach state and an inbox breach alert; the `SLA breach` KPI increments only from verified run records.

    Milestone-deferred — asserts the criterion surface ships (it does not; the xfail reason names the owed milestone + the code fact).
    """
    assert "SLA breach" in concat_dashboard(), (
        "AC-19-003: the criterion surface must render 'SLA breach' — it does not"
    )


@pytest.mark.xfail(
    strict=True,
    reason="spec-only · gap: `spec-only · gap: scheduler not implemented (storage-only)` (T-03 next-fire `—` law) — the cell pre-W1 law is stale (PKG-W1 lands the real in-repo scheduler 2026-12-16); classified gap-not-pass and REPORTED (the amendment mandate covers AC-19-015 only)",
)
def test_ac_19_004_triggers_render_as_cron_api_manual_from():
    """AC-19-004 — verbatim obligation of ANNEX["AC-19-004"].

    Triggers render as `cron`/`API`/`manual` from verified run records (verified runs fire via API/CI); next-fire renders `—` and every firing affordance carries `spec-only · gap: scheduler not implemented (storage-only)` while the gap is open — no affordance anywhere implies a cron fires (T-03).

    Disclosed gap — asserts the annex spec-only surface exists (it does not; the xfail reason quotes the annex own gap marker).
    """
    assert "spec-only · gap: scheduler not implemented (storage-only)" in concat_named(
        "pipelin", "job", "scraper"
    ), (
        "AC-19-004: the criterion surface must render 'spec-only · gap: scheduler not implemented (storage-only)' — it does not"
    )


@pytest.mark.xfail(
    strict=True,
    reason="not-implemented · milestone M5 · PKG-O: the runs-table `RETRY` status + Receipt/Re-run columns render is unproven (zero `RETRY` strings anywhere, verified 2026-12-16)",
)
def test_ac_19_005_the_runs_table_renders_run_id_workflow():
    """AC-19-005 — verbatim obligation of ANNEX["AC-19-005"].

    The runs table renders run id, workflow, trigger, status (`SUCCESS`/`RETRY`/`FAILED`), duration, Receipt and Re-run; unverified feeds render `unavailable` — never fabricated rows (N-02).

    Milestone-deferred — asserts the criterion surface ships (it does not; the xfail reason names the owed milestone + the code fact).
    """
    assert "RETRY" in concat_dashboard(), (
        "AC-19-005: the criterion surface must render 'RETRY' — it does not"
    )


@pytest.mark.xfail(
    strict=True,
    reason="not-implemented · milestone M5 · PKG-O: the run-inspector `compute reference` + cost columns render nowhere (verified 2026-12-16)",
)
def test_ac_19_006_the_run_inspector_renders_the_per_step():
    """AC-19-006 — verbatim obligation of ANNEX["AC-19-006"].

    The run inspector renders the per-step timeline (timestamp · event · status), compute reference, cost (or `unavailable`) and the receipt link.

    Milestone-deferred — asserts the criterion surface ships (it does not; the xfail reason names the owed milestone + the code fact).
    """
    assert "compute reference" in concat_dashboard(), (
        "AC-19-006: the criterion surface must render 'compute reference' — it does not"
    )


@pytest.mark.xfail(
    strict=True,
    reason="not-implemented · milestone M5 · PKG-O: the re-materialize-previous-snapshot undo law renders nowhere (zero `re-materialize` strings anywhere, verified 2026-12-16)",
)
def test_ac_19_007_undo_of_a_materialize_step_executes_re():
    """AC-19-007 — verbatim obligation of ANNEX["AC-19-007"].

    Undo of a materialize step executes re-materialize previous snapshot as a **new** receipt referencing the original — never a silent revert.

    Milestone-deferred — asserts the criterion surface ships (it does not; the xfail reason names the owed milestone + the code fact).
    """
    assert "re-materialize" in concat_dashboard(), (
        "AC-19-007: the criterion surface must render 're-materialize' — it does not"
    )


@pytest.mark.xfail(
    strict=True,
    reason="not-implemented · milestone M5 · PKG-O: the agent-draft ≡ manual artifact identity law is unproven (zero `agent draft` lane labels anywhere, verified 2026-12-16)",
)
def test_ac_19_008_agent_drafted_and_human_authored_workflow_sc():
    """AC-19-008 — verbatim obligation of ANNEX["AC-19-008"].

    Agent-drafted and human-authored workflow/schedule artifacts are identical in schema and receipt shape; a draft-created workflow behaves no differently from a manual one (VOY-UIUX-D-01).

    Milestone-deferred — asserts the criterion surface ships (it does not; the xfail reason names the owed milestone + the code fact).
    """
    assert "agent draft" in concat_named("workflow", "pipelin", "job"), (
        "AC-19-008: the criterion surface must render 'agent draft' — it does not"
    )


@pytest.mark.xfail(
    strict=True,
    reason="not-implemented · milestone M5 · PKG-O: the verified-feed KPI law last-success timestamp render is unproven (zero `last-success` strings anywhere, verified 2026-12-16)",
)
def test_ac_19_011_kpi_tiles_are_computed_only_from_verified():
    """AC-19-011 — verbatim obligation of ANNEX["AC-19-011"].

    KPI tiles are computed only from verified feeds; a failed feed renders `unavailable` with last-success timestamp — never fabricated numbers.

    Milestone-deferred — asserts the criterion surface ships (it does not; the xfail reason names the owed milestone + the code fact).
    """
    assert "last-success" in concat_dashboard(), (
        "AC-19-011: the criterion surface must render 'last-success' — it does not"
    )


@pytest.mark.xfail(
    strict=True,
    reason="spec-only · gap: the gap-note law `records are stored; no scheduler fires them yet (gap)` is pre-W1 stale (PKG-W1 scheduler fires and receipts prove it 2026-12-16); classified gap-not-pass and REPORTED (the amendment mandate covers AC-19-015 only)",
)
def test_ac_19_014_the_standing_gap_note_region_renders_wheneve():
    """AC-19-014 — verbatim obligation of ANNEX["AC-19-014"].

    The standing gap note region renders whenever a schedule/firing surface is visible, and the schedule form states "records are stored; no scheduler fires them yet (gap)".

    Disclosed gap — asserts the annex spec-only surface exists (it does not; the xfail reason quotes the annex own gap marker).
    """
    assert "no scheduler fires them yet" in concat_dashboard(), (
        "AC-19-014: the criterion surface must render 'no scheduler fires them yet' — it does not"
    )
