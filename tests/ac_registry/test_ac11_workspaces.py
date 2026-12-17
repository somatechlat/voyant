"""[R3] AC registry — screen 11 (Workspaces & Dashboards), AC-11-001…-013 + AC-11-901…-907.

Prose-mode register: annex `11-workspaces-dashboards.md` states its
acceptance criteria in the prose "Telemetry + AC" blocks (§1.13/§2.13/
§3.14) and the §4.1/§4.2 additive blocks, not as AC tables. Each
criterion is captured verbatim by
`tests/ac_registry/ac_support.py::prose_ac_records` (its containing
sentence + paragraph heading) and quoted in the section header below.
This lane is static-source (PLAN-VV-01/06): a live criterion asserts
the documented surface is present in source; a gap/deferred criterion
is xfail-marked with its honest reason and asserts the not-yet-built
surface is present (it is not).

Honesty map (read before citing any row):

* **AC-11-001** (milestone-deferred M7) — Rows must render exactly what the API returned — a failed fetch must render an unavailable marker, never a client-invented empty state. §1.5 `partial-data` row is designed; the honest-degradation surface is unshipped — owed at M7.
* **AC-11-002** (milestone-deferred M7) — Role-based affordances must match §1.7 and be enforced server-side. The authoritative checks are real; the rendered matrix is not the §1.7 matrix — owed at M7.
* **AC-11-003** (milestone-deferred M7) — A degraded workspace store must show `◆ unknown`, never zeros; the shipped code keeps the last payload with no marker and skips errored widgets silently — owed at M7.
* **AC-11-004** (milestone-deferred M7) — Agent-originated writes must require approval and appear in the audit store; neither gate exists on the workspace/dashboard path — owed at M7 (governed-actions work).
* **AC-11-005** (milestone-deferred M7) — Every widget must bind to a real `/dashboards` widget record and the editor must never invent server state — the shipped drag/drop/resize persists to no record (registry binds what the code contains — PR-BLUEPRINT LAW §3.2). Owed at M7.
* **AC-11-006** (milestone-deferred M7) — Publish/archive transitions must call only `PUT /dashboards/{id}`; the lifecycle exists backend-side but the transition UI is unshipped — owed at M7.
* **AC-11-007** (milestone-deferred M7) — Export attempts against the missing route must surface an honest 'export unavailable' error, not a fake-adjacent retry promise the route cannot keep — owed at M7.
* **AC-11-008** (milestone-deferred M7) — Auto-refresh must degrade to polling with a stated interval when the socket is absent — neither the socket route nor the fallback ships — owed at M7.
* **AC-11-009** (spec-only · gap) — The §2.9 gap register (gap 3: UI palette (5 types) vs 13 backend types — disclosed mismatch; full-type editing spec-only) is the annex's own disclosure; the Workshop-parity library is M3 surface.
* **AC-11-010** (spec-only · gap) — Each widget's config surface must match its §3.2 row with no undocumented fields; the typed surface is the annex's own full-type-editing gap — the shipped form is a JSON textarea (+ free-text endpoint/format fields).
* **AC-11-011** (spec-only · gap) — The write-routing contract is the annex's own spec-only row; AC-11-004 records the same surface's milestone-deferred half (no gate at all on the shipped path) — this row is the spec contract, 004 the code shortfall.
* **AC-11-012** (spec-only · gap) — Figure widgets must render the F-09-05 provenance states — never fake data; the badge surface is screen-09's spec-only register (bound there at AC-09-018…021), so this screen's row carries the same disclosed gap.
* **AC-11-013** (milestone-deferred M7) — Keyboard-only insertion + configuration must reach the same result as drag-drop; only the navigation half ships — owed at M7.
* **AC-11-901** (spec-only · gap) — Additive 2026-12-16 (§4.1 Widget alerts + notebook→dashboard binding). This block is the spec of record; its backend does not exist — disclosed gap, never green.
* **AC-11-902** (spec-only · gap) — Additive 2026-12-16 (§4.1). The dual-drive enable rule is spec-of-record against the disclosed widget-alert gap (the generic T-05 gate is AC-14-003; the dashboard publish twin is AC-11-904).
* **AC-11-903** (spec-only · gap) — Additive 2026-12-16 (§4.1). The binding engine is an explicitly disclosed gap; a missing binding feed's `unknown` rendering is that surface's honesty rule.
* **AC-11-904** (milestone-deferred M7) — Additive 2026-12-16 (§4.2, paired criterion). The REJECT-SELF publish gate enforced twice (hidden affordance + fail-closed refusal + denial receipt) is spec-of-record in §4.2 and unshipped on the dashboard write path — owed at M7 with the governed-actions work.
* **AC-11-905** (spec-only · gap) — Additive 2026-12-16 (§4.2, paired criterion). The criterion embeds its own gap marker; the dual-drive draft rule (both lanes may draft, enabling is human-only/REJECT-SELF — the ALT sentence) is spec-of-record against a widget enum that does not ship.
* **AC-11-906** (milestone-deferred M7) — Additive 2026-12-16 (§4.2, paired criterion). All widgets of a board must read through ONE shared result cache with a stated freshness — unshipped work owed at M7.
* **AC-11-907** (milestone-deferred M7) — Additive 2026-12-16 (§4.2, paired criterion). The Grant-on-Save dialog (principal · role · scope receipts at save, deep-linked to 15) is spec-of-record; the ALT sentence's rule ('An agent may propose a share, never apply it (REJECT-SELF)') gates an unshipped path — owed at M7.
"""

