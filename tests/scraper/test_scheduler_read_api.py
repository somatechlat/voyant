"""AC tests for the scheduler↔UI read contract (crack C4, 2026-12-16 audit).

The contract was prose only (``scheduler/__init__``: "screen 19 render states
must match this exactly") while NOTHING served firing state. These tests pin
the served half: ``GET /v1/scraper/v2/schedules/{id}/firings`` and the schedule
response's ``next_fire_utc`` / ``enable_approval`` fields.

AC bindings (annex cells paraphrased; registry rows are the lead's —
``scripts/verification/ac_registry.json`` is not touched here):

AC-19-015 · "…a decided enable applies at the next `tick()` — next-fire renders
`—` until then (no firing claim without a human decision) and the computed
cron slot (`CronExpression.next_after`) afterwards, every firing claim
carrying its receipt."

AC-06E-007 · "An agent-drafted unattended schedule/run renders
`pending-approval` until a human decision lands in `/approvals`…"

DST law (``scheduler/cron.py`` module docstring — one policy, shared by
``matches()`` and ``next_after()``): a wall time skipped by a DST jump never
fires (no silent shift); a repeated wall time fires once, at its FIRST
occurrence.

No sleeps and no guessed values: every assertion either drives the real cron
parser with explicit instants or compares against the very function the API
serves.
"""

from __future__ import annotations

import json
from datetime import UTC, datetime

import pytest
from django.test import Client

from apps.approvals.models import ApprovalRequest
from apps.approvals.services import ApprovalService
from apps.governance.models_receipts import Receipt
from apps.scraper.models import ScheduleFiring, ScrapeJob, ScrapeSchedule
from apps.scraper.scheduler import is_enable_granted, read_state
from apps.scraper.scheduler.service import SCHEDULE_RESOURCE_TYPE, apply_enable, request_enable
from tests.auth_support import TokenSession, jwks_patched

# ---------------------------------------------------------------------------
# Test-database isolation for this module (module import is collection time —
# before the first django_db fixture creates a connection). Mirrors
# tests/scraper/test_scheduler_runner.py: the default test database is shared
# with other suites, so this module runs on its OWN test database.
# ---------------------------------------------------------------------------
_TEST_DB_NAME = "test_voyant_scraper_scheduler_read"
from django.conf import settings as _django_settings  # noqa: E402
from django.db import connections as _django_connections  # noqa: E402

_default_database = _django_settings.DATABASES.get("default", {})
_default_database.setdefault("TEST", {})["NAME"] = _TEST_DB_NAME
for _conn in _django_connections.all():
    _test_cfg = {**_conn.settings_dict.get("TEST", {}), **_default_database["TEST"]}
    _conn.settings_dict.update({**_default_database, "TEST": _test_cfg})

pytestmark = pytest.mark.django_db

BASE = "/v1/scraper/v2"
TENANT = "tenant-sched-read"
TENANT_B = "tenant-sched-read-other"
CRON = "0 6 * * *"

#: Real RS256 identities (VOY-ARCH-LAW-00): the bare X-Tenant-ID header-trust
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


def _auth_only() -> dict[str, str]:
    """A real identity that states NO tenant claim.

    The fail-closed tenant surface must reject it with the named 400 —
    nothing is assumed, no default tenant is substituted.
    """
    return {"Authorization": _identity(TENANT)["Authorization"]}


def _utc(year: int, month: int, day: int, hour: int = 0, minute: int = 0) -> datetime:
    return datetime(year, month, day, hour, minute, tzinfo=UTC)


@pytest.fixture()
def job():
    return ScrapeJob.objects.create(tenant_id=TENANT, urls=["https://example.test/"])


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


def _enable_grant(schedule, *, approver: str = "human:ops", requester: str = "agent:bot"):
    """The real enable flow through the ONE approvals queue: open → human decides."""
    item = request_enable(TENANT, str(schedule.id), requester)
    return ApprovalService.approve(
        tenant_id=TENANT,
        request_id=str(item.id),
        approver_id=approver,
        actor_lane=Receipt.Lane.USER,
    )


def _get(path: str, tenant: str | None = TENANT) -> dict:
    client = Client()
    headers = _identity(tenant) if tenant is not None else _auth_only()
    response = client.get(path, headers=headers)
    return {"status": response.status_code, "json": response.json()}


# ---------------------------------------------------------------------------
# 1. GET /schedules/{id}/firings — the ScheduleFiring ledger, newest first
# ---------------------------------------------------------------------------


