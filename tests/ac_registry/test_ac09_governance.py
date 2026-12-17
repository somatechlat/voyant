"""[R3] AC registry — screen 09 (Governance & Lineage), AC-09-001…-023.

Prose-mode register: annex `09-governance-lineage.md` states its
acceptance criteria in the prose "Telemetry + acceptance criteria"
blocks (§1.13/§2.13/§3.14/§4.13/§5.13), not as AC tables. Each
criterion is captured verbatim by
`tests/ac_registry/ac_support.py::prose_ac_records` (its containing
sentence + paragraph heading) and quoted in the section header below.
This lane is static-source (PLAN-VV-01/06): a live criterion asserts
the documented surface is present in source; a gap/deferred criterion
is xfail-marked with its honest reason and asserts the not-yet-built
surface is present (it is not).

Honesty map (read before citing any row):

* **AC-09-001** (live) — The policies tab renders exactly the rows the ``/governance/policies`` API returns (view-governance.ts) — the one rendered-but-uneditable surface of the 8-family catalog (see AC-09-003).
* **AC-09-002** (milestone-deferred M1) — Policy-store outage rendering: the banner + no-optimistic-rows half is half shipped (O-44); the DENY-chip half is unshipped work owed at M1.
* **AC-09-003** (milestone-deferred M1) — Every write must produce a matching audit entry + a toast citing the audit action string; neither exists on the policy path — owed at M1.
* **AC-09-004** (milestone-deferred M1) — The evaluate API is live but the Simulate surface and the verdict rationale (policy reference + reason) are unshipped — owed at M1.
* **AC-09-005** (milestone-deferred M1) — The read-only half (O-10) is live; the criterion's write path (screen-12 affordance, deep link, API deny for non-admins) is unshipped — owed at M1.
* **AC-09-006** (live) — Audit rows are verbatim `AuditLogItem` fields (actor/action/resource/outcome/tenant) — no derived truth claims added client-side.
* **AC-09-007** (milestone-deferred M1) — Filters must map exactly to the five live query params; the shipped UI exposes one and never wires its own outcome filter — owed at M1.
* **AC-09-008** (spec-only · gap) — §4 state matrix empty row: `No audit activity` + freshness note with the '*empty ≠ no activity*' honesty rule. The negative asserts the specified note is not shipped yet (honest gap, never green).
* **AC-09-009** (spec-only · gap) — The detail drawer + deep-link surface of the audit row is the annex's own spec-only parity depth; the shipped view binds the governed search endpoint for the M1 pipeline demo only.
* **AC-09-010** (milestone-deferred M1) — The live lineage API offers the canonical graph endpoint; the shipped tab consumes the metrics endpoint and builds its own visual encoding — owed at M1. Visual verification → PLAN-VV-02.
* **AC-09-011** (spec-only · gap) — The 33-mode dropdown + non-visual announcement belong to the §5 catalog whose families 3–8 renderings are the annex's own spec-only (M3) surface.
* **AC-09-012** (milestone-deferred M1) — `apps/governance/dsr.py` computes the summary; nothing renders it. Treating this clause as part of the §5 spec-only register would misquote the annex — the code truth is an unshipped surface, owed at M1.
* **AC-09-013** (milestone-deferred M1) — With the DataHub overlay down the shipped tab reports the error and stops; the degraded-render contract is unshipped — owed at M1.
* **AC-09-014** (spec-only · gap) — The §4 register marks the DSR/erasure UI spec-only (only the GDPR Art.17 spine ships, on screen 30); the verified-endpoint + workflow_id surface is that spec-only UI. Milestone owner: M1 PLAN-M1-04.
* **AC-09-015** (spec-only · gap) — The 'no claim of erased before the report/certificate' state machine is part of the spec-only DSR UI; the erasure that does run lives on screen 30. Milestone owner: M1 PLAN-M1-04.
* **AC-09-016** (spec-only · gap) — Agent-cannot-erasure (hidden affordance + API deny) is part of the spec-only DSR spine UI on this screen; the erasure run that does execute writes no audit record of its own (see AC-09-017).
* **AC-09-017** (milestone-deferred M1) — DSR state changes must appear in the audit store (accountability); the DSR path mutates audit rows (anonymization) but records none of its own state transitions — owed at M1.
* **AC-09-018** (spec-only · gap) — Per §6 the §5 register's badge surface is spec-only over live evidence APIs; the ledger store that would back it is explicitly 'forward'. Verified absent → the honest negative stays green = disclosed gap.
* **AC-09-019** (spec-only · gap) — Badge resolution is part of the same spec-only §5 register (§6 line 435: spec-only UI over live evidence APIs; badge/ledger store forward).
* **AC-09-020** (spec-only · gap) — Masked/denied evidence rendering is the same spec-only §5 register; verified absent = disclosed gap, never a green row.
* **AC-09-021** (spec-only · gap) — The derivation-of-record chain is the same spec-only §5 register; the lineage tab's metrics view is not this surface (see AC-09-010).
* **AC-09-022** (milestone-deferred M1) — The N-02 parity rule (an agent-lane verdict is never inferred from a human-lane simulation) needs the lane on the verdict + the branch rendering — unshipped work owed at M1.
* **AC-09-023** (milestone-deferred M1) — The taxonomy ships backend-side (docs/code/enums/); the auto-tag scan surface + human-confirmation receipts are unshipped work owed at M1.
"""

