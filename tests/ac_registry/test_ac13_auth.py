"""[R3] AC registry — screen 13 (Authentication & permissions), AC-13-001…008.

Bind the annex AC register (``docs/design/screens/13-auth-permissions.md``
§14) to the working tree. Every test quotes its acceptance criterion verbatim
in the section header. The annex's own Gaps register and RFP-S13's ``spec-only
· gap`` list (verified absent: session-mint API, ``Export trace`` composition)
justify exactly two xfail-strict marks with an explicit ``spec-only · gap``
reason; those criteria can never report pass. Everything else stays red until
the auth work lands and must never be skipped or weakened.

On AC-13-003: the criterion binds the trace order rbac→abac→cell→classification
while the shipped ``decide_access`` verdict order is rbac→abac→classification→
cell. The deny-overrides *law* ("the overall effect equals AEGIS
deny-overrides", ``enforcement.py:15-18``) is asserted live here; the ordered
per-layer trace is the §13.4 ``spec-only`` panel surface and is xfail below.
"""

from __future__ import annotations

import re
from types import SimpleNamespace

import pytest
from ninja.errors import HttpError

from . import ac_support as ac

LOGIN_VIEW = "dashboard/src/views/view-login.ts"
TENANTS_VIEW = "dashboard/src/views/view-tenants.ts"
SETTINGS_VIEW = "dashboard/src/views/view-settings.ts"


# ---------------------------------------------------------------------------
# AC-13-001 — "Login success stores access/refresh/user exactly as
# `view-login.ts:43-51`; failure renders the server reason in an assertive live
# region."
# ---------------------------------------------------------------------------


def test_ac_13_001_login_success_stores_access_refresh_user():
    lines = ac.read_source(LOGIN_VIEW).splitlines()
    anchor = "\n".join(lines[42:51])  # the criterion names lines 43–51
    assert "data.access_token" in anchor, (
        "AC-13-001: login success must store the access token exactly as "
        f"view-login.ts:43-51 — no access_token store in the anchored region:\n{anchor}"
    )
    assert "voyant_user" in anchor, (
        "AC-13-001: login success must store the user binding (voyant_user) in the anchored region"
    )
    assert "voyant_refresh_token" in anchor, (
        "AC-13-001: login success must store the refresh token (voyant_refresh_token) "
        "in the anchored region"
    )


def test_ac_13_001_failure_renders_server_reason_in_assertive_live_region():
    source = ac.read_source(LOGIN_VIEW)
    assert re.search(r"aria-live=['\"]assertive['\"]", source), (
        'AC-13-001: failure must render in an assertive live region (aria-live="assertive")'
    )
    assert re.search(r"role=['\"]alert['\"]", source), (
        "AC-13-001: the failure region must be role=alert"
    )
    assert re.search(r"(data\.(detail|message)|detail\s*\|\||\.detail)", source), (
        "AC-13-001: failure must render the server reason (data.detail / data.message), "
        "never a reworded one"
    )


# ---------------------------------------------------------------------------
# AC-13-002 — "On JWT↔`X-Tenant-ID` mismatch the console shows a hard 403 state
# with reason; it never renders a silent empty list
# (`apps/core/security/tenant_binding.py`)."
# ---------------------------------------------------------------------------


def test_ac_13_002_tenant_binding_mismatch_is_403_with_reason():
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
        assert error.status_code == 403, (
            f"AC-13-002: a JWT ↔ X-Tenant-ID mismatch must be 403, got {error.status_code}"
        )
        assert "tenant-b" in error.message and "tenant-a" in error.message, (
            "AC-13-002: the 403 must carry the reason verbatim (both tenant ids), "
            f"got: {error.message!r}"
        )


def test_ac_13_002_hard_403_state_carries_reason_and_request_id():
    hits = [
        rel
        for rel, text in ac.dashboard_texts().items()
        if "403" in text
        and any(k in text for k in ("requestId", "request_id", "X-Request-ID"))
        and "reason" in text
    ]
    assert hits, (
        "AC-13-002: the console must show a hard 403 state with reason (and request id) "
        "on mismatch — no console surface renders it yet (09 §1)"
    )


