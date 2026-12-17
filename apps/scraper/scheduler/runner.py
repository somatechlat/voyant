"""PKG-W1 scheduler runner — the cron/trigger engine (PLAN-M5-02).

Fires stored ``ScrapeSchedule`` cron for real: when a schedule reaches its
trigger time the runner EXECUTES the stored job end-to-end and writes the
receipt (PLAN-GOV-02 — "every write path emits a receipt"). This module is
the in-repo scheduling engine; the job body executes through the scraper's
existing pure-execution dispatch (Temporal ``ScrapeWorkflow`` via
``apps.scraper.api_core._start_scrape_workflow`` — the very path
``POST /v1/scrape/start`` uses). The Kestra target stays design intent
(``target: Kestra via PKG-W1 adapter (not shipped)``): nothing here pretends
to be that adapter.

Firing semantics — deterministic and controlled-clock testable (no sleeps):

* a **slot** is a cron fire time (UTC, minute precision) of a schedule;
* per tick each due schedule fires at most ONE slot: the earliest slot after
  its last recorded one and at or before ``now``. Missed slots catch up one
  per tick — never a stampede;
* **exactly once** per (schedule, slot): the slot is claimed in the
  ``ScheduleFiring`` ledger under a DB unique constraint BEFORE execution —
  a concurrent runner that loses the claim executes nothing and receipts
  nothing (the ledger can never double-fire);
* **fail-closed gate** before execution: the schedule must hold a
  human-approved, unconsumed enable grant (``service.is_enable_granted``).
  A due schedule without one is DENIED with a denial receipt — legacy
  ``enabled`` rows and DB-surgery enables never fire;
* every outcome is receipted: ``schedule.fired`` · ``schedule.fire_failed``
  (outcome=failure) · ``schedule.fire_denied`` (kind=denial).

Screen 19 consumes :class:`SchedulerRunner` / ``tick`` as the service API;
screen 19's own views are NOT here (O-23 — 19 is the sole scheduling authority
of record; this runner exposes the engine, not a second surface).
"""

from __future__ import annotations

import logging
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any

from django.db import IntegrityError, transaction
from django.utils import timezone as tz

from apps.governance.models_receipts import Receipt
from apps.governance.receipts import ReceiptLedger

from .cron import CronExpression, CronExpressionError, InvalidTimezoneError
from .service import SYSTEM_ACTOR, apply_approved_enables, is_enable_granted

logger = logging.getLogger("voyant.scraper.scheduler")

__all__ = [
    "FiringOutcome",
    "SchedulerRunner",
    "execute_scheduled_job",
]

#: Executed when the run record was created and the job dispatched.
STATUS_EXECUTED = "executed"
STATUS_FAILED = "failed"
STATUS_DENIED = "denied"
STATUS_SKIPPED = "skipped"

Executor = Callable[[str, Any, Any], dict[str, Any]]


@dataclass
class FiringOutcome:
    """What one tick did about one schedule — honest, never optimistic."""

    schedule_id: str
    due_at: datetime | None
    status: str
    receipt_id: str = ""
    run_id: str = ""
    error: str = ""
    details: dict[str, Any] = field(default_factory=dict)


