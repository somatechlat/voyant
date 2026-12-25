"""AC tests for the PKG-W1 scheduler runner (``apps.scraper.scheduler``).

Controlled-clock evidence for the corpus flip proposal: ``spec-only · gap:
scheduler not implemented (storage-only)`` becomes real firing once every
behavior below is green. No sleeps — every test drives
``SchedulerRunner.tick(now=...)`` with explicit datetimes (the schedule's own
creation time is pinned too, so slot arithmetic never consults the real wall
clock) and a recording executor; the production executor seam is proven
separately with an injected dispatch — and in the sibling
``test_scheduler_runner_bookkeeping.py`` driven through the REAL storage
activities (real DB bookkeeping, no fakes).

AC bindings (annex cells copied verbatim; registry rows are the lead's —
``scripts/verification/ac_registry.json`` is not touched here):

AC-19-013 · "Every mutating action (draft, publish, pause, run, re-run, kill,
approve, reject, SLA apply, undo) writes exactly one receipt into the shared
ledger with actor and lane; undo-of-undo is a new receipt."

AC-19-015 · "Flows render created `disabled: true`; the `Enable schedule`
affordance opens a `human-only` approval item in `/approvals` + inbox
(REJECT-SELF hidden + service DENY) and no agent holds scheduler/adapter
credentials; until the PKG-W1 Kestra adapter ships, every firing claim
carries `spec-only · gap` and next-fire renders `—`."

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

from apps.approvals.decision_gate import ApprovalRefused
from apps.approvals.models import ApprovalRequest
from apps.approvals.services import ApprovalService
from apps.governance.models_receipts import Receipt
from apps.scraper.models import ScheduleFiring, ScrapeJob, ScrapeRun, ScrapeSchedule
from apps.scraper.scheduler import (
    ScheduleEnableRefused,
    SchedulerRunner,
    execute_scheduled_job,
    is_enable_granted,
    request_enable,
)
from apps.scraper.scheduler.service import SCHEDULE_RESOURCE_TYPE, apply_enable
from tests.auth_support import TokenSession, jwks_patched

# ---------------------------------------------------------------------------
# Test-database isolation for this module (module import is collection time —
# before the first django_db fixture creates a connection). Mirrors
# tests/integration/conftest.py: the default test database (``test_voyant``) is
# shared with other suites run in parallel and concurrent create/drop collides.
# This module therefore runs on its OWN test database; no shared file changes.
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

#: Real RS256 identity (VOY-ARCH-LAW-00): the bare X-Tenant-ID header-trust
#: convention is gone — the request authenticates with a genuinely signed,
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


#: The clock everything is measured against (controlled — never the wall clock).
CREATED_AT = datetime(2026, 12, 16, 5, 0, tzinfo=UTC)
SLOT = datetime(2026, 12, 16, 6, 0, tzinfo=UTC)
AFTER = datetime(2026, 12, 16, 12, 0, tzinfo=UTC)

UTC = UTC


def _utc(year: int, month: int, day: int, hour: int = 0, minute: int = 0) -> datetime:
    return datetime(year, month, day, hour, minute, tzinfo=UTC)


@pytest.fixture()
def job():
    return ScrapeJob.objects.create(
        tenant_id=TENANT,
        urls=["https://example.test/"],
    )


@pytest.fixture()
def schedule(job):
    """A stored schedule created the way the API creates it: disabled (VOY-19-013).

    ``created_at`` is pinned so the first cron slot is deterministic
    (06:00 of 2026-12-16) regardless of when the suite runs.
    """
    schedule = ScrapeSchedule.objects.create(
        task=job,
        tenant_id=TENANT,
        cron_expr=CRON,
        timezone="UTC",
        enabled=False,
    )
    ScrapeSchedule.objects.filter(id=schedule.id).update(created_at=CREATED_AT)
    schedule.refresh_from_db()
    return schedule


class RecordingExecutor:
    """Stands in for the job-body seam; records every firing it receives."""

    def __init__(self):
        self.calls: list[tuple[str, object, object]] = []

    def __call__(self, tenant_id, schedule, firing):
        self.calls.append((tenant_id, schedule, firing))
        return {"run_id": f"run-{len(self.calls)}", "job_id": str(schedule.task.job_id)}


def _approve_enable(schedule, *, approver: str, requester: str = "agent:scheduler-bot"):
    """The real enable flow through the ONE approvals queue (the only surface):
    open the human-only item → a human decides → the grant is applied."""
    request = request_enable(TENANT, str(schedule.id), requester)
    assert request.status == ApprovalRequest.Status.PENDING
    grant = ApprovalService.approve(
        tenant_id=TENANT,
        request_id=str(request.id),
        approver_id=approver,
        actor_lane=Receipt.Lane.USER,
    )
    apply_enable(TENANT, str(schedule.id))
    return grant


# ---------------------------------------------------------------------------
# Behavior 2 — flows created disabled: true; nothing fires until enabled
# (AC-19-015 · AC-06E-007)
# ---------------------------------------------------------------------------


def test_schedule_created_disabled_never_fires(schedule):
    """AC-19-015 · AC-06E-007 — "Flows render created `disabled: true`…" /
    "An agent-drafted unattended schedule/run renders `pending-approval`…"."""
    executor = RecordingExecutor()
    runner = SchedulerRunner(executor=executor)

    assert schedule.enabled is False
    # The trigger time comes and goes; a disabled schedule stays silent.
    outcomes = runner.tick(now=AFTER)
    assert outcomes == []
    assert executor.calls == []
    assert not ScheduleFiring.objects.filter(schedule=schedule).exists()
    assert not Receipt.objects.filter(tenant_id=TENANT, action="schedule.fired").exists()


def test_model_create_defaults_to_disabled_fail_closed(job):
    """AC-19-015 — "Flows render created `disabled: true`": fail-closed at the
    MODEL layer — a bare ORM create (no API, no service in the path) is born
    disabled. The corpus law binds every creation path, not just the API."""
    schedule = ScrapeSchedule.objects.create(task=job, tenant_id=TENANT, cron_expr=CRON)
    assert schedule.enabled is False
    schedule.refresh_from_db()
    assert schedule.enabled is False


def test_api_create_forces_disabled_and_requests_enable_item(job, client):
    """AC-19-015 — "Flows render created `disabled: true`; the `Enable schedule`
    affordance opens a `human-only` approval item in `/approvals` + inbox…"."""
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

    # The enable affordance opens the ONE human-only approval item.
    item = request_enable(TENANT, body["id"], "agent:scheduler-bot")
    assert item.request_type == ApprovalRequest.RequestType.ACTION_EXECUTION
    assert item.resource_type == SCHEDULE_RESOURCE_TYPE
    assert item.status == ApprovalRequest.Status.PENDING


