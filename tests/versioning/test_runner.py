"""DuckDB runner tests (isolated sqlite): e2e, kill/resume, retries, backfill."""

from __future__ import annotations

import os

from apps.versioning import runner as runner_api
from apps.versioning.errors import (
    InvalidVersioningRequest,
    RefNotFound,
    RunFailedError,
    RunInterrupted,
    RunNotFound,
    RunStateError,
    UndeclaredIOError,
)
from apps.versioning.models import DatasetSnapshot, PipelineRun
from apps.versioning.specs import SpecRegistry
from tests.versioning.db_support import (
    ORDER_BREAKDOWN_SPEC,
    ORDER_TOTALS_SPEC,
    VersioningTestCase,
)

FAILING_SPEC = {
    "name": "always_fails_pipeline",
    "version": "1.0.0",
    "transform": "tests.versioning.test_runner:always_fail",
    "inputs": [{"dataset": "orders", "ref": "main"}],
    "outputs": [{"dataset": "order_totals_fail"}],
    "retries": 2,
}

FLAKY_SPEC = {
    "name": "flaky_pipeline",
    "version": "1.0.0",
    "transform": "tests.versioning.test_runner:flaky_transform",
    "inputs": [{"dataset": "orders", "ref": "main"}],
    "outputs": [{"dataset": "order_totals_flaky"}],
    "retries": 1,
}

UNDECLARED_SPEC = {
    "name": "undeclared_pipeline",
    "version": "1.0.0",
    "transform": "tests.versioning.test_runner:undeclared_transform",
    "inputs": [{"dataset": "orders", "ref": "main"}],
    "outputs": [{"dataset": "order_totals_u"}],
}

FLAKY_STATE = {"calls": 0}


def always_fail(conn):
    raise RuntimeError("boom")


def flaky_transform(conn):
    FLAKY_STATE["calls"] += 1
    if FLAKY_STATE["calls"] < 2:
        raise RuntimeError("transient")
    return {
        "order_totals_flaky": ("SELECT region, SUM(amount) AS total FROM orders GROUP BY region")
    }


def undeclared_transform(conn):
    return {"order_totals_u": "SELECT 1 AS one", "sneaky": "SELECT 2 AS two"}


class RunnerTestCase(VersioningTestCase):
    """Common wiring: seeded input, registry and an output branch."""

    def setUp(self) -> None:
        super().setUp()
        self.dataset, self.seed = self.seed_branch("orders")
        self.registry = SpecRegistry()

    def seed_output_branch(self, name: str) -> None:
        self.seed_branch(name, unborn=True)

    def output_hash(self, run: PipelineRun, dataset: str) -> str:
        for entry in run.output_snapshots:
            if entry["dataset"] == dataset:
                return entry["snapshot_hash"]
        raise AssertionError(f"no output binding for {dataset!r} in {run.output_snapshots!r}")


