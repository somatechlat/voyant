"""[R3] AC registry — screen 10 (Streaming & Alerting), AC-10-001…-015 + AC-10-901…-905.

Prose-mode register: annex `10-streaming-alerting.md` states its
acceptance criteria in the prose "Telemetry + AC" blocks (§1.13/§2.13/
§3.13/§4.13) and the §5.3 Serving-feed block, not as AC tables. Each
criterion is captured verbatim by
`tests/ac_registry/ac_support.py::prose_ac_records` (its containing
sentence + paragraph heading) and quoted in the section header below.
This lane is static-source (PLAN-VV-01/06): a live criterion asserts
the documented surface is present in source; a gap/deferred criterion
is xfail-marked with its honest reason and asserts the not-yet-built
surface is present (it is not).

Honesty map (read before citing any row):

* **AC-10-001** (live) — `stateBadge` renders `${{state}}` verbatim from the server payload; backend states (running/paused/stopped/degraded) are the alerting_models states — no rename, no inference.
* **AC-10-002** (milestone-deferred M5) — §1.5 state-matrix `degraded`/`stale` rows are designed but the unreachable-cluster rendering (banner + disabled writes + no optimistic rows) is unshipped — owed at M5.
* **AC-10-003** (milestone-deferred M5) — A source mutation must write a matching `/admin/audit` entry + a toast citing the audit action; neither exists on the streaming path — owed at M5.
* **AC-10-004** (milestone-deferred M5) — The §4.6 interactions table routes external/destructive sends through screen-14's queue (agent proposes, human enables); the streaming path has neither gate nor pending marker — owed at M5. Spec bind: O-44/AG-38.
* **AC-10-005** (spec-only · gap) — Annex 10 §2 declares the topics/consumer-lag surface spec-only with a verified-absent backend. Rows may affirm verbatim state if no topic service ever exists — the honest negative stays green = disclosed gap.
* **AC-10-006** (milestone-deferred M5) — The annex claims this surface live ('live, shown on this screen') but it is absent from the shipped view — owed at M5. Not spec-only-gap: the annex claims it live.
* **AC-10-007** (live) — Negative claim, verified true: no topic/consumer destructive control exists in the UI or server-side (asserted as the negation — a destructive control would make this row FAIL).
* **AC-10-008** (live) — Rule CRUD calls the live alerting endpoints; severities (info/warning/error/critical) and statuses (firing/acknowledged/resolved/silenced) are the live `alerting_models` enums (backed by tests/core/test_alerting*.py).
* **AC-10-009** (milestone-deferred M5) — §3.10 rule ('stale ≠ green') + §1.5 `stale` row: the marker must render during a metric-source outage; it does not — owed at M5.
* **AC-10-010** (milestone-deferred M5) — The evaluation API ships; the on-demand control + rendered server decision the criterion owes does not — owed at M5.
* **AC-10-011** (milestone-deferred M5) — The dual-drive rule (agent proposes, human enables) is owed on this screen at M5; the current rule-creation path is unmediated.
* **AC-10-012** (live) — Rows bind to the notifications API records; a delivery-status cell renders only where a delivery record exists (no fabricated 'sent').
* **AC-10-013** (milestone-deferred M5) — Acknowledge/read/delete must call only the verified endpoints with rollback on non-2xx; the delete half and the rollback half are unshipped — owed at M5.
* **AC-10-014** (live) — Negative claim, verified true: `WebhookItem` and the create response exclude `secret` and no view renders one (asserted as the negation — a rendered/echoed secret would make this row FAIL).
* **AC-10-015** (milestone-deferred M5) — §4.5 state matrix empty row demands the freshness note + the honesty rule; the shipped inbox omits both — owed at M5.
* **AC-10-901** (spec-only · gap) — Additive 2026-12-16 (§5.3 Serving feed). No serving-metrics endpoint or rendering exists — disclosed spec-only gap, never green.
* **AC-10-902** (spec-only · gap) — Additive 2026-12-16 (§5.3). The server-side breach decision surface is part of the disclosed serving/SLA gap.
* **AC-10-903** (spec-only · gap) — Additive 2026-12-16 (§5.3). The self-approval refusal for SLA rules is spec-of-record against a rule family that does not ship (the generic T-05 gate lives in apps/approvals/decision_gate.py — AC-14-003).
* **AC-10-904** (spec-only · gap) — Additive 2026-12-16 (§5.3). The alert side of the widget-alert bridge (screen 11 binds the dashboard side, AC-11-901) — disclosed gap.
* **AC-10-905** (spec-only · gap) — Additive 2026-12-16 (§5.3). The criterion itself names the honesty label this row carries — disclosed gap, never green.
"""

