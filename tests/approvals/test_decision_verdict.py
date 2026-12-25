"""Per-item server decision verdict — `can_decide` + `decide_block_reason`.

Binding contract (lead ruling 2026-12-16 against
``docs/design/screens/14-approvals-inbox.md``; the names are frozen — a
parallel frontend round consumes them):

    extend `_serialize_request` … to emit `can_decide: bool` +
    `decide_block_reason: str | null` on every serialized approval item.
    Server-side computation (SR-08: verdicts derive from the server's own
    gates, never client logic): `can_decide = true` only when status is
    pending AND the principal holds `write:approvals` AND requester ≠
    subject/decider (the T-05 gate's own logic in
    `apps/approvals/decision_gate.py` — reuse the gate's predicates, ONE
    source of truth per RFP-CL-004; do not duplicate the rule).
    `decide_block_reason` values: `self_request` | `no_write_approvals` |
    `not_pending` | `identity_unverified` | null.

These tests are registry-reportable nodes (reported to the lead — this round
does NOT touch ``tests/ac_registry/**`` or ``scripts/verification/**``).

Precedence (documented in ``decision_gate.decision_block_reason`` — first
match wins): ``identity_unverified`` → ``not_pending`` → ``self_request`` →
``no_write_approvals``. The mirror law is asserted over the REAL server
refusal chain in its real order — ``require_permission`` (the auth layer)
→ the T-05 gate → the status check — by driving each layer's actual code,
never a re-statement of the rule.
"""

from __future__ import annotations

import pytest
from ninja.errors import HttpError

from apps.approvals.api import _serialize_request
from apps.approvals.decision_gate import (
    WRITE_APPROVALS,
    decision_block_reason,
    is_self_decision,
)
from apps.approvals.models import ApprovalRequest
from apps.approvals.services import ApprovalRefused, ApprovalService
from apps.core.security.auth import User, require_permission

TENANT = "t-verdict"

pytestmark = pytest.mark.django_db


def _user(
    user_id: str,
    *,
    permissions: list[str] | None = None,
    roles: list[str] | None = None,
) -> User:
    return User(
        user_id=user_id,
        email=f"{user_id}@example.com",
        username=user_id,
        tenant_id=TENANT,
        realm="default",
        roles=roles or [],
        permissions=permissions or [],
        token="",
    )


def _request(
    requester: str = "requester-1",
    *,
    resolved: bool = False,
) -> ApprovalRequest:
    request = ApprovalService.create_request(
        tenant_id=TENANT,
        # Stated test data: this file's principals carry the realm claim
        # "default" (see `_user`) — the approval is filed in THAT realm. The
        # SERVICE never invents a realm (VOY-ARCH-LAW-00): a caller that does
        # not state one is refused.
        realm="default",
        request_type=ApprovalRequest.RequestType.ACTION_EXECUTION,
        resource_type="ActionType",
        resource_id="at-0001",
        requester_id=requester,
        reason="needs approval",
    )
    if resolved:
        ApprovalService.approve(
            tenant_id=TENANT,
            request_id=str(request.id),
            approver_id="other-approver",
        )
        request.refresh_from_db()
    return request


# ---------------------------------------------------------------------------
# Block-reason reachability — one test per value of the frozen enum, plus the
# null case. Each quotes the lead's computation verbatim:
# "can_decide = true only when status is pending AND the principal holds
# `write:approvals` AND requester ≠ subject/decider".
# ---------------------------------------------------------------------------


def test_identity_unverified_is_fail_closed_and_reachable():
    """`identity_unverified`: no verified principal bound — nothing else is
    evaluable, so the verdict fails closed and the item still serializes
    (every serialized approval item carries the verdict)."""
    request = _request()
    payload = _serialize_request(request, None)
    assert payload["can_decide"] is False
    assert payload["decide_block_reason"] == "identity_unverified"

    unverified = _user("")  # authenticated shape, empty subject claim
    payload = _serialize_request(request, unverified)
    assert payload["can_decide"] is False
    assert payload["decide_block_reason"] == "identity_unverified"


def test_not_pending_block_reason():
    """`not_pending`: resolved items carry the verdict `not_pending` even for a
    fully capable distinct approver — status is part of the computation."""
    request = _request(resolved=True)
    approver = _user("approver-1", permissions=[WRITE_APPROVALS])
    payload = _serialize_request(request, approver)
    assert payload["can_decide"] is False
    assert payload["decide_block_reason"] == "not_pending"


def test_self_request_block_reason():
    """`self_request`: the requester's own item — the T-05 gate's predicate,
    reused (RFP-CL-004), even when the requester holds `write:approvals`."""
    request = _request(requester="agent-7")
    requester = _user("agent-7", permissions=[WRITE_APPROVALS])
    payload = _serialize_request(request, requester)
    assert payload["can_decide"] is False
    assert payload["decide_block_reason"] == "self_request"
    assert is_self_decision(request.requester_id, requester.user_id)


def test_no_write_approvals_block_reason():
    """`no_write_approvals`: pending item, distinct principal, but the
    principal does not hold `write:approvals` — the permission the item is
    queued for (mockup row `queued: write:approvals, 1 approver required`)."""
    request = _request(requester="requester-1")
    viewer = _user("viewer-1")  # no permissions at all
    payload = _serialize_request(request, viewer)
    assert payload["can_decide"] is False
    assert payload["decide_block_reason"] == "no_write_approvals"


