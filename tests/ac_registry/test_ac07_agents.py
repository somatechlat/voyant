"""[R2] agents-mcp-capsules — annex `07-agents-mcp-capsules.md` AC register bindings (round-2 binding batch, 2026-12-16).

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
)

ANNEX = dict(annex_ac_records("docs/design/screens/07-agents-mcp-capsules.md"))


@pytest.mark.xfail(
    strict=True,
    reason="not-implemented · milestone M3 · PKG-A: the provenance/compile-time-policy publish refusal renders nowhere (zero `compile-time policy` strings anywhere, verified 2026-12-16)",
)
def test_ac_07_012_a_publish_with_incomplete_provenance_or_a():
    """AC-07-012 — verbatim obligation of ANNEX["AC-07-012"].

    A publish with incomplete provenance or a compile-time policy block (mask/RLS/class) is refused before execution with the blocking policy named — the refusal is a receipted DENY, never a runtime surprise.

    Milestone-deferred — asserts the criterion surface ships (it does not; the xfail reason names the owed milestone + the code fact).
    """
    assert "compile-time policy" in concat_dashboard(), (
        "AC-07-012: the criterion surface must render 'compile-time policy' — it does not"
    )


@pytest.mark.xfail(
    strict=True,
    reason="not-implemented · milestone M3 · PKG-A: no pre-flight risk-rating surface exists (zero `pre-flight`/`risk rating` strings anywhere, verified 2026-12-16)",
)
def test_ac_07_013_every_agent_plan_renders_a_pre_flight():
    """AC-07-013 — verbatim obligation of ANNEX["AC-07-013"].

    Every agent plan renders a pre-flight risk rating before `execute`; risky steps route to the approval gate and cannot execute unattended.

    Milestone-deferred — asserts the criterion surface ships (it does not; the xfail reason names the owed milestone + the code fact).
    """
    assert "pre-flight" in concat_dashboard(), (
        "AC-07-013: the criterion surface must render 'pre-flight' — it does not"
    )
    assert "risk rating" in concat_dashboard(), (
        "AC-07-013: the criterion surface must render 'risk rating' — it does not"
    )


@pytest.mark.xfail(
    strict=True,
    reason="not-implemented · milestone M3 · PKG-A: confirm-before-write (typed destructive phrase) ships nowhere (zero `confirm-before-write` strings in `tests/mcp_tools` + `apps/mcp`, verified 2026-12-16)",
)
def test_ac_07_014_write_class_tool_calls_require_confirm_befor():
    """AC-07-014 — verbatim obligation of ANNEX["AC-07-014"].

    Write-class tool calls require confirm-before-write (typed confirmation for destructive classes); an unconfirmed write never executes.

    Milestone-deferred — asserts the criterion surface ships (it does not; the xfail reason names the owed milestone + the code fact).
    """
    assert "confirm-before-write" in concat_dashboard(), (
        "AC-07-014: the criterion surface must render 'confirm-before-write' — it does not"
    )


@pytest.mark.xfail(
    strict=True,
    reason="not-implemented · milestone M3 · PKG-A: the ASK-class guardrail in-flight interrupt + hidden continue affordance render nowhere (zero `guardrail verdict` strings, verified 2026-12-16)",
)
def test_ac_07_015_an_ask_class_guardrail_verdict_interrupts_th():
    """AC-07-015 — verbatim obligation of ANNEX["AC-07-015"].

    An `ASK`-class guardrail verdict interrupts the run in-flight at that step and routes it to a human decision; the interrupted agent's own continue affordance is hidden and refused (REJECT-SELF, AC-AG-003).

    Milestone-deferred — asserts the criterion surface ships (it does not; the xfail reason names the owed milestone + the code fact).
    """
    assert "guardrail verdict" in concat_dashboard(), (
        "AC-07-015: the criterion surface must render 'guardrail verdict' — it does not"
    )


@pytest.mark.xfail(
    strict=True,
    reason="not-implemented · milestone M3 · PKG-A: the grant-change `/audit` retrieval + UI-receipt match render nowhere (no grant/revoke-receipt nodes exist in the whole test corpus — verified 2026-12-16)",
)
def test_ac_07_002_every_grant_change_is_retrievable_from_audit():
    """AC-07-002 — verbatim obligation of ANNEX["AC-07-002"].

    Every grant change is retrievable from `/audit` within 1 request and the UI receipt matches (`09 AC-AG-001`).

    Milestone-deferred — asserts the criterion surface ships (it does not; the xfail reason names the owed milestone + the code fact).
    """
    assert "revoke" in concat_named("audit"), (
        "AC-07-002: the criterion surface must render 'revoke' — it does not"
    )


@pytest.mark.xfail(
    strict=True,
    reason="not-implemented · milestone M3 · PKG-A: the cascade preview + typed confirmation render nowhere (zero `cascade` strings in the agent views, verified 2026-12-16)",
)
def test_ac_07_005_deleting_archiving_an_agent_shows_a_cascade():
    """AC-07-005 — verbatim obligation of ANNEX["AC-07-005"].

    Deleting/archiving an agent shows a cascade preview (sessions, grants, capsules) and typed confirmation; receipts persist after cascade (`09 AC-AG-002`).

    Milestone-deferred — asserts the criterion surface ships (it does not; the xfail reason names the owed milestone + the code fact).
    """
    assert "cascade" in concat_named("agents"), (
        "AC-07-005: the criterion surface must render 'cascade' — it does not"
    )


@pytest.mark.xfail(
    strict=True,
    reason="not-implemented · milestone M3 · PKG-A: the break-glass auto-expiry clock + reason + mandatory-review item render nowhere (zero `break-glass` strings in the agent views, verified 2026-12-16)",
)
def test_ac_07_007_break_glass_grants_show_a_live_auto():
    """AC-07-007 — verbatim obligation of ANNEX["AC-07-007"].

    Break-glass grants show a live auto-expiry clock, require a reason, and create an approval item for mandatory review.

    Milestone-deferred — asserts the criterion surface ships (it does not; the xfail reason names the owed milestone + the code fact).
    """
    assert "break-glass" in concat_named("agents", "capsul"), (
        "AC-07-007: the criterion surface must render 'break-glass' — it does not"
    )


@pytest.mark.xfail(
    strict=True,
    reason="not-implemented · milestone M3 · PKG-A: `POST /governance/abac/evaluate` ships nowhere (`/rls/check` + `/cell-security/check` do exist, verified 2026-12-16) and no effective-permission simulator surface renders",
)
def test_ac_07_008_the_effective_permission_simulator_s_before():
    """AC-07-008 — verbatim obligation of ANNEX["AC-07-008"].

    The effective-permission simulator's before/after diff equals what `POST /governance/abac/evaluate` (and `/rls/check`, `/cell-security/check`) return for the same subject.

    Milestone-deferred — asserts the criterion surface ships (it does not; the xfail reason names the owed milestone + the code fact).
    """
    assert "/governance/abac/evaluate" in concat_apps(), (
        "AC-07-008: the criterion surface must render '/governance/abac/evaluate' — it does not"
    )


@pytest.mark.xfail(
    strict=True,
    reason="not-implemented · milestone M3 · PKG-A: `DELETE /capsules/installed/{id}` and the `pending-approval` capsule-install grant-request render ship nowhere (verified 2026-12-16)",
)
def test_ac_07_009_capsule_install_renders_its_grant_requests_a():
    """AC-07-009 — verbatim obligation of ANNEX["AC-07-009"].

    Capsule install renders its grant requests as `pending-approval` items; uninstalled (`DELETE /capsules/installed/{id}`) revokes them.

    Milestone-deferred — asserts the criterion surface ships (it does not; the xfail reason names the owed milestone + the code fact).
    """
    assert "/capsules/installed" in concat_apps(), (
        "AC-07-009: the criterion surface must render '/capsules/installed' — it does not"
    )


@pytest.mark.xfail(
    strict=True,
    reason="not-implemented · milestone M3 · PKG-A: the per-state secret-masking law is unproven (no `redact` handling in the agent/mcp/capsule surfaces, verified 2026-12-16)",
)
def test_ac_07_010_secrets_credentials_never_appear_in_any_stat():
    """AC-07-010 — verbatim obligation of ANNEX["AC-07-010"].

    Secrets/credentials never appear in any state of this screen set, including policy traces and agent-rail proposals.

    Milestone-deferred — asserts the criterion surface ships (it does not; the xfail reason names the owed milestone + the code fact).
    """
    assert "redact" in concat_named("agents", "mcp", "capsul"), (
        "AC-07-010: the criterion surface must render 'redact' — it does not"
    )
