"""Tests for lineage graph traversal: ancestors, descendants, subgraphs.

Covers upstream/downstream breadth-first traversal over persisted edges (V4.1
deep-dive D1/D3/D10): depth semantics, max_depth limits, cycle safety, induced
edge sets, node-budget fail-closed behavior and unknown-node handling.
"""

from __future__ import annotations

from unittest import mock

import pytest
from django.test import TestCase

from apps.lineage.emitter import emit_build, emit_edge
from apps.lineage.errors import (
    InvalidLineageRequest,
    LineageGraphTooLarge,
    LineageNodeNotFound,
)
from apps.lineage.graph import (
    DOWNSTREAM,
    UPSTREAM,
    LineageGraphService,
)
from apps.lineage.models import LineageEdge

TENANT = "tenant-graph"
REALM = "realm-test"


def _build_chain() -> None:
    """dataset:raw.orders -> action:clean -> dataset:clean.orders -> object:Order -> app:crm."""
    emit_build(
        tenant_id=TENANT,
        realm=REALM,
        inputs=["dataset:raw.orders"],
        outputs=["dataset:clean.orders"],
        process="action:clean",
    )
    emit_build(
        tenant_id=TENANT, realm=REALM, inputs=["dataset:clean.orders"], outputs=["object:Order"]
    )
    emit_build(tenant_id=TENANT, realm=REALM, inputs=["object:Order"], outputs=["app:crm"])


def _depth_map(traversal) -> dict[str, int]:
    return {item.node.urn: item.depth for item in traversal.nodes}


@pytest.mark.django_db
class TestDirectedTraversal(TestCase):
    """Ancestors/descendants follow the source-is-upstream convention."""

    def setUp(self):
        self.graph = LineageGraphService(tenant_id=TENANT)
        _build_chain()

    def test_descendants_full_chain(self):
        result = self.graph.descendants("dataset:raw.orders")
        assert result.direction == DOWNSTREAM
        assert _depth_map(result) == {
            "dataset:raw.orders": 0,
            "action:clean": 1,
            "dataset:clean.orders": 2,
            "object:Order": 3,
            "app:crm": 4,
        }
        assert len(result.edges) == 4
        assert result.edges[0].source.urn == "action:clean"  # ordered by source urn

    def test_ancestors_full_chain(self):
        result = self.graph.ancestors("app:crm")
        assert result.direction == UPSTREAM
        assert _depth_map(result) == {
            "app:crm": 0,
            "object:Order": 1,
            "dataset:clean.orders": 2,
            "action:clean": 3,
            "dataset:raw.orders": 4,
        }

    def test_max_depth_limits_hops(self):
        downstream = self.graph.descendants("dataset:raw.orders", max_depth=2)
        assert _depth_map(downstream) == {
            "dataset:raw.orders": 0,
            "action:clean": 1,
            "dataset:clean.orders": 2,
        }
        upstream = self.graph.ancestors("app:crm", max_depth=1)
        assert _depth_map(upstream) == {"app:crm": 0, "object:Order": 1}

    def test_node_without_lineage(self):
        emit_build(
            tenant_id=TENANT, realm=REALM, inputs=["dataset:standalone"], outputs=["dataset:also"]
        )
        assert _depth_map(self.graph.descendants("dataset:standalone")) == {
            "dataset:standalone": 0,
            "dataset:also": 1,
        }
        assert _depth_map(self.graph.ancestors("dataset:also")) == {
            "dataset:also": 0,
            "dataset:standalone": 1,
        }

    def test_unknown_node_raises(self):
        with pytest.raises(LineageNodeNotFound):
            self.graph.descendants("dataset:does_not_exist")
        with pytest.raises(LineageNodeNotFound):
            self.graph.ancestors("dataset:does_not_exist")

    def test_invalid_depth_rejected(self):
        with pytest.raises(InvalidLineageRequest):
            self.graph.descendants("dataset:raw.orders", max_depth=0)
        with pytest.raises(InvalidLineageRequest):
            self.graph.ancestors("dataset:raw.orders", max_depth=10**6)
        with pytest.raises(InvalidLineageRequest):
            LineageGraphService(tenant_id="")

    def test_induced_edges_include_skipping_links(self):
        # a -> b -> d and a -> d: the traversal edge set must include the skip edge.
        emit_edge(tenant_id=TENANT, realm=REALM, source="dataset:a", target="dataset:b")
        emit_edge(tenant_id=TENANT, realm=REALM, source="dataset:b", target="dataset:d")
        emit_edge(tenant_id=TENANT, realm=REALM, source="dataset:a", target="dataset:d")
        result = self.graph.descendants("dataset:a", max_depth=1)
        assert _depth_map(result) == {"dataset:a": 0, "dataset:b": 1, "dataset:d": 1}
        # dataset:d is at depth 1 via the skip edge; edges among visited nodes
        # are all returned even when not on a shortest path.
        assert {
            ("dataset:a", "dataset:b"),
            ("dataset:a", "dataset:d"),
            ("dataset:b", "dataset:d"),
        } == {(edge.source.urn, edge.target.urn) for edge in result.edges}

    def test_traversal_budget_fails_closed(self):
        with mock.patch("apps.lineage.graph.MAX_TRAVERSAL_NODES", 2):
            with pytest.raises(LineageGraphTooLarge):
                self.graph.descendants("dataset:raw.orders")