def test_firings_ledger_rows_render_newest_first_with_exact_shape(schedule):
    """Ledger rows render [{slot_utc, status, fired_at, run_id|null, job_id}],
    newest slot first — and ``fired_at`` is the recorded outcome transition
    (null while a slot is claimed-but-unexecuted), never the slot, never a
    guess (the honesty law)."""
    pending_row = ScheduleFiring.objects.create(
        schedule=schedule,
        tenant_id=TENANT,
        due_at=_utc(2026, 12, 17, 6),
        status=ScheduleFiring.Status.PENDING,
    )
    denied_row = ScheduleFiring.objects.create(
        schedule=schedule,
        tenant_id=TENANT,
        due_at=_utc(2026, 12, 16, 6),
        status=ScheduleFiring.Status.DENIED,
    )
    executed_row = ScheduleFiring.objects.create(
        schedule=schedule,
        tenant_id=TENANT,
        due_at=_utc(2026, 12, 15, 6),
        status=ScheduleFiring.Status.EXECUTED,
        run_id="run-42",
    )
    denied_row.refresh_from_db()
    executed_row.refresh_from_db()

    result = _get(f"{BASE}/schedules/{schedule.id}/firings")

    assert result["status"] == 200
    rows = result["json"]
    assert [r["slot_utc"] for r in rows] == [
        pending_row.due_at.isoformat(),
        denied_row.due_at.isoformat(),
        executed_row.due_at.isoformat(),
    ]
    expected_keys = {"slot_utc", "status", "fired_at", "run_id", "job_id"}
    assert all(set(r) == expected_keys for r in rows)

    newest = rows[0]
    assert newest["status"] == "pending"
    assert newest["fired_at"] is None  # claimed, not yet executed — no fire time
    assert newest["run_id"] is None
    assert newest["job_id"] == str(schedule.task.job_id)

    assert rows[1]["status"] == "denied"
    assert rows[1]["fired_at"] == denied_row.updated_at.isoformat()
    assert rows[1]["run_id"] is None  # honest null — no run record for a denial

    assert rows[2]["status"] == "executed"
    assert rows[2]["fired_at"] == executed_row.updated_at.isoformat()
    assert rows[2]["run_id"] == "run-42"
    assert rows[2]["job_id"] == str(schedule.task.job_id)


def test_firings_empty_ledger_is_honest_empty_list(schedule):
    result = _get(f"{BASE}/schedules/{schedule.id}/firings")
    assert result["status"] == 200
    assert result["json"] == []


def test_firings_cross_tenant_is_404_family_refusal(schedule):
    """A foreign schedule is a 404 — never a hint that it exists elsewhere."""
    result = _get(f"{BASE}/schedules/{schedule.id}/firings", tenant=TENANT_B)
    assert result["status"] == 404


def test_firings_missing_tenant_is_400_fail_closed(schedule):
    result = _get(f"{BASE}/schedules/{schedule.id}/firings", tenant=None)
    assert result["status"] == 400


def test_firings_and_schedule_responses_never_serialize_secrets(schedule):
    """Redaction law: the served shapes carry render state only — never the
    job's selectors/options/credentials or ledger internals."""
    ScheduleFiring.objects.create(
        schedule=schedule,
        tenant_id=TENANT,
        due_at=_utc(2026, 12, 16, 6),
        status=ScheduleFiring.Status.FAILED,
        error="internal detail that must not leak",
    )
    allowed_schedule_keys = {
        "id",
        "task_id",
        "cron_expr",
        "timezone",
        "enabled",
        "next_fire_utc",
        "next_evaluation_utc",
        "enable_approval",
        "sla_minutes",
        "created_at",
        "updated_at",
    }
    detail = _get(f"{BASE}/schedules/{schedule.id}")
    assert set(detail["json"]) == allowed_schedule_keys
    firings = _get(f"{BASE}/schedules/{schedule.id}/firings")
    assert set(firings["json"][0]) == {"slot_utc", "status", "fired_at", "run_id", "job_id"}
    assert "error" not in firings["json"][0]
    assert "internal detail" not in json.dumps(firings["json"])


# ---------------------------------------------------------------------------
# 2. next_fire_utc — computed with the REAL cron parser, never guessed
# ---------------------------------------------------------------------------


class _FrozenClock:
    """Stands in for ``read_state.tz`` — the derivation clock, made explicit."""

    def __init__(self, moment: datetime):
        self._moment = moment

    def now(self) -> datetime:
        return self._moment


def _granted_schedule(cron_expr: str, timezone_name: str):
    job = ScrapeJob.objects.create(tenant_id=TENANT, urls=["https://example.test/"])
    schedule = ScrapeSchedule.objects.create(
        task=job,
        tenant_id=TENANT,
        cron_expr=cron_expr,
        timezone=timezone_name,
        enabled=False,
    )
    _enable_grant(schedule)
    apply_enable(TENANT, str(schedule.id))
    schedule.refresh_from_db()
    assert schedule.enabled is True
    return schedule


