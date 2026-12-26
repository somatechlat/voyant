"""Trigger-enable is a human approval item — routed through the ONE queue.

This module is the PKG-W1 scheduling service API for screen **19** (the sole
scheduling/gap authority, O-23) and the 06e schedules summary. It never
decides anything itself: every enable routes through the existing approvals
queue (O-11 · ``apps/approvals`` — **read-only here**; requests are created
through the existing ``ApprovalService.create_request``, decisions land via
the existing ``ApprovalService.approve``/``reject`` with their REJECT-SELF
gate). There is no second decision surface and no scheduler credential.

Laws enforced here (VOY-19-013 · AC-19-015 · AC-19-009):

* flows are created ``disabled: true`` — the schedules API create path forces
  it; nothing fires until an explicit enable is granted;
* enabling without an approved approval item is **impossible**: fail-closed
  with a denial receipt (``kind=denial``) — never a silent refusal;
* the grant must be **human-decided**: a system auto-approve rule, an empty
  approver or the requester's own decision never enables a trigger (agents
  hold no scheduler credentials — REJECT-SELF ×2);
* a grant is consumed exactly once (``ScrapeSchedule.enable_approval_id``) —
  pausing and re-enabling opens a NEW approval item;
* every write path emits a receipt (PLAN-GOV-02).
"""

from __future__ import annotations

import logging

from django.core.exceptions import ValidationError

from apps.approvals.models import ApprovalRequest
from apps.approvals.services import ApprovalService
from apps.governance.models_receipts import Receipt
from apps.governance.receipts import ReceiptLedger

logger = logging.getLogger("voyant.scraper.scheduler")

__all__ = [
    "SCHEDULE_ENABLE_VERB",
    "SCHEDULE_RESOURCE_TYPE",
    "SYSTEM_ACTOR",
    "ScheduleEnableRefused",
    "apply_approved_enables",
    "apply_enable",
    "find_enable_grant",
    "is_enable_granted",
    "request_enable",
]

#: ``action_execution`` is the live approval enum for schedule/flow decisions
#: (annex 19 §3 queue-type row); the verb disambiguates within the metadata.
SCHEDULE_RESOURCE_TYPE = "ScrapeSchedule"
SCHEDULE_ENABLE_VERB = "schedule.enable"

#: The engine's own principal — never a human, never an agent lane.
SYSTEM_ACTOR = "system:scheduler-runner"

#: What ``ApprovalService`` records as approver when a rule auto-approved the
#: request without a human decision. A schedule trigger never enables on one.
_AUTO_APPROVER = "system-auto-approve"


class ScheduleEnableRefused(Exception):
    """An enable the service refused — explanatory, fail-closed, receipted."""

    def __init__(self, code: str, message: str, denial_receipt_id: str | None = None):
        self.code = code
        self.denial_receipt_id = denial_receipt_id
        super().__init__(message)


def _load_schedule(tenant_id: str, schedule_id: str):
    from apps.scraper.models import ScrapeSchedule

    return ScrapeSchedule.objects.get(id=schedule_id, tenant_id=tenant_id)


def _human_decided(request: ApprovalRequest) -> bool:
    """True when a human (not the requester, not a rule) approved the item."""
    approver = (request.approver_id or "").strip()
    if not approver or approver == _AUTO_APPROVER:
        return False
    return approver != request.requester_id


def find_enable_grant(
    tenant_id: str,
    schedule_id: str,
    *,
    exclude_request_id: str = "",
) -> ApprovalRequest | None:
    """The oldest approved, human-decided enable item not yet consumed.

    ``exclude_request_id`` is the grant already recorded on the schedule
    (``enable_approval_id``): a consumed grant never re-grants — re-enabling
    after a pause requires a fresh approval item (VOY-19-013).
    """
    grants = ApprovalRequest.objects.filter(
        tenant_id=tenant_id,
        request_type=ApprovalRequest.RequestType.ACTION_EXECUTION,
        resource_type=SCHEDULE_RESOURCE_TYPE,
        resource_id=str(schedule_id),
        status=ApprovalRequest.Status.APPROVED,
    ).order_by("approved_at", "created_at")
    for request in grants:
        if str(request.id) == exclude_request_id:
            continue
        if _human_decided(request):
            return request
    return None


