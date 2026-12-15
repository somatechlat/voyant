"""Impact analysis over the computed lineage graph.

Answers the two questions the V4.1 deep-dive (Part D, D10) makes first-class:

* **What feeds X?** — the full upstream closure, plus the origin assets nothing
  further feeds (``root_sources``): the places a change would have to start.
* **What changes if X changes?** — the full downstream closure, plus the
  terminal consumers (``terminal_consumers``): applications and end assets that
  would observe the change.

Terminal sets are computed over the *whole* tenant graph: a listed root source
has nothing feeding it anywhere, and a listed terminal consumer feeds nothing
anywhere. Both are subsets of the returned closures — when ``max_depth``
truncates a closure before its ends, those sets can legitimately be empty
instead of guessing beyond the traversal.
"""

from __future__ import annotations

from dataclasses import dataclass

from apps.lineage.graph import LineageGraphService, TraversalResult
from apps.lineage.models import LineageNode


@dataclass(frozen=True)
class ImpactReport:
    """Full impact analysis for one node."""

    node: LineageNode
    upstream: TraversalResult
    downstream: TraversalResult
    root_sources: list[LineageNode]
    terminal_consumers: list[LineageNode]

    @property
    def impacted_node_count(self) -> int:
        """Number of downstream nodes impacted (excludes the analyzed node)."""
        return len(self.downstream.nodes) - 1


class ImpactAnalyzer:
    """Tenant-scoped impact analysis over the persisted lineage graph.

    Args:
        tenant_id: Tenant whose graph is analyzed (hard scope on every query).
        realm: Optional RBAC realm scoping, passed through to the graph service.
    """

    def __init__(self, tenant_id: str, realm: str | None = None) -> None:
        self.graph = LineageGraphService(tenant_id=tenant_id, realm=realm)

    def analyze(self, urn: str, max_depth: int | None = None) -> ImpactReport:
        """Compute the upstream/downstream impact of a change to ``urn``.

        Args:
            urn: Node to analyze (must exist in this tenant).
            max_depth: Optional hop limit applied to both closures; terminal
                sets are still computed against the whole graph.

        Raises:
            InvalidLineageUrn: If ``urn`` is malformed.
            LineageNodeNotFound: If ``urn`` is absent from this tenant.
            LineageGraphTooLarge: If either closure exceeds the node budget.
        """
        node = self.graph.get_node(urn)
        upstream = self.graph.ancestors(urn, max_depth)
        downstream = self.graph.descendants(urn, max_depth)
        root_sources = self.graph.origin_nodes([item.node for item in upstream.nodes])
        terminal_consumers = self.graph.terminal_nodes(
            [item.node for item in downstream.nodes]
        )
        return ImpactReport(
            node=node,
            upstream=upstream,
            downstream=downstream,
            root_sources=root_sources,
            terminal_consumers=terminal_consumers,
        )
