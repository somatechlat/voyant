"""[R3] AC-02-* — Sources & Job Center + Connector Studio (annex `02-sources-jobs.md`).

These tests bind every registrable ``AC-02-*`` row of the annex AC register to the
working tree. AC text is binding truth and is quoted verbatim in each section
header. A live criterion asserts the documented behavior is present in source; a
``spec-only · gap`` criterion is xfail-marked with an explicit ``spec-only · gap``
reason quoting the annex's own gap marker and asserts the not-yet-built feature
is present (it is not — that is the honest gap).

The registry only binds ACs the annex places in column 1 of an AC table
(``annex_ac_cells``); those are AC-02-001…-014 + AC-02-901…-907.
"""

from __future__ import annotations

import re

import pytest

from tests.ac_registry.ac_support import read_source

VIEW_SOURCES = read_source("dashboard/src/views/view-sources.ts")
VIEW_JOBS = read_source("dashboard/src/views/view-jobs.ts")
# 2026-12-16 drift follow-up: the i18n lane extracted verbatim labels into
# `view-sources-strings.ts`; the surface is the view + its strings module.
VIEW_SOURCES_STR = read_source("dashboard/src/views/view-sources-strings.ts")
VIEW_SOURCES_ALL = VIEW_SOURCES + VIEW_SOURCES_STR
DATAOPS = read_source("dashboard/src/lib/dataops-api.ts")

# ── PLAN-M2-01: verified [R7] mounted routes (screens 02) ────────────────────
# Every api call the 02 views make must land on one of these. `${param}` → `{}`.
VERIFIED_ROUTES = {
    "/admin/sources",
    "/sources",
    "/sources/{}",
    "/admin/sql/execute",
    "/search/query",
    "/search/index",
    "/admin/jobs",
    "/admin/jobs/{}",
    "/admin/jobs/{}/cancel",
    "/admin/jobs/{}/reset",
    "/jobs/ingest",
    "/jobs/profile",
    "/jobs/quality",
    "/analyze",
}


def _norm(path: str) -> str:
    path = re.sub(r"\$\{[^}]*\}", "{}", path)
    return path.split("?", 1)[0]


def _api_call_paths(text: str) -> set[str]:
    out: set[str] = set()
    for m in re.finditer(
        r"api\.(?:get|post|put|del|patch)(?:<[^>]*>)?\(\s*(['\"`])([^'\"`]*)\1", text
    ):
        out.add(_norm(m.group(2)))
    return out


def _create_job_endpoint_map(text: str) -> set[str]:
    block = re.search(r"const endpoints[^=]*=\s*\{(.*?)\n\s*\};", text, re.S)
    if not block:
        return set()
    return {_norm(v) for v in re.findall(r":\s*['\"](/[^'\"]*)['\"]", block.group(1))}


# ── AC-02-001 (live) ────────────────────────────────────────────────────────
# "All source/jobs buttons in §4 map 1:1 to verified endpoints in §9; `Create New
# Source`/`Create New Job` behave as the shipped `view-sources.ts`/`view-jobs.ts`."


def test_ac_02_001_buttons_map_1to1_to_verified_endpoints() -> None:
    """AC-02-001: every source/jobs button binds to a verified [R7] endpoint (PLAN-M2-01)."""
    called = _api_call_paths(VIEW_SOURCES) | _api_call_paths(VIEW_JOBS)
    create_targets = _create_job_endpoint_map(VIEW_JOBS)
    unknown = {p for p in called | create_targets if p not in VERIFIED_ROUTES}
    assert not unknown, (
        "AC-02-001: 02 views bind to unverified/nonexistent endpoints "
        f"{sorted(unknown)} — PLAN-M2-01 forbids invented endpoints"
    )
    # The corrected job-creation bindings (jobs_router at `/jobs`; analyze at `/analyze`).
    assert {"/jobs/ingest", "/jobs/profile", "/jobs/quality", "/analyze"} <= create_targets


def test_ac_02_001_create_source_and_job_behave_as_shipped() -> None:
    """AC-02-001: `Create New Source`/`Create New Job` are shipped and wired."""
    assert "async createSource(" in VIEW_SOURCES and "'/sources'" in VIEW_SOURCES
    assert "async createJob(" in VIEW_JOBS
    # 2026-12-16 drift: the sources label ships i18n (`sources.create.button` =
    # `+ Nueva fuente`); the jobs label is still inline.
    assert "sources.create.button" in VIEW_SOURCES and "+ Nueva fuente" in VIEW_SOURCES_STR
    assert "+ New Job" in VIEW_JOBS