def request_enable(
    tenant_id: str,
    schedule_id: str,
    requester_id: str,
    *,
    reason: str = "",
    actor_lane: str = Receipt.Lane.USER,
    request_id: str = "",
) -> ApprovalRequest:
    """Open (or return) the ONE ``human-only`` enable approval item.

    The item lands in ``/approvals`` + the shared inbox as ``action_execution``
    (annex 19 §3). Creating it is a write path → receipt
    (``schedule.enable_requested``). Returns the pending item — or, when an
    unconsumed human-approved grant already exists, that grant untouched:
    requesting is not enabling (``apply_enable`` applies).
    """
    schedule = _load_schedule(tenant_id, schedule_id)
    pending = (
        ApprovalRequest.objects.filter(
            tenant_id=tenant_id,
            request_type=ApprovalRequest.RequestType.ACTION_EXECUTION,
            resource_type=SCHEDULE_RESOURCE_TYPE,
            resource_id=str(schedule_id),
            status=ApprovalRequest.Status.PENDING,
        )
        .order_by("created_at")
        .first()
    )
    if pending is not None:
        return pending

    grant = find_enable_grant(
        tenant_id, schedule_id, exclude_request_id=schedule.enable_approval_id
    )
    if grant is not None:
        return grant

    request = ApprovalService.create_request(
        tenant_id=tenant_id,
        request_type=ApprovalRequest.RequestType.ACTION_EXECUTION,
        resource_type=SCHEDULE_RESOURCE_TYPE,
        resource_id=str(schedule.id),
        requester_id=requester_id,
        reason=reason or "Trigger-enable of a stored schedule (VOY-19-013 human-only)",
        metadata={"verb": SCHEDULE_ENABLE_VERB, "cron_expr": schedule.cron_expr},
        # Realm identity (VOY-ARCH-LAW-00 §7 — no fallbacks): the schedule's
        # own realm claim is the stated source in chain (the schedule IS the
        # resource being approved) — stated verbatim, never invented; a blank
        # claim is REFUSED by the service with a named reason.
        realm=schedule.realm,
    )
    ReceiptLedger.write(
        tenant_id,
        kind=Receipt.Kind.MUTATION,
        action="schedule.enable_requested",
        actor=requester_id,
        actor_lane=actor_lane,
        resource_type=SCHEDULE_RESOURCE_TYPE,
        resource_id=str(schedule.id),
        outcome=Receipt.Outcome.SUCCESS,
        before={"enabled": schedule.enabled},
        after={"enabled": schedule.enabled, "approval_request_id": str(request.id)},
        request_id=request_id,
        details={"verb": SCHEDULE_ENABLE_VERB},
        undo={"undoable": False},
    )
    logger.info(
        "Schedule enable requested: schedule=%s tenant=%s request=%s requester=%s",
        schedule.id,
        tenant_id,
        request.id,
        requester_id,
    )
    return request


def apply_enable(
    tenant_id: str,
    schedule_id: str,
    *,
    actor: str = SYSTEM_ACTOR,
    actor_lane: str = Receipt.Lane.SYSTEM,
    request_id: str = "",
):
    """Apply a granted enable — fail-closed, with a denial receipt on refusal.

    Only an approved, human-decided, unconsumed approval item enables a
    trigger. Every other case raises :class:`ScheduleEnableRefused` after
    writing a ``schedule.enable_denied`` denial receipt (never a silent
    refusal). Idempotent: an already-enabled schedule is returned untouched.
    """
    schedule = _load_schedule(tenant_id, schedule_id)
    if schedule.enabled:
        return schedule

    grant = find_enable_grant(
        tenant_id, schedule_id, exclude_request_id=schedule.enable_approval_id
    )
    if grant is None:
        code = "no_approved_enable"
        message = (
            "trigger-enable refused: no approved human-decided approval item "
            "for this schedule (VOY-19-013 — human-only, fail-closed)"
        )
        if _only_non_human_grant(tenant_id, schedule_id):
            code = "human_only"
            message = (
                "trigger-enable refused: the only approval item was not decided "
                "by a human (auto-approve/self decisions never enable a trigger)"
            )
        denial = ReceiptLedger.write(
            tenant_id,
            kind=Receipt.Kind.DENIAL,
            action="schedule.enable_denied",
            actor=actor,
            actor_lane=actor_lane,
            resource_type=SCHEDULE_RESOURCE_TYPE,
            resource_id=str(schedule.id),
            outcome=Receipt.Outcome.DENIED,
            request_id=request_id,
            details={
                "code": code,
                "verb": SCHEDULE_ENABLE_VERB,
                "message": message,
                "consumed_grant_id": schedule.enable_approval_id,
            },
        )
        logger.warning(
            "Schedule enable refused: schedule=%s code=%s denial=%s",
            schedule.id,
            code,
            denial.id,
        )
        raise ScheduleEnableRefused(code, message, denial_receipt_id=str(denial.id))

    before = {"enabled": schedule.enabled, "enable_approval_id": schedule.enable_approval_id}
    schedule.enabled = True
    schedule.enable_approval_id = str(grant.id)
    schedule.save(update_fields=["enabled", "enable_approval_id", "updated_at"])

    # Kestra is the ONE execution engine (VOY-ARCH-LAW-00): applying the grant
    # flips the trigger through the approved path. If the engine refuses or is
    # unreachable, the enable is rolled back fail-closed with a failure receipt
    # and a refused schedule (never "enabled in DB, disabled in the engine").
    try:
        from apps.kestra_adapter import KestraClient, enable_trigger_from_grant

        engine_result = enable_trigger_from_grant(schedule, KestraClient(), request_id=request_id)
    except Exception as exc:
        from apps.kestra_adapter import KestraError, TriggerEnableError

        if not isinstance(exc, (KestraError, TriggerEnableError)):
            raise
        schedule.enabled = before["enabled"]
        schedule.enable_approval_id = before["enable_approval_id"]
        schedule.save(update_fields=["enabled", "enable_approval_id", "updated_at"])
        failure = ReceiptLedger.write(
            tenant_id,
            kind=Receipt.Kind.MUTATION,
            action="schedule.trigger_enable_failed",
            actor=actor,
            actor_lane=actor_lane,
            resource_type=SCHEDULE_RESOURCE_TYPE,
            resource_id=str(schedule.id),
            outcome=Receipt.Outcome.FAILURE,
            request_id=request_id,
            details={
                "code": getattr(exc, "code", "engine_error"),
                "message": str(exc),
                "approval_request_id": str(grant.id),
            },
        )
        logger.warning(
            "Schedule enable rolled back (engine failed): schedule=%s error=%s receipt=%s",
            schedule.id,
            exc,
            failure.id,
        )
        raise ScheduleEnableRefused(
            "engine_unavailable",
            f"trigger-enable refused: the execution engine did not accept the flip ({exc})",
            denial_receipt_id=str(failure.id),
        ) from exc

    ReceiptLedger.write(
        tenant_id,
        kind=Receipt.Kind.MUTATION,
        action="schedule.enabled",
        actor=actor,
        actor_lane=actor_lane,
        resource_type=SCHEDULE_RESOURCE_TYPE,
        resource_id=str(schedule.id),
        outcome=Receipt.Outcome.SUCCESS,
        before=before,
        after={"enabled": True, "enable_approval_id": str(grant.id)},
        request_id=request_id,
        details={
            "verb": SCHEDULE_ENABLE_VERB,
            "approval_request_id": str(grant.id),
            "approver_id": grant.approver_id,
            "kestra_namespace": engine_result["namespace"],
            "kestra_flow_id": engine_result["flow_id"],
            "kestra_revision": engine_result["revision"],
            "kestra_trigger_receipt_id": engine_result["receipt_id"],
        },
        undo={"undoable": False},
    )
    logger.info(
        "Schedule enabled: schedule=%s tenant=%s grant=%s approver=%s",
        schedule.id,
        tenant_id,
        grant.id,
        grant.approver_id,
    )
    return schedule