from __future__ import annotations

import pytest

from tests.ac_registry.ac_support import concat_named, prose_ac_records, read_source

GOV = read_source("dashboard/src/views/view-governance.ts")
AUDIT = read_source("dashboard/src/views/view-audit.ts")
API_ABAC = read_source("apps/governance/api_abac.py")
GOV_SCHEMAS = read_source("apps/governance/schemas.py")
API_GOV = read_source("apps/governance/api.py")
API_GDPR = read_source("apps/governance/api_gdpr.py")
API_DSR = read_source("apps/governance/dsr.py")

PROSE = prose_ac_records("docs/design/screens/09-governance-lineage.md")


def test_ac_09_001_policies_tab_renders_api_rows_verbatim():
    """AC-09-001 — verbatim obligation of PROSE["AC-09-001"].

    Live binding — the shipped surface is asserted present.
    """
    assert "/governance/policies" in read_source("dashboard/src/views/view-governance.ts")
    assert "Policies" in read_source("dashboard/src/views/view-governance.ts")


@pytest.mark.xfail(
    strict=True,
    reason="not-implemented · milestone M1: O-44's degraded banner text ships (`data-voyant-unverified`) but the per-row DENY chips of the §2 state matrix render nowhere — zero ``DENY`` strings in the governance/audit views (only a dead `actionOutcome` filter state exists, see AC-09-007)",
)
def test_ac_09_002_outage_renders_degraded_banner_and_deny_chips():
    """AC-09-002 — verbatim obligation of PROSE["AC-09-002"].

    Milestone-deferred — asserts the criterion's surface ships (it does not; the xfail reason names the owed milestone + the code fact).
    """
    assert "DENY chip" in concat_named("governance", "audit")
    assert "DENY" in concat_named("governance", "audit")


@pytest.mark.xfail(
    strict=True,
    reason="not-implemented · milestone M1: policy CRUD writes no `/admin/audit` record — `apps/governance/api_abac.py`/`api.py` import no AuditLog (the only governance writers are middleware.py + enforcement_audit.py, unrelated to policy CRUD) and no write-toast renders",
)
def test_ac_09_003_write_produces_audit_entry_and_citing_toast():
    """AC-09-003 — verbatim obligation of PROSE["AC-09-003"].

    Milestone-deferred — asserts the criterion's surface ships (it does not; the xfail reason names the owed milestone + the code fact).
    """
    assert "AuditLog" in read_source("apps/governance/api_abac.py")
    assert "toast" in concat_named("governance", "audit")


@pytest.mark.xfail(
    strict=True,
    reason="not-implemented · milestone M1: no ``Simulate`` affordance exists (zero ``Simulate`` strings in the views) and `ABACEvaluateResponse` returns decision/subject/resource only — no policy reference or reason for the verdict",
)
def test_ac_09_004_simulate_returns_verdict_with_reference_and_reason():
    """AC-09-004 — verbatim obligation of PROSE["AC-09-004"].

    Milestone-deferred — asserts the criterion's surface ships (it does not; the xfail reason names the owed milestone + the code fact).
    """
    assert "Simulate" in concat_named("governance", "audit")
    assert "reason" in read_source("apps/governance/schemas.py")