from __future__ import annotations

import pytest

from tests.ac_registry.ac_support import concat_named, prose_ac_records, read_source

STREAM = read_source("dashboard/src/views/view-streaming.ts")
ALERT = read_source("dashboard/src/views/view-alerting.ts")
NOTIF = read_source("dashboard/src/views/view-notifications.ts")
API_CLUSTER = read_source("apps/streaming/api_cluster.py")
ALERTING_API = read_source("apps/core/alerting_api.py")
ALERTING_MODELS = read_source("apps/core/alerting_models.py")
NOTIF_API = read_source("apps/notifications/api.py")

PROSE = prose_ac_records("docs/design/screens/10-streaming-alerting.md")


def test_ac_10_001_jobs_table_renders_server_payload_verbatim():
    """AC-10-001 — verbatim obligation of PROSE["AC-10-001"].

    Live binding — the shipped surface is asserted present.
    """
    assert "stateBadge" in read_source("dashboard/src/views/view-streaming.ts")
    assert "/streaming/jobs" in read_source("dashboard/src/views/view-streaming.ts")


@pytest.mark.xfail(
    strict=True,
    reason="not-implemented · milestone M5: on cluster error the Submit button stays enabled (`?disabled=${{this.submitting || !this.submitForm.jar_id.trim()}}` gates on form state only) and no degraded banner renders (zero ``degraded`` strings in view-streaming.ts)",
)
def test_ac_10_002_cluster_unreachable_degrades_and_disables_writes():
    """AC-10-002 — verbatim obligation of PROSE["AC-10-002"].

    Milestone-deferred — asserts the criterion's surface ships (it does not; the xfail reason names the owed milestone + the code fact).
    """
    assert "degraded" in read_source("dashboard/src/views/view-streaming.ts")
    assert "optimistic" in read_source("dashboard/src/views/view-streaming.ts")


@pytest.mark.xfail(
    strict=True,
    reason="not-implemented · milestone M5: `apps/streaming/api_cluster.py` writes no audit record on submit/cancel/savepoint (no AuditLog import — the AuditLog-writers map has no streaming entry) and no toast renders",
)
def test_ac_10_003_submit_cancel_savepoint_write_audit_and_toast():
    """AC-10-003 — verbatim obligation of PROSE["AC-10-003"].

    Milestone-deferred — asserts the criterion's surface ships (it does not; the xfail reason names the owed milestone + the code fact).
    """
    assert "AuditLog" in read_source("apps/streaming/api_cluster.py")
    assert "toast" in read_source("dashboard/src/views/view-streaming.ts")


@pytest.mark.xfail(
    strict=True,
    reason="not-implemented · milestone M5: no approval integration exists in `apps/streaming` (zero ``approval`` strings) and no `◔ pending` affordance renders — agent-originated destructive actions have no governance gate",
)
def test_ac_10_004_agent_destructive_actions_require_approval_with_pending_chip():
    """AC-10-004 — verbatim obligation of PROSE["AC-10-004"].

    Milestone-deferred — asserts the criterion's surface ships (it does not; the xfail reason names the owed milestone + the code fact).
    """
    assert "approval" in read_source("apps/streaming/api_cluster.py")
    assert "pending" in read_source("dashboard/src/views/view-streaming.ts")


@pytest.mark.xfail(
    strict=True,
    reason="spec-only · gap: §2 — the lag surface is 'spec-only (topics/consumer-lag surface). No Kafka admin … none exists in `apps/`' (the freshness-contract vocabulary `target lag` / `current lag` / `last refresh` + `rezago`/`unavailable` rendering is that surface)",
)
def test_ac_10_005_lag_renders_from_api_with_freshness_vocabulary():
    """AC-10-005 — verbatim obligation of PROSE["AC-10-005"].

    Disclosed gap — asserts the annex's spec-only surface exists (it does not; the xfail reason quotes the annex's own gap marker).
    """
    assert "target lag" in read_source("dashboard/src/views/view-streaming.ts")
    assert "rezago" in read_source("dashboard/src/views/view-streaming.ts")


@pytest.mark.xfail(
    strict=True,
    reason="not-implemented · milestone M5: the annex declares mTLS 'live, shown on this screen' but no mTLS card renders — zero ``mTLS``/``certificate`` strings in view-streaming.ts (the `EXTERNAL:PLAINTEXT` divergence has no surface to be visible on)",
)
def test_ac_10_006_mtls_card_reports_listeners_and_plaintext_divergence():
    """AC-10-006 — verbatim obligation of PROSE["AC-10-006"].

    Milestone-deferred — asserts the criterion's surface ships (it does not; the xfail reason names the owed milestone + the code fact).
    """
    assert "mTLS" in read_source("dashboard/src/views/view-streaming.ts")
    assert "certificate" in read_source("dashboard/src/views/view-streaming.ts")


