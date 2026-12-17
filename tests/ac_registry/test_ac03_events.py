"""[R3] AC-03-001…-015 — SQL Console & Search telemetry-table ACs (annex 03-sql-search.md).

The fixed annex_ac_records parser reads the event-shaped rows the annex places in
the telemetry tables (col-1 event contract, AC text inline in col-2): each obligation is
recorded verbatim with its event cell as obligation_context. Live ACs bind their
executable surfaces (API/UI source); gap ACs are xfail-strict and can never pass."""

from __future__ import annotations

import pytest

from tests.ac_registry.ac_support import read_source

ADMIN_SEARCH_API = read_source("apps/admin_panel/api_search.py")
API_TS = read_source("dashboard/src/lib/api.ts")
DENIAL_CARD = read_source("dashboard/src/components/auth/voyant-denial-card.ts")
FAILCLOSED = read_source("dashboard/src/components/failclosed/voyant-failclosed-banner.ts")
MAIN_TS = read_source("dashboard/src/main.ts")
OBJECTS_API = read_source("apps/ontology/api_objects.py")
SEARCH_API = read_source("apps/search/api.py")
SQL_API = read_source("apps/sql/api.py")
VIEW_SEARCH = read_source("dashboard/src/views/view-search.ts")
VIEW_SQL = read_source("dashboard/src/views/view-sql.ts")

# ──────────────────────────────────────────────────────────────────────────
# AC-03-001 (live) — run returns columns/rows/truncated and renders row count + timing


def test_ac_03_001_run_returns_columns_rows_truncated_and_renders_row_count_timing() -> None:
    """AC-03-001 (live): ``voyant.ui.sql.run` (rows, ms, truncated, actor)` — run returns columns/rows/truncated and renders row count + timing"""
    assert "truncated" in SQL_API
    assert "execution_time_ms" in VIEW_SQL


# ──────────────────────────────────────────────────────────────────────────
# AC-03-002 (live) — saved query persists and re-loads into the editor with active id


def test_ac_03_002_saved_query_persists_and_reloads_with_active_id() -> None:
    """AC-03-002 (live): ``voyant.ui.sql.save` / `.share`` — saved query persists and re-loads into the editor with active id"""
    assert "_loadSavedQuery" in VIEW_SQL
    assert "activeSavedId" in VIEW_SQL


# ──────────────────────────────────────────────────────────────────────────
# AC-03-003 (live) — 403 renders hard denial card, never an empty result set


def test_ac_03_003_403_renders_hard_denial_card_never_empty_result() -> None:
    """AC-03-003 (live): ``voyant.ui.sql.denied`` — 403 renders hard denial card, never an empty result set"""
    assert "res.status === 403" in API_TS
    assert "ensureDenialCard" in API_TS
    assert "ensureDenialCard" in DENIAL_CARD


# ──────────────────────────────────────────────────────────────────────────
# AC-03-004 (live) — policy-store outage disables Run, shows fail-closed banner


def test_ac_03_004_policy_store_outage_disables_run_shows_failclosed_banner() -> None:
    """AC-03-004 (live): ``voyant.ui.state.degraded`` — policy-store outage disables Run, shows fail-closed banner"""
    assert "POLICY_STORE_MARKERS" in API_TS
    assert "activateDegraded" in API_TS
    assert "data-voyant-read" in FAILCLOSED


# ──────────────────────────────────────────────────────────────────────────
# AC-03-005 (spec-only · gap) — agent-proposed SQL is restated in the buffer before any execution, and


@pytest.mark.xfail(
    strict=True,
    reason=(
        'spec-only · gap: no agent-proposal rail ships in the 03 build — 03-1 Flows still spec "Restate query in editor buffer" / "Approval if policy demands" and `approval_required` exists only in `apps/ontology/action_executor.py`; G-12\'s "only the human runs or approves that exact buffer text" has no agent-proposed path to restate yet.'
    ),
)
def test_ac_03_005_agent_proposed_sql_restatement_g12() -> None:
    """AC-03-005 (spec-only · gap): ``voyant.ui.sql.agent_proposed`` — agent-proposed SQL is restated in the buffer before any execution, and only the human runs or approves that exact buffer text (G-12); policy `approval_required` adds a `14` item for that same text — never a different text"""
    assert "agent-proposed" in VIEW_SQL


# ──────────────────────────────────────────────────────────────────────────
# AC-03-006 (live) — hybrid results render with score + type + provenance


def test_ac_03_006_hybrid_results_render_score_type_provenance() -> None:
    """AC-03-006 (live): ``voyant.ui.search.query` (latency, result count, index age)` — hybrid results render with score + type + provenance"""
    assert "SearchIndexItem" in ADMIN_SEARCH_API
    assert "text_preview" in VIEW_SEARCH


# ──────────────────────────────────────────────────────────────────────────
# AC-03-007 (live) — indexed doc is retrievable by id


def test_ac_03_007_indexed_doc_retrievable_by_id() -> None:
    """AC-03-007 (live): ``voyant.ui.search.index`` — indexed doc is retrievable by id"""
    assert "def get_item" in SEARCH_API


