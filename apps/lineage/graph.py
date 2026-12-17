"""Graph query service over persisted computed lineage.

Traverses the tenant's stored lineage graph in the database — nothing is held
in memory between calls (V4.1 deep-dive Part D, D1/D3/D10). Direction follows
the model convention: upstream = "what feeds this node", downstream = "what
this node feeds".

Traversal semantics:

* Breadth-first from the root; a node's reported ``depth`` is its **shortest**
  distance from the root, and cycles are handled by a visited set.
* ``edges`` is the *induced* edge set: every stored edge whose endpoints are both
  in the returned node set, so a renderer can draw the subgraph faithfully.
* ``max_depth`` limits hops (``None`` = unbounded up to the node budget).
* Fail-closed limits: depth beyond :data:`MAX_TRAVERSAL_DEPTH` is rejected, and
  a walk exceeding :data:`MAX_TRAVERSAL_NODES` raises
  :class:`~apps.lineage.errors.LineageGraphTooLarge` instead of silently
  truncating the answer.
"""

from __future__ import annotations

from dataclasses import dataclass

from django.db.models import Q

from apps.lineage.errors import (
    InvalidLineageRequest,
    LineageGraphTooLarge,
    LineageNodeNotFound,
)
from apps.lineage.models import LineageEdge, LineageNode
from apps.lineage.urns import parse_urn

UPSTREAM = "upstream"
DOWNSTREAM = "downstream"

#: Hard ceiling for ``max_depth``/``depth`` parameters.
MAX_TRAVERSAL_DEPTH = 256
#: Node budget for one traversal; exceeding it raises instead of truncating.
MAX_TRAVERSAL_NODES = 25_000


@dataclass(frozen=True)
class NodeAtDepth:
    """A node reached during traversal, with its shortest distance from root."""

    node: LineageNode
    depth: int


@dataclass(frozen=True)
class TraversalResult:
    """Result of an upstream or downstream traversal."""

    root: LineageNode
    direction: str
    max_depth: int | None
    nodes: list[NodeAtDepth]
    edges: list[LineageEdge]


@dataclass(frozen=True)
class SubgraphResult:
    """Neighborhood of a root node: everything within ``depth`` hops either way."""

    root: LineageNode
    depth: int
    nodes: list[NodeAtDepth]
    edges: list[LineageEdge]


