"""Ninja schemas and serialization for the computed lineage REST API.

The ``Graph*`` schemas deliberately mirror the dashboard graph component's
input contract (``dashboard/src/components/voyant-graph-view-types.ts``:
``GraphNode {id, label, type, data?}``, ``GraphEdge {id, source, target,
label?}``) so a graph view can render ``/graph`` output directly: node ``id`` is
the URN and edge ``source``/``target`` are URNs too.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any

from ninja import Schema

from apps.lineage.graph import NodeAtDepth, SubgraphResult, TraversalResult
from apps.lineage.impact import ImpactReport
from apps.lineage.models import LineageEdge, LineageNode


class NodeOut(Schema):
    """A persisted lineage node."""

    id: str
    urn: str
    name: str
    node_type: str
    description: str
    metadata: dict[str, Any]
    created_at: datetime
    updated_at: datetime


class EdgeOut(Schema):
    """A persisted lineage edge (source is upstream of target)."""

    id: str
    source_urn: str
    target_urn: str
    edge_type: str
    origin: str
    emission_count: int
    last_emitted_at: datetime
    metadata: dict[str, Any]


class NodeAtDepthOut(NodeOut):
    """A traversal node with its shortest distance from the traversal root."""

    depth: int


class TraversalOut(Schema):
    """Upstream or downstream traversal result."""

    root: NodeOut
    direction: str
    max_depth: int | None
    node_count: int
    edge_count: int
    nodes: list[NodeAtDepthOut]
    edges: list[EdgeOut]


class ImpactSummaryOut(Schema):
    """Counts for a quick impact read."""

    upstream_node_count: int
    downstream_node_count: int
    impacted_node_count: int
    root_source_count: int
    terminal_consumer_count: int


class ImpactOut(Schema):
    """Impact analysis: what feeds the node, what a change to it impacts."""

    node: NodeOut
    upstream: TraversalOut
    downstream: TraversalOut
    root_sources: list[NodeOut]
    terminal_consumers: list[NodeOut]
    summary: ImpactSummaryOut


class GraphNodeView(Schema):
    """Renderable graph node (dashboard ``GraphNode`` contract)."""

    id: str
    label: str
    type: str
    data: dict[str, Any]


class GraphEdgeView(Schema):
    """Renderable graph edge (dashboard ``GraphEdge`` contract)."""

    id: str
    source: str
    target: str
    label: str


class GraphViewOut(Schema):
    """Renderable subgraph around a root node."""

    root_urn: str
    depth: int
    nodes: list[GraphNodeView]
    edges: list[GraphEdgeView]


# ── Serialization helpers ────────────────────────────────────────────────────


def node_to_out(node: LineageNode) -> NodeOut:
    return NodeOut(
        id=str(node.id),
        urn=node.urn,
        name=node.name,
        node_type=node.node_type,
        description=node.description,
        metadata=dict(node.metadata),
        created_at=node.created_at,
        updated_at=node.updated_at,
    )


def edge_to_out(edge: LineageEdge) -> EdgeOut:
    return EdgeOut(
        id=str(edge.id),
        source_urn=edge.source.urn,
        target_urn=edge.target.urn,
        edge_type=edge.edge_type,
        origin=edge.origin,
        emission_count=edge.emission_count,
        last_emitted_at=edge.last_emitted_at,
        metadata=dict(edge.metadata),
    )


def node_at_depth_to_out(item: NodeAtDepth) -> NodeAtDepthOut:
    out = node_to_out(item.node)
    return NodeAtDepthOut(**out.model_dump(), depth=item.depth)


def traversal_to_out(result: TraversalResult) -> TraversalOut:
    return TraversalOut(
        root=node_to_out(result.root),
        direction=result.direction,
        max_depth=result.max_depth,
        node_count=len(result.nodes),
        edge_count=len(result.edges),
        nodes=[node_at_depth_to_out(item) for item in result.nodes],
        edges=[edge_to_out(edge) for edge in result.edges],
    )


def impact_to_out(report: ImpactReport) -> ImpactOut:
    return ImpactOut(
        node=node_to_out(report.node),
        upstream=traversal_to_out(report.upstream),
        downstream=traversal_to_out(report.downstream),
        root_sources=[node_to_out(node) for node in report.root_sources],
        terminal_consumers=[node_to_out(node) for node in report.terminal_consumers],
        summary=ImpactSummaryOut(
            upstream_node_count=len(report.upstream.nodes),
            downstream_node_count=len(report.downstream.nodes),
            impacted_node_count=report.impacted_node_count,
            root_source_count=len(report.root_sources),
            terminal_consumer_count=len(report.terminal_consumers),
        ),
    )


def subgraph_to_out(result: SubgraphResult) -> GraphViewOut:
    return GraphViewOut(
        root_urn=result.root.urn,
        depth=result.depth,
        nodes=[
            GraphNodeView(
                id=item.node.urn,
                label=item.node.name,
                type=item.node.node_type,
                data={
                    "urn": item.node.urn,
                    "name": item.node.name,
                    "node_type": item.node.node_type,
                    "description": item.node.description,
                    "depth": item.depth,
                },
            )
            for item in result.nodes
        ],
        edges=[
            GraphEdgeView(
                id=str(edge.id),
                source=edge.source.urn,
                target=edge.target.urn,
                label=edge.edge_type,
            )
            for edge in result.edges
        ],
    )
