"""Compile Voyant schedules to Kestra flow YAML — disabled by default.

A stored ``ScrapeSchedule`` maps 1:1 to one Kestra flow (Kestra study §5 row 1):

* namespace ``voyant.<encoded tenant>`` — tenant isolation by namespace prefix
  (Kestra study row 18). The encoding is injective: every character outside
  ``[a-z0-9]`` becomes ``_<2-digit hex code point>`` and ``_`` itself is
  encoded, so two different tenant ids never share a namespace;
* ``disabled: true`` at flow level AND on the Schedule trigger — nothing fires
  until a human-approved enable grant flips the trigger (VOY-19-013);
* the single task calls the Voyant API service route
  ``POST /v1/internal/kestra/scrape-start`` with the schedule id and the
  schedule-trigger slot (the API reads URLs, selectors and options from the
  stored job). The bearer token is a Vault-injected Kestra secret NAME read
  with ``secret()``; the value is never written into flow YAML (row 8).
"""

from __future__ import annotations

import json
from typing import Any

import yaml

from apps.scraper.scheduler.cron import (
    CronExpression,
    CronExpressionError,
    InvalidTimezoneError,
)

__all__ = [
    "CALLBACK_TOKEN_SECRET",
    "FlowCompileError",
    "flow_yaml",
    "namespace_for_tenant",
    "scrape_flow_id",
    "scrape_schedule_flow",
]

#: Name of the Kestra secret (Vault-injected env) holding the API callback token.
CALLBACK_TOKEN_SECRET = "VOYANT_KESTRA_CALLBACK_TOKEN"

#: Trigger id inside every compiled scrape-schedule flow.
SCHEDULE_TRIGGER_ID = "schedule"


class FlowCompileError(ValueError):
    """A stored schedule cannot be compiled to a Kestra flow (named reason)."""


def namespace_for_tenant(tenant_id: str) -> str:
    """Injective Kestra namespace for a Voyant tenant id."""
    if not isinstance(tenant_id, str) or not tenant_id.strip():
        raise FlowCompileError("tenant_id is required to build a Kestra namespace")
    encoded = "".join(
        ch if (ch.isascii() and (("a" <= ch <= "z") or ("0" <= ch <= "9"))) else f"_{ord(ch):02x}"
        for ch in tenant_id
    )
    return f"voyant.{encoded}"


def scrape_flow_id(schedule: Any) -> str:
    """Stable Kestra flow id for a ``ScrapeSchedule`` row."""
    raw = str(schedule.id).replace("-", "").lower()
    if not raw:
        raise FlowCompileError(f"schedule {schedule.id!r} has no usable id")
    return f"scrape-schedule-{raw}"


def scrape_schedule_flow(
    schedule: Any, *, callback_base_url: str, enabled: bool = False
) -> dict[str, Any]:
    """Compile ``schedule`` to a Kestra flow definition (a plain dict).

    ``enabled`` defaults to ``False``: every flow is compiled disabled at
    flow and trigger level. Callers pass ``enabled=True`` ONLY from the
    human-approved trigger-enable path (``apps.kestra_adapter.enable``).

    Fails closed with :class:`FlowCompileError` when the schedule cannot be
    fired honestly: no tenant, no task job, no URLs, invalid cron/timezone,
    unknown callback URL.
    """
    disabled = not enabled
    tenant_id = getattr(schedule, "tenant_id", "")
    if not isinstance(tenant_id, str) or not tenant_id.strip():
        raise FlowCompileError(f"schedule {schedule.id} has no tenant_id")

    try:
        task = schedule.task
    except Exception as exc:  # related job missing is a broken schedule
        raise FlowCompileError(f"schedule {schedule.id} has no stored job: {exc}") from exc
    urls = list(task.urls or [])
    if not urls:
        raise FlowCompileError(
            f"schedule {schedule.id} job has no URLs; refusing to compile an empty flow"
        )

    try:
        CronExpression.parse(schedule.cron_expr, schedule.timezone)
    except (CronExpressionError, InvalidTimezoneError) as exc:
        raise FlowCompileError(f"schedule {schedule.id} has an invalid cron config: {exc}") from exc

    callback = (callback_base_url or "").strip().rstrip("/")
    if not callback:
        raise FlowCompileError("KESTRA_CALLBACK_URL is not set")

    # Pebble expression: Kestra renders the schedule trigger's slot at run time;
    # the API treats it as the idempotency key (schedule, slot).
    body = {
        "schedule_id": str(schedule.id),
        "slot": "{{ trigger.variables.date }}",
    }
    flow_id = scrape_flow_id(schedule)

    return {
        "id": flow_id,
        "namespace": namespace_for_tenant(tenant_id),
        "description": (
            f"Voyant scrape schedule {schedule.id} -> job {task.job_id} "
            "(created disabled; enable requires a human approval grant)"
        ),
        "disabled": disabled,
        "labels": {
            "voyant-resource": "ScrapeSchedule",
            "voyant-resource-id": str(schedule.id),
            "voyant-tenant": tenant_id,
            "voyant-job-id": str(task.job_id),
        },
        "tasks": [
            {
                "id": "start_scrape",
                "type": "io.kestra.plugin.core.http.Request",
                "uri": f"{callback}/v1/internal/kestra/scrape-start",
                "method": "POST",
                "headers": {
                    "Content-Type": "application/json",
                    "X-Tenant-ID": tenant_id,
                    "Authorization": ("Bearer {{ secret('" + CALLBACK_TOKEN_SECRET + "') }}"),
                },
                "body": json.dumps(body, sort_keys=True),
            }
        ],
        "triggers": [
            {
                "id": SCHEDULE_TRIGGER_ID,
                "type": "io.kestra.plugin.core.trigger.Schedule",
                "cron": schedule.cron_expr,
                "timezone": schedule.timezone,
                "disabled": disabled,
            }
        ],
    }


def flow_yaml(flow: dict[str, Any]) -> str:
    """Render a compiled flow definition as Kestra YAML source."""
    return yaml.safe_dump(flow, sort_keys=False, allow_unicode=True)
