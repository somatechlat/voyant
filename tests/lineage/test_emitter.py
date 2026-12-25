"""Tests for the computed lineage emitter: persistence, idempotency, decorator.

Covers edge emission at write/build time (the Palantir "computed by
construction" model, V4.1 deep-dive D2), idempotent re-runs, edge-type
inference, the ``track_lineage`` decorator (including failure semantics) and
fail-closed validation of malformed emissions.
"""

from __future__ import annotations

import pytest
from django.test import TestCase

from apps.core.config import get_settings
from apps.core.middleware import tenant_id_var
from apps.lineage.emitter import (
    emit_build,
    emit_edge,
    infer_edge_type,
    track_lineage,
    upsert_node,
)
from apps.lineage.errors import (
    InvalidLineageRequest,
    InvalidLineageUrn,
)
from apps.lineage.models import LineageEdge, LineageNode
from apps.lineage.urns import NodeSpec

TENANT = "tenant-emitter"

#: The caller's verified realm claim at every emit site (apps/lineage/emitter.py
#: refuses a blank realm — a realm is never invented).
REALM = get_settings().keycloak_realm


@pytest.mark.django_db
class TestEmitBuild(TestCase):
    """emit_build records write/build events as persisted edges."""

    def test_build_with_process_records_input_and_output_edges(self):
        result = emit_build(
            tenant_id=TENANT,
            realm=REALM,
            inputs=["dataset:raw.orders"],
            outputs=[NodeSpec(urn="dataset:clean.orders", name="Clean orders")],
            process="action:clean_orders",
            origin="tests.emitter",
            metadata={"run_id": "r-1"},
        )
        assert result.created_count == 2  # raw->action, action->clean
        assert LineageNode.objects.count() == 3
        assert LineageEdge.objects.count() == 2

        consumes = LineageEdge.objects.get(target__urn="action:clean_orders")
        assert consumes.source.urn == "dataset:raw.orders"
        assert consumes.edge_type == LineageEdge.EdgeType.CONSUMES
        assert consumes.origin == "tests.emitter"
        assert consumes.metadata == {"run_id": "r-1"}

        produced = LineageEdge.objects.get(source__urn="action:clean_orders")
        assert produced.target.urn == "dataset:clean.orders"
        assert produced.edge_type == LineageEdge.EdgeType.PRODUCED_BY

        clean_node = LineageNode.objects.get(urn="dataset:clean.orders")
        assert clean_node.name == "Clean orders"

    def test_build_without_process_records_direct_derivations(self):
        result = emit_build(
            tenant_id=TENANT,
            realm=REALM,
            inputs=["dataset:a", "dataset:b"],
            outputs=["dataset:c", "dataset:d"],
        )
        # Every input feeds every output: 2 x 2 direct derivation edges.
        assert result.created_count == 4
        assert set(LineageEdge.objects.values_list("source__urn", "target__urn")) == {
            ("dataset:a", "dataset:c"),
            ("dataset:a", "dataset:d"),
            ("dataset:b", "dataset:c"),
            ("dataset:b", "dataset:d"),
        }
        assert set(LineageEdge.objects.values_list("edge_type", flat=True)) == {
            LineageEdge.EdgeType.DERIVES_FROM
        }

    def test_object_to_app_chain(self):
        emit_build(
            tenant_id=TENANT, realm=REALM, inputs=["dataset:clean.orders"], outputs=["object:Order"]
        )
        emit_build(tenant_id=TENANT, realm=REALM, inputs=["object:Order"], outputs=["app:crm"])
        assert (
            LineageEdge.objects.get(source__urn="dataset:clean.orders").edge_type
            == LineageEdge.EdgeType.DERIVES_FROM
        )
        assert (
            LineageEdge.objects.get(source__urn="object:Order").edge_type
            == LineageEdge.EdgeType.USES
        )

    def test_emit_is_idempotent(self):
        kwargs = dict(
            tenant_id=TENANT,
            realm=REALM,
            inputs=["dataset:raw.orders"],
            outputs=["dataset:clean.orders"],
            process="action:clean_orders",
            origin="tests.emitter",
        )
        first = emit_build(**kwargs)
        second = emit_build(**kwargs)
        third = emit_build(**kwargs)

        assert first.created_count == 2
        assert second.created_count == 0 and third.created_count == 0
        assert second.reused_count == 2
        assert LineageNode.objects.count() == 3
        assert LineageEdge.objects.count() == 2
        consumes = LineageEdge.objects.get(
            source__urn="dataset:raw.orders", target__urn="action:clean_orders"
        )
        assert consumes.emission_count == 3
        assert consumes.origin == "tests.emitter"  # first emitter keeps provenance
        assert consumes.last_emitted_at >= consumes.created_at

    def test_reemit_merges_metadata(self):
        emit_build(
            tenant_id=TENANT,
            realm=REALM,
            inputs=["dataset:x"],
            outputs=["dataset:y"],
            metadata={"run_id": "r-1"},
        )
        emit_build(
            tenant_id=TENANT,
            realm=REALM,
            inputs=["dataset:x"],
            outputs=["dataset:y"],
            metadata={"build": "b-9"},
        )
        edge = LineageEdge.objects.get()
        assert edge.metadata == {"run_id": "r-1", "build": "b-9"}
        assert edge.emission_count == 2

    def test_duplicate_specs_do_not_duplicate_edges(self):
        result = emit_build(
            tenant_id=TENANT,
            realm=REALM,
            inputs=["dataset:x", "dataset:x"],
            outputs=["dataset:y"],
        )
        assert result.created_count == 1
        assert LineageEdge.objects.count() == 1

    def test_failed_emission_persists_nothing(self):
        # A process-less build whose output equals its input is a self-edge:
        # the whole emission must roll back, nodes included.
        with pytest.raises(InvalidLineageRequest):
            emit_build(
                tenant_id=TENANT,
                realm=REALM,
                inputs=["dataset:same"],
                outputs=["dataset:same"],
            )
        assert LineageNode.objects.count() == 0
        assert LineageEdge.objects.count() == 0

    def test_process_must_be_action_kind(self):
        with pytest.raises(InvalidLineageRequest):
            emit_build(
                tenant_id=TENANT,
                realm=REALM,
                inputs=["dataset:x"],
                outputs=["dataset:y"],
                process="dataset:not_an_action",
            )

    def test_empty_specs_rejected(self):
        with pytest.raises(InvalidLineageRequest):
            emit_build(tenant_id=TENANT, realm=REALM, inputs=[], outputs=["dataset:y"])
        with pytest.raises(InvalidLineageRequest):
            emit_build(tenant_id=TENANT, realm=REALM, inputs=["dataset:x"], outputs=[])
        with pytest.raises(InvalidLineageRequest):
            emit_build(tenant_id=TENANT, realm=REALM, inputs=[], outputs=[], process="action:p")
        with pytest.raises(InvalidLineageRequest):
            emit_build(tenant_id="", inputs=["dataset:x"], outputs=["dataset:y"])

    def test_unknown_urn_kind_rejected(self):
        with pytest.raises(InvalidLineageUrn):
            emit_build(tenant_id=TENANT, realm=REALM, inputs=["table:x"], outputs=["dataset:y"])
        with pytest.raises(InvalidLineageRequest):
            emit_edge(
                tenant_id=TENANT,
                realm=REALM,
                source="dataset:x",
                target="dataset:y",
                edge_type="mystery",
            )