def test_clear_case_yields_null_and_can_decide_true():
    """null + `can_decide = true` only when ALL THREE hold: pending, holds
    `write:approvals`, requester ≠ decider."""
    request = _request(requester="requester-1")
    approver = _user("approver-1", permissions=[WRITE_APPROVALS])
    payload = _serialize_request(request, approver)
    assert payload["decide_block_reason"] is None
    assert payload["can_decide"] is True


def test_precedence_is_identity_unverified_then_not_pending_then_self_then_permission():
    """Documented precedence — first match wins:
    `identity_unverified` → `not_pending` → `self_request` → `no_write_approvals`."""
    # unverified beats everything
    self_resolved = _request(requester="agent-7", resolved=True)
    assert decision_block_reason(self_resolved, None) == "identity_unverified"

    # not_pending beats self_request
    requester = _user("agent-7", permissions=[WRITE_APPROVALS])
    assert decision_block_reason(self_resolved, requester) == "not_pending"

    # self_request beats no_write_approvals
    self_pending = _request(requester="agent-7")
    broke_requester = _user("agent-7")  # own item, no permission
    assert decision_block_reason(self_pending, broke_requester) == "self_request"

    # no_write_approvals is the last resort
    foreign = _request(requester="someone-else")
    assert decision_block_reason(foreign, broke_requester) == "no_write_approvals"


def test_contract_names_are_frozen_and_every_item_carries_the_verdict():
    """The parallel frontend round consumes these exact names/values — never
    renamed, always present (including the principal-less serialization shape
    the registry harness calls)."""
    allowed = {None, *("self_request", "no_write_approvals", "not_pending", "identity_unverified")}
    for principal in (
        None,
        _user("approver-1", permissions=[WRITE_APPROVALS]),
        _user("requester-1", permissions=[WRITE_APPROVALS]),
    ):
        payload = _serialize_request(_request(), principal)
        assert "can_decide" in payload and "decide_block_reason" in payload
        assert payload["decide_block_reason"] in allowed
        assert payload["can_decide"] == (payload["decide_block_reason"] is None)


# ---------------------------------------------------------------------------
# Mirror law — "a request the gate would refuse must serialize can_decide=false,
# and vice versa" — one parametrized test over both verbs' refuse paths.
# Each case drives the REAL server authority chain in its real order:
#   1. the auth layer  — `require_permission("write:approvals")`'s checker
#      (apps/core/security/auth.py: `user.has_permission` → 403);
#   2. the T-05 gate   — `apps/approvals/services.py` → `decision_gate.gate_decision`
#      (REJECT-SELF → ApprovalRefused with denial receipt);
#   3. the status check — the service verb's "Only pending requests can be …".
# Nothing here re-states any of those rules; each is invoked for real.
# ---------------------------------------------------------------------------

_EXPECTED = {
    "clear": "allowed",
    "self_request": "denied_self",
    "not_pending": "denied_status",
    "no_write_approvals": "denied_permission",
}


def _case_request(case: str) -> ApprovalRequest:
    if case == "not_pending":
        return _request(requester="requester-1", resolved=True)
    if case == "self_request":
        return _request(requester="agent-7")
    return _request(requester="requester-1")


def _case_principal(case: str) -> User:
    if case == "self_request":
        # the requester HOLDS the permission — so the refusing layer is
        # exactly the T-05 gate, not the auth layer
        return _user("agent-7", permissions=[WRITE_APPROVALS])
    if case == "no_write_approvals":
        return _user("approver-1", permissions=[])
    return _user("approver-1", permissions=[WRITE_APPROVALS])


def _decide_attempt(verb: str, principal: User, request: ApprovalRequest) -> str:
    """Run the real chain; return which layer (if any) refused."""
    try:
        require_permission("write:approvals")(object())  # the real auth checker
    except HttpError:
        return "denied_permission"
    try:
        if verb == "approve":
            ApprovalService.approve(
                tenant_id=TENANT,
                request_id=str(request.id),
                approver_id=principal.user_id,
                reason="verified",
            )
        else:
            ApprovalService.reject(
                tenant_id=TENANT,
                request_id=str(request.id),
                approver_id=principal.user_id,
                reason="not verified",
            )
    except ApprovalRefused as exc:
        assert exc.code == "self_approval_denied"
        return "denied_self"
    except ValueError as exc:
        assert "Only pending requests can be" in str(exc)
        return "denied_status"
    return "allowed"


@pytest.mark.parametrize("verb", ["approve", "reject"])
@pytest.mark.parametrize("case", ["clear", "self_request", "not_pending", "no_write_approvals"])
def test_can_decide_mirrors_the_server_refusal_chain(verb, case, monkeypatch):
    from apps.core.security import auth as auth_module

    # Enforcement is unconditional (VOY-ARCH-LAW-00) — no switch to flip.
    principal = _case_principal(case)
    monkeypatch.setattr(auth_module, "get_current_user", lambda request: principal)

    request = _case_request(case)
    payload = _serialize_request(request, principal)  # verdict BEFORE the attempt

    outcome = _decide_attempt(verb, principal, request)

    assert outcome == _EXPECTED[case], f"{verb}/{case}: wrong refusing layer"
    assert payload["can_decide"] == (outcome == "allowed"), (
        f"{verb}/{case}: can_decide must mirror the server's own refusal — "
        f"verdict says can_decide={payload['can_decide']} "
        f"({payload['decide_block_reason']}) but the server {outcome}"
    )
