"""Tests for computed lineage models: node identity, edge constraints, safety.

Covers URN-derivation of node types, fail-closed save-time validation (bad URN,
kind/type drift, self-edges, cross-tenant edges) and the DB-level constraints
that make emitted lineage idempotent.
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

import pytest
from django.db import IntegrityError, transaction
from django.test import TestCase

from apps.lineage.errors import CrossTenantLineage, InvalidLineageRequest, InvalidLineageUrn
from apps.lineage.models import LineageEdge, LineageNode
from apps.lineage.urns import NODE_KINDS, parse_urn


@pytest.mark.django_db
class TestLineageNodeModel(TestCase):
    """Node persistence and identity rules."""

    def test_create_node_derives_type_and_name(self):
        node = LineageNode.objects.create(
            tenant_id="tenant-a",
            urn="dataset:crm.orders",
            name="",
            node_type=LineageNode.NodeType.DATASET,
        )
        assert node.name == "crm.orders"  # derived from the URN identifier
        assert node.node_type == "dataset"
        assert str(node) == "dataset:crm.orders (dataset)"
        assert node.id is not None

    def test_node_type_values_match_urn_kinds(self):
        # The URN kind prefix is authoritative for node_type: the two vocabularies
        # must never drift apart.
        assert tuple(LineageNode.NodeType.values) == NODE_KINDS

    def test_node_type_mismatch_with_urn_kind_raises(self):
        with pytest.raises(InvalidLineageUrn):
            LineageNode.objects.create(
                tenant_id="tenant-a",
                urn="dataset:crm.orders",
                name="Orders",
                node_type=LineageNode.NodeType.APP,
            )

    def test_malformed_urn_raises(self):
        for bad in (
            "orders",
            "table:crm.orders",
            "dataset:",
            "dataset:/crm.orders",
            "dataset:crm orders",
            "",
        ):
            with pytest.raises(InvalidLineageUrn):
                LineageNode.objects.create(
                    tenant_id="tenant-a",
                    urn=bad,
                    name="X",
                    node_type=LineageNode.NodeType.DATASET,
                )

    def test_urn_unique_per_tenant(self):
        LineageNode.objects.create(
            tenant_id="tenant-a",
            urn="object:Order",
            name="Order",
            node_type=LineageNode.NodeType.OBJECT,
        )
        with pytest.raises(IntegrityError), transaction.atomic():
            LineageNode.objects.create(
                tenant_id="tenant-a",
                urn="object:Order",
                name="Order again",
                node_type=LineageNode.NodeType.OBJECT,
            )


@pytest.mark.django_db
class TestLineageEdgeModel(TestCase):
    """Edge persistence and endpoint safety rules."""

    def setUp(self):
        self.now = datetime.now(UTC)
        self.raw = LineageNode.objects.create(
            tenant_id="tenant-a",
            urn="dataset:raw",
            name="Raw",
            node_type=LineageNode.NodeType.DATASET,
        )
        self.clean = LineageNode.objects.create(
            tenant_id="tenant-a",
            urn="dataset:clean",
            name="Clean",
            node_type=LineageNode.NodeType.DATASET,
        )

    def test_create_edge_and_str(self):
        edge = LineageEdge.objects.create(
            tenant_id="tenant-a",
            source=self.raw,
            target=self.clean,
            edge_type=LineageEdge.EdgeType.DERIVES_FROM,
            last_emitted_at=self.now,
        )
        assert edge.emission_count == 1
        assert edge.source.urn == "dataset:raw"
        assert str(edge) == "dataset:raw -derives_from-> dataset:clean"

    def test_self_edge_raises(self):
        with pytest.raises(InvalidLineageRequest):
            LineageEdge.objects.create(
                tenant_id="tenant-a",
                source=self.raw,
                target=self.raw,
                edge_type=LineageEdge.EdgeType.DERIVES_FROM,
                last_emitted_at=self.now,
            )

    def test_unknown_edge_type_raises(self):
        with pytest.raises(InvalidLineageRequest):
            LineageEdge.objects.create(
                tenant_id="tenant-a",
                source=self.raw,
                target=self.clean,
                edge_type="explodes_into",
                last_emitted_at=self.now,
            )

    def test_cross_tenant_edge_raises(self):
        other = LineageNode.objects.create(
            tenant_id="tenant-b",
            urn="dataset:raw",
            name="Raw of B",
            node_type=LineageNode.NodeType.DATASET,
        )
        with pytest.raises(CrossTenantLineage):
            LineageEdge.objects.create(
                tenant_id="tenant-a",
                source=self.raw,
                target=other,
                edge_type=LineageEdge.EdgeType.DERIVES_FROM,
                last_emitted_at=self.now,
            )

    def test_cross_realm_edge_raises(self):
        other = LineageNode.objects.create(
            tenant_id="tenant-a",
            realm="other-realm",
            urn="dataset:other",
            name="Other",
            node_type=LineageNode.NodeType.DATASET,
        )
        with pytest.raises(CrossTenantLineage):
            LineageEdge.objects.create(
                tenant_id="tenant-a",
                source=self.raw,
                target=other,
                edge_type=LineageEdge.EdgeType.DERIVES_FROM,
                last_emitted_at=self.now,
            )

    def test_edge_unique_per_tenant(self):
        LineageEdge.objects.create(
            tenant_id="tenant-a",
            source=self.raw,
            target=self.clean,
            edge_type=LineageEdge.EdgeType.DERIVES_FROM,
            last_emitted_at=self.now,
        )
        with pytest.raises(IntegrityError), transaction.atomic():
            LineageEdge.objects.create(
                tenant_id="tenant-a",
                source=self.raw,
                target=self.clean,
                edge_type=LineageEdge.EdgeType.DERIVES_FROM,
                last_emitted_at=self.now,
            )

    def test_same_endpoints_different_type_allowed(self):
        for edge_type in (LineageEdge.EdgeType.DERIVES_FROM, LineageEdge.EdgeType.USES):
            LineageEdge.objects.create(
                tenant_id="tenant-a",
                source=self.raw,
                target=self.clean,
                edge_type=edge_type,
                last_emitted_at=self.now,
            )
        assert LineageEdge.objects.count() == 2

    def test_node_delete_cascades_edges(self):
        LineageEdge.objects.create(
            tenant_id="tenant-a",
            source=self.raw,
            target=self.clean,
            edge_type=LineageEdge.EdgeType.DERIVES_FROM,
            last_emitted_at=self.now,
        )
        self.raw.delete()
        assert LineageEdge.objects.count() == 0
        assert LineageNode.objects.count() == 1


@pytest.mark.django_db
class TestUrnParsing(TestCase):
    """URN grammar (dependency-free module used by model validation)."""

    def test_parse_valid_urns(self):
        cases = {
            "dataset:crm.orders": ("dataset", "crm.orders"),
            "object:Order": ("object", "Order"),
            "action:order_enrichment": ("action", "order_enrichment"),
            "app:sales-dashboard": ("app", "sales-dashboard"),
            "dataset:postgres:crm.public_orders": ("dataset", "postgres:crm.public_orders"),
        }
        for urn, expected in cases.items():
            assert parse_urn(urn) == expected

    def test_reject_non_string_and_overlong(self):
        with pytest.raises(InvalidLineageUrn):
            parse_urn(None)  # type: ignore[arg-type]
        with pytest.raises(InvalidLineageUrn):
            parse_urn("dataset:" + "x" * 600)

    def test_rejects_slash_and_whitespace(self):
        for bad in ("dataset:crm/orders", "dataset:crm orders", "dataset:cr m"):
            with pytest.raises(InvalidLineageUrn):
                parse_urn(bad)

    def test_node_spec_coerce(self):
        from apps.lineage.urns import NodeSpec

        spec = NodeSpec.coerce("action:etl")
        assert spec.kind == "action"
        assert spec.identifier == "etl"
        assert NodeSpec.coerce(spec) is spec
        with pytest.raises(InvalidLineageRequest):
            NodeSpec.coerce(uuid.uuid4())  # type: ignore[arg-type]
