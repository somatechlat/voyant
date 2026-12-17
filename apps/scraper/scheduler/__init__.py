"""PKG-W1 scheduler runner — the cron/trigger engine for stored schedules.

Public surface (what screen 19's service layer consumes; O-23 — 19 is the sole
scheduling authority of record and renders no second surface from here):

* ``SchedulerRunner`` / ``tick(now)`` — the controlled-clock firing engine
  (``runner.py``);
* ``execute_scheduled_job`` — the default executor: per-run record + the
  scraper's shared Temporal dispatch;
* ``request_enable`` / ``apply_enable`` / ``apply_approved_enables`` /
  ``is_enable_granted`` — trigger-enable is a human approval item routed
  through the ONE approvals queue (``service.py``);
* ``CronExpression`` — the cron parser this runner validates and fires with
  (``cron.py``);
* ``next_fire_utc`` / ``enable_approval_state`` / ``firing_row`` — the
  read-only render state of the contract below (``read_state.py``); the
  schedules API serves them (``GET …/schedules/{id}/firings`` and the
  schedule response's ``next_fire_utc`` / ``enable_approval`` fields), so the
  render states are a served contract, not prose.

Adoption intent unchanged in the corpus: ``target: Kestra via PKG-W1 adapter
(not shipped)`` — this in-repo engine is the real scheduler today; no code
here imitates that adapter.

Timing contract for screen 19 (its render states must match this exactly): a
decided approval is NOT applied at decision time — ``apply_approved_enables()``
runs at the TOP of every ``tick()``, so a grant takes effect at the NEXT
runner tick. Between the human decision and that tick the schedule is still
``disabled`` and honest: the screen keeps rendering ``pending-approval``
(AC-06E-007) and next-fire stays ``—`` until the tick applies the enable;
firing then follows the cron slot arithmetic. There is no event hook and none
is planned — next-tick apply is the whole semantics.
"""

from .cron import CronExpression, CronExpressionError, InvalidTimezoneError
from .read_state import (
    ENABLE_APPROVAL_STATES,
    enable_approval_state,
    firing_row,
    next_fire_utc,
)
from .runner import FiringOutcome, SchedulerRunner, execute_scheduled_job
from .service import (
    SCHEDULE_ENABLE_VERB,
    SCHEDULE_RESOURCE_TYPE,
    SYSTEM_ACTOR,
    ScheduleEnableRefused,
    apply_approved_enables,
    apply_enable,
    find_enable_grant,
    is_enable_granted,
    request_enable,
)

__all__ = [
    "ENABLE_APPROVAL_STATES",
    "SCHEDULE_ENABLE_VERB",
    "SCHEDULE_RESOURCE_TYPE",
    "SYSTEM_ACTOR",
    "CronExpression",
    "CronExpressionError",
    "FiringOutcome",
    "InvalidTimezoneError",
    "ScheduleEnableRefused",
    "SchedulerRunner",
    "apply_approved_enables",
    "apply_enable",
    "enable_approval_state",
    "execute_scheduled_job",
    "find_enable_grant",
    "firing_row",
    "is_enable_granted",
    "next_fire_utc",
    "request_enable",
]