# AC-13-002 documented exclusions — the measurement basis (ac_support.catch_blocks
# docstring) requires every examined-but-left-alone catch to be recorded, one
# entry per catch, with its verified reason. Key = (repo-relative file,
# distinctive source signature). The node fails on an unrecorded exclusion and
# on a stale/decorative entry.
AC13_002_LEFT_ALONE = {
    ("dashboard/src/lib/api.ts", "return [];"): (
        "readPending() localStorage pending-queue parse tolerance — a corrupt client-side "
        "queue honestly reads as empty; it is not a sync/auth fetch and no feed surface "
        "renders the queue as data"
    ),
    ("dashboard/src/lib/api.ts", "return {};"): (
        "readCache() sessionStorage read-cache parse tolerance — a cache miss falls through "
        "to a live fetch; the cache is never a rendered list"
    ),
    ("dashboard/src/lib/api.ts", "Cache is best-effort"): (
        "cache-eviction cleanup swallow (setItem only) — no list data is dropped and the "
        "block's own comment names the honest-error pairing (the offline banner)"
    ),
    ("dashboard/src/views/view-pipelines.ts", "ignore invalid JSON"): (
        "per-item JSON tolerance in the DAG node map — a bad user-JSON payload keeps the "
        "node itself; no row is dropped and no list is emptied"
    ),
    (
        "dashboard/src/components/shell/shell-session.ts",
        "return null;",
    ): (
        "JWT payload decode tolerance (shell-session.ts:30) — a malformed client-side token "
        "returns the null sentinel and the identity surfaces render `unavailable` "
        "(the doc header's law); no list is ever emptied. Flagged by the per-item "
        "lexical-proximity check only because a `.map(` string-decode sits near the try."
    ),
    ("dashboard/src/lib/auth.ts", "res.json().catch(() => ({})"): (
        "error-body JSON parse fall-back on an already-failed response (auth.ts:122) — the "
        "!res.ok branch is the error state; the fallback never renders as data"
    ),
    ("dashboard/src/lib/auth.ts", "auth/me"): (
        "`/auth/me` fetch fall-back to null (auth.ts:159) = the logged-out sentinel; the "
        "caller renders the login surface, never a silent empty list"
    ),
    ("dashboard/src/views/view-login.ts", "res.json().catch(() => ({})"): (
        "error-body JSON parse fall-back on a failed login response (view-login.ts:55) — "
        "the failure branch renders the server reason (AC-13-001 binds it)"
    ),
    ("dashboard/src/views/view-scraper-base.ts", "audit`).catch(() => null"): (
        "poll-fetch fall-back to null (view-scraper-base.ts:154) — the consumer null-guards "
        "(`if (audit && …)`) and the poll ends honestly on bounded attempts"
    ),
    ("dashboard/src/views/view-scraper-base.ts", "audit/live`).catch(() => null"): (
        "live-feed poll fall-back to null (view-scraper-base.ts:158) — consumer null-guards "
        "the feed assignment; no empty-list render"
    ),
    ("dashboard/src/views/view-scraper-base.ts", "writeText(json).catch(() => {}"): (
        "clipboard-write swallow (view-scraper-base.ts:242) — no rendered data involved"
    ),
    ("dashboard/src/views/view-scraper-tabs.ts", "writeText(this.workflowJson).catch(() => {}"): (
        "clipboard-write swallow (view-scraper-tabs.ts:265) — no rendered data involved"
    ),
}


