"""Ontology API — Query Engine and Time Travel endpoints (§4.3 / §5.2).

Endpoint functions moved verbatim from apps/ontology/api.py.
"""

from __future__ import annotations

import logging
from typing import Any

from ninja.errors import HttpError

from apps.core.middleware import get_tenant_id
from apps.ontology.api_router import ontology_router
from apps.ontology.schemas import AggregationIn, InterfaceQueryIn

# Same logger name as the pre-split api.py so log output is unchanged.
logger = logging.getLogger("apps.ontology.api")


# ── Ontology Query Engine (§4.3) ────────────────────────────────────────────


def _build_query_filter(filt: dict[str, Any] | None) -> Any:
    """Recursively convert a filter dict into a QueryFilter dataclass."""
    if filt is None:
        return None
    from apps.ontology.query_engine import GeoNearFilter, QueryFilter

    # Branch: AND / OR
    if "AND" in filt:
        children = [_build_query_filter(c) for c in filt["AND"]]
        return QueryFilter(AND=[c for c in children if c is not None])
    if "OR" in filt:
        children = [_build_query_filter(c) for c in filt["OR"]]
        return QueryFilter(OR=[c for c in children if c is not None])

    # Geospatial near()
    if "near" in filt:
        n = filt["near"]
        return QueryFilter(
            near=GeoNearFilter(
                lat=n["lat"],
                lng=n["lng"],
                radius_km=n["radius_km"],
                lat_column=n.get("lat_column", "latitude"),
                lng_column=n.get("lng_column", "longitude"),
            )
        )

    # Leaf filter
    return QueryFilter(
        property=filt.get("property"),
        operator=filt.get("operator"),
        value=filt.get("value"),
    )


@ontology_router.post("/objects/{type_id}/aggregate")
def aggregate_objects(request, type_id: str, payload: AggregationIn):
    """Run an aggregation query against an object type's backing dataset.

    §4.3 ONTOLOGY QUERY ENGINE:
    Translates to ``SELECT group_by, AGG(col) FROM backing_dataset WHERE filter GROUP BY group_by``.
    Supported aggregations: SUM, AVG, COUNT, MIN, MAX, P95, P99.
    """
    from apps.ontology.query_engine import (
        AggregateQueryParams,
        AggregationSpec,
        OntologyQueryEngine,
    )

    tenant_id = get_tenant_id(request)
    try:
        engine = OntologyQueryEngine(tenant_id=tenant_id)
        agg_specs = [
            AggregationSpec(
                property=a["property"],
                function=a["function"],
                alias=a.get("alias", ""),
            )
            for a in payload.aggregations
        ]
        params = AggregateQueryParams(
            group_by=payload.group_by,
            aggregations=agg_specs,
            filter=_build_query_filter(payload.filter),
            having=_build_query_filter(payload.having),
            sort=payload.sort,
            limit=payload.limit,
        )
        result = engine.aggregate_query(type_id, params)
        return {
            "columns": result.columns,
            "rows": result.rows,
            "row_count": result.row_count,
            "truncated": result.truncated,
            "execution_time_ms": result.execution_time_ms,
        }
    except ValueError as exc:
        raise HttpError(400, str(exc))
    except Exception as exc:
        logger.exception("aggregate_objects failed")
        raise HttpError(500, str(exc))


