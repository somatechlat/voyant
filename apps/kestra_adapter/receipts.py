"""Kestra execution → Voyant receipt bridge (PKG-Kestra-adapter, slice 4).

Every Kestra execution of a Voyant-compiled flow writes exactly one receipt
and one ``ScheduleFiring`` ledger row (PLAN-GOV-02):

* the ledger row is keyed by the schedule and the Kestra trigger slot
  (``scheduledDate``) — the existing unique constraint on
  ``(schedule, due_at)`` is the exactly-once backstop, so polling the same
  execution twice never double-receipts;
* a terminal execution maps to ``schedule.fired`` (outcome success) or
  ``schedule.fire_failed`` (outcome failure, error = Kestra state); a still
  running execution writes nothing yet and reports ``pending``;
* the receipt carries the Kestra execution id, state, task-run attempts and
  the run id returned by the Voyant API callback (when the task produced one).
  Missing engine fields raise a named error — nothing is guessed.
"""

from __future__ import annotations

import json
import logging
from datetime import UTC, datetime
from typing import Any

from django.db import IntegrityError, transaction

from apps.governance.models_receipts import Receipt
from apps.governance.receipts import ReceiptLedger

from .client import KestraClient
from .flows import namespace_for_tenant, scrape_flow_id

logger = logging.getLogger("voyant.kestra_adapter.receipts")

__all__ = [
    "ExecutionPayloadError",
    "ingest_execution",
    "poll_schedule_executions",
]

#: Kestra terminal success state.
_SUCCESS_STATES = {"SUCCESS"}
#: Kestra terminal failure states.
_FAILURE_STATES = {"FAILED", "KILLED", "WARNING", "CANCELLED"}


class ExecutionPayloadError(ValueError):
    """A Kestra execution payload misses a field the receipt needs."""


def _state_current(execution: dict[str, Any]) -> str:
    state = execution.get("state")
    if not isinstance(state, dict):
        raise ExecutionPayloadError("Kestra execution carries no state object")
    current = state.get("current")
    if not isinstance(current, str) or not current:
        raise ExecutionPayloadError("Kestra execution state carries no current value")
    return current


def _is_schedule_execution(execution: dict[str, Any]) -> bool:
    trigger = execution.get("trigger")
    return (
        isinstance(trigger, dict)
        and trigger.get("type") == "io.kestra.plugin.core.trigger.Schedule"
    )