def test_next_fire_computed_from_real_cron_parser_fixed_tz(monkeypatch):
    """06:00 America/New_York (EST, UTC-5) at a fixed clock — exact slot."""
    schedule = _granted_schedule("0 6 * * *", "America/New_York")
    monkeypatch.setattr(read_state, "tz", _FrozenClock(_utc(2026, 12, 16, 9)))

    result = _get(f"{BASE}/schedules/{schedule.id}")

    assert result["json"]["next_fire_utc"] == "2026-12-16T11:00:00+00:00"
    assert result["json"]["enable_approval"] == "approved"


def test_next_fire_dst_skipped_wall_time_never_fires():
    """Spring forward 2026-03-08 (America/New_York): 02:30 does not exist that
    day — it NEVER fires and is never silently shifted; the slot is 2026-03-09
    02:30 EDT (06:30 UTC)."""
    schedule = _granted_schedule("30 2 * * *", "America/New_York")

    slot = read_state.next_fire_utc(schedule, now=_utc(2026, 3, 8, 5))

    assert slot == "2026-03-09T06:30:00+00:00"


def test_next_fire_dst_repeated_wall_time_fires_once_first_occurrence():
    """Fall back 2026-11-01 (America/New_York): 01:30 happens twice — the slot
    fires ONCE, at its FIRST occurrence (05:30 UTC); the second occurrence
    (06:30 UTC) is not a slot, so the next fire is 2026-11-02 01:30 EST."""
    schedule = _granted_schedule("30 1 * * *", "America/New_York")

    first = read_state.next_fire_utc(schedule, now=_utc(2026, 11, 1, 4))
    after_first = read_state.next_fire_utc(schedule, now=_utc(2026, 11, 1, 5, 30))

    assert first == "2026-11-01T05:30:00+00:00"
    assert after_first == "2026-11-02T06:30:00+00:00"


def test_next_fire_null_when_disabled(schedule):
    """A disabled schedule promises no fire — `—` (null), never a value."""
    result = _get(f"{BASE}/schedules/{schedule.id}")
    assert result["json"]["next_fire_utc"] is None
    assert read_state.next_fire_utc(schedule) is None


def test_next_fire_null_when_enable_not_granted_fail_closed(job):
    """AC-19-015: no firing claim without a human decision — a legacy
    ``enabled`` row (DB-surgery enable, no grant) never fires, so next-fire
    stays ``—`` (fail-closed) even though the flag is set."""
    legacy = ScrapeSchedule.objects.create(
        task=job,
        tenant_id=TENANT,
        cron_expr=CRON,
        timezone="UTC",
        enabled=True,
    )
    assert is_enable_granted(legacy) is False
    result = _get(f"{BASE}/schedules/{legacy.id}")
    assert result["json"]["next_fire_utc"] is None
    assert result["json"]["enable_approval"] == "none"


def test_impossible_cron_is_refused_by_the_engine_fail_closed():
    """Feb 30 never comes: Kestra rejects the flow (no valid execution date),
    the enable is rolled back and the refusal is a real denial receipt."""
    from apps.scraper.scheduler.service import ScheduleEnableRefused

    job = ScrapeJob.objects.create(tenant_id=TENANT, urls=["https://example.test/"])
    schedule = ScrapeSchedule.objects.create(
        task=job,
        tenant_id=TENANT,
        cron_expr="0 0 30 2 *",
        timezone="UTC",
        enabled=False,
    )
    _enable_grant(schedule)

    with pytest.raises(ScheduleEnableRefused) as exc:
        apply_enable(TENANT, str(schedule.id))

    assert exc.value.code == "engine_unavailable"
    schedule.refresh_from_db()
    assert schedule.enabled is False


# ---------------------------------------------------------------------------
# 3. enable_approval — the ONE enable-approval linkage, fail-closed
# ---------------------------------------------------------------------------


def test_enable_approval_none_when_never_requested(schedule):
    result = _get(f"{BASE}/schedules/{schedule.id}")
    assert result["json"]["enable_approval"] == "none"


def test_enable_approval_pending_with_open_item(schedule):
    request_enable(TENANT, str(schedule.id), "agent:bot")
    result = _get(f"{BASE}/schedules/{schedule.id}")
    assert result["json"]["enable_approval"] == "pending"


def test_enable_approval_pending_until_tick_applies_grant(schedule):
    """The timing contract window (scheduler/__init__): a decided approval is
    NOT applied at decision time — until the tick applies it the schedule is
    still disabled, renders `pending-approval` (enable_approval=pending) and
    next-fire stays `—`."""
    _enable_grant(schedule)  # decided, NOT applied (no apply_enable)
    schedule.refresh_from_db()

    result = _get(f"{BASE}/schedules/{schedule.id}")

    assert result["json"]["enable_approval"] == "pending"
    assert result["json"]["enabled"] is False
    assert result["json"]["next_fire_utc"] is None