@pytest.mark.django_db
class TestEdgeInference(TestCase):
    """Edge types are derived from node kinds (target-first rules)."""

    def test_inference_table(self):
        assert infer_edge_type("dataset", "action") == LineageEdge.EdgeType.CONSUMES
        assert infer_edge_type("object", "action") == LineageEdge.EdgeType.CONSUMES
        assert infer_edge_type("dataset", "app") == LineageEdge.EdgeType.USES
        assert infer_edge_type("action", "dataset") == LineageEdge.EdgeType.PRODUCED_BY
        assert infer_edge_type("action", "object") == LineageEdge.EdgeType.PRODUCED_BY
        assert infer_edge_type("dataset", "object") == LineageEdge.EdgeType.DERIVES_FROM
        assert infer_edge_type("object", "dataset") == LineageEdge.EdgeType.DERIVES_FROM

    def test_app_upstream_requires_explicit_type(self):
        with pytest.raises(InvalidLineageRequest):
            infer_edge_type("app", "dataset")

    def test_explicit_type_overrides_inference(self):
        emitted = emit_edge(
            tenant_id=TENANT,
            realm=REALM,
            source="app:crm",
            target="dataset:export",
            edge_type=LineageEdge.EdgeType.PRODUCED_BY,
        )
        assert emitted.edge.edge_type == LineageEdge.EdgeType.PRODUCED_BY
        assert emitted.created is True

    def test_emit_edge_idempotent(self):
        first = emit_edge(
            tenant_id=TENANT, realm=REALM, source="dataset:x", target="object:X", origin="tests"
        )
        second = emit_edge(
            tenant_id=TENANT, realm=REALM, source="dataset:x", target="object:X", origin="tests"
        )
        assert first.created is True
        assert second.created is False
        assert first.edge.id == second.edge.id
        assert LineageEdge.objects.count() == 1
        assert second.edge.emission_count == 2


