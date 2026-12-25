"""[R3] AC registry — screen 14 (Approvals Inbox), AC-14-001…011.

Bind the annex AC register (``docs/design/screens/14-approvals-inbox.md``
§14) to the working tree. Every test quotes its acceptance criterion verbatim
in the section header. This lane is backend-only (PLAN-M1-01/03, PKG-G M1
Trust engine).

Honesty map (read before citing any row):

* **AC-14-003 is the T-05 REQUIRED fix.** The API-side REJECT-SELF refusal is
  implemented in ``apps/approvals/decision_gate.py::gate_decision`` (the ONE
  fail-closed gate per RFP-CL-004, run by ``ApprovalService.approve``/
  ``reject`` before the status check) and measured green here. The annex cell's "absent today"
  wording predates this landing — flagged for lead/A4 marker clearance (docs
  are lead-owned, never edited in this lane). The cell's UI-hide half is
  unmet in the working tree (``view-approvals.ts`` renders its decision bar
  on ``isPending`` alone) and belongs to the dashboard lane; it is disclosed
  in the registry notes and not asserted here (no knowingly-red node is
  added).
* Render/UX clauses (degraded banner, `tipo pendiente` chip, proposal
  composition) close in the dashboard/Playwright lane (PLAN-VV-02) — the
  notes disclose the residual per row, and the strongest executable form is
  asserted here.
* Where the annex's own gap register declares the gap (c: no amend / no rule
  update-delete endpoints · d: enum extension + rule modal · e: no
  decision-payload endpoint), the clause is xfail-strict with a
  ``spec-only · gap`` reason quoting that register — those criteria can never
  report pass.
"""

from __future__ import annotations

import re

import pytest

from apps.approvals.api import _serialize_request
from apps.approvals.models import ApprovalRequest, ApprovalRule
from apps.approvals.services import ApprovalRefused, ApprovalService
from apps.governance.models_receipts import Receipt
from apps.governance.policy_decisions import PolicyDecisionService

TENANT = "t-ac14"
APPROVALS_API = "apps/approvals/api.py"

pytestmark = pytest.mark.django_db


def _request(requester: str = "user-1", metadata: dict | None = None) -> ApprovalRequest:
    return ApprovalService.create_request(
        tenant_id=TENANT,
        # Stated test data: the approvals test surface files its requests in the
        # stated realm "default" (cf. tests/approvals/test_queue_scope.py). The
        # SERVICE never invents a realm (VOY-ARCH-LAW-00).
        realm="default",
        request_type=ApprovalRequest.RequestType.ACTION_EXECUTION,
        resource_type="ActionType",
        resource_id="at-0001",
        requester_id=requester,
        reason="needs approval",
        metadata=metadata or {},
    )


def _rule(conditions: dict) -> ApprovalRule:
    return ApprovalRule.objects.create(
        tenant_id=TENANT,
        name="auto-allow rule",
        request_type=ApprovalRequest.RequestType.ACTION_EXECUTION,
        auto_approve_conditions=conditions,
        required_approvers_count=1,
        escalation_timeout_hours=24,
        enabled=True,
    )


def _denials(action: str, resource_id: str):
    return Receipt.objects.filter(
        tenant_id=TENANT,
        kind=Receipt.Kind.DENIAL,
        action=action,
        resource_id=resource_id,
        outcome=Receipt.Outcome.DENIED,
    )


# ---------------------------------------------------------------------------
# AC-14-001 — "Approve/Reject persist via `PUT /v1/approvals/{id}/approve|reject`
# and the item moves to History with approver + reason (shipped serializer
# fields)."
# ---------------------------------------------------------------------------


def test_ac_14_001_approve_persists_with_approver_and_reason():
    request = _request()
    ApprovalService.approve(
        tenant_id=TENANT,
        request_id=str(request.id),
        approver_id="approver-1",
        reason="verified blast radius",
    )
    request.refresh_from_db()
    assert request.status == ApprovalRequest.Status.APPROVED
    assert request.approver_id == "approver-1"
    assert request.reason == "verified blast radius"
    assert request.approved_at is not None


