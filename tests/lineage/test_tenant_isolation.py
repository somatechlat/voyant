"""Tenant isolation tests for computed lineage (cross-tenant lineage denied).

Lineage is tenant-scoped at every layer: emission, persistence, traversal and
the REST surface. These tests pin the fail-closed guarantees — same URNs in
different tenants are separate assets, lookups never cross the tenant
boundary, and cross-tenant edges are refused outright.
"""

from __future__ import annotations

import pytest
from django.test import TestCase
from django.utils import timezone
from ninja.testing import TestClient

from apps.core.config import get_settings
from apps.lineage.api import lineage_router
from apps.lineage.emitter import emit_build
from apps.lineage.errors import CrossTenantLineage, LineageNodeNotFound
from apps.lineage.graph import LineageGraphService
from apps.lineage.impact import ImpactAnalyzer
from apps.lineage.models import LineageEdge, LineageNode

TENANT_A = "tenant-a"
TENANT_B = "tenant-b"

#: The caller's verified realm claim at every emit site (apps/lineage/emitter.py
#: refuses a blank realm — a realm is never invented).
REALM = get_settings().keycloak_realm


@pytest.mark.django_db
class TestTenantIsolation(TestCase):
    """The tenant boundary holds through every access path."""

    def setUp(self):
        self.graph_a = LineageGraphService(tenant_id=TENANT_A)
        self.graph_b = LineageGraphService(tenant_id=TENANT_B)
        # Same URNs in both tenants, different shapes.
        emit_build(
            tenant_id=TENANT_A,
            realm=REALM,
            inputs=["dataset:shared"],
            outputs=["dataset:only_in_a"],
            process="action:step",
        )
        emit_build(
            tenant_id=TENANT_B,
            realm=REALM,
            inputs=["dataset:shared"],
            outputs=["dataset:only_in_b"],
            process="action:step",
        )

    def test_same_urn_is_scoped_per_tenant(self):
        shared = LineageNode.objects.filter(urn="dataset:shared").order_by("tenant_id")
        assert [node.tenant_id for node in shared] == [TENANT_A, TENANT_B]
        assert LineageNode.objects.filter(tenant_id=TENANT_A).count() == 3
        assert LineageNode.objects.filter(tenant_id=TENANT_B).count() == 3

    def test_edges_never_cross_tenants(self):
        assert set(
            LineageEdge.objects.filter(tenant_id=TENANT_A).values_list("source__urn", "target__urn")
        ) == {("dataset:shared", "action:step"), ("action:step", "dataset:only_in_a")}
        assert set(
            LineageEdge.objects.filter(tenant_id=TENANT_B).values_list("source__urn", "target__urn")
        ) == {("dataset:shared", "action:step"), ("action:step", "dataset:only_in_b")}

    def test_traversal_stops_at_tenant_boundary(self):
        # Tenant A's dataset:shared feeds only tenant A's assets — the
        # identically named tenant B asset is invisible.
        downstream = self.graph_a.descendants("dataset:shared")
        assert {item.node.urn for item in downstream.nodes} == {
            "dataset:shared",
            "action:step",
            "dataset:only_in_a",
        }
        assert all(edge.tenant_id == TENANT_A for edge in downstream.edges)

    def test_cross_tenant_lookup_denied(self):
        with pytest.raises(LineageNodeNotFound):
            self.graph_b.get_node("dataset:only_in_a")
        with pytest.raises(LineageNodeNotFound):
            self.graph_a.get_node("dataset:only_in_b")
        with pytest.raises(LineageNodeNotFound):
            ImpactAnalyzer(tenant_id=TENANT_B).analyze("dataset:only_in_a")

    def test_cross_tenant_edge_refused(self):
        node_a = LineageNode.objects.get(tenant_id=TENANT_A, urn="dataset:shared")
        node_b = LineageNode.objects.get(tenant_id=TENANT_B, urn="dataset:shared")
        with pytest.raises(CrossTenantLineage):
            LineageEdge.objects.create(
                tenant_id=TENANT_A,
                realm=REALM,
                source=node_a,
                target=node_b,
                edge_type=LineageEdge.EdgeType.DERIVES_FROM,
                last_emitted_at=timezone.now(),
            )

    def test_api_cross_tenant_denied(self):
        from tests.auth_support import TokenSession, jwks_patched

        client = TestClient(lineage_router)
        with jwks_patched():
            # Real principals per tenant (VOY-ARCH-LAW-00). Each identity is
            # minted immediately before its request, exactly like production's
            # per-request RBACMiddleware context: the binding layer checks the
            # header against the CURRENT principal and refuses a mismatch.
            tokens = TokenSession()

            ok = client.get(
                "/dataset:only_in_a",
                headers=tokens.headers(tenant=TENANT_A, uid="u-a"),
            )
            assert ok.status_code == 200

            denied = client.get(
                "/dataset:only_in_a",
                headers=tokens.headers(tenant=TENANT_B, uid="u-b"),
            )
            assert denied.status_code == 404  # not another tenant's data

            empty = client.get(
                "",
                headers=tokens.headers(tenant="tenant-empty", uid="u-e"),
            )
            assert empty.status_code == 200
            assert empty.json() == []
