"""AC tests for the PKG-W1 scheduler service and firing gate.

Kestra v2.1.2 is the ONE trigger engine (Phase 1.2 atomic flip): a compiled
schedule flow calls ``POST /v1/internal/kestra/scrape-start`` and the callback
claims the slot in the ``ScheduleFiring`` ledger and runs
``execute_scheduled_job``. The in-repo ``SchedulerRunner.tick`` is gone. These
tests drive the real callback route in-process; live Kestra end-to-end
evidence lives in ``test_kestra_callback_api_live.py`` and
``test_schedule_api_kestra_live.py``.

AC bindings:

AC-19-013 · "Every mutating action (draft, publish, pause, run, re-run, kill,
approve, reject, SLA apply, undo) writes exactly one receipt into the shared
ledger with actor and lane; undo-of-undo is a new receipt."

AC-19-015 · "Flows render created `disabled: true`; the `Enable schedule`
affordance opens a `human-only` approval item in `/approvals` + inbox
(REJECT-SELF hidden + service DENY) and no agent holds scheduler/adapter
credentials; every firing carries its receipt."

AC-19-009 · "REJECT-SELF is enforced twice (Approve hidden for the requester
incl. its keyboard shortcut + service DENY with denial receipt), and no
agent action can cause unattended firing without a human approval the agent
cannot grant."

AC-06E-007 · "An agent-drafted unattended schedule/run renders
`pending-approval` until a human decision lands in `/approvals`; an agent
principal cannot approve its own request (AC-AG-003 — affordance hidden +
service-enforced)."
"""

from __future__ import annotations

import json
from datetime import UTC, datetime

import pytest
from django.conf import settings as _django_settings
from django.db import IntegrityError, transaction
from django.db import connections as _django_connections
from django.test import Client

from apps.approvals.decision_gate import ApprovalRefused
from apps.approvals.models import ApprovalRequest
from apps.approvals.services import ApprovalService
from apps.core.config import get_settings
from apps.governance.models_receipts import Receipt
from apps.scraper.models import ScheduleFiring, ScrapeJob, ScrapeRun, ScrapeSchedule
from apps.scraper.scheduler import (
    ScheduleEnableRefused,
    execute_scheduled_job,
    is_enable_granted,
    request_enable,
)
from apps.scraper.scheduler.service import SCHEDULE_RESOURCE_TYPE, apply_enable
from tests.auth_support import TokenSession, jwks_patched

# ---------------------------------------------------------------------------
# Test-database isolation for this module. Mirrors tests/integration/conftest.py.
# ---------------------------------------------------------------------------
_TEST_DB_NAME = "test_voyant_scraper_scheduler"
_default_database = _django_settings.DATABASES.get("default", {})
_default_database.setdefault("TEST", {})["NAME"] = _TEST_DB_NAME
for _conn in _django_connections.all():
    _test_cfg = {**_conn.settings_dict.get("TEST", {}), **_default_database["TEST"]}
    _conn.settings_dict.update({**_default_database, "TEST": _test_cfg})

pytestmark = pytest.mark.django_db

TENANT = "tenant-sched-runner"
CRON = "0 6 * * *"
CALLBACK_PATH = "/v1/internal/kestra/scrape-start"
SLOT = "2026-12-16T06:00:00+00:00"
SLOT_2 = "2026-12-17T06:00:00+00:00"

_TOKENS = TokenSession()


@pytest.fixture(autouse=True)
def _real_identity_boundary():
    with jwks_patched():
        yield
        _TOKENS.unbind()


def _identity(tenant: str) -> dict[str, str]:
    return _TOKENS.headers(tenant=tenant, uid=f"u-{tenant}", bind_context=False)


def _callback_token() -> str:
    token = get_settings().kestra_callback_token
    assert token, "VOYANT_KESTRA_CALLBACK_TOKEN must be set for the callback tests"
    return token


def _post_callback(schedule, slot: str = SLOT):
    return Client().post(
        CALLBACK_PATH,
        data=json.dumps({"schedule_id": str(schedule.id), "slot": slot}),
        content_type="application/json",
        headers={
            "Authorization": f"Bearer {_callback_token()}",
            "X-Tenant-ID": str(schedule.tenant_id),
        },
    )