def _scheduled_slot(execution: dict[str, Any]) -> datetime:
    """The trigger slot of a Schedule-triggered Kestra v2.1 execution.

    Live v2.1.2 shape: ``trigger.variables.date`` is the exact cron slot
    (``...T14:08:00.000000Z``); the top-level ``scheduleDate`` carries the
    engine's evaluation instant. The slot is taken from ``variables.date``
    (minute precision, same value the runner claims), falling back to the
    top-level ``scheduleDate`` only when the variable is absent.
    """
    trigger = execution.get("trigger")
    variables = trigger.get("variables") if isinstance(trigger, dict) else None
    raw = variables.get("date") if isinstance(variables, dict) else None
    if not isinstance(raw, str) or not raw:
        raw = execution.get("scheduleDate")
    if not isinstance(raw, str) or not raw:
        raise ExecutionPayloadError(
            "Kestra schedule execution carries no trigger slot (variables.date / scheduleDate)"
        )
    try:
        parsed = datetime.fromisoformat(raw.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ExecutionPayloadError(f"Kestra trigger slot is not ISO-8601: {raw!r}") from exc
    if parsed.tzinfo is None:
        raise ExecutionPayloadError(f"Kestra trigger slot has no timezone: {raw!r}")
    return parsed.astimezone(UTC).replace(microsecond=0)


def _task_attempts(execution: dict[str, Any]) -> list[dict[str, Any]]:
    rows = execution.get("taskRunList")
    if not isinstance(rows, list):
        return []
    attempts: list[dict[str, Any]] = []
    for run in rows:
        if not isinstance(run, dict):
            continue
        task_id = run.get("taskId")
        current = (run.get("state") or {}).get("current")
        run_attempts = run.get("attempts") or []
        attempts.append(
            {
                "task_id": task_id,
                "state": current,
                "attempts": len(run_attempts) if isinstance(run_attempts, list) else 0,
            }
        )
    return attempts


def _callback_run_id(execution: dict[str, Any]) -> str:
    """The ``run_id`` returned by the Voyant API callback, when present."""
    rows = execution.get("taskRunList")
    if not isinstance(rows, list):
        return ""
    for run in rows:
        if not isinstance(run, dict) or run.get("taskId") != "start_scrape":
            continue
        outputs = run.get("outputs")
        if not isinstance(outputs, dict):
            continue
        body = outputs.get("body")
        if isinstance(body, str):
            try:
                body = json.loads(body)
            except ValueError:
                body = None
        if isinstance(body, dict) and isinstance(body.get("run_id"), str):
            return body["run_id"]
    return ""


def ingest_execution(
    schedule: Any,
    execution: dict[str, Any],
    *,
    actor: str = "system:kestra-adapter",
) -> dict[str, Any]:
    """Record one Kestra execution as a firing row + receipt (idempotent)."""
    from apps.scraper.models import ScheduleFiring

    if not isinstance(execution, dict):
        raise ExecutionPayloadError("Kestra execution is not a JSON object")
    execution_id = execution.get("id")
    if not isinstance(execution_id, str) or not execution_id:
        raise ExecutionPayloadError("Kestra execution carries no id")

    namespace = execution.get("namespace")
    flow_id = execution.get("flowId")
    expected_namespace = namespace_for_tenant(str(schedule.tenant_id))
    expected_flow = scrape_flow_id(schedule)
    if namespace != expected_namespace or flow_id != expected_flow:
        raise ExecutionPayloadError(
            f"execution {execution_id} belongs to {namespace}.{flow_id}, not "
            f"{expected_namespace}.{expected_flow}"
        )

    if not _is_schedule_execution(execution):
        return {
            "action": "ignored",
            "reason": "not_a_schedule_execution",
            "kestra_execution_id": execution_id,
        }
    slot = _scheduled_slot(execution)
    current = _state_current(execution)
    attempts = _task_attempts(execution)
    run_id = _callback_run_id(execution)

    try:
        with transaction.atomic():
            firing, created = ScheduleFiring.objects.get_or_create(
                schedule=schedule,
                due_at=slot,
                defaults={
                    "tenant_id": schedule.tenant_id,
                    "status": ScheduleFiring.Status.PENDING,
                },
            )
    except IntegrityError:
        firing = ScheduleFiring.objects.get(schedule=schedule, due_at=slot)
        created = False

    if firing.status != ScheduleFiring.Status.PENDING:
        return {
            "action": "duplicate",
            "slot": slot.isoformat(),
            "status": firing.status,
            "receipt_id": firing.receipt_id,
            "kestra_execution_id": execution_id,
        }
    if current not in _SUCCESS_STATES and current not in _FAILURE_STATES:
        return {
            "action": "pending",
            "slot": slot.isoformat(),
            "status": firing.status,
            "kestra_execution_id": execution_id,
            "kestra_state": current,
        }

    success = current in _SUCCESS_STATES
    details = {
        "kestra_execution_id": execution_id,
        "kestra_state": current,
        "flow_id": flow_id,
        "namespace": namespace,
        "due_at": slot.isoformat(),
        "task_attempts": attempts,
        "run_id": run_id,
    }
    if success:
        receipt = ReceiptLedger.write(
            schedule.tenant_id,
            kind=Receipt.Kind.MUTATION,
            action="schedule.fired",
            actor=actor,
            actor_lane=Receipt.Lane.SYSTEM,
            resource_type="ScrapeSchedule",
            resource_id=str(schedule.id),
            outcome=Receipt.Outcome.SUCCESS,
            before=None,
            after={"run_id": run_id, "due_at": slot.isoformat()},
            details=details,
            undo={"undoable": False},
        )
        firing.status = ScheduleFiring.Status.EXECUTED
        firing.run_id = run_id
        firing.error = ""
    else:
        receipt = ReceiptLedger.write(
            schedule.tenant_id,
            kind=Receipt.Kind.MUTATION,
            action="schedule.fire_failed",
            actor=actor,
            actor_lane=Receipt.Lane.SYSTEM,
            resource_type="ScrapeSchedule",
            resource_id=str(schedule.id),
            outcome=Receipt.Outcome.FAILURE,
            details=details,
            undo={"undoable": False},
        )
        firing.status = ScheduleFiring.Status.FAILED
        firing.error = current
    firing.receipt_id = str(receipt.id)
    firing.save(update_fields=["status", "receipt_id", "run_id", "error", "updated_at"])
    logger.info(
        "Kestra execution recorded: schedule=%s execution=%s state=%s receipt=%s",
        schedule.id,
        execution_id,
        current,
        receipt.id,
    )
    return {
        "action": "recorded",
        "created": created,
        "slot": slot.isoformat(),
        "status": firing.status,
        "receipt_id": str(receipt.id),
        "run_id": run_id,
        "kestra_execution_id": execution_id,
        "kestra_state": current,
    }


def poll_schedule_executions(schedule: Any, client: KestraClient) -> list[dict[str, Any]]:
    """Ingest every Kestra execution of the schedule's compiled flow.

    The list row carries the trigger and slot; the detail row carries the
    ``taskRunList`` (attempts, outputs). Both are merged before ingestion.
    """
    namespace = namespace_for_tenant(str(schedule.tenant_id))
    flow_id = scrape_flow_id(schedule)
    outcomes: list[dict[str, Any]] = []
    for summary in client.list_executions(namespace, flow_id):
        execution_id = summary.get("id")
        if not isinstance(execution_id, str) or not execution_id:
            raise ExecutionPayloadError("Kestra execution list row carries no id")
        detail = client.get_execution(execution_id)
        merged = {**summary, **detail}
        outcomes.append(ingest_execution(schedule, merged))
    return outcomes