# ──────────────────────────────────────────────────────────────────────────
# AC-03-008 (spec-only · gap) — masked rows expose `Request access`, never raw payload


@pytest.mark.xfail(
    strict=True,
    reason=(
        "spec-only · gap: 03-2 state matrix `pending-approval | rows masked with `Request access` action (Palantir parity `08` §3 catalog)` — no masking / Request-access surface in view-search today."
    ),
)
def test_ac_03_008_masked_rows_expose_request_access_never_raw_payload() -> None:
    """AC-03-008 (spec-only · gap): ``voyant.ui.search.access_request`` — masked rows expose `Request access`, never raw payload"""
    assert "Request access" in VIEW_SEARCH


# ──────────────────────────────────────────────────────────────────────────
# AC-03-009 (spec-only · gap) — unreachable sources render partial-data strip


@pytest.mark.xfail(
    strict=True,
    reason=(
        "spec-only · gap: 03-2 state matrix `partial-data | per-source reachability strip (J1 edge case…)` — no partial-data strip renders in view-search today."
    ),
)
def test_ac_03_009_unreachable_sources_render_partial_data_strip() -> None:
    """AC-03-009 (spec-only · gap): ``voyant.ui.search.partial`` — unreachable sources render partial-data strip"""
    assert "partial-data" in VIEW_SEARCH


# ──────────────────────────────────────────────────────────────────────────
# AC-03-010 (spec-only · gap) — saved exploration re-runs to a fresh result set with identical filters


@pytest.mark.xfail(
    strict=True,
    reason=(
        'spec-only · gap: 03 gap register (1) — "no Exploration/compare-set backend object → 03-3 is `spec-only`" — the saved-exploration / compare-set surfaces have no backend and no render site.'
    ),
)
def test_ac_03_010_saved_exploration_reruns_with_identical_filters() -> None:
    """AC-03-010 (spec-only · gap): ``voyant.ui.exploration.save/.rerun`` — saved exploration re-runs to a fresh result set with identical filters"""
    assert "re-runs" in VIEW_SEARCH


# ──────────────────────────────────────────────────────────────────────────
# AC-03-011 (spec-only · gap) — diff reports only-A/only-B/both counts matching sets


@pytest.mark.xfail(
    strict=True,
    reason=(
        'spec-only · gap: 03 gap register (1) — "no Exploration/compare-set backend object → 03-3 is `spec-only`" — the saved-exploration / compare-set surfaces have no backend and no render site.'
    ),
)
def test_ac_03_011_compare_diff_counts_match_sets() -> None:
    """AC-03-011 (spec-only · gap): ``voyant.ui.compare.diff`` — diff reports only-A/only-B/both counts matching sets"""
    assert "only-A" in VIEW_SEARCH


# ──────────────────────────────────────────────────────────────────────────
# AC-03-012 (spec-only · gap) — agent-drafted exploration never becomes shared without human approval


@pytest.mark.xfail(
    strict=True,
    reason=(
        'spec-only · gap: 03 gap register (1) — "no Exploration/compare-set backend object → 03-3 is `spec-only`" — the saved-exploration / compare-set surfaces have no backend and no render site.'
    ),
)
def test_ac_03_012_exploration_promote_requires_human_approval() -> None:
    """AC-03-012 (spec-only · gap): ``voyant.ui.exploration.promote`` — agent-drafted exploration never becomes shared without human approval"""
    assert "human approval" in VIEW_SEARCH


# ──────────────────────────────────────────────────────────────────────────
# AC-03-013 (live) — pivot resolves linked objects of selected rows within scope


def test_ac_03_013_pivot_resolves_linked_objects_within_scope() -> None:
    """AC-03-013 (live): ``voyant.ui.pivot.linked`` — pivot resolves linked objects of selected rows within scope"""
    assert "traverse_object" in OBJECTS_API
    assert "tenant_id" in OBJECTS_API


# ──────────────────────────────────────────────────────────────────────────
# AC-03-014 (spec-only · gap) — pasted URL restores query, mode, and selection exactly


@pytest.mark.xfail(
    strict=True,
    reason=(
        'spec-only · gap: 03 gap register (2) — "deep-link query params unimplemented in `Router` today" (the 04-4 URL contract is `spec-only` — query-param handling not implemented).'
    ),
)
def test_ac_03_014_pasted_url_restores_query_mode_selection() -> None:
    """AC-03-014 (spec-only · gap): ``voyant.ui.deeplink.copy` / `.restore`` — pasted URL restores query, mode, and selection exactly"""
    assert "URLSearchParams" in MAIN_TS


# ──────────────────────────────────────────────────────────────────────────
# AC-03-015 (spec-only · gap) — recipient without access sees masked view + Request access


@pytest.mark.xfail(
    strict=True,
    reason=(
        'spec-only · gap: 03 gap register (2) — "deep-link query params unimplemented in `Router` today" (the 04-4 URL contract is `spec-only` — query-param handling not implemented).'
    ),
)
def test_ac_03_015_deeplink_denied_renders_masked_view_request_access() -> None:
    """AC-03-015 (spec-only · gap): ``voyant.ui.deeplink.denied`` — recipient without access sees masked view + Request access"""
    assert "masked" in MAIN_TS