@ontology_router.post("/interfaces/{iface_id}/query")
def query_interface(request, iface_id: str, payload: InterfaceQueryIn):
    """Query objects from all implementing types of an interface.

    §4.3 ONTOLOGY QUERY ENGINE (INTERFACE-BASED QUERY):
    Executes one query per implementing type's backing dataset and merges results.
    Supports geospatial ``near()`` filter and cursor-based pagination.
    """
    from apps.ontology.query_engine import (
        InterfaceQueryParams,
        OntologyQueryEngine,
        PaginationCursor,
    )

    tenant_id = get_tenant_id(request)
    try:
        engine = OntologyQueryEngine(tenant_id=tenant_id)
        cursor = None
        if payload.cursor:
            cursor = PaginationCursor(
                last_pk_value=payload.cursor.get("last_pk_value"),
                last_pk_column=payload.cursor.get("last_pk_column", "id"),
            )
        params = InterfaceQueryParams(
            filter=_build_query_filter(payload.filter),
            sort=payload.sort,
            limit=payload.limit,
            cursor=cursor,
            select=payload.select,
        )
        result = engine.interface_query(iface_id, params)
        return result
    except ValueError as exc:
        raise HttpError(400, str(exc))
    except Exception as exc:
        logger.exception("query_interface failed")
        raise HttpError(500, str(exc))


# ── Time Travel API (§5.2) ──────────────────────────────────────────────────


@ontology_router.get("/datasets/{dataset_id}/versions")
def list_dataset_versions(request, dataset_id: str):
    """List all Iceberg snapshot versions for a dataset.

    §5.2 ICEBERG TABLE MANAGEMENT (TIME TRAVEL):
    Returns the version history from the Iceberg REST catalog, falling
    back to Trino ``$snapshots`` metadata if the catalog is unavailable.
    """
    from apps.ontology.time_travel import TimeTravelService

    tenant_id = get_tenant_id(request)
    try:
        svc = TimeTravelService(tenant_id=tenant_id)
        versions = svc.list_versions(dataset_id)
        return [
            {
                "snapshot_id": v.snapshot_id,
                "timestamp_ms": v.timestamp_ms,
                "timestamp": v.timestamp_iso,
                "operation": v.operation,
                "summary": v.summary,
            }
            for v in versions
        ]
    except Exception as exc:
        logger.exception("list_dataset_versions failed")
        raise HttpError(500, str(exc))


@ontology_router.get("/datasets/{dataset_id}/versions/{version}")
def query_dataset_version(request, dataset_id: str, version: int):
    """Query data as of a specific Iceberg snapshot version.

    §5.2 ICEBERG TABLE MANAGEMENT (TIME TRAVEL):
    Uses ``FOR SYSTEM_VERSION AS OF <snapshot_id>`` syntax to return
    the state of the dataset at the given snapshot.
    """
    from apps.ontology.time_travel import TimeTravelService

    tenant_id = get_tenant_id(request)
    try:
        svc = TimeTravelService(tenant_id=tenant_id)
        result = svc.query_by_version(dataset_id, version)
        return {
            "dataset": result.dataset,
            "version": result.version,
            "columns": result.columns,
            "rows": result.rows,
            "row_count": result.row_count,
            "truncated": result.truncated,
            "execution_time_ms": result.execution_time_ms,
        }
    except Exception as exc:
        logger.exception("query_dataset_version failed")
        raise HttpError(500, str(exc))


@ontology_router.get("/datasets/{dataset_id}/diff")
def diff_dataset_versions(
    request,
    dataset_id: str,
    v1: int,
    v2: int,
):
    """Diff two Iceberg snapshot versions.

    §5.2 ICEBERG TABLE MANAGEMENT (TIME TRAVEL):
    Uses ``CHANGES BETWEEN VERSION v1 AND v2`` syntax to return
    added, removed, and modified rows between the two versions.
    """
    from apps.ontology.time_travel import TimeTravelService

    tenant_id = get_tenant_id(request)
    try:
        svc = TimeTravelService(tenant_id=tenant_id)
        diff = svc.diff_versions(dataset_id, v1, v2)
        return {
            "dataset": diff.dataset,
            "version_from": diff.version_from,
            "version_to": diff.version_to,
            "columns": diff.columns,
            "added": diff.added,
            "removed": diff.removed,
            "modified": diff.modified,
            "added_count": diff.added_count,
            "removed_count": diff.removed_count,
            "modified_count": diff.modified_count,
        }
    except Exception as exc:
        logger.exception("diff_dataset_versions failed")
        raise HttpError(500, str(exc))
