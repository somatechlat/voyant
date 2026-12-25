"""Kestra adapter tests on the live stack (PKG-Kestra-adapter, slice 1).

These tests talk to the real Kestra v2.1.2 engine (``KESTRA_URL``,
``KESTRA_USER``, ``KESTRA_PASSWORD``). A missing env var or an unreachable
engine FAILS the test — there is no skip and no mock of the engine.
"""

from __future__ import annotations

import os
import unittest
import uuid
from types import SimpleNamespace

import pytest
import yaml

from apps.kestra_adapter import (
    FlowCompileError,
    KestraAPIError,
    KestraClient,
    KestraConfigError,
    KestraUnavailable,
    flow_yaml,
    namespace_for_tenant,
    scrape_flow_id,
    scrape_schedule_flow,
    sync_scrape_schedule,
)
from apps.kestra_adapter.flows import CALLBACK_TOKEN_SECRET, SCHEDULE_TRIGGER_ID
from apps.scraper.models import ScrapeJob, ScrapeSchedule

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


def _fake_schedule(
    *,
    schedule_id: str = "11111111-1111-1111-1111-111111111111",
    tenant: str = "t-abc123",
    urls: list[str] | None = None,
    cron: str = "0 8 * * *",
    tz_name: str = "UTC",
) -> SimpleNamespace:
    task = SimpleNamespace(
        job_id="22222222-2222-2222-2222-222222222222",
        urls=["https://example.com/page"] if urls is None else urls,
        selectors={"title": "h1"},
        options={"engine": "httpx", "timeout": 30},
    )
    return SimpleNamespace(
        id=schedule_id,
        tenant_id=tenant,
        task=task,
        cron_expr=cron,
        timezone=tz_name,
    )


class FlowCompileTests(unittest.TestCase):
    def test_namespace_encoding_is_injective(self) -> None:
        a = namespace_for_tenant("t-ab")
        b = namespace_for_tenant("t_ab")
        c = namespace_for_tenant("t-ab")
        self.assertNotEqual(a, b)
        self.assertEqual(a, c)
        self.assertTrue(a.startswith("voyant."))
        self.assertRegex(a, r"^voyant\.[a-z0-9_.]+$")

    def test_empty_tenant_is_refused(self) -> None:
        with self.assertRaises(FlowCompileError):
            namespace_for_tenant("")
        with self.assertRaises(FlowCompileError):
            namespace_for_tenant("   ")

    def test_compile_marks_flow_and_trigger_disabled(self) -> None:
        schedule = _fake_schedule()
        flow = scrape_schedule_flow(schedule, callback_base_url=CALLBACK)

        self.assertEqual(flow["id"], scrape_flow_id(schedule))
        self.assertEqual(flow["namespace"], namespace_for_tenant("t-abc123"))
        self.assertIs(flow["disabled"], True)
        self.assertEqual(len(flow["triggers"]), 1)
        trigger = flow["triggers"][0]
        self.assertEqual(trigger["id"], SCHEDULE_TRIGGER_ID)
        self.assertEqual(trigger["type"], "io.kestra.plugin.core.trigger.Schedule")
        self.assertEqual(trigger["cron"], "0 8 * * *")
        self.assertEqual(trigger["timezone"], "UTC")
        self.assertIs(trigger["disabled"], True)

        task = flow["tasks"][0]
        self.assertEqual(task["type"], "io.kestra.plugin.core.http.Request")
        self.assertEqual(task["uri"], f"{CALLBACK}/v1/scrape/start")
        self.assertEqual(task["method"], "POST")
        self.assertEqual(task["headers"]["X-Tenant-ID"], "t-abc123")
        auth = task["headers"]["Authorization"]
        self.assertIn(f"secret('{CALLBACK_TOKEN_SECRET}')", auth)
        self.assertIsInstance(yaml.safe_load(task["body"]), dict)
        self.assertEqual(
            yaml.safe_load(task["body"]),
            {
                "options": {"engine": "httpx", "timeout": 30},
                "selectors": {"title": "h1"},
                "urls": ["https://example.com/page"],
            },
        )

    def test_yaml_round_trip_keeps_disabled_law(self) -> None:
        flow = scrape_schedule_flow(_fake_schedule(), callback_base_url=CALLBACK)
        parsed = yaml.safe_load(flow_yaml(flow))
        self.assertEqual(parsed, flow)
        self.assertIs(parsed["disabled"], True)
        self.assertIs(parsed["triggers"][0]["disabled"], True)

    def test_invalid_cron_is_refused_before_any_engine_call(self) -> None:
        with self.assertRaises(FlowCompileError):
            scrape_schedule_flow(_fake_schedule(cron="not a cron"), callback_base_url=CALLBACK)

    def test_unknown_timezone_is_refused(self) -> None:
        with self.assertRaises(FlowCompileError):
            scrape_schedule_flow(_fake_schedule(tz_name="Mars/Olympus"), callback_base_url=CALLBACK)

    def test_job_without_urls_is_refused(self) -> None:
        with self.assertRaises(FlowCompileError):
            scrape_schedule_flow(_fake_schedule(urls=[]), callback_base_url=CALLBACK)

    def test_empty_callback_url_is_refused(self) -> None:
        with self.assertRaises(FlowCompileError):
            scrape_schedule_flow(_fake_schedule(), callback_base_url="  ")


