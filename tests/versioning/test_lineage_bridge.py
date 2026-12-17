"""Lineage bridge tests (isolated sqlite): declared I/O → computed lineage."""

from __future__ import annotations

from types import SimpleNamespace

from apps.lineage.models import LineageEdge, LineageNode
from apps.versioning import lineage_bridge
from apps.versioning import runner as runner_api
from apps.versioning.specs import SpecRegistry
from tests.versioning.db_support import ORDER_TOTALS_SPEC, VersioningTestCase


class LineageBridgeTests(VersioningTestCase):
    def setUp(self) -> None:
        super().setUp()
        self.dataset, self.seed = self.seed_branch("orders")
        self.seed_branch("order_totals", unborn=True)
        self.registry = SpecRegistry()
        self.spec = self.registry.register(self.make_spec(ORDER_TOTALS_SPEC))

    def _edge(self, source_urn: str, target_urn: str) -> LineageEdge:
        edge = (
            LineageEdge.objects.filter(tenant_id=self.tenant)
            .filter(source__urn=source_urn, target__urn=target_urn)
            .first()
        )
        self.assertIsNotNone(edge, f"no lineage edge {source_urn} -> {target_urn}")
        return edge

    def test_run_emits_lineage_from_declared_io(self) -> None:
        run = runner_api.create_run(
            tenant_id=self.tenant,
            spec=self.spec,
            created_by="tester",
            store=self.store,
        )
        runner_api.execute_run(run, store=self.store, registry=self.registry)
        run.refresh_from_db()

        job_urn = lineage_bridge.job_urn("order_totals_pipeline")
        input_urn = lineage_bridge.dataset_urn("orders")
        output_urn = lineage_bridge.dataset_urn("order_totals")

        for urn in (job_urn, input_urn, output_urn):
            node = LineageNode.objects.filter(tenant_id=self.tenant).filter(urn=urn).first()
            self.assertIsNotNone(node, f"lineage node {urn} missing")

        consumes = self._edge(input_urn, job_urn)
        self.assertEqual(consumes.edge_type, LineageEdge.EdgeType.CONSUMES)
        self.assertEqual(consumes.origin, lineage_bridge.LINEAGE_ORIGIN)
        self.assertEqual(consumes.source.metadata["snapshot_hash"], self.seed.content_hash)

        produced = self._edge(job_urn, output_urn)
        self.assertEqual(produced.edge_type, LineageEdge.EdgeType.PRODUCED_BY)
        self.assertEqual(
            produced.target.metadata["snapshot_hash"],
            run.output_snapshots[0]["snapshot_hash"],
        )
        self.assertEqual(produced.metadata["run_id"], str(run.run_id))
        self.assertEqual(produced.metadata["spec_hash"], self.spec.spec_hash)

    def test_rerun_is_idempotent_and_counts(self) -> None:
        for _ in range(2):
            run = runner_api.create_run(
                tenant_id=self.tenant,
                spec=self.spec,
                created_by="tester",
                store=self.store,
            )
            runner_api.execute_run(run, store=self.store, registry=self.registry)
        edge = self._edge(
            lineage_bridge.dataset_urn("orders"),
            lineage_bridge.job_urn("order_totals_pipeline"),
        )
        self.assertEqual(edge.emission_count, 2)

    def test_emit_run_started_requires_declared_inputs(self) -> None:
        fake = SimpleNamespace(
            run_id="00000000-0000-0000-0000-000000000000",
            spec_name="x",
            spec_hash="a" * 64,
            git_sha="",
            input_snapshots=[],
            output_snapshots=[],
        )
        with self.assertRaises(ValueError):
            lineage_bridge.emit_run_started(self.tenant, fake)

    def test_emit_run_completed_requires_outputs(self) -> None:
        fake = SimpleNamespace(
            run_id="00000000-0000-0000-0000-000000000000",
            spec_name="x",
            spec_hash="a" * 64,
            git_sha="",
            input_snapshots=[{"dataset": "orders", "snapshot_hash": "b" * 64}],
            output_snapshots=[],
        )
        with self.assertRaises(ValueError):
            lineage_bridge.emit_run_completed(self.tenant, fake)

    def test_no_manual_lineage_nodes_beyond_declared_io(self) -> None:
        run = runner_api.create_run(
            tenant_id=self.tenant,
            spec=self.spec,
            created_by="tester",
            store=self.store,
        )
        runner_api.execute_run(run, store=self.store, registry=self.registry)
        urns = set(LineageNode.objects.filter(tenant_id=self.tenant).values_list("urn", flat=True))
        self.assertEqual(
            urns,
            {
                lineage_bridge.dataset_urn("orders"),
                lineage_bridge.dataset_urn("order_totals"),
                lineage_bridge.job_urn("order_totals_pipeline"),
            },
        )