def test_ac_14_001_reject_persists_with_approver_and_reason():
    request = _request()
    ApprovalService.reject(
        tenant_id=TENANT,
        request_id=str(request.id),
        approver_id="approver-1",
        reason="scope too wide",
    )
    request.refresh_from_db()
    assert request.status == ApprovalRequest.Status.REJECTED
    assert request.approver_id == "approver-1"
    assert request.reason == "scope too wide"
    assert request.approved_at is not None


def test_ac_14_001_shipped_serializer_fields_carry_approver_and_reason():
    request = _request()
    ApprovalService.approve(
        tenant_id=TENANT,
        request_id=str(request.id),
        approver_id="approver-1",
        reason="ok",
    )
    request.refresh_from_db()
    payload = _serialize_request(request)
    assert payload["approver_id"] == "approver-1"
    assert payload["reason"] == "ok"
    assert payload["status"] == "approved"
    assert payload["approved_at"] is not None
    assert payload["requester_id"] == request.requester_id


def test_ac_14_001_decided_item_moves_to_history():
    request = _request()
    ApprovalService.approve(
        tenant_id=TENANT,
        request_id=str(request.id),
        approver_id="approver-1",
    )
    # The History feed is the resolved set (api.py `list_approval_history`):
    # every non-pending request, ordered by approval time.
    history = (
        ApprovalRequest.objects.filter(tenant_id=TENANT)
        .exclude(status=ApprovalRequest.Status.PENDING)
        .order_by("-approved_at")
    )
    assert str(request.id) in {str(r.id) for r in history}


# ---------------------------------------------------------------------------
# AC-14-002 — "Every decision surface renders all four payloads — diff, blast
# radius, lineage impact, policy trace — each with its own "unavailable +
# reason" fallback; never a bare Approve button."
# ---------------------------------------------------------------------------


def test_ac_14_002_policy_trace_payload_is_stored_and_re_resolvable():
    """Live sub-law of AC-14-002: the policy-trace payload is real data
    (RFP-DM-016) — stored with verdict/rules/lane and re-resolvable after the
    decision."""
    request = _request()
    ApprovalService.approve(
        tenant_id=TENANT,
        request_id=str(request.id),
        approver_id="approver-1",
    )
    receipt = Receipt.objects.get(
        tenant_id=TENANT,
        kind=Receipt.Kind.MUTATION,
        action="approval.approved",
        resource_id=str(request.id),
    )
    trace = receipt.policy_trace
    assert trace is not None, "AC-14-002: the decision receipt must carry its policy trace"
    assert set(trace) >= {"policy_decision_id", "verdict", "rules", "lane"}
    decision = PolicyDecisionService.verify(TENANT, trace["policy_decision_id"])
    assert decision.verdict == trace["verdict"]
    assert decision.lane == trace["lane"]


@pytest.mark.xfail(
    strict=True,
    reason=(
        "spec-only · gap: no single decision-payload endpoint exists "
        "(14-approvals-inbox.md gap register (e): 'Blast radius/lineage/trace "
        'are composition specs over live endpoints; no single "decision '
        "payload\" endpoint exists') — the four-payload render with per-payload "
        "'unavailable + reason' fallbacks is the screen composition (dashboard "
        "lane, PLAN-VV-02)"
    ),
)
def test_ac_14_002_every_decision_surface_renders_all_four_payloads():
    source = open(APPROVALS_API, encoding="utf-8").read()
    assert "blast_radius" in source and "lineage_impact" in source, (
        "AC-14-002: the decision payload must compose diff + blast radius + "
        "lineage impact + policy trace (gap register (e) — not composed today)"
    )


# ---------------------------------------------------------------------------
# AC-14-003 — "**An agent can never approve its own grant**: UI hides decision
# affordances when `requester_id == subject`, and the API-side refusal is a
# **REQUIRED implementation item** (T-05, G-10 class) — absent today (see gap
# register a) and never claimed "enforced API-side" as current fact."
# ---------------------------------------------------------------------------


