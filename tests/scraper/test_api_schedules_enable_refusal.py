"""VOY-ARCH-LAW-00 — the schedule-enable refusal is SURFACED, never swallowed.

Before the law (honest pre-fix record): ``update_schedule`` caught
``ScheduleEnableRefused`` with ``pass`` — the denial receipt + disabled state
were honest, but the HTTP caller could not tell "enable granted and applied"
from "enable refused; the schedule is still disabled". These tests pin the
refusal verdict on the update response (``enable_refused`` + the service's
named code + verbatim reason + the ``schedule.enable_denied`` denial receipt
reference) and prove every refusal FAILS VISIBLE: no field is invented, and
the schedule never flips enabled.

Response contract (frozen here — ``ScheduleUpdateResponseSchema``):
``enable_refused: bool`` · ``enable_refused_code: no_approved_enable |
human_only | None`` · ``enable_refused_reason: str | None`` (verbatim) ·
``enable_denial_receipt_id: str | None``.
"""

from __future__ import annotations

import json

import pytest
from django.test import Client

from apps.approvals.models import ApprovalRequest
from apps.approvals.services import ApprovalService
from apps.governance.models_receipts import Receipt
from apps.scraper.models import ScrapeJob, ScrapeSchedule
from tests.auth_support import TokenSession, jwks_patched

# ---------------------------------------------------------------------------
# Test-database isolation for this module (module import is collection time —
# before the first django_db fixture creates a connection). Mirrors
# tests/scraper/test_scheduler_read_api.py: the default test database is shared
# with other suites, so this module runs on its OWN test database.
# ---------------------------------------------------------------------------
_TEST_DB_NAME = "test_voyant_scraper_enable_refusal"
from django.conf import settings as _django_settings  # noqa: E402
from django.db import connections as _django_connections  # noqa: E402

_default_database = _django_settings.DATABASES.get("default", {})
_default_database.setdefault("TEST", {})["NAME"] = _TEST_DB_NAME
for _conn in _django_connections.all():
    _test_cfg = {**_conn.settings_dict.get("TEST", {}), **_default_database["TEST"]}
    _conn.settings_dict.update({**_default_database, "TEST": _test_cfg})

pytestmark = pytest.mark.django_db

BASE = "/v1/scraper/v2"
TENANT = "tenant-enable-refusal"
CRON = "0 6 * * *"

#: Real RS256 identity (VOY-ARCH-LAW-00): the bare X-Tenant-ID header-trust
#: convention is gone — every request authenticates with a genuinely signed,
#: genuinely validated token whose tenant claim matches its header.
_TOKENS = TokenSession()


@pytest.fixture(autouse=True)
def _real_identity_boundary():
    """The IdP key-document stand-in is active for every test here; minted
    principals are unbound at teardown (tests/auth_support.py)."""
    with jwks_patched():
        yield
        _TOKENS.unbind()


def _identity(tenant: str) -> dict[str, str]:
    return _TOKENS.headers(tenant=tenant, uid=f"u-{tenant}", bind_context=False)


@pytest.fixture()
def schedule():
    job = ScrapeJob.objects.create(tenant_id=TENANT, urls=["https://example.test/"])
    return ScrapeSchedule.objects.create(
        task=job,
        tenant_id=TENANT,
        cron_expr=CRON,
        timezone="UTC",
        enabled=False,
    )


def _put_enable(schedule) -> dict:
    client = Client()
    response = client.put(
        f"{BASE}/schedules/{schedule.id}",
        data=json.dumps({"enabled": True}),
        content_type="application/json",
        headers=_identity(TENANT),
    )
    return {"status": response.status_code, "json": response.json()}


def _denial_receipts(schedule):
    return Receipt.objects.filter(
        tenant_id=TENANT,
        kind=Receipt.Kind.DENIAL,
        action="schedule.enable_denied",
        resource_id=str(schedule.id),
    )


