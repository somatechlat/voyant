"""[R2] scraper — annex `06-scraper.md` AC register bindings (round-2 binding batch, 2026-12-16).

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

ANNEX = dict(annex_ac_records("docs/design/screens/06-scraper.md"))


def test_ac_06a_008_intent_and_quickstarts_route_prefilled_verbatim():
    """AC-06A-008 — verbatim obligation of ANNEX["AC-06A-008"].

    A quick-start or intent submission reaches 06b or 06c prefilled within ≤3 interactions (U-05) with the intent text preserved verbatim.

    Live binding (partial — the honest ceiling of this mixed row): the shipped
    handoff plumbing is asserted present — quick-start chips reach 06b/06c and the
    `?intent=` seam preserves the intent text verbatim. The hub own intent
    submission input is the paired xfail node.
    """
    hub = read_source("dashboard/src/views/view-scraper-hub.ts")
    assert "_deepLink('templates', { category })" in hub, (
        "AC-06A-008: the 06b category handoff must ship"
    )
    assert "_deepLink('agent')" in hub, "AC-06A-008: the 06c handoff must ship"
    data = read_source("dashboard/src/views/view-scraper-data.ts")
    assert "intent=${encodeURIComponent(intent)}" in data, (
        "AC-06A-008: the verbatim intent encoding must ship"
    )
    m4 = read_source("dashboard/src/views/view-scraper-m4.ts")
    assert "this.agentIntent = intent;" in m4, (
        "AC-06A-008: the verbatim intent assignment must ship"
    )
    assert "params.get('intent')" in m4, "AC-06A-008: the ?intent= deep-link consumption must ship"


@pytest.mark.xfail(
    strict=True,
    reason="not-implemented · milestone M4 · PKG-W/W1: the hub intent-acceptance (pasted URL or free-text, routed to 06b/06c) renders nowhere — zero `intent` strings in `view-scraper-hub.ts` (verified 2026-12-16 22:3x); the quick-start chips + the intent deep-link plumbing ship (`webAgentHref` verbatim encoding, `?intent=` → `agentIntent` verbatim at both assignment sites)",
)
def test_ac_06a_008_a_quick_start_or_intent_submission_reaches():
    """AC-06A-008 — verbatim obligation of ANNEX["AC-06A-008"].

    A quick-start or intent submission reaches 06b or 06c prefilled within ≤3 interactions (U-05) with the intent text preserved verbatim.

    Milestone-deferred — asserts the criterion surface ships (it does not; the xfail reason names the owed milestone + the code fact).
    """
    assert "intent" in read_source("dashboard/src/views/view-scraper-hub.ts"), (
        "AC-06A-008: the criterion surface must render 'intent' — it does not"
    )


@pytest.mark.xfail(
    strict=True,
    reason="spec-only · gap: `spec-only · gap: scheduler not implemented (storage-only)` (O-23, 06 §1.1) — the cell pre-W1 law is stale (PKG-W1 lands the real in-repo scheduler 2026-12-16); classified gap-not-pass and REPORTED (the amendment mandate covers AC-19-015 only)",
)
def test_ac_06a_006_stealth_and_cloud_scaling_pillar_surfaces_re():
    """AC-06A-006 — verbatim obligation of ANNEX["AC-06A-006"].

    Stealth and Cloud-Scaling pillar surfaces render `spec-only · gap` labels (O-23: `spec-only · gap: scheduler not implemented (storage-only)` + standard clause — adapter PKG-W1 not shipped; proxy/fingerprint unwired; no CAPTCHA) and expose no run CTA.

    Disclosed gap — asserts the annex spec-only surface exists (it does not; the xfail reason quotes the annex own gap marker).
    """
    assert "spec-only · gap: scheduler not implemented (storage-only)" in concat_named("scraper"), (
        "AC-06A-006: the criterion surface must render 'spec-only · gap: scheduler not implemented (storage-only)' — it does not"
    )


@pytest.mark.xfail(
    strict=True,
    reason="not-implemented · milestone M4 · PKG-W/W1: both named feed endpoints ship (`/scraper/jobs` + `scrape_router` `/metrics/{job_id}` — `apps/scraper/api_core.py:450`) but the verified-only KPI computation and the `unavailable` + last-success rendering are unproven (zero `last-success` strings anywhere, verified 2026-12-16)",
)
def test_ac_06a_002_kpi_tiles_are_computed_only_from_verified():
    """AC-06A-002 — verbatim obligation of ANNEX["AC-06A-002"].

    KPI tiles are computed only from verified feeds (`/v1/scraper/jobs`, `/v1/scrape/metrics/{job_id}`); a failed feed renders `unavailable` with last-success timestamp — never fabricated numbers (N-02).

    Milestone-deferred — asserts the criterion surface ships (it does not; the xfail reason names the owed milestone + the code fact).
    """
    assert "last-success" in concat_dashboard(), (
        "AC-06A-002: the criterion surface must render 'last-success' — it does not"
    )


@pytest.mark.xfail(
    strict=True,
    reason="spec-only · gap: `spec-only · gap: scheduler not implemented (storage-only)` (O-23 schedule-item label, 06 §1.1) — the cell pre-W1 law is stale (PKG-W1 lands the real in-repo scheduler 2026-12-16); classified gap-not-pass and REPORTED (the amendment mandate covers AC-19-015 only)",
)
def test_ac_06a_010_a_checklist_item_can_only_complete_when():
    """AC-06A-010 — verbatim obligation of ANNEX["AC-06A-010"].

    A checklist item can only complete when its receipt exists in the ledger; the schedule item additionally displays the scheduler gap label (O-23 string, §1.1) and cannot imply an executing cron.

    Disclosed gap — asserts the annex spec-only surface exists (it does not; the xfail reason quotes the annex own gap marker).
    """
    assert "spec-only · gap: scheduler not implemented (storage-only)" in concat_named("scraper"), (
        "AC-06A-010: the criterion surface must render 'spec-only · gap: scheduler not implemented (storage-only)' — it does not"
    )


def test_ac_06_001_step_audit_endpoint_fetch_and_steps_render_ship():
    """AC-06-001 / AC-06E-001 — verbatim obligations of ANNEX["AC-06-001"] and ANNEX["AC-06E-001"].

    Every job row links a step audit fetched from `/scraper/jobs/{job_id}/audit`; a failed step shows its error inline — never a bare "failed".

    Every run row links a step audit from `/v1/scraper/jobs/{job_id}/audit`; a failed step shows its inline error and marks the job aborted at that step — never a bare "failed" (parity `08 §3`).

    Live binding (partial — the honest ceiling of these mixed rows): the shipped
    step-audit wiring is asserted present — the `/scraper/jobs/{job_id}/audit` route,
    the job-row fetch, and the steps render. The inline per-step error / aborted-at-
    step clauses are the paired xfail nodes.
    """
    src = read_source("dashboard/src/views/view-scraper-base.ts")
    assert "/scraper/jobs/${this.jobId}/audit" in src, (
        "AC-06-001: the job-row step-audit fetch must ship"
    )
    assert "auditSteps" in src, "AC-06-001: the audit steps state must ship"
    scraper = read_source("dashboard/src/views/view-scraper.ts")
    assert "this.auditSteps.map" in scraper, "AC-06-001: the steps render must ship"
    apps = concat_apps()
    assert "/jobs/{job_id}/audit" in apps, (
        "AC-06-001: the /scraper/jobs/{job_id}/audit endpoint must ship"
    )
    assert "audit/live" in apps, (
        "AC-06E-002 parity: the /jobs/{job_id}/audit/live endpoint must ship"
    )


@pytest.mark.xfail(
    strict=True,
    reason="not-implemented · milestone M4 · PKG-W/W1: the inline per-step error + aborted-at-step clauses are absent (the step row renders only action/duration/status dot — `s.error` never renders and no `aborted` marking exists in the scraper views, verified 2026-12-16); the `/scraper/jobs/{job_id}/audit` endpoint + fetch + steps render ship (`apps/scraper/template_api.py:350`, `view-scraper-base.ts:154`)",
)
def test_ac_06e_001_every_run_row_links_a_step_audit():
    """AC-06E-001 — verbatim obligation of ANNEX["AC-06E-001"].

    Every run row links a step audit from `/v1/scraper/jobs/{job_id}/audit`; a failed step shows its inline error and marks the job aborted at that step — never a bare "failed" (parity `08 §3`).

    Milestone-deferred — asserts the criterion surface ships (it does not; the xfail reason names the owed milestone + the code fact).
    """
    assert "s.error" in read_source("dashboard/src/views/view-scraper.ts"), (
        "AC-06E-001: the criterion surface must render 's.error' — it does not"
    )
    assert "aborted" in concat_named("scraper"), (
        "AC-06E-001: the criterion surface must render 'aborted' — it does not"
    )


@pytest.mark.xfail(
    strict=True,
    reason="not-implemented · milestone M4 · PKG-W/W1: the stealth pass-rate tile `spec-only · gap` render is unproven (zero `pass-rate` strings in the scraper views, verified 2026-12-16)",
)
def test_ac_06e_004_kpi_tiles_are_computed_only_from_verified():
    """AC-06E-004 — verbatim obligation of ANNEX["AC-06E-004"].

    KPI tiles are computed only from verified feeds (`/v1/scraper/jobs`, `/v1/scrape/metrics/{job_id}`); the stealth pass-rate tile renders `spec-only · gap` with no live-source claim — never a fabricated % (N-02).

    Milestone-deferred — asserts the criterion surface ships (it does not; the xfail reason names the owed milestone + the code fact).
    """
    assert "pass-rate" in concat_named("scraper"), (
        "AC-06E-004: the criterion surface must render 'pass-rate' — it does not"
    )


@pytest.mark.xfail(
    strict=True,
    reason="spec-only · gap: `spec-only · gap: scheduler not implemented (storage-only)` (canonical label, 06 §1.1) — the cell pre-W1 law is stale (PKG-W1 lands the real in-repo scheduler 2026-12-16); classified gap-not-pass and REPORTED (the amendment mandate covers AC-19-015 only)",
)
def test_ac_06e_005_the_schedules_list_and_form_carry_the():
    """AC-06E-005 — verbatim obligation of ANNEX["AC-06E-005"].

    The schedules list and form carry the shared O-23 gap string (§1.1 — canonical label `spec-only · gap: scheduler not implemented (storage-only)` + standard clause); "next run" renders `—`, and no affordance implies a cron fires.

    Disclosed gap — asserts the annex spec-only surface exists (it does not; the xfail reason quotes the annex own gap marker).
    """
    assert "spec-only · gap: scheduler not implemented (storage-only)" in concat_named("scraper"), (
        "AC-06E-005: the criterion surface must render 'spec-only · gap: scheduler not implemented (storage-only)' — it does not"
    )


@pytest.mark.xfail(
    strict=True,
    reason="not-implemented · milestone M4 · PKG-W/W1: the CAPTCHA `not implemented` honesty label + never-a-solve-rate law render nowhere (zero `solve rate` strings, verified 2026-12-16)",
)
def test_ac_06e_006_stealth_posture_assets_proxy_pool_fingerprin():
    """AC-06E-006 — verbatim obligation of ANNEX["AC-06E-006"].

    Stealth posture assets (proxy pool, fingerprints, CAPTCHA state) are invisible to agent principals and never rendered in agent context; human-only admin is labeled (`06 §8`); CAPTCHA shows "not implemented", never a solve rate.

    Milestone-deferred — asserts the criterion surface ships (it does not; the xfail reason names the owed milestone + the code fact).
    """
    assert "solve rate" in concat_named("scraper"), (
        "AC-06E-006: the criterion surface must render 'solve rate' — it does not"
    )


def test_ac_06e_008_retry_writes_a_new_receipt_ships():
    """AC-06E-008 — verbatim obligation of ANNEX["AC-06E-008"].

    Cancel and retry each write a new receipt into screen 15; the ledger is forward-only (no silent revert) and both lanes produce identical receipt shapes.

    Live binding (partial — the honest ceiling of this mixed row): the retry law is
    asserted present — retry is a NEW run with its own screen-15 receipt link,
    never a silent retry. The cancel-receipt lane is the paired xfail node.
    """
    runs = read_source("dashboard/src/views/view-scraper-runs.ts")
    assert "data-run-retry=${run.id}" in runs, "AC-06E-008: the per-run retry affordance must ship"
    assert "Retry as new run" in runs, (
        "AC-06E-008: the new-receipt-never-silent-retry law must ship"
    )
    assert "receiptHref(run)" in runs, "AC-06E-008: the per-run screen-15 receipt link must ship"
    data = read_source("dashboard/src/views/view-scraper-data.ts")
    assert "/admin/audit?trace=" in data, "AC-06E-008: the screen-15 receipt target must ship"


@pytest.mark.xfail(
    strict=True,
    reason="not-implemented · milestone M4 · PKG-W/W1: the cancel lane writes no receipt into screen 15 — `cancel_scrape` flips status + publishes `scrape.cancelled` and writes no `Receipt` (`apps/scraper/api_core.py:411`, verified 2026-12-16 22:3x); the retry lane ships (`Retry as new run` → `POST /scrape/start` new run + per-run screen-15 `receiptHref`)",
)
def test_ac_06e_008_cancel_and_retry_each_write_a_new():
    """AC-06E-008 — verbatim obligation of ANNEX["AC-06E-008"].

    Cancel and retry each write a new receipt into screen 15; the ledger is forward-only (no silent revert) and both lanes produce identical receipt shapes.

    Milestone-deferred — asserts the criterion surface ships (it does not; the xfail reason names the owed milestone + the code fact).
    """
    assert "Receipt" in read_source("apps/scraper/api_core.py"), (
        "AC-06E-008: the criterion surface must render 'Receipt' — it does not"
    )


@pytest.mark.xfail(
    strict=True,
    reason="not-implemented · milestone M4 · PKG-W/W1: the inline per-step error clause is absent — the step row renders only action/duration/status dot and `s.error` never renders (`dashboard/src/views/view-scraper.ts:171-177`, verified 2026-12-16); the `/scraper/jobs/{job_id}/audit` endpoint + the job-row fetch + the steps render ship (`apps/scraper/template_api.py:350`, `view-scraper-base.ts:154`)",
)
def test_ac_06_001_every_job_row_links_a_step_audit():
    """AC-06-001 — verbatim obligation of ANNEX["AC-06-001"].

    Every job row links a step audit fetched from `/scraper/jobs/{job_id}/audit`; a failed step shows its error inline — never a bare "failed".

    Milestone-deferred — asserts the criterion surface ships (it does not; the xfail reason names the owed milestone + the code fact).
    """
    assert "s.error" in read_source("dashboard/src/views/view-scraper.ts"), (
        "AC-06-001: the criterion surface must render 's.error' — it does not"
    )


def test_ac_06_002_validate_call_and_state_machine_ship():
    """AC-06-002 — verbatim obligation of ANNEX["AC-06-002"].

    A template that fails `GET /scraper/templates/validate` cannot be run; the UI disables `+ New Run` and states the validation error.

    Live binding (partial — the honest ceiling of this mixed row): the shipped
    `Validate now` real-verdict call and the validation state machine are asserted
    present. The disable-`+ New Run` gate and the validation-error render are the
    paired xfail node.
    """
    src = read_source("dashboard/src/views/view-scraper-m4.ts")
    assert "'/scraper/templates/validate'" in src, (
        "AC-06-002: the real-verdict validate call must ship"
    )
    assert "validateState = valid ? 'ok' : 'failed'" in src, (
        "AC-06-002: the validation state machine must ship"
    )
    assert "validateDetail = JSON.stringify(res)" in src, (
        "AC-06-002: the captured validation evidence must ship"
    )
    assert "validateVerdict = err instanceof Error" in src, (
        "AC-06-002: the captured validation error must ship"
    )
    assert "templates/validate" in concat_apps(), (
        "AC-06-002: the GET /scraper/templates/validate endpoint must ship"
    )


@pytest.mark.xfail(
    strict=True,
    reason="not-implemented · milestone M4 · PKG-W/W1: the disable-`+ New Run` gate and the validation-error RENDER are absent — the run button gates only on `this.running` (`view-scraper.ts:158`) and `validateVerdict`/`validateDetail` are assigned but never interpolated into the template (verified 2026-12-16 22:3x); the real-verdict `GET /scraper/templates/validate` call + the `idle|checking|ok|failed` state machine ship (`view-scraper-m4.ts:114-121,372-382`)",
)
def test_ac_06_002_a_template_that_fails_get_scraper_templates():
    """AC-06-002 — verbatim obligation of ANNEX["AC-06-002"].

    A template that fails `GET /scraper/templates/validate` cannot be run; the UI disables `+ New Run` and states the validation error.

    Milestone-deferred — asserts the criterion surface ships (it does not; the xfail reason names the owed milestone + the code fact).
    """
    assert "validateState" in read_source("dashboard/src/views/view-scraper.ts"), (
        "AC-06-002: the criterion surface must render 'validateState' — it does not"
    )
    assert "validateVerdict}" in read_source("dashboard/src/views/view-scraper-m4.ts"), (
        "AC-06-002: the criterion surface must render 'validateVerdict}' — it does not"
    )


def test_ac_06_003_builder_json_round_trips_shipped_fields():
    """AC-06-003 — verbatim obligation of ANNEX["AC-06-003"].

    The builder's exported workflow JSON round-trips through `Import JSON` with identical steps (shipped fields only: action/url/selector/text/times/wait_ms/amount/direction).

    Live binding — the shipped round-trip wiring is asserted present: the export
    `clean` map and the `_importWorkflow` parse cover the identical 8-field set.
    """
    src = read_source("dashboard/src/views/view-scraper-base.ts")
    export_fn = src.split("protected _exportWorkflow", 1)[1].split("protected _importWorkflow", 1)[
        0
    ]
    import_fn = src.split("protected _importWorkflow", 1)[1]
    for field in ("action", "url", "selector", "text", "times", "wait_ms", "amount", "direction"):
        assert f"s.{field}" in export_fn, (
            f"AC-06-003: the export `clean` map must serialize {field}"
        )
        assert f"s.{field}" in import_fn, (
            f"AC-06-003: the `_importWorkflow` parse must restore {field}"
        )
    assert "Importar JSON" in concat_named("scraper"), (
        "AC-06-003: the import affordance must ship (label ships localized)"
    )


@pytest.mark.xfail(
    strict=True,
    reason="not-implemented · milestone M4 · PKG-W/W1: `POST /scrape/cancel` ships nowhere (zero `/scrape/cancel` strings in `apps/` + `dashboard/src`, verified 2026-12-16)",
)
def test_ac_06_004_post_scrape_cancel_on_a_running_job():
    """AC-06-004 — verbatim obligation of ANNEX["AC-06-004"].

    `POST /scrape/cancel` on a running job flips the row to `cancelled` within one refresh and writes an audit record.

    Milestone-deferred — asserts the criterion surface ships (it does not; the xfail reason names the owed milestone + the code fact).
    """
    assert "/scrape/cancel" in concat_apps(), (
        "AC-06-004: the criterion surface must render '/scrape/cancel' — it does not"
    )


@pytest.mark.xfail(
    strict=True,
    reason="not-implemented · milestone M4 · PKG-W/W1: the mask/omit-in-inspector secrecy contract renders nowhere in the scraper surfaces (zero `mask`/`secret` handling in `view-scraper-base.ts`, verified 2026-12-16)",
)
def test_ac_06_007_secrets_credentials_are_never_rendered_in_an():
    """AC-06-007 — verbatim obligation of ANNEX["AC-06-007"].

    Secrets/credentials are never rendered in any state (empty/loading/denied/partial) — form fields mask and omit values in inspector output.

    Milestone-deferred — asserts the criterion surface ships (it does not; the xfail reason names the owed milestone + the code fact).
    """
    assert "mask" in read_source("dashboard/src/views/view-scraper-base.ts"), (
        "AC-06-007: the criterion surface must render 'mask' — it does not"
    )
    assert "secret" in read_source("dashboard/src/views/view-scraper-base.ts"), (
        "AC-06-007: the criterion surface must render 'secret' — it does not"
    )


def test_ac_06_008_j4_pending_approval_gate_ships():
    """AC-06-008 — verbatim obligation of ANNEX["AC-06-008"].

    Agent-drafted schedules/exports appear as `pending-approval` until a human decision lands in `/approvals` (J4 gate).

    Live binding (partial — the honest ceiling of this mixed row): the shipped J4
    gate is asserted present — agent-drafted schedules stay disabled until a human
    grant, run drafts open the ONE approval item, and the pending-approval message
    renders. The exports half is the paired xfail node.
    """
    corpus = concat_named("scraper")
    assert "scraper.templates.publishPending" in corpus, (
        "AC-06-008: the pending-approval message key must ship"
    )
    assert "pending-approval · cola 14" in corpus, "AC-06-008: the pending-approval copy must ship"
    assert "requestScheduleEnable" in corpus, (
        "AC-06-008: the schedule-enable approval hop must ship"
    )
    assert "requestRunDraftApproval" in corpus, "AC-06-008: the run-draft approval hop must ship"
    assert "the schedule stays disabled" in corpus, (
        "AC-06-008: the until-grant disabled law must ship"
    )


@pytest.mark.xfail(
    strict=True,
    reason="not-implemented · milestone M4 · PKG-W/W1: the agent-drafted EXPORTS half ships no approval gate — an export draft downloads locally (`_exportDraft` Blob) with no approvals hop (verified 2026-12-16 22:3x); the schedules/run-draft/publish J4 gate + the `pending-approval` message render ship (`requestScheduleEnable` / `requestRunDraftApproval` / `scraper.templates.publishPending`)",
)
def test_ac_06_008_agent_drafted_schedules_exports_appear_as_pe():
    """AC-06-008 — verbatim obligation of ANNEX["AC-06-008"].

    Agent-drafted schedules/exports appear as `pending-approval` until a human decision lands in `/approvals` (J4 gate).

    Milestone-deferred — asserts the criterion surface ships (it does not; the xfail reason names the owed milestone + the code fact).
    """
    assert "requestExportApproval" in concat_named("scraper"), (
        "AC-06-008: the criterion surface must render 'requestExportApproval' — it does not"
    )


@pytest.mark.xfail(
    strict=True,
    reason="not-implemented · milestone M4 · PKG-W/W1: no WS drop → Offline-badge contract ships (zero `motion.duration.slow` strings anywhere, verified 2026-12-16)",
)
def test_ac_06_009_ws_drop_sets_the_canvas_offline_badge():
    """AC-06-009 — verbatim obligation of ANNEX["AC-06-009"].

    WS drop sets the canvas Offline badge within `motion.duration.slow`, disables mutating controls, and restores without losing the current step list.

    Milestone-deferred — asserts the criterion surface ships (it does not; the xfail reason names the owed milestone + the code fact).
    """
    assert "motion.duration.slow" in concat_dashboard(), (
        "AC-06-009: the criterion surface must render 'motion.duration.slow' — it does not"
    )


def test_ac_06a_001_quick_start_chips_ship():
    """AC-06A-001 — verbatim obligation of ANNEX["AC-06A-001"].

    On a new tenant with zero jobs, the hub renders the editorial empty state + quick-starts + checklist — never a bare empty table.

    Live binding (partial — the honest ceiling of this mixed row): the shipped hub
    quick-start chips are asserted present. The editorial empty state + checklist
    are the paired xfail node.
    """
    hub = read_source("dashboard/src/views/view-scraper-hub.ts")
    assert "data-quickstart=${category}" in hub, (
        "AC-06A-001: the category quick-start chips must ship"
    )
    assert 'data-quickstart="agent"' in hub, "AC-06A-001: the 06c quick-start chip must ship"
    assert "_deepLink('templates', { category })" in hub, (
        "AC-06A-001: the 06b category handoff must ship"
    )
    assert "_deepLink('agent')" in hub, "AC-06A-001: the 06c handoff must ship"


@pytest.mark.xfail(
    strict=True,
    reason="not-implemented · milestone M4 · PKG-W/W1: the editorial empty state + checklist render nowhere (zero `editorial`/`checklist` strings in the scraper corpus, verified 2026-12-16 22:3x); the quick-starts ship (hub `data-quickstart` chips deep-linking 06b/06c)",
)
def test_ac_06a_001_on_a_new_tenant_with_zero_jobs():
    """AC-06A-001 — verbatim obligation of ANNEX["AC-06A-001"].

    On a new tenant with zero jobs, the hub renders the editorial empty state + quick-starts + checklist — never a bare empty table.

    Milestone-deferred — asserts the criterion surface ships (it does not; the xfail reason names the owed milestone + the code fact).
    """
    assert "editorial" in concat_named("scraper"), (
        "AC-06A-001: the criterion surface must render 'editorial' — it does not"
    )
    assert "checklist" in concat_named("scraper"), (
        "AC-06A-001: the criterion surface must render 'checklist' — it does not"
    )


@pytest.mark.xfail(
    strict=True,
    reason="not-implemented · milestone M4 · PKG-W/W1: the needs-you / receipts-and-updates grouping renders nowhere (zero `needs-you` strings anywhere, verified 2026-12-16)",
)
def test_ac_06a_004_every_inbox_item_lands_in_exactly_one():
    """AC-06A-004 — verbatim obligation of ANNEX["AC-06A-004"].

    Every INBOX item lands in exactly one group (needs-you or receipts & updates) and deep-links to its decision surface (14) or evidence surface (15).

    Milestone-deferred — asserts the criterion surface ships (it does not; the xfail reason names the owed milestone + the code fact).
    """
    assert "needs-you" in concat_dashboard(), (
        "AC-06A-004: the criterion surface must render 'needs-you' — it does not"
    )


def test_ac_06a_005_ack_writes_a_receipt_never_a_silent_state_change():
    """AC-06A-005 — verbatim obligation of ANNEX["AC-06A-005"].

    Agent-authored INBOX items show actor label + provenance lane + receipt link; an ack writes a receipt — no silent state change.

    Live binding (partial — the honest ceiling of this mixed row): the ack path is
    asserted present — inbox approve/reject land in the approvals API and every
    mutation writes the forward-only receipts ledger. The agent-authored item-
    surface markers are the paired xfail node.
    """
    inbox = read_source("dashboard/src/components/shell/shell-inbox-pane.ts")
    assert "api.put(`/approvals/${item.id}/approve`" in inbox, "AC-06A-005: the ack path must ship"
    assert "api.put(`/approvals/${item.id}/reject`" in inbox, (
        "AC-06A-005: the reject-with-reason path must ship"
    )
    services = read_source("apps/approvals/services.py")
    assert "from apps.governance.models_receipts import Receipt" in services, (
        "AC-06A-005: the receipts ledger must bind the decision writes"
    )
    assert "forward-only receipts ledger" in services, (
        "AC-06A-005: the no-silent-state-change law must ship"
    )


@pytest.mark.xfail(
    strict=True,
    reason="not-implemented · milestone M4 · PKG-W/W1: the agent-authored inbox ITEM surface (actor label + provenance lane + receipt link) renders nowhere — `shell-inbox-pane.ts` items carry only label/message/decide chrome (verified 2026-12-16 22:3x); the ack-writes-a-receipt law ships (`_approve`/`_reject` → `/approvals/{id}/approve|reject` → the forward-only receipts ledger)",
)
def test_ac_06a_005_agent_authored_inbox_items_show_actor_label():
    """AC-06A-005 — verbatim obligation of ANNEX["AC-06A-005"].

    Agent-authored INBOX items show actor label + provenance lane + receipt link; an ack writes a receipt — no silent state change.

    Milestone-deferred — asserts the criterion surface ships (it does not; the xfail reason names the owed milestone + the code fact).
    """
    assert "data-provenance-lane" in read_source(
        "dashboard/src/components/shell/shell-inbox-pane.ts"
    ), "AC-06A-005: the criterion surface must render 'data-provenance-lane' — it does not"
    assert "receiptHref" in read_source("dashboard/src/components/shell/shell-inbox-pane.ts"), (
        "AC-06A-005: the criterion surface must render 'receiptHref' — it does not"
    )


@pytest.mark.xfail(
    strict=True,
    reason="not-implemented · milestone M4 · PKG-W/W1: no Offline-disable-within-`motion.duration.slow` contract ships (zero strings anywhere, verified 2026-12-16)",
)
def test_ac_06a_009_offline_state_disables_all_mutating_controls():
    """AC-06A-009 — verbatim obligation of ANNEX["AC-06A-009"].

    Offline state disables all mutating controls within `motion.duration.slow` and preserves last KPI values labeled with capture time.

    Milestone-deferred — asserts the criterion surface ships (it does not; the xfail reason names the owed milestone + the code fact).
    """
    assert "motion.duration.slow" in concat_dashboard(), (
        "AC-06A-009: the criterion surface must render 'motion.duration.slow' — it does not"
    )


@pytest.mark.xfail(
    strict=True,
    reason="not-implemented · milestone M4 · PKG-W/W1: the stale-feed `stale` badge + last-sync render is unproven (zero `last-sync` strings in the scraper views, verified 2026-12-16)",
)
def test_ac_06e_002_the_inspector_s_live_audit_updates_from():
    """AC-06E-002 — verbatim obligation of ANNEX["AC-06E-002"].

    The inspector's live audit updates from `GET /v1/scraper/jobs/{job_id}/audit/live`; a stale feed renders the `stale` badge + last-sync time (partial-data), never silently frozen numbers.

    Milestone-deferred — asserts the criterion surface ships (it does not; the xfail reason names the owed milestone + the code fact).
    """
    assert "last-sync" in concat_named("scraper"), (
        "AC-06E-002: the criterion surface must render 'last-sync' — it does not"
    )


@pytest.mark.xfail(
    strict=True,
    reason="not-implemented · milestone M4 · PKG-W/W1: `POST /v1/scrape/cancel` ships nowhere (verified 2026-12-16) — no CANCELLED flip and no cancel audit record",
)
def test_ac_06e_003_post_v1_scrape_cancel_on_a_running():
    """AC-06E-003 — verbatim obligation of ANNEX["AC-06E-003"].

    `POST /v1/scrape/cancel` on a running run flips the row to CANCELLED within one refresh and writes an audit record (parity `06 AC-06-004`).

    Milestone-deferred — asserts the criterion surface ships (it does not; the xfail reason names the owed milestone + the code fact).
    """
    assert "/scrape/cancel" in concat_apps(), (
        "AC-06E-003: the criterion surface must render '/scrape/cancel' — it does not"
    )


@pytest.mark.xfail(
    strict=True,
    reason="not-implemented · milestone M4 · PKG-W/W1: the worker-degradation law (disables `+ New Run`, labels queued runs truthfully) renders nowhere (zero `worker degradation` strings, verified 2026-12-16); the policy-store half is the O-44 shell law (AC-00-003)",
)
def test_ac_06e_009_policy_store_outage_renders_the_fail_closed():
    """AC-06E-009 — verbatim obligation of ANNEX["AC-06E-009"].

    Policy-store outage renders the fail-closed banner and denies run creation; worker degradation disables `+ New Run` and labels queued runs truthfully; no optimistic rows (parity `06 AC-06-006`).

    Milestone-deferred — asserts the criterion surface ships (it does not; the xfail reason names the owed milestone + the code fact).
    """
    assert "worker degradation" in concat_named("scraper"), (
        "AC-06E-009: the criterion surface must render 'worker degradation' — it does not"
    )


@pytest.mark.xfail(
    strict=True,
    reason="not-implemented · milestone M4 · PKG-W/W1: no WS drop → footer-offline contract ships (zero `motion.duration.slow` strings anywhere, verified 2026-12-16)",
)
def test_ac_06e_010_ws_drop_marks_the_footer_offline_within():
    """AC-06E-010 — verbatim obligation of ANNEX["AC-06E-010"].

    WS drop marks the footer offline within `motion.duration.slow`, disables mutating controls, and restores without losing monitor selection or the open inspector's last audit snapshot.

    Milestone-deferred — asserts the criterion surface ships (it does not; the xfail reason names the owed milestone + the code fact).
    """
    assert "motion.duration.slow" in concat_dashboard(), (
        "AC-06E-010: the criterion surface must render 'motion.duration.slow' — it does not"
    )
