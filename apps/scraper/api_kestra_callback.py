"""Kestra -> Voyant API machine callback (service-auth route).

A Kestra schedule flow calls ``POST /v1/internal/kestra/scrape-start`` when the
trigger fires. The route declares SERVICE auth (the ONE service-auth table in
``apps/core/security/route_auth.py``): the bearer token is the shared callback
secret, compared in constant time, and ``X-Tenant-ID`` binds the tenant. No
JWT and no device token are accepted here, and the service token opens no
other route.

Firing contract (same ledger and receipts as PKG-W1):

* the stored job is the single source of truth for URLs, selectors, options;
* fail-closed gate: a schedule without an applied human-approved enable grant
  is DENIED with a ``schedule.fire_denied`` receipt (HTTP 403);
* exactly once per (schedule, slot): the ``ScheduleFiring`` unique constraint
  is the idempotency claim. A retried task for an already executed slot
  returns the existing run (HTTP 202, ``idempotent: true``) and dispatches
  nothing new;
* every outcome is receipted: ``schedule.fired`` / ``schedule.fire_failed``.
"""

from __future__ import annotations

import logging
from datetime import UTC, datetime

from django.db import IntegrityError, transaction
from ninja import Router, Schema
from ninja.errors import HttpError

from apps.core.middleware import get_tenant_id
from apps.core.security.route_auth import SERVICE_IDENTITY_REQUEST_ATTR

logger = logging.getLogger(__name__)

kestra_callback_router = Router(tags=["kestra-callback"], auth=None)

CALLBACK_ACTOR = "kestra-callback"


class KestraScrapeStartSchema(Schema):
    """Payload rendered by the compiled Kestra flow task."""

    schedule_id: str
    slot: str


class KestraScrapeStartOut(Schema):
    """Honest dispatch verdict returned to Kestra."""

    run_id: str
    job_id: str
    schedule_id: str
    slot: str
    idempotent: bool


def _parse_slot(raw: str) -> datetime:
    text = (raw or "").strip()
    if not text:
        raise HttpError(400, "slot is required")
    try:
        parsed = datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError as exc:
        raise HttpError(400, f"slot is not an ISO-8601 timestamp: {raw!r}") from exc
    if parsed.tzinfo is None:
        raise HttpError(400, "slot must carry a UTC offset")
    return parsed.astimezone(UTC)


