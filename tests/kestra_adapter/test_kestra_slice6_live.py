"""Live-stack tests for Phase 1.2 slice 6: flow YAML versioning + screen 19 data.

Covers the real API + real Kestra engine:

* every schedule sync records a flow YAML version (draft, disabled); the
  human-approved enable records the published version (enabled + published);
* ``GET /schedules/{id}/dag`` derives the DAG from the stored flow YAML;
* ``GET /schedules/{id}/executions`` returns the firing history;
* ``POST /schedules/{id}/sla-check`` routes one breach to the shared inbox +
  a receipt (deduped per slot);
* ``sla_minutes`` update validation.
"""

from __future__ import annotations

import json
import uuid
from datetime import UTC, datetime, timedelta

import pytest
from django.conf import settings as _django_settings
from django.db import connections as _django_connections
from django.test import Client
from django.utils import timezone as tz

from apps.approvals.services import ApprovalService
from apps.core.config import get_settings
from apps.governance.models_receipts import Receipt
from apps.kestra_adapter import KestraClient
from apps.kestra_adapter.flows import namespace_for_tenant, scrape_flow_id
from apps.notifications.models import Notification
from apps.scraper.models import (
    ScheduleFiring,
    ScheduleFlowVersion,
    ScrapeJob,
    ScrapeRun,
    ScrapeSchedule,
)
from apps.scraper.scheduler.service import request_enable
from tests.auth_support import TokenSession, jwks_patched

_TEST_DB_NAME = "test_voyant_kestra_slice6"
_default_database = _django_settings.DATABASES.get("default", {})
_default_database.setdefault("TEST", {})["NAME"] = _TEST_DB_NAME
for _conn in _django_connections.all():
    _test_cfg = {**_conn.settings_dict.get("TEST", {}), **_default_database["TEST"]}
    _conn.settings_dict.update({**_default_database, "TEST": _test_cfg})

pytestmark = pytest.mark.django_db

BASE = "/v1/scraper/v2"
CRON = "0 6 * * *"
_TOKENS = TokenSession()


@pytest.fixture(autouse=True)
def _real_identity_boundary():
    with jwks_patched():
        yield
        _TOKENS.unbind()


@pytest.fixture()
def stack():
    tenant = f"tenant-s6-{uuid.uuid4().hex[:10]}"
    job = ScrapeJob.objects.create(tenant_id=tenant, urls=["https://example.test/"])
    client = KestraClient()
    yield {"tenant": tenant, "job": job, "client": client}
    namespace = namespace_for_tenant(tenant)
    for schedule in ScrapeSchedule.objects.filter(tenant_id=tenant):
        flow_id = scrape_flow_id(schedule)
        if client.find_flow(namespace, flow_id) is not None:
            client.delete_flow(namespace, flow_id)
    ScheduleFiring.objects.filter(tenant_id=tenant).delete()
    ScrapeRun.objects.filter(tenant_id=tenant).delete()
    ScheduleFlowVersion.objects.filter(tenant_id=tenant).delete()
    ScrapeSchedule.objects.filter(tenant_id=tenant).delete()
    ScrapeJob.objects.filter(tenant_id=tenant).delete()


def _headers(tenant: str) -> dict[str, str]:
    return _TOKENS.headers(tenant=tenant, uid=f"u-{tenant}", bind_context=False)


def _create(stack) -> dict:
    response = Client().post(
        f"{BASE}/schedules",
        data=json.dumps(
            {"task_id": str(stack["job"].job_id), "cron_expr": CRON, "timezone": "UTC"}
        ),
        content_type="application/json",
        headers=_headers(stack["tenant"]),
    )
    assert response.status_code == 201, response.content
    return response.json()


def _put(stack, schedule_id: str, body: dict):
    return Client().put(
        f"{BASE}/schedules/{schedule_id}",
        data=json.dumps(body),
        content_type="application/json",
        headers=_headers(stack["tenant"]),
    )


def _get(stack, path: str):
    return Client().get(f"{BASE}{path}", headers=_headers(stack["tenant"]))


def _grant_and_enable(stack, schedule_id: str) -> None:
    item = request_enable(stack["tenant"], schedule_id, "agent:bot")
    ApprovalService.approve(
        tenant_id=stack["tenant"],
        request_id=str(item.id),
        approver_id="human:ops",
        actor_lane=Receipt.Lane.USER,
    )
    response = _put(stack, schedule_id, {"enabled": True})
    assert response.status_code == 200, response.content
    assert response.json()["enabled"] is True