@pytest.fixture()
def job():
    return ScrapeJob.objects.create(
        tenant_id=TENANT,
        urls=["https://example.test/"],
    )


@pytest.fixture()
def schedule(job):
    """A stored schedule created the way the API creates it: disabled (VOY-19-013)."""
    return ScrapeSchedule.objects.create(
        task=job,
        tenant_id=TENANT,
        cron_expr=CRON,
        timezone="UTC",
        enabled=False,
    )


def _grant_and_enable_without_engine(schedule):
    """Put the schedule in the exact state ``apply_enable`` produces.

    Opens the ONE human-only item, a human approves it, and the grant is
    recorded on the schedule (``enabled=True`` + ``enable_approval_id``). The
    Kestra trigger flip itself is proven in ``test_schedule_api_kestra_live.py``;
    this helper isolates the callback firing gate from the engine.
    """
    request = request_enable(TENANT, str(schedule.id), "agent:scheduler-bot")
    grant = ApprovalService.approve(
        tenant_id=TENANT,
        request_id=str(request.id),
        approver_id="user:human-decider",
        actor_lane=Receipt.Lane.USER,
    )
    ScrapeSchedule.objects.filter(id=schedule.id).update(
        enabled=True, enable_approval_id=str(grant.id)
    )
    schedule.refresh_from_db()
    return grant


# ---------------------------------------------------------------------------
# Behavior 2 — flows created disabled: true; nothing fires until enabled
# (AC-19-015 · AC-06E-007)
# ---------------------------------------------------------------------------


def test_schedule_created_disabled_never_fires(schedule):
    """AC-19-015 · AC-06E-007 — a disabled schedule never fires: the Kestra
    callback is DENIED (fail-closed) and no firing or fired receipt exists."""
    assert schedule.enabled is False
    response = _post_callback(schedule)
    assert response.status_code == 403
    assert not ScheduleFiring.objects.filter(schedule=schedule).exists()
    assert not Receipt.objects.filter(tenant_id=TENANT, action="schedule.fired").exists()


def test_model_create_defaults_to_disabled_fail_closed(job):
    """AC-19-015 — fail-closed at the MODEL layer: a bare ORM create is born
    disabled. The corpus law binds every creation path, not just the API."""
    schedule = ScrapeSchedule.objects.create(task=job, tenant_id=TENANT, cron_expr=CRON)
    assert schedule.enabled is False
    schedule.refresh_from_db()
    assert schedule.enabled is False


def test_api_create_forces_disabled_and_requests_enable_item(job, client):
    """AC-19-015 — API create forces disabled and opens the ONE human-only item."""
    from apps.kestra_adapter import KestraClient
    from apps.kestra_adapter.flows import namespace_for_tenant, scrape_flow_id

    resp = client.post(
        "/v1/scraper/v2/schedules",
        data=json.dumps(
            {"task_id": str(job.job_id), "cron_expr": CRON, "timezone": "UTC", "enabled": True}
        ),
        content_type="application/json",
        headers=_identity(TENANT),
    )
    assert resp.status_code == 201, resp.content
    body = resp.json()
    assert body["enabled"] is False, "created flows are `disabled: true`"
    stored = ScrapeSchedule.objects.get(id=body["id"])
    assert stored.enabled is False

    item = request_enable(TENANT, body["id"], "agent:scheduler-bot")
    assert item.request_type == ApprovalRequest.RequestType.ACTION_EXECUTION
    assert item.resource_type == SCHEDULE_RESOURCE_TYPE
    assert item.status == ApprovalRequest.Status.PENDING

    namespace = namespace_for_tenant(str(stored.tenant_id))
    flow_id = scrape_flow_id(stored)
    KestraClient().delete_flow(namespace, flow_id)


# ---------------------------------------------------------------------------
# Behavior 3 — enabling without an approved approval item is impossible
# (AC-19-009 · AC-06E-007 — fail-closed + denial receipt)
# ---------------------------------------------------------------------------