# ---------------------------------------------------------------------------
# Behavior 3 — enabling without an approved approval item is impossible
# (AC-19-009 · AC-06E-007 — fail-closed + denial receipt)
# ---------------------------------------------------------------------------


def test_enable_without_approved_item_is_refused_with_denial_receipt(schedule):
    """AC-19-009 · AC-06E-007 — "…no agent action can cause unattended firing
    without a human approval the agent cannot grant" / "…an agent principal
    cannot approve its own request (AC-AG-003 — affordance hidden +
    service-enforced)."."""
    executor = RecordingExecutor()
    runner = SchedulerRunner(executor=executor)

    # No approval item at all → refused, denial receipt, still disabled.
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

    # The agent's own decision is refused by the REJECT-SELF service gate
    # (denial receipt inside the approvals service) and grants nothing.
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
    # The refusal is receipted (denial) and no successful decision exists.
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

    # And nothing fires through the whole ordeal.
    outcomes = runner.tick(now=AFTER)
    assert outcomes == []
    assert executor.calls == []
    assert not Receipt.objects.filter(tenant_id=TENANT, action="schedule.fired").exists()


def test_firing_gate_fails_closed_for_unverified_grant(schedule):
    """AC-19-009 — a grant that cannot be verified never enables a trigger."""
    # DB-surgery enable: `enabled` flipped without any approval item.
    ScrapeSchedule.objects.filter(id=schedule.id).update(enabled=True)
    schedule.refresh_from_db()
    assert is_enable_granted(schedule) is False

    executor = RecordingExecutor()
    runner = SchedulerRunner(executor=executor)
    # The slot is claimed, the firing DENIED (fail-closed) — never executed.
    outcomes = runner.tick(now=AFTER)
    assert [o.status for o in outcomes] == ["denied"]
    assert executor.calls == []
    denial = Receipt.objects.get(id=outcomes[0].receipt_id)
    assert denial.kind == Receipt.Kind.DENIAL
    assert denial.details["code"] == "enable_not_granted"
    assert ScheduleFiring.objects.get(schedule=schedule).status == ScheduleFiring.Status.DENIED


