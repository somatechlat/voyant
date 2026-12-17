"""[R3] AC registry — screen 00 (Shell & navigation), AC-00-001…AC-00-006.

Every test quotes the binding acceptance criterion from the annex AC register
(``docs/design/screens/00-shell-navigation.md`` §13) and asserts that behavior
against the working tree. These tests are the spec: they stay red until the
M0 shell work lands and must never be skipped or weakened to go green. A test
may only be xfail-marked with an explicit ``spec-only · gap`` reason quoting
the annex's own gap marker.

Django-dependent contracts are imported inside the test body so the pure
source-contract tests stay runnable without the full app bootstrap.
"""

from __future__ import annotations

import re
from types import SimpleNamespace

import pytest
from ninja.errors import HttpError

from . import ac_support as ac

# ---------------------------------------------------------------------------
# AC-00-001 — "All 26 routes in `dashboard/src/main.ts` are reachable from the
# shell nav or palette; each renders under its deep-link URL on cold load."
# ---------------------------------------------------------------------------


def test_ac_00_001_main_ts_exposes_26_live_routes():
    routes = ac.main_ts_routes()
    assert len(routes) == 26, (
        f"AC-00-001: dashboard/src/main.ts shall hold 26 live routes, found {len(routes)}: {routes}"
    )


def test_ac_00_001_every_route_reachable_from_nav_or_palette():
    nav_or_palette = ac.concat_named("shell", "palette", "nav", "keyboard")
    missing = [route for route in ac.main_ts_routes() if route not in nav_or_palette]
    assert not missing, (
        "AC-00-001: every route must be reachable from the shell nav or the command "
        f"palette — unreachable today: {missing}"
    )


def test_ac_00_001_deep_link_cold_load_resolves_registered_route():
    source = ac.read_source("dashboard/src/lib/router.ts")
    set_routes = source[source.index("setRoutes(") :]
    set_routes = set_routes[: set_routes.index("navigate(")]
    assert "this.resolve();" in set_routes, (
        "AC-00-001: setRoutes() must resolve the deep-link URL on cold load (router.ts contract)"
    )
    assert "window.location.pathname" in source, (
        "AC-00-001: cold-load resolution must match window.location.pathname (router.ts contract)"
    )


# ---------------------------------------------------------------------------
# AC-00-002 — "JWT ↔ `X-Tenant-ID` mismatch renders the hard-denial state with
# reason and request id — never an empty table (`09 §1`)."
# ---------------------------------------------------------------------------


def test_ac_00_002_jwt_tenant_mismatch_is_403_with_reason():
    from apps.core.security.auth import User
    from apps.core.security.tenant_binding import bind_tenant

    user = User(
        user_id="u-1",
        email="u@example.com",
        username="u",
        tenant_id="tenant-a",
        realm="default",
        roles=[],
        permissions=[],
        token="jwt",
    )
    for enforced in (True, False):
        with pytest.raises(HttpError) as excinfo:
            bind_tenant(user, "tenant-b", token_present=True, enforced=enforced)
        error = excinfo.value
        assert error.status_code == 403, f"AC-00-002: mismatch must be 403, got {error.status_code}"
        assert "tenant-b" in error.message and "tenant-a" in error.message, (
            f"AC-00-002: the 403 must carry the reason (both tenant ids), got: {error.message!r}"
        )


def test_ac_00_002_request_id_propagates_on_denial():
    source = ac.read_source("apps/core/middleware.py")
    assert 'response["X-Request-ID"]' in source, (
        "AC-00-002: the denial must carry a request id — middleware propagates X-Request-ID"
    )
    assert "def get_request_id" in source, (
        "AC-00-002: request id must be resolvable for the denial card (get_request_id)"
    )


def test_ac_00_002_console_renders_hard_denial_state_never_empty_table():
    hits = []
    for rel, text in ac.dashboard_texts().items():
        carries_id = any(k in text for k in ("request_id", "requestId", "X-Request-ID"))
        carries_reason = any(k in text for k in ("reason", "detail"))
        if "403" in text and carries_id and carries_reason:
            hits.append(rel)
    assert hits, (
        "AC-00-002: a JWT ↔ X-Tenant-ID mismatch must render the hard-denial 403 card "
        "(reason + request id) — never an empty table and never substituted data "
        "(09 §1). No console surface renders that state yet."
    )


# ---------------------------------------------------------------------------
# AC-00-003 — "Policy-store outage renders the ONE shell fail-closed banner
# component (O-44 — screens supply copy only) and disables every write
# affordance; reads show \"unverified\" marking."
# ---------------------------------------------------------------------------


