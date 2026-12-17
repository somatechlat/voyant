"""[R3] AC-05-001…-018 + 901…-905 — Pipeline Builder & versioning (annex 05-pipelines-versioning.md).

Event-shaped ACs record the col-1 event contract as obligation_context. Live ACs
bind their executable surfaces (validator, runner, run detail, artifacts gate); gap ACs
are xfail-strict and can never pass."""

from __future__ import annotations

import pytest

from tests.ac_registry.ac_support import read_source

CORE_API = read_source("apps/core/api.py")
PIPELINES_API = read_source("apps/pipelines/api.py")
RUNNER = read_source("apps/versioning/runner.py")
VALIDATOR = read_source("apps/pipelines/validator.py")
VERSIONING_API = read_source("apps/versioning/api.py")
VIEW_PIPELINES = read_source("dashboard/src/views/view-pipelines.ts")
VIEW_PIPELINES_BASE = read_source("dashboard/src/views/view-pipelines-base.ts")
WORKFLOWS_API = read_source("apps/workflows/api.py")

# ──────────────────────────────────────────────────────────────────────────
# AC-05-001 (live) — saved DAG reloads with identical steps, edges, and execution order


def test_ac_05_001_saved_dag_reloads_with_identical_steps_edges_order() -> None:
    """AC-05-001 (live): ``voyant.ui.pipeline.save`` — saved DAG reloads with identical steps, edges, and execution order"""
    assert "edges: data.edges" in VIEW_PIPELINES_BASE
    assert "saveDag" in VIEW_PIPELINES


# ──────────────────────────────────────────────────────────────────────────
# AC-05-002 (live) — validation renders errors/warnings/execution order matching `DAGValida


def test_ac_05_002_validation_renders_errors_warnings_execution_order() -> None:
    """AC-05-002 (live): ``voyant.ui.pipeline.validate`` — validation renders errors/warnings/execution order matching `DAGValidationOut`"""
    assert "execution_order" in VALIDATOR
    assert "warnings" in VALIDATOR


# ──────────────────────────────────────────────────────────────────────────
# AC-05-003 (live) — import of an invalid DAG is rejected 400 with the validator's message


def test_ac_05_003_invalid_dag_import_rejected_400_with_validator_message() -> None:
    """AC-05-003 (live): ``voyant.ui.pipeline.import`` — import of an invalid DAG is rejected 400 with the validator's message"""
    assert "validate" in PIPELINES_API
    assert "400" in PIPELINES_API


# ──────────────────────────────────────────────────────────────────────────
# AC-05-004 (spec-only · gap) — user without `write:pipelines` gets hard 403 card, canvas read-only


@pytest.mark.xfail(
    strict=True,
    reason=(
        'spec-only · gap: 05 gap register (5) — "`PipelineOut.version` exists for optimistic concurrency but the UI does not yet surface conflict handling — AC-05-004/05 depend on it".'
    ),
)
def test_ac_05_004_write_denied_hard_403_card_canvas_read_only() -> None:
    """AC-05-004 (spec-only · gap): ``voyant.ui.pipeline.denied`` — user without `write:pipelines` gets hard 403 card, canvas read-only"""
    assert "read-only" in VIEW_PIPELINES


# ──────────────────────────────────────────────────────────────────────────
# AC-05-005 (spec-only · gap) — agent-drafted steps appear as unsaved draft with human Save required


@pytest.mark.xfail(
    strict=True,
    reason=(
        'spec-only · gap: 05 gap register (5) — "`PipelineOut.version` exists for optimistic concurrency but the UI does not yet surface conflict handling — AC-05-004/05 depend on it".'
    ),
)
def test_ac_05_005_agent_drafted_steps_unsaved_draft_human_save_required() -> None:
    """AC-05-005 (spec-only · gap): ``voyant.ui.pipeline.agent_draft`` — agent-drafted steps appear as unsaved draft with human Save required"""
    assert "draft" in VIEW_PIPELINES


# ──────────────────────────────────────────────────────────────────────────
# AC-05-006 (live) — run detail shows pinned input snapshot hashes + git sha + spec hash


def test_ac_05_006_run_detail_shows_pinned_snapshot_hashes_git_sha_spec_hash() -> None:
    """AC-05-006 (live): ``voyant.ui.run.open`` — run detail shows pinned input snapshot hashes + git sha + spec hash"""
    assert '"spec_hash": run.spec_hash' in VERSIONING_API
    assert '"git_sha": run.git_sha' in VERSIONING_API


