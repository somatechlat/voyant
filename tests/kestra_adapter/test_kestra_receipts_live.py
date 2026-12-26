"""Kestra execution → receipt bridge tests on the live stack (slice 4).

A real Schedule-triggered execution of the live Kestra v2.1.2 engine is
ingested by ``poll_schedule_executions`` and must write exactly one
``ScheduleFiring`` row and one ``schedule.fired`` receipt. Polling twice must
never double-receipt. No mocks, no skips: a missing env var or unreachable
engine fails the test.
"""

from __future__ import annotations

import os
import time
import unittest
import uuid

import pytest

from apps.governance.models_receipts import Receipt
from apps.kestra_adapter import (
    KestraClient,
    namespace_for_tenant,
    scrape_flow_id,
    sync_scrape_schedule,
)
from apps.kestra_adapter.receipts import (
    ExecutionPayloadError,
    ingest_execution,
    poll_schedule_executions,
)
from apps.scraper.models import ScheduleFiring, ScrapeJob, ScrapeSchedule
from apps.scraper.scheduler.cron import CronExpression

CALLBACK = "http://voyant-api:8000"


def _live_client() -> KestraClient:
    base = os.environ.get("KESTRA_URL", "")
    user = os.environ.get("KESTRA_USER", "")
    password = os.environ.get("KESTRA_PASSWORD", "")
    if not (base.strip() and user.strip() and password):
        raise AssertionError(
            "KESTRA_URL, KESTRA_USER and KESTRA_PASSWORD must be set for the live "
            "Kestra adapter tests (real engine, no skips)"
        )
    return KestraClient(
        base_url=base,
        username=user,
        password=password,
        tenant=os.environ.get("KESTRA_TENANT", "main"),
    )


def _probe_flow_yaml(namespace: str, flow_id: str) -> str:
    """A schedule-triggered probe flow in the schedule's exact namespace/flow id."""
    return (
        f"id: {flow_id}\n"
        f"namespace: {namespace}\n"
        "tasks:\n"
        "  - id: probe\n"
        "    type: io.kestra.plugin.core.debug.Return\n"
        "    format: probe\n"
        "triggers:\n"
        "  - id: schedule\n"
        "    type: io.kestra.plugin.core.trigger.Schedule\n"
        '    cron: "* * * * *"\n'
        "    timezone: UTC\n"
    )