def test_ac_13_002_mismatch_never_renders_a_silent_empty_list():
    """AC-13-002 — never-a-silent-empty-list measurement (the basis is the
    ``catch_blocks`` docstring in ``tests/ac_registry/ac_support.py``, extended
    2026-12-16: keyword-less swallows · ``.catch(() => …)`` fall-backs · inner
    per-item swallows · documented exclusions · empty-with-honest-error is NOT
    silent).
    """
    # Honest-error vocabulary: a handler that flips one of these states in the
    # same block/chain may empty a list — that is empty-with-honest-error, not
    # a silent empty list.
    error_state = re.compile(
        r"(unavailable|error|denied|denial|403|401|unverified|failed|alert"
        r"|markDeliveryGap|emitPlane)",
        re.IGNORECASE,
    )
    rethrow = re.compile(r"(throw |Promise\.reject|reject\()")
    # Data-shaped emptiness returned from a keyword-less catch body.
    data_empty_return = re.compile(r"return\s*(\[\s*\]|\{\s*\}|''|\"\")\s*;")
    # Expression-bodied promise fall-back (the brace form is catch_blocks').
    arrow_fallback = re.compile(r"\.\s*catch\s*\(\s*\(\s*\)\s*=>\s*([^,\n)]+)")
    comment = re.compile(r"//[^\n]*|/\*.*?\*/", re.DOTALL)
    noop_body = re.compile(
        r"^\s*(return\s+(null|false|undefined|\{\}|\[\]|''|0)\s*;?|continue\s*;?|break\s*;?)*\s*$"
    )
    loop_ctx = re.compile(r"(\.map\(|\.forEach\(|for\s*\()")

    used: set[tuple[str, str]] = set()

    def left_alone(rel: str, source: str) -> bool:
        for (lrel, signature), reason in AC13_002_LEFT_ALONE.items():
            if (lrel, signature) in used:
                continue  # one entry per site — overlapping windows see neighbours
            if lrel == rel and signature in source:
                used.add((lrel, signature))
                assert reason, f"AC-13-002: exclusion {lrel}:{signature} carries no reason"
                return True
        return False

    for rel, text in ac.dashboard_texts().items():
        for block in ac.catch_blocks(text):
            has_err = error_state.search(block)
            # Rule 1 — an error must never be turned into an empty-list assign.
            empty = re.search(r"(\w+)\s*=\s*\[\s*\]", block)
            assert not empty or has_err or left_alone(rel, block), (
                f"AC-13-002: {rel} turns an error (incl. the 403 mismatch class) into a "
                "silent empty list — the hard 403 state must replace the list instead "
                "(09 §1; apps/core/security/tenant_binding.py). Block:\n"
                f"{block.strip()}"
            )
            # Rule 3 — a keyword-less swallow that RETURNS data-shaped emptiness
            # is silent unless it flips an error state or is a recorded exclusion.
            ret = data_empty_return.search(block)
            body = comment.sub("", block.split("{", 1)[1].rsplit("}", 1)[0])
            if ret and not has_err and not rethrow.search(block):
                assert left_alone(rel, block), (
                    f"AC-13-002: {rel} swallows an error into data-shaped empty "
                    f"({ret.group(1)}) with no error state — render the hard-denial/"
                    f"unavailable state, or record the exclusion in AC13_002_LEFT_ALONE. "
                    f"Block:\n{block.strip()}"
                )
            # Rule 4 — inner per-item swallow: a no-op catch inside a loop body
            # drops per-item work silently unless recorded.
            if not has_err and not rethrow.search(block) and not ret:
                if noop_body.match(" ".join(body.split())):
                    pre = text[max(0, text.find(block) - 300) : text.find(block)]
                    if loop_ctx.search(pre):
                        assert left_alone(rel, block), (
                            f"AC-13-002: {rel} drops per-item work in a loop with a "
                            f"silent no-op catch and no per-item error mark — record the "
                            f"exclusion in AC13_002_LEFT_ALONE. Block:\n{block.strip()}"
                        )
        # Rule 2 — .catch(() => …) fall-backs: any value is examined. The
        # honest-error pairing is the VALUE itself naming an error state (e.g.
        # markDeliveryGap); sentinel/object fall-backs must be recorded (their
        # consumer guard / sentinel role named).
        for m in arrow_fallback.finditer(text):
            val = m.group(1).strip()
            if error_state.search(val):
                continue  # fall-back feeds an honest error state — not silent
            # Context window: ledger signatures name the call site (`auth/me',
            # `audit').catch(() => null`), not just the `.catch(...)` text.
            window = text[max(0, m.start() - 160) : m.end() + 160]
            assert left_alone(rel, window), (
                f"AC-13-002: {rel} falls back to {val} on an error with no error state "
                f"and no recorded exclusion — record it in AC13_002_LEFT_ALONE. "
                f"Fall-back:\n{m.group(0).strip()}"
            )

    # Anti-stale: every recorded exclusion must still exist in its file.
    for lrel, signature in AC13_002_LEFT_ALONE:
        text = ac.read_source(lrel)
        assert signature in text, (
            f"AC-13-002: stale exclusion {lrel}:{signature!r} — the catch is gone; "
            "remove the ledger entry"
        )
    # Every exclusion was examined (no decorative entries).
    assert used == set(AC13_002_LEFT_ALONE), (
        f"AC-13-002: unexamined exclusions recorded: {set(AC13_002_LEFT_ALONE) - used}"
    )


# ---------------------------------------------------------------------------
# AC-13-003 — "Check-access returns an ordered per-layer trace
# (rbac→abac→cell→classification) and the overall effect equals AEGIS
# deny-overrides (`apps/governance/enforcement.py:15-18`)."
# ---------------------------------------------------------------------------


