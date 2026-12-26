"""Live-stack contract: schedule API writes the Kestra flow (Phase 1.2 slice 5).

Every schedule mutation is mirrored to Kestra, the ONE execution engine:

* create  -> flow exists in the tenant namespace, trigger DISABLED.
* update  -> flow re-synced DISABLED with the new cron; a granted, still
  enabled schedule is re-enabled through the grant path; pausing disables it.
* enable  -> the approved grant path flips the Kestra trigger (never before).
* delete  -> the flow is removed from Kestra before the row is deleted.

These tests run against the REAL local Kestra (no mocks).
"""

from __future__ import annotations

import json
import uuid

import pytest
from django.test import Client

from apps.approvals.services import ApprovalService
from apps.governance.models_receipts import Receipt
from apps.kestra_adapter import KestraClient
from apps.kestra_adapter.enable import trigger_enabled
from apps.kestra_adapter.flows import namespace_for_tenant, scrape_flow_id
from apps.kestra_adapter.sync import sync_scrape_schedule
from apps.scraper.models import ScrapeJob, ScrapeSchedule
from apps.scraper.scheduler.service import request_enable
from tests.auth_support import TokenSession, jwks_patched

_TEST_DB_NAME = "test_voyant_scraper_api_kestra"
from django.conf import settings as _django_settings  # noqa: E402
from django.db import connections as _django_connections  # noqa: E402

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
    tenant = f"tenant-api-kestra-{uuid.uuid4().hex[:10]}"
    job = ScrapeJob.objects.create(tenant_id=tenant, urls=["https://example.test/"])
    client = KestraClient()
    yield {"tenant": tenant, "job": job, "client": client}
    _cleanup(tenant, client)


def _cleanup(tenant: str, client: KestraClient) -> None:
    namespace = namespace_for_tenant(tenant)
    for schedule in ScrapeSchedule.objects.filter(tenant_id=tenant):
        flow_id = scrape_flow_id(schedule)
        if client.find_flow(namespace, flow_id) is not None:
            client.delete_flow(namespace, flow_id)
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


def _put(stack, schedule_id: str, body: dict) -> dict:
    response = Client().put(
        f"{BASE}/schedules/{schedule_id}",
        data=json.dumps(body),
        content_type="application/json",
        headers=_headers(stack["tenant"]),
    )
    return {"status": response.status_code, "json": response.json()}


def _flow(stack, schedule_id: str):
    schedule = ScrapeSchedule.objects.get(id=schedule_id)
    namespace = namespace_for_tenant(str(schedule.tenant_id))
    flow_id = scrape_flow_id(schedule)
    return namespace, flow_id, stack["client"].find_flow(namespace, flow_id)


def test_create_writes_a_disabled_kestra_flow(stack):
    body = _create(stack)
    namespace, flow_id, flow = _flow(stack, body["id"])
    assert flow is not None
    assert flow["id"] == flow_id
    assert flow["namespace"] == namespace
    assert flow["triggers"][0]["disabled"] is True
    assert trigger_enabled(stack["client"], namespace, flow_id) is False
    receipt = Receipt.objects.filter(
        tenant_id=stack["tenant"],
        action="schedule.created",
        resource_id=body["id"],
    ).latest("created_at")
    assert receipt.details["kestra_flow_id"] == flow_id
    assert receipt.details["kestra_trigger_disabled"] is True


def test_update_resyncs_the_flow_disabled(stack):
    body = _create(stack)
    result = _put(stack, body["id"], {"cron_expr": "*/15 * * * *"})
    assert result["status"] == 200
    assert result["json"]["cron_expr"] == "*/15 * * * *"
    namespace, flow_id, flow = _flow(stack, body["id"])
    source = stack["client"].get_flow_source(namespace, flow_id)
    assert "*/15 * * * *" in source
    assert trigger_enabled(stack["client"], namespace, flow_id) is False


def test_granted_enable_flips_trigger_and_pause_disables_it(stack):
    body = _create(stack)
    item = request_enable(stack["tenant"], body["id"], "agent:bot")
    ApprovalService.approve(
        tenant_id=stack["tenant"],
        request_id=str(item.id),
        approver_id="human:ops",
        actor_lane=Receipt.Lane.USER,
    )
    enabled = _put(stack, body["id"], {"enabled": True})
    assert enabled["status"] == 200
    assert enabled["json"]["enabled"] is True
    assert enabled["json"]["enable_refused"] is False
    namespace, flow_id, _ = _flow(stack, body["id"])
    assert trigger_enabled(stack["client"], namespace, flow_id) is True

    paused = _put(stack, body["id"], {"enabled": False})
    assert paused["status"] == 200
    assert paused["json"]["enabled"] is False
    assert trigger_enabled(stack["client"], namespace, flow_id) is False

    # Changing the cron while disabled keeps the trigger disabled.
    updated = _put(stack, body["id"], {"cron_expr": "30 7 * * *"})
    assert updated["status"] == 200
    assert trigger_enabled(stack["client"], namespace, flow_id) is False


def test_update_while_enabled_keeps_granted_trigger_running(stack):
    body = _create(stack)
    item = request_enable(stack["tenant"], body["id"], "agent:bot")
    ApprovalService.approve(
        tenant_id=stack["tenant"],
        request_id=str(item.id),
        approver_id="human:ops",
        actor_lane=Receipt.Lane.USER,
    )
    assert _put(stack, body["id"], {"enabled": True})["json"]["enabled"] is True
    namespace, flow_id, _ = _flow(stack, body["id"])
    assert trigger_enabled(stack["client"], namespace, flow_id) is True

    updated = _put(stack, body["id"], {"cron_expr": "45 5 * * *"})
    assert updated["status"] == 200
    assert trigger_enabled(stack["client"], namespace, flow_id) is True
    source = stack["client"].get_flow_source(namespace, flow_id)
    assert "45 5 * * *" in source


def test_delete_removes_the_kestra_flow(stack):
    body = _create(stack)
    namespace, flow_id, flow = _flow(stack, body["id"])
    assert flow is not None
    response = Client().delete(
        f"{BASE}/schedules/{body['id']}",
        headers=_headers(stack["tenant"]),
    )
    assert response.status_code in (200, 204), response.content
    assert ScrapeSchedule.objects.filter(id=body["id"]).exists() is False
    assert stack["client"].find_flow(namespace, flow_id) is None


def test_sync_never_enables_on_resync(stack):
    """The flow compiler keeps disabled=true; sync mirrors DB state honestly."""
    body = _create(stack)
    schedule = ScrapeSchedule.objects.get(id=body["id"])
    result = sync_scrape_schedule(schedule, stack["client"])
    assert result["trigger_disabled"] is True
    namespace, flow_id, _ = _flow(stack, body["id"])
    assert trigger_enabled(stack["client"], namespace, flow_id) is False
