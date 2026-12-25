"""Agent activation — the two-step law (07 G-03 · AC-08-903 · PLAN-M3-02).

Activation is TWO gates in order (J3: evals gate → activation approval — human
→ active), and neither can be skipped:

1. **CRUCIBLE gate** (``apps.evals.gate.evaluate_gate``, unchanged): a passing
   gate is the hard precondition of even *requesting* activation — never an
   approval (AC-07-006).  Fail/unrun/not-evaluated → DENIAL receipt and no
   approval item at all.
2. **Human decision item** (07 G-03 · AC-08-903): the request opens ONE
   ``action_execution`` item in the existing approvals queue (O-11 — the ONE
   decision surface; ``apps.approvals`` is **read-only here**, requests are
   created through the existing ``ApprovalService.create_request`` and decided
   by humans through the existing verbs with their REJECT-SELF gate).
   ``status="active"`` takes effect only when that item lands approved and
   **human-decided** (apply-on-approval).  A system auto-approve rule, the
   requester's own decision or an expired/timeout item never activates — the
   activation decision is human-only, "decided by a human there, never by the
   agent" (AC-AG-003).

Shape adopted from the scheduler's approval-gated enable
(``apps/scraper/scheduler/service.py`` — ``request_enable`` / ``apply_enable``
/ ``apply_approved_enables`` / ``is_enable_granted``): the same request/apply
split and the same "a grant is consumed exactly once" rule
(``AgentDefinition.activation_approval_id``), implemented in this module — no
import of theirs and no second decision surface.

Receipts on every write path (PLAN-GOV-02):

* ``agent.activation_requested`` — the approval item opened (gate evidence);
* ``agent.activated`` — the human grant applied (before/after + approver);
* ``agent.activation_denied`` — a refused activation (gate fail, no approved
  human item, non-human item) — fail-closed, never a silent no;
* ``agent.activation_rejected`` — a rejected or expired (timeout) item was
  reached: never active.

Application timing (reported, not hidden): ``apps.approvals`` exposes no
post-decision hook (the scheduler documents the same: "there is no event hook
and none is planned"), so the grant is applied by the activation verbs
(``POST /ml/agents/{id}/activate`` · ``PUT ... {"status": "active"}``) and by
the runner-side sweep :func:`apply_approved_activations` — never at decision
time.  Between the human decision and the next apply the agent honestly stays
``draft``.
"""

from __future__ import annotations

import logging

from apps.approvals.models import ApprovalRequest
from apps.approvals.services import ApprovalService
from apps.evals.gate import GateVerdict, evaluate_gate
from apps.governance.models_receipts import Receipt
from apps.governance.receipts import ReceiptLedger

__all__ = [
    "ACTIVATED_ACTION",
    "ACTIVATION_AUDIT_ACTION",
    "ACTIVATION_DENIED_ACTION",
    "ACTIVATION_REJECTED_ACTION",
    "ACTIVATION_REQUESTED_ACTION",
    "ACTIVATION_RESOURCE_TYPE",
    "ACTIVATION_VERB",
    "ActivationDenied",
    "SYSTEM_ACTOR",
    "apply_activation",
    "apply_approved_activations",
    "find_activation_grant",
    "is_activation_granted",
    "request_activation",
]

logger = logging.getLogger(__name__)

#: The agent definition is the resource of the ONE activation item (07 G-03).
ACTIVATION_RESOURCE_TYPE = "AgentDefinition"

#: ``action_execution`` is the live approval enum (the scheduler's annex-19
#: precedent); the verb disambiguates within the item metadata (O-11).
ACTIVATION_VERB = "agent.activation"

#: PLAN-GOV-02 receipt vocabulary of the activation lifecycle.
ACTIVATION_REQUESTED_ACTION = "agent.activation_requested"
ACTIVATED_ACTION = "agent.activated"
ACTIVATION_DENIED_ACTION = "agent.activation_denied"
ACTIVATION_REJECTED_ACTION = "agent.activation_rejected"
ACTIVATION_AUDIT_ACTION = "agent.lifecycle.transition"

#: Sweep actor — the service principal, never a human, never an agent lane.
SYSTEM_ACTOR = "system:activation-service"

#: What ``ApprovalService`` records as approver when a rule auto-approved the
#: request without a human decision. An agent never activates on one.
_AUTO_APPROVER = "system-auto-approve"