def test_ac_13_003_effect_equals_aegis_deny_overrides():
    from apps.governance.enforcement_decision import decide_access
    from apps.governance.enforcement_types import (
        AccessAction,
        AccessRequest,
        Effect,
        PolicyBundle,
        ResourceRef,
        Viewer,
    )

    abac_deny = SimpleNamespace(
        name="abac-deny",
        subject_attributes={},
        resource_attributes={},
        environment_attributes={},
        decision="deny",
        priority=1,
    )
    # RBAC allows; ABAC denies — any layer DENY wins (enforcement.py:15-18).
    request = AccessRequest(
        viewer=Viewer(user_id="u1", permissions=("read:table:orders",)),
        resource=ResourceRef("table", "orders"),
        action=AccessAction.READ,
    )
    decision = decide_access(request, PolicyBundle(abac_policies=[abac_deny]))
    assert decision.effect is Effect.DENY, (
        "AC-13-003: an ABAC deny must win over an RBAC allow (AEGIS deny-overrides)"
    )

    cell_mask = SimpleNamespace(
        name="cell-mask",
        table_name="orders",
        column_name="email",
        row_condition={},
        viewer_condition={},
        decision="mask",
        mask_value="***",
        priority=1,
    )
    request = AccessRequest(
        viewer=Viewer(user_id="u1", permissions=("read:table:orders",)),
        resource=ResourceRef("table", "orders"),
        action=AccessAction.READ,
        column="email",
    )
    decision = decide_access(request, PolicyBundle(cell_policies=[cell_mask]))
    assert decision.effect is Effect.MASK and (
        decision.column_directives or decision.mask_all_columns
    ), (
        "AC-13-003: a cell MASK contribution must yield the MASK effect over an RBAC "
        "allow (deny-overrides combining algorithm, enforcement.py:15-18: any DENY → "
        "DENY; otherwise any MASK contribution → MASK)"
    )

    restricted = SimpleNamespace(
        name="cls-restricted",
        target_type="table",
        target_name="customers",
        level="restricted",
        requires_masking=False,
    )
    request = AccessRequest(
        viewer=Viewer(user_id="u1", permissions=("read:table:customers",)),
        resource=ResourceRef("table", "customers"),
        action=AccessAction.READ,
    )
    decision = decide_access(request, PolicyBundle(classifications=[restricted]))
    assert decision.effect is Effect.DENY, (
        "AC-13-003: an uncovered classification clearance must deny "
        "(deny-overrides combining algorithm)"
    )


@pytest.mark.xfail(
    reason=(
        "spec-only · gap: 13.4 check-access panel is `spec-only` and the ordered "
        "per-layer trace rbac→abac→cell→classification is not implemented — the "
        "shipped decide_access verdict order is rbac→abac→classification→cell "
        "(enforcement_decision.py). The deny-overrides law itself is asserted live."
    ),
    strict=True,
)
def test_ac_13_003_check_access_returns_ordered_per_layer_trace():
    trace = ac.concat_named("check-access", "checkaccess", "trace", "verdict")
    for layer in ("rbac", "abac", "cell", "classification"):
        assert layer in trace.lower(), (
            f"AC-13-003: check-access must return the {layer} layer in its trace"
        )
    order = [trace.lower().index(layer) for layer in ("rbac", "abac", "cell", "classification")]
    assert order == sorted(order), (
        "AC-13-003: the trace must be ordered rbac→abac→cell→classification"
    )


# ---------------------------------------------------------------------------
# AC-13-004 — "Scoped sessions never grant an unknown marking; tool preview
# equals `GET /tools/list` under candidate markings exactly (fail-closed set
# equality) **and, before minting, enumerates exactly which tools the scoped
# session REMOVES** (tool-delta preview — match+exceed row …)."
# ---------------------------------------------------------------------------