# ---------------------------------------------------------------------------
# Behavior 4 — enable with an approved item fires
# (AC-19-015 + PLAN-M5-02 end-to-end)
# ---------------------------------------------------------------------------


def test_enabled_schedule_fires_end_to_end_with_receipt(schedule):
    """AC-19-015 · PLAN-M5-02 — a granted enable makes the stored job fire
    end-to-end at trigger time, with the receipt (AC-19-013) written once."""
    grant = _approve_enable(schedule, approver="user:human-decider")
    schedule.refresh_from_db()
    assert schedule.enabled is True
    assert schedule.enable_approval_id == str(grant.id)
    assert is_enable_granted(schedule) is True

    executor = RecordingExecutor()
    runner = SchedulerRunner(executor=executor)
    outcomes = runner.tick(now=AFTER)

    assert len(outcomes) == 1
    (outcome,) = outcomes
    assert outcome.status == "executed"
    assert outcome.due_at == SLOT
    assert len(executor.calls) == 1

    # The firing ledger row + exactly one mutation receipt per AC-19-013.
    firing = ScheduleFiring.objects.get(schedule=schedule, due_at=outcome.due_at)
    assert firing.status == ScheduleFiring.Status.EXECUTED
    receipts = Receipt.objects.filter(
        tenant_id=TENANT,
        action="schedule.fired",
        resource_id=str(schedule.id),
    )
    assert receipts.count() == 1
    receipt = receipts.get()
    assert receipt.kind == Receipt.Kind.MUTATION
    assert receipt.actor == "system:scheduler-runner"
    assert receipt.actor_lane == Receipt.Lane.SYSTEM
    assert receipt.details["due_at"] == outcome.due_at.isoformat()
    assert firing.receipt_id == str(receipt.id)

    # The second tick at the same clock fires nothing new (one slot per due
    # schedule; the next slot is tomorrow 06:00).
    assert runner.tick(now=AFTER) == []
    assert receipts.count() == 1


def test_execute_scheduled_job_runs_stored_job_end_to_end(schedule):
    """PLAN-M5-02 — "the scheduler runner shall fire stored cron": the job body
    executes through the shared pure-execution dispatch with a run record."""
    _approve_enable(schedule, approver="user:human-decider")
    schedule.refresh_from_db()
    fired: list[dict] = []

    def fake_dispatch(**kwargs):
        fired.append(kwargs)

    outcome = execute_scheduled_job(
        TENANT,
        schedule,
        ScheduleFiring(schedule=schedule, tenant_id=TENANT, due_at=SLOT),
        dispatch=fake_dispatch,
    )
    run = ScrapeRun.objects.get(id=outcome["run_id"])
    assert run.task_id == schedule.task_id
    assert run.status == ScrapeRun.Status.RUNNING
    assert run.trace_id == f"schedule-{schedule.id}:{SLOT.isoformat()}"
    assert fired and fired[0]["urls"] == list(schedule.task.urls)
    assert fired[0]["tenant_id"] == TENANT
    assert fired[0]["options"] == {}
    # Identity seam (C1): the dispatch carries the ScrapeJob PK as job_id and
    # the ScrapeRun PK as run_id, separately — a run id is NEVER dispatched
    # as a job id.
    assert fired[0]["job_id"] == str(schedule.task.job_id)
    assert fired[0]["run_id"] == outcome["run_id"]
    assert fired[0]["job_id"] != fired[0]["run_id"]
    assert outcome["dispatch"] == "temporal.scrape_workflow"


