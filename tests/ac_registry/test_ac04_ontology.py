"""[R3] AC-04-001…-020 + 901…-905 — Ontology & object views (annex 04-ontology.md).

Event-shaped ACs record the col-1 event contract as obligation_context;
VOY-04-901…-903 are two-shape (requirement row + event row) and record obligation_alt
pairs; VOY-04-904/-905 are requirement rows (context = VOY id). Live ACs bind their
executable surfaces; gap ACs are xfail-strict and can never pass."""

from __future__ import annotations

import pytest

from tests.ac_registry.ac_support import read_source

ACTION_EXECUTOR = read_source("apps/ontology/action_executor.py")
ACTION_HANDLERS = read_source("apps/ontology/action_handlers.py")
API_TS = read_source("dashboard/src/lib/api.ts")
BRANCHING = read_source("apps/ontology/branching.py")
BRANCHING_API = read_source("apps/ontology/branching_api.py")
CORE_API = read_source("apps/core/api.py")
INTENT_ENGINE = read_source("apps/intent/engine.py")
RECEIPTS = read_source("apps/governance/receipts.py")
VERSIONING_ERRORS = read_source("apps/versioning/errors.py")
VIEW_ONT = read_source("dashboard/src/views/view-ontology.ts")
VIEW_ONT_BASE = read_source("dashboard/src/views/view-ontology-base.ts")
VIEW_ONT_DETAIL = read_source("dashboard/src/views/view-ontology-detail.ts")
VIEW_ONT_TYPES = read_source("dashboard/src/views/view-ontology-types.ts")
VIEW_ONT_VIEWS = read_source("dashboard/src/views/view-ontology-views.ts")

# ──────────────────────────────────────────────────────────────────────────
# AC-04-001 (spec-only · gap) — all five modes render the same selection context


@pytest.mark.xfail(
    strict=True,
    reason=(
        'spec-only · gap: 04 gap register (1) — "code/schema modes and the export/versioning panel have no dedicated UI today (API live) — `spec-only`".'
    ),
)
def test_ac_04_001_all_five_modes_render_same_selection_context() -> None:
    """AC-04-001 (spec-only · gap): ``voyant.ui.ontology.mode_change`` — all five modes render the same selection context"""
    assert "'code' | 'schema'" in VIEW_ONT_TYPES


# ──────────────────────────────────────────────────────────────────────────
# AC-04-002 (live) — filter builder narrows rows without page reload


def test_ac_04_002_filter_builder_narrows_rows_without_reload() -> None:
    """AC-04-002 (live): ``voyant.ui.ontology.filter`` — filter builder narrows rows without page reload"""
    assert "_applyFilter" in VIEW_ONT_BASE
    assert "_renderFilterBuilder" in VIEW_ONT_DETAIL


# ──────────────────────────────────────────────────────────────────────────
# AC-04-003 (live) — non-writer sees 403 card on write attempt, no optimistic row


def test_ac_04_003_write_denied_403_card_no_optimistic_row() -> None:
    """AC-04-003 (live): ``voyant.ui.ontology.write_denied`` — non-writer sees 403 card on write attempt, no optimistic row"""
    assert "res.status === 403" in API_TS
    assert "api.post('/ontology/types'" in VIEW_ONT_BASE


# ──────────────────────────────────────────────────────────────────────────
# AC-04-004 (spec-only · gap) — export hands off to 04-3 with current tenant + version


@pytest.mark.xfail(
    strict=True,
    reason=(
        'spec-only · gap: 04 gap register (1) — "code/schema modes and the export/versioning panel have no dedicated UI today (API live) — `spec-only`".'
    ),
)
def test_ac_04_004_schema_export_hands_off_with_tenant_version() -> None:
    """AC-04-004 (spec-only · gap): ``voyant.ui.ontology.schema_export`` — export hands off to 04-3 with current tenant + version"""
    assert "schema_export" in VIEW_ONT


# ──────────────────────────────────────────────────────────────────────────
# AC-04-005 (live) — Full and Panel render identical property data


def test_ac_04_005_full_and_panel_render_identical_property_data() -> None:
    """AC-04-005 (live): ``voyant.ui.object.view` (form factor, tab)` — Full and Panel render identical property data"""
    assert "Object.entries(inst.properties" in VIEW_ONT_DETAIL
    # 2026-12-16 drift: the header ships i18n (`onto.props.title` = `Propiedades`).
    assert "onto.props.title" in VIEW_ONT_DETAIL


# ──────────────────────────────────────────────────────────────────────────
# AC-04-006 (live) — action produces receipt with before/after + policy trace


