"""[R3] AC registry — screen 00 (Shell & navigation), AC-00-007…AC-00-012.

Bind the annex AC register (``docs/design/screens/00-shell-navigation.md``
§13) to the working tree. Red until the M0 shell work lands; never skipped,
never weakened. xfail only with an explicit ``spec-only · gap`` reason quoting
the annex's own gap marker.

Where an AC clause is a browser-render property ("without overflow", "visible
focus"), the matrix notes name the Playwright lane (PLAN-VV-02) that closes
it — the static contract asserted here is the strongest executable form in the
pytest harness, and the registry discloses the residual.
"""

from __future__ import annotations

import re

from . import ac_support as ac

# 00 §13 telemetry list — the events every shell action must emit.
TELEMETRY_EVENTS = (
    "voyant.shell.nav",
    "voyant.shell.palette_open",
    "voyant.shell.palette_command",
    "voyant.shell.tenant_switch",
    "voyant.shell.rail_message",
    "voyant.shell.rail_action",
    "voyant.shell.denied",
    "voyant.shell.degraded",
)


# ---------------------------------------------------------------------------
# AC-00-007 — "Every shell action in §13 telemetry appears in `/admin/audit`
# within 1 request (actor + tenant + route)."
# ---------------------------------------------------------------------------


def test_ac_00_007_all_shell_telemetry_events_emitted():
    sources = ac.concat_dashboard()
    missing = [name for name in TELEMETRY_EVENTS if name not in sources]
    assert not missing, (
        "AC-00-007: every shell action in the §13 telemetry list must be emitted; "
        f"missing events: {missing}"
    )


def test_ac_00_007_shell_actions_reach_audit_with_actor_tenant_route():
    sources = ac.concat_dashboard() + ac.read_source("apps/core/models.py")
    wired = "voyant.shell" in sources and re.search(
        r"actor[\s\S]{0,400}(tenant)[\s\S]{0,400}(route)", sources
    )
    assert wired, (
        "AC-00-007: shell telemetry must land in `/admin/audit` within 1 request with "
        "actor + tenant + route — the telemetry → audit wiring is not present yet"
    )


# ---------------------------------------------------------------------------
# AC-00-008 — "Dark/light themes use only named tokens from
# `docs/design/tokens/voyant-tokens.json`; zero raw hex in `dashboard/src`
# (gate: `scripts/verification/check_design_tokens.py`)."
# ---------------------------------------------------------------------------

# CSS hex color literals only (3/4/6/8 digits — `#10005`-shaped record ids do
# not match). Conservative literal scan: it may also catch string ids that are
# shaped exactly like hex colors, which still violates the zero-raw-hex rule's
# surface hygiene; the verdict direction is "zero", so any hit fails.
# AC-00-008 is measured by its named gate
# scripts/verification/check_design_tokens.py (registry `named_gate`) — the gate
# is the single scan implementation (raw hex + SSOT custom-prop derivation +
# projection drift); these tests assert its findings lists are empty. No
# duplicate scan logic here.
DESIGN_TOKEN_GATE = "check_design_tokens"


def test_ac_00_008_zero_raw_hex_in_dashboard_src():
    gate = ac.load_named_gate(DESIGN_TOKEN_GATE)
    findings = gate.raw_hex_findings()
    assert not findings, (
        "AC-00-008: zero raw hex in dashboard/src — use only named tokens from "
        f"docs/design/tokens/voyant-tokens.json. {len(findings)} finding line(s) "
        f"(file:line) — first: {findings[:5]}"
    )


def test_ac_00_008_theme_surfaces_derive_from_voyant_tokens():
    # Strict reading of "use only named tokens": every authored custom property
    # must be a generated --vy-* token or alias one, and the generated projection
    # must stay the exact SSOT name set — both are the named gate's checks.
    gate = ac.load_named_gate(DESIGN_TOKEN_GATE)
    props = gate.custom_prop_findings()
    assert not props, (
        "AC-00-008: themes must use only named tokens from voyant-tokens.json — every "
        f"custom property must be a generated --vy-* token or alias one. Offenders: {props}"
    )
    drift = gate.projection_findings()
    assert not drift, (
        "AC-00-008: dashboard/src/styles/generated/tokens.css must stay the exact "
        f"projection of docs/design/tokens/voyant-tokens.json. Drift: {drift}"
    )


# ---------------------------------------------------------------------------
# AC-00-009 — "Shell passes keyboard-only walkthrough (nav → canvas → rail →
# freeze path) with visible focus at every stop."
# ---------------------------------------------------------------------------


def test_ac_00_009_focus_ring_color_meets_3_1_contrast():
    # 00 §6: focus ring uses `theme.light.border-focus` with 3:1 contrast
    # (WCAG 2.4.11 / 1.4.11) — computed from the token SSOT here.
    ring = ac.token_value("theme.light.border-focus")
    assert isinstance(ring, str) and ring.startswith("#"), (
        f"AC-00-009: theme.light.border-focus must resolve to a color, got {ring!r}"
    )
    for surface in ("theme.light.surface-page", "theme.light.surface-card"):
        ratio = ac.contrast_ratio(ring, ac.token_value(surface))
        assert ratio >= 3.0, (
            f"AC-00-009: focus ring {ring} vs {surface} = {ratio:.2f}:1 — must be ≥ 3:1"
        )


