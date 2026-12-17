"""C1 evidence — the identity seam through REAL activity bookkeeping.

Companion to ``test_scheduler_runner.py`` (Behavior 6 lives here so each file
stays within the 650-line law): ``execute_scheduled_job`` and the full
``SchedulerRunner.tick`` firing path are driven through the REAL
``StorageActivities`` against REAL DB rows — no ``fake_dispatch``, no canned
results. Every assertion reads bookkeeping written by the real activities.

The identity law under test (the C1 crack): the dispatch carries the
``ScrapeJob`` PK as ``job_id`` (the key every bookkeeping row writes against)
and the per-firing ``ScrapeRun`` PK as ``run_id`` — separately. A run id
dispatched as a job id once broke every Temporal bookkeeping write: artifact
FK IntegrityError loops (unlimited Temporal retry → wedged workflow), silent
0-row job updates, and runs stuck ``running`` forever.
"""

from __future__ import annotations

from datetime import UTC, datetime
from functools import partial

import pytest
from django.conf import settings as _django_settings
from django.db import connections as _django_connections

from apps.approvals.models import ApprovalRequest
from apps.approvals.services import ApprovalService
from apps.governance.models_receipts import Receipt
from apps.scraper.models import (
    ScheduleFiring,
    ScrapeArtifact,
    ScrapeJob,
    ScrapeRun,
    ScrapeSchedule,
)
from apps.scraper.scheduler import SchedulerRunner, execute_scheduled_job, request_enable
from apps.scraper.scheduler.service import apply_enable

# ---------------------------------------------------------------------------
# Test-database isolation for this module — same dedicated database as
# ``test_scheduler_runner.py`` (both modules agree on the name, so one pytest
# session runs them on one DB; the name is unique vs other suites' parallel
# runs). Mirrors tests/integration/conftest.py. See that module for why.
# ---------------------------------------------------------------------------
_TEST_DB_NAME = "test_voyant_scraper_scheduler"
_default_database = _django_settings.DATABASES.get("default", {})
_default_database.setdefault("TEST", {})["NAME"] = _TEST_DB_NAME
for _conn in _django_connections.all():
    _test_cfg = {**_conn.settings_dict.get("TEST", {}), **_default_database["TEST"]}
    _conn.settings_dict.update({**_default_database, "TEST": _test_cfg})

pytestmark = pytest.mark.django_db

