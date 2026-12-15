"""REST API (Django Ninja) for querying computed data lineage.

Read-only surface over the lineage computed by construction through
``apps.lineage.emitter``: node lookup, upstream/downstream traversal, impact
analysis and a renderable graph view. Every endpoint is tenant-scoped from the
caller's ``X-Tenant-ID`` header (required, fail-closed) and returns 404 for
nodes outside the caller's tenant — never another tenant's data.
"""

from __future__ import annotations

import functools
from typing import Literal

from ninja import Query, Router
from ninja.errors import HttpError

from apps.core.security.auth import require_permission
from apps.lineage.errors import (
    CrossTenantLineage,
    LineageError,
    LineageNodeNotFound,
)
from apps.lineage.graph import MAX_TRAVERSAL_DEPTH, LineageGraphService
from apps.lineage.impact import ImpactAnalyzer
from apps.lineage.schemas import (
    GraphViewOut,
    ImpactOut,
    NodeOut,
    TraversalOut,
    impact_to_out,
    node_to_out,
    subgraph_to_out,
    traversal_to_out,
)

lineage_router = Router(tags=["lineage"], auth=require_permission("read:*"))

MAX_LIST_LIMIT = 1000

NodeTypeLiteral = Literal["dataset", "object", "action", "app"]


def _to_http_error(exc: LineageError) -> HttpError:
    """Map domain failures to HTTP statuses (404/403/400, no silent paths)."""
    if isinstance(exc, LineageNodeNotFound):
        return HttpError(404, str(exc))
    if isinstance(exc, CrossTenantLineage):
        return HttpError(403, str(exc))
    return HttpError(400, str(exc))


def _map_errors(func):
    """Translate LineageError subclasses raised inside a route to HttpError."""

    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        try:
            return func(*args, **kwargs)
        except LineageError as exc:
            raise _to_http_error(exc) from exc

    return wrapper


def _tenant_id(request) -> str:
    """Return the caller's tenant from the ``X-Tenant-ID`` header (fail-closed).

    The caller's tenant identity is stated explicitly, following the platform
    convention (search, sensors, scraper): a missing or blank header is
    rejected instead of being silently assigned to a shared default tenant.
    The claim is then bound to the authenticated principal (JWT tenant claim)
    per :mod:`apps.core.security.tenant_binding` — a mismatched header raises
    403, and an identity-less tenant claim raises 403 under enforcement.
    """
    tenant_id = (request.headers.get("X-Tenant-ID") or "").strip()
    if not tenant_id:
        raise HttpError(400, "X-Tenant-ID header is required")
    from apps.core.security.tenant_binding import resolve_request_tenant

    return resolve_request_tenant(request)


@lineage_router.get("", response=list[NodeOut])
@_map_errors
def list_nodes(
    request,
    node_type: NodeTypeLiteral | None = None,
    limit: int = Query(100, ge=1, le=MAX_LIST_LIMIT),
):
    """List lineage nodes of the caller's tenant, ordered by URN."""
    service = LineageGraphService(tenant_id=_tenant_id(request))
    return [node_to_out(node) for node in service.list_nodes(node_type=node_type, limit=limit)]


@lineage_router.get("/{urn}", response=NodeOut)
@_map_errors
def get_node(request, urn: str):
    """Node detail; 404 when the node is absent from the caller's tenant."""
    service = LineageGraphService(tenant_id=_tenant_id(request))
    return node_to_out(service.get_node(urn))


@lineage_router.get(
    "/{urn}/upstream", response=TraversalOut
)
@_map_errors
def get_upstream(
    request,
    urn: str,
    max_depth: int | None = Query(None, ge=1, le=MAX_TRAVERSAL_DEPTH),
):
    """Ancestors: everything upstream of the node (what feeds it)."""
    service = LineageGraphService(tenant_id=_tenant_id(request))
    return traversal_to_out(service.ancestors(urn, max_depth=max_depth))


@lineage_router.get(
    "/{urn}/downstream", response=TraversalOut
)
@_map_errors
def get_downstream(
    request,
    urn: str,
    max_depth: int | None = Query(None, ge=1, le=MAX_TRAVERSAL_DEPTH),
):
    """Descendants: everything downstream of the node (what it feeds)."""
    service = LineageGraphService(tenant_id=_tenant_id(request))
    return traversal_to_out(service.descendants(urn, max_depth=max_depth))


@lineage_router.get("/{urn}/impact", response=ImpactOut)
@_map_errors
def get_impact(
    request,
    urn: str,
    max_depth: int | None = Query(None, ge=1, le=MAX_TRAVERSAL_DEPTH),
):
    """Impact analysis: what feeds the node and what a change to it impacts."""
    analyzer = ImpactAnalyzer(tenant_id=_tenant_id(request))
    return impact_to_out(analyzer.analyze(urn, max_depth=max_depth))


@lineage_router.get("/{urn}/graph", response=GraphViewOut)
@_map_errors
def get_graph(
    request,
    urn: str,
    depth: int = Query(2, ge=0, le=MAX_TRAVERSAL_DEPTH),
):
    """Renderable subgraph around the node (dashboard graph-view contract)."""
    service = LineageGraphService(tenant_id=_tenant_id(request))
    return subgraph_to_out(service.subgraph(urn, depth=depth))
