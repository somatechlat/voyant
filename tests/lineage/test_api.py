"""Tests for the computed lineage REST API (Django Ninja surface).

Covers the query endpoints a graph view consumes: node listing/detail,
upstream/downstream traversal, impact analysis and the renderable graph
serialization — plus the fail-closed contract (tenant header required,
404 across tenants, 400 on malformed URNs).
"""

from __future__ import annotations

import pytest
from django.test import TestCase
from ninja.testing import TestClient

from apps.lineage.api import lineage_router
from apps.lineage.emitter import emit_build, emit_edge

TENANT = "tenant-api"
HEADERS = {"X-Tenant-ID": TENANT}


def _build_fixture_graph() -> None:
    emit_build(
        tenant_id=TENANT,
        inputs=["dataset:raw.orders"],
        outputs=["dataset:clean.orders"],
        process="action:clean",
        origin="tests.api",
    )
    emit_build(tenant_id=TENANT, inputs=["dataset:clean.orders"], outputs=["object:Order"])
    emit_build(tenant_id=TENANT, inputs=["object:Order"], outputs=["app:crm"])
    emit_edge(tenant_id=TENANT, source="dataset:clean.orders", target="app:bi")


@pytest.mark.django_db
class TestLineageApi(TestCase):
    """The /lineage query surface."""

    def setUp(self):
        self.client = TestClient(lineage_router)
        _build_fixture_graph()

    # ── Nodes ───────────────────────────────────────────────────────────────

    def test_list_nodes(self):
        resp = self.client.get("", headers=HEADERS)
        assert resp.status_code == 200
        urns = [node["urn"] for node in resp.json()]
        assert urns == sorted(urns)
        assert "dataset:raw.orders" in urns
        assert len(urns) == 6

    def test_list_nodes_filtered(self):
        resp = self.client.get("/?node_type=app", headers=HEADERS)
        assert resp.status_code == 200
        assert [node["urn"] for node in resp.json()] == ["app:bi", "app:crm"]

        bad = self.client.get("/?node_type=hologram", headers=HEADERS)
        assert bad.status_code == 422  # ninja rejects the unknown Literal value

    def test_get_node_detail(self):
        resp = self.client.get("/action:clean", headers=HEADERS)
        assert resp.status_code == 200
        body = resp.json()
        assert body["urn"] == "action:clean"
        assert body["node_type"] == "action"
        assert body["id"]
        assert body["metadata"] == {}

    def test_unknown_node_is_404(self):
        assert self.client.get("/dataset:nope", headers=HEADERS).status_code == 404

    def test_malformed_urn_is_400(self):
        assert self.client.get("/dataset:", headers=HEADERS).status_code == 400
        assert self.client.get("/mystery:thing", headers=HEADERS).status_code == 400

    def test_tenant_header_required(self):
        resp = self.client.get("/dataset:raw.orders")
        assert resp.status_code == 400
        blank = self.client.get("/dataset:raw.orders", headers={"X-Tenant-ID": "  "})
        assert blank.status_code == 400

    # ── Traversal ───────────────────────────────────────────────────────────

    def test_upstream_traversal(self):
        resp = self.client.get("/object:Order/upstream", headers=HEADERS)
        assert resp.status_code == 200
        body = resp.json()
        assert body["direction"] == "upstream"
        assert body["root"]["urn"] == "object:Order"
        assert body["max_depth"] is None
        assert body["node_count"] == 4
        depths = {node["urn"]: node["depth"] for node in body["nodes"]}
        assert depths == {
            "object:Order": 0,
            "dataset:clean.orders": 1,
            "action:clean": 2,
            "dataset:raw.orders": 3,
        }
        assert all("source_urn" in edge and "target_urn" in edge for edge in body["edges"])

    def test_downstream_traversal_with_max_depth(self):
        resp = self.client.get(
            "/dataset:raw.orders/downstream?max_depth=1", headers=HEADERS
        )
        assert resp.status_code == 200
        body = resp.json()
        assert body["direction"] == "downstream"
        assert body["max_depth"] == 1
        assert {node["urn"] for node in body["nodes"]} == {
            "dataset:raw.orders",
            "action:clean",
        }

    def test_depth_bounds_enforced(self):
        assert (
            self.client.get("/dataset:raw.orders/downstream?max_depth=0", headers=HEADERS)
            .status_code
            == 422
        )
        assert (
            self.client.get(
                "/dataset:raw.orders/downstream?max_depth=9999", headers=HEADERS
            ).status_code
            == 422
        )

    # ── Impact analysis ─────────────────────────────────────────────────────

    def test_impact_analysis(self):
        resp = self.client.get("/dataset:clean.orders/impact", headers=HEADERS)
        assert resp.status_code == 200
        body = resp.json()
        assert body["node"]["urn"] == "dataset:clean.orders"
        assert [node["urn"] for node in body["root_sources"]] == ["dataset:raw.orders"]
        assert [node["urn"] for node in body["terminal_consumers"]] == ["app:bi", "app:crm"]
        assert body["summary"] == {
            "upstream_node_count": 3,
            "downstream_node_count": 4,
            "impacted_node_count": 3,
            "root_source_count": 1,
            "terminal_consumer_count": 2,
        }

    def test_impact_of_unknown_node_is_404(self):
        assert self.client.get("/dataset:nope/impact", headers=HEADERS).status_code == 404

    # ── Graph view serialization ────────────────────────────────────────────

    def test_graph_view_renders(self):
        resp = self.client.get("/dataset:clean.orders/graph?depth=1", headers=HEADERS)
        assert resp.status_code == 200
        body = resp.json()
        assert body["root_urn"] == "dataset:clean.orders"
        assert body["depth"] == 1

        node_ids = {node["id"] for node in body["nodes"]}
        assert node_ids == {
            "action:clean",
            "dataset:clean.orders",
            "object:Order",
            "app:bi",
        }
        # Dashboard graph-view contract: GraphNode {id,label,type,data},
        # GraphEdge {id,source,target,label} with URN endpoints.
        for node in body["nodes"]:
            assert set(node) == {"id", "label", "type", "data"}
            assert node["label"] == node["data"]["name"]
            assert node["type"] in {"dataset", "object", "action", "app"}
        assert body["edges"], "expected the induced edges of the neighborhood"
        for edge in body["edges"]:
            assert set(edge) == {"id", "source", "target", "label"}
            assert edge["source"] in node_ids
            assert edge["target"] in node_ids
        # The skipping edge dataset:clean.orders -> app:bi is induced even though
        # it does not pass through the root's shortest paths.
        assert {
            (edge["source"], edge["target"]) for edge in body["edges"]
        } >= {("dataset:clean.orders", "app:bi")}

    def test_graph_view_depth_zero(self):
        resp = self.client.get("/dataset:clean.orders/graph?depth=0", headers=HEADERS)
        assert resp.status_code == 200
        body = resp.json()
        assert body["nodes"] == [
            {
                "id": "dataset:clean.orders",
                "label": "clean.orders",
                "type": "dataset",
                "data": {
                    "urn": "dataset:clean.orders",
                    "name": "clean.orders",
                    "node_type": "dataset",
                    "description": "",
                    "depth": 0,
                },
            }
        ]
        assert body["edges"] == []