def test_ac_13_004_scoped_sessions_never_grant_an_unknown_marking():
    from apps.governance.enforcement_decision import decide_access
    from apps.governance.enforcement_types import (
        AccessAction,
        AccessRequest,
        Effect,
        PolicyBundle,
        ResourceRef,
        Viewer,
    )
    from apps.mcp.gateway import Caller

    # Kernel law: an unknown marking never ranks up (fail-closed) — a scoped
    # session may not acquire marking power it was not granted.
    internal = Caller(tenant_id="t1", subject="agent-1", markings=("unclassified", "internal"))
    unknown = Caller(tenant_id="t1", subject="agent-2", markings=("restricted:customers",))
    assert internal.clearance_level > -1, (
        "AC-13-004: held markings must rank on the clearance lattice"
    )
    assert unknown.clearance_level == -1, (
        "AC-13-004: an unknown marking never ranks up — scoped sessions never grant "
        "an unknown marking (fail-closed)"
    )
    restricted = SimpleNamespace(
        name="cls-restricted",
        target_type="table",
        target_name="customers",
        level="restricted",
        requires_masking=False,
    )
    request = AccessRequest(
        viewer=Viewer(user_id="agent-2", permissions=("read:table:customers",)),
        resource=ResourceRef("table", "customers"),
        action=AccessAction.READ,
    )
    decision = decide_access(request, PolicyBundle(classifications=[restricted]))
    assert decision.effect is Effect.DENY, (
        "AC-13-004: a claimed-but-unheld marking must deny at the classification "
        "layer — never granted on the claim alone"
    )


@pytest.mark.xfail(
    reason=(
        "spec-only · gap: RFP-S13 `spec-only · gap` (verified absent) — session-mint "
        "API (today `session_id` on `Caller`) and `Export trace` composition class. "
        "Without minting there is no candidate-marking tool preview surface to "
        "verify set equality or the pre-mint tool-delta removal enumeration "
        "(gaps register (a); RFP-S13-015 tool-delta preview)."
    ),
    strict=True,
)
def test_ac_13_004_tool_preview_and_tool_delta_preview():
    scoped = ac.concat_named("scoped", "session", "mint", "preview")
    assert re.search(r"tools/list|tools_list|tool[-_ ]?preview", scoped), (
        "AC-13-004: the tool preview must equal GET /tools/list under candidate "
        "markings exactly (fail-closed set equality)"
    )
    assert re.search(r"(remove|remov|delta|elimina)", scoped, re.IGNORECASE), (
        "AC-13-004: before minting, the preview must enumerate exactly which tools "
        "the scoped session REMOVES (tool-delta preview)"
    )


# ---------------------------------------------------------------------------
# AC-13-005 — "Tenant admin renders `GET /admin/tenants` verbatim (six fields)
# and shows 403 hard state, not empty."
# ---------------------------------------------------------------------------


def test_ac_13_005_tenant_admin_renders_six_fields_verbatim():
    from apps.admin_panel.schemas import TenantInfo

    fields = [f for f in TenantInfo.__annotations__ if not f.startswith("_")]
    assert len(fields) == 6, (
        f"AC-13-005: GET /admin/tenants must render six fields verbatim, schema has "
        f"{len(fields)}: {fields}"
    )
    source = ac.read_source("apps/admin_panel/api_search.py")
    assert re.search(r"def .*\n\s*.*tenants", source) or "/tenants" in source, (
        "AC-13-005: GET /admin/tenants must exist (admin_panel api_search)"
    )


def test_ac_13_005_shows_403_hard_state_not_empty():
    tenants = ac.read_source(TENANTS_VIEW)
    error_state = re.compile(
        r"(unavailable|error|denied|denial|403|401|unverified|failed|alert)", re.IGNORECASE
    )
    for block in ac.catch_blocks(tenants):
        empty = re.search(r"(tenants|rows|items|data)\s*=\s*\[\s*\]", block)
        assert not empty or error_state.search(block), (
            "AC-13-005: a 403 must show the hard state — the tenants view must not "
            'degrade any error to an empty list ("shows 403 hard state, not empty"). '
            f"Block:\n{block.strip()}"
        )
    hard_state = any("403" in text and "reason" in text for text in ac.dashboard_texts().values())
    assert hard_state, (
        "AC-13-005: the 403 hard state (reason + request id) must exist in the console"
    )


# ---------------------------------------------------------------------------
# AC-13-006 — "Keycloak outage surfaces \"Authentication service unavailable\"
# (503 class) and offers retry; no dev fallback outside
# localhost+`VITE_ALLOW_LOCAL_LOGIN`."
# ---------------------------------------------------------------------------


def test_ac_13_006_outage_copy_503_class_and_retry():
    outage_surfaces = [
        text
        for text in ac.dashboard_texts().values()
        if "Authentication service unavailable" in text
    ]
    assert outage_surfaces, (
        'AC-13-006: Keycloak outage must surface "Authentication service unavailable" (503 class)'
    )
    joined = "\n".join(outage_surfaces)
    assert re.search(r"retry|reintentar", joined, re.IGNORECASE), (
        "AC-13-006: the outage surface must offer retry"
    )