@kestra_callback_router.post(
    "/scrape-start",
    response={202: KestraScrapeStartOut},
)
def kestra_scrape_start(request, payload: KestraScrapeStartSchema):
    """Dispatch one Kestra-fired schedule slot through the stored job."""
    from apps.governance.models_receipts import Receipt
    from apps.governance.receipts import ReceiptLedger
    from apps.scraper.models import ScheduleFiring, ScrapeSchedule
    from apps.scraper.scheduler.runner import execute_scheduled_job
    from apps.scraper.scheduler.service import is_enable_granted

    if getattr(request, SERVICE_IDENTITY_REQUEST_ATTR, None) is None:
        # Defence in depth: the middleware sets this only after token verify.
        raise HttpError(401, "Service authentication is required")

    tenant_id = get_tenant_id(request)
    if not tenant_id:
        raise HttpError(400, "X-Tenant-ID is required on a service callback")
    slot = _parse_slot(payload.slot)

    schedule = (
        ScrapeSchedule.objects.select_related("task")
        .filter(id=payload.schedule_id, tenant_id=tenant_id)
        .first()
    )
    if schedule is None:
        raise HttpError(404, f"scrape schedule {payload.schedule_id} not found in tenant")

    if not (schedule.enabled and is_enable_granted(schedule)):
        denial = ReceiptLedger.write(
            schedule.tenant_id,
            kind=Receipt.Kind.DENIAL,
            action="schedule.fire_denied",
            actor=CALLBACK_ACTOR,
            actor_lane=Receipt.Lane.SYSTEM,
            resource_type="ScrapeSchedule",
            resource_id=str(schedule.id),
            outcome=Receipt.Outcome.DENIED,
            details={
                "code": "enable_not_granted",
                "due_at": slot.isoformat(),
                "message": (
                    "firing refused: the schedule has no human-approved enable "
                    "grant (VOY-19-013 — trigger-enable is a human approval item)"
                ),
            },
        )
        logger.warning(
            "Kestra callback firing denied: schedule=%s slot=%s denial=%s",
            schedule.id,
            slot.isoformat(),
            denial.id,
        )
        raise HttpError(
            403,
            f"firing refused: schedule {schedule.id} has no applied enable grant "
            f"(denial receipt {denial.id})",
        )

    try:
        with transaction.atomic():
            claim = ScheduleFiring.objects.create(
                schedule=schedule,
                tenant_id=schedule.tenant_id,
                due_at=slot,
                status=ScheduleFiring.Status.PENDING,
            )
    except IntegrityError:
        existing = ScheduleFiring.objects.filter(schedule=schedule, due_at=slot).first()
        if existing is None:
            raise HttpError(409, f"slot {slot.isoformat()} claim conflict") from None
        if existing.status == ScheduleFiring.Status.EXECUTED and existing.run_id:
            logger.info(
                "Kestra callback duplicate fire (idempotent): schedule=%s slot=%s run=%s",
                schedule.id,
                slot.isoformat(),
                existing.run_id,
            )
            return 202, {
                "run_id": str(existing.run_id),
                "job_id": str(schedule.task.job_id),
                "schedule_id": str(schedule.id),
                "slot": slot.isoformat(),
                "idempotent": True,
            }
        raise HttpError(
            409,
            f"slot {slot.isoformat()} already claimed with status '{existing.status}'",
        ) from None

    try:
        result = execute_scheduled_job(schedule.tenant_id, schedule, claim)
    except Exception as exc:  # noqa: BLE001 — every executor failure is receipted
        failure = ReceiptLedger.write(
            schedule.tenant_id,
            kind=Receipt.Kind.MUTATION,
            action="schedule.fire_failed",
            actor=CALLBACK_ACTOR,
            actor_lane=Receipt.Lane.SYSTEM,
            resource_type="ScrapeSchedule",
            resource_id=str(schedule.id),
            outcome=Receipt.Outcome.FAILURE,
            details={"due_at": slot.isoformat(), "error": str(exc)},
        )
        claim.status = ScheduleFiring.Status.FAILED
        claim.receipt_id = str(failure.id)
        claim.error = str(exc)
        claim.save(update_fields=["status", "receipt_id", "error", "updated_at"])
        logger.exception(
            "Kestra callback firing failed: schedule=%s slot=%s",
            schedule.id,
            slot.isoformat(),
        )
        raise HttpError(
            500, f"schedule dispatch failed (failure receipt {failure.id}): {exc}"
        ) from exc

    run_id = str(result.get("run_id", ""))
    receipt = ReceiptLedger.write(
        schedule.tenant_id,
        kind=Receipt.Kind.MUTATION,
        action="schedule.fired",
        actor=CALLBACK_ACTOR,
        actor_lane=Receipt.Lane.SYSTEM,
        resource_type="ScrapeSchedule",
        resource_id=str(schedule.id),
        outcome=Receipt.Outcome.SUCCESS,
        before=None,
        after={"run_id": run_id, "due_at": slot.isoformat()},
        details={"due_at": slot.isoformat(), "cron_expr": schedule.cron_expr, **result},
        undo={"undoable": False},
    )
    claim.status = ScheduleFiring.Status.EXECUTED
    claim.receipt_id = str(receipt.id)
    claim.run_id = run_id
    claim.save(update_fields=["status", "receipt_id", "run_id", "updated_at"])
    logger.info(
        "Kestra callback fired: schedule=%s slot=%s run=%s receipt=%s",
        schedule.id,
        slot.isoformat(),
        run_id,
        receipt.id,
    )
    return 202, {
        "run_id": run_id,
        "job_id": str(result.get("job_id", "")),
        "schedule_id": str(schedule.id),
        "slot": slot.isoformat(),
        "idempotent": False,
    }