class EndToEndTests(RunnerTestCase):
    def test_run_binds_declared_io_and_writes_snapshots(self) -> None:
        self.seed_output_branch("order_totals")
        spec = self.registry.register(self.make_spec(ORDER_TOTALS_SPEC))
        run = runner_api.create_run(
            tenant_id=self.tenant, spec=spec, created_by="tester", store=self.store
        )
        self.assertEqual(
            run.input_snapshots,
            [{"dataset": "orders", "snapshot_hash": self.seed.content_hash}],
        )
        runner_api.execute_run(run, store=self.store, registry=self.registry)
        run.refresh_from_db()
        self.assertEqual(run.status, "succeeded")
        self.assertEqual([e["dataset"] for e in run.output_snapshots], ["order_totals"])
        out_hash = self.output_hash(run, "order_totals")
        columns, rows = self.store.read(out_hash)
        self.assertEqual(columns, ("region", "total"))
        self.assertEqual(sorted(rows), [("north", 30), ("south", 50)])
        self.assertEqual(run.spec_hash, spec.spec_hash)
        self.assertEqual(run.git_sha, "")
        self.assertEqual(len(run.attempts), 1)
        self.assertEqual(run.attempts[0]["status"], "succeeded")
        self.assertEqual(run.checkpoint["phase"], "outputs-saved")
        self.assertEqual(run.checkpoint["saved_outputs"], ["order_totals"])
        self.assertIsNotNone(run.started_at)
        self.assertIsNotNone(run.finished_at)

    def test_output_branch_moves_to_new_snapshot(self) -> None:
        self.seed_output_branch("order_totals")
        spec = self.registry.register(self.make_spec(ORDER_TOTALS_SPEC))
        run = runner_api.create_run(
            tenant_id=self.tenant, spec=spec, created_by="tester", store=self.store
        )
        runner_api.execute_run(run, store=self.store, registry=self.registry)
        run.refresh_from_db()
        head = runner_api.resolve_ref(self.tenant, "order_totals", "main")
        self.assertEqual(head.content_hash, self.output_hash(run, "order_totals"))

    def test_git_sha_recorded_from_env_or_never_faked(self) -> None:
        self.seed_output_branch("order_totals")
        spec = self.registry.register(self.make_spec(ORDER_TOTALS_SPEC))
        sha = "0123456789abcdef0123456789abcdef01234567"
        os.environ["GIT_SHA"] = sha
        try:
            run = runner_api.create_run(
                tenant_id=self.tenant, spec=spec, created_by="tester", store=self.store
            )
            self.assertEqual(run.git_sha, sha)
        finally:
            os.environ.pop("GIT_SHA", None)
        os.environ["GIT_SHA"] = "v1.2.3-not-a-sha"
        try:
            with self.assertRaises(InvalidVersioningRequest):
                runner_api.create_run(
                    tenant_id=self.tenant,
                    spec=spec,
                    created_by="tester",
                    store=self.store,
                )
        finally:
            os.environ.pop("GIT_SHA", None)

    def test_input_ref_overrides_bind_alternate_snapshots(self) -> None:
        alt_rows = [["west", 7]]
        alt = self.seed_snapshot(self.dataset, alt_rows, ref_name="alt")
        from apps.versioning import refs as refs_api

        refs_api.create_branch(
            tenant_id=self.tenant,
            dataset_name="orders",
            name="alt",
            created_by="tester",
            initial_snapshot=alt,
        )
        self.seed_output_branch("order_totals")
        spec = self.registry.register(self.make_spec(ORDER_TOTALS_SPEC))
        run = runner_api.create_run(
            tenant_id=self.tenant,
            spec=spec,
            created_by="tester",
            store=self.store,
            input_refs={"orders": "alt"},
        )
        self.assertEqual(
            run.input_snapshots,
            [{"dataset": "orders", "snapshot_hash": alt.content_hash}],
        )
        runner_api.execute_run(run, store=self.store, registry=self.registry)
        run.refresh_from_db()
        _, rows = self.store.read(self.output_hash(run, "order_totals"))
        self.assertEqual(rows, [("west", 7)])

    def test_missing_output_branch_fails_closed(self) -> None:
        spec = self.registry.register(self.make_spec(ORDER_TOTALS_SPEC))
        self.seed_dataset("order_totals")  # registered, but no branch ref
        with self.assertRaises(RefNotFound):
            runner_api.create_run(
                tenant_id=self.tenant, spec=spec, created_by="tester", store=self.store
            )

    def test_undeclared_input_refs_rejected(self) -> None:
        self.seed_output_branch("order_totals")
        spec = self.registry.register(self.make_spec(ORDER_TOTALS_SPEC))
        with self.assertRaises(UndeclaredIOError):
            runner_api.create_run(
                tenant_id=self.tenant,
                spec=spec,
                created_by="tester",
                store=self.store,
                input_refs={"ghost": "main"},
            )