def test_ac_04_006_action_receipt_carries_before_after_policy_trace() -> None:
    """AC-04-006 (live): ``voyant.ui.object.action_run`` — action produces receipt with before/after + policy trace"""
    assert "policy trace" in RECEIPTS
    assert "undo handle" in RECEIPTS


# ──────────────────────────────────────────────────────────────────────────
# AC-04-007 (spec-only · gap) — undo blocked-with-explanation when a later edit depends on it


@pytest.mark.xfail(
    strict=True,
    reason=(
        'spec-only · gap: no later-edit dependency guard exists in the action/undo layer — the "undo blocked-with-explanation when a later edit depends on it" string has no render site (`apps/ontology/action_handlers.py` ships `_undo_*` without dependency blocking).'
    ),
)
def test_ac_04_007_undo_blocked_with_explanation_on_later_dependent_edit() -> None:
    """AC-04-007 (spec-only · gap): ``voyant.ui.object.undo`` — undo blocked-with-explanation when a later edit depends on it"""
    assert "later edit" in ACTION_HANDLERS


# ──────────────────────────────────────────────────────────────────────────
# AC-04-008 (live) — policy-requiring action queues approval before execution


def test_ac_04_008_policy_action_queues_approval_before_execution() -> None:
    """AC-04-008 (live): ``voyant.ui.object.action_approval`` — policy-requiring action queues approval before execution"""
    assert "requires_approval" in ACTION_EXECUTOR
    assert "_request_approval" in ACTION_EXECUTOR


# ──────────────────────────────────────────────────────────────────────────
# AC-04-009 (spec-only · gap) — export returns attachment with requested format + version


@pytest.mark.xfail(
    strict=True,
    reason=(
        'spec-only · gap: 04 gap register (1) — "code/schema modes and the export/versioning panel have no dedicated UI today (API live) — `spec-only`".'
    ),
)
def test_ac_04_009_export_returns_attachment_with_format_version() -> None:
    """AC-04-009 (spec-only · gap): ``voyant.ui.ontology.export` (format, version)` — export returns attachment with requested format + version"""
    assert "attachment" in VIEW_ONT


# ──────────────────────────────────────────────────────────────────────────
# AC-04-010 (live) — merge reflects in branch list and bumps version context


def test_ac_04_010_merge_reflects_in_branch_list_and_bumps_version_context() -> None:
    """AC-04-010 (live): ``voyant.ui.ontology.branch_merge`` — merge reflects in branch list and bumps version context"""
    assert "def merge_branch" in BRANCHING_API
    assert "def list_branches" in BRANCHING_API
    assert "merged_at" in BRANCHING


# ──────────────────────────────────────────────────────────────────────────
# AC-04-011 (live) — released manifest is immutable (further changes 4xx with clear message


def test_ac_04_011_released_manifest_immutable_further_changes_4xx() -> None:
    """AC-04-011 (live): ``voyant.ui.versioning.manifest_release`` — released manifest is immutable (further changes 4xx with clear message)"""
    assert "A released manifest cannot be modified" in VERSIONING_ERRORS


# ──────────────────────────────────────────────────────────────────────────
# AC-04-012 (spec-only · gap) — no tool call executes before plan approval — the ONLY exception is **G


@pytest.mark.xfail(
    strict=True,
    reason=(
        'spec-only · gap: the G-11 exception "auto-allow may skip the plan gate only for tool calls matching a human-authored `14`-rule; the rule write itself is human-only and receipted" has no implementation — `apps/intent/engine.py` carries no approval routing at all, so the plan gate is unverified end-to-end.'
    ),
)
def test_ac_04_012_plan_gate_g11_auto_allow_exception() -> None:
    """AC-04-012 (spec-only · gap): ``voyant.ui.expedition.plan_approved`` — no tool call executes before plan approval — the ONLY exception is **G-11: auto-allow may skip the plan gate only for tool calls matching a human-authored `14`-rule; the rule write itself is human-only and receipted**"""
    assert "auto-allow" in INTENT_ENGINE


# ──────────────────────────────────────────────────────────────────────────
# AC-04-013 (spec-only · gap) — every candidate renders an evidence badge with resolvable source link


@pytest.mark.xfail(
    strict=True,
    reason=(
        'spec-only · gap: 04 gap register (3) — "expedition records (findings/verdicts/rejected sets) have no backend resource — `spec-only`, promoted via live branch/manifest APIs".'
    ),
)
def test_ac_04_013_every_finding_renders_evidence_badge_with_source_link() -> None:
    """AC-04-013 (spec-only · gap): ``voyant.ui.expedition.finding`` — every candidate renders an evidence badge with resolvable source link"""
    assert "evidence" in VIEW_ONT_VIEWS