class ActivationDenied(PermissionError):
    """An activation the service refused — explanatory, fail-closed, receipted.

    The denial/rejection receipt was already written (never a silent no);
    ``denial_receipt_id`` is carried for the caller's audit trail and ``verdict``
    holds the per-case gate evidence when the refusal is gate-side.
    """

    def __init__(
        self,
        code: str,
        message: str,
        denial_receipt_id: str | None = None,
        verdict: GateVerdict | None = None,
    ):
        self.code = code
        self.denial_receipt_id = denial_receipt_id
        self.verdict = verdict
        super().__init__(message)


def _human_decided(request: ApprovalRequest) -> bool:
    """True when a human (not the requester, not a rule) decided the item."""
    approver = (request.approver_id or "").strip()
    if not approver or approver == _AUTO_APPROVER:
        return False
    return approver != request.requester_id


def _items(tenant_id: str, agent_id: str, statuses: tuple[str, ...]):
    return ApprovalRequest.objects.filter(
        tenant_id=tenant_id,
        request_type=ApprovalRequest.RequestType.ACTION_EXECUTION,
        resource_type=ACTIVATION_RESOURCE_TYPE,
        resource_id=agent_id,
        status__in=statuses,
    ).order_by("created_at")


def _gate_refusal(tenant_id: str, agent, verdict: GateVerdict) -> ActivationDenied:
    """Write the gate DENIAL receipt first, then the refusal (never a silent no)."""
    code = f"eval_gate_{verdict.code}"
    message = (
        f"activation refused: CRUCIBLE eval gate did not pass ({verdict.code}): "
        f"{'; '.join(verdict.reasons)}"
    )
    denial = ReceiptLedger.write(
        tenant_id,
        kind=Receipt.Kind.DENIAL,
        action=ACTIVATION_DENIED_ACTION,
        actor=agent.name,
        actor_lane=Receipt.Lane.AGENT,
        resource_type=ACTIVATION_RESOURCE_TYPE,
        resource_id=str(agent.id),
        outcome=Receipt.Outcome.DENIED,
        details={
            "code": code,
            "message": message,
            "agent_name": agent.name,
            "gate": verdict.as_dict(),
        },
    )
    logger.warning(
        "Agent activation refused: agent=%s code=%s denial_receipt=%s",
        agent.id,
        code,
        denial.id,
    )
    return ActivationDenied(code, message, denial_receipt_id=str(denial.id), verdict=verdict)


def request_activation(
    agent,
    *,
    actor: str,
    request_id: str = "",
    actor_lane: str = Receipt.Lane.USER,
    reason: str = "",
) -> ApprovalRequest:
    """Step 1 + item: gate the activation request and open the ONE human item.

    The CRUCIBLE gate runs first — a failing/unrun/not-evaluated gate refuses
    with a DENIAL receipt and **no approval item is opened** (AC-07-006:
    "Activation cannot be requested before the CRUCIBLE suites … report
    pass").  On a passing gate the request opens (or returns, idempotently)
    the ONE ``action_execution`` item carrying the gate verdict as evidence
    (07 G-03) and writes ``agent.activation_requested``.  Requesting is not
    activating — :func:`apply_activation` applies the human grant.
    """
    if agent.status == "active":
        raise ValueError(f"agent {agent.name!r} is already active")
    tenant_id = agent.tenant_id

    pending = _items(tenant_id, str(agent.id), (ApprovalRequest.Status.PENDING,)).first()
    if pending is not None:
        return pending
    grant = find_activation_grant(
        tenant_id, str(agent.id), exclude_request_id=agent.activation_approval_id
    )
    if grant is not None:
        return grant

    verdict = evaluate_gate(tenant_id, str(agent.id))
    if not verdict.passed:
        raise _gate_refusal(tenant_id, agent, verdict)

    run_ids = [result.run_id for result in verdict.suites if result.run_id]
    request = ApprovalService.create_request(
        tenant_id=tenant_id,
        # VOY-ARCH-LAW-00 (P0-F reported, lead-fixed): the activation item is
        # for THIS agent — the realm is the resource's stated claim, never an
        # invented default.
        realm=agent.realm,
        request_type=ApprovalRequest.RequestType.ACTION_EXECUTION,
        resource_type=ACTIVATION_RESOURCE_TYPE,
        resource_id=str(agent.id),
        requester_id=actor,
        reason=reason
        or "Activation of an agent after a passing CRUCIBLE gate (07 G-03 human-only)",
        metadata={
            "verb": ACTIVATION_VERB,
            "agent_name": agent.name,
            "gate": {"code": verdict.code, "passed": True, "run_ids": run_ids},
        },
    )
    ReceiptLedger.write(
        tenant_id,
        kind=Receipt.Kind.MUTATION,
        action=ACTIVATION_REQUESTED_ACTION,
        actor=actor,
        actor_lane=actor_lane,
        resource_type=ACTIVATION_RESOURCE_TYPE,
        resource_id=str(agent.id),
        outcome=Receipt.Outcome.SUCCESS,
        before={"status": agent.status},
        after={"status": agent.status, "approval_request_id": str(request.id)},
        request_id=request_id,
        details={
            "verb": ACTIVATION_VERB,
            "agent_name": agent.name,
            "gate": {"code": verdict.code, "passed": True, "run_ids": run_ids},
        },
        undo={"undoable": False},
    )
    logger.info(
        "Agent activation requested: agent=%s tenant=%s request=%s requester=%s runs=%s",
        agent.id,
        tenant_id,
        request.id,
        actor,
        run_ids,
    )
    return request