def test_ac_00_003_policy_store_outage_never_allows():
    from apps.governance import enforcement

    request = enforcement.AccessRequest(
        viewer=enforcement.Viewer(user_id="u1", permissions=("read:table:orders",)),
        resource=enforcement.ResourceRef("table", "orders"),
        action=enforcement.AccessAction.READ,
    )

    def _store_down(tenant_id: str):
        raise enforcement.PolicyStoreError("policy store unavailable")

    original = enforcement.load_policy_bundle
    enforcement.load_policy_bundle = _store_down  # noqa: SLF001 — module-global injection
    try:
        gate = enforcement.EnforcementGate(tenant_id="t1")
        with pytest.raises(enforcement.PolicyStoreError):
            gate.decide(request)
    finally:
        enforcement.load_policy_bundle = original
    # The store contract is fail-closed: an outage raises the denial path and
    # never silently resolves to ALLOW (enforcement.py fail-closed contract;
    # the M1 gate turns this into a DENY + denial receipt). No decision object
    # escapes the outage — asserted by the raises above.


def test_ac_00_003_one_failclosed_banner_disables_writes_marks_reads_unverified():
    banner_tags: list[str] = []
    banner_text: list[str] = []
    for rel, text in ac.dashboard_texts().items():
        for tag in re.findall(r"@customElement\(['\"]([^'\"]+)['\"]\)", text):
            if "fail" in tag and ("closed" in tag or "denied" in tag or "banner" in tag):
                banner_tags.append(tag)
                banner_text.append(text)
    assert len(set(banner_tags)) == 1, (
        "AC-00-003: exactly ONE shell fail-closed banner component (O-44 — screens "
        f"supply copy only) must exist; found {sorted(set(banner_tags))}"
    )
    joined = "\n".join(banner_text)
    assert "unverified" in joined, (
        'AC-00-003: reads under a policy-store outage must carry the "unverified" marking'
    )
    assert "disabled" in joined or "disable" in joined, (
        "AC-00-003: every write affordance must be disabled while the banner is up"
    )


# ---------------------------------------------------------------------------
# AC-00-004 — "⌘K opens the palette; `Freeze all agents` exists as a command —
# a launcher of `01`'s ONE freeze command id (O-01, no local freeze state
# machine) — and always reaches the typed confirmation `FREEZE <tenant-id>`
# (no single-stroke destructive)."
# ---------------------------------------------------------------------------


def test_ac_00_004_cmd_k_palette_offers_freeze_launcher():
    keyboard = ac.read_source("dashboard/src/lib/keyboard.ts")
    chrome = ac.concat_named("palette", "shell")
    assert ac.has_shortcut(keyboard, "k", ("meta",)), (
        "AC-00-004: ⌘K must open the palette (registerShortcut in keyboard.ts)"
    )
    assert "Freeze all agents" in chrome, (
        "AC-00-004: `Freeze all agents` must exist as a palette command — a launcher of "
        "01's ONE freeze command id (O-01: 00 holds no freeze state machine)"
    )


def test_ac_00_004_freeze_launcher_requires_typed_confirmation():
    chrome = ac.concat_named("palette", "shell")
    assert re.search(r"FREEZE", chrome), (
        "AC-00-004: the freeze path must reach the typed confirmation `FREEZE <tenant-id>`"
    )
    assert re.search(r"FREEZE\s", chrome), (
        "AC-00-004: the confirmation phrase must bind the tenant id (`FREEZE <tenant-id>`)"
    )
    assert re.search(r"confirm", chrome, re.IGNORECASE), (
        "AC-00-004: never a single-stroke destructive action — the launcher must reach a "
        "typed confirmation step"
    )


# ---------------------------------------------------------------------------
# AC-00-005 — "`?`, `Escape`, ⌘1–⌘5 behave exactly as
# `dashboard/src/lib/keyboard.ts` (regression guard)."
# ---------------------------------------------------------------------------


def test_ac_00_005_live_keymap_matches_keyboard_ts():
    keyboard = ac.read_source("dashboard/src/lib/keyboard.ts")
    # Regression guard for the ACTIVE map: 00 §6 "Live today" (the annex's
    # keymap-reconciliation rule keeps the shipped bindings authoritative until
    # the IA rebind lands; flipping this test is part of that rebind).
    assert ac.has_shortcut(keyboard, "?", ()), "? → keyboard shortcuts overlay (Help)"
    assert ac.has_shortcut(keyboard, "Escape", ()), "Escape → close modal/panel"
    assert "'voyant:escape'" in keyboard, "Escape dispatches `voyant:escape` (00 §6)"
    shipped = {
        "1": "/admin",
        "2": "/admin/ontology",
        "3": "/admin/sql",
        "4": "/admin/scraper",
        "5": "/admin/agents",
    }
    for key, route in shipped.items():
        assert ac.has_shortcut(keyboard, key, ("meta",)), f"⌘{key} must be registered"
        block = next(b for b in ac.shortcut_blocks(keyboard) if re.search(rf"key:\s*'{key}'", b))
        assert route in block, (
            f"AC-00-005: ⌘{key} must behave exactly as keyboard.ts (shipped binding → "
            f"{route}); drift from the active keymap breaks the regression guard"
        )