def is_enable_granted(schedule) -> bool:
    """The fail-closed firing gate: does THIS schedule hold a live enable grant?

    True only when the schedule is enabled AND its consumed grant
    (``enable_approval_id``) points at an approved, human-decided approval
    item of the ONE approvals queue. Legacy ``enabled`` rows, DB-surgery
    enables and auto-approved items answer False — they never fire.
    """
    if not schedule.enabled or not schedule.enable_approval_id:
        return False
    try:
        grant = ApprovalRequest.objects.filter(
            id=schedule.enable_approval_id,
            tenant_id=schedule.tenant_id,
            request_type=ApprovalRequest.RequestType.ACTION_EXECUTION,
            resource_type=SCHEDULE_RESOURCE_TYPE,
            resource_id=str(schedule.id),
            status=ApprovalRequest.Status.APPROVED,
        ).first()
    except (ValueError, ValidationError):
        # A grant id that is not even a UUID is unverifiable → fail-closed.
        return False
    return grant is not None and _human_decided(grant)


def apply_approved_enables() -> int:
    """Runner-side loop closer: apply every granted-but-unapplied enable.

    Called at the top of every runner tick. Returns the number of schedules
    enabled. A grant that is not human-decided is skipped fail-closed (no
    state change, no firing); the explicit ``apply_enable`` verb surfaces it
    with an explanatory denial receipt.
    """
    from apps.scraper.models import ScrapeSchedule

    enabled = 0
    requests = ApprovalRequest.objects.filter(
        request_type=ApprovalRequest.RequestType.ACTION_EXECUTION,
        resource_type=SCHEDULE_RESOURCE_TYPE,
        status=ApprovalRequest.Status.APPROVED,
    ).order_by("approved_at", "created_at")
    for request in requests:
        tenant_id = request.tenant_id
        schedule = ScrapeSchedule.objects.filter(
            id=request.resource_id, tenant_id=tenant_id
        ).first()
        if schedule is None or schedule.enabled:
            continue
        if str(request.id) == schedule.enable_approval_id:
            continue
        if not _human_decided(request):
            continue
        apply_enable(tenant_id, str(schedule.id))
        enabled += 1
    return enabled


def _only_non_human_grant(tenant_id: str, schedule_id: str) -> bool:
    """True when an approved item exists but none of them is human-decided."""
    approved = ApprovalRequest.objects.filter(
        tenant_id=tenant_id,
        request_type=ApprovalRequest.RequestType.ACTION_EXECUTION,
        resource_type=SCHEDULE_RESOURCE_TYPE,
        resource_id=str(schedule_id),
        status=ApprovalRequest.Status.APPROVED,
    )
    return approved.exists() and not any(_human_decided(r) for r in approved)