# ──────────────────────────────────────────────────────────────────────────
# AC-04-014 (spec-only · gap) — accept/reject/adjust persists per element and is reversible pre-promot


@pytest.mark.xfail(
    strict=True,
    reason=(
        'spec-only · gap: 04 gap register (5) — "verdict persistence in 04-4/04-5 requires the expedition record resource before e2e (AC-04-014/020 depend on it)".'
    ),
)
def test_ac_04_014_verdict_persists_per_element_reversible_pre_promotion() -> None:
    """AC-04-014 (spec-only · gap): ``voyant.ui.expedition.verdict`` — accept/reject/adjust persists per element and is reversible pre-promotion"""
    assert "reversible" in VIEW_ONT_VIEWS


# ──────────────────────────────────────────────────────────────────────────
# AC-04-015 (spec-only · gap) — unreachable sources yield partial banner, mission continues fail-close


@pytest.mark.xfail(
    strict=True,
    reason=(
        'spec-only · gap: 04 gap register (3) — "expedition records (findings/verdicts/rejected sets) have no backend resource — `spec-only`, promoted via live branch/manifest APIs".'
    ),
)
def test_ac_04_015_unreachable_sources_partial_banner_failclosed_mission() -> None:
    """AC-04-015 (spec-only · gap): ``voyant.ui.expedition.partial`` — unreachable sources yield partial banner, mission continues fail-closed on permission errors"""
    assert "partial" in VIEW_ONT_VIEWS


# ──────────────────────────────────────────────────────────────────────────
# AC-04-016 (spec-only · gap) — cost cap pauses at step boundary for human approval


@pytest.mark.xfail(
    strict=True,
    reason=(
        'spec-only · gap: 04 gap register (3) — "expedition records (findings/verdicts/rejected sets) have no backend resource — `spec-only`, promoted via live branch/manifest APIs".'
    ),
)
def test_ac_04_016_cost_cap_pauses_at_step_boundary_for_approval() -> None:
    """AC-04-016 (spec-only · gap): ``voyant.ui.expedition.cost_cap`` — cost cap pauses at step boundary for human approval"""
    assert "cost cap" in VIEW_ONT_VIEWS


# ──────────────────────────────────────────────────────────────────────────
# AC-04-017 (spec-only · gap) — split diff shows every accepted AND rejected element with evidence lin


@pytest.mark.xfail(
    strict=True,
    reason=(
        'spec-only · gap: 04 gap register (3) — "expedition records (findings/verdicts/rejected sets) have no backend resource — `spec-only`, promoted via live branch/manifest APIs".'
    ),
)
def test_ac_04_017_split_diff_shows_accepted_and_rejected_with_evidence() -> None:
    """AC-04-017 (spec-only · gap): ``voyant.ui.promotion.review_open`` — split diff shows every accepted AND rejected element with evidence link"""
    assert "split diff" in VIEW_ONT_VIEWS


# ──────────────────────────────────────────────────────────────────────────
# AC-04-018 (spec-only · gap) — conflicting elements block promote until resolved


@pytest.mark.xfail(
    strict=True,
    reason=(
        'spec-only · gap: 04 gap register (3) — "expedition records (findings/verdicts/rejected sets) have no backend resource — `spec-only`, promoted via live branch/manifest APIs".'
    ),
)
def test_ac_04_018_conflicting_elements_block_promote_until_resolved() -> None:
    """AC-04-018 (spec-only · gap): ``voyant.ui.promotion.checks`` — conflicting elements block promote until resolved"""
    assert "conflicting" in VIEW_ONT_VIEWS


# ──────────────────────────────────────────────────────────────────────────
# AC-04-019 (spec-only · gap) — promote yields branch merge + semver + manifest + ODL handle + receipt


@pytest.mark.xfail(
    strict=True,
    reason=(
        'spec-only · gap: 04 gap register (3) — the promote chain is "promoted via live branch/manifest APIs" only: branch merge exists but semver + manifest + ODL handle + receipt do not compose into one promote today.'
    ),
)
def test_ac_04_019_promote_yields_branch_merge_semver_manifest_receipt() -> None:
    """AC-04-019 (spec-only · gap): ``voyant.ui.promotion.commit`` — promote yields branch merge + semver + manifest + ODL handle + receipt"""
    assert "semver" in BRANCHING_API