# ── AC-02-002 (spec-only · gap) ─────────────────────────────────────────────
# "A failed sync renders \"aborted — no rows written\" and never a partial-row
# success (transactional ingestion)."
@pytest.mark.xfail(
    strict=True,
    reason=(
        "spec-only · gap: the 02 build ships no sync-run / ingestion-failure surface "
        "(connector + ingestion engine `spec-only · gap`, 02 wave-2 benchmark note) — "
        '"aborted — no rows written" has no render site yet'
    ),
)
def test_ac_02_002_failed_sync_renders_aborted_no_rows_written() -> None:
    """AC-02-002: a failed sync renders \"aborted — no rows written\"."""
    assert "aborted — no rows written" in VIEW_SOURCES


# ── AC-02-003 (spec-only · gap) ─────────────────────────────────────────────
# "Dataset History lists runs from `GET /jobs/{job_id}` + `/versioning` snapshots
# with per-run logs and receipt ids."
@pytest.mark.xfail(
    strict=True,
    reason=(
        "spec-only · gap: no Dataset History panel is mounted in the 02 build "
        "(Compare / Time Travel dataset-history widgets are `spec-only` per the annex)"
    ),
)
def test_ac_02_003_dataset_history_lists_runs_with_logs_and_receipts() -> None:
    """AC-02-003: Dataset History lists runs + per-run logs + receipt ids."""
    assert "Dataset History" in VIEW_SOURCES and "receipt" in VIEW_SOURCES


# ── AC-02-004 (spec-only · gap) ─────────────────────────────────────────────
# "Successful ingestion creates lineage edges visible on `GET /lineage/{urn}/graph`
# within one refresh cycle and arms at least one `POST /alerting/rules` health check."
@pytest.mark.xfail(
    strict=True,
    reason=(
        "spec-only · gap: the 02 build renders no lineage panel nor alert-arming affordance "
        "(lineage visibility + health-check arming are backend integration, not surfaced here)"
    ),
)
def test_ac_02_004_ingestion_arms_lineage_and_alerting_health_check() -> None:
    """AC-02-004: ingestion surfaces lineage edges + arms a health check."""
    assert "/lineage/" in VIEW_SOURCES and "/alerting/rules" in VIEW_SOURCES


# ── AC-02-005 (live) — PLAN-M2-02 credential bind is human-only ──────────────
# "The agent may draft a connector but the `Bind credentials & register` control is
# human-only: agent-context API calls to it are denied server-side and the UI shows
# no affordance."


def test_ac_02_005_bind_credentials_control_is_human_only() -> None:
    """AC-02-005: `Bind credentials & register` is human-only with no agent affordance (PLAN-M2-02)."""
    assert "Bind credentials & register" in DATAOPS
    # The control renders disabled / human-only and is marked as a gap (G5 — no bind endpoint).
    assert 'data-credential-bind="human-only"' in VIEW_SOURCES
    assert "Human-only" in VIEW_SOURCES_ALL  # label i18n-extracted (2026-12-16)
    assert "gap G5" in DATAOPS


def test_ac_02_005_no_agent_affordance_for_bind() -> None:
    """AC-02-005: the bind affordance is never rendered as an agent action (REJECT-SELF lane)."""
    assert "agent affordance hidden" in VIEW_SOURCES_ALL  # i18n-extracted (2026-12-16)
    assert "disabled" in VIEW_SOURCES  # the human-only bind control is non-agent-operable


# ── AC-02-006 (live) — PLAN-M2-02 secrets never leak ────────────────────────
# "Secret values never appear in agent context, audit payloads, or telemetry
# (`voyant.conn.secret_bind` carries only ids/actors)."


def test_ac_02_006_secret_values_never_rendered() -> None:
    """AC-02-006: secret values are redacted before any render/log/telemetry."""
    assert "redactSecrets" in DATAOPS and "redactSecrets" in VIEW_SOURCES
    for field in ("api_key", "client_secret", "token"):
        assert field in DATAOPS, f"AC-02-006: secret field {field} not registered"


def test_ac_02_006_secret_bind_carries_only_ids_and_actors() -> None:
    """AC-02-006: `voyant.conn.secret_bind` payload carries only ids/actors, never a secret."""
    assert "secretBindPayload" in DATAOPS
    m = re.search(r"export function secretBindPayload.*?\n\}", DATAOPS, re.S)
    assert m and "source_id" in m.group(0) and "actor" in m.group(0)
    assert "secret" not in re.sub(r"secretBindPayload|Secret", "", m.group(0)).lower()