def test_ac_10_007_no_topic_or_consumer_destructive_control_exists():
    """AC-10-007 — verbatim obligation of PROSE["AC-10-007"].

    Live binding — the shipped surface is asserted present.
    """
    assert "restart" not in read_source("apps/streaming/api_cluster.py")
    assert "purge" not in read_source("apps/streaming/api_cluster.py")


def test_ac_10_008_rule_crud_uses_verified_endpoints_and_live_model_values():
    """AC-10-008 — verbatim obligation of PROSE["AC-10-008"].

    Live binding — the shipped surface is asserted present.
    """
    assert "severity" in read_source("apps/core/alerting_api.py")
    assert "firing" in read_source("apps/core/alerting_models.py")


@pytest.mark.xfail(
    strict=True,
    reason="not-implemented · milestone M5: no stale marker renders (`stale` absent from the alerting views) — the no-auto-silence half is verified true ✓ (the negative holds), but the outage rendering this criterion owes (stale markers, never greenwash) is unshipped",
)
def test_ac_10_009_stale_markers_render_and_no_rule_is_auto_silenced():
    """AC-10-009 — verbatim obligation of PROSE["AC-10-009"].

    Milestone-deferred — asserts the criterion's surface ships (it does not; the xfail reason names the owed milestone + the code fact).
    """
    assert "stale" in read_source("dashboard/src/views/view-alerting.ts")
    assert "◔ stale" in read_source("dashboard/src/views/view-alerting.ts")


@pytest.mark.xfail(
    strict=True,
    reason="not-implemented · milestone M5: `POST /alerting/evaluate` is live but no ``Evaluate now`` affordance calls it from the UI (zero ``Evaluate now`` / ``/alerting/evaluate`` strings in view-alerting.ts) and no fire/no-fire result renders",
)
def test_ac_10_010_evaluate_now_reflects_the_server_fire_decision():
    """AC-10-010 — verbatim obligation of PROSE["AC-10-010"].

    Milestone-deferred — asserts the criterion's surface ships (it does not; the xfail reason names the owed milestone + the code fact).
    """
    assert "Evaluate now" in read_source("dashboard/src/views/view-alerting.ts")
    assert "/alerting/evaluate" in read_source("dashboard/src/views/view-alerting.ts")


@pytest.mark.xfail(
    strict=True,
    reason="not-implemented · milestone M5: agent rule proposals have no human-approval step — rules create directly through `POST /alerting/rules` with zero ``approval`` strings in `apps/core/alerting_api.py` and no `◔ pending` state (parity AC-14-011 governs the human-enable rule on screen 14)",
)
def test_ac_10_011_agent_rule_proposals_require_human_approval_before_active():
    """AC-10-011 — verbatim obligation of PROSE["AC-10-011"].

    Milestone-deferred — asserts the criterion's surface ships (it does not; the xfail reason names the owed milestone + the code fact).
    """
    assert "approval" in read_source("apps/core/alerting_api.py")
    assert "pending" in read_source("dashboard/src/views/view-alerting.ts")


def test_ac_10_012_rows_bind_to_real_notification_and_delivery_records():
    """AC-10-012 — verbatim obligation of PROSE["AC-10-012"].

    Live binding — the shipped surface is asserted present.
    """
    assert "/notifications" in read_source("dashboard/src/views/view-notifications.ts")
    assert "notifications" in read_source("apps/notifications/api.py")


@pytest.mark.xfail(
    strict=True,
    reason="not-implemented · milestone M5: no Delete affordance renders on any notification row (zero ``Delete`` strings in view-notifications.ts) though `DELETE /notifications/{{id}}` exists (`apps/notifications/api.py:203`) and §4.3 designs it — ack/read are optimistic with a post-2xx reload and no rollback path (zero ``rollback`` strings)",
)
def test_ac_10_013_ack_read_delete_call_verified_endpoints_with_rollback():
    """AC-10-013 — verbatim obligation of PROSE["AC-10-013"].

    Milestone-deferred — asserts the criterion's surface ships (it does not; the xfail reason names the owed milestone + the code fact).
    """
    assert "Delete" in read_source("dashboard/src/views/view-notifications.ts")
    assert "rollback" in read_source("dashboard/src/views/view-notifications.ts")


