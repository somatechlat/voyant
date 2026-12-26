"""Live-stack contract: Kestra -> API service callback (Phase 1.2 slice 5).

``POST /v1/internal/kestra/scrape-start`` is the declared SERVICE-auth route
that Kestra schedule flows call. The bearer token is the shared callback
secret; ``X-Tenant-ID`` binds the tenant. These tests use the real API
middleware, the real database ledger and the real Temporal dispatch.
"""

from __future__ import annotations

import json
import uuid

import pytest
from django.test import Client

from apps.approvals.services import ApprovalService
from apps.core.config import get_settings
from apps.governance.models_receipts import Receipt
from apps.scraper.models import ScheduleFiring, ScrapeJob, ScrapeRun, ScrapeSchedule
from apps.scraper.scheduler.service import apply_enable, request_enable
from tests.auth_support import TokenSession, jwks_patched

_TEST_DB_NAME = "test_voyant_scraper_kestra_callback"
from django.conf import settings as _django_settings  # noqa: E402
from django.db import connections as _django_connections  # noqa: E402

_default_database = _django_settings.DATABASES.get("default", {})
_default_database.setdefault("TEST", {})["NAME"] = _TEST_DB_NAME
for _conn in _django_connections.all():
    _test_cfg = {**_conn.settings_dict.get("TEST", {}), **_default_database["TEST"]}
    _conn.settings_dict.update({**_default_database, "TEST": _test_cfg})

pytestmark = pytest.mark.django_db

PATH = "/v1/internal/kestra/scrape-start"
SLOT = "2026-12-26T06:00:00+00:00"
_TOKENS = TokenSession()


@pytest.fixture(autouse=True)
def _real_identity_boundary():
    with jwks_patched():
        yield
        _TOKENS.unbind()


def _token() -> str:
    token = get_settings().kestra_callback_token
    assert token, "VOYANT_KESTRA_CALLBACK_TOKEN must be set for the callback tests"
    return token


@pytest.fixture()
def stack():
    tenant = f"tenant-cb-{uuid.uuid4().hex[:10]}"
    job = ScrapeJob.objects.create(tenant_id=tenant, urls=["https://example.test/"])
    schedule = ScrapeSchedule.objects.create(
        task=job, tenant_id=tenant, cron_expr="0 6 * * *", timezone="UTC", enabled=False
    )
    yield {"tenant": tenant, "job": job, "schedule": schedule}
    ScheduleFiring.objects.filter(tenant_id=tenant).delete()
    ScrapeRun.objects.filter(tenant_id=tenant).delete()
    ScrapeSchedule.objects.filter(tenant_id=tenant).delete()
    ScrapeJob.objects.filter(tenant_id=tenant).delete()


def _grant_and_enable(stack) -> None:
    item = request_enable(stack["tenant"], str(stack["schedule"].id), "agent:bot")
    ApprovalService.approve(
        tenant_id=stack["tenant"],
        request_id=str(item.id),
        approver_id="human:ops",
        actor_lane=Receipt.Lane.USER,
    )
    apply_enable(stack["tenant"], str(stack["schedule"].id))
    stack["schedule"].refresh_from_db()
    assert stack["schedule"].enabled is True


def _post(payload: dict, *, tenant: str, token: str | None = None, with_tenant: bool = True):
    headers = {"Authorization": f"Bearer {token if token is not None else _token()}"}
    if with_tenant:
        headers["X-Tenant-ID"] = tenant
    return Client().post(
        PATH,
        data=json.dumps(payload),
        content_type="application/json",
        headers=headers,
    )


def test_service_token_is_required(stack):
    payload = {"schedule_id": str(stack["schedule"].id), "slot": SLOT}
    anon = Client().post(PATH, data=json.dumps(payload), content_type="application/json")
    assert anon.status_code == 401
    bad = _post(payload, tenant=stack["tenant"], token="not-the-token")
    assert bad.status_code == 401


def test_service_token_does_not_open_other_routes(stack):
    headers = {
        "Authorization": f"Bearer {_token()}",
        "X-Tenant-ID": stack["tenant"],
    }
    response = Client().get("/v1/scraper/v2/schedules", headers=headers)
    assert response.status_code in (401, 403)


def test_tenant_header_is_required(stack):
    payload = {"schedule_id": str(stack["schedule"].id), "slot": SLOT}
    response = _post(payload, tenant=stack["tenant"], with_tenant=False)
    assert response.status_code == 400


def test_callback_denies_without_applied_grant(stack):
    ScrapeSchedule.objects.filter(id=stack["schedule"].id).update(enabled=True)
    response = _post(
        {"schedule_id": str(stack["schedule"].id), "slot": SLOT}, tenant=stack["tenant"]
    )
    assert response.status_code == 403
    assert ScheduleFiring.objects.filter(schedule=stack["schedule"]).count() == 0
    denial = Receipt.objects.get(
        tenant_id=stack["tenant"],
        action="schedule.fire_denied",
        resource_id=str(stack["schedule"].id),
    )
    assert denial.kind == Receipt.Kind.DENIAL
    assert denial.details["code"] == "enable_not_granted"


def test_callback_refuses_foreign_tenant(stack):
    _grant_and_enable(stack)
    response = _post(
        {"schedule_id": str(stack["schedule"].id), "slot": SLOT},
        tenant=f"other-{uuid.uuid4().hex[:6]}",
    )
    assert response.status_code == 404


def test_callback_fires_once_and_is_idempotent_per_slot(stack):
    _grant_and_enable(stack)
    payload = {"schedule_id": str(stack["schedule"].id), "slot": SLOT}

    first = _post(payload, tenant=stack["tenant"])
    assert first.status_code == 202, first.content
    body = first.json()
    assert body["idempotent"] is False
    assert body["schedule_id"] == str(stack["schedule"].id)
    assert body["job_id"] == str(stack["job"].job_id)
    assert body["run_id"]
    assert ScrapeRun.objects.filter(id=body["run_id"], tenant_id=stack["tenant"]).exists()
    firing = ScheduleFiring.objects.get(schedule=stack["schedule"])
    assert firing.status == ScheduleFiring.Status.EXECUTED
    assert firing.run_id == body["run_id"]
    fired = Receipt.objects.get(
        tenant_id=stack["tenant"],
        action="schedule.fired",
        resource_id=str(stack["schedule"].id),
    )
    assert fired.details["run_id"] == body["run_id"]
    assert fired.actor == "kestra-callback"

    again = _post(payload, tenant=stack["tenant"])
    assert again.status_code == 202
    assert again.json()["idempotent"] is True
    assert again.json()["run_id"] == body["run_id"]
    assert ScheduleFiring.objects.filter(schedule=stack["schedule"]).count() == 1
    assert (
        Receipt.objects.filter(
            tenant_id=stack["tenant"],
            action="schedule.fired",
            resource_id=str(stack["schedule"].id),
        ).count()
        == 1
    )


def test_callback_rejects_bad_slot(stack):
    _grant_and_enable(stack)
    response = _post(
        {"schedule_id": str(stack["schedule"].id), "slot": "not-a-time"}, tenant=stack["tenant"]
    )
    assert response.status_code == 400
    assert ScheduleFiring.objects.filter(schedule=stack["schedule"]).count() == 0