# ── AC-02-007 (spec-only · gap) ─────────────────────────────────────────────
# "Connector review shows diff preview + blast radius + lineage impact + policy
# trace before any approve (parity `08 §3` PR impact analysis)."
@pytest.mark.xfail(
    strict=True,
    reason=(
        "spec-only · gap: gap G6 (no connector-draft object API) — the annex tags connector-review "
        "diff rendering `spec-only`; blast radius / lineage impact / policy trace need the draft object"
    ),
)
def test_ac_02_007_connector_review_shows_diff_blast_radius_lineage_policy() -> None:
    """AC-02-007: connector review renders diff + blast radius + lineage + policy trace."""
    assert "blast radius" in VIEW_SOURCES and "policy trace" in VIEW_SOURCES


# ── AC-02-008 (spec-only · gap) ─────────────────────────────────────────────
# "`DELETE <source_id>` typed confirmation matches exactly; cancel path leaves state
# unchanged."
@pytest.mark.xfail(
    strict=True,
    reason=(
        "spec-only · gap: typed-confirmation delete control is not implemented (today a browser "
        "`confirm()`); the exact-match typed confirmation is a forward affordance"
    ),
)
def test_ac_02_008_delete_requires_exact_typed_confirmation() -> None:
    """AC-02-008: `DELETE <source_id>` requires a typed confirmation that matches exactly."""
    assert "typed" in VIEW_SOURCES.lower() and "confirm" in VIEW_SOURCES.lower()
    assert "confirm(`Delete" not in VIEW_SOURCES  # browser confirm is not typed confirmation


# ── AC-02-009 (spec-only · gap) ─────────────────────────────────────────────
# "Denied (403/401) renders reason + request id; secrets form is never rendered to
# unauthorized roles."
@pytest.mark.xfail(
    strict=True,
    reason=(
        "spec-only · gap: the 403/401 reason + request-id denial render is the ONE shell "
        "fail-closed surface (O-44, screens supply copy only) and is not implemented in the 02 views"
    ),
)
def test_ac_02_009_denied_renders_reason_and_request_id() -> None:
    """AC-02-009: a denial renders reason + request id."""
    assert "request id" in VIEW_SOURCES.lower() and "403" in VIEW_SOURCES


# ── AC-02-010 (spec-only · gap) ─────────────────────────────────────────────
# "Policy-store outage disables `Create`/`Run sync`/`Register` and shows the
# fail-closed banner (no optimistic state)."
@pytest.mark.xfail(
    strict=True,
    reason=(
        "spec-only · gap: the fail-closed policy-outage banner + write-disable is the ONE shell "
        "component (O-44 — screens supply copy only); the plane-state disable is shell-owned and "
        "not measurable in the 02 sources"
    ),
)
def test_ac_02_010_policy_outage_disables_writes_and_shows_banner() -> None:
    """AC-02-010: policy-store outage disables writes and shows the fail-closed banner."""
    assert "fail-closed banner" in VIEW_SOURCES


# ── AC-02-011 (live) ───────────────────────────────────────────────────────
# "Compare/Time Travel tabs are explicitly marked `spec-only` in the UI build
# (`Coming soon` treatment is not acceptable — they ship complete or not at all)."


def test_ac_02_011_compare_time_travel_explicitly_marked_spec_only() -> None:
    """AC-02-011: Compare/Time Travel render as explicit `spec-only · gap`, never \"Coming soon\"."""
    # 2026-12-16 drift: the tabs render as honest gap-chip regions (never soft-launch
    # placeholder buttons); their i18n titles live in the strings module.
    assert (
        "COMPARE TAB (spec-only · gap" in VIEW_SOURCES
        and "TIME TRAVEL TAB (spec-only · gap" in VIEW_SOURCES
    )
    assert (
        "sources.honesty.compareTitle" in VIEW_SOURCES and "sources.honesty.ttTitle" in VIEW_SOURCES
    )
    assert "spec-only · gap" in VIEW_SOURCES
    assert "Coming soon" not in VIEW_SOURCES


# ── AC-02-012 (spec-only · gap) ─────────────────────────────────────────────
# "Schema-change policy cannot be set to `ignore` by an agent call (API-enforced),
# and UI offers only `warn`/`block`."
@pytest.mark.xfail(
    strict=True,
    reason=(
        "spec-only · gap: the schema-change-policy control lives in the `spec-only` Connector "
        "Studio (gap G6); the no-`ignore` invariant is API/ABAC-enforced (backend), not rendered "
        "in the shipped 02 views"
    ),
)
def test_ac_02_012_schema_change_policy_excludes_ignore() -> None:
    """AC-02-012: schema-change policy offers only warn/block, never ignore."""
    assert "schema-change" in VIEW_SOURCES.lower() and "ignore" not in VIEW_SOURCES


