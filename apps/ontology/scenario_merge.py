"""Ontology scenario merge — human-approved gate (T-05 · REJECT-SELF).

Merging a scenario into the main ontology is an ontology-changing approval
verb. It runs through the ONE approvals queue (``apps/approvals`` — read-only
here; requests are created through ``ApprovalService.create_request`` and
decided by humans through the existing verbs with their REJECT-SELF gate):

* a pending or rejected item never merges — the service refuses with a denial
  receipt (``ontology.scenario.merge_denied``), fail-closed;
* the grant must be **human-decided**: an empty approver, an auto-approve rule
  (``system-auto-approve``) or the requester's own decision never merges;
* requesting opens ONE ``action_execution`` item (idempotent while pending or
  granted); applying writes ``ontology.scenario.merged``.
"""

from __future__ import annotations

import logging

from apps.approvals.models import ApprovalRequest
from apps.approvals.services import ApprovalService
from apps.governance.models_receipts import Receipt
from apps.governance.receipts import ReceiptLedger
from apps.ontology.scenarios import ScenarioStatus

logger = logging.getLogger(__name__)

__all__ = [
    "MERGE_DENIED_ACTION",
    "MERGE_REQUESTED_ACTION",
    "MERGED_ACTION",
    "MERGE_VERB",
    "SCENARIO_RESOURCE_TYPE",
    "ScenarioMergeRefused",
    "apply_scenario_merge",
    "find_merge_grant",
    "request_scenario_merge",
]

#: Approval item identity: the ontology scenario is the resource.
SCENARIO_RESOURCE_TYPE = "OntologyScenario"
MERGE_VERB = "ontology.scenario.merge"

MERGE_REQUESTED_ACTION = "ontology.scenario.merge_requested"
MERGED_ACTION = "ontology.scenario.merged"
MERGE_DENIED_ACTION = "ontology.scenario.merge_denied"

#: What ``ApprovalService`` records when a rule auto-approved the item.
_AUTO_APPROVER = "system-auto-approve"


class ScenarioMergeRefused(Exception):
    """A scenario merge the service refused — fail-closed, receipted."""

    def __init__(self, code: str, message: str, denial_receipt_id: str | None = None):
        self.code = code
        self.denial_receipt_id = denial_receipt_id
        super().__init__(message)


def _human_decided(request: ApprovalRequest) -> bool:
    """True when a human (not the requester, not a rule) approved the item."""
    approver = (request.approver_id or "").strip()
    if not approver or approver == _AUTO_APPROVER:
        return False
    return approver != request.requester_id


def _items(tenant_id: str, scenario_id: str, statuses: tuple[str, ...]):
    return ApprovalRequest.objects.filter(
        tenant_id=tenant_id,
        request_type=ApprovalRequest.RequestType.ACTION_EXECUTION,
        resource_type=SCENARIO_RESOURCE_TYPE,
        resource_id=str(scenario_id),
        status__in=statuses,
    ).order_by("created_at")


def _refuse(
    tenant_id: str, scenario, *, actor: str, code: str, message: str
) -> ScenarioMergeRefused:
    denial = ReceiptLedger.write(
        tenant_id,
        kind=Receipt.Kind.DENIAL,
        action=MERGE_DENIED_ACTION,
        actor=actor,
        actor_lane=Receipt.Lane.USER,
        resource_type=SCENARIO_RESOURCE_TYPE,
        resource_id=str(scenario.id),
        outcome=Receipt.Outcome.DENIED,
        details={
            "code": code,
            "verb": MERGE_VERB,
            "message": message,
            "scenario_name": scenario.name,
        },
    )
    logger.warning(
        "Scenario merge refused: scenario=%s code=%s denial=%s", scenario.id, code, denial.id
    )
    return ScenarioMergeRefused(code, message, denial_receipt_id=str(denial.id))


def find_merge_grant(tenant_id: str, scenario_id: str) -> ApprovalRequest | None:
    """The approved, human-decided merge item for this scenario, if any."""
    for request in _items(tenant_id, scenario_id, (ApprovalRequest.Status.APPROVED,)):
        if _human_decided(request):
            return request
    return None