# ──────────────────────────────────────────────────────────────────────────
# AC-04-020 (spec-only · gap) — rejected candidates remain queryable in the expedition record


@pytest.mark.xfail(
    strict=True,
    reason=(
        'spec-only · gap: 04 gap register (5) — "verdict persistence in 04-4/04-5 requires the expedition record resource before e2e (AC-04-014/020 depend on it)".'
    ),
)
def test_ac_04_020_rejected_candidates_remain_queryable_in_expedition_record() -> None:
    """AC-04-020 (spec-only · gap): ``voyant.ui.promotion.rejected_retained`` — rejected candidates remain queryable in the expedition record"""
    assert "expedition" in CORE_API


# ──────────────────────────────────────────────────────────────────────────
# AC-04-901 (spec-only · gap) — every definition renders owner + approval state; unapproved drafts lab


@pytest.mark.xfail(
    strict=True,
    reason=(
        'spec-only · gap: 04 gap register (6) — "the shared semantics layer (04-6) is `spec-only · gap` — no backend; owner/approval state is spec-rendered only (AC-04-902/903 unverified end-to-end)".'
    ),
)
def test_ac_04_901_semantics_definitions_render_owner_and_approval_state() -> None:
    """AC-04-901 (spec-only · gap): ``voyant.ui.semantics.definition_view`` — every definition renders owner + approval state; unapproved drafts labeled in both lanes"""
    assert "semantics" in CORE_API


# ──────────────────────────────────────────────────────────────────────────
# AC-04-902 (spec-only · gap) — approval affordance hidden for the drafting agent + service DENY + den


@pytest.mark.xfail(
    strict=True,
    reason=(
        'spec-only · gap: 04 gap register (6) — "the shared semantics layer (04-6) is `spec-only · gap` — no backend; owner/approval state is spec-rendered only (AC-04-902/903 unverified end-to-end)".'
    ),
)
def test_ac_04_902_definition_approval_human_only_reject_self() -> None:
    """AC-04-902 (spec-only · gap): ``voyant.ui.semantics.approve`` — approval affordance hidden for the drafting agent + service DENY + denial receipt"""
    assert "REJECT-SELF" in ACTION_EXECUTOR


# ──────────────────────────────────────────────────────────────────────────
# AC-04-903 (spec-only · gap) — definition write/approval writes a receipt; undo = new inverse receipt


@pytest.mark.xfail(
    strict=True,
    reason=(
        'spec-only · gap: 04 gap register (6) — "the shared semantics layer (04-6) is `spec-only · gap` — no backend; owner/approval state is spec-rendered only (AC-04-902/903 unverified end-to-end)".'
    ),
)
def test_ac_04_903_definition_write_writes_receipt_undo_inverse_receipt() -> None:
    """AC-04-903 (spec-only · gap): ``voyant.ui.semantics.write`` — definition write/approval writes a receipt; undo = new inverse receipt"""
    assert "definition" in CORE_API


# ──────────────────────────────────────────────────────────────────────────
# AC-04-904 (spec-only · gap) — Typed editors + parameter forms + undo semantics + one action-log row


@pytest.mark.xfail(
    strict=True,
    reason=(
        'spec-only · gap: VOY-04-904 demands Typed editors + parameter forms + one action-log row per execution "render with `spec-only · gap` labels until the authoring UX ships" — the authoring UX has not shipped and no action-log row renders per execution.'
    ),
)
def test_ac_04_904_typed_editors_render_with_gap_labels() -> None:
    """AC-04-904 (spec-only · gap): `VOY-04-904` — Typed editors + parameter forms + undo semantics + one action-log row per execution render with `spec-only · gap` labels until the authoring UX ships"""
    assert "action-log" in VIEW_ONT_VIEWS


# ──────────────────────────────────────────────────────────────────────────
# AC-04-905 (spec-only · gap) — Every agent-drafted artifact renders a visible review flag; apply/prom


@pytest.mark.xfail(
    strict=True,
    reason=(
        'spec-only · gap: "Every agent-drafted artifact renders a visible review flag" has no render site — the REJECT-SELF promote affordance exists in `view-ontology-views.ts` but no visible review flag marks agent-drafted artifacts.'
    ),
)
def test_ac_04_905_agent_drafted_artifacts_carry_visible_review_flag() -> None:
    """AC-04-905 (spec-only · gap): `VOY-04-905` — Every agent-drafted artifact renders a visible review flag; apply/promote is human-only (REJECT-SELF: hidden affordance + service DENY + denial receipt), never self-applied"""
    assert "review flag" in VIEW_ONT_VIEWS