def test_ac_14_003_requester_can_never_approve_own_request():
    request = _request(requester="agent-7")
    with pytest.raises(ApprovalRefused) as excinfo:
        ApprovalService.approve(
            tenant_id=TENANT,
            request_id=str(request.id),
            approver_id="agent-7",
            reason="self-approval attempt",
        )
    assert excinfo.value.code == "self_approval_denied"
    request.refresh_from_db()
    assert request.status == ApprovalRequest.Status.PENDING, (
        "AC-14-003: a self-approval must never change state (REJECT-SELF fail-closed)"
    )
    denials = _denials("approval.approved", str(request.id))
    assert denials.count() == 1, (
        "AC-14-003: the refused self-decision must leave exactly one denial receipt"
    )
    denial = denials.get()
    assert denial.details["code"] == "self_approval_denied"
    assert denial.details["requester_id"] == "agent-7"
    assert excinfo.value.denial_receipt_id == str(denial.id)


def test_ac_14_003_requester_can_never_reject_own_request():
    request = _request(requester="agent-7")
    with pytest.raises(ApprovalRefused) as excinfo:
        ApprovalService.reject(
            tenant_id=TENANT,
            request_id=str(request.id),
            approver_id="agent-7",
            reason="self-rejection to force a re-route",
        )
    assert excinfo.value.code == "self_approval_denied"
    request.refresh_from_db()
    assert request.status == ApprovalRequest.Status.PENDING
    assert _denials("approval.rejected", str(request.id)).count() == 1


def test_ac_14_003_distinct_approver_still_decides():
    """The one gate refuses SELF decisions only — a different approver decides."""
    request = _request(requester="agent-7")
    ApprovalService.approve(
        tenant_id=TENANT,
        request_id=str(request.id),
        approver_id="human-dpo",
    )
    request.refresh_from_db()
    assert request.status == ApprovalRequest.Status.APPROVED
    assert request.approver_id == "human-dpo"


# ---------------------------------------------------------------------------
# AC-14-004 — "With policy store down: degraded banner on affected items,
# Approve disabled, no optimistic queue rendering."
# ---------------------------------------------------------------------------


def test_ac_14_004_policy_store_outage_refuses_approve_failclosed(monkeypatch):
    def _store_down(tenant_id):
        from apps.governance.enforcement_types import PolicyStoreError

        raise PolicyStoreError("policy store unreachable")

    monkeypatch.setattr("apps.governance.enforcement_types.load_policy_bundle", _store_down)
    request = _request(requester="user-1")
    with pytest.raises(ApprovalRefused) as excinfo:
        ApprovalService.approve(
            tenant_id=TENANT,
            request_id=str(request.id),
            approver_id="approver-1",
        )
    assert excinfo.value.code == "policy_store_unavailable"
    request.refresh_from_db()
    assert request.status == ApprovalRequest.Status.PENDING, (
        "AC-14-004: with the policy store down nothing approves — fail-closed DENY"
    )
    assert _denials("approval.approved", str(request.id)).count() == 1

    # The outage is stored as an explicit DENY decision (RFP-DM-015/016) —
    # it never masquerades as "no policies".
    from apps.governance.models_policy_decisions import PolicyDecision

    outage = PolicyDecision.objects.get(
        tenant_id=TENANT,
        resource_type="ApprovalRequest",
        resource_id=str(request.id),
    )
    assert outage.verdict == PolicyDecision.Verdict.DENY
    assert outage.store_available is False
    with pytest.raises(Exception) as verify_exc:
        PolicyDecisionService.verify(TENANT, str(outage.id))
    assert "outage" in str(verify_exc.value) or "unverifiable" in str(verify_exc.value)


# ---------------------------------------------------------------------------
# AC-14-005 — "`Amend` is the G-05/O-12 composite — reject-with-reason +
# re-request as one receipt pair (original item closed with its rejection
# receipt, amended item re-queued with parent id + diff of the amendment) —
# `spec-only` until the endpoint ships; spec keeps the requirement binding."
# ---------------------------------------------------------------------------


@pytest.mark.xfail(
    strict=True,
    reason=(
        "spec-only · gap: no amend endpoint exists (14-approvals-inbox.md gap "
        "register (c): 'No amend, no rule update/delete endpoints') — the "
        "G-05/O-12 composite (reject-with-reason + re-request as one receipt "
        "pair) is spec-only until the endpoint ships"
    ),
)
def test_ac_14_005_amend_composite_ships_as_one_receipt_pair():
    source = open("apps/approvals/api.py", encoding="utf-8").read()
    assert re.search(r"amend", source), (
        "AC-14-005: `Amend` must ship as an endpoint composing one receipt pair"
    )