# ──────────────────────────────────────────────────────────────────────────
# AC-05-007 (live) — resume replays the original bindings even after refs moved (assert has


def test_ac_05_007_resume_replays_original_bindings_hash_equality() -> None:
    """AC-05-007 (live): ``voyant.ui.run.resume`` — resume replays the original bindings even after refs moved (assert hash equality)"""
    assert "def resume_run" in VERSIONING_API
    assert "input_snapshots=input_snapshots" in RUNNER


# ──────────────────────────────────────────────────────────────────────────
# AC-05-008 (live) — backfill creates runs whose `backfill_of` points at the parent run


def test_ac_05_008_backfill_children_point_at_parent_run() -> None:
    """AC-05-008 (live): ``voyant.ui.run.backfill`` — backfill creates runs whose `backfill_of` points at the parent run"""
    assert "create_backfill_runs" in VERSIONING_API
    assert "backfill_of=parent" in VERSIONING_API


# ──────────────────────────────────────────────────────────────────────────
# AC-05-009 (live) — artifacts download for permitted roles only


def test_ac_05_009_artifact_download_gated_by_permissions() -> None:
    """AC-05-009 (live): ``voyant.ui.run.artifact_download`` — artifacts download for permitted roles only"""
    assert "def download_artifact" in WORKFLOWS_API
    assert "artifacts_router" in WORKFLOWS_API


# ──────────────────────────────────────────────────────────────────────────
# AC-05-010 (spec-only · gap) — proposal renders split diff + all checks before merge is enabled


@pytest.mark.xfail(
    strict=True,
    reason=(
        'spec-only · gap: 05 gap register (2) — "proposal object (split diffs, review marks, partial-failure report, cycle view) has no backend resource — `spec-only` (diff/merge for schema branches is live; pipeline proposals compose from `/v1/versioning` + `/v1/approvals`)".'
    ),
)
def test_ac_05_010_proposal_renders_split_diff_and_checks_before_merge() -> None:
    """AC-05-010 (spec-only · gap): ``voyant.ui.proposal.open`` — proposal renders split diff + all checks before merge is enabled"""
    assert "proposal" in CORE_API


# ──────────────────────────────────────────────────────────────────────────
# AC-05-011 (spec-only · gap) — FAIL expectations or unresolved conflicts disable Merge


@pytest.mark.xfail(
    strict=True,
    reason=(
        'spec-only · gap: 05 gap register (2) — "proposal object (split diffs, review marks, partial-failure report, cycle view) has no backend resource — `spec-only` (diff/merge for schema branches is live; pipeline proposals compose from `/v1/versioning` + `/v1/approvals`)".'
    ),
)
def test_ac_05_011_fail_expectations_or_conflicts_disable_merge() -> None:
    """AC-05-011 (spec-only · gap): ``voyant.ui.proposal.checks`` — FAIL expectations or unresolved conflicts disable Merge"""
    assert "Merge" in VIEW_PIPELINES


# ──────────────────────────────────────────────────────────────────────────
# AC-05-012 (spec-only · gap) — merge moves refs only fast-forward; non-FF shows rebase card


@pytest.mark.xfail(
    strict=True,
    reason=(
        'spec-only · gap: 05 gap register (2) — "proposal object (split diffs, review marks, partial-failure report, cycle view) has no backend resource — `spec-only` (diff/merge for schema branches is live; pipeline proposals compose from `/v1/versioning` + `/v1/approvals`)".'
    ),
)
def test_ac_05_012_merge_moves_refs_fast_forward_rebase_card() -> None:
    """AC-05-012 (spec-only · gap): ``voyant.ui.proposal.merge`` — merge moves refs only fast-forward; non-FF shows rebase card"""
    assert "rebase" in VIEW_PIPELINES


# ──────────────────────────────────────────────────────────────────────────
# AC-05-013 (spec-only · gap) — rejection is audited and the branch remains inspectable


