"""Screen 19 engine data endpoints (Phase 1.2 slice 6).

Read-only views over the Kestra execution engine plus the stored flow-version
history:

* ``GET /schedules/{id}/flow-versions`` — version metadata, newest first;
* ``GET /schedules/{id}/flow-versions/{seq}`` — one version with its YAML;
* ``GET /schedules/{id}/executions`` — live execution history (ingests new
  executions into the firing ledger and returns normalized rows with per-task
  attempts); Kestra unreachable answers 503 (fail loud, never a fallback);
* ``GET /schedules/{id}/dag`` — DAG derived from the latest stored flow YAML
  plus the latest execution's per-task states/attempts;
* ``POST /schedules/{id}/sla-check`` — evaluate the schedule SLA and route
  breaches to the shared inbox + receipts.

Every read is tenant-scoped: a foreign schedule is a 404 (family refusal
shape). No secrets are serialized (flow YAML carries only secret names).
"""

from __future__ import annotations

from typing import Any

import yaml
from django.shortcuts import get_object_or_404
from ninja import Schema
from ninja.errors import HttpError

from apps.core.security.auth import require_permission

from .api_core import scraper_v2_router
from .tenant_scope import require_tenant_id


class FlowVersionSchema(Schema):
    seq: int
    namespace: str
    flow_id: str
    kestra_revision: int | None
    sha256: str
    enabled: bool
    published: bool
    actor: str
    approval_request_id: str
    created_at: str


class FlowVersionDetailSchema(FlowVersionSchema):
    yaml: str


class ExecutionRowSchema(Schema):
    execution_id: str | None
    slot_utc: str
    state: str | None
    task_runs: list[dict[str, Any]]
    firing_status: str
    run_id: str
    receipt_id: str


class DagNodeSchema(Schema):
    id: str
    type: str
    description: str
    state: str | None = None
    attempts: int = 0


class DagOutSchema(Schema):
    flow_id: str
    revision_seq: int | None
    nodes: list[DagNodeSchema]
    edges: list[dict[str, str]]
    latest_execution_id: str | None
    latest_state: str | None


class SlaBreachSchema(Schema):
    due_at: str
    sla_minutes: int
    elapsed_minutes: float
    run_id: str
    receipt_id: str


class SlaCheckOutSchema(Schema):
    breaches: list[SlaBreachSchema]


def _load_schedule(request, schedule_id: str):
    from .models import ScrapeSchedule

    tenant_id = require_tenant_id(request)
    return get_object_or_404(ScrapeSchedule, id=schedule_id, tenant_id=tenant_id)


def _version_meta(v) -> dict[str, Any]:
    return {
        "seq": v.seq,
        "namespace": v.namespace,
        "flow_id": v.flow_id,
        "kestra_revision": v.kestra_revision,
        "sha256": v.sha256,
        "enabled": v.enabled,
        "published": v.published,
        "actor": v.actor,
        "approval_request_id": v.approval_request_id,
        "created_at": v.created_at.isoformat(),
    }


def _engine_client():
    from apps.kestra_adapter import KestraClient

    return KestraClient()


@scraper_v2_router.get("/schedules/{schedule_id}/flow-versions")
def list_flow_versions(request, schedule_id: str, limit: int = 100):
    from .models import ScheduleFlowVersion

    schedule = _load_schedule(request, schedule_id)
    rows = ScheduleFlowVersion.objects.filter(
        schedule=schedule, tenant_id=schedule.tenant_id
    ).order_by("-seq")[:limit]
    return [_version_meta(v) for v in rows]


@scraper_v2_router.get(
    "/schedules/{schedule_id}/flow-versions/{seq}", response=FlowVersionDetailSchema
)
def get_flow_version(request, schedule_id: str, seq: int):
    from .models import ScheduleFlowVersion

    schedule = _load_schedule(request, schedule_id)
    version = get_object_or_404(
        ScheduleFlowVersion, schedule=schedule, seq=seq, tenant_id=schedule.tenant_id
    )
    return {**_version_meta(version), "yaml": version.yaml}