from __future__ import annotations

import pytest

from tests.ac_registry.ac_support import concat_named, prose_ac_records, read_source

WORK = read_source("dashboard/src/views/view-workspaces.ts")
DASH = read_source("dashboard/src/views/view-dashboards.ts")
DASH_BASE = read_source("dashboard/src/views/view-dashboards-base.ts")
DASH_TYPES = read_source("dashboard/src/views/view-dashboards-types.ts")
WS_API = read_source("apps/workspaces/api.py")
DB_API = read_source("apps/dashboard_builder/api.py")

PROSE = prose_ac_records("docs/design/screens/11-workspaces-dashboards.md")


@pytest.mark.xfail(
    strict=True,
    reason="not-implemented · milestone M7: a feed fetch failure is swallowed — `loadActivity`/`loadAudit` `\u200b.catch` handlers clear the list and the grid renders a genuine empty state ('No activity yet'), fabricating 'empty' on failure and contradicting its own cited AC-13-002/005 comment",
)
def test_ac_11_001_rows_render_exactly_the_api_payload_never_invented():
    """AC-11-001 — verbatim obligation of PROSE["AC-11-001"].

    Milestone-deferred — asserts the criterion's surface ships (it does not; the xfail reason names the owed milestone + the code fact).
    """
    assert "data was unavailable" in read_source("dashboard/src/views/view-workspaces.ts")
    assert "No activity yet" not in read_source("dashboard/src/views/view-workspaces.ts")


@pytest.mark.xfail(
    strict=True,
    reason="not-implemented · milestone M7: the rendered affordance matrix does not match §1.7 — server-side `_check_member` enforces the hierarchy correctly (workspace_ops.py) but the UI gates only Remove-for-owner (view-workspaces.ts:478); the comment Post control is ungated and the visitor/absent affordances are not modeled",
)
def test_ac_11_002_role_affordances_match_the_section_17_matrix():
    """AC-11-002 — verbatim obligation of PROSE["AC-11-002"].

    Milestone-deferred — asserts the criterion's surface ships (it does not; the xfail reason names the owed milestone + the code fact).
    """
    assert "role-gate matrix" in concat_named("workspaces")
    assert "hidden ≠ trusted" in concat_named("workspaces")


@pytest.mark.xfail(
    strict=True,
    reason="not-implemented · milestone M7: no `◆ unknown` stats render on any dashboard surface (zero ``◆`` strings in the views) and §1.5's `degraded` row (cached preview + timestamp + `degraded`) is designed but unshipped (only a 5s socket reconnect exists)",
)
def test_ac_11_003_degraded_store_shows_unknown_stats_never_zeros():
    """AC-11-003 — verbatim obligation of PROSE["AC-11-003"].

    Milestone-deferred — asserts the criterion's surface ships (it does not; the xfail reason names the owed milestone + the code fact).
    """
    assert "◆ unknown" in concat_named("dashboards")
    assert "degraded" in concat_named("dashboards")