def find_activation_grant(
    tenant_id: str,
    agent_id: str,
    *,
    exclude_request_id: str = "",
) -> ApprovalRequest | None:
    """The oldest approved, human-decided activation item not yet consumed.

    ``exclude_request_id`` is the grant already recorded on the agent
    (``activation_approval_id``): a consumed grant never re-grants —
    re-activating after a deactivation requires a fresh approval item.
    """
    grants = _items(tenant_id, agent_id, (ApprovalRequest.Status.APPROVED,)).order_by(
        "approved_at", "created_at"
    )
    for request in grants:
        if str(request.id) == exclude_request_id:
            continue
        if _human_decided(request):
            return request
    return None


def apply_activation(
    agent,
    *,
    actor: str = SYSTEM_ACTOR,
    request_id: str = "",
    actor_lane: str = Receipt.Lane.SYSTEM,
):
    """Step 2: apply the human activation grant — fail-closed, always receipted.

    Only an approved, human-decided, unconsumed approval item activates an
    agent.  Every other case raises :class:`ActivationDenied` after writing
    ``agent.activation_rejected`` (a rejected item or an expired/timeout one)
    or ``agent.activation_denied`` (no approved item, or only non-human ones)
    — never a silent refusal.  The gate is re-verified before the state change
    (fail-closed freshness: a failing suite that landed after the request
    blocks), idempotent when already active.
    """
    if agent.status == "active":
        return agent
    tenant_id = agent.tenant_id

    grant = find_activation_grant(
        tenant_id, str(agent.id), exclude_request_id=agent.activation_approval_id
    )
    if grant is None:
        pending = _items(tenant_id, str(agent.id), (ApprovalRequest.Status.PENDING,)).first()
        rejected = (
            None
            if pending is not None
            else _items(
                tenant_id,
                str(agent.id),
                (ApprovalRequest.Status.REJECTED, ApprovalRequest.Status.EXPIRED),
            ).first()
        )
        if rejected is not None:
            code = (
                "activation_rejected"
                if rejected.status == ApprovalRequest.Status.REJECTED
                else "activation_expired"
            )
            action = ACTIVATION_REJECTED_ACTION
            message = (
                f"activation refused: the human decision was "
                f"{rejected.status} (agent is never activated on it — "
                "07 G-03 human-only, fail-closed)"
            )
        else:
            code = "no_approved_activation"
            action = ACTIVATION_DENIED_ACTION
            message = (
                "activation refused: no approved, human-decided approval item "
                "for this agent (07 G-03 — the activation decision is human-only, "
                "fail-closed)"
            )
            if _only_non_human_grant(tenant_id, str(agent.id)):
                code = "human_only"
                message = (
                    "activation refused: the only approval item was not decided "
                    "by a human (auto-approve/self decisions never activate an agent)"
                )
        denial = ReceiptLedger.write(
            tenant_id,
            kind=Receipt.Kind.DENIAL,
            action=action,
            actor=actor,
            actor_lane=actor_lane,
            resource_type=ACTIVATION_RESOURCE_TYPE,
            resource_id=str(agent.id),
            outcome=Receipt.Outcome.DENIED,
            request_id=request_id,
            details={
                "code": code,
                "verb": ACTIVATION_VERB,
                "message": message,
                "agent_name": agent.name,
                "consumed_grant_id": agent.activation_approval_id,
            },
        )
        logger.warning(
            "Agent activation refused: agent=%s code=%s denial=%s",
            agent.id,
            code,
            denial.id,
        )
        raise ActivationDenied(code, message, denial_receipt_id=str(denial.id))

    # Fail-closed freshness: the gate is the hard precondition of activation,
    # not only of requesting it — a failing suite landed since blocks here too.
    verdict = evaluate_gate(tenant_id, str(agent.id))
    if not verdict.passed:
        raise _gate_refusal(tenant_id, agent, verdict)

    before_status = agent.status
    agent.status = "active"
    agent.activation_approval_id = str(grant.id)
    agent.save(update_fields=["status", "activation_approval_id", "updated_at"])

    run_ids = (grant.metadata or {}).get("gate", {}).get("run_ids", [])
    ReceiptLedger.write(
        tenant_id,
        kind=Receipt.Kind.MUTATION,
        action=ACTIVATED_ACTION,
        actor=actor,
        actor_lane=actor_lane,
        resource_type=ACTIVATION_RESOURCE_TYPE,
        resource_id=str(agent.id),
        outcome=Receipt.Outcome.SUCCESS,
        before={"status": before_status},
        after={"status": agent.status, "approval_request_id": str(grant.id)},
        request_id=request_id,
        details={
            "agent_name": agent.name,
            "verb": ACTIVATION_VERB,
            "approval_request_id": str(grant.id),
            "approver_id": grant.approver_id,
            "gate": {"passed": True, "run_ids": run_ids},
        },
    )
    from apps.core.models import AuditLog

    AuditLog.objects.create(
        actor=actor,
        action=ACTIVATION_AUDIT_ACTION,
        resource_type=ACTIVATION_RESOURCE_TYPE,
        resource_id=str(agent.id),
        outcome="success",
        details={
            "from": before_status,
            "to": agent.status,
            "lane": actor_lane,
            "approval_request_id": str(grant.id),
            "approver_id": grant.approver_id,
        },
        tenant_id=tenant_id,
    )
    logger.info(
        "Agent activated behind gate + human grant: agent=%s grant=%s approver=%s",
        agent.id,
        grant.id,
        grant.approver_id,
    )
    return agent


