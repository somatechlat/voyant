"""[R2] admin-settings — annex `12-admin-settings.md` AC register bindings (round-2 binding batch, 2026-12-16).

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

ANNEX = dict(annex_ac_records("docs/design/screens/12-admin-settings.md"))


@pytest.mark.xfail(
    strict=True,
    reason="not-implemented · milestone M7 · PKG-X: the per-threshold recipients/channels rows + their receipted writes render nowhere (zero `recipients` strings in the admin views, verified 2026-12-16)",
)
def test_ac_12_014_each_budget_threshold_row_renders_its_own():
    """AC-12-014 — verbatim obligation of ANNEX["AC-12-014"].

    Each budget threshold row renders its own recipients/channels; adding, editing or removing a threshold is one receipted write each (undo = new receipt).

    Milestone-deferred — asserts the criterion surface ships (it does not; the xfail reason names the owed milestone + the code fact).
    """
    assert "recipients" in concat_named("models", "settings", "tenants"), (
        "AC-12-014: the criterion surface must render 'recipients' — it does not"
    )


def test_ac_12_001_settings_edit_save_cancel_bind_the_endpoints():
    """AC-12-001 — verbatim obligation of ANNEX["AC-12-001"].

    `Edit`/`Save`/`Cancel` on System Settings behave as shipped `view-settings.ts` and bind to `GET /admin/settings` + `PUT /admin/settings/{key}`.

    Live binding — the cell self-names the shipped file; its affordances and
    endpoint bindings are asserted present.
    """
    src = read_source("dashboard/src/views/view-settings.ts")
    for label in ("Edit", "Save", "Cancel"):
        assert label in src, f"AC-12-001: the {label} affordance must ship in view-settings.ts"
    assert "admin/settings" in src, "AC-12-001: the GET /admin/settings binding must ship"
    assert "/admin/settings/${key}" in src, (
        "AC-12-001: the PUT /admin/settings/{key} binding must ship"
    )


@pytest.mark.xfail(
    strict=True,
    reason="not-implemented · milestone M7 · PKG-X: the tier/member-count rows and the quota meters (`/governance/quotas/usage`) render nowhere (zero `tier`/`member` strings in `view-tenants.ts`, verified 2026-12-16)",
)
def test_ac_12_002_tenancy_panel_renders_realm_tier_member_coun():
    """AC-12-002 — verbatim obligation of ANNEX["AC-12-002"].

    Tenancy panel renders realm, tier, member count, jobs/sources/artifacts from `GET /admin/tenants` and quota meters from `GET /governance/quotas/usage`.

    Milestone-deferred — asserts the criterion surface ships (it does not; the xfail reason names the owed milestone + the code fact).
    """
    assert "tier" in read_source("dashboard/src/views/view-tenants.ts"), (
        "AC-12-002: the criterion surface must render 'tier' — it does not"
    )
    assert "/governance/quotas/usage" in concat_apps(), (
        "AC-12-002: the criterion surface must render '/governance/quotas/usage' — it does not"
    )


@pytest.mark.xfail(
    strict=True,
    reason="not-implemented · milestone M7 · PKG-X: `POST /governance/quotas/set-tier` + the `Change tier` affordance ship nowhere (verified 2026-12-16)",
)
def test_ac_12_003_change_tier_writes_via_post_governance_quota():
    """AC-12-003 — verbatim obligation of ANNEX["AC-12-003"].

    `Change tier` writes via `POST /governance/quotas/set-tier` and the change appears in `GET /admin/audit` within 1 request with before/after tier.

    Milestone-deferred — asserts the criterion surface ships (it does not; the xfail reason names the owed milestone + the code fact).
    """
    assert "/governance/quotas/set-tier" in concat_apps(), (
        "AC-12-003: the criterion surface must render '/governance/quotas/set-tier' — it does not"
    )
    assert "Change tier" in concat_dashboard(), (
        "AC-12-003: the criterion surface must render 'Change tier' — it does not"
    )


@pytest.mark.xfail(
    strict=True,
    reason="not-implemented · milestone M7 · PKG-X: `GET /llm/active` (per-purpose active model) ships nowhere (verified 2026-12-16)",
)
def test_ac_12_004_model_routing_tab_shows_the_per_purpose():
    """AC-12-004 — verbatim obligation of ANNEX["AC-12-004"].

    Model routing tab shows the per-purpose active model from `GET /llm/active` with `use_count`, `avg_latency_ms`, and prices from `GET /llm/models` — no invented metrics.

    Milestone-deferred — asserts the criterion surface ships (it does not; the xfail reason names the owed milestone + the code fact).
    """
    assert "/llm/active" in concat_apps(), (
        "AC-12-004: the criterion surface must render '/llm/active' — it does not"
    )


@pytest.mark.xfail(
    strict=True,
    reason="not-implemented · milestone M7 · PKG-X: `POST /llm/test` + the `Test provider` affordance ship nowhere (verified 2026-12-16)",
)
def test_ac_12_005_provider_testing_test_provider_post_llm_test():
    """AC-12-005 — verbatim obligation of ANNEX["AC-12-005"].

    Provider testing (`Test provider`, `POST /llm/test`) lives in screen **18** (O-18 — the ONE write surface + secret custodian); 12 deep-links to it and never renders `api_key` or token material in any state.

    Milestone-deferred — asserts the criterion surface ships (it does not; the xfail reason names the owed milestone + the code fact).
    """
    assert "/llm/test" in concat_apps(), (
        "AC-12-005: the criterion surface must render '/llm/test' — it does not"
    )
    assert "Test provider" in concat_dashboard(), (
        "AC-12-005: the criterion surface must render 'Test provider' — it does not"
    )


@pytest.mark.xfail(
    strict=True,
    reason="not-implemented · milestone M7 · PKG-X: the `api_key`/token payload+telemetry exclusion is unproven (no redaction of `api_key` in `apps/admin_panel/api_settings.py`, verified 2026-12-16)",
)
def test_ac_12_006_api_key_token_fields_render_only_to():
    """AC-12-006 — verbatim obligation of ANNEX["AC-12-006"].

    `api_key`/token fields render only to `voyant-admin` humans and are excluded from every agent-readable payload and telemetry event.

    Milestone-deferred — asserts the criterion surface ships (it does not; the xfail reason names the owed milestone + the code fact).
    """
    assert "redact" in read_source("apps/admin_panel/api_settings.py"), (
        "AC-12-006: the criterion surface must render 'redact' — it does not"
    )


@pytest.mark.xfail(
    strict=True,
    reason="not-implemented · milestone M7 · PKG-X: the non-admin hiding law ships nowhere (`voyant-admin` renders in no admin view — verified 2026-12-16); the 403/401 reason + request id half is the shared hard-denial contract (AC-00-002)",
)
def test_ac_12_007_denied_403_401_shows_reason_request_id():
    """AC-12-007 — verbatim obligation of ANNEX["AC-12-007"].

    Denied (403/401) shows reason + request id; `Save`/`Change tier`/`Mute alarm` are hidden for non-admin roles and provider/default-model writes appear only as an 18 deep link (no affordance leakage).

    Milestone-deferred — asserts the criterion surface ships (it does not; the xfail reason names the owed milestone + the code fact).
    """
    assert "voyant-admin" in read_source("dashboard/src/views/view-settings.ts"), (
        "AC-12-007: the criterion surface must render 'voyant-admin' — it does not"
    )


@pytest.mark.xfail(
    strict=True,
    reason="not-implemented · milestone M7 · PKG-X: the concurrent-edit before/after diff + `Overwrite` affordance ship nowhere (zero `Overwrite` strings anywhere, verified 2026-12-16)",
)
def test_ac_12_009_conflict_state_concurrent_edit_renders_befor():
    """AC-12-009 — verbatim obligation of ANNEX["AC-12-009"].

    Conflict state (concurrent edit) renders before/after diff and requires `Overwrite` + reason.

    Milestone-deferred — asserts the criterion surface ships (it does not; the xfail reason names the owed milestone + the code fact).
    """
    assert "Overwrite" in concat_dashboard(), (
        "AC-12-009: the criterion surface must render 'Overwrite' — it does not"
    )


@pytest.mark.xfail(
    strict=True,
    reason="spec-only · gap: 12 §10 G8 — Token-spend aggregation (per agent/tenant/mission, time-series) is `spec-only` gap G8; the spend charts honest `spec-only` label renders nowhere",
)
def test_ac_12_010_spend_charts_are_labeled_spec_only_not():
    """AC-12-010 — verbatim obligation of ANNEX["AC-12-010"].

    Spend charts are labeled `spec-only`/not shipped until G8 lands; the UI must never display estimated numbers as measured spend.

    Disclosed gap — asserts the annex spec-only surface exists (it does not; the xfail reason quotes the annex own gap marker).
    """
    assert "spec-only" in read_source("dashboard/src/views/view-models.ts"), (
        "AC-12-010: the criterion surface must render 'spec-only' — it does not"
    )


@pytest.mark.xfail(
    strict=True,
    reason="not-implemented · milestone M7 · PKG-X: the budget-alarm → `POST /alerting/rules` mapping + the mute/raise deny + audit trace render nowhere in the admin views (verified 2026-12-16)",
)
def test_ac_12_011_budget_alarms_created_here_map_to_post():
    """AC-12-011 — verbatim obligation of ANNEX["AC-12-011"].

    Budget alarms created here map to `POST /alerting/rules`; an agent call to mute/raise them is denied server-side and shows the audit trace.

    Milestone-deferred — asserts the criterion surface ships (it does not; the xfail reason names the owed milestone + the code fact).
    """
    assert "/alerting/rules" in concat_named("models", "settings", "tenants"), (
        "AC-12-011: the criterion surface must render '/alerting/rules' — it does not"
    )


@pytest.mark.xfail(
    strict=True,
    reason="not-implemented · milestone M7 · PKG-X: the focus-visible keyboard walkthrough is unproven (zero `focus-visible` strings anywhere, verified 2026-12-16)",
)
def test_ac_12_012_keyboard_only_walkthrough_edit_setting_save():
    """AC-12-012 — verbatim obligation of ANNEX["AC-12-012"].

    Keyboard-only walkthrough: edit setting → save → change tier → view policy trace → open Model & Cost Ops; every step focus-visible.

    Milestone-deferred — asserts the criterion surface ships (it does not; the xfail reason names the owed milestone + the code fact).
    """
    assert "focus-visible" in concat_named("settings", "models", "tenants"), (
        "AC-12-012: the criterion surface must render 'focus-visible' — it does not"
    )