@pytest.mark.xfail(
    strict=True,
    reason="not-implemented · milestone M7: workspace/dashboard writes have no approval step and write no `/admin/audit` entry — `apps/workspaces/api.py` imports no approvals module and no AuditLog (zero strings both) and `apps/dashboard_builder/api.py` writes none either",
)
def test_ac_11_004_agent_writes_require_approval_and_appear_in_audit():
    """AC-11-004 — verbatim obligation of PROSE["AC-11-004"].

    Milestone-deferred — asserts the criterion's surface ships (it does not; the xfail reason names the owed milestone + the code fact).
    """
    assert "approval" in read_source("apps/workspaces/api.py")
    assert "AuditLog" in read_source("apps/workspaces/api.py")


@pytest.mark.xfail(
    strict=True,
    reason="not-implemented · milestone M7: the editor invents server state — `handleGridDrop` fabricates a local widget id (`w_${{Date.now()}}_…`) and `saveWidgetLayout` PUTs a `widgets` payload that `DashboardUpdateIn` silently drops (schema: name/description/status only — never persisted server-side)",
)
def test_ac_11_005_widget_binds_to_real_record_editor_invents_nothing():
    """AC-11-005 — verbatim obligation of PROSE["AC-11-005"].

    Milestone-deferred — asserts the criterion's surface ships (it does not; the xfail reason names the owed milestone + the code fact).
    """
    assert "Date.now()" not in read_source("dashboard/src/views/view-dashboards-base.ts")
    assert "widgets:" in read_source("apps/dashboard_builder/api.py")


@pytest.mark.xfail(
    strict=True,
    reason="not-implemented · milestone M7: no Publish/Archive/Duplicate affordance renders (zero ``Publish``/``Archive`` strings in the dashboards views) and the `Dashboard` client type has no `status` field although `apps/dashboard_builder/models.py` defines DRAFT/PUBLISHED/ARCHIVED and `DashboardUpdateIn` accepts `status`",
)
def test_ac_11_006_publish_archive_transitions_call_only_the_put_route():
    """AC-11-006 — verbatim obligation of PROSE["AC-11-006"].

    Milestone-deferred — asserts the criterion's surface ships (it does not; the xfail reason names the owed milestone + the code fact).
    """
    assert "Publish" in read_source("dashboard/src/views/view-dashboards.ts")
    assert "status" in read_source("dashboard/src/views/view-dashboards-types.ts")


@pytest.mark.xfail(
    strict=True,
    reason='not-implemented · milestone M7: export failure renders `Export to ${{format.toUpperCase()}} failed. Please try again.` (view-dashboards-base.ts `exportDashboard`) — an implied-retry surface — while the honest "export unavailable" state the criterion owes does not exist (and `POST /dashboards/{{id}}/export` is unregistered per §4.1)',
)
def test_ac_11_007_export_missing_route_shows_an_honest_unavailable_error():
    """AC-11-007 — verbatim obligation of PROSE["AC-11-007"].

    Milestone-deferred — asserts the criterion's surface ships (it does not; the xfail reason names the owed milestone + the code fact).
    """
    assert "export unavailable" in read_source("dashboard/src/views/view-dashboards.ts")
    assert "failed. Please try again" not in read_source(
        "dashboard/src/views/view-dashboards-base.ts"
    )


@pytest.mark.xfail(
    strict=True,
    reason="not-implemented · milestone M7: the Live pill renders honestly (gated on `wsConnected`) but the view already constructs the unrouted socket URL (`${{protocol}}//{{window.location.host}}/ws/dashboards`, view-dashboards-base.ts:118; routing.py serves only `/ws/ontology|jobs|agents|scraper`) and no polling fallback with a stated interval exists (zero interval schedulers in the dashboards views) despite §4.1 claiming 'spec-only; poll fallback live'",
)
def test_ac_11_008_auto_refresh_degrades_to_polling_with_stated_interval():
    """AC-11-008 — verbatim obligation of PROSE["AC-11-008"].

    Milestone-deferred — asserts the criterion's surface ships (it does not; the xfail reason names the owed milestone + the code fact).
    """
    assert "/ws/dashboards" in concat_named("dashboards")
    assert "polling interval" in concat_named("dashboards")


