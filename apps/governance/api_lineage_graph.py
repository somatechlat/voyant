"""Lineage graph endpoints (GOV-F-009)."""

from __future__ import annotations

from apps.core.api_utils import auth_guard
from apps.core.middleware import get_tenant_id
from apps.governance.api_base import governance_router
from apps.governance.schemas import (
    LineageGraphEdge,
    LineageGraphNode,
    LineageGraphResponse,
)

# ---------------------------------------------------------------------------
# Lineage Graph (GOV-F-009)
# ---------------------------------------------------------------------------


@governance_router.get(
    "/lineage-graph",
    response=LineageGraphResponse,
    auth=auth_guard,
)
def get_lineage_graph(request, node_id: str | None = None, depth: int = 3):
    """Get the lineage graph, optionally centered on a specific node.

    Returns upstream/downstream relationships from the in-memory lineage
    graph for the current tenant.
    """
    from apps.governance.lib.lineage import get_lineage_graph

    tenant_id = get_tenant_id(request)
    graph = get_lineage_graph()

    if node_id:
        # Get upstream and downstream for the specific node
        upstream_ids = graph.get_upstream(node_id, depth=depth)
        downstream_ids = graph.get_downstream(node_id, depth=depth)
        relevant_ids = set(upstream_ids) | set(downstream_ids) | {node_id}

        nodes = []
        edges = []
        for nid in relevant_ids:
            n = graph.get_node(nid)
            if n:
                nodes.append(
                    LineageGraphNode(
                        id=n.node_id,
                        type=n.node_type.value,
                        name=n.name,
                    )
                )
            for e in graph.get_edges_for_node(nid):
                if e.source_id in relevant_ids and e.target_id in relevant_ids:
                    edges.append(
                        LineageGraphEdge(
                            source=e.source_id,
                            target=e.target_id,
                            type=e.edge_type.value,
                        )
                    )

        # Deduplicate edges
        seen = set()
        unique_edges = []
        for e in edges:
            key = (e.source, e.target, e.type)
            if key not in seen:
                seen.add(key)
                unique_edges.append(e)

        return LineageGraphResponse(
            nodes=nodes,
            edges=unique_edges,
            stats={"node_count": len(nodes), "edge_count": len(unique_edges)},
        )

    # Return full tenant graph
    data = graph.to_json(tenant_id=tenant_id, include_properties=False)
    return LineageGraphResponse(
        nodes=[
            LineageGraphNode(id=n["id"], type=n["type"], name=n["name"])
            for n in data["nodes"]
        ],
        edges=[
            LineageGraphEdge(source=e["source"], target=e["target"], type=e["type"])
            for e in data["edges"]
        ],
        stats=data.get("stats", {"node_count": 0, "edge_count": 0}),
    )
