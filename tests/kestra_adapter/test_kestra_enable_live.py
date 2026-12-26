"""Kestra adapter enable tests on the live stack (PKG-Kestra-adapter, slice 4).

The approval grant is the only thing that flips a trigger. These tests use
the REAL Kestra v2.1.2 engine and the REAL approvals queue (no mocks, no
skips). A missing env var or unreachable engine fails the test.
"""

from __future__ import annotations

import os
import unittest
import uuid

import pytest
import yaml

from apps.approvals.models import ApprovalRequest
from apps.approvals.services import ApprovalService
from apps.governance.models_receipts import Receipt
from apps.kestra_adapter import (
    KestraClient,
    TriggerEnableError,
    enable_trigger_from_grant,
    sync_scrape_schedule,
    trigger_enabled,
)
from apps.kestra_adapter.flows import SCHEDULE_TRIGGER_ID
from apps.scraper.models import ScrapeJob, ScrapeSchedule
from apps.scraper.scheduler.service import (
    SYSTEM_ACTOR,
    apply_enable,
    is_enable_granted,
    request_enable,
)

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


class KestraEnableLiveTests(unittest.TestCase):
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

    def _sync(self, schedule: ScrapeSchedule) -> dict:
        result = sync_scrape_schedule(schedule, self.client, callback_base_url=CALLBACK)
        self._flows.append((result["namespace"], result["flow_id"]))
        return result

    def _grant_enable(self, schedule: ScrapeSchedule) -> ApprovalRequest:
        request = request_enable(self.tenant, str(schedule.id), "agent:test-bot")
        grant = ApprovalService.approve(
            tenant_id=self.tenant,
            request_id=str(request.id),
            approver_id="human:alice",
            actor_lane=Receipt.Lane.USER,
        )
        apply_enable(self.tenant, str(schedule.id))
        schedule.refresh_from_db()
        self.assertTrue(schedule.enabled)
        self.assertTrue(is_enable_granted(schedule))
        return grant

    # ── fail-closed gate ─────────────────────────────────────────────────

    def test_enable_without_grant_is_refused_with_denial_receipt(self) -> None:
        schedule = self._schedule()
        synced = self._sync(schedule)

        with self.assertRaises(TriggerEnableError) as ctx:
            enable_trigger_from_grant(schedule, self.client, callback_base_url=CALLBACK)
        self.assertEqual(ctx.exception.code, "enable_not_granted")
        self.assertTrue(ctx.exception.denial_receipt_id)

        receipt = Receipt.objects.get(id=ctx.exception.denial_receipt_id)
        self.assertEqual(receipt.action, "schedule.trigger_enable_denied")
        self.assertEqual(receipt.kind, Receipt.Kind.DENIAL)
        self.assertIs(trigger_enabled(self.client, synced["namespace"], synced["flow_id"]), False)

    def test_enable_with_grant_creates_unsynced_flow_then_enables(self) -> None:
        schedule = self._schedule()
        self._grant_enable(schedule)

        result = enable_trigger_from_grant(schedule, self.client, callback_base_url=CALLBACK)
        self._flows.append((result["namespace"], result["flow_id"]))
        self.assertIs(result["trigger_enabled"], True)
        self.assertIs(trigger_enabled(self.client, result["namespace"], result["flow_id"]), True)

    # ── grant flips the trigger for real ─────────────────────────────────

    def test_approved_grant_flips_trigger_and_writes_receipt(self) -> None:
        schedule = self._schedule()
        synced = self._sync(schedule)
        namespace, flow_id = synced["namespace"], synced["flow_id"]
        self.assertIs(trigger_enabled(self.client, namespace, flow_id), False)

        grant = self._grant_enable(schedule)
        result = enable_trigger_from_grant(schedule, self.client, callback_base_url=CALLBACK)

        self.assertIs(result["trigger_enabled"], True)
        self.assertEqual(result["namespace"], namespace)
        self.assertEqual(result["flow_id"], flow_id)
        self.assertEqual(result["trigger_id"], SCHEDULE_TRIGGER_ID)
        self.assertGreater(result["revision"], synced["revision"])
        self.assertIs(trigger_enabled(self.client, namespace, flow_id), True)

        flow = self.client.get_flow(namespace, flow_id)
        self.assertIs(flow["disabled"], False)
        source = yaml.safe_load(self.client.get_flow_source(namespace, flow_id))
        self.assertIs(source["disabled"], False)
        self.assertIs(source["triggers"][0]["disabled"], False)

        receipt = Receipt.objects.get(id=result["receipt_id"])
        self.assertEqual(receipt.action, "schedule.trigger_enabled")
        self.assertEqual(receipt.resource_id, str(schedule.id))
        self.assertEqual(receipt.actor, SYSTEM_ACTOR)
        self.assertEqual(receipt.details["approval_request_id"], str(grant.id))
        self.assertEqual(receipt.details["flow_id"], flow_id)
        self.assertEqual(receipt.details["namespace"], namespace)

    def test_sync_after_enable_disables_the_trigger_again(self) -> None:
        schedule = self._schedule()
        synced = self._sync(schedule)
        self._grant_enable(schedule)
        enable_trigger_from_grant(schedule, self.client, callback_base_url=CALLBACK)
        self.assertIs(trigger_enabled(self.client, synced["namespace"], synced["flow_id"]), True)

        again = self._sync(schedule)
        self.assertIs(again["trigger_disabled"], True)
        self.assertIs(trigger_enabled(self.client, synced["namespace"], synced["flow_id"]), False)