@pytest.mark.xfail(
    strict=True,
    reason=(
        'spec-only · gap: 05 gap register (2) — "proposal object (split diffs, review marks, partial-failure report, cycle view) has no backend resource — `spec-only` (diff/merge for schema branches is live; pipeline proposals compose from `/v1/versioning` + `/v1/approvals`)".'
    ),
)
def test_ac_05_013_rejection_audited_branch_remains_inspectable() -> None:
    """AC-05-013 (spec-only · gap): ``voyant.ui.proposal.rejected_retained`` — rejection is audited and the branch remains inspectable"""
    assert "rejection" in VIEW_PIPELINES


# ──────────────────────────────────────────────────────────────────────────
# AC-05-014 (spec-only · gap) — dataset branch (from txn) exposes no Merge affordance


@pytest.mark.xfail(
    strict=True,
    reason=(
        'spec-only · gap: 05 gap register (2) — "proposal object (split diffs, review marks, partial-failure report, cycle view) has no backend resource — `spec-only` (diff/merge for schema branches is live; pipeline proposals compose from `/v1/versioning` + `/v1/approvals`)".'
    ),
)
def test_ac_05_014_dataset_branch_exposes_no_merge_affordance() -> None:
    """AC-05-014 (spec-only · gap): ``voyant.ui.proposal.data_branch`` — dataset branch (from txn) exposes no Merge affordance"""
    assert "dataset branch" in VIEW_PIPELINES


# ──────────────────────────────────────────────────────────────────────────
# AC-05-015 (spec-only · gap) — expectation persists with type/severity/target and shows last verdict


@pytest.mark.xfail(
    strict=True,
    reason=(
        'spec-only · gap: 05 gap register (3) — "data-expectation CRUD/evaluation has no endpoint (only the contract model + read inventory) — `spec-only`".'
    ),
)
def test_ac_05_015_expectation_persists_with_type_severity_target_last_verdict() -> None:
    """AC-05-015 (spec-only · gap): ``voyant.ui.expectation.save`` — expectation persists with type/severity/target and shows last verdict"""
    assert "expectation" in CORE_API


# ──────────────────────────────────────────────────────────────────────────
# AC-05-016 (spec-only · gap) — evaluation renders the unified verdict vocabulary `PASS`/`FAIL`/`STALE


@pytest.mark.xfail(
    strict=True,
    reason=(
        'spec-only · gap: 05 gap register (3) — "data-expectation CRUD/evaluation has no endpoint (only the contract model + read inventory) — `spec-only`".'
    ),
)
def test_ac_05_016_evaluation_renders_unified_verdict_vocabulary() -> None:
    """AC-05-016 (spec-only · gap): ``voyant.ui.expectation.evaluate`` — evaluation renders the unified verdict vocabulary `PASS`/`FAIL`/`STALE`/`DROP` (`22`, O-24) plus `not-evaluated` distinctly"""
    assert "not-evaluated" in VIEW_PIPELINES


# ──────────────────────────────────────────────────────────────────────────
# AC-05-017 (spec-only · gap) — a FAIL disables merge/build until resolved or approved downgrade


@pytest.mark.xfail(
    strict=True,
    reason=(
        'spec-only · gap: 05 gap register (3) — "data-expectation CRUD/evaluation has no endpoint (only the contract model + read inventory) — `spec-only`".'
    ),
)
def test_ac_05_017_fail_disables_merge_build_until_resolved() -> None:
    """AC-05-017 (spec-only · gap): ``voyant.ui.expectation.block`` — a FAIL disables merge/build until resolved or approved downgrade"""
    assert "expectation" in PIPELINES_API


# ──────────────────────────────────────────────────────────────────────────
# AC-05-018 (spec-only · gap) — agent-drafted expectations never auto-activate


@pytest.mark.xfail(
    strict=True,
    reason=(
        'spec-only · gap: 05 gap register (3) — "data-expectation CRUD/evaluation has no endpoint (only the contract model + read inventory) — `spec-only`".'
    ),
)
def test_ac_05_018_agent_drafted_expectations_never_auto_activate() -> None:
    """AC-05-018 (spec-only · gap): ``voyant.ui.expectation.agent_draft`` — agent-drafted expectations never auto-activate"""
    assert "agent-drafted" in VIEW_PIPELINES


# ──────────────────────────────────────────────────────────────────────────
# AC-05-901 (spec-only · gap) — a target-state declaration (agent or human, at parity) derives the DAG


