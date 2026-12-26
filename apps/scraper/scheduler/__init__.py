"""PKG-W1 scheduler service — trigger-enable is a human approval item.

Kestra v2.1.2 is the ONE trigger engine (VOY-ARCH-LAW-00, Phase 1.2 atomic
flip): a schedule flow calls ``POST /v1/internal/kestra/scrape-start`` when
its trigger fires, and that callback claims the slot and runs the stored job.
The in-repo runner (``SchedulerRunner.tick``) is gone.

Public surface (what screen 19's service layer consumes; O-23 — 19 is the sole
scheduling authority of record and renders no second surface from here):

* ``execute_scheduled_job`` — the per-firing executor: per-run record + the
  scraper's shared Temporal dispatch (``runner.py``);
* ``request_enable`` / ``apply_enable`` / ``is_enable_granted`` —
  trigger-enable is a human approval item routed through the ONE approvals
  queue (``service.py``); ``apply_enable`` flips the Kestra trigger through
  the approved path;
* ``CronExpression`` — the cron parser that validates schedule config
  (``cron.py``);
* ``next_fire_utc`` / ``enable_approval_state`` / ``firing_row`` — the
  read-only render state of the contract below (``read_state.py``); the
  schedules API serves them (``GET …/schedules/{id}/firings`` and the
  schedule response's ``next_fire_utc`` / ``enable_approval`` fields), so the
  render states are a served contract, not prose.

Timing contract for screen 19: a decided approval is applied when
``PUT /schedules/{id}`` with ``enabled: true`` runs after the human decision
(``apply_enable`` flips the Kestra trigger). Between the human decision and
that call the schedule is still ``disabled`` and honest: the screen keeps
rendering ``pending-approval`` (AC-06E-007) and next-fire stays ``—`` until
``apply_enable`` applies the enable; firing then follows the Kestra trigger.
"""

from .cron import CronExpression, CronExpressionError, InvalidTimezoneError
from .read_state import (
    ENABLE_APPROVAL_STATES,
    enable_approval_state,
    firing_row,
    next_fire_utc,
)
from .runner import execute_scheduled_job
from .service import (
    SCHEDULE_ENABLE_VERB,
    SCHEDULE_RESOURCE_TYPE,
    SYSTEM_ACTOR,
    ScheduleEnableRefused,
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
    "InvalidTimezoneError",
    "ScheduleEnableRefused",
    "apply_enable",
    "enable_approval_state",
    "execute_scheduled_job",
    "find_enable_grant",
    "firing_row",
    "is_enable_granted",
    "next_fire_utc",
    "request_enable",
]