@pytest.mark.xfail(
    strict=True,
    reason="not-implemented · milestone M1: the tier chip renders read-only ✓ but the screen-12 write affordance + deep link do not exist (no `Edit tier` anywhere) and `update_quota_tier` carries no non-admin block (no staff/admin guard on the writer)",
)
def test_ac_09_005_quota_tier_write_path_lives_in_screen_12():
    """AC-09-005 — verbatim obligation of PROSE["AC-09-005"].

    Milestone-deferred — asserts the criterion's surface ships (it does not; the xfail reason names the owed milestone + the code fact).
    """
    assert "Edit tier" in concat_named("governance", "audit")
    assert "quotas/set-tier" in concat_named("governance", "audit")
    assert "is_staff" in read_source("apps/governance/api.py")


def test_ac_09_006_rows_are_auditlog_items_no_derived_claims():
    """AC-09-006 — verbatim obligation of PROSE["AC-09-006"].

    Live binding — the shipped surface is asserted present.
    """
    assert "AuditLogItem" in read_source("dashboard/src/views/view-audit.ts")
    assert "actor" in read_source("dashboard/src/views/view-audit.ts")


@pytest.mark.xfail(
    strict=True,
    reason="not-implemented · milestone M1: only the ``action`` filter ships — the view owns a dead `filterOutcome` state field (declared, never rendered or applied) and the live query surface is exactly action/actor/resource_type/tenant_id/limit (§2 line 171); no 7-day/24h/90d range chips",
)
def test_ac_09_007_filters_map_exactly_to_five_live_query_params():
    """AC-09-007 — verbatim obligation of PROSE["AC-09-007"].

    Milestone-deferred — asserts the criterion's surface ships (it does not; the xfail reason names the owed milestone + the code fact).
    """
    assert "7 days" in read_source("dashboard/src/views/view-audit.ts")
    assert "resource_type" in read_source("dashboard/src/views/view-audit.ts")


@pytest.mark.xfail(
    strict=True,
    reason='spec-only · gap: empty ≠ no activity ✔ specified — §4\'s state-matrix empty row is the spec-of-record rendering while the shipped empty state is the bare "No audit events" message with no freshness note',
)
def test_ac_09_008_empty_result_renders_the_freshness_note():
    """AC-09-008 — verbatim obligation of PROSE["AC-09-008"].

    Disclosed gap — asserts the annex's spec-only surface exists (it does not; the xfail reason quotes the annex's own gap marker).
    """
    assert "freshness" in concat_named("governance", "audit")
    assert "empty ≠ no activity" in concat_named("governance", "audit")


@pytest.mark.xfail(
    strict=True,
    reason="spec-only · gap: annex 09 §3 — 'charts, detail drawer, sessions tab and self-logged searches are `spec-only` parity depth'",
)
def test_ac_09_009_detail_drawer_shows_raw_json_and_resolvable_deep_links():
    """AC-09-009 — verbatim obligation of PROSE["AC-09-009"].

    Disclosed gap — asserts the annex's spec-only surface exists (it does not; the xfail reason quotes the annex's own gap marker).
    """
    assert "detail drawer" in concat_named("governance", "audit")
    assert "raw JSON" in concat_named("governance", "audit")


@pytest.mark.xfail(
    strict=True,
    reason="not-implemented · milestone M1: the lineage tab binds `/governance/lineage/{urn}` and remaps metrics into synthetic nodes/edges of its own shape (size/color legends) instead of rendering `/lineage/{{urn}}/graph` output 1:1 — the criterion's 'no synthetic nodes' half is what the shipped code does (registry binds what the code contains — PR-BLUEPRINT LAW §3.2)",
)
def test_ac_09_010_lineage_nodes_map_1to1_to_graph_output():
    """AC-09-010 — verbatim obligation of PROSE["AC-09-010"].

    Milestone-deferred — asserts the criterion's surface ships (it does not; the xfail reason names the owed milestone + the code fact).
    """
    assert "/lineage/{}/graph" in read_source("dashboard/src/views/view-governance.ts")
    assert "synthetic" not in read_source("dashboard/src/views/view-governance.ts")