class LineageGraphService:
    """Tenant-scoped query surface over the persisted lineage graph.

    Args:
        tenant_id: Tenant whose graph is queried. Every query is scoped to it;
            nodes of other tenants are invisible (fail-closed isolation).
        realm: Optional RBAC realm; when given, rows are scoped by realm too.
    """

    def __init__(self, tenant_id: str, realm: str | None = None) -> None:
        if not tenant_id:
            raise InvalidLineageRequest("lineage queries require a non-empty tenant_id")
        self.tenant_id = tenant_id
        self.realm = realm

    # ── Scoped querysets ────────────────────────────────────────────────────

    def _node_qs(self):
        qs = LineageNode.objects.filter(tenant_id=self.tenant_id)
        if self.realm is not None:
            qs = qs.filter(realm=self.realm)
        return qs

    def _edge_qs(self):
        qs = LineageEdge.objects.filter(tenant_id=self.tenant_id)
        if self.realm is not None:
            qs = qs.filter(realm=self.realm)
        return qs

    # ── Lookup ─────────────────────────────────────────────────────────────

    def get_node(self, urn: str) -> LineageNode:
        """Return the node with ``urn`` in this tenant.

        Raises:
            InvalidLineageUrn: If ``urn`` is malformed.
            LineageNodeNotFound: If no such node exists in this tenant scope
                (also when it exists only for another tenant).
        """
        parse_urn(urn)
        node = self._node_qs().filter(urn=urn).first()
        if node is None:
            raise LineageNodeNotFound(f"lineage node not found: {urn}")
        return node

    def list_nodes(self, node_type: str | None = None, limit: int = 100) -> list[LineageNode]:
        """List nodes in this tenant, ordered by URN (optionally by kind)."""
        if node_type is not None and node_type not in LineageNode.NodeType.values:
            raise InvalidLineageRequest(f"unknown lineage node type {node_type!r}")
        if limit < 1:
            raise InvalidLineageRequest("limit must be >= 1")
        qs = self._node_qs()
        if node_type is not None:
            qs = qs.filter(node_type=node_type)
        return list(qs.order_by("urn")[:limit])

    # ── Traversal ──────────────────────────────────────────────────────────

    def ancestors(self, urn: str, max_depth: int | None = None) -> TraversalResult:
        """Everything upstream of ``urn``: what feeds it (Part D, D10)."""
        return self._traverse(self.get_node(urn), UPSTREAM, max_depth)

    def descendants(self, urn: str, max_depth: int | None = None) -> TraversalResult:
        """Everything downstream of ``urn``: what it feeds / what is impacted."""
        return self._traverse(self.get_node(urn), DOWNSTREAM, max_depth)

    def subgraph(self, urn: str, depth: int = 2) -> SubgraphResult:
        """Induced subgraph of the ``depth``-hop neighborhood around ``urn``.

        The node set is everything reachable within ``depth`` hops upstream or
        downstream; the edge set is induced over that set (including edges that
        skip the root), so the result renders as a faithful local graph view.
        """
        root = self.get_node(urn)
        _validate_depth(depth, allow_zero=True)
        visited: dict[str, NodeAtDepth] = {root.id: NodeAtDepth(node=root, depth=0)}
        frontier = [root.id]
        level = 0
        while frontier and level < depth:
            level += 1
            frontier = self._expand(visited, frontier, level, both=True)
        nodes = sorted(visited.values(), key=lambda item: (item.depth, item.node.urn))
        edges = self._induced_edges(list(visited.keys()))
        return SubgraphResult(root=root, depth=depth, nodes=nodes, edges=edges)

    # ── Terminal sets (used by impact analysis) ─────────────────────────────

    def origin_nodes(self, nodes: list[LineageNode]) -> list[LineageNode]:
        """Subset of ``nodes`` that nothing feeds anywhere in the tenant graph."""
        return self._terminal_filter(nodes, upstream=True)

    def terminal_nodes(self, nodes: list[LineageNode]) -> list[LineageNode]:
        """Subset of ``nodes`` that feed nothing anywhere in the tenant graph."""
        return self._terminal_filter(nodes, upstream=False)

    def _terminal_filter(self, nodes: list[LineageNode], *, upstream: bool) -> list[LineageNode]:
        ids = [node.id for node in nodes]
        if not ids:
            return []
        qs = (
            self._edge_qs().filter(target_id__in=ids)
            if upstream
            else self._edge_qs().filter(source_id__in=ids)
        )
        connected = set(qs.values_list("target_id" if upstream else "source_id", flat=True))
        return sorted(
            (node for node in nodes if node.id not in connected),
            key=lambda node: node.urn,
        )

    # ── Internals ──────────────────────────────────────────────────────────

    def _traverse(
        self, root: LineageNode, direction: str, max_depth: int | None
    ) -> TraversalResult:
        _validate_depth(max_depth, allow_zero=False)
        visited: dict[str, NodeAtDepth] = {root.id: NodeAtDepth(node=root, depth=0)}
        frontier = [root.id]
        level = 0
        while frontier and (max_depth is None or level < max_depth):
            level += 1
            frontier = self._expand(visited, frontier, level, both=False, direction=direction)
        nodes = sorted(visited.values(), key=lambda item: (item.depth, item.node.urn))
        edges = self._induced_edges(list(visited.keys()))
        return TraversalResult(
            root=root, direction=direction, max_depth=max_depth, nodes=nodes, edges=edges
        )

    def _expand(
        self,
        visited: dict[str, NodeAtDepth],
        frontier: list,
        level: int,
        *,
        both: bool,
        direction: str = DOWNSTREAM,
    ) -> list:
        """One BFS level; returns the next frontier of newly visited node ids."""
        outgoing = both or direction == DOWNSTREAM
        incoming = both or direction == UPSTREAM
        edges = LineageEdge.objects.filter(tenant_id=self.tenant_id)
        if self.realm is not None:
            edges = edges.filter(realm=self.realm)
        if outgoing and incoming:
            edges = edges.filter(Q(source_id__in=frontier) | Q(target_id__in=frontier))
        elif outgoing:
            edges = edges.filter(source_id__in=frontier)
        else:
            edges = edges.filter(target_id__in=frontier)
        edges = edges.select_related("source", "target")
        next_frontier: list = []
        for edge in edges:
            for node in (edge.source, edge.target):
                if node.id in visited:
                    continue
                visited[node.id] = NodeAtDepth(node=node, depth=level)
                next_frontier.append(node.id)
                if len(visited) > MAX_TRAVERSAL_NODES:
                    raise LineageGraphTooLarge(
                        f"lineage traversal exceeded the {MAX_TRAVERSAL_NODES}-node "
                        "budget; narrow the request with max_depth"
                    )
        return next_frontier

    def _induced_edges(self, node_ids: list) -> list[LineageEdge]:
        if len(node_ids) < 2:
            return []
        qs = self._edge_qs().filter(source_id__in=node_ids, target_id__in=node_ids)
        return list(
            qs.select_related("source", "target").order_by(
                "source__urn", "target__urn", "edge_type"
            )
        )


def _validate_depth(depth: int | None, *, allow_zero: bool) -> None:
    if depth is None:
        return
    if not isinstance(depth, int) or isinstance(depth, bool):
        raise InvalidLineageRequest("traversal depth must be an integer")
    minimum = 0 if allow_zero else 1
    if depth < minimum or depth > MAX_TRAVERSAL_DEPTH:
        raise InvalidLineageRequest(
            f"traversal depth must be between {minimum} and {MAX_TRAVERSAL_DEPTH}, got {depth}"
        )