def is_activation_granted(agent) -> bool:
    """The fail-closed truth check: does THIS agent hold a live activation grant?

    True only when the agent is active AND its consumed grant points at an
    approved, human-decided item of the ONE approvals queue.  Legacy ``active``
    rows, DB-surgery activations and auto-approved items answer False — they
    are not a proven human activation (07 G-03).
    """
    if agent.status != "active" or not agent.activation_approval_id:
        return False
    grant = (
        _items(
            agent.tenant_id,
            str(agent.id),
            (ApprovalRequest.Status.APPROVED,),
        )
        .filter(id=agent.activation_approval_id)
        .first()
    )
    return grant is not None and _human_decided(grant)


def apply_approved_activations() -> int:
    """Runner-side loop closer: apply every granted-but-unapplied activation.

    Mirrors the scheduler's ``apply_approved_enables``: a decided grant is not
    applied at decision time (``apps.approvals`` exposes no post-decision hook);
    this sweep and the activation verbs apply it.  A grant that is not
    human-decided is skipped fail-closed (no state change); the explicit
    :func:`apply_activation` verb surfaces it with an explanatory receipt.
    """
    from apps.ml_platform.models import AgentDefinition

    activated = 0
    requests = ApprovalRequest.objects.filter(
        request_type=ApprovalRequest.RequestType.ACTION_EXECUTION,
        resource_type=ACTIVATION_RESOURCE_TYPE,
        status=ApprovalRequest.Status.APPROVED,
    ).order_by("approved_at", "created_at")
    for request in requests:
        tenant_id = request.tenant_id
        agent = AgentDefinition.objects.filter(id=request.resource_id, tenant_id=tenant_id).first()
        if agent is None or agent.status == "active":
            continue
        if str(request.id) == agent.activation_approval_id:
            continue
        if not _human_decided(request):
            continue
        apply_activation(agent, actor=SYSTEM_ACTOR)
        activated += 1
    return activated


def _only_non_human_grant(tenant_id: str, agent_id: str) -> bool:
    """True when an approved item exists but none of them is human-decided."""
    approved = _items(tenant_id, agent_id, (ApprovalRequest.Status.APPROVED,))
    return approved.exists() and not any(_human_decided(r) for r in approved)