@pytest.mark.django_db
class TestDiamondAndCycles(TestCase):
    """Depth is shortest-path; cycles terminate."""

    def setUp(self):
        self.graph = LineageGraphService(tenant_id=TENANT)

    def test_diamond_shortest_depths(self):
        # a -> b -> d, a -> c -> d
        emit_edge(tenant_id=TENANT, realm=REALM, source="dataset:a", target="dataset:b")
        emit_edge(tenant_id=TENANT, realm=REALM, source="dataset:b", target="dataset:d")
        emit_edge(tenant_id=TENANT, realm=REALM, source="dataset:a", target="dataset:c")
        emit_edge(tenant_id=TENANT, realm=REALM, source="dataset:c", target="dataset:d")

        down = _depth_map(self.graph.descendants("dataset:a"))
        assert down == {"dataset:a": 0, "dataset:b": 1, "dataset:c": 1, "dataset:d": 2}
        up = _depth_map(self.graph.ancestors("dataset:d"))
        assert up == {"dataset:d": 0, "dataset:b": 1, "dataset:c": 1, "dataset:a": 2}

    def test_cycle_terminates(self):
        # x -> t -> x (read-modify-write cycle)
        emit_edge(tenant_id=TENANT, realm=REALM, source="dataset:x", target="action:t")
        emit_edge(tenant_id=TENANT, realm=REALM, source="action:t", target="dataset:x")

        down = self.graph.descendants("dataset:x")
        assert _depth_map(down) == {"dataset:x": 0, "action:t": 1}
        assert len(down.edges) == 2
        up = self.graph.ancestors("dataset:x")
        assert _depth_map(up) == {"dataset:x": 0, "action:t": 1}


@pytest.mark.django_db
class TestSubgraph(TestCase):
    """The renderable neighborhood around a root node."""

    def setUp(self):
        self.graph = LineageGraphService(tenant_id=TENANT)

    def test_subgraph_is_induced(self):
        # a -> b (root) -> c, plus a -> c skipping the root.
        emit_edge(tenant_id=TENANT, realm=REALM, source="dataset:a", target="dataset:b")
        emit_edge(tenant_id=TENANT, realm=REALM, source="dataset:b", target="dataset:c")
        emit_edge(tenant_id=TENANT, realm=REALM, source="dataset:a", target="dataset:c")

        result = self.graph.subgraph("dataset:b", depth=1)
        assert result.root.urn == "dataset:b"
        assert _depth_map(result) == {"dataset:a": 1, "dataset:b": 0, "dataset:c": 1}
        assert {
            ("dataset:a", "dataset:b"),
            ("dataset:b", "dataset:c"),
            ("dataset:a", "dataset:c"),
        } == {(edge.source.urn, edge.target.urn) for edge in result.edges}

    def test_subgraph_depth_zero_is_root_only(self):
        emit_edge(tenant_id=TENANT, realm=REALM, source="dataset:a", target="dataset:b")
        result = self.graph.subgraph("dataset:b", depth=0)
        assert _depth_map(result) == {"dataset:b": 0}
        assert result.edges == []

    def test_subgraph_orders_nodes_by_depth_then_urn(self):
        emit_edge(tenant_id=TENANT, realm=REALM, source="dataset:zz", target="dataset:root")
        emit_edge(tenant_id=TENANT, realm=REALM, source="dataset:aa", target="dataset:root")
        emit_edge(tenant_id=TENANT, realm=REALM, source="dataset:root", target="dataset:mm")
        result = self.graph.subgraph("dataset:root", depth=1)
        assert [(item.depth, item.node.urn) for item in result.nodes] == [
            (0, "dataset:root"),
            (1, "dataset:aa"),
            (1, "dataset:mm"),
            (1, "dataset:zz"),
        ]

    def test_list_nodes_filtering(self):
        _build_chain()
        assert [n.urn for n in self.graph.list_nodes(node_type="dataset")] == [
            "dataset:clean.orders",
            "dataset:raw.orders",
        ]
        assert len(self.graph.list_nodes(limit=2)) == 2
        with pytest.raises(InvalidLineageRequest):
            self.graph.list_nodes(node_type="mystery")
        with pytest.raises(InvalidLineageRequest):
            self.graph.list_nodes(limit=0)

    def test_edge_count_matches_persisted_facts(self):
        _build_chain()
        result = self.graph.descendants("dataset:raw.orders")
        assert len(result.edges) == LineageEdge.objects.filter(tenant_id=TENANT).count()