def test_update_enable_refusal_is_surfaced_in_the_response(schedule):
    """A refused enable is VISIBLE on the response (VOY-ARCH-LAW-00): the
    caller can always tell "granted and applied" from "refused; still
    disabled" — named code + verbatim reason + the denial receipt reference,
    and the schedule never flips enabled."""
    result = _put_enable(schedule)

    assert result["status"] == 200
    body = result["json"]
    assert body["enable_refused"] is True
    assert body["enable_refused_code"] == "no_approved_enable"
    # The refusal message is the service's own, verbatim (SR-08) — it names
    # the human-only law, never a reworded substitute.
    assert "trigger-enable refused" in body["enable_refused_reason"]
    assert "VOY-19-013" in body["enable_refused_reason"]
    # The receipt reference is the real `schedule.enable_denied` denial the
    # service wrote (PLAN-GOV-02) — traceable, never a placeholder id.
    (denial,) = _denial_receipts(schedule)
    assert body["enable_denial_receipt_id"] == str(denial.id)
    assert denial.details["code"] == "no_approved_enable"
    # Refused = still disabled, honestly rendered on the same response.
    assert body["enabled"] is False
    assert body["next_fire_utc"] is None


def test_update_enable_granted_and_applied_reports_no_refusal(schedule):
    """The opposite verdict is equally explicit: a granted, human-decided,
    applied enable reports `enable_refused: False` with a null code/reason/
    receipt — the caller never has to infer which of the two happened."""
    from apps.scraper.scheduler.service import request_enable

    item = request_enable(TENANT, str(schedule.id), "agent:bot")
    ApprovalService.approve(
        tenant_id=TENANT,
        request_id=str(item.id),
        approver_id="human:ops",
        actor_lane=Receipt.Lane.USER,
    )

    result = _put_enable(schedule)

    assert result["status"] == 200
    body = result["json"]
    assert body["enable_refused"] is False
    assert body["enable_refused_code"] is None
    assert body["enable_refused_reason"] is None
    assert body["enable_denial_receipt_id"] is None
    assert body["enabled"] is True
    assert body["enable_approval"] == "approved"


def test_update_enable_refusal_code_human_only_is_the_services_own(schedule):
    """A rule-auto-approved (non-human) item never enables — and the refusal
    carries the service's `human_only` code unchanged (the named reason class
    travels to the caller; the sink never renames it)."""
    ApprovalRequest.objects.create(
        tenant_id=TENANT,
        request_type=ApprovalRequest.RequestType.ACTION_EXECUTION,
        resource_type="ScrapeSchedule",
        resource_id=str(schedule.id),
        requester_id="agent:bot",
        approver_id="system-auto-approve",
        status=ApprovalRequest.Status.APPROVED,
    )

    result = _put_enable(schedule)

    assert result["status"] == 200
    body = result["json"]
    assert body["enable_refused"] is True
    assert body["enable_refused_code"] == "human_only"
    (denial,) = _denial_receipts(schedule)
    assert body["enable_denial_receipt_id"] == str(denial.id)
    assert body["enabled"] is False


def test_update_without_enable_reports_no_refusal_verdict(schedule):
    """A field-only update invents no verdict: `enable_refused: False` and
    null code/reason/receipt (this call requested no enable)."""
    client = Client()
    response = client.put(
        f"{BASE}/schedules/{schedule.id}",
        data=json.dumps({"cron_expr": "0 7 * * *"}),
        content_type="application/json",
        headers=_identity(TENANT),
    )
    assert response.status_code == 200
    body = response.json()
    assert body["enable_refused"] is False
    assert body["enable_refused_code"] is None
    assert body["enable_refused_reason"] is None
    assert body["enable_denial_receipt_id"] is None
    assert body["cron_expr"] == "0 7 * * *"


def test_update_response_carries_the_frozen_verdict_fields(schedule):
    """The verdict fields are part of the frozen update contract (shape lock
    for the frontend round): every response carries exactly these names."""
    result = _put_enable(schedule)
    assert {
        "enable_refused",
        "enable_refused_code",
        "enable_refused_reason",
        "enable_denial_receipt_id",
    } <= set(result["json"].keys())


def test_update_receipt_records_the_refusal_in_details(schedule):
    """The `schedule.updated` mutation receipt records the refusal alongside
    the request (the ledger carries the same truth as the response)."""
    _put_enable(schedule)
    (updated,) = Receipt.objects.filter(
        tenant_id=TENANT, kind=Receipt.Kind.MUTATION, action="schedule.updated"
    )
    assert updated.details["enable_requested"] is True
    assert updated.details["enable_refused"] is True
    assert updated.details["enable_refused_code"] == "no_approved_enable"