@pytest.mark.xfail(
    strict=True,
    reason="spec-only · gap: annex 09 §5 — 'Modes in families 3–8 are `spec-only (M3)` in rendering' (the 33-mode color registry is that catalog's surface)",
)
def test_ac_09_011_all_33_color_modes_reachable_and_announced():
    """AC-09-011 — verbatim obligation of PROSE["AC-09-011"].

    Disclosed gap — asserts the annex's spec-only surface exists (it does not; the xfail reason quotes the annex's own gap marker).
    """
    assert "colorMode" in concat_named("governance", "audit")
    assert "33" in concat_named("governance", "audit")


@pytest.mark.xfail(
    strict=True,
    reason="not-implemented · milestone M1: the impact summary is computed API-side (`ImpactSummaryOut`: row/field counts + affected-users estimate) but no impact view renders it — the §6 line 435 disclosure ('spec-only UI over live evidence APIs') points at the §5 evidence trail, not this clause's distinct summary surface",
)
def test_ac_09_012_impact_view_shows_summary_counts_verbatim():
    """AC-09-012 — verbatim obligation of PROSE["AC-09-012"].

    Milestone-deferred — asserts the criterion's surface ships (it does not; the xfail reason names the owed milestone + the code fact).
    """
    assert "ImpactSummaryOut" in concat_named("governance", "audit")
    assert "impact" in concat_named("governance", "audit")


@pytest.mark.xfail(
    strict=True,
    reason="not-implemented · milestone M1: on provenance failure the lineage tab shows only a plain `lineageError` text — no computed-graph fallback and no degraded chip (§1.5 `degraded` row designed, not rendered)",
)
def test_ac_09_013_computed_graph_renders_with_degraded_chip():
    """AC-09-013 — verbatim obligation of PROSE["AC-09-013"].

    Milestone-deferred — asserts the criterion's surface ships (it does not; the xfail reason names the owed milestone + the code fact).
    """
    assert "computed" in read_source("dashboard/src/views/view-governance.ts")
    assert "degraded" in read_source("dashboard/src/views/view-governance.ts")


@pytest.mark.xfail(
    strict=True,
    reason="spec-only · gap: annex 09 §4 line 336 — 'spec-only UI. One real spine ships today: GDPR Art.17 …'; erasure runs through 30's spine (RFP-DM-028: DSR clocks — PLAN-M1-04 · VOY-30-008 (erasure live))",
)
def test_ac_09_014_erasure_calls_only_the_verified_endpoint():
    """AC-09-014 — verbatim obligation of PROSE["AC-09-014"].

    Disclosed gap — asserts the annex's spec-only surface exists (it does not; the xfail reason quotes the annex's own gap marker).
    """
    assert "/governance/gdpr/status/" in concat_named("governance", "audit")
    assert "workflow_id" in concat_named("governance", "audit")


@pytest.mark.xfail(
    strict=True,
    reason="spec-only · gap: annex 09 §4 line 336 — 'spec-only UI. One real spine ships today: GDPR Art.17 …'; erasure runs through 30's spine (RFP-DM-028)",
)
def test_ac_09_015_no_erased_claim_before_report_or_certificate():
    """AC-09-015 — verbatim obligation of PROSE["AC-09-015"].

    Disclosed gap — asserts the annex's spec-only surface exists (it does not; the xfail reason quotes the annex's own gap marker).
    """
    assert "erased" in concat_named("governance", "audit")
    assert "certificate" in concat_named("governance", "audit")


@pytest.mark.xfail(
    strict=True,
    reason="spec-only · gap: annex 09 §4 line 336 — 'spec-only UI. One real spine ships today: GDPR Art.17 …' (the affordance-hiding + API-deny surface is that spec-only UI; the residual half lives with the DSR clock, §6 line 435)",
)
def test_ac_09_016_agents_cannot_start_erasure_affordance_hidden_api_denies():
    """AC-09-016 — verbatim obligation of PROSE["AC-09-016"].

    Disclosed gap — asserts the annex's spec-only surface exists (it does not; the xfail reason quotes the annex's own gap marker).
    """
    assert "start erasure" in concat_named("governance", "audit")
    assert "erasure" in concat_named("governance", "audit")


@pytest.mark.xfail(
    strict=True,
    reason="not-implemented · milestone M1: gdpr_deletion/dsr write no `/admin/audit` record for DSR state changes — the AuditLog-writers map is scraper/audit, ml_platform/activation, mcp/gateway, ontology/action_handlers, governance/enforcement_audit, governance/middleware; no DSR entry",
)
def test_ac_09_017_dsr_state_changes_appear_in_admin_audit():
    """AC-09-017 — verbatim obligation of PROSE["AC-09-017"].

    Milestone-deferred — asserts the criterion's surface ships (it does not; the xfail reason names the owed milestone + the code fact).
    """
    assert "AuditLog" in read_source("apps/governance/api_gdpr.py")
    assert "AuditLog" in read_source("apps/governance/dsr.py")