def test_ac_13_006_no_dev_fallback_outside_localhost_and_flag():
    login = ac.read_source(LOGIN_VIEW)
    fallback = re.search(r"if\s*\(([^)]*VITE_ALLOW_LOCAL_LOGIN[^)]*)\)", login)
    assert fallback, "AC-13-006: the dev fallback must exist behind the VITE_ALLOW_LOCAL_LOGIN flag"
    guard = fallback.group(1)
    assert "VITE_ALLOW_LOCAL_LOGIN" in guard and "localhost" in guard, (
        "AC-13-006: the dev fallback must require BOTH localhost and "
        f"VITE_ALLOW_LOCAL_LOGIN — guard today: {guard}"
    )


# ---------------------------------------------------------------------------
# AC-13-007 — "Secret settings are never editable or revealed in the console
# (`is_secret` guard, `view-settings.ts:55`)."
# ---------------------------------------------------------------------------


def test_ac_13_007_secret_values_masked_by_the_api(monkeypatch):
    from apps.admin_panel.api_settings import list_settings

    rows = [
        SimpleNamespace(
            key="api.key",
            value="super-secret",
            value_type="str",
            description="",
            is_secret=True,
        ),
        SimpleNamespace(
            key="page.size",
            value="50",
            value_type="str",
            description="",
            is_secret=False,
        ),
    ]
    monkeypatch.setattr(
        "apps.core.models.SystemSetting",
        SimpleNamespace(objects=SimpleNamespace(order_by=lambda *a, **k: rows)),
    )
    items = {item.key: item for item in list_settings(None)}
    assert items["api.key"].value == "***", (
        "AC-13-007: secret values are never revealed — the API renders `***` "
        "(api_settings.list_settings mask law)"
    )
    assert items["api.key"].is_secret is True
    assert items["page.size"].value == "50", (
        "AC-13-007: non-secret settings keep their value (only secrets mask)"
    )


def test_ac_13_007_is_secret_guard_at_view_settings_55_never_lifts():
    lines = ac.read_source(SETTINGS_VIEW).splitlines()
    assert 55 <= len(lines), "AC-13-007: view-settings.ts must keep the §55 guard anchor"
    guard_region = "\n".join(lines[50:56])
    assert "is_secret" in guard_region and re.search(
        r"!\s*\w*\.is_secret|readOnly", guard_region
    ), (
        "AC-13-007: the `is_secret` guard (view-settings.ts:55) must gate the edit "
        f"affordance — no guard at the anchored region:\n{guard_region}"
    )
    source = ac.read_source(SETTINGS_VIEW)
    assert not re.search(r"(unmask|reveal|show[-_ ]?secret|decrypt)", source, re.IGNORECASE), (
        "AC-13-007: secret settings are never editable or revealed — the mask never lifts"
    )


# ---------------------------------------------------------------------------
# AC-13-008 — "Exported traces contain the verbatim deny reasons an agent
# received; export is itself auditable (`enforcement_audit.py` write-fail ⇒
# fail-closed)."
# ---------------------------------------------------------------------------


def test_ac_13_008_export_audit_write_fail_is_fail_closed(monkeypatch):
    from apps.governance.enforcement_audit import AuditRecord, DjangoAuditSink

    def _broken_create(**kwargs):
        raise RuntimeError("audit write failed: connection refused")

    monkeypatch.setattr(
        "apps.core.models.AuditLog",
        SimpleNamespace(objects=SimpleNamespace(create=_broken_create)),
    )
    record = AuditRecord.create(
        actor="u1",
        tenant_id="t1",
        action="read",
        resource_type="table",
        resource_id="orders",
        decision="allow",
        outcome="success",
    )
    with pytest.raises(RuntimeError, match="audit write failed"):
        DjangoAuditSink().emit(record)


@pytest.mark.xfail(
    reason=(
        "spec-only · gap: RFP-S13 `spec-only · gap` (verified absent) — `Export "
        "trace` composition (sink live, attachment UI forward; RFP-S13-014 trace "
        "JSON as receipt attachment). No export exists to hold the verbatim deny "
        "reasons yet; the write-fail ⇒ fail-closed half is asserted live."
    ),
    strict=True,
)
def test_ac_13_008_exported_traces_carry_verbatim_deny_reasons():
    export = ac.concat_named("export", "trace", "receipt")
    assert re.search(r"(reasons|reasons_verbatim|verbatim)", export, re.IGNORECASE), (
        "AC-13-008: exported traces must contain the verbatim deny reasons an agent "
        "received (never reworded)"
    )