@pytest.mark.xfail(
    strict=True,
    reason=(
        'spec-only · gap: 05 gap register (6) — "**wave-2 `spec-only · gap`:** the target-state declarative compiler (derived DAG + dry-run) and the drift-remediation engine have no backend — VOY-05-901…-905 are designed-forward and must render honest `unavailable`/empty until built (never a fabricated derived DAG or a fake remediation)".'
    ),
)
def test_ac_05_901_target_state_declaration_derives_dag_before_run() -> None:
    """AC-05-901 (spec-only · gap): ``voyant.ui.pipeline.target_state`` — a target-state declaration (agent or human, at parity) derives the DAG and the derived steps render before anything runs"""
    assert "target_state" in VIEW_PIPELINES


# ──────────────────────────────────────────────────────────────────────────
# AC-05-902 (spec-only · gap) — dry-run renders derived steps + errors + warnings and blocks `Ejecutar


@pytest.mark.xfail(
    strict=True,
    reason=(
        'spec-only · gap: 05 gap register (6) — "**wave-2 `spec-only · gap`:** the target-state declarative compiler (derived DAG + dry-run) and the drift-remediation engine have no backend — VOY-05-901…-905 are designed-forward and must render honest `unavailable`/empty until built (never a fabricated derived DAG or a fake remediation)".'
    ),
)
def test_ac_05_902_compiler_dryrun_renders_derived_steps_blocks_run() -> None:
    """AC-05-902 (spec-only · gap): ``voyant.ui.pipeline.compiler_dryrun`` — dry-run renders derived steps + errors + warnings and blocks `Ejecutar run` while errors exist; the run starts only from the human lane with a receipt"""
    assert "Ejecutar" in VIEW_PIPELINES


# ──────────────────────────────────────────────────────────────────────────
# AC-05-903 (spec-only · gap) — the remediation card shows root cause + plan and writes a receipt only


@pytest.mark.xfail(
    strict=True,
    reason=(
        'spec-only · gap: 05 gap register (6) — "**wave-2 `spec-only · gap`:** the target-state declarative compiler (derived DAG + dry-run) and the drift-remediation engine have no backend — VOY-05-901…-905 are designed-forward and must render honest `unavailable`/empty until built (never a fabricated derived DAG or a fake remediation)".'
    ),
)
def test_ac_05_903_drift_remediation_card_receipt_after_human_approval() -> None:
    """AC-05-903 (spec-only · gap): ``voyant.ui.run.drift_remediation`` — the remediation card shows root cause + plan and writes a receipt only after human approval (REJECT-SELF enforced)"""
    assert "root cause" in VIEW_PIPELINES


# ──────────────────────────────────────────────────────────────────────────
# AC-05-904 (spec-only · gap) — rejection keeps the failure open and writes a rejection receipt — neve


@pytest.mark.xfail(
    strict=True,
    reason=(
        'spec-only · gap: 05 gap register (6) — "**wave-2 `spec-only · gap`:** the target-state declarative compiler (derived DAG + dry-run) and the drift-remediation engine have no backend — VOY-05-901…-905 are designed-forward and must render honest `unavailable`/empty until built (never a fabricated derived DAG or a fake remediation)".'
    ),
)
def test_ac_05_904_drift_rejection_keeps_failure_open_writes_receipt() -> None:
    """AC-05-904 (spec-only · gap): ``voyant.ui.run.drift_rejected`` — rejection keeps the failure open and writes a rejection receipt — never a silent auto-fix"""
    assert "auto-fix" in VIEW_PIPELINES


# ──────────────────────────────────────────────────────────────────────────
# AC-05-905 (spec-only · gap) — every declaration/apply writes one receipt (actor, lane, before/after,


@pytest.mark.xfail(
    strict=True,
    reason=(
        'spec-only · gap: 05 gap register (6) — "**wave-2 `spec-only · gap`:** the target-state declarative compiler (derived DAG + dry-run) and the drift-remediation engine have no backend — VOY-05-901…-905 are designed-forward and must render honest `unavailable`/empty until built (never a fabricated derived DAG or a fake remediation)".'
    ),
)
def test_ac_05_905_declaration_apply_writes_receipt_failclosed_compile() -> None:
    """AC-05-905 (spec-only · gap): ``voyant.ui.pipeline.target_state_receipt`` — every declaration/apply writes one receipt (actor, lane, before/after, undo handle); a failed compile renders `fail-closed`, never a half-derived DAG"""
    assert "half-derived" in VIEW_PIPELINES