# ---------------------------------------------------------------------------
# AC-14-006 — ""Auto-allow under conditions" writes an `ApprovalRule` with
# `auto_approve_conditions` matching the model vocabulary; subsequent matching
# requests are created already-approved with `approver_id="system-auto-approve"`
# and remain visible in History (`services.py:70-91`)."
# ---------------------------------------------------------------------------


def test_ac_14_006_matching_request_created_already_approved():
    _rule({"max_risk_score": 10})
    request = _request(metadata={"risk_score": 5})
    request.refresh_from_db()
    assert request.status == ApprovalRequest.Status.APPROVED
    assert request.approver_id == "system-auto-approve"
    assert request.approved_at is not None


def test_ac_14_006_non_matching_request_stays_pending():
    _rule({"max_risk_score": 10})
    request = _request(metadata={"risk_score": 500})
    assert request.status == ApprovalRequest.Status.PENDING
    assert request.approver_id == ""


def test_ac_14_006_auto_approved_request_remains_visible_in_history():
    _rule({"max_risk_score": 10})
    request = _request(metadata={"risk_score": 5})
    history = (
        ApprovalRequest.objects.filter(tenant_id=TENANT)
        .exclude(status=ApprovalRequest.Status.PENDING)
        .order_by("-approved_at")
    )
    assert str(request.id) in {str(r.id) for r in history}
    assert _serialize_request(request)["approver_id"] == "system-auto-approve"


# ---------------------------------------------------------------------------
# AC-14-007 — "Destructive delete shows typed-confirmation + cascade preview
# (sessions/grants/capsules) and states "receipts are retained"; cascade
# effects land in `screens/15`."
# ---------------------------------------------------------------------------


@pytest.mark.xfail(
    strict=True,
    reason=(
        "spec-only · gap: the cascade machinery is absent "
        "(15-receipts-ledger.md gap register (b): 'No cascade, no "
        "inverse-receipt API') — cascade effects cannot land in screens/15 and "
        "the typed-confirmation dialog is a dashboard surface outside this "
        "backend lane"
    ),
)
def test_ac_14_007_cascade_preview_states_receipts_are_retained():
    from apps.governance.receipts import ReceiptLedger

    chain = [r for r in ReceiptLedger.query(TENANT) if (r.details or {}).get("cascade_of")]
    assert chain, (
        "AC-14-007: cascade effects must land as receipts in screens/15 "
        "(no cascade engine exists to produce them)"
    )


# ---------------------------------------------------------------------------
# AC-14-008 — "Concurrent double-decision yields the 400 conflict card ("Only
# pending requests can be approved") and never double-executes."
# ---------------------------------------------------------------------------


def test_ac_14_008_double_decision_yields_conflict_and_never_double_executes():
    request = _request()
    ApprovalService.approve(
        tenant_id=TENANT,
        request_id=str(request.id),
        approver_id="approver-1",
    )
    request.refresh_from_db()
    resolved_at = request.approved_at

    with pytest.raises(ValueError) as excinfo:
        ApprovalService.approve(
            tenant_id=TENANT,
            request_id=str(request.id),
            approver_id="approver-2",
        )
    assert "Only pending requests can be approved." in str(excinfo.value)

    request.refresh_from_db()
    assert request.approver_id == "approver-1", (
        "AC-14-008: the second decision must never double-execute"
    )
    assert request.approved_at == resolved_at
    decided = Receipt.objects.filter(
        tenant_id=TENANT,
        kind=Receipt.Kind.MUTATION,
        action="approval.approved",
        resource_id=str(request.id),
    )
    assert decided.count() == 1, "AC-14-008: exactly one decision receipt may exist"


