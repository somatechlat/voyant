"""Tests for lineage impact analysis (V4.1 deep-dive Part D, D10).

Covers "what feeds X" / "what is impacted by a change to X": upstream and
downstream closures, root sources, terminal consumers and summary counts —
including the precise semantics under ``max_depth`` truncation.
"""

from __future__ import annotations

import pytest
from django.test import TestCase

from apps.lineage.emitter import emit_build, emit_edge
from apps.lineage.errors import LineageNodeNotFound
from apps.lineage.impact import ImpactAnalyzer

TENANT = "tenant-impact"
REALM = "realm-test"


def _depth_map(traversal) -> dict[str, int]:
    return {item.node.urn: item.depth for item in traversal.nodes}


@pytest.mark.django_db
class TestImpactAnalysis(TestCase):
    """Impact reports over a branched dataset -> action -> object -> app chain."""

    def setUp(self):
        self.analyzer = ImpactAnalyzer(tenant_id=TENANT)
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
        # Second consumer branch off the same clean dataset.
        emit_edge(tenant_id=TENANT, realm=REALM, source="dataset:clean.orders", target="app:bi")

    def test_upstream_feeds_and_downstream_impact(self):
        report = self.analyzer.analyze("dataset:clean.orders")

        assert _depth_map(report.upstream) == {
            "dataset:clean.orders": 0,
            "action:clean": 1,
            "dataset:raw.orders": 2,
        }
        assert [node.urn for node in report.root_sources] == ["dataset:raw.orders"]

        assert _depth_map(report.downstream) == {
            "dataset:clean.orders": 0,
            "object:Order": 1,
            "app:bi": 1,
            "app:crm": 2,
        }
        assert [node.urn for node in report.terminal_consumers] == ["app:bi", "app:crm"]
        assert report.impacted_node_count == 3

    def test_summary_counts(self):
        report = self.analyzer.analyze("dataset:raw.orders")
        summary = {
            "upstream": len(report.upstream.nodes),
            "downstream": len(report.downstream.nodes),
            "impacted": report.impacted_node_count,
            "root_sources": len(report.root_sources),
            "terminal_consumers": len(report.terminal_consumers),
        }
        # The raw dataset feeds everything: 6 nodes downstream (itself included),
        # and being an origin it is its own root source.
        assert summary == {
            "upstream": 1,
            "downstream": 6,
            "impacted": 5,
            "root_sources": 1,
            "terminal_consumers": 2,
        }

    def test_source_node_is_its_own_root_source(self):
        report = self.analyzer.analyze("dataset:raw.orders")
        assert _depth_map(report.upstream) == {"dataset:raw.orders": 0}
        assert [node.urn for node in report.root_sources] == ["dataset:raw.orders"]

    def test_terminal_node_impacts_nothing(self):
        report = self.analyzer.analyze("app:crm")
        assert report.downstream.nodes[0].node.urn == "app:crm"
        assert report.impacted_node_count == 0
        assert [node.urn for node in report.terminal_consumers] == ["app:crm"]
        assert [node.urn for node in report.root_sources] == ["dataset:raw.orders"]

    def test_multiple_root_sources(self):
        emit_edge(tenant_id=TENANT, realm=REALM, source="dataset:facts", target="action:clean")
        report = self.analyzer.analyze("object:Order")
        assert [node.urn for node in report.root_sources] == [
            "dataset:facts",
            "dataset:raw.orders",
        ]

    def test_max_depth_truncates_closures_and_terminals(self):
        # max_depth=2 stops the downstream closure at dataset:clean.orders,
        # which still feeds things beyond the cut: no terminals are reported
        # (documented truncation semantics — never a guess beyond the cut).
        report = self.analyzer.analyze("dataset:raw.orders", max_depth=2)
        assert _depth_map(report.downstream) == {
            "dataset:raw.orders": 0,
            "action:clean": 1,
            "dataset:clean.orders": 2,
        }
        assert report.terminal_consumers == []
        assert [node.urn for node in report.root_sources] == ["dataset:raw.orders"]

    def test_unknown_node_raises(self):
        with pytest.raises(LineageNodeNotFound):
            self.analyzer.analyze("dataset:nope")

    def test_isolation_between_analyzers(self):
        emit_edge(
            tenant_id="other-tenant", realm=REALM, source="dataset:raw.orders", target="app:other"
        )
        report = ImpactAnalyzer(tenant_id="other-tenant").analyze("dataset:raw.orders")
        assert _depth_map(report.downstream) == {
            "dataset:raw.orders": 0,
            "app:other": 1,
        }
        # The tenant-impact chain is invisible from the other tenant's analyzer.
        with pytest.raises(LineageNodeNotFound):
            ImpactAnalyzer(tenant_id="other-tenant").analyze("dataset:clean.orders")