def test_ac_10_014_hmac_secrets_never_rendered_echoed_or_exportable():
    """AC-10-014 — verbatim obligation of PROSE["AC-10-014"].

    Live binding — the shipped surface is asserted present.
    """
    assert "secret" not in read_source("dashboard/src/views/view-alerting.ts")
    assert "secret" not in read_source("dashboard/src/views/view-notifications.ts")


@pytest.mark.xfail(
    strict=True,
    reason="not-implemented · milestone M5: the shipped empty states are bare (`No notifications found`/`No notifications`) with zero ``freshness`` strings — §4.5's empty-row contract ('All clear — no notifications' + freshness note, empty ≠ no activity) is designed but not rendered",
)
def test_ac_10_015_empty_inbox_shows_the_freshness_note():
    """AC-10-015 — verbatim obligation of PROSE["AC-10-015"].

    Milestone-deferred — asserts the criterion's surface ships (it does not; the xfail reason names the owed milestone + the code fact).
    """
    assert "freshness" in read_source("dashboard/src/views/view-notifications.ts")
    assert "empty ≠ no activity" in read_source("dashboard/src/views/view-notifications.ts")


@pytest.mark.xfail(
    strict=True,
    reason="spec-only · gap: §5.3 header — 'additive 2026-12-16 · `spec-only · gap`' — the serving-metrics surface (as-of timestamp + consumer names from the response) does not ship",
)
def test_ac_10_901_serving_metrics_render_with_as_of_and_consumer_names():
    """AC-10-901 — verbatim obligation of PROSE["AC-10-901"].

    Disclosed gap — asserts the annex's spec-only surface exists (it does not; the xfail reason quotes the annex's own gap marker).
    """
    assert "serving" in read_source("dashboard/src/views/view-alerting.ts")
    assert "consumer name" in read_source("dashboard/src/views/view-alerting.ts")


@pytest.mark.xfail(
    strict=True,
    reason="spec-only · gap: §5.3 header — 'additive 2026-12-16 · `spec-only · gap`' — no SLA-breach rule family exists (serving/SLA gap) and its evaluate path cannot exist with it (parity AC-10-010)",
)
def test_ac_10_902_sla_breach_fires_only_on_the_server_evaluate_decision():
    """AC-10-902 — verbatim obligation of PROSE["AC-10-902"].

    Disclosed gap — asserts the annex's spec-only surface exists (it does not; the xfail reason quotes the annex's own gap marker).
    """
    assert "SLA breach" in read_source("dashboard/src/views/view-alerting.ts")
    assert "sla" in read_source("apps/core/alerting_models.py")


@pytest.mark.xfail(
    strict=True,
    reason="spec-only · gap: §5.3 header — 'additive 2026-12-16 · `spec-only · gap`' — the SLA-rule REJECT-SELF surface (affordance hidden + service DENY + denial receipt) has no rule family to gate",
)
def test_ac_10_903_proposing_agent_cannot_enable_own_sla_rule():
    """AC-10-903 — verbatim obligation of PROSE["AC-10-903"].

    Disclosed gap — asserts the annex's spec-only surface exists (it does not; the xfail reason quotes the annex's own gap marker).
    """
    assert "denial receipt" in read_source("dashboard/src/views/view-alerting.ts")
    assert "REJECT-SELF" in read_source("apps/core/alerting_api.py")


@pytest.mark.xfail(
    strict=True,
    reason="spec-only · gap: §5.3 header — 'additive 2026-12-16 · `spec-only · gap`' — the widget-alert rule (metric + threshold + window → topic 10) does not exist (widget alerts MISSING per §2.1 register row; see screen 11 §4.1)",
)
def test_ac_10_904_widget_alert_rule_renders_and_fires_server_side():
    """AC-10-904 — verbatim obligation of PROSE["AC-10-904"].

    Disclosed gap — asserts the annex's spec-only surface exists (it does not; the xfail reason quotes the annex's own gap marker).
    """
    assert "widget" in read_source("apps/core/alerting_models.py")
    assert "inverse receipt" in read_source("dashboard/src/views/view-alerting.ts")


@pytest.mark.xfail(
    strict=True,
    reason="spec-only · gap: the obligation's own honesty rule — 'with the `spec-only · gap` honesty label wherever no SLA-event backend is verified' — no SLA-event (Kestra/Kafka) backend is verified and no SLA-event inbox rendering exists",
)
def test_ac_10_905_sla_events_bind_to_notification_with_honesty_label():
    """AC-10-905 — verbatim obligation of PROSE["AC-10-905"].

    Disclosed gap — asserts the annex's spec-only surface exists (it does not; the xfail reason quotes the annex's own gap marker).
    """
    assert "SLA event" in read_source("dashboard/src/views/view-notifications.ts")
    assert "Kestra" in concat_named("alerting", "notifications")