def test_ac_14_008_reject_after_approve_also_conflicts():
    request = _request()
    ApprovalService.approve(
        tenant_id=TENANT,
        request_id=str(request.id),
        approver_id="approver-1",
    )
    with pytest.raises(ValueError) as excinfo:
        ApprovalService.reject(
            tenant_id=TENANT,
            request_id=str(request.id),
            approver_id="approver-2",
        )
    assert "Only pending requests can be rejected." in str(excinfo.value)
    request.refresh_from_db()
    assert request.status == ApprovalRequest.Status.APPROVED


# ---------------------------------------------------------------------------
# AC-14-009 — "Full triage (move/approve/reject/amend) completable
# keyboard-only; each decision audited with input method telemetry."
# ---------------------------------------------------------------------------


@pytest.mark.xfail(
    strict=True,
    reason=(
        "spec-only · gap: `Amend` is spec-only (14-approvals-inbox.md gap "
        "register (c)) and input-method telemetry (`decision.keyboard`, §14) "
        "is unshipped — decision receipts carry the lane but no input-method "
        "field, and the keyboard triage map is a `spec-only` binding (§7)"
    ),
)
def test_ac_14_009_decisions_audited_with_input_method_telemetry():
    request = _request()
    ApprovalService.approve(
        tenant_id=TENANT,
        request_id=str(request.id),
        approver_id="approver-1",
    )
    receipt = Receipt.objects.get(
        tenant_id=TENANT,
        kind=Receipt.Kind.MUTATION,
        action="approval.approved",
        resource_id=str(request.id),
    )
    assert "input_method" in (receipt.details or {}), (
        "AC-14-009: each decision must be audited with input method telemetry"
    )


# ---------------------------------------------------------------------------
# AC-14-010 — "The type select accepts the nine extension types once the model
# ships them (each `spec-only · gap` until then); an unmatched item renders
# `action_execution` with a visible `tipo pendiente` chip and never silently
# mis-types."
# ---------------------------------------------------------------------------


def test_ac_14_010_model_ships_exactly_the_four_live_types():
    """Live sub-law: the shipped enum is the four live values (the annex's
    'four live `ApprovalRequest.RequestType` values') — nothing is silently
    mis-typed into a fifth."""
    assert set(ApprovalRequest.RequestType.values) == {
        "action_execution",
        "model_deployment",
        "policy_change",
        "data_export",
    }


@pytest.mark.xfail(
    strict=True,
    reason=(
        "spec-only · gap: the nine extension types "
        "(`grant_change`/`connector_credential`/`schedule_registration`/"
        "`identity_merge`/`data_release`/`training_run`/`config_change`/"
        "`user_admin`/`session_mint`) are `spec-only · gap` until the model "
        "ships them (14-approvals-inbox.md gap register (d)); the visible "
        "`tipo pendiente` chip is the dashboard render of that gap"
    ),
)
def test_ac_14_010_type_select_accepts_the_nine_extension_types():
    extension = {
        "grant_change",
        "connector_credential",
        "schedule_registration",
        "identity_merge",
        "data_release",
        "training_run",
        "config_change",
        "user_admin",
        "session_mint",
    }
    assert extension <= set(ApprovalRequest.RequestType.values), (
        "AC-14-010: the type select accepts the nine extension types once the model ships them"
    )


# ---------------------------------------------------------------------------
# AC-14-011 — "A proposal-class item renders KPI delta cards, a machine verdict
# chip + confidence (labeled machine-generated), the change diff, and `Resume
# with Feedback`; the feedback thread rides the one receipt pair and the
# proposal re-enters the loop unchanged in identity."
# ---------------------------------------------------------------------------


@pytest.mark.xfail(
    strict=True,
    reason=(
        "spec-only · gap: VOY-UIUX-F-14-13 is a `spec-only` composition over "
        "live parts (14-approvals-inbox.md §5 feature table) — KPI delta "
        "cards, the machine verdict chip + confidence and the `Resume with "
        "Feedback` loop have no endpoint; the feedback thread's receipt pair "
        "rides the ledger only once the loop ships"
    ),
)
def test_ac_14_011_proposal_class_item_composition():
    source = open(APPROVALS_API, encoding="utf-8").read()
    assert "resume_with_feedback" in source, (
        "AC-14-011: proposal-class items must expose `Resume with Feedback` "
        "(spec-only composition today)"
    )
