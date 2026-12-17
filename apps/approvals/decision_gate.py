"""The ONE decision gate for approval verbs (T-05 · RFP-CL-004 · RFP-S14 §3).

Extracted from ``services.py`` to keep both modules inside the 650-line house
limit — the law is unchanged and lives in exactly one place:

1. **REJECT-SELF**: the requester's own decision is refused service-side,
   approve and reject alike — service DENY with a denial receipt; state never
   changes. No per-module patchwork (RFP-CL-004).
2. **Policy state verifiable** (RFP-DM-015 second failure mode): the policy
   store must be readable and the decision trace re-resolvable; an outage is
   DENY, never "no policies". The stored decision (RFP-DM-016) rides the
   mutation receipt.

Every refusal writes its denial receipt first and raises
:class:`ApprovalRefused` carrying the receipt id — the API layer reports it
(``apps/approvals/api.py``: 403 with the denial receipt id).
"""

from __future__ import annotations

import logging
from typing import Any

from apps.approvals.models import ApprovalRequest
from apps.governance.models_receipts import Receipt
from apps.governance.policy_decisions import (
    PolicyDecisionService,
    PolicyStoreUnavailable,
)
from apps.governance.receipts import ReceiptLedger

logger = logging.getLogger(__name__)


class ApprovalRefused(ValueError):
    """A decision verb the approval service refused — fail-closed.

    Every refusal writes a denial receipt first (service DENY with denial
    receipt — never a silent no). ``code`` is the refusal class
    (``self_approval_denied`` / ``policy_store_unavailable``); the denial
    receipt id is carried for the caller's audit trail.
    """

    def __init__(self, code: str, message: str, denial_receipt_id: str | None = None):
        self.code = code
        self.denial_receipt_id = denial_receipt_id
        super().__init__(message)


# ── Decide-visibility predicates (server verdict · SR-08) ───────────────────
#
# The serializer's per-item decision verdict (``can_decide`` /
# ``decide_block_reason``) is computed from these — the SAME predicates the
# gate refuses on. One source of truth per RFP-CL-004: the rule is stated
# here and nowhere else, and verdicts derive from the server's own gates,
# never client logic (SR-08).

#: The queue permission — the mockup row annotation
#: ``queued: write:approvals, 1 approver required`` (14-approvals-inbox.md).
WRITE_APPROVALS = "write:approvals"


def is_self_decision(requester_id: str, decider_id: str) -> bool:
    """REJECT-SELF predicate (T-05 · ``RFP-S14-approvals-inbox.md`` §3).

    Exactly one definition of "the requester's own decision": it is refused
    service-side by :func:`gate_decision` and reported service-side by
    :func:`decision_block_reason`. Never re-stated elsewhere.
    """
    return requester_id == decider_id


def decision_block_reason(request: ApprovalRequest, principal: Any | None) -> str | None:
    """Per-item decide verdict for one principal (SR-08) — server-computed.

    Returns ``None`` iff this principal may decide this item; otherwise the
    first matching block reason in this exact precedence order:

    1. ``identity_unverified`` — no verified principal is bound to the call;
       fail closed, nothing else is evaluable.
    2. ``not_pending`` — the item is already resolved; the decision bar exists
       only for pending items.
    3. ``self_request`` — :func:`is_self_decision`: the principal is the
       requester (T-05 REJECT-SELF — only another approver decides).
    4. ``no_write_approvals`` — the principal does not hold
       :data:`WRITE_APPROVALS` (the permission the item is queued for).

    ``can_decide`` is exactly ``decision_block_reason(...) is None``. The
    principal must expose ``user_id`` and ``has_permission`` (the
    :class:`apps.core.security.auth.User` contract).
    """
    if principal is None or not getattr(principal, "user_id", None):
        return "identity_unverified"
    if request.status != ApprovalRequest.Status.PENDING:
        return "not_pending"
    if is_self_decision(request.requester_id, principal.user_id):
        return "self_request"
    if not principal.has_permission(WRITE_APPROVALS):
        return "no_write_approvals"
    return None


