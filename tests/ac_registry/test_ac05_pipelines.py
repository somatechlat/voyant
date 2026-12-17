"""[R3] AC-05-906/-907 — Proposals + Canvas⇄YAML (annex `05-pipelines-versioning.md`).

Only the ACs the annex places in column 1 of an AC table are registrable
(``annex_ac_cells``): AC-05-906 and AC-05-907. AC-05-001…-018 sit in the telemetry
tables (column 2) and are outside the registry's doc-truth parser.

Both registrable ACs describe forward surfaces (the proposal object and the
declarative canvas⇄YAML round-trip have no backend — 05 gaps register), so they are
``spec-only · gap``. AC-05-907 carries one live sub-law that IS implemented: graph-level
run policies (the schedule) render once at graph level as the pipeline scheduler gap
(``PIPELINE_SCHEDULER_GAP`` — 05's ``Pipeline.schedule`` is not wired to the in-repo
runner, ``ScrapeSchedule``-only), never a fabricated firing.
"""

from __future__ import annotations

import pytest

from tests.ac_registry.ac_support import read_source

VIEW_PIPELINES = read_source("dashboard/src/views/view-pipelines.ts")
DATAOPS = read_source("dashboard/src/lib/dataops-api.ts")


# ── AC-05-906 (spec-only · gap) ─────────────────────────────────────────────
# "Every agent-proposed graph change renders in the Proposals tab with a diff; apply
# is human-only and receipted; the proposing agent's apply affordance is hidden and
# the service DENYs (REJECT-SELF)."
@pytest.mark.xfail(
    strict=True,
    reason=(
        "spec-only · gap: the proposal object (split diffs, review marks) has no backend resource "
        "(05 gaps register (2)) — the Proposals tab + REJECT-SELF apply compose from live "
        "`/versioning` + `/approvals` but the proposal surface is forward"
    ),
)
def test_ac_05_906_proposals_tab_with_diff_and_reject_self_apply() -> None:
    """AC-05-906: agent-proposed graph changes render in the Proposals tab with a diff + REJECT-SELF apply."""
    assert "Proposals" in VIEW_PIPELINES and "REJECT-SELF" in VIEW_PIPELINES


# ── AC-05-907 (spec-only · gap) + one live sub-law ─────────────────────────
# "Canvas ⇄ YAML round-trips without divergence; graph-level run policies render once
# at graph level with per-step inheritance visible — never silently re-declared per
# step."
@pytest.mark.xfail(
    strict=True,
    reason=(
        "spec-only · gap: canvas⇄YAML round-trip + the declarative target-state compiler have no "
        "backend (VOY-05-901/902 designed-forward) — a round-trip and per-step inheritance cannot be "
        "rendered without a YAML/declarative model"
    ),
)
def test_ac_05_907_canvas_yaml_round_trips_without_divergence() -> None:
    """AC-05-907: canvas ⇄ YAML round-trips without divergence + per-step policy inheritance."""
    assert "yaml" in VIEW_PIPELINES.lower() and "inheritance" in VIEW_PIPELINES.lower()


def test_ac_05_907_run_policies_render_once_at_graph_level_as_scheduler_gap() -> None:
    """AC-05-907 (live sub-law): graph-level run policies render once at graph level as the schedule
    gap — never a fabricated firing and never silently re-declared per step. The 05 schedule column
    is ``Pipeline.schedule`` — NOT wired to the in-repo runner (``ScrapeSchedule``-only; FLIP lead
    ruling 2026-12-17) — so it carries the pipeline gap, never the implemented-runner claim (T-03)."""
    # The canonical scrape scheduler label is declared exactly once in dataops-api
    # (W1 flip wording; the pre-fix record lives in the constant's comment).
    assert DATAOPS.count("export const SCHEDULER_GAP =") == 1
    assert (
        "implemented · in-repo runner (SchedulerRunner.tick · exactly-once via ScheduleFiring unique slot)"
        in DATAOPS
    )
    # Pipeline/embedding schedules keep their own honest gap — declared exactly once.
    assert DATAOPS.count("export const PIPELINE_SCHEDULER_GAP =") == 1
    assert "pipeline schedules not wired to the in-repo runner (ScrapeSchedule-only)" in DATAOPS
    assert "SCHEDULER_CLAUSE" in DATAOPS and "trigger-enable = approval item" in DATAOPS
    # The 05 screen renders the schedule gap at graph level (the pipeline schedule column),
    # once per row — not per step, and only the pipeline gap (never the implemented-runner claim).
    assert "data-scheduler-gap" in VIEW_PIPELINES
    assert "PIPELINE_SCHEDULER_GAP" in VIEW_PIPELINES
    assert "SCHEDULER_GAP" not in VIEW_PIPELINES.replace("PIPELINE_SCHEDULER_GAP", "")