def test_flow_versions_record_drafts_and_human_published_version(stack):
    body = _create(stack)
    schedule_id = body["id"]
    versions = _get(stack, f"/schedules/{schedule_id}/flow-versions")
    assert versions.status_code == 200
    rows = versions.json()
    assert len(rows) == 1
    assert rows[0]["seq"] == 1
    assert rows[0]["enabled"] is False
    assert rows[0]["published"] is False

    detail = _get(stack, f"/schedules/{schedule_id}/flow-versions/1")
    assert detail.status_code == 200
    yaml_text = detail.json()["yaml"]
    assert "start_scrape" in yaml_text
    assert "disabled: true" in yaml_text
    # Secrets are never written into flow YAML: only the secret NAME.
    token = get_settings().kestra_callback_token
    assert token and token not in yaml_text

    # Cron change -> new draft version.
    changed = _put(stack, schedule_id, {"cron_expr": "*/15 * * * *"})
    assert changed.status_code == 200
    rows = _get(stack, f"/schedules/{schedule_id}/flow-versions").json()
    assert rows[0]["seq"] == 2 and rows[0]["published"] is False

    # Human-approved enable -> the published version (enabled + published).
    _grant_and_enable(stack, schedule_id)
    rows = _get(stack, f"/schedules/{schedule_id}/flow-versions").json()
    assert rows[0]["published"] is True
    assert rows[0]["enabled"] is True
    assert rows[0]["actor"]
    assert rows[0]["approval_request_id"]


def test_dag_derives_from_stored_flow_yaml(stack):
    body = _create(stack)
    response = _get(stack, f"/schedules/{body['id']}/dag")
    assert response.status_code == 200, response.content
    dag = response.json()
    assert dag["revision_seq"] == 1
    node_ids = [n["id"] for n in dag["nodes"]]
    assert "start_scrape" in node_ids
    node = next(n for n in dag["nodes"] if n["id"] == "start_scrape")
    assert node["type"] == "io.kestra.plugin.core.http.Request"
    assert dag["edges"] == []


def test_executions_endpoint_returns_firing_history(stack):
    body = _create(stack)
    _grant_and_enable(stack, body["id"])
    slot = "2026-12-26T06:00:00+00:00"
    callback = Client().post(
        "/v1/internal/kestra/scrape-start",
        data=json.dumps({"schedule_id": body["id"], "slot": slot}),
        content_type="application/json",
        headers={
            "Authorization": f"Bearer {get_settings().kestra_callback_token}",
            "X-Tenant-ID": stack["tenant"],
        },
    )
    assert callback.status_code == 202, callback.content
    run_id = callback.json()["run_id"]

    response = _get(stack, f"/schedules/{body['id']}/executions")
    assert response.status_code == 200, response.content
    rows = response.json()
    assert len(rows) == 1
    row = rows[0]
    assert row["slot_utc"] == slot
    assert row["firing_status"] == "executed"
    assert row["run_id"] == run_id
    assert row["receipt_id"]


def test_sla_check_routes_one_breach_to_inbox_and_receipt(stack):
    body = _create(stack)
    schedule_id = body["id"]
    # SLA threshold update + response field.
    updated = _put(stack, schedule_id, {"sla_minutes": 30})
    assert updated.status_code == 200
    assert updated.json()["sla_minutes"] == 30
    assert updated.json()["next_evaluation_utc"] is None  # not enabled yet

    schedule = ScrapeSchedule.objects.get(id=schedule_id)
    started = tz.now() - timedelta(hours=2)
    run = ScrapeRun.objects.create(
        task=schedule.task,
        tenant_id=stack["tenant"],
        status=ScrapeRun.Status.SUCCEEDED,
        started_at=started,
        completed_at=started + timedelta(hours=1),
    )
    ScheduleFiring.objects.create(
        schedule=schedule,
        tenant_id=stack["tenant"],
        due_at=datetime(2026, 12, 26, 6, 0, tzinfo=UTC),
        status=ScheduleFiring.Status.EXECUTED,
        run_id=str(run.id),
    )

    first = Client().post(
        f"{BASE}/schedules/{schedule_id}/sla-check", headers=_headers(stack["tenant"])
    )
    assert first.status_code == 200, first.content
    breaches = first.json()["breaches"]
    assert len(breaches) == 1
    assert breaches[0]["sla_minutes"] == 30
    assert breaches[0]["run_id"] == str(run.id)
    notification = Notification.objects.get(
        tenant_id=stack["tenant"],
        user_id="shared-inbox",
        resource_id=schedule_id,
    )
    assert "SLA breach" in notification.title
    receipt = Receipt.objects.get(
        tenant_id=stack["tenant"],
        action="schedule.sla_breached",
        resource_id=schedule_id,
    )
    assert receipt.details["due_at"] == "2026-12-26T06:00:00+00:00"

    # Dedupe: a second check writes nothing new.
    second = Client().post(
        f"{BASE}/schedules/{schedule_id}/sla-check", headers=_headers(stack["tenant"])
    )
    assert second.json()["breaches"] == []
    assert (
        Notification.objects.filter(tenant_id=stack["tenant"], user_id="shared-inbox").count() == 1
    )
    assert (
        Receipt.objects.filter(tenant_id=stack["tenant"], action="schedule.sla_breached").count()
        == 1
    )


def test_sla_minutes_validation_refuses_out_of_range(stack):
    body = _create(stack)
    for bad in (0, -5, 20000):
        response = _put(stack, body["id"], {"sla_minutes": bad})
        assert response.status_code == 400, response.content