def test_enable_approval_approved_only_with_applied_human_grant(schedule):
    _enable_grant(schedule)
    apply_enable(TENANT, str(schedule.id))
    schedule.refresh_from_db()

    result = _get(f"{BASE}/schedules/{schedule.id}")

    assert result["json"]["enable_approval"] == "approved"
    assert result["json"]["enabled"] is True


def test_enable_approval_rejected(schedule):
    item = request_enable(TENANT, str(schedule.id), "agent:bot")
    ApprovalService.reject(
        tenant_id=TENANT,
        request_id=str(item.id),
        approver_id="human:ops",
        reason="not this one",
        actor_lane=Receipt.Lane.USER,
    )
    result = _get(f"{BASE}/schedules/{schedule.id}")
    assert result["json"]["enable_approval"] == "rejected"


def test_enable_approval_fail_closed_auto_approved_item_is_never_approved(schedule):
    """A rule auto-approve (or a self decision) never enables — and never
    claims ``approved``: the item history stays visible as none/pending."""
    ApprovalRequest.objects.create(
        tenant_id=TENANT,
        request_type=ApprovalRequest.RequestType.ACTION_EXECUTION,
        resource_type=SCHEDULE_RESOURCE_TYPE,
        resource_id=str(schedule.id),
        requester_id="agent:bot",
        approver_id="system-auto-approve",
        status=ApprovalRequest.Status.APPROVED,
    )
    result = _get(f"{BASE}/schedules/{schedule.id}")
    assert result["json"]["enable_approval"] == "none"
    assert result["json"]["next_fire_utc"] is None


def test_enable_approval_fail_closed_consumed_grant_pauses_to_none(schedule):
    """A consumed grant never re-grants (VOY-19-013): paused after an approved
    enable, the linkage is back to none — re-enabling opens a NEW item."""
    _enable_grant(schedule)
    apply_enable(TENANT, str(schedule.id))
    ScrapeSchedule.objects.filter(id=schedule.id).update(enabled=False)
    schedule.refresh_from_db()

    result = _get(f"{BASE}/schedules/{schedule.id}")

    assert result["json"]["enable_approval"] == "none"
    assert result["json"]["next_fire_utc"] is None


def test_enable_approval_fail_closed_unverifiable_linkage_is_none(job):
    legacy = ScrapeSchedule.objects.create(
        task=job,
        tenant_id=TENANT,
        cron_expr=CRON,
        timezone="UTC",
        enabled=True,
        enable_approval_id="not-a-uuid",
    )
    result = _get(f"{BASE}/schedules/{legacy.id}")
    assert result["json"]["enable_approval"] == "none"
    assert result["json"]["next_fire_utc"] is None


def test_schedule_list_carries_the_read_contract(schedule):
    """The list object carries the same contract fields as the detail."""
    result = _get(f"{BASE}/schedules")
    assert result["status"] == 200
    row = next(r for r in result["json"] if r["id"] == str(schedule.id))
    assert row["next_fire_utc"] is None
    assert row["enable_approval"] == "none"


def test_create_schedule_response_reports_the_contract(job):
    """A schedule is created `disabled: true` — its response honestly reports
    no next fire and no enable approval."""
    client = Client()
    response = client.post(
        f"{BASE}/schedules",
        data=json.dumps({"task_id": str(job.job_id), "cron_expr": CRON, "timezone": "UTC"}),
        content_type="application/json",
        headers=_identity(TENANT),
    )
    assert response.status_code == 201
    body = response.json()
    assert body["enabled"] is False
    assert body["next_fire_utc"] is None
    assert body["enable_approval"] == "none"


def test_update_enable_request_serves_the_pending_window(job):
    """PUT enabled=true opens the ONE approval item and stays fail-closed: the
    response serves the pending window (enable_approval=pending, next-fire
    null) — enable is NEVER instant."""
    schedule = ScrapeSchedule.objects.create(
        task=job,
        tenant_id=TENANT,
        cron_expr=CRON,
        timezone="UTC",
        enabled=False,
    )
    client = Client()
    response = client.put(
        f"{BASE}/schedules/{schedule.id}",
        data=json.dumps({"enabled": True}),
        content_type="application/json",
        headers=_identity(TENANT),
    )
    assert response.status_code == 200
    body = response.json()
    assert body["enabled"] is False
    assert body["enable_approval"] == "pending"
    assert body["next_fire_utc"] is None