class KestraReceiptLiveTests(unittest.TestCase):
    pytestmark = pytest.mark.django_db

    def setUp(self) -> None:
        super().setUp()
        self.client = _live_client()
        self.tenant = f"t-{uuid.uuid4().hex[:12]}"
        self._flows: list[tuple[str, str]] = []

    def tearDown(self) -> None:
        for namespace, flow_id in self._flows:
            if self.client.find_flow(namespace, flow_id) is not None:
                self.client.delete_flow(namespace, flow_id)
        super().tearDown()

    def _schedule(self) -> ScrapeSchedule:
        job = ScrapeJob.objects.create(
            tenant_id=self.tenant,
            urls=["https://example.com/page"],
            selectors={"title": "h1"},
            options={"engine": "httpx"},
        )
        return ScrapeSchedule.objects.create(
            task=job,
            tenant_id=self.tenant,
            cron_expr="0 8 * * *",
            timezone="UTC",
            enabled=False,
        )

    # ── live schedule execution → exactly one receipt ────────────────────

    def test_schedule_execution_writes_one_firing_row_and_receipt(self) -> None:
        schedule = self._schedule()
        namespace = namespace_for_tenant(self.tenant)
        flow_id = scrape_flow_id(schedule)
        self.client.create_flow(_probe_flow_yaml(namespace, flow_id))
        self._flows.append((namespace, flow_id))

        deadline = time.monotonic() + 90
        executions: list[dict] = []
        while time.monotonic() < deadline:
            executions = self.client.list_executions(namespace, flow_id)
            if any((e.get("state") or {}).get("current") == "SUCCESS" for e in executions):
                break
            time.sleep(5)
        self.assertTrue(executions, "the live Kestra schedule trigger did not fire in 90s")

        outcomes = poll_schedule_executions(schedule, self.client)
        self.assertEqual(len(outcomes), 1)
        outcome = outcomes[0]
        self.assertEqual(outcome["action"], "recorded")
        self.assertEqual(outcome["status"], ScheduleFiring.Status.EXECUTED)
        self.assertEqual(outcome["kestra_state"], "SUCCESS")
        self.assertEqual(outcome["created"], True)

        firing = ScheduleFiring.objects.get(schedule=schedule)
        self.assertEqual(firing.status, ScheduleFiring.Status.EXECUTED)
        self.assertEqual(firing.receipt_id, outcome["receipt_id"])
        self.assertEqual(str(firing.tenant_id), self.tenant)

        receipt = Receipt.objects.get(id=outcome["receipt_id"])
        self.assertEqual(receipt.action, "schedule.fired")
        self.assertEqual(receipt.resource_type, "ScrapeSchedule")
        self.assertEqual(receipt.resource_id, str(schedule.id))
        self.assertEqual(receipt.outcome, Receipt.Outcome.SUCCESS)
        self.assertEqual(receipt.details["kestra_state"], "SUCCESS")
        self.assertEqual(receipt.details["flow_id"], flow_id)
        self.assertEqual(receipt.details["namespace"], namespace)
        self.assertEqual(receipt.details["kestra_execution_id"], outcome["kestra_execution_id"])
        # The trigger slot is the cron minute (no microseconds).
        self.assertEqual(firing.due_at.microsecond, 0)

        # Polling again is a duplicate: no second receipt, same ledger row.
        again = poll_schedule_executions(schedule, self.client)
        self.assertEqual(len(again), 1)
        self.assertEqual(again[0]["action"], "duplicate")
        self.assertEqual(again[0]["receipt_id"], outcome["receipt_id"])
        self.assertEqual(ScheduleFiring.objects.filter(schedule=schedule).count(), 1)
        self.assertEqual(
            Receipt.objects.filter(
                resource_type="ScrapeSchedule", resource_id=str(schedule.id)
            ).count(),
            1,
        )

    # ── fail-loud payload checks (pure, no engine write) ─────────────────

    def test_non_schedule_execution_is_ignored(self) -> None:
        schedule = self._schedule()
        namespace = namespace_for_tenant(self.tenant)
        outcome = ingest_execution(
            schedule,
            {
                "id": "exec-1",
                "namespace": namespace,
                "flowId": scrape_flow_id(schedule),
                "state": {"current": "SUCCESS"},
            },
        )
        self.assertEqual(
            outcome,
            {
                "action": "ignored",
                "reason": "not_a_schedule_execution",
                "kestra_execution_id": "exec-1",
            },
        )

    def test_foreign_flow_execution_is_refused(self) -> None:
        schedule = self._schedule()
        with self.assertRaises(ExecutionPayloadError):
            ingest_execution(
                schedule,
                {
                    "id": "exec-2",
                    "namespace": "voyant.someone-else",
                    "flowId": "scrape-schedule-other",
                    "state": {"current": "SUCCESS"},
                    "trigger": {
                        "type": "io.kestra.plugin.core.trigger.Schedule",
                        "variables": {"date": "2026-12-26T14:08:00.000000Z"},
                    },
                },
            )

    def test_pending_execution_claims_slot_without_receipt(self) -> None:
        schedule = self._schedule()
        namespace = namespace_for_tenant(self.tenant)
        outcome = ingest_execution(
            schedule,
            {
                "id": "exec-3",
                "namespace": namespace,
                "flowId": scrape_flow_id(schedule),
                "state": {"current": "RUNNING"},
                "trigger": {
                    "type": "io.kestra.plugin.core.trigger.Schedule",
                    "variables": {"date": "2026-12-26T14:08:00.000000Z"},
                },
            },
        )
        self.assertEqual(outcome["action"], "pending")
        firing = ScheduleFiring.objects.get(schedule=schedule)
        self.assertEqual(firing.status, ScheduleFiring.Status.PENDING)
        self.assertEqual(firing.receipt_id, "")
        self.assertEqual(Receipt.objects.filter(resource_id=str(schedule.id)).count(), 0)

    def test_sync_is_still_the_disabled_artifact(self) -> None:
        schedule = self._schedule()
        result = sync_scrape_schedule(schedule, self.client, callback_base_url=CALLBACK)
        self._flows.append((result["namespace"], result["flow_id"]))
        self.assertIs(result["trigger_disabled"], True)
        self.assertEqual(result["namespace"], namespace_for_tenant(self.tenant))
        # Sanity: the schedule's own cron is parseable by the shared parser.
        CronExpression.parse(schedule.cron_expr, schedule.timezone)