@pytest.mark.django_db
class TestUpsertNode(TestCase):
    """Node upserts are idempotent and merge descriptive fields."""

    def test_create_then_update(self):
        node, created = upsert_node(
            NodeSpec(urn="action:etl", name="ETL", metadata={"team": "data"}),
            tenant_id=TENANT,
            realm=REALM,
        )
        assert created is True
        assert node.name == "ETL"

        node2, created2 = upsert_node(
            NodeSpec(urn="action:etl", name="ETL v2", metadata={"owner": "ops"}),
            tenant_id=TENANT,
            realm=REALM,
        )
        assert created2 is False
        assert node2.id == node.id
        assert node2.name == "ETL v2"
        assert node2.metadata == {"team": "data", "owner": "ops"}

        node3, _ = upsert_node("action:etl", tenant_id=TENANT, realm=REALM)
        assert node3.name == "ETL v2"  # untouched when unspecified

    def test_rejects_empty_tenant(self):
        with pytest.raises(InvalidLineageRequest):
            upsert_node("dataset:x", tenant_id="", realm=REALM)


@pytest.mark.django_db
class TestTrackLineageDecorator(TestCase):
    """The decorator computes lineage for every successful call."""

    def test_decorator_emits_with_derived_origin(self):
        calls = {}

        @track_lineage(
            inputs=lambda result, raw, **kwargs: f"dataset:{raw}",
            outputs=lambda result, raw, **kwargs: [result],
            process="action:ingest",
            tenant_id=TENANT,
            realm=REALM,
        )
        def ingest(raw: str) -> str:
            calls["ran"] = True
            return f"dataset:{raw}.clean"

        result = ingest("orders")
        assert result == "dataset:orders.clean"  # return contract preserved
        assert calls["ran"] is True
        assert LineageEdge.objects.count() == 2
        origin = LineageEdge.objects.get(source__urn="dataset:orders").origin
        assert origin.endswith(".ingest")

    def test_failed_call_records_nothing(self):
        @track_lineage(
            inputs=["dataset:in"],
            outputs=["dataset:out"],
            process="action:boom",
            tenant_id=TENANT,
            realm=REALM,
        )
        def boom():
            raise RuntimeError("build failed")

        with pytest.raises(RuntimeError):
            boom()
        assert LineageNode.objects.count() == 0
        assert LineageEdge.objects.count() == 0

    def test_resolver_failure_is_fail_closed(self):
        @track_lineage(
            inputs=["dataset:in"],
            outputs=lambda result, **kwargs: result["not_a_list"],  # type: ignore[index]
            process="action:p",
            tenant_id=TENANT,
            realm=REALM,
        )
        def bad():
            return "not-a-dict"

        with pytest.raises(TypeError):
            bad()
        assert LineageEdge.objects.count() == 0

    def test_tenant_id_from_context_when_unspecified(self):
        @track_lineage(
            inputs=["dataset:ctx_in"],
            outputs=["dataset:ctx_out"],
            process="action:ctx",
            realm=REALM,
        )
        def run():
            return None

        token = tenant_id_var.set("tenant-from-context")
        try:
            run()
        finally:
            tenant_id_var.reset(token)
        assert LineageNode.objects.filter(tenant_id="tenant-from-context").count() == 3

    def test_no_tenant_context_fails_closed(self):
        # The former shared "default" tenant fabrication is gone
        # (VOY-ARCH-LAW-00): tenant_id_var defaults to the honest empty, so a
        # background call with no tenant context FAILS loudly (named refusal)
        # instead of silently writing into a shared fabricated tenant.
        @track_lineage(
            inputs=["dataset:d_in"],
            outputs=["dataset:d_out"],
            process="action:d",
            realm=REALM,
        )
        def run():
            return None

        with pytest.raises(InvalidLineageRequest):
            run()
        assert not LineageNode.objects.filter(tenant_id="default").exists()

    def test_empty_tenant_resolver_fails_closed(self):
        @track_lineage(
            inputs=["dataset:e"],
            outputs=["dataset:f"],
            process="action:e",
            tenant_id=lambda *args, **kwargs: "",
            realm=REALM,
        )
        def run():
            return None

        with pytest.raises(InvalidLineageRequest):
            run()
        assert LineageEdge.objects.count() == 0

    def test_decoration_time_validation(self):
        with pytest.raises(InvalidLineageRequest):
            track_lineage(inputs=[], outputs=[])

    def test_async_functions_rejected(self):
        import asyncio

        async def arun():
            return None

        assert asyncio.iscoroutinefunction(arun) is True
        with pytest.raises(InvalidLineageRequest):
            track_lineage(
                inputs=["dataset:a"],
                outputs=["dataset:b"],
                process="action:p",
                tenant_id=TENANT,
                realm=REALM,
            )(arun)