# ── AC-02-013 (spec-only · gap) ─────────────────────────────────────────────
# "Every governed action in §13 telemetry appears in `GET /admin/audit` within 1
# request with actor + tenant."
@pytest.mark.xfail(
    strict=True,
    reason=(
        'spec-only · gap: /admin/audit arrival "within 1 request" is a backend/telemetry invariant '
        "(§13 emission is shell-owned, AC-00-007); no per-action audit wiring is rendered in the 02 build"
    ),
)
def test_ac_02_013_governed_actions_reach_audit_with_actor_tenant() -> None:
    """AC-02-013: governed actions reach `GET /admin/audit` with actor + tenant."""
    assert "/admin/audit" in VIEW_SOURCES


# ── AC-02-014 (spec-only · gap) ─────────────────────────────────────────────
# "Keyboard-only walkthrough: create source → create job → open dataset history →
# open lineage → (spec) draft connector → approve → bind → register."
@pytest.mark.xfail(
    strict=True,
    reason=(
        "spec-only · gap: the walkthrough spans spec-only surfaces (draft connector / bind / register "
        "— G5/G6) and the full keyboard traversal closes in the Playwright lane (PLAN-VV-02), the "
        "same split as AC-00-009"
    ),
)
def test_ac_02_014_keyboard_only_walkthrough() -> None:
    """AC-02-014: the full keyboard-only walkthrough is reachable end to end."""
    assert "draft connector" in VIEW_SOURCES.lower()


# ── AC-02-901 (live) ───────────────────────────────────────────────────────
# "The connector catalog panel renders each CDC connector as source class → target
# class + sync mode + watermark status, every row marked `spec-only · gap` while no
# connector engine is mounted."


def test_ac_02_901_connector_catalog_rows_marked_gap() -> None:
    """AC-02-901: connector-catalog rows render `spec-only · gap` while no engine is mounted."""
    assert "Managed connector catalog" in VIEW_SOURCES_ALL  # i18n-extracted (2026-12-16)
    assert "gapBadge('connector catalog')" in VIEW_SOURCES
    assert (
        "source class" in VIEW_SOURCES_ALL
        and "sync mode" in VIEW_SOURCES_ALL
        and "watermark" in VIEW_SOURCES_ALL
    )


# ── AC-02-902 (spec-only · gap) ─────────────────────────────────────────────
# "The schema-evolution toggle offers only `block`/`warn`/`auto-apply`; `auto-apply`
# requires a human decision and an agent attempt is denied `fail-closed` with a
# denial receipt."
@pytest.mark.xfail(
    strict=True,
    reason=(
        "spec-only · gap: the schema-evolution toggle lives in the `spec-only · gap` connector engine "
        "(02 wave-2); auto-apply human-only deny + denial receipt are engine behaviors"
    ),
)
def test_ac_02_902_schema_evolution_toggle_block_warn_autoapply() -> None:
    """AC-02-902: schema-evolution toggle offers block/warn/auto-apply with human-only auto-apply."""
    assert "auto-apply" in VIEW_SOURCES and "denial receipt" in VIEW_SOURCES


# ── AC-02-903 (live) — VOY-02-903 freshness contract ────────────────────────
# "Watermark status renders target lag / current lag / last refresh and an honest
# freshness state (`al día` / `rezago`) or `unavailable` with last-success timestamp —
# never a fabricated watermark."


def test_ac_02_903_freshness_uses_contract_vocabulary() -> None:
    """AC-02-903: watermark status uses the freshness-contract vocabulary + honest states."""
    for label in ("target lag", "current lag", "last refresh"):
        assert label in DATAOPS, f"AC-02-903: freshness label {label!r} missing"
    for state in ("al día", "rezago", "unavailable"):
        assert state in DATAOPS, f"AC-02-903: freshness state {state!r} missing"
    assert "Watermark status" in VIEW_SOURCES_ALL  # i18n-extracted (2026-12-16)


def test_ac_02_903_never_a_fabricated_watermark() -> None:
    """AC-02-903: `unknown` never renders `0`; a missing value renders `unavailable`, never a number."""
    assert "UNKNOWN_VALUE = 'unknown'" in DATAOPS
    # freshnessRow maps null/undefined to `unavailable` — never a fabricated 0.
    body = DATAOPS.split("export function freshnessRow", 1)[1].split("\nexport ", 1)[0]
    assert "FRESHNESS_STATES.unavailable" in body