def test_enable_without_approved_item_is_refused_with_denial_receipt(schedule):
    """AC-19-009 · AC-06E-007 — no enable without a human-decided grant."""
    with pytest.raises(ScheduleEnableRefused) as excinfo:
        apply_enable(TENANT, str(schedule.id))
    assert excinfo.value.denial_receipt_id
    denial = Receipt.objects.get(id=excinfo.value.denial_receipt_id)
    assert denial.kind == Receipt.Kind.DENIAL
    assert denial.action == "schedule.enable_denied"
    assert denial.outcome == Receipt.Outcome.DENIED
    assert denial.details["code"] == "no_approved_enable"
    schedule.refresh_from_db()
    assert schedule.enabled is False

    # A pending item (nobody decided) is still not a grant.
    request_enable(TENANT, str(schedule.id), "agent:scheduler-bot")
    with pytest.raises(ScheduleEnableRefused):
        apply_enable(TENANT, str(schedule.id))
    schedule.refresh_from_db()
    assert schedule.enabled is False

    # The agent's own decision is refused by the REJECT-SELF service gate.
    item = ApprovalRequest.objects.get(
        resource_id=str(schedule.id), status=ApprovalRequest.Status.PENDING
    )
    with pytest.raises(ApprovalRefused) as self_approval:
        ApprovalService.approve(
            tenant_id=TENANT,
            request_id=str(item.id),
            approver_id="agent:scheduler-bot",
            actor_lane=Receipt.Lane.AGENT,
        )
    assert self_approval.value.denial_receipt_id
    assert not Receipt.objects.filter(
        tenant_id=TENANT,
        action="approval.approved",
        resource_id=str(item.id),
        outcome=Receipt.Outcome.SUCCESS,
    ).exists()
    assert Receipt.objects.filter(
        id=self_approval.value.denial_receipt_id,
        kind=Receipt.Kind.DENIAL,
        details__code="self_approval_denied",
    ).exists()
    with pytest.raises(ScheduleEnableRefused):
        apply_enable(TENANT, str(schedule.id))
    schedule.refresh_from_db()
    assert schedule.enabled is False
    assert not Receipt.objects.filter(tenant_id=TENANT, action="schedule.fired").exists()


def test_firing_gate_fails_closed_for_unverified_grant(schedule):
    """AC-19-009 — a grant that cannot be verified never enables a trigger."""
    ScrapeSchedule.objects.filter(id=schedule.id).update(enabled=True)
    schedule.refresh_from_db()
    assert is_enable_granted(schedule) is False

    response = _post_callback(schedule)
    assert response.status_code == 403
    denial = Receipt.objects.get(
        tenant_id=TENANT,
        action="schedule.fire_denied",
        resource_id=str(schedule.id),
    )
    assert denial.kind == Receipt.Kind.DENIAL
    assert denial.details["code"] == "enable_not_granted"
    assert not ScheduleFiring.objects.filter(schedule=schedule).exists()


# ---------------------------------------------------------------------------
# Behavior 4 — enable with an approved item fires through the callback
# (AC-19-015 + PLAN-M5-02 end-to-end)
# ---------------------------------------------------------------------------


def test_enabled_schedule_fires_end_to_end_with_receipt(schedule):
    """AC-19-015 · PLAN-M5-02 — a granted enable makes the stored job fire
    end-to-end at trigger time, with the receipt (AC-19-013) written once."""
    grant = _grant_and_enable_without_engine(schedule)
    assert schedule.enabled is True
    assert schedule.enable_approval_id == str(grant.id)
    assert is_enable_granted(schedule) is True

    response = _post_callback(schedule)
    assert response.status_code == 202, response.content
    body = response.json()
    assert body["idempotent"] is False
    assert body["schedule_id"] == str(schedule.id)
    assert body["slot"] == SLOT

    firing = ScheduleFiring.objects.get(schedule=schedule)
    assert firing.status == ScheduleFiring.Status.EXECUTED
    assert firing.run_id == body["run_id"]
    run = ScrapeRun.objects.get(id=body["run_id"])
    assert run.task_id == schedule.task_id

    receipts = Receipt.objects.filter(
        tenant_id=TENANT,
        action="schedule.fired",
        resource_id=str(schedule.id),
    )
    assert receipts.count() == 1
    receipt = receipts.get()
    assert receipt.kind == Receipt.Kind.MUTATION
    assert receipt.actor == "kestra-callback"
    assert receipt.actor_lane == Receipt.Lane.SYSTEM
    assert receipt.details["due_at"] == SLOT
    assert firing.receipt_id == str(receipt.id)