class KillResumeTests(RunnerTestCase):
    def test_kill_mid_outputs_then_resume_is_byte_identical(self) -> None:
        self.seed_output_branch("region_totals")
        self.seed_output_branch("grand_total")
        spec = self.registry.register(self.make_spec(ORDER_BREAKDOWN_SPEC))

        def kill_at_grand_total(phase: str, run: PipelineRun) -> None:
            if phase == "output-saving:grand_total":
                raise RunInterrupted("simulated SIGKILL")

        run = runner_api.create_run(
            tenant_id=self.tenant, spec=spec, created_by="tester", store=self.store
        )
        with self.assertRaises(RunInterrupted):
            runner_api.execute_run(
                run,
                store=self.store,
                registry=self.registry,
                on_phase=kill_at_grand_total,
            )
        run.refresh_from_db()
        self.assertEqual(run.status, "killed")
        self.assertIn("simulated SIGKILL", run.error)
        self.assertEqual([e["dataset"] for e in run.output_snapshots], ["region_totals"])
        self.assertEqual(run.checkpoint["saved_outputs"], ["region_totals"])
        self.assertEqual(run.attempts[0]["status"], "killed")
        # No partial commit: grand_total was not written before the kill.
        self.assertFalse(
            DatasetSnapshot.objects.for_tenant(self.tenant)
            .filter(dataset__name="grand_total")
            .exists()
        )

        resumed = runner_api.resume_run(
            tenant_id=self.tenant,
            run_id=run.run_id,
            store=self.store,
            registry=self.registry,
        )
        self.assertEqual(resumed.status, "succeeded")
        self.assertEqual(len(resumed.attempts), 2)
        self.assertEqual(resumed.attempts[1]["status"], "succeeded")

        # Clean reference run of the same spec on the same input content.
        reference = runner_api.create_run(
            tenant_id=self.tenant, spec=spec, created_by="tester", store=self.store
        )
        runner_api.execute_run(reference, store=self.store, registry=self.registry)
        reference.refresh_from_db()
        self.assertEqual(
            {e["dataset"]: e["snapshot_hash"] for e in reference.output_snapshots},
            {e["dataset"]: e["snapshot_hash"] for e in resumed.output_snapshots},
        )

    def test_kill_before_any_output_commit(self) -> None:
        self.seed_output_branch("order_totals")
        spec = self.registry.register(self.make_spec(ORDER_TOTALS_SPEC))

        def kill_before_output(phase: str, run: PipelineRun) -> None:
            if phase.startswith("output-saving:"):
                raise RunInterrupted("dead")

        run = runner_api.create_run(
            tenant_id=self.tenant, spec=spec, created_by="tester", store=self.store
        )
        with self.assertRaises(RunInterrupted):
            runner_api.execute_run(
                run,
                store=self.store,
                registry=self.registry,
                on_phase=kill_before_output,
            )
        run.refresh_from_db()
        self.assertEqual(run.output_snapshots, [])
        self.assertEqual(run.checkpoint["saved_outputs"], [])
        resumed = runner_api.resume_run(
            tenant_id=self.tenant,
            run_id=run.run_id,
            store=self.store,
            registry=self.registry,
        )
        self.assertEqual(resumed.status, "succeeded")
        self.assertEqual(len(resumed.output_snapshots), 1)

    def test_resume_requires_killed_run(self) -> None:
        self.seed_output_branch("order_totals")
        spec = self.registry.register(self.make_spec(ORDER_TOTALS_SPEC))
        run = runner_api.create_run(
            tenant_id=self.tenant, spec=spec, created_by="tester", store=self.store
        )
        with self.assertRaises(RunStateError):
            runner_api.resume_run(
                tenant_id=self.tenant,
                run_id=run.run_id,
                store=self.store,
                registry=self.registry,
            )

    def test_resume_unknown_run_raises(self) -> None:
        with self.assertRaises(RunNotFound):
            runner_api.resume_run(
                tenant_id=self.tenant,
                run_id="00000000-0000-0000-0000-000000000000",
                store=self.store,
                registry=self.registry,
            )


class RetryTests(RunnerTestCase):
    def test_retries_are_bounded_recorded_and_failures_surface(self) -> None:
        self.seed_output_branch("order_totals_fail")
        spec = self.registry.register(self.make_spec(FAILING_SPEC))
        run = runner_api.create_run(
            tenant_id=self.tenant, spec=spec, created_by="tester", store=self.store
        )
        with self.assertRaises(RunFailedError) as ctx:
            runner_api.execute_run(run, store=self.store, registry=self.registry)
        self.assertEqual(ctx.exception.run_id, str(run.run_id))
        run.refresh_from_db()
        self.assertEqual(run.status, "failed")
        self.assertEqual(len(run.attempts), 3)  # retries=2 -> 1 + 2
        self.assertEqual([a["status"] for a in run.attempts], ["failed"] * 3)
        for attempt in run.attempts:
            self.assertIn("boom", attempt["error"])
        self.assertIn("boom", run.error)
        self.assertIsNotNone(run.finished_at)

    def test_flaky_transform_succeeds_on_retry(self) -> None:
        self.seed_output_branch("order_totals_flaky")
        spec = self.registry.register(self.make_spec(FLAKY_SPEC))
        FLAKY_STATE["calls"] = 0
        run = runner_api.create_run(
            tenant_id=self.tenant, spec=spec, created_by="tester", store=self.store
        )
        runner_api.execute_run(run, store=self.store, registry=self.registry)
        run.refresh_from_db()
        self.assertEqual(run.status, "succeeded")
        self.assertEqual([a["status"] for a in run.attempts], ["failed", "succeeded"])

    def test_undeclared_output_fails_the_run(self) -> None:
        self.seed_output_branch("order_totals_u")
        spec = self.registry.register(self.make_spec(UNDECLARED_SPEC))
        run = runner_api.create_run(
            tenant_id=self.tenant, spec=spec, created_by="tester", store=self.store
        )
        with self.assertRaises(RunFailedError) as ctx:
            runner_api.execute_run(run, store=self.store, registry=self.registry)
        self.assertIsInstance(ctx.exception.__cause__, UndeclaredIOError)
        run.refresh_from_db()
        self.assertIn("undeclared", run.error)
        self.assertEqual(run.status, "failed")

    def test_spec_drift_is_rejected(self) -> None:
        self.seed_output_branch("order_totals")
        spec = self.registry.register(self.make_spec(ORDER_TOTALS_SPEC))
        run = runner_api.create_run(
            tenant_id=self.tenant, spec=spec, created_by="tester", store=self.store
        )
        drifted = self.make_spec({**ORDER_TOTALS_SPEC, "version": "2.0.0"})
        self.registry.register(drifted, replace=True)
        with self.assertRaises(RunStateError):
            runner_api.execute_run(run, store=self.store, registry=self.registry)