def test_two_separate_slots_fire_twice_one_receipt_each(schedule):
    """AC-19-013 — 'every mutating action writes exactly one receipt': each
    trigger slot is its own action with its own receipt."""
    _approve_enable(schedule, approver="user:human-decider")
    schedule.refresh_from_db()
    executor = RecordingExecutor()
    runner = SchedulerRunner(executor=executor)

    first = runner.tick(now=AFTER)
    second = runner.tick(now=_utc(2026, 12, 17, 12, 0))
    assert [o.due_at for o in first + second] == [
        _utc(2026, 12, 16, 6, 0),
        _utc(2026, 12, 17, 6, 0),
    ]
    assert Receipt.objects.filter(tenant_id=TENANT, action="schedule.fired").count() == 2
    assert ScheduleFiring.objects.filter(schedule=schedule).count() == 2


# ---------------------------------------------------------------------------
# Behavior 5 — concurrent triggers fire exactly once (no double-fire)
# (AC-19-013 family — the firing ledger is the exactly-once backstop)
# ---------------------------------------------------------------------------


def test_concurrent_trigger_claims_slot_exactly_once(schedule, monkeypatch):
    """Exactly-once: two runners reaching the same slot produce one claim and
    one execution — the loser executes nothing and receipts nothing."""
    _approve_enable(schedule, approver="user:human-decider")
    schedule.refresh_from_db()
    winner_executor = RecordingExecutor()
    winner = SchedulerRunner(executor=winner_executor).tick(now=AFTER)
    assert [o.status for o in winner] == ["executed"]

    # The loser raced and computed the SAME slot from stale state (its own
    # cursor predates the winner's claim) — the unique constraint on
    # (schedule, due_at) is the exactly-once backstop.
    import apps.scraper.scheduler.runner as runner_module

    monkeypatch.setattr(runner_module, "_due_slot", lambda schedule, now: SLOT)
    loser_executor = RecordingExecutor()
    loser = SchedulerRunner(executor=loser_executor).tick(now=AFTER)
    assert [o.status for o in loser] == ["skipped"]
    assert loser[0].details == {"reason": "slot_claimed_concurrently"}
    assert loser_executor.calls == []

    assert ScheduleFiring.objects.filter(schedule=schedule, due_at=SLOT).count() == 1
    assert Receipt.objects.filter(tenant_id=TENANT, action="schedule.fired").count() == 1
    assert len(winner_executor.calls) == 1


def test_slot_unique_constraint_is_the_db_backstop(schedule):
    """The ledger itself refuses a second claim of the same slot."""
    slot = SLOT
    ScheduleFiring.objects.create(
        schedule=schedule, tenant_id=TENANT, due_at=slot, status=ScheduleFiring.Status.PENDING
    )
    with pytest.raises(IntegrityError), transaction.atomic():
        ScheduleFiring.objects.create(
            schedule=schedule, tenant_id=TENANT, due_at=slot, status=ScheduleFiring.Status.PENDING
        )


def test_missed_slots_catch_up_one_per_tick_never_a_stampede(schedule):
    """Honest catch-up: a runner that was down fires one slot per tick, each
    exactly once — never N executions at once."""
    _approve_enable(schedule, approver="user:human-decider")
    schedule.refresh_from_db()
    # The schedule has been due for two days already.
    ScrapeSchedule.objects.filter(id=schedule.id).update(created_at=_utc(2026, 12, 14, 0, 0))
    schedule.refresh_from_db()
    executor = RecordingExecutor()
    runner = SchedulerRunner(executor=executor)

    first = runner.tick(now=_utc(2026, 12, 16, 23, 0))
    assert [o.due_at for o in first] == [_utc(2026, 12, 14, 6, 0)]
    second = runner.tick(now=_utc(2026, 12, 16, 23, 30))
    assert [o.due_at for o in second] == [_utc(2026, 12, 15, 6, 0)]
    third = runner.tick(now=_utc(2026, 12, 16, 23, 45))
    assert [o.due_at for o in third] == [_utc(2026, 12, 16, 6, 0)]
    assert runner.tick(now=_utc(2026, 12, 16, 23, 50)) == []  # next: 12-17 06:00
    assert len(executor.calls) == 3
    assert ScheduleFiring.objects.filter(schedule=schedule).count() == 3