def test_execute_scheduled_job_runs_stored_job_end_to_end(schedule):
    """PLAN-M5-02 — the job body executes through the shared pure-execution
    dispatch with a run record; job id and run id travel separately."""
    fired: list[dict] = []

    def fake_dispatch(**kwargs):
        fired.append(kwargs)

    outcome = execute_scheduled_job(
        TENANT,
        schedule,
        ScheduleFiring(
            schedule=schedule, tenant_id=TENANT, due_at=datetime(2026, 12, 16, 6, 0, tzinfo=UTC)
        ),
        dispatch=fake_dispatch,
    )
    run = ScrapeRun.objects.get(id=outcome["run_id"])
    assert run.task_id == schedule.task_id
    assert run.status == ScrapeRun.Status.RUNNING
    assert run.trace_id == f"schedule-{schedule.id}:{SLOT}"
    assert fired and fired[0]["urls"] == list(schedule.task.urls)
    assert fired[0]["tenant_id"] == TENANT
    assert fired[0]["options"] == {}
    assert fired[0]["job_id"] == str(schedule.task.job_id)
    assert fired[0]["run_id"] == outcome["run_id"]
    assert fired[0]["job_id"] != fired[0]["run_id"]
    assert outcome["dispatch"] == "temporal.scrape_workflow"


def test_two_separate_slots_fire_twice_one_receipt_each(schedule):
    """AC-19-013 — each trigger slot is its own action with its own receipt."""
    _grant_and_enable_without_engine(schedule)
    first = _post_callback(schedule, SLOT)
    second = _post_callback(schedule, SLOT_2)
    assert first.status_code == 202 and first.json()["idempotent"] is False
    assert second.status_code == 202 and second.json()["idempotent"] is False
    assert first.json()["run_id"] != second.json()["run_id"]
    assert Receipt.objects.filter(tenant_id=TENANT, action="schedule.fired").count() == 2
    assert ScheduleFiring.objects.filter(schedule=schedule).count() == 2


def test_kestra_callback_is_the_only_firing_path():
    """LAW-00 — the in-repo runner is gone; Kestra is the ONE trigger engine."""
    import apps.scraper.scheduler as scheduler
    import apps.scraper.scheduler.runner as runner

    assert not hasattr(runner, "SchedulerRunner")
    assert not hasattr(scheduler, "SchedulerRunner")
    assert not hasattr(runner, "_due_slot")


# ---------------------------------------------------------------------------
# Behavior 5 — concurrent triggers fire exactly once (no double-fire)
# ---------------------------------------------------------------------------


def test_concurrent_trigger_claims_slot_exactly_once(schedule):
    """Exactly-once: a repeated callback for the same slot dispatches nothing
    new — the loser gets the existing run and writes no receipt."""
    _grant_and_enable_without_engine(schedule)
    winner = _post_callback(schedule)
    assert winner.status_code == 202
    winner_body = winner.json()

    loser = _post_callback(schedule)
    assert loser.status_code == 202
    loser_body = loser.json()
    assert loser_body["idempotent"] is True
    assert loser_body["run_id"] == winner_body["run_id"]
    assert ScheduleFiring.objects.filter(schedule=schedule).count() == 1
    assert Receipt.objects.filter(tenant_id=TENANT, action="schedule.fired").count() == 1
    assert ScrapeRun.objects.filter(tenant_id=TENANT).count() == 1


def test_slot_unique_constraint_is_the_db_backstop(schedule):
    """The ledger itself refuses a second claim of the same slot."""
    ScheduleFiring.objects.create(
        schedule=schedule,
        tenant_id=TENANT,
        due_at=datetime(2026, 12, 16, 6, 0, tzinfo=UTC),
        status=ScheduleFiring.Status.PENDING,
    )
    with pytest.raises(IntegrityError), transaction.atomic():
        ScheduleFiring.objects.create(
            schedule=schedule,
            tenant_id=TENANT,
            due_at=datetime(2026, 12, 16, 6, 0, tzinfo=UTC),
            status=ScheduleFiring.Status.PENDING,
        )