def test_ac_00_005_keymap_extension_chords_registered():
    keyboard = ac.read_source("dashboard/src/lib/keyboard.ts")
    # 00 §6 "Spec-only extensions … bind to registerShortcut", lead-adjudicated
    # binding: ⌘⇧A / ⌘⇧P / g-sequences → F-00-05 / AC-00-005.
    assert ac.has_shortcut(keyboard, "a", ("meta", "shift")), (
        "AC-00-005: ⌘⇧A must focus the agent rail composer (00 §6 spec-only extension row)"
    )
    assert ac.has_shortcut(keyboard, "p", ("meta", "shift")), (
        "AC-00-005: ⌘⇧P must pause live streams on canvas (00 §6 spec-only extension row)"
    )
    assert re.search(r"['\"]g['\"]", keyboard) and re.search(r"sequence|prefix", keyboard), (
        "AC-00-005: `g`-sequences (g then m / j / a → Mission Control / Jobs / Approvals, "
        "vim-style, input-safe) must be bound per 00 §6"
    )


def test_ac_00_005_help_overlay_lists_exactly_one_active_map():
    overlay = ac.concat_named("keyboard", "help", "shortcut", "palette")
    assert "getShortcuts()" in overlay, (
        "AC-00-005: the `?` overlay must list the shortcuts registry (the one active map)"
    )
    assert overlay.count("registerDefaultShortcuts") <= 1, (
        "AC-00-005: the `?` overlay must list exactly one active map — never both maps at once"
    )


# ---------------------------------------------------------------------------
# AC-00-006 — "The rail's tool list equals `GET /mcp-gateway/tools/list` exactly
# (no more, no fewer) — `AC-09-004` parity."
# ---------------------------------------------------------------------------


class _ToolManager:
    """Minimal stand-in for the MCP tool manager (test double for the registry)."""

    def __init__(self, names: tuple[str, ...]) -> None:
        self._names = names

    def list_tools(self):
        return [SimpleNamespace(name=n, description="tool", parameters={}) for n in self._names]

    def get_tool(self, name: str):
        for tool in self.list_tools():
            if tool.name == name:
                return tool
        return None


def test_ac_00_006_tool_list_is_permission_filtered_exactly():
    from apps.governance.enforcement import EnforcementGate, PolicyBundle
    from apps.governance.enforcement_types import Viewer
    from apps.mcp.discovery import ToolRegistry, filter_permitted, serialize_tools

    registry = ToolRegistry(tool_manager=_ToolManager(("tool-a", "tool-b")))
    gate = EnforcementGate(tenant_id="t1", bundle=PolicyBundle())

    none_viewer = Viewer(user_id="u1")  # no execute:tool:* grants
    outcome = filter_permitted(none_viewer, "t1", registry=registry, gate=gate)
    assert serialize_tools(outcome.tools) == [], (
        "AC-00-006: unpermitted tools must be invisible (fail-closed) — no more than the "
        "gate permits"
    )

    all_viewer = Viewer(user_id="u2", permissions=("*",))
    outcome = filter_permitted(all_viewer, "t1", registry=registry, gate=gate)
    names = [t["name"] for t in serialize_tools(outcome.tools)]
    assert names == ["tool-a", "tool-b"], (
        f"AC-00-006: the tool list must equal the registered catalog exactly — got {names}"
    )

    one_viewer = Viewer(user_id="u3", permissions=("execute:tool:tool-a",))
    outcome = filter_permitted(one_viewer, "t1", registry=registry, gate=gate)
    names = [t["name"] for t in serialize_tools(outcome.tools)]
    assert names == ["tool-a"], (
        f"AC-00-006: exactly the permitted tools, no more, no fewer — got {names}"
    )


def test_ac_00_006_rail_renders_tools_list_verbatim():
    rail = ac.concat_named("rail", "agent", "tool")
    assert "tools/list" in rail, (
        "AC-00-006: the agent rail's tool list must be bound to "
        "`GET /mcp-gateway/tools/list` and render it exactly (no local additions) — "
        "AC-09-004 parity"
    )