# ── The ONE decision gate (T-05 · RFP-CL-004) ───────────────────────


def gate_decision(
    tenant_id: str,
    request: ApprovalRequest,
    approver_id: str,
    *,
    verb: str,
    reason: str,
    actor_lane: str,
    request_id: str,
):
    """Fail-closed gate every decision verb runs through — exactly one gate.

    1. **REJECT-SELF** (T-05 · RFP-S14 §3): the requester's own decision
       is refused service-side — service DENY with denial receipt. One
       gate, not a per-module patchwork (RFP-CL-004); the comparison is
       :func:`is_self_decision`, shared with the serializer's decide
       verdict (SR-08).
    2. **Policy state verifiable** (RFP-DM-015 second failure mode):
       the policy store must be readable and the decision trace
       re-resolvable; an outage is DENY, never "no policies". The stored
       policy decision (RFP-DM-016) is returned to gate the receipt.

    Returns the stored :class:`PolicyDecision` whose trace receipts the
    mutation. Raises :class:`ApprovalRefused` — with the denial receipt id
    — on any refusal.
    """

    def refuse(code: str, message: str) -> ApprovalRefused:
        denial = ReceiptLedger.write(
            tenant_id,
            kind=Receipt.Kind.DENIAL,
            action=f"approval.{verb}",
            actor=approver_id,
            actor_lane=actor_lane,
            resource_type="ApprovalRequest",
            resource_id=str(request.id),
            outcome=Receipt.Outcome.DENIED,
            request_id=request_id,
            details={
                "code": code,
                "reason": reason,
                "message": message,
                "requester_id": request.requester_id,
            },
        )
        logger.warning(
            "Approval decision refused: request=%s verb=%s code=%s approver=%s denial_receipt=%s",
            request.id,
            verb,
            code,
            approver_id,
            denial.id,
        )
        return ApprovalRefused(code, message, denial_receipt_id=str(denial.id))

    if is_self_decision(request.requester_id, approver_id):
        raise refuse(
            "self_approval_denied",
            "the requester's own decision is refused service-side "
            "(REJECT-SELF): requester and approver must differ",
        )

    try:
        decision = PolicyDecisionService.ensure_writable(
            tenant_id,
            subject=approver_id,
            lane=actor_lane,
            action=f"approval.{verb}",
            resource_type="ApprovalRequest",
            resource_id=str(request.id),
            required_permission="write:approvals",
            permission_granted=True,
        )
    except PolicyStoreUnavailable as exc:
        raise refuse(
            "policy_store_unavailable",
            f"policy state unverifiable — the decision fails closed (DENY): {exc}",
        ) from exc

    return decision


def write_decision_receipt(
    tenant_id: str,
    request: ApprovalRequest,
    *,
    action: str,
    approver_id: str,
    actor_lane: str,
    before: dict[str, Any],
    decision,
    request_id: str,
) -> None:
    """Receipt the decision mutation in the forward-only ledger (PLAN-M1-01).

    The receipt carries before/after, the policy trace (RFP-DM-016), the
    lane and an explicit non-undoable handle: a decision verb has no
    registered inverse executor (RFP-DM-011 — ``ActionExecutor.undo`` is the
    only one), so its receipt declares ``undoable: false`` rather than
    faking an undo.
    """
    ReceiptLedger.write(
        tenant_id,
        kind=Receipt.Kind.MUTATION,
        action=action,
        actor=approver_id,
        actor_lane=actor_lane,
        resource_type="ApprovalRequest",
        resource_id=str(request.id),
        outcome=Receipt.Outcome.SUCCESS,
        before=before,
        after={
            "status": request.status,
            "approver_id": request.approver_id,
            "reason": request.reason,
        },
        policy_decision=decision,
        undo={
            "undoable": False,
            "inverse_action": None,
            "executor": None,
            "reason": (
                "decision verb — no registered inverse executor "
                "(RFP-DM-011: ActionExecutor.undo is the only one)"
            ),
        },
        request_id=request_id,
    )