class ClientConfigTests(unittest.TestCase):
    def test_missing_url_is_refused(self) -> None:
        with self.assertRaises(KestraConfigError):
            KestraClient(base_url=" ", username="kestra@voyant.local", password="x")

    def test_missing_credentials_are_refused(self) -> None:
        with self.assertRaises(KestraConfigError):
            KestraClient(base_url="http://k:8080", username="", password="x")
        with self.assertRaises(KestraConfigError):
            KestraClient(base_url="http://k:8080", username="u@x.y", password="")

    def test_empty_tenant_is_refused(self) -> None:
        with self.assertRaises(KestraConfigError):
            KestraClient(
                base_url="http://k:8080",
                username="u@x.y",
                password="x",
                tenant=" ",
            )

    def test_unreachable_engine_fails_loud(self) -> None:
        client = KestraClient(
            base_url="http://127.0.0.1:9",
            username="u@x.y",
            password="x",
            timeout=1.0,
        )
        with self.assertRaises(KestraUnavailable):
            client.health()


class KestraLiveTests(unittest.TestCase):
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

    def _schedule(
        self,
        *,
        cron: str = "0 8 * * *",
        tz_name: str = "UTC",
        urls: list[str] | None = None,
    ) -> ScrapeSchedule:
        job = ScrapeJob.objects.create(
            tenant_id=self.tenant,
            urls=["https://example.com/page"] if urls is None else urls,
            selectors={"title": "h1"},
            options={"engine": "httpx"},
        )
        return ScrapeSchedule.objects.create(
            task=job,
            tenant_id=self.tenant,
            cron_expr=cron,
            timezone=tz_name,
        )

    def _sync(self, schedule: ScrapeSchedule) -> dict:
        result = sync_scrape_schedule(schedule, self.client, callback_base_url=CALLBACK)
        self._flows.append((result["namespace"], result["flow_id"]))
        return result

    def _trigger_state(self, namespace: str, flow_id: str) -> dict:
        rows = self.client.search_triggers(namespace, flow_id=flow_id)
        matches = [
            r for r in rows if (r.get("state") or {}).get("triggerId") == SCHEDULE_TRIGGER_ID
        ]
        self.assertEqual(len(matches), 1)
        return matches[0]["state"]

    # ── engine reachable + honest absence ────────────────────────────────

    def test_health_reaches_live_engine(self) -> None:
        self.assertIs(self.client.health(), True)

    def test_missing_flow_is_none_and_direct_get_raises_404(self) -> None:
        namespace = namespace_for_tenant(self.tenant)
        flow_id = f"scrape-schedule-{uuid.uuid4().hex}"
        self.assertIsNone(self.client.find_flow(namespace, flow_id))
        with self.assertRaises(KestraAPIError) as ctx:
            self.client.get_flow(namespace, flow_id)
        self.assertEqual(ctx.exception.status_code, 404)

    # ── sync: create, read back, update, delete ──────────────────────────

    def test_sync_creates_disabled_flow_and_reads_it_back(self) -> None:
        schedule = self._schedule()
        result = self._sync(schedule)

        self.assertEqual(result["action"], "created")
        self.assertIs(result["trigger_disabled"], True)
        self.assertEqual(result["namespace"], namespace_for_tenant(self.tenant))
        self.assertEqual(result["flow_id"], scrape_flow_id(schedule))

        flow = self.client.get_flow(result["namespace"], result["flow_id"])
        self.assertIs(flow["disabled"], True)
        self.assertEqual(flow["id"], result["flow_id"])
        self.assertEqual(flow["namespace"], result["namespace"])

        source = self.client.get_flow_source(result["namespace"], result["flow_id"])
        parsed = yaml.safe_load(source)
        self.assertIs(parsed["disabled"], True)
        self.assertIs(parsed["triggers"][0]["disabled"], True)
        self.assertEqual(parsed["triggers"][0]["cron"], "0 8 * * *")
        self.assertNotIn(
            os.environ.get("KESTRA_PASSWORD", ""),
            source,
            "the Kestra credential must never appear in a compiled flow",
        )

        state = self._trigger_state(result["namespace"], result["flow_id"])
        self.assertIs(state["sourceDisabled"], True)

    def test_second_sync_updates_the_same_flow(self) -> None:
        schedule = self._schedule()
        first = self._sync(schedule)
        self.assertEqual(first["action"], "created")
        # Identical content: the engine keeps the same revision (no-op update).
        same = self._sync(schedule)
        self.assertEqual(same["action"], "updated")
        self.assertEqual(same["revision"], first["revision"])
        self.assertIs(same["trigger_disabled"], True)

        # Changed content: the engine stores a new revision and the read-back
        # cron is the new one while the flow stays disabled.
        schedule.cron_expr = "30 6 * * *"
        schedule.save(update_fields=["cron_expr", "updated_at"])
        changed = self._sync(schedule)
        self.assertEqual(changed["action"], "updated")
        self.assertGreater(changed["revision"], first["revision"])
        source = self.client.get_flow_source(changed["namespace"], changed["flow_id"])
        parsed = yaml.safe_load(source)
        self.assertEqual(parsed["triggers"][0]["cron"], "30 6 * * *")
        self.assertIs(parsed["disabled"], True)
        self.assertIs(parsed["triggers"][0]["disabled"], True)

    def test_sync_re_disables_an_out_of_band_enable(self) -> None:
        schedule = self._schedule()
        result = self._sync(schedule)
        namespace, flow_id = result["namespace"], result["flow_id"]

        # Simulate an out-of-band edit that removes the disabled flags and
        # enables the trigger: the engine would fire it unattended.
        flow = self.client.get_flow(namespace, flow_id)
        self.assertIs(flow["disabled"], True)
        compiled = scrape_schedule_flow(schedule, callback_base_url=CALLBACK)
        compiled["disabled"] = False
        compiled["triggers"][0]["disabled"] = False
        self.client.update_flow(namespace, flow_id, flow_yaml(compiled))
        self.client.set_trigger_disabled(namespace, flow_id, SCHEDULE_TRIGGER_ID, disabled=False)
        state = self._trigger_state(namespace, flow_id)
        self.assertIs(state["disabled"], False)
        self.assertIs(state["sourceDisabled"], False)

        # Sync must land the flow disabled again and report it.
        again = self._sync(schedule)
        self.assertIs(again["trigger_disabled"], True)
        state = self._trigger_state(namespace, flow_id)
        self.assertTrue(state["disabled"] or state["sourceDisabled"])
        self.assertIs(self.client.get_flow(namespace, flow_id)["disabled"], True)

    def test_synced_flow_has_no_executions(self) -> None:
        result = self._sync(self._schedule())
        executions = self.client.list_executions(result["namespace"], result["flow_id"])
        self.assertEqual(executions, [])

    def test_delete_flow_removes_it_from_the_engine(self) -> None:
        result = self._sync(self._schedule())
        self.client.delete_flow(result["namespace"], result["flow_id"])
        self.assertIsNone(self.client.find_flow(result["namespace"], result["flow_id"]))

    def test_two_tenants_get_isolated_namespaces(self) -> None:
        first = self._sync(self._schedule())
        other_tenant = f"t-{uuid.uuid4().hex[:12]}"
        old_tenant = self.tenant
        self.tenant = other_tenant
        second = self._sync(self._schedule())
        self.tenant = old_tenant
        self.assertNotEqual(first["namespace"], second["namespace"])
        self.assertEqual(self.client.list_executions(first["namespace"], first["flow_id"]), [])
        self.assertIsNone(self.client.find_flow(first["namespace"], second["flow_id"]))

    def test_invalid_flow_yaml_is_refused_by_the_engine(self) -> None:
        with self.assertRaises(KestraAPIError) as ctx:
            self.client.create_flow(
                "id: broken-flow\nnamespace: voyant.broken\n"
                "tasks:\n  - id: t\n    type: does.not.Exist\n"
            )
        self.assertGreaterEqual(ctx.exception.status_code, 400)
        self.assertLess(ctx.exception.status_code, 500)