@scraper_v2_router.get("/schedules/{schedule_id}/executions")
def list_schedule_executions(request, schedule_id: str, limit: int = 50):
    """Live Kestra execution history, ingested once into the firing ledger."""
    from apps.kestra_adapter import KestraError
    from apps.kestra_adapter.receipts import poll_schedule_executions
    from apps.scraper.models import ScheduleFiring

    schedule = _load_schedule(request, schedule_id)
    client = _engine_client()
    try:
        poll_schedule_executions(schedule, client)
    except KestraError as exc:
        raise HttpError(503, f"Kestra execution read failed: {exc}") from exc

    rows: list[dict[str, Any]] = []
    for firing in ScheduleFiring.objects.filter(
        schedule=schedule, tenant_id=schedule.tenant_id
    ).order_by("-due_at")[:limit]:
        rows.append(
            {
                "execution_id": None,
                "slot_utc": firing.due_at.isoformat(),
                "state": firing.error or None,
                "task_runs": [],
                "firing_status": firing.status,
                "run_id": firing.run_id,
                "receipt_id": firing.receipt_id,
            }
        )
    try:
        from apps.kestra_adapter.flows import namespace_for_tenant, scrape_flow_id
        from apps.kestra_adapter.receipts import _task_attempts

        namespace = namespace_for_tenant(str(schedule.tenant_id))
        flow_id = scrape_flow_id(schedule)
        by_slot = {row["slot_utc"][:19]: row for row in rows}
        for summary in client.list_executions(namespace, flow_id)[:limit]:
            execution_id = summary.get("id")
            if not isinstance(execution_id, str) or not execution_id:
                continue
            detail = client.get_execution(execution_id)
            merged = {**summary, **detail}
            trigger = merged.get("trigger") or {}
            variables = trigger.get("variables") if isinstance(trigger, dict) else None
            raw = variables.get("date") if isinstance(variables, dict) else None
            raw = raw or merged.get("scheduleDate")
            if not isinstance(raw, str) or not raw:
                continue
            from datetime import datetime

            slot = (
                datetime.fromisoformat(raw.replace("Z", "+00:00"))
                .replace(microsecond=0)
                .isoformat()
            )
            match = by_slot.get(slot[:19])
            state = ((merged.get("state") or {}).get("current")) or None
            attempts = _task_attempts(merged)
            if match is not None:
                match["execution_id"] = execution_id
                match["state"] = state
                match["task_runs"] = attempts
            else:
                rows.append(
                    {
                        "execution_id": execution_id,
                        "slot_utc": slot,
                        "state": state,
                        "task_runs": attempts,
                        "firing_status": "untracked",
                        "run_id": "",
                        "receipt_id": "",
                    }
                )
        rows.sort(key=lambda r: r["slot_utc"], reverse=True)
    except KestraError as exc:
        raise HttpError(503, f"Kestra execution read failed: {exc}") from exc
    return rows[:limit]


@scraper_v2_router.get("/schedules/{schedule_id}/dag", response=DagOutSchema)
def get_schedule_dag(request, schedule_id: str):
    from apps.kestra_adapter import KestraError
    from apps.kestra_adapter.flows import namespace_for_tenant, scrape_flow_id
    from apps.kestra_adapter.receipts import _task_attempts

    from .models import ScheduleFlowVersion

    schedule = _load_schedule(request, schedule_id)
    version = (
        ScheduleFlowVersion.objects.filter(schedule=schedule, tenant_id=schedule.tenant_id)
        .order_by("-seq")
        .first()
    )
    if version is None:
        raise HttpError(409, f"schedule {schedule.id} has no compiled flow version")
    parsed = yaml.safe_load(version.yaml) or {}
    nodes: list[dict[str, Any]] = []
    edges: list[dict[str, str]] = []
    for task in parsed.get("tasks") or []:
        if not isinstance(task, dict):
            continue
        task_id = str(task.get("id", ""))
        nodes.append(
            {
                "id": task_id,
                "type": str(task.get("type", "")),
                "description": str(task.get("description", "")),
            }
        )
        depends = task.get("dependsOn") or []
        if isinstance(depends, str):
            depends = [depends]
        for dep in depends:
            edges.append({"from": str(dep), "to": task_id})

    latest_execution_id = None
    latest_state = None
    try:
        client = _engine_client()
        namespace = namespace_for_tenant(str(schedule.tenant_id))
        flow_id = scrape_flow_id(schedule)
        executions = client.list_executions(namespace, flow_id)
        if executions:
            latest = executions[0]
            latest_execution_id = latest.get("id")
            if isinstance(latest_execution_id, str) and latest_execution_id:
                detail = client.get_execution(latest_execution_id)
                merged = {**latest, **detail}
                latest_state = ((merged.get("state") or {}).get("current")) or None
                by_task = _task_attempts(merged)
                state_by_id = {row["task_id"]: row for row in by_task}
                for node in nodes:
                    run = state_by_id.get(node["id"])
                    if run is not None:
                        node["state"] = run.get("state")
                        node["attempts"] = int(run.get("attempts") or 0)
    except KestraError as exc:
        raise HttpError(503, f"Kestra DAG read failed: {exc}") from exc

    return {
        "flow_id": version.flow_id,
        "revision_seq": version.seq,
        "nodes": nodes,
        "edges": edges,
        "latest_execution_id": latest_execution_id,
        "latest_state": latest_state,
    }


@scraper_v2_router.post(
    "/schedules/{schedule_id}/sla-check",
    response=SlaCheckOutSchema,
    auth=require_permission("write:jobs"),
)
def check_schedule_sla(request, schedule_id: str):
    from apps.kestra_adapter.sla import sweep_schedule_sla

    schedule = _load_schedule(request, schedule_id)
    return {"breaches": sweep_schedule_sla(schedule)}