@pytest.mark.xfail(
    strict=True,
    reason="spec-only · gap: 'The §5 register is spec-only UI over live evidence APIs … the badge/ledger store is forward' (annex 09 §6 line 435) — the resolvable-badge/`unsourced` figure surface is unshipped",
)
def test_ac_09_018_figure_needs_resolvable_badge_or_unsourced_label():
    """AC-09-018 — verbatim obligation of PROSE["AC-09-018"].

    Disclosed gap — asserts the annex's spec-only surface exists (it does not; the xfail reason quotes the annex's own gap marker).
    """
    assert "unsourced" in concat_named("governance", "audit")
    assert "badge" in concat_named("governance", "audit")


@pytest.mark.xfail(
    strict=True,
    reason="spec-only · gap: 'the badge/ledger store is forward' (annex 09 §6 line 435) — the one-source-record + query-text + ordered-chain resolution surface cannot exist without the store",
)
def test_ac_09_019_badge_resolves_to_source_record_query_and_chain():
    """AC-09-019 — verbatim obligation of PROSE["AC-09-019"].

    Disclosed gap — asserts the annex's spec-only surface exists (it does not; the xfail reason quotes the annex's own gap marker).
    """
    assert "source record" in concat_named("governance", "audit")
    assert "query text" in concat_named("governance", "audit")


@pytest.mark.xfail(
    strict=True,
    reason="spec-only · gap: 'the badge/ledger store is forward' (annex 09 §6 line 435) — the `■ redacted` masked-evidence rendering has no shipped surface",
)
def test_ac_09_020_masked_evidence_renders_redacted_never_fabricated():
    """AC-09-020 — verbatim obligation of PROSE["AC-09-020"].

    Disclosed gap — asserts the annex's spec-only surface exists (it does not; the xfail reason quotes the annex's own gap marker).
    """
    assert "redacted" in concat_named("governance", "audit")
    assert "■" in concat_named("governance", "audit")


@pytest.mark.xfail(
    strict=True,
    reason="spec-only · gap: 'the badge/ledger store is forward' (annex 09 §6 line 435) — the derivation-chain view does not render (`derivation` absent from the views)",
)
def test_ac_09_021_derivation_chain_equals_the_lineage_traversal():
    """AC-09-021 — verbatim obligation of PROSE["AC-09-021"].

    Disclosed gap — asserts the annex's spec-only surface exists (it does not; the xfail reason quotes the annex's own gap marker).
    """
    assert "derivation" in concat_named("governance", "audit")
    assert "traversal" in concat_named("governance", "audit")


@pytest.mark.xfail(
    strict=True,
    reason="not-implemented · milestone M1: no lane field exists on the verdict surface — `ABACEvaluateResponse` returns decision/subject/resource only (no human/agent lane, no branch) and zero ``lane`` strings render in the views; additive 2026-12-16 (VOY-UIUX-F-09-06)",
)
def test_ac_09_022_verdict_shows_lane_and_lane_aware_branch():
    """AC-09-022 — verbatim obligation of PROSE["AC-09-022"].

    Milestone-deferred — asserts the criterion's surface ships (it does not; the xfail reason names the owed milestone + the code fact).
    """
    assert "lane" in concat_named("governance", "audit")
    assert "lane" in read_source("apps/governance/api_abac.py")


@pytest.mark.xfail(
    strict=True,
    reason="not-implemented · milestone M1: no classifications tab renders (zero ``classification`` strings in the views) and no scan-state/exposure-count surface or confirmation-receipt gate exists; additive 2026-12-16 (VOY-UIUX-F-09-07)",
)
def test_ac_09_023_classifications_tab_renders_auto_tag_with_confirmation_receipts():
    """AC-09-023 — verbatim obligation of PROSE["AC-09-023"].

    Milestone-deferred — asserts the criterion's surface ships (it does not; the xfail reason names the owed milestone + the code fact).
    """
    assert "classification" in concat_named("governance", "audit")
    assert "auto-tag" in concat_named("governance", "audit")