@pytest.mark.xfail(
    strict=True,
    reason="spec-only · gap: §3 — 'spec-only (M3) curated widget set' — the 10-widget Workshop-parity library (filter/action/object-view/timeline/embed rows) is a spec-only surface; the shipped palette is the 5-type set that §2.9 gap 3 records against the backend's 13 `WidgetType`s",
)
def test_ac_11_009_library_exposes_the_ten_parity_widgets_with_escape_hatch():
    """AC-11-009 — verbatim obligation of PROSE["AC-11-009"].

    Disclosed gap — asserts the annex's spec-only surface exists (it does not; the xfail reason quotes the annex's own gap marker).
    """
    assert "object-view" in concat_named("dashboards")
    assert "escape-hatch" in concat_named("dashboards")


@pytest.mark.xfail(
    strict=True,
    reason="spec-only · gap: §2.9 gap 3 + §3 row 2 — the config surface ships as free-form JSON (`widgetFormConfig: '{{}}'` textarea) while typed per-widget config (datasource / SQL / dialect / limit / custom fields) is spec-only full-type editing",
)
def test_ac_11_010_config_surface_matches_the_widget_row_exactly():
    """AC-11-010 — verbatim obligation of PROSE["AC-11-010"].

    Disclosed gap — asserts the annex's spec-only surface exists (it does not; the xfail reason quotes the annex's own gap marker).
    """
    assert "dialect" in read_source("dashboard/src/views/view-dashboards.ts")
    assert "datasource" in read_source("dashboard/src/views/view-dashboards.ts")


@pytest.mark.xfail(
    strict=True,
    reason="spec-only · gap: §3.2 row 6 — Action Form writes 'route via `/approvals` + governed actions' is spec-only (the workspace/dashboards write path has no approvals or governed-action integration)",
)
def test_ac_11_011_action_form_writes_traverse_approvals_and_governed_actions():
    """AC-11-011 — verbatim obligation of PROSE["AC-11-011"].

    Disclosed gap — asserts the annex's spec-only surface exists (it does not; the xfail reason quotes the annex's own gap marker).
    """
    assert "/approvals" in read_source("apps/workspaces/api.py")
    assert "governed action" in concat_named("dashboards")


@pytest.mark.xfail(
    strict=True,
    reason="spec-only · gap: screen 09 §5/§6 — the F-09-05 `unsourced`/`redacted` figure contract is the spec-only badge register ('spec-only UI over live evidence APIs … badge/ledger store is forward', §6 line 435); this screen's §3 row 5 marks the badge contract spec-only",
)
def test_ac_11_012_figure_widgets_render_unsourced_and_redacted_states():
    """AC-11-012 — verbatim obligation of PROSE["AC-11-012"].

    Disclosed gap — asserts the annex's spec-only surface exists (it does not; the xfail reason quotes the annex's own gap marker).
    """
    assert "unsourced" in concat_named("dashboards")
    assert "redacted" in concat_named("dashboards")


@pytest.mark.xfail(
    strict=True,
    reason="not-implemented · milestone M7: keyboard-only insertion does not exist — the workspace list is keyboard-navigable (rows carry `tabindex` + Enter/Escape handlers) but no keyboard insertion/configuration path into a layout exists (zero ``insertion``/``Arrow`` strings in the dashboards views)",
)
def test_ac_11_013_keyboard_insertion_reaches_the_drag_drop_result():
    """AC-11-013 — verbatim obligation of PROSE["AC-11-013"].

    Milestone-deferred — asserts the criterion's surface ships (it does not; the xfail reason names the owed milestone + the code fact).
    """
    assert "insertion" in concat_named("dashboards")
    assert "Arrow" in concat_named("dashboards")


@pytest.mark.xfail(
    strict=True,
    reason="spec-only · gap: §4.1 — 'widget alerts and the notebook binding engine have **no verified backend** — both `spec-only · gap`'; the widget-alert config (metric + threshold + window + route) has no surface (widget alerts MISSING per §2.1 register row)",
)
def test_ac_11_901_widget_alert_config_renders_metric_threshold_window_route():
    """AC-11-901 — verbatim obligation of PROSE["AC-11-901"].

    Disclosed gap — asserts the annex's spec-only surface exists (it does not; the xfail reason quotes the annex's own gap marker).
    """
    assert "widget threshold" in concat_named("dashboards")
    assert "◔ pending" in concat_named("dashboards")