class BackfillTests(RunnerTestCase):
    def _parent_run(self) -> PipelineRun:
        self.seed_output_branch("order_totals")
        spec = self.registry.register(self.make_spec(ORDER_TOTALS_SPEC))
        run = runner_api.create_run(
            tenant_id=self.tenant, spec=spec, created_by="tester", store=self.store
        )
        return run

    def test_backfill_children_from_ref_list(self) -> None:
        parent = self._parent_run()
        spec = self.registry.get(ORDER_TOTALS_SPEC["name"])
        alt_rows = [["west", 7]]
        alt = self.seed_snapshot(self.dataset, alt_rows, ref_name="alt")
        from apps.versioning import refs as refs_api

        refs_api.create_branch(
            tenant_id=self.tenant,
            dataset_name="orders",
            name="alt",
            created_by="tester",
            initial_snapshot=alt,
        )
        children = runner_api.create_backfill_runs(
            tenant_id=self.tenant,
            spec=spec,
            backfill_of=parent,
            created_by="tester",
            store=self.store,
            ref_maps=[{"orders": "main"}, {"orders": "alt"}],
        )
        self.assertEqual(len(children), 2)
        self.assertEqual(
            [c.input_snapshots[0]["snapshot_hash"] for c in children],
            [self.seed.content_hash, alt.content_hash],
        )
        for child in children:
            self.assertEqual(child.status, "pending")
            self.assertEqual(child.backfill_of.pk, parent.pk)
        runner_api.execute_run(children[0], store=self.store, registry=self.registry)
        children[0].refresh_from_db()
        self.assertEqual(children[0].status, "succeeded")

    def test_backfill_children_from_date_range(self) -> None:
        parent = self._parent_run()
        spec = self.registry.get(ORDER_TOTALS_SPEC["name"])
        from apps.versioning import refs as refs_api

        day_hashes = {}
        for day in ("2026-01-01", "2026-01-02", "2026-01-03"):
            rows = [[f"r-{day}", 1]]
            snapshot = self.seed_snapshot(self.dataset, rows, ref_name=f"d{day}")
            refs_api.create_branch(
                tenant_id=self.tenant,
                dataset_name="orders",
                name=f"d{day}",
                created_by="tester",
                initial_snapshot=snapshot,
            )
            day_hashes[day] = snapshot.content_hash
        children = runner_api.create_backfill_runs(
            tenant_id=self.tenant,
            spec=spec,
            backfill_of=parent,
            created_by="tester",
            store=self.store,
            date_range=("2026-01-01", "2026-01-03"),
            ref_template="d{date}",
        )
        self.assertEqual(len(children), 3)
        self.assertEqual(
            [c.input_snapshots[0]["snapshot_hash"] for c in children],
            [day_hashes[d] for d in ("2026-01-01", "2026-01-02", "2026-01-03")],
        )

    def test_backfill_argument_validation(self) -> None:
        parent = self._parent_run()
        spec = self.registry.get(ORDER_TOTALS_SPEC["name"])
        with self.assertRaises(InvalidVersioningRequest):
            runner_api.create_backfill_runs(
                tenant_id=self.tenant,
                spec=spec,
                backfill_of=parent,
                created_by="tester",
                store=self.store,
            )
        with self.assertRaises(InvalidVersioningRequest):
            runner_api.create_backfill_runs(
                tenant_id=self.tenant,
                spec=spec,
                backfill_of=parent,
                created_by="tester",
                store=self.store,
                ref_maps=[{"orders": "main"}],
                date_range=("2026-01-01", "2026-01-02"),
            )
        with self.assertRaises(InvalidVersioningRequest):
            runner_api.create_backfill_runs(
                tenant_id=self.tenant,
                spec=spec,
                backfill_of=parent,
                created_by="tester",
                store=self.store,
                date_range=("2026-01-03", "2026-01-01"),
                ref_template="d{date}",
            )
        with self.assertRaises(InvalidVersioningRequest):
            runner_api.create_backfill_runs(
                tenant_id=self.tenant,
                spec=spec,
                backfill_of=parent,
                created_by="tester",
                store=self.store,
                date_range=("2026-01-01", "2026-01-02"),
                ref_template="no-template",
            )