def test_ac_00_009_focus_ring_at_least_2px_from_border_focus_token():
    sources = ac.concat_dashboard()
    widths = [int(w) for w in re.findall(r"(?:outline-width|outline):\s*(\d+)px", sources)] + [
        int(w) for w in re.findall(r"(?:focus:)?(?:ring|outline)-(\d+)\b", sources)
    ]
    assert any(w >= 2 for w in widths), (
        "AC-00-009: the visible focus ring must be ≥ 2 px (WCAG 2.4.11) — no focus "
        "outline ≥ 2px found in dashboard sources"
    )
    assert "border-focus" in sources, (
        "AC-00_009: the focus ring must draw from the theme.light.border-focus token"
    )


def test_ac_00_009_keyboard_walkthrough_stops_reachable():
    keyboard = ac.read_source("dashboard/src/lib/keyboard.ts")
    # The documented walkthrough is nav → canvas → rail → freeze; each stop's
    # keyboard entry is the 00 §6 map (⌘1…⌘5 · ⌘⇧P · ⌘⇧A · ⌘⇧F).
    assert ac.has_shortcut(keyboard, "1", ("meta",)), "nav stop: ⌘1 (00 §6 map)"
    assert ac.has_shortcut(keyboard, "p", ("meta", "shift")), (
        "canvas stop: ⌘⇧P (pause live streams on canvas, 00 §6)"
    )
    assert ac.has_shortcut(keyboard, "a", ("meta", "shift")), (
        "rail stop: ⌘⇧A (focus agent rail composer, 00 §6)"
    )
    assert ac.has_shortcut(keyboard, "f", ("meta", "shift")), (
        "freeze stop: ⌘⇧F (Global Freeze launcher → typed `FREEZE <tenant-id>`, 00 §6)"
    )


# ---------------------------------------------------------------------------
# AC-00-010 — "ES-EC locale renders without overflow at `layout.card-min-width`;
# IDs truncate middle with copy + full value in `title`."
# ---------------------------------------------------------------------------


def test_ac_00_010_es_ec_locale_present():
    i18n = ac.concat_named("i18n", "locale", "lang")
    assert i18n, "AC-00-010: ES-EC locale resources must exist in the dashboard (i18n module)"
    assert re.search(r"\bes[-_]EC\b|\bes_EC\b|['\"]es['\"]", i18n), (
        "AC-00-010: the ES-EC / Spanish-canonical locale must be registered "
        "(Pillar 9: Spanish canonical)"
    )


def test_ac_00_010_ids_truncate_middle_with_copy_and_title():
    sources = ac.concat_dashboard()
    middle_truncate = re.search(
        r"(truncateMiddle|middle_truncate|middleTruncate|truncate_middle)", sources
    ) or re.search(r"slice\([^)]*\)[\s\S]{0,80}(…|\.\.\.)[\s\S]{0,80}slice\(", sources)
    assert middle_truncate, (
        "AC-00-010: IDs must truncate middle — no middle-truncation implementation found "
        "in dashboard sources"
    )
    assert re.search(r"copy", sources, re.IGNORECASE), (
        "AC-00-010: truncated IDs must carry a copy button (full value copied)"
    )
    assert re.search(r"title=\{?", sources), (
        "AC-00-010: truncated IDs must expose the full value in `title`"
    )


# ---------------------------------------------------------------------------
# AC-00-011 — "Offline state shows last-sync timestamp and queues writes as
# \"pending review\" — zero silent retries."
# ---------------------------------------------------------------------------


def test_ac_00_011_offline_state_last_sync_and_pending_review():
    sources = ac.concat_dashboard()
    assert re.search(r"last[-_ ]?sync|lastSync|última sincronizaci[oó]n", sources, re.IGNORECASE), (
        "AC-00-011: the offline state must show the last-sync timestamp"
    )
    assert re.search(
        r"pending[ _-]?review|pendiente de revisi[oó]n|pendingReview", sources, re.IGNORECASE
    ), 'AC-00-011: offline writes must queue as "pending review"'
    assert re.search(r"offline|sin conexi[oó]n", sources, re.IGNORECASE), (
        "AC-00-011: the offline banner/state must exist (annex 00 §5 offline row)"
    )


# ---------------------------------------------------------------------------
# AC-00-012 — "The agent can never render `Freeze`-class or `write:settings`-
# class affordances as its own actions (agent-authored actions are visibly
# marked and approval-routed)."
# ---------------------------------------------------------------------------


def test_ac_00_012_agent_lane_excludes_freeze_and_write_settings():
    agent = ac.concat_named("agent", "rail", "fab")
    assert agent, "AC-00-012: agent-lane surfaces (rail / agent-fab) must exist"
    assert re.search(r"write:settings", agent) and re.search(
        r"(never|exclu|denied|hidden|forbidden|sin permiso|no disponible)", agent, re.IGNORECASE
    ), (
        "AC-00-012: `write:settings`-class affordances must never render as the agent's "
        "own actions — the agent lane must exclude them visibly (fail-closed)"
    )
    assert re.search(r"(request|solicitud|propose|propos|aproba|approval)", agent, re.IGNORECASE), (
        "AC-00-012: the agent lane may only REQUEST a freeze-class action "
        "(00 §3: the agent never freezes or lifts itself)"
    )


def test_ac_00_012_agent_authored_actions_marked_and_approval_routed():
    agent = ac.concat_named("agent", "rail", "fab", "approval")
    assert re.search(r"agent[-_ ]?authored|agent_authored|agente", agent, re.IGNORECASE), (
        "AC-00-012: agent-authored actions must be visibly marked"
    )
    assert re.search(r"approval", agent, re.IGNORECASE), (
        "AC-00-012: agent-authored actions must be approval-routed (the 14 queue item class path)"
    )