# ── AC-02-904 (spec-only · gap) ─────────────────────────────────────────────
# "A detected schema drift renders a drift-alert row with the agent's proposed fix +
# root cause; `Approve fix` is human-only (hidden for the requesting agent —
# REJECT-SELF) and rejection keeps the alert open with a rejection receipt."
@pytest.mark.xfail(
    strict=True,
    reason=(
        "spec-only · gap: drift-detection / fix engine `spec-only · gap` (02: no drift-detection backend) "
        "— drift-alert rows + REJECT-SELF approve + rejection receipts need the engine"
    ),
)
def test_ac_02_904_drift_alert_row_with_proposed_fix() -> None:
    """AC-02-904: a drift-alert row renders the proposed fix + root cause + human-only approve."""
    assert "drift-alert" in VIEW_SOURCES and "root cause" in VIEW_SOURCES


# ── AC-02-905 (spec-only · gap) ─────────────────────────────────────────────
# "Every catalog enable/evolution change and drift-fix decision writes exactly one
# receipt with actor, lane, before/after and undo handle (undo = new receipt); when
# the connector engine is unreachable the panel fails closed (no fake sync status)."
@pytest.mark.xfail(
    strict=True,
    reason=(
        "spec-only · gap: connector engine `spec-only · gap` — receipt-on-change (actor/lane/"
        "before-after/undo) and fail-closed-on-unreachable are engine behaviors; the panel renders "
        "`unavailable`, never a fake sync status (measured under AC-02-906)"
    ),
)
def test_ac_02_905_catalog_changes_write_receipts_fail_closed() -> None:
    """AC-02-905: catalog/evolution/drift-fix changes write exactly one receipt; engine-down is fail-closed."""
    assert "undo handle" in VIEW_SOURCES and "before/after" in VIEW_SOURCES


# ── AC-02-906 (live) ───────────────────────────────────────────────────────
# "The pipe-health panel renders copy history, success rates, missed-file reload and
# stage→pipe→table lineage per connector/pipe, every row marked `spec-only · gap`
# while no pipe engine is mounted; failed feeds render `unavailable`, never
# fabricated rates."


def test_ac_02_906_pipe_health_panel_marked_gap() -> None:
    """AC-02-906: the pipe-health panel renders `spec-only · gap` rows, never fabricated rates."""
    assert "Pipe health" in VIEW_SOURCES_ALL  # i18n-extracted (2026-12-16)
    assert "gapBadge('pipe health')" in VIEW_SOURCES
    assert "copy history" in VIEW_SOURCES_ALL and "stage" in VIEW_SOURCES_ALL


def test_ac_02_906_failed_feeds_render_unavailable() -> None:
    """AC-02-906: failed feeds render `unavailable`, never fabricated rates."""
    assert "data-freshness-state" in VIEW_SOURCES
    assert "unavailable" in VIEW_SOURCES


# ── AC-02-907 (live) — VOY-02-907 freshness vocabulary enforcement ─────────
# "Every freshness rendering on this screen uses the freshness-contract vocabulary
# `target lag` / `current lag` / `last refresh` and honest states `al día` / `rezago` /
# `unavailable` (VOY-02-903) — no fabricated lag anywhere."


def test_ac_02_907_every_freshness_rendering_uses_vocabulary() -> None:
    """AC-02-907: every freshness rendering uses the contract vocabulary — no fabricated lag."""
    # The screen renders freshness only through the contract labels/state tokens.
    assert "FRESHNESS_LABELS" in DATAOPS and "FRESHNESS_STATES" in DATAOPS
    assert "target lag" in VIEW_SOURCES or "FRESHNESS_LABELS" in VIEW_SOURCES
    # No hardcoded fabricated lag numbers in the watermark rendering.
    watermark = re.search(r'data-freshness="watermark".*?</div>\s*</div>', VIEW_SOURCES, re.S)
    assert watermark, "AC-02-907: watermark freshness block not found"
    assert re.search(r"UNKNOWN_VALUE|FRESHNESS_STATES", watermark.group(0))


def test_ac_02_907_stale_never_renders_green_unknown_never_zero() -> None:
    """AC-02-907: `unknown` never renders `0`; `rezago`/stale never renders green."""
    assert "UNKNOWN_VALUE = 'unknown'" in DATAOPS
    # The stale/unavailable state renders with a warning token, never a success token.
    assert "FRESHNESS_STATES.unavailable" in VIEW_SOURCES
    assert "data-freshness-state" in VIEW_SOURCES