def request_scenario_merge(
    scenario,
    *,
    actor: str,
    realm: str,
    reason: str = "",
    request_id: str = "",
) -> ApprovalRequest:
    """Open (or return) the ONE human approval item for a scenario merge.

    ``realm`` is the caller's stated realm claim — blank is refused (a realm is
    never invented). A pending item or an unconsumed human-approved grant is
    returned as-is; requesting is not merging.
    """
    tenant_id = scenario.tenant_id
    if scenario.status not in (ScenarioStatus.DRAFT, ScenarioStatus.REVIEW):
        raise _refuse(
            tenant_id,
            scenario,
            actor=actor,
            code="scenario_not_mergeable",
            message=f"merge refused: scenario status '{scenario.status}' cannot be merged",
        )
    pending = _items(tenant_id, str(scenario.id), (ApprovalRequest.Status.PENDING,)).first()
    if pending is not None:
        return pending
    grant = find_merge_grant(tenant_id, str(scenario.id))
    if grant is not None:
        return grant
    if not (realm or "").strip():
        raise _refuse(
            tenant_id,
            scenario,
            actor=actor,
            code="realm_required",
            message="merge refused: the caller has no realm claim; a realm is never invented",
        )

    request = ApprovalService.create_request(
        tenant_id=tenant_id,
        realm=realm,
        request_type=ApprovalRequest.RequestType.ACTION_EXECUTION,
        resource_type=SCENARIO_RESOURCE_TYPE,
        resource_id=str(scenario.id),
        requester_id=actor,
        reason=reason or f"Merge ontology scenario '{scenario.name}' into the main ontology",
        metadata={"verb": MERGE_VERB, "scenario_name": scenario.name},
    )
    ReceiptLedger.write(
        tenant_id,
        kind=Receipt.Kind.MUTATION,
        action=MERGE_REQUESTED_ACTION,
        actor=actor,
        actor_lane=Receipt.Lane.USER,
        resource_type=SCENARIO_RESOURCE_TYPE,
        resource_id=str(scenario.id),
        outcome=Receipt.Outcome.SUCCESS,
        before={"status": scenario.status},
        after={"status": scenario.status, "approval_request_id": str(request.id)},
        request_id=request_id,
        details={"verb": MERGE_VERB, "scenario_name": scenario.name},
        undo={"undoable": False},
    )
    logger.info(
        "Scenario merge requested: scenario=%s tenant=%s request=%s requester=%s",
        scenario.id,
        tenant_id,
        request.id,
        actor,
    )
    return request


def apply_scenario_merge(
    scenario,
    *,
    actor: str,
    request_id: str = "",
    actor_lane: str = Receipt.Lane.USER,
):
    """Apply the human decision on the pending merge; fail-closed, receipted."""
    from apps.ontology.scenarios import ScenarioService

    tenant_id = scenario.tenant_id
    grant = find_merge_grant(tenant_id, str(scenario.id))
    if grant is None:
        pending = _items(tenant_id, str(scenario.id), (ApprovalRequest.Status.PENDING,)).first()
        rejected = (
            None
            if pending is not None
            else _items(
                tenant_id,
                str(scenario.id),
                (ApprovalRequest.Status.REJECTED, ApprovalRequest.Status.EXPIRED),
            ).first()
        )
        if rejected is not None:
            code = (
                "merge_rejected"
                if rejected.status == ApprovalRequest.Status.REJECTED
                else "merge_expired"
            )
            message = (
                f"merge refused: the human decision was {rejected.status} "
                "(a scenario is never merged on it)"
            )
        else:
            code = "no_approved_merge"
            message = (
                "merge refused: no approved, human-decided approval item for this "
                "scenario (T-05 — human-only, fail-closed)"
            )
            approved = _items(tenant_id, str(scenario.id), (ApprovalRequest.Status.APPROVED,))
            if approved.exists() and not any(_human_decided(r) for r in approved):
                code = "human_only"
                message = (
                    "merge refused: the only approval item was not decided by a human "
                    "(auto-approve and self decisions never merge a scenario)"
                )
        raise _refuse(tenant_id, scenario, actor=actor, code=code, message=message)

    before_status = scenario.status
    scenario.status = ScenarioStatus.APPROVED
    result = ScenarioService(tenant_id=tenant_id).merge_to_main(str(scenario.id))
    ReceiptLedger.write(
        tenant_id,
        kind=Receipt.Kind.MUTATION,
        action=MERGED_ACTION,
        actor=actor,
        actor_lane=actor_lane,
        resource_type=SCENARIO_RESOURCE_TYPE,
        resource_id=str(scenario.id),
        outcome=Receipt.Outcome.SUCCESS if result.success else Receipt.Outcome.FAILURE,
        before={"status": before_status},
        after={"status": scenario.status, "applied_changes": result.applied_changes},
        request_id=request_id,
        details={
            "verb": MERGE_VERB,
            "approval_request_id": str(grant.id),
            "approver_id": grant.approver_id,
            "conflicts": result.conflicts,
        },
        undo={"undoable": False},
    )
    logger.info(
        "Scenario merged behind human grant: scenario=%s grant=%s approver=%s applied=%s",
        scenario.id,
        grant.id,
        grant.approver_id,
        result.applied_changes,
    )
    return result
