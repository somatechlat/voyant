"""[R2] agent-ops — annex `24-agent-ops.md` AC register bindings (round-2 binding batch, 2026-12-16).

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

ANNEX = dict(annex_ac_records("docs/design/screens/24-agent-ops.md"))


@pytest.mark.xfail(
    strict=True,
    reason='spec-only · gap: 24 §10 — every module route is `spec-only · gap` (no backend API for this module; UI/REST surfaces); the spend ledger per-tool cost attribution is `spec-only · gap` until billing telemetry exists (24 §10)',
)
def test_ac_24_001_the_spend_ledger_renders_per_llm_configurabl():
    """AC-24-001 — verbatim obligation of ANNEX["AC-24-001"].

    The spend ledger renders per-LLM (configurable, System Settings) / per-agent / per-MCP-tool tokens, cost and budget bars; scanning the screen yields zero model-brand strings (VOY-UIUX-D-02).

    Disclosed gap — asserts the annex spec-only surface exists (it does not; the xfail reason quotes the annex own gap marker).
    """
    assert 'budget bars' in concat_named('agent-ops', 'ops', 'cost'), (
        f"AC-24-001: the criterion surface must render 'budget bars' — it does not")


@pytest.mark.xfail(
    strict=True,
    reason='spec-only · gap: 24 §10 — every module route is `spec-only · gap` (no backend API for this module; UI/REST surfaces) — the rate-limit surface (calls/min, burst, tokens/day + over-quota DENY) renders nowhere',
)
def test_ac_24_002_the_rate_limit_surface_renders_calls_min():
    """AC-24-002 — verbatim obligation of ANNEX["AC-24-002"].

    The rate-limit surface renders calls/min, burst and tokens/day per agent and an over-quota call is DENY'd fail-closed with a receipt — never degraded service.

    Disclosed gap — asserts the annex spec-only surface exists (it does not; the xfail reason quotes the annex own gap marker).
    """
    assert 'calls/min' in concat_named('agent-ops', 'ops', 'cost'), (
        f"AC-24-002: the criterion surface must render 'calls/min' — it does not")


@pytest.mark.xfail(
    strict=True,
    reason='spec-only · gap: 24 §10 — every module route is `spec-only · gap` (no backend API for this module; UI/REST surfaces) — the guardrail rows (allow/deny tool classes + egress) render nowhere',
)
def test_ac_24_003_guardrail_rows_render_allow_deny_tool_classe():
    """AC-24-003 — verbatim obligation of ANNEX["AC-24-003"].

    Guardrail rows render allow/deny tool classes + egress; a denied class or non-matching egress host is refused at the gateway with zero result leakage.

    Disclosed gap — asserts the annex spec-only surface exists (it does not; the xfail reason quotes the annex own gap marker).
    """
    assert 'allow/deny' in concat_named('agent-ops', 'ops', 'cost'), (
        f"AC-24-003: the criterion surface must render 'allow/deny' — it does not")


@pytest.mark.xfail(
    strict=True,
    reason='spec-only · gap: 24 §10 — every module route is `spec-only · gap` (no backend API for this module; UI/REST surfaces) — the on-behalf-of matrix renders nowhere',
)
def test_ac_24_004_the_on_behalf_of_matrix_shows_agent():
    """AC-24-004 — verbatim obligation of ANNEX["AC-24-004"].

    The on-behalf-of matrix shows agent→principal rows under user-level permissions, and `any agent → admin principal` renders DENY fail-closed.

    Disclosed gap — asserts the annex spec-only surface exists (it does not; the xfail reason quotes the annex own gap marker).
    """
    assert 'admin principal' in concat_named('agent-ops', 'ops', 'cost'), (
        f"AC-24-004: the criterion surface must render 'admin principal' — it does not")


@pytest.mark.xfail(
    strict=True,
    reason='spec-only · gap: 24 §10 — Runtime anomaly detector (prompt-injection / jailbreak / unusual access) is `spec-only · gap` (no runtime anomaly detection)',
)
def test_ac_24_005_the_standing_anomaly_feed_renders_prompt_inj():
    """AC-24-005 — verbatim obligation of ANNEX["AC-24-005"].

    The standing anomaly feed renders prompt-injection / jailbreak / unusual-access detections with severity + `Triage`; `Cerrar` / `Close anomaly` are human-only and the detecting agent sees no close affordance.

    Disclosed gap — asserts the annex spec-only surface exists (it does not; the xfail reason quotes the annex own gap marker).
    """
    assert 'Triage' in concat_named('agent-ops', 'ops', 'cost'), (
        f"AC-24-005: the criterion surface must render 'Triage' — it does not")


@pytest.mark.xfail(
    strict=True,
    reason='spec-only · gap: 24 §10 — every module route is `spec-only · gap` (no backend API for this module; UI/REST surfaces) — the ONE shared read-only trace-row component (O-06) renders nowhere',
)
def test_ac_24_006_the_trace_viewer_renders_every_mcp_call():
    """AC-24-006 — verbatim obligation of ANNEX["AC-24-006"].

    The trace viewer renders every MCP call through the ONE shared read-only trace-row component (O-06, §1.3) — verdict + policy ref, on-behalf-of principal, tokens/cost and receipt link (`r-8851 → ledger 15`) — with the same four fields on every embedding screen.

    Disclosed gap — asserts the annex spec-only surface exists (it does not; the xfail reason quotes the annex own gap marker).
    """
    assert 'r-8851' in concat_named('agent-ops', 'ops', 'cost'), (
        f"AC-24-006: the criterion surface must render 'r-8851' — it does not")


@pytest.mark.xfail(
    strict=True,
    reason='not-implemented · milestone M3 · PKG-A: the system-of-record catalog policy-class/charter columns and the `awaiting signal` state ship nowhere (screen 24 has no route — the tool sheet renders via `shell-tool-sheet`); the `80 tools verificados` catalog-count clause is asserted by the bound tool-mapping node',
)
def test_ac_24_007_the_system_of_record_catalog_lists_agents():
    """AC-24-007 — verbatim obligation of ANNEX["AC-24-007"].

    The system-of-record catalog lists agents, MCP servers and tools with policy classes and charter versions (`80 tools verificados`, §10), and durable/parked runs render `awaiting signal` as a first-class state — never silently queued.

    Milestone-deferred — asserts the criterion surface ships (it does not; the xfail reason names the owed milestone + the code fact).
    """
    assert 'awaiting signal' in concat_named('agent-ops', 'ops', 'cost'), (
        f"AC-24-007: the criterion surface must render 'awaiting signal' — it does not")


@pytest.mark.xfail(
    strict=True,
    reason='spec-only · gap: 24 §10 — every module route is `spec-only · gap` (no backend API for this module; UI/REST surfaces) — 24 policy mutations/closures write no receipts (the surfaces do not exist); the receipt spine itself ships (screen 15)',
)
def test_ac_24_009_every_policy_mutation_and_closure_writes_a():
    """AC-24-009 — verbatim obligation of ANNEX["AC-24-009"].

    Every policy mutation and closure writes a receipt with `audit_id` + before/after to ledger 15, and undo is a new receipt (forward-only).

    Disclosed gap — asserts the annex spec-only surface exists (it does not; the xfail reason quotes the annex own gap marker).
    """
    assert 'audit_id' in concat_named('agent-ops', 'ops', 'cost'), (
        f"AC-24-009: the criterion surface must render 'audit_id' — it does not")


@pytest.mark.xfail(
    strict=True,
    reason='spec-only · gap: 24 §10 — every module route is `spec-only · gap` (no backend API for this module; UI/REST surfaces) — the O-44 fail-closed banner + mutating-button disables render nowhere on this module (the shared law is proven under AC-00-003)',
)
def test_ac_24_010_policy_store_outage_renders_the_degraded_fai():
    """AC-24-010 — verbatim obligation of ANNEX["AC-24-010"].

    Policy-store outage renders the degraded fail-closed banner and disables every mutating button; no optimistic policy render occurs.

    Disclosed gap — asserts the annex spec-only surface exists (it does not; the xfail reason quotes the annex own gap marker).
    """
    assert 'data-voyant-unverified' in concat_named('agent-ops', 'ops', 'cost'), (
        f"AC-24-010: the criterion surface must render 'data-voyant-unverified' — it does not")


@pytest.mark.xfail(
    strict=True,
    reason='spec-only · gap: 24 §10 — every module route is `spec-only · gap` (no backend API for this module; UI/REST surfaces) — the hard-denial 403 card law is proven as the shared request-middleware contract (AC-00-002) but this module renders no surface to carry it',
)
def test_ac_24_011_jwt_x_tenant_id_mismatch_renders_the():
    """AC-24-011 — verbatim obligation of ANNEX["AC-24-011"].

    JWT↔`X-Tenant-ID` mismatch renders the hard 403 denial card with reason + request id and shows no data.

    Disclosed gap — asserts the annex spec-only surface exists (it does not; the xfail reason quotes the annex own gap marker).
    """
    assert 'requestId' in concat_named('agent-ops', 'ops', 'cost'), (
        f"AC-24-011: the criterion surface must render 'requestId' — it does not")


@pytest.mark.xfail(
    strict=True,
    reason='spec-only · gap: 24 §10 — WS live channel (feed/traces) is `spec-only · gap` — the dropped-WS → `Offline` badge-within-`motion.duration.slow` law has no channel to drop',
)
def test_ac_24_012_a_dropped_live_channel_sets_the_offline():
    """AC-24-012 — verbatim obligation of ANNEX["AC-24-012"].

    A dropped live channel sets the `Offline` badge within `motion.duration.slow`, disables mutations, and keeps the last trace readable with its capture timestamp.

    Disclosed gap — asserts the annex spec-only surface exists (it does not; the xfail reason quotes the annex own gap marker).
    """
    assert 'motion.duration.slow' in concat_named('agent-ops', 'ops', 'cost'), (
        f"AC-24-012: the criterion surface must render 'motion.duration.slow' — it does not")


@pytest.mark.xfail(
    strict=True,
    reason='spec-only · gap: 24 §10 — per-tool cost attribution is `spec-only · gap` until billing telemetry exists — never an estimate as measured',
)
def test_ac_24_013_every_spend_figure_on_01_00_kpis():
    """AC-24-013 — verbatim obligation of ANNEX["AC-24-013"].

    Every spend figure on `01`/`00` KPIs and `12` spend charts traces to this ledger (O-07); any surface without a ledger read renders `unavailable` — no independently composed spend number exists.

    Disclosed gap — asserts the annex spec-only surface exists (it does not; the xfail reason quotes the annex own gap marker).
    """
    assert 'per-tool' in concat_named('agent-ops', 'ops', 'cost'), (
        f"AC-24-013: the criterion surface must render 'per-tool' — it does not")


@pytest.mark.xfail(
    strict=True,
    reason='spec-only · gap: 24 §10 — every module route is `spec-only · gap` (no backend API for this module; UI/REST surfaces) — the trace→data-version lineage links render nowhere',
)
def test_ac_24_015_every_trace_row_links_to_the_data():
    """AC-24-015 — verbatim obligation of ANNEX["AC-24-015"].

    Every trace row links to the data version(s) its call read or wrote (trace→data-version lineage) and the link resolves to the lineage edge in ledger 15.

    Disclosed gap — asserts the annex spec-only surface exists (it does not; the xfail reason quotes the annex own gap marker).
    """
    assert 'data version' in concat_named('agent-ops', 'ops', 'cost'), (
        f"AC-24-015: the criterion surface must render 'data version' — it does not")

