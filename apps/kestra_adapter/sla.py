"""Schedule SLA breach detection → shared inbox + receipt (Phase 1.2 slice 6).

A schedule carries ``sla_minutes`` (default 90). A firing whose run exceeded
the threshold (or a still-running run past it) is a breach. Each breach writes
exactly ONE notification to the tenant shared inbox (``user_id="shared-inbox"``
— the dual-drive inbox bucket) and ONE ``schedule.sla_breached`` receipt,
deduped per (schedule, due_at) via the receipt ledger itself.

Fail-closed: a missing schedule realm or tenant is refused by the services;
nothing is guessed.
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from django.utils import timezone as tz

from apps.governance.models_receipts import Receipt
from apps.governance.receipts import ReceiptLedger

__all__ = ["SLA_ACTOR", "SHARED_INBOX", "sweep_schedule_sla"]

SLA_ACTOR = "system:sla-monitor"
#: The tenant shared inbox bucket (dual-drive inbox; not a human identity).
SHARED_INBOX = "shared-inbox"


def _already_breached(schedule: Any, slot_iso: str) -> bool:
    return Receipt.objects.filter(
        tenant_id=schedule.tenant_id,
        action="schedule.sla_breached",
        resource_type="ScrapeSchedule",
        resource_id=str(schedule.id),
        details__due_at=slot_iso,
    ).exists()


def sweep_schedule_sla(schedule: Any, *, now: datetime | None = None) -> list[dict[str, Any]]:
    """Evaluate the schedule's firings against ``sla_minutes``; return breaches."""
    from apps.notifications.services import NotificationService
    from apps.scraper.models import ScrapeRun

    now = (now or tz.now()).astimezone(UTC)
    breaches: list[dict[str, Any]] = []
    for firing in schedule.firings.select_related("schedule").all():
        if firing.status not in ("executed", "pending"):
            continue
        slot_iso = firing.due_at.astimezone(UTC).isoformat()
        run = (
            ScrapeRun.objects.filter(id=firing.run_id, tenant_id=schedule.tenant_id).first()
            if firing.run_id
            else None
        )
        if run is None:
            continue
        started = run.started_at
        ended = run.completed_at
        if started is None:
            continue
        elapsed = ((ended or now) - started).total_seconds() / 60.0
        if ended is not None and run.status not in ("running", "queued"):
            if elapsed <= schedule.sla_minutes:
                continue
        elif elapsed <= schedule.sla_minutes:
            continue
        if _already_breached(schedule, slot_iso):
            continue
        receipt = ReceiptLedger.write(
            schedule.tenant_id,
            kind=Receipt.Kind.MUTATION,
            action="schedule.sla_breached",
            actor=SLA_ACTOR,
            actor_lane=Receipt.Lane.SYSTEM,
            resource_type="ScrapeSchedule",
            resource_id=str(schedule.id),
            outcome=Receipt.Outcome.FAILURE,
            details={
                "due_at": slot_iso,
                "sla_minutes": int(schedule.sla_minutes),
                "elapsed_minutes": round(elapsed, 2),
                "run_id": str(run.id),
                "run_status": run.status,
            },
            undo={"undoable": False},
        )
        NotificationService.create(
            tenant_id=schedule.tenant_id,
            user_id=SHARED_INBOX,
            title=f"SLA breach: schedule {schedule.id}",
            message=(
                f"Schedule {schedule.id} slot {slot_iso} exceeded its "
                f"{schedule.sla_minutes} minute SLA ({elapsed:.1f} min, run {run.id})."
            ),
            notification_type="warning",
            resource_type="ScrapeSchedule",
            resource_id=str(schedule.id),
            realm=getattr(schedule, "realm", "") or "",
        )
        breaches.append(
            {
                "due_at": slot_iso,
                "sla_minutes": int(schedule.sla_minutes),
                "elapsed_minutes": round(elapsed, 2),
                "run_id": str(run.id),
                "receipt_id": str(receipt.id),
            }
        )
    return breaches