class SchedulerRunner:
    """The trigger engine. Stateless per tick; the clock is always explicit.

    ``executor`` is the job-body seam: production defaults to
    :func:`execute_scheduled_job` (the shared Temporal dispatch); tests
    substitute a recording executor so firing is provable with a controlled
    clock and no sleeps.
    """

    def __init__(self, *, executor: Executor | None = None, actor: str = SYSTEM_ACTOR):
        self._executor: Executor = executor or execute_scheduled_job
        self.actor = actor

    def tick(self, now: datetime | None = None) -> list[FiringOutcome]:
        """Run one scheduling pass at ``now`` (default: wall clock, UTC-aware).

        Order of operations: apply every granted enable first (an approval
        that landed since the last tick takes effect now), then evaluate
        firing for every enabled schedule. One slot per due schedule per tick.
        """
        now = _as_utc(now or tz.now())
        apply_approved_enables()
        outcomes: list[FiringOutcome] = []
        from apps.scraper.models import ScrapeSchedule

        for schedule in ScrapeSchedule.objects.filter(enabled=True).select_related("task"):
            outcome = self._fire_due(schedule, now)
            if outcome is not None:
                outcomes.append(outcome)
        return outcomes

    # ── internals ──────────────────────────────────────────────────────

    def _fire_due(self, schedule, now: datetime) -> FiringOutcome | None:
        from apps.scraper.models import ScheduleFiring

        slot = _due_slot(schedule, now)
        if slot is None:
            return None

        claim = _claim_slot(schedule, slot)
        if claim is None:
            # Lost the race to a concurrent runner for this very slot —
            # exactly-once holds: nothing executes, nothing receipts.
            logger.info(
                "Schedule slot already claimed (exactly-once): schedule=%s slot=%s",
                schedule.id,
                slot.isoformat(),
            )
            return FiringOutcome(
                schedule_id=str(schedule.id),
                due_at=slot,
                status=STATUS_SKIPPED,
                details={"reason": "slot_claimed_concurrently"},
            )

        if not is_enable_granted(schedule):
            denial = ReceiptLedger.write(
                schedule.tenant_id,
                kind=Receipt.Kind.DENIAL,
                action="schedule.fire_denied",
                actor=self.actor,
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
            claim.status = ScheduleFiring.Status.DENIED
            claim.receipt_id = str(denial.id)
            claim.save(update_fields=["status", "receipt_id", "updated_at"])
            logger.warning(
                "Schedule firing denied: schedule=%s slot=%s denial=%s",
                schedule.id,
                slot.isoformat(),
                denial.id,
            )
            return FiringOutcome(
                schedule_id=str(schedule.id),
                due_at=slot,
                status=STATUS_DENIED,
                receipt_id=str(denial.id),
            )

        try:
            result = self._executor(schedule.tenant_id, schedule, claim)
        except Exception as exc:  # noqa: BLE001 — every executor failure is receipted
            failure = ReceiptLedger.write(
                schedule.tenant_id,
                kind=Receipt.Kind.MUTATION,
                action="schedule.fire_failed",
                actor=self.actor,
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
                "Schedule firing failed: schedule=%s slot=%s", schedule.id, slot.isoformat()
            )
            return FiringOutcome(
                schedule_id=str(schedule.id),
                due_at=slot,
                status=STATUS_FAILED,
                receipt_id=str(failure.id),
                error=str(exc),
            )

        run_id = str(result.get("run_id", ""))
        receipt = ReceiptLedger.write(
            schedule.tenant_id,
            kind=Receipt.Kind.MUTATION,
            action="schedule.fired",
            actor=self.actor,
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
            "Schedule fired: schedule=%s slot=%s run=%s receipt=%s",
            schedule.id,
            slot.isoformat(),
            run_id,
            receipt.id,
        )
        return FiringOutcome(
            schedule_id=str(schedule.id),
            due_at=slot,
            status=STATUS_EXECUTED,
            receipt_id=str(receipt.id),
            run_id=run_id,
            details=result,
        )


def execute_scheduled_job(
    tenant_id: str,
    schedule,
    firing,
    *,
    dispatch: Callable[..., Any] | None = None,
) -> dict[str, Any]:
    """Execute the stored job of one firing — the default runner executor.

    Creates the per-run record (``ScrapeRun`` — a verified run record, the
    source-of-truth for trigger attribution) and dispatches the stored job
    through the SAME pure-execution path the API uses (Temporal
    ``ScrapeWorkflow``, workflow id ``scrape-<run id>``). The dispatch is
    asynchronous by design — like ``POST /v1/scrape/start``, a successful
    dispatch leaves the run row ``running``; completion bookkeeping is the
    workflow's, never faked here (``finalize_job`` transitions the run to its
    terminal state exactly once).

    Identity law — the two ids are DIFFERENT things and travel separately:
    ``job_id`` is the stored ``ScrapeJob`` PK (``schedule.task.job_id`` — every
    activity-side bookkeeping row keys on it) and ``run_id`` is the per-firing
    ``ScrapeRun`` PK. A run id is never dispatched as a job id (that seam once
    broke every Temporal bookkeeping write: artifact FK IntegrityError loops,
    silent 0-row job updates, runs stuck ``running``).

    ``dispatch`` is injectable so the executor's own bookkeeping is testable
    without a live workflow server; production uses
    ``apps.scraper.api_core._start_scrape_workflow``.
    """
    if dispatch is None:
        from apps.scraper.api_core import _start_scrape_workflow

        dispatch = _start_scrape_workflow

    from apps.scraper.models import ScrapeRun

    job = schedule.task
    urls = list(job.urls or [])
    run = ScrapeRun.objects.create(
        task=job,
        tenant_id=tenant_id,
        status=ScrapeRun.Status.RUNNING,
        trace_id=f"schedule-{schedule.id}:{firing.due_at.isoformat()}",
        started_at=tz.now(),
    )
    try:
        if not urls:
            # The workflow would fail as non-retryable and finalize_job would
            # never run — the run would be stuck `running` forever. Refuse
            # here instead so the run reaches a terminal state exactly once.
            raise ValueError(
                "scheduled job has no URLs — nothing to execute "
                "(run recorded failed; the slot stays claimed)"
            )
        dispatch(
            job_id=str(job.job_id),
            run_id=str(run.id),
            urls=urls,
            selectors=job.selectors,
            options=dict(job.options or {}),
            tenant_id=tenant_id,
        )
    except Exception:
        run.status = ScrapeRun.Status.FAILED
        run.completed_at = tz.now()
        run.duration_ms = 0
        run.save(update_fields=["status", "completed_at", "duration_ms", "updated_at"])
        raise
    return {
        "run_id": str(run.id),
        "job_id": str(job.job_id),
        "dispatch": "temporal.scrape_workflow",
        "urls": urls,
    }


# ── slot arithmetic (the controlled-clock core) ─────────────────────────


def _due_slot(schedule, now: datetime) -> datetime | None:
    """The slot this tick may fire: earliest cron time after the last one,
    at or before ``now``. Returns ``None`` when the schedule is not due.
    """
    from apps.scraper.models import ScheduleFiring

    try:
        expr = CronExpression.parse(schedule.cron_expr, schedule.timezone)
    except (CronExpressionError, InvalidTimezoneError) as exc:
        _receipt_bad_config(schedule, exc)
        return None

    last = (
        ScheduleFiring.objects.filter(schedule=schedule)
        .order_by("-due_at")
        .values_list("due_at", flat=True)
        .first()
    )
    cursor = last if last is not None else schedule.created_at
    slot = expr.next_after(_as_utc(cursor))
    return slot if slot <= now else None


def _claim_slot(schedule, slot: datetime):
    from apps.scraper.models import ScheduleFiring

    try:
        with transaction.atomic():
            return ScheduleFiring.objects.create(
                schedule=schedule,
                tenant_id=schedule.tenant_id,
                due_at=slot,
                status=ScheduleFiring.Status.PENDING,
            )
    except IntegrityError:
        # Unique constraint `uniq_schedule_firing_slot` — another runner
        # already claimed this exact slot. The ledger never double-fires.
        return None


def _receipt_bad_config(schedule, exc: Exception) -> None:
    """One explanatory receipt per broken config (deduped — not per tick)."""
    from apps.governance.models_receipts import Receipt as ReceiptModel

    if ReceiptModel.objects.filter(
        tenant_id=schedule.tenant_id,
        action="schedule.fire_denied",
        resource_type="ScrapeSchedule",
        resource_id=str(schedule.id),
        details__code="invalid_config",
    ).exists():
        return
    ReceiptLedger.write(
        schedule.tenant_id,
        kind=Receipt.Kind.DENIAL,
        action="schedule.fire_denied",
        actor=SYSTEM_ACTOR,
        actor_lane=Receipt.Lane.SYSTEM,
        resource_type="ScrapeSchedule",
        resource_id=str(schedule.id),
        outcome=Receipt.Outcome.DENIED,
        details={
            "code": "invalid_config",
            "message": f"schedule config cannot fire: {exc}",
            "cron_expr": schedule.cron_expr,
            "timezone": schedule.timezone,
        },
    )


def _as_utc(moment: datetime) -> datetime:
    if moment.tzinfo is None:
        raise CronExpressionError("naive datetime refused (fail-closed; nothing is assumed UTC)")
    return moment.astimezone(UTC)