TENANT = "tenant-sched-bookkeeping"
CRON = "0 6 * * *"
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
    """A stored schedule created the way the API creates it: disabled
    (VOY-19-013); ``created_at`` pinned so the first cron slot is deterministic.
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


def _approve_enable(schedule, *, approver: str, requester: str = "agent:scheduler-bot"):
    """The real enable flow through the ONE approvals queue: open the
    human-only item → a human decides → the grant is applied."""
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


def real_activity_dispatch(**kwargs):
    """The REAL activity bookkeeping — no fakes, no canned results.

    This is the exact payload contract ``apps/scraper/workflow.py``
    (``ScrapeWorkflow``) sends to the real ``StorageActivities``: one
    ``store_artifact`` per URL (payload keyed by the ``ScrapeJob`` PK) and one
    ``finalize_job`` at the end carrying the per-firing ``run_id``. The
    workflow object itself needs a live Temporal worker; these activity calls
    ARE the bookkeeping under test (ORM rows + artifact store), so the
    assertions below read real DB state written by the real activities.
    """
    from apps.scraper.activities.storage_activities import StorageActivities

    activities = StorageActivities()
    artifacts: list[dict] = []
    errors: list[dict] = []
    for url in kwargs["urls"]:
        try:
            artifacts.append(
                activities.store_artifact(
                    {
                        "job_id": kwargs["job_id"],
                        "tenant_id": kwargs["tenant_id"],
                        "url": url,
                        "data": {"url": url, "source": "real_activity_dispatch"},
                    }
                )
            )
        except Exception as exc:  # noqa: BLE001 — mirrors the workflow's per-URL error path
            errors.append({"url": url, "error": str(exc)})
    activities.finalize_job(
        {
            "job_id": kwargs["job_id"],
            "run_id": kwargs["run_id"],
            "pages_fetched": len(kwargs["urls"]),
            "bytes_processed": 128,
            "artifact_count": len(artifacts),
            "error_count": len(errors),
        }
    )
    return {"run_id": kwargs["run_id"], "job_id": kwargs["job_id"]}


#: The production executor seam with the REAL activities behind the dispatch
#: (production's dispatch is the Temporal start; here the activities run
#: in-process so the bookkeeping is observable without a workflow server).
REAL_EXECUTOR = partial(execute_scheduled_job, dispatch=real_activity_dispatch)


# ---------------------------------------------------------------------------
# Identity + terminal-run bookkeeping
# ---------------------------------------------------------------------------


def test_execute_scheduled_job_real_bookkeeping_identity_and_terminal_run(schedule):
    """C1 — ``execute_scheduled_job`` driven through the REAL activities
    (``real_activity_dispatch``): the artifact row lands on the ``ScrapeJob``
    FK (a run id there is an IntegrityError loop), the job row is updated, and
    the ``ScrapeRun`` reaches a terminal state."""
    _approve_enable(schedule, approver="user:human-decider")
    schedule.refresh_from_db()
    firing = ScheduleFiring(schedule=schedule, tenant_id=TENANT, due_at=SLOT)
    outcome = execute_scheduled_job(TENANT, schedule, firing, dispatch=real_activity_dispatch)

    job = schedule.task
    assert outcome["job_id"] == str(job.job_id)
    assert outcome["run_id"] != outcome["job_id"], "run id and job id are different identities"

    # Artifact row created with the correct job FK — the seam the run-id
    # dispatch used to break with a Temporal-retried IntegrityError.
    artifact = ScrapeArtifact.objects.get(job=job)
    assert artifact.job_id == job.job_id
    assert artifact.source_url == "https://example.test/"

    # Job row updated by finalize_job.
    job.refresh_from_db()
    assert job.status == "succeeded"
    assert job.artifact_count == 1
    assert job.finished_at is not None

    # Run terminal — not stuck `running` forever.
    run = ScrapeRun.objects.get(id=outcome["run_id"])
    assert run.status == ScrapeRun.Status.SUCCEEDED
    assert run.completed_at is not None
    assert run.task_id == schedule.task_id


def test_runner_tick_real_bookkeeping_exactly_once_slot(schedule):
    """C1 + exactly-once slot — the whole firing path (tick → claim →
    ``execute_scheduled_job`` → REAL activities → REAL bookkeeping) with no
    injected dispatch fakes. A second tick at the same slot executes nothing:
    one slot, one run, one artifact set, one receipt."""
    _approve_enable(schedule, approver="user:human-decider")
    schedule.refresh_from_db()
    runner = SchedulerRunner(executor=REAL_EXECUTOR)

    outcomes = runner.tick(now=AFTER)
    assert [o.status for o in outcomes] == ["executed"]
    (outcome,) = outcomes

    firing = ScheduleFiring.objects.get(schedule=schedule, due_at=SLOT)
    assert firing.status == ScheduleFiring.Status.EXECUTED
    assert firing.run_id == outcome.run_id
    run = ScrapeRun.objects.get(id=outcome.run_id)
    assert run.status == ScrapeRun.Status.SUCCEEDED
    assert ScrapeArtifact.objects.filter(job=schedule.task).count() == 1

    # Exactly-once slot: nothing new executes at the same clock.
    assert runner.tick(now=AFTER) == []
    assert ScheduleFiring.objects.filter(schedule=schedule).count() == 1
    assert ScrapeRun.objects.count() == 1
    assert ScrapeArtifact.objects.filter(job=schedule.task).count() == 1
    assert Receipt.objects.filter(tenant_id=TENANT, action="schedule.fired").count() == 1


# ---------------------------------------------------------------------------
# The run → terminal transition happens exactly once per run
# ---------------------------------------------------------------------------


def test_finalize_job_transitions_run_exactly_once(job):
    """C1 — the ``ScrapeRun`` transitions to a terminal state exactly once per
    run: a retried ``finalize_job`` (Temporal activity retry) never
    re-transitions an already-terminal run."""
    from apps.scraper.activities.storage_activities import StorageActivities

    activities = StorageActivities()
    run = ScrapeRun.objects.create(
        task=job,
        tenant_id=TENANT,
        status=ScrapeRun.Status.RUNNING,
        started_at=_utc(2026, 12, 16, 6, 0),
    )
    params = {
        "job_id": str(job.job_id),
        "run_id": str(run.id),
        "pages_fetched": 1,
        "bytes_processed": 128,
        "artifact_count": 1,
        "error_count": 0,
    }
    first = activities.finalize_job(params)
    run.refresh_from_db()
    assert first["run_transitioned"] is True
    assert first["run_status"] == ScrapeRun.Status.SUCCEEDED
    assert run.status == ScrapeRun.Status.SUCCEEDED
    completed_at = run.completed_at
    assert completed_at is not None

    second = activities.finalize_job(params)
    run.refresh_from_db()
    assert second["run_transitioned"] is False
    assert run.status == ScrapeRun.Status.SUCCEEDED
    assert run.completed_at == completed_at, "an already-terminal run is never rewritten"


def test_finalize_job_marks_run_failed_when_errors_occurred(job):
    """C1 — run terminal mapping: any error → ``failed`` (ScrapeRun has no
    'partial'), while the job row keeps its own 'partial' semantics."""
    from apps.scraper.activities.storage_activities import StorageActivities

    activities = StorageActivities()
    run = ScrapeRun.objects.create(task=job, tenant_id=TENANT, status=ScrapeRun.Status.RUNNING)
    result = activities.finalize_job(
        {
            "job_id": str(job.job_id),
            "run_id": str(run.id),
            "error_count": 2,
        }
    )
    run.refresh_from_db()
    job.refresh_from_db()
    assert result["run_status"] == ScrapeRun.Status.FAILED
    assert run.status == ScrapeRun.Status.FAILED
    assert run.completed_at is not None
    assert job.status == "partial"


def test_finalize_job_fails_loudly_for_unknown_run_id(job):
    """C1 — a non-empty run id that matches no run is bookkeeping corruption
    (the classic symptom of a run id dispatched as a job id): never silent."""
    import uuid

    from apps.scraper.activities.storage_activities import StorageActivities

    with pytest.raises(ValueError, match="ScrapeRun"):
        StorageActivities().finalize_job(
            {"job_id": str(job.job_id), "run_id": str(uuid.uuid4()), "error_count": 0}
        )


# ---------------------------------------------------------------------------
# Fail-closed paths still leave the run terminal exactly once
# ---------------------------------------------------------------------------


def test_dispatch_failure_marks_run_failed(schedule):
    """Dispatch-time failure: the run record reaches its terminal ``failed``
    state and the exception propagates (the runner receipts ``fire_failed``)."""

    def broken_dispatch(**kwargs):
        raise RuntimeError("temporal unreachable")

    with pytest.raises(RuntimeError, match="temporal unreachable"):
        execute_scheduled_job(
            TENANT,
            schedule,
            ScheduleFiring(schedule=schedule, tenant_id=TENANT, due_at=SLOT),
            dispatch=broken_dispatch,
        )
    run = ScrapeRun.objects.get(task=schedule.task)
    assert run.status == ScrapeRun.Status.FAILED
    assert run.completed_at is not None


def test_scheduled_job_without_urls_fails_closed_with_terminal_run(job):
    """A URL-less stored job would make the workflow fail non-retryable BEFORE
    finalize_job — leaving the run stuck ``running``. The executor refuses
    first, so the run reaches a terminal state exactly once."""
    job.urls = []
    job.save(update_fields=["urls"])
    schedule = ScrapeSchedule.objects.create(
        task=job, tenant_id=TENANT, cron_expr=CRON, timezone="UTC", enabled=False
    )
    with pytest.raises(ValueError, match="no URLs"):
        execute_scheduled_job(
            TENANT,
            schedule,
            ScheduleFiring(schedule=schedule, tenant_id=TENANT, due_at=SLOT),
            dispatch=real_activity_dispatch,
        )
    run = ScrapeRun.objects.get(task=job)
    assert run.status == ScrapeRun.Status.FAILED
    assert run.completed_at is not None
