"""[R2] data-sharing-marketplace — annex `21-data-sharing-marketplace.md` AC register bindings (round-2 binding batch, 2026-12-16).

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
    concat_named,
)

ANNEX = dict(annex_ac_records("docs/design/screens/21-data-sharing-marketplace.md"))


@pytest.mark.xfail(
    strict=True,
    reason="not-implemented · milestone M7 · PKG-X: no share/clean-room/marketplace-catalog router exists in the mounted inventory (21 §10, verified 2026-12-16) — the share cards render nowhere",
)
def test_ac_21_001_share_cards_render_consumer_objects_masking():
    """AC-21-001 — verbatim obligation of ANNEX["AC-21-001"].

    Share cards render consumer, objects, masking (`customer_id` → hash, `email` → drop), row filter (`region = Sierra`), expiry and status `DRAFT`/`LIVE`/`REVOKED` — exactly as recorded, no inferred fields shown as fact.

    Milestone-deferred — asserts the criterion surface ships (it does not; the xfail reason names the owed milestone + the code fact).
    """
    assert "region = Sierra" in concat_named("marketplace", "share", "clean-room", "interop"), (
        "AC-21-001: the criterion surface must render 'region = Sierra' — it does not"
    )


@pytest.mark.xfail(
    strict=True,
    reason="not-implemented · milestone M7 · PKG-X: no share/clean-room/marketplace-catalog router exists in the mounted inventory (21 §10, verified 2026-12-16) — the policy-trace inspector renders nowhere",
)
def test_ac_21_002_the_inspector_policy_trace_shows_pii_finance():
    """AC-21-002 — verbatim obligation of ANNEX["AC-21-002"].

    The inspector policy trace shows `pii.finance → masked` and `jurisdiction(EC) ∧ export → no cross-border` with per-rule `PASS`/`FAIL` and the verifying component; a `FAIL` verdict blocks publish.

    Milestone-deferred — asserts the criterion surface ships (it does not; the xfail reason names the owed milestone + the code fact).
    """
    assert "pii.finance" in concat_named("marketplace", "share", "clean-room", "interop"), (
        "AC-21-002: the criterion surface must render 'pii.finance' — it does not"
    )


@pytest.mark.xfail(
    strict=True,
    reason="not-implemented · milestone M7 · PKG-X: no share/clean-room/marketplace-catalog router exists in the mounted inventory (21 §10, verified 2026-12-16) — the clean-room aggregate-only outputs render nowhere",
)
def test_ac_21_003_clean_room_outputs_render_aggregate_only_res():
    """AC-21-003 — verbatim obligation of ANNEX["AC-21-003"].

    Clean-room outputs render aggregate-only results with `k-anonymity ≥ 50` stated; no principal (including Admin and agents) can view raw participant rows on this screen.

    Milestone-deferred — asserts the criterion surface ships (it does not; the xfail reason names the owed milestone + the code fact).
    """
    assert "k-anonymity" in concat_named("marketplace", "share", "clean-room", "interop"), (
        "AC-21-003: the criterion surface must render 'k-anonymity' — it does not"
    )


@pytest.mark.xfail(
    strict=True,
    reason="not-implemented · milestone M7 · PKG-X: no share/clean-room/marketplace-catalog router exists in the mounted inventory (21 §10, verified 2026-12-16) — the marketplace `Install` card wiring is unproven",
)
def test_ac_21_004_install_opens_the_07_grant_request_flow():
    """AC-21-004 — verbatim obligation of ANNEX["AC-21-004"].

    `Install` opens the 07 grant-request flow and creates an approval item; the capsule receives **no** permission until a human approves (REJECT-SELF enforced).

    Milestone-deferred — asserts the criterion surface ships (it does not; the xfail reason names the owed milestone + the code fact).
    """
    assert "Install" in concat_named("marketplace", "share", "clean-room", "interop"), (
        "AC-21-004: the criterion surface must render 'Install' — it does not"
    )


@pytest.mark.xfail(
    strict=True,
    reason="not-implemented · milestone M7 · PKG-X: no share/clean-room/marketplace-catalog router exists in the mounted inventory (21 §10, verified 2026-12-16) — the `Usage`/`Audit` surfaces render nowhere",
)
def test_ac_21_005_every_consumer_read_appears_in_usage_audit():
    """AC-21-005 — verbatim obligation of ANNEX["AC-21-005"].

    Every consumer read appears in `Usage`/`Audit` with actor, object and timestamp; a missing audit feed renders `unknown`, never an empty "no reads".

    Milestone-deferred — asserts the criterion surface ships (it does not; the xfail reason names the owed milestone + the code fact).
    """
    assert "Usage" in concat_named("marketplace", "share", "clean-room", "interop"), (
        "AC-21-005: the criterion surface must render 'Usage' — it does not"
    )


@pytest.mark.xfail(
    strict=True,
    reason="not-implemented · milestone M7 · PKG-X: no share/clean-room/marketplace-catalog router exists in the mounted inventory (21 §10, verified 2026-12-16) — the `Revoke`/`Publish capsule`/credential-issuance human-only law renders nowhere",
)
def test_ac_21_006_revoke_publish_capsule_and_consumer_credenti():
    """AC-21-006 — verbatim obligation of ANNEX["AC-21-006"].

    `Revoke`, `Publish capsule` and consumer credential issuance are human-only: hidden/disabled for agents with a service-side DENY + denial receipt.

    Milestone-deferred — asserts the criterion surface ships (it does not; the xfail reason names the owed milestone + the code fact).
    """
    assert "Publish capsule" in concat_named("marketplace", "share", "clean-room", "interop"), (
        "AC-21-006: the criterion surface must render 'Publish capsule' — it does not"
    )


@pytest.mark.xfail(
    strict=True,
    reason="not-implemented · milestone M7 · PKG-X: no share/clean-room/marketplace-catalog router exists in the mounted inventory (21 §10, verified 2026-12-16) — the draft-time masking/expiry rejection renders nowhere",
)
def test_ac_21_007_an_agent_draft_without_masking_rules_or():
    """AC-21-007 — verbatim obligation of ANNEX["AC-21-007"].

    An agent draft without masking rules or without a future expiry is rejected at draft time with a stated reason; nothing is persisted.

    Milestone-deferred — asserts the criterion surface ships (it does not; the xfail reason names the owed milestone + the code fact).
    """
    assert "masking rules" in concat_named("marketplace", "share", "clean-room", "interop"), (
        "AC-21-007: the criterion surface must render 'masking rules' — it does not"
    )


@pytest.mark.xfail(
    strict=True,
    reason="spec-only · gap: the cell marks the surface `spec-only · gap` (21 §10 — Every binding below is `spec-only · gap` unless a verified anchor is named; No share, clean-room or marketplace-catalog router exists in the mounted inventory today)",
)
def test_ac_21_008_every_share_clean_room_marketplace_binding_r():
    """AC-21-008 — verbatim obligation of ANNEX["AC-21-008"].

    Every share/clean-room/marketplace binding renders `spec-only · gap`; no UI affordance implies a live share API (subtitle keeps "instalar = solicitud").

    Disclosed gap — asserts the annex spec-only surface exists (it does not; the xfail reason quotes the annex own gap marker).
    """
    assert "spec-only · gap" in concat_named("marketplace", "share", "clean-room", "interop"), (
        "AC-21-008: the criterion surface must render 'spec-only · gap' — it does not"
    )


@pytest.mark.xfail(
    strict=True,
    reason="not-implemented · milestone M7 · PKG-X: no share/clean-room/marketplace-catalog router exists in the mounted inventory (21 §10, verified 2026-12-16) — the DRAFT→LIVE→REVOKED transition affordances render nowhere",
)
def test_ac_21_009_draft_live_live_revoked_and_draft_deletion():
    """AC-21-009 — verbatim obligation of ANNEX["AC-21-009"].

    `DRAFT → LIVE`, `LIVE → REVOKED` and draft deletion each write a receipt (actor, lane, before/after, policy verdicts) to the ledger; undo is a new inverse receipt (forward-only).

    Milestone-deferred — asserts the criterion surface ships (it does not; the xfail reason names the owed milestone + the code fact).
    """
    assert "DRAFT" in concat_named("marketplace", "share", "clean-room", "interop"), (
        "AC-21-009: the criterion surface must render 'DRAFT' — it does not"
    )


@pytest.mark.xfail(
    strict=True,
    reason="not-implemented · milestone M7 · PKG-X: no share/clean-room/marketplace-catalog router exists in the mounted inventory (21 §10, verified 2026-12-16) — the `unknown`-when-feed-missing KPI law renders nowhere",
)
def test_ac_21_010_kpis_render_unknown_never_0_never_ok():
    """AC-21-010 — verbatim obligation of ANNEX["AC-21-010"].

    KPIs render `unknown` (never `0`, never `OK`) when their feed is missing or fails; `breaches 90d` follows the same rule.

    Milestone-deferred — asserts the criterion surface ships (it does not; the xfail reason names the owed milestone + the code fact).
    """
    assert "breaches 90d" in concat_named("marketplace", "share", "clean-room", "interop"), (
        "AC-21-010: the criterion surface must render 'breaches 90d' — it does not"
    )


@pytest.mark.xfail(
    strict=True,
    reason="not-implemented · milestone M7 · PKG-X: no share/clean-room/marketplace-catalog router exists in the mounted inventory (21 §10, verified 2026-12-16) — the share-publish/revoke/install REJECT-SELF approvals render nowhere (the REJECT-SELF machinery itself is proven under AC-14-003/AC-07-003)",
)
def test_ac_21_011_reject_self_is_enforced_twice_on_share():
    """AC-21-011 — verbatim obligation of ANNEX["AC-21-011"].

    REJECT-SELF is enforced twice on share publish/revoke/install approvals: the affordance is hidden for the requesting principal and the service refuses fail-closed with a denial receipt (parity `17 AC-17-002/003`).

    Milestone-deferred — asserts the criterion surface ships (it does not; the xfail reason names the owed milestone + the code fact).
    """
    assert "REJECT-SELF" in concat_named("marketplace", "share", "clean-room", "interop"), (
        "AC-21-011: the criterion surface must render 'REJECT-SELF' — it does not"
    )


@pytest.mark.xfail(
    strict=True,
    reason="not-implemented · milestone M7 · PKG-X: no share/clean-room/marketplace-catalog router exists in the mounted inventory (21 §10, verified 2026-12-16) — the nine-state matrix renders nowhere",
)
def test_ac_21_012_all_nine_states_6_render_per_spec():
    """AC-21-012 — verbatim obligation of ANNEX["AC-21-012"].

    All nine states (§6) render per spec; `unknown`, `stale`, `empty` and `complete` are visually and textually distinct; no share transition renders optimistically.

    Milestone-deferred — asserts the criterion surface ships (it does not; the xfail reason names the owed milestone + the code fact).
    """
    assert "stale" in concat_named("marketplace", "share", "clean-room", "interop"), (
        "AC-21-012: the criterion surface must render 'stale' — it does not"
    )


@pytest.mark.xfail(
    strict=True,
    reason="not-implemented · milestone M7 · PKG-X: no share/clean-room/marketplace-catalog router exists in the mounted inventory (21 §10, verified 2026-12-16) — the interop panel renders nowhere",
)
def test_ac_21_901_the_interop_panel_renders_decision_connect_s():
    """AC-21-901 — verbatim obligation of ANNEX["AC-21-901"].

    The interop panel renders decision, connect string and usage audit exactly as recorded; an export without a recorded decision is disabled fail-closed; every export writes an `interop-export` receipt and the recipient's reads land in the usage audit.

    Milestone-deferred — asserts the criterion surface ships (it does not; the xfail reason names the owed milestone + the code fact).
    """
    assert "interop-export" in concat_named("marketplace", "share", "clean-room", "interop"), (
        "AC-21-901: the criterion surface must render 'interop-export' — it does not"
    )


@pytest.mark.xfail(
    strict=True,
    reason="spec-only · gap: the cell marks the surface `spec-only · gap` (21 §10 — Every binding below is `spec-only · gap` unless a verified anchor is named; No share, clean-room or marketplace-catalog router exists in the mounted inventory today)",
)
def test_ac_21_902_the_open_protocol_decision_gate_is_human():
    """AC-21-902 — verbatim obligation of ANNEX["AC-21-902"].

    The open-protocol decision gate is human-only (agent affordance hidden + service DENY + denial receipt) and the interop engine renders `spec-only · gap` everywhere — no affordance implies live open-protocol delivery.

    Disclosed gap — asserts the annex spec-only surface exists (it does not; the xfail reason quotes the annex own gap marker).
    """
    assert "spec-only · gap" in concat_named("marketplace", "share", "clean-room", "interop"), (
        "AC-21-902: the criterion surface must render 'spec-only · gap' — it does not"
    )


@pytest.mark.xfail(
    strict=True,
    reason="not-implemented · milestone M7 · PKG-X: no share/clean-room/marketplace-catalog router exists in the mounted inventory (21 §10, verified 2026-12-16) — the Partner Connect provisioning surface renders nowhere",
)
def test_ac_21_903_partner_connect_provisioning_is_human_only_t():
    """AC-21-903 — verbatim obligation of ANNEX["AC-21-903"].

    Partner Connect provisioning is human-only: the agent prepares the integration but cannot provision tokens/connections (REJECT-SELF enforced twice); each provisioned resource writes a receipt and undo is a new inverse receipt.

    Milestone-deferred — asserts the criterion surface ships (it does not; the xfail reason names the owed milestone + the code fact).
    """
    assert "Partner Connect" in concat_named("marketplace", "share", "clean-room", "interop"), (
        "AC-21-903: the criterion surface must render 'Partner Connect' — it does not"
    )


@pytest.mark.xfail(
    strict=True,
    reason="spec-only · gap: the cell marks the surface `spec-only · gap` (21 §10 — Every binding below is `spec-only · gap` unless a verified anchor is named; No share, clean-room or marketplace-catalog router exists in the mounted inventory today)",
)
def test_ac_06f_001_every_marketplace_surface_renders_its_honest():
    """AC-06F-001 — verbatim obligation of ANNEX["AC-06F-001"].

    Every marketplace surface renders its honest status (`spec-only · gap` where the marketplace glue is missing); the empty state is editorial + `Publish` CTA — never placeholder apps (N-02).

    Disclosed gap — asserts the annex spec-only surface exists (it does not; the xfail reason quotes the annex own gap marker).
    """
    assert "spec-only · gap" in concat_named("marketplace", "share", "clean-room", "interop"), (
        "AC-06F-001: the criterion surface must render 'spec-only · gap' — it does not"
    )


@pytest.mark.xfail(
    strict=True,
    reason="not-implemented · milestone M7 · PKG-X: no share/clean-room/marketplace-catalog router exists in the mounted inventory (21 §10, verified 2026-12-16) — the `pending publish` draft lane renders nowhere",
)
def test_ac_06f_003_an_agent_drafted_package_lands_as_pending():
    """AC-06F-003 — verbatim obligation of ANNEX["AC-06F-003"].

    An agent-drafted package lands as `pending publish`; only a human `Publish` creates a version, and the draft's provenance lane + receipt are visible on the version.

    Milestone-deferred — asserts the criterion surface ships (it does not; the xfail reason names the owed milestone + the code fact).
    """
    assert "pending publish" in concat_named("marketplace", "share", "clean-room", "interop"), (
        "AC-06F-003: the criterion surface must render 'pending publish' — it does not"
    )


@pytest.mark.xfail(
    strict=True,
    reason="not-implemented · milestone M7 · PKG-X: the REST panel + the `/v1/scrape/start|status|result` curl legs ship nowhere as routes (`scrape/start` exists only in a scheduler docstring — `apps/scraper/scheduler/runner.py` — and `scrape/result` nowhere; verified 2026-12-16); the JWT↔tenant 403-card demo is the shared hard-denial contract (AC-00-002)",
)
def test_ac_06f_005_the_rest_panel_s_curl_works_against():
    r"""AC-06F-005 — verbatim obligation of ANNEX["AC-06F-005"].

    The REST panel's `curl` works against `/v1/scrape/start\|status\|result` with Bearer auth + `X-Tenant-ID`; docs/UI show token **names** only, and a JWT↔tenant mismatch demonstrates the 403 card.

    Milestone-deferred — asserts the criterion surface ships (it does not; the xfail reason names the owed milestone + the code fact).
    """
    assert "/scrape/result" in concat_apps(), (
        "AC-06F-005: the criterion surface must render '/scrape/result' — it does not"
    )


@pytest.mark.xfail(
    strict=True,
    reason="spec-only · gap: the cell marks the surface `spec-only · gap` (21 §10 — Every binding below is `spec-only · gap` unless a verified anchor is named; No share, clean-room or marketplace-catalog router exists in the mounted inventory today)",
)
def test_ac_06f_006_the_export_form_offers_json_csv_excel():
    """AC-06F-006 — verbatim obligation of ANNEX["AC-06F-006"].

    The export form offers JSON · CSV · Excel · XML · JSONL · Parquet (model-declared enum) and labels scheduled/auto delivery `spec-only · gap`; a failed export shows `failed` + inline error + `Retry` writing a new receipt — never a false "delivered" claim.

    Disclosed gap — asserts the annex spec-only surface exists (it does not; the xfail reason quotes the annex own gap marker).
    """
    assert "Parquet" in concat_named("marketplace", "share", "clean-room", "interop"), (
        "AC-06F-006: the criterion surface must render 'Parquet' — it does not"
    )


@pytest.mark.xfail(
    strict=True,
    reason="not-implemented · milestone M7 · PKG-X: no share/clean-room/marketplace-catalog router exists in the mounted inventory (21 §10, verified 2026-12-16) — the lineage-edge + receipt links and the `not recorded` chip render nowhere",
)
def test_ac_06f_007_every_app_and_export_row_links_its():
    """AC-06F-007 — verbatim obligation of ANNEX["AC-06F-007"].

    Every app and export row links its lineage edges + receipts ("like any ingestion"); a missing edge renders an explicit "not recorded" chip, never silence.

    Milestone-deferred — asserts the criterion surface ships (it does not; the xfail reason names the owed milestone + the code fact).
    """
    assert "not recorded" in concat_named("marketplace", "share", "clean-room", "interop"), (
        "AC-06F-007: the criterion surface must render 'not recorded' — it does not"
    )


@pytest.mark.xfail(
    strict=True,
    reason="not-implemented · milestone M7 · PKG-X: no share/clean-room/marketplace-catalog router exists in the mounted inventory (21 §10, verified 2026-12-16) — the `Install` → `grant pending` → `execute:tool:<name>` flow renders nowhere",
)
def test_ac_06f_002_clicking_install_creates_a_grant_request_ren():
    """AC-06F-002 — verbatim obligation of ANNEX["AC-06F-002"].

    Clicking `Install` creates a grant request rendered `grant pending`; the app cannot act until a human approves the requested `execute:tool:<name>` grants; an agent principal cannot approve its own request (AC-AG-003).

    Milestone-deferred — asserts the criterion surface ships (it does not; the xfail reason names the owed milestone + the code fact).
    """
    assert "execute:tool:" in concat_named("marketplace", "share", "clean-room", "interop"), (
        "AC-06F-002: the criterion surface must render 'execute:tool:' — it does not"
    )


@pytest.mark.xfail(
    strict=True,
    reason="not-implemented · milestone M7 · PKG-X: no share/clean-room/marketplace-catalog router exists in the mounted inventory (21 §10, verified 2026-12-16) — the fail-closed banner + install/grant/MCP-call denies render nowhere on marketplace surfaces (the O-44 banner law itself is proven under AC-00-003)",
)
def test_ac_06f_008_policy_store_outage_renders_the_fail_closed():
    """AC-06F-008 — verbatim obligation of ANNEX["AC-06F-008"].

    Policy-store outage renders the fail-closed banner and denies installs, grants and MCP calls; no optimistic grant/tool rows (`09 AC-AG-005`).

    Milestone-deferred — asserts the criterion surface ships (it does not; the xfail reason names the owed milestone + the code fact).
    """
    assert "data-voyant-unverified" in concat_named(
        "marketplace", "share", "clean-room", "interop"
    ), "AC-06F-008: the criterion surface must render 'data-voyant-unverified' — it does not"


@pytest.mark.xfail(
    strict=True,
    reason="not-implemented · milestone M7 · PKG-X: no share/clean-room/marketplace-catalog router exists in the mounted inventory (21 §10, verified 2026-12-16) — the typed confirmation + cascade preview + `receipts are retained` render nowhere",
)
def test_ac_06f_010_uninstall_revoke_shows_typed_confirmation_ca():
    """AC-06F-010 — verbatim obligation of ANNEX["AC-06F-010"].

    Uninstall/revoke shows typed confirmation + cascade preview (grants, activities) and states "receipts are retained"; revoked grants cut agent access with a receipt (`07 AC-07-009`).

    Milestone-deferred — asserts the criterion surface ships (it does not; the xfail reason names the owed milestone + the code fact).
    """
    assert "receipts are retained" in concat_named(
        "marketplace", "share", "clean-room", "interop"
    ), "AC-06F-010: the criterion surface must render 'receipts are retained' — it does not"