@pytest.mark.xfail(
    strict=True,
    reason="spec-only · gap: §4.1 — 'both `spec-only · gap`' (widget alerts + binding engine have no verified backend) — the human-only enable gate (REJECT-SELF enforced twice: hidden affordance + fail-closed service refusal + denial receipt) has no widget-alert surface to gate",
)
def test_ac_11_902_enable_is_human_only_reject_self_enforced_twice():
    """AC-11-902 — verbatim obligation of PROSE["AC-11-902"].

    Disclosed gap — asserts the annex's spec-only surface exists (it does not; the xfail reason quotes the annex's own gap marker).
    """
    assert "denial receipt" in concat_named("dashboards")
    assert "REJECT-SELF" in read_source("apps/dashboard_builder/api.py")


@pytest.mark.xfail(
    strict=True,
    reason="spec-only · gap: §4.1 gap table — 'Notebook→dashboard live binding (32 → 11) — none (binding engine unverified)' and 'Binding note - spec-only gap' — the bound-notebook widget surface (notebook + binding id + `spec-only · gap` label) does not exist",
)
def test_ac_11_903_bound_notebook_widgets_state_source_and_gap_label():
    """AC-11-903 — verbatim obligation of PROSE["AC-11-903"].

    Disclosed gap — asserts the annex's spec-only surface exists (it does not; the xfail reason quotes the annex's own gap marker).
    """
    assert "notebook" in concat_named("dashboards")
    assert "binding id" in concat_named("dashboards")


@pytest.mark.xfail(
    strict=True,
    reason='not-implemented · milestone M7: no ``Publish`` affordance renders (zero ``Publish`` strings in the views) and `update_dashboard` runs under `require_permission("write:dashboards")` alone with no REJECT-SELF self-approval gate (`apps/dashboard_builder/api.py` imports no decision gate; zero ``REJECT-SELF`` strings)',
)
def test_ac_11_904_publish_is_a_reject_self_gate_enforced_twice():
    """AC-11-904 — verbatim obligation of PROSE["AC-11-904"].

    Milestone-deferred — asserts the criterion's surface ships (it does not; the xfail reason names the owed milestone + the code fact).
    """
    assert "Publish" in concat_named("dashboards")
    assert "REJECT-SELF" in read_source("apps/dashboard_builder/api.py")


@pytest.mark.xfail(
    strict=True,
    reason="spec-only · gap: the obligation's own gap string — 'unattended firing is a `schedule_registration` approval item per the §5 queue enum, `spec-only · gap` until the enum ships' — the schedule/subscribe/embed widget family does not ship (§2.9 gap 3: 5-type palette vs 13 `WidgetType`s)",
)
def test_ac_11_905_schedule_subscribe_embed_exist_for_published_dashboards():
    """AC-11-905 — verbatim obligation of PROSE["AC-11-905"].

    Disclosed gap — asserts the annex's spec-only surface exists (it does not; the xfail reason quotes the annex's own gap marker).
    """
    assert "Schedule" in concat_named("dashboards")
    assert "subscription" in concat_named("dashboards")


@pytest.mark.xfail(
    strict=True,
    reason="not-implemented · milestone M7: no shared result cache exists — each dashboard refresh re-executes its queries (`refreshDashboard` loops `api.post('/sql/execute')` per widget with no cross-source dedup; zero ``cache`` strings in the dashboards views) and no cache-age/stale rendering ships (the `stale`/`unavailable` N-02 vocabulary renders nowhere)",
)
def test_ac_11_906_one_shared_result_cache_with_stated_freshness():
    """AC-11-906 — verbatim obligation of PROSE["AC-11-906"].

    Milestone-deferred — asserts the criterion's surface ships (it does not; the xfail reason names the owed milestone + the code fact).
    """
    assert "shared result cache" in concat_named("dashboards")
    assert "cache age" in concat_named("dashboards")


@pytest.mark.xfail(
    strict=True,
    reason="not-implemented · milestone M7: no share dialog or grant-receipt surface renders (zero ``Share``/``grant`` strings in the views) and the agent-share REJECT-SELF rule cannot be enforced because the Grant-on-Save share path does not exist",
)
def test_ac_11_907_share_dialog_grant_on_save_writes_receipts():
    """AC-11-907 — verbatim obligation of PROSE["AC-11-907"].

    Milestone-deferred — asserts the criterion's surface ships (it does not; the xfail reason names the owed milestone + the code fact).
    """
    assert "share dialog" in concat_named("dashboards")
    assert "Grant-on-Save" in concat_named("dashboards")
