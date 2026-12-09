"""
Ingestion API Endpoints.

Provides REST endpoints for managing Airbyte source/destination provisioning
and data ingestion operations.
"""

from __future__ import annotations

import logging
from typing import Any

from ninja import Field, Query, Router, Schema
from ninja.errors import HttpError

from admin.common.messages import get_message
from apps.core.api_utils import apply_policy, run_async
from apps.core.config import get_settings
from apps.core.middleware import get_tenant_id
from apps.core.security.auth import require_permission
from apps.discovery.models import Source
from apps.ingestion.lib.readings_analytics import (
    latest_per_sensor_metric,
    sync_sensor_readings,
    window_stats,
)
from apps.ingestion.lib.readings_analytics import (
    rollup as rollup_readings,
)
from apps.ingestion.lib.sensor_store import SensorStoreUnavailable

logger = logging.getLogger(__name__)
settings = get_settings()

ingestion_router = Router(tags=["ingestion"], auth=require_permission("read:*"))


# =============================================================================
# Schemas
# =============================================================================


class ConnectSourceRequest(Schema):
    """Request to provision an Airbyte source connector."""

    source_id: str = Field(..., description="Voyant source ID from discovery")
    source_definition_id: str = Field(
        ..., description="Airbyte source definition (connector) ID"
    )
    connection_config: dict[str, Any] = Field(
        ..., description="Source-specific configuration (host, port, auth, etc.)"
    )
    destination_definition_id: str | None = Field(
        None, description="Optional Airbyte destination definition ID"
    )
    destination_config: dict[str, Any] | None = Field(
        None, description="Optional destination-specific configuration"
    )


class ConnectSourceResponse(Schema):
    """Response after provisioning an Airbyte source."""

    source_id: str
    airbyte_source_id: str
    status: str
    airbyte_destination_id: str | None = None
    destination_status: str | None = None


class ProvisionDestinationRequest(Schema):
    """Request to provision an Airbyte destination connector."""

    workspace_id: str = Field("default", description="Airbyte workspace / tenant ID")
    destination_definition_id: str = Field(
        ..., description="Airbyte destination definition ID"
    )
    name: str = Field(..., description="Human-readable destination name")
    connection_config: dict[str, Any] = Field(
        ..., description="Destination-specific configuration"
    )


class ProvisionDestinationResponse(Schema):
    """Response after provisioning an Airbyte destination."""

    destination_id: str
    name: str
    workspace_id: str
    destination_definition_id: str
    status: str


# =============================================================================
# Endpoints
# =============================================================================


@ingestion_router.post(
    "/connect",
    response=ConnectSourceResponse,
    auth=require_permission("write:sources"),
)
def connect_source(request, payload: ConnectSourceRequest):
    """
    Provision an Airbyte source (and optionally a destination) for a Voyant source.

    This endpoint wires the Airbyte connect/provision flow:
    1. Validates the source exists and belongs to the tenant.
    2. Provisions the Airbyte source connector.
    3. Optionally provisions a destination and creates a connection.
    4. Updates the Source status to 'connected'.
    """
    tenant_id = get_tenant_id(request)

    # Validate source exists and belongs to this tenant
    source = Source.objects.filter(id=payload.source_id).first()
    if not source:
        raise HttpError(
            404, get_message("ERR_SOURCE_NOT_FOUND", source_id=payload.source_id)
        )
    if source.tenant_id != tenant_id:
        raise HttpError(403, get_message("ERR_ACCESS_DENIED"))

    apply_policy(
        "connect_source",
        f"voyant connect source_id={payload.source_id}",
        {"source_id": payload.source_id, "tenant_id": tenant_id},
    )

    try:
        from apps.ingestion.lib.airbyte_client import get_airbyte_client

        client = get_airbyte_client()

        # Provision the source
        source_result = run_async(
            client.connect_source,
            workspace_id=tenant_id,
            source_definition_id=payload.source_definition_id,
            name=source.name,
            connection_config=payload.connection_config,
        )

        airbyte_source_id = source_result.get("source_id", "")

        response = ConnectSourceResponse(
            source_id=payload.source_id,
            airbyte_source_id=airbyte_source_id,
            status="connected",
        )

        # Optionally provision destination
        if payload.destination_definition_id:
            dest_config = payload.destination_config or {}
            dest_result = run_async(
                client.provision_destination,
                workspace_id=tenant_id,
                destination_definition_id=payload.destination_definition_id,
                name=f"dest-{source.name}",
                connection_config=dest_config,
            )
            response.airbyte_destination_id = dest_result.get("destination_id", "")
            response.destination_status = "provisioned"

        # Update source status
        source.status = "connected"
        source.save(update_fields=["status"])

        logger.info(
            f"Source {payload.source_id} connected via Airbyte: "
            f"airbyte_source_id={airbyte_source_id}"
        )

        return response

    except Exception as exc:
        logger.exception(f"Failed to connect source {payload.source_id}")
        source.status = "error"
        source.save(update_fields=["status"])
        raise HttpError(500, get_message("ERR_SYSTEM", error=str(exc))) from exc


@ingestion_router.post(
    "/provision-destination",
    response=ProvisionDestinationResponse,
    auth=require_permission("write:sources"),
)
def provision_destination(request, payload: ProvisionDestinationRequest):
    """
    Provision a standalone Airbyte destination connector.

    Creates a destination in Airbyte (e.g. DuckDB, Postgres) that can be
    used as a target for data synchronization connections.
    """
    tenant_id = get_tenant_id(request)

    apply_policy(
        "provision_destination",
        f"voyant provision destination name={payload.name}",
        {"tenant_id": tenant_id},
    )

    try:
        from apps.ingestion.lib.airbyte_client import get_airbyte_client

        client = get_airbyte_client()

        result = run_async(
            client.provision_destination,
            workspace_id=payload.workspace_id,
            destination_definition_id=payload.destination_definition_id,
            name=payload.name,
            connection_config=payload.connection_config,
        )

        return ProvisionDestinationResponse(
            destination_id=result.get("destination_id", ""),
            name=result.get("name", payload.name),
            workspace_id=result.get("workspace_id", payload.workspace_id),
            destination_definition_id=result.get(
                "destination_definition_id", payload.destination_definition_id
            ),
            status=result.get("status", "provisioned"),
        )

    except Exception as exc:
        logger.exception("Failed to provision destination")
        raise HttpError(500, get_message("ERR_SYSTEM", error=str(exc))) from exc


# =============================================================================
# Sensor readings analytics (SensorReading -> DuckDB `sensor_readings`)
# =============================================================================


def _iso(value: Any) -> Any:
    """Serialize datetimes to ISO-8601 for JSON responses."""
    return value.isoformat() if hasattr(value, "isoformat") else value


def _rows_out(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [{k: _iso(v) for k, v in row.items()} for row in rows]


@ingestion_router.post(
    "/readings/sync",
    auth=require_permission("write:sources"),
)
def sync_readings_to_duckdb(request, payload: dict[str, Any] | None = None):
    """
    Export SensorReading rows from the sensors store (Postgres) into DuckDB.

    Payload (optional): ``{"since": ISO-8601, "until": ISO-8601,
    "sensor_external_ids": [str, ...]}``. The export is idempotent on
    (sensor_external_id, ts, metric). Returns real row counts written.
    """
    params = payload or {}
    try:
        result = sync_sensor_readings(
            since=params.get("since"),
            until=params.get("until"),
            sensor_external_ids=params.get("sensor_external_ids"),
        )
    except SensorStoreUnavailable as exc:
        raise HttpError(503, str(exc))
    except (TypeError, ValueError) as exc:
        raise HttpError(400, str(exc))
    return result


@ingestion_router.get("/readings/latest")
def readings_latest(
    request,
    sensor_external_id: str | None = None,
    metric: str | None = None,
):
    """Latest exported value per (sensor, metric) from the DuckDB analytics table."""
    rows = latest_per_sensor_metric(
        sensor_external_ids=[sensor_external_id] if sensor_external_id else None,
        metrics=[metric] if metric else None,
    )
    return {"count": len(rows), "latest": _rows_out(rows)}


@ingestion_router.get("/readings/stats")
def readings_stats(
    request,
    ts_from: str = Query(..., alias="from"),
    ts_to: str = Query(..., alias="to"),
    sensor_external_id: str | None = None,
    metric: str | None = None,
):
    """Min/avg/max per (sensor, metric) over the window [from, to) (UTC)."""
    try:
        rows = window_stats(
            start=ts_from,
            end=ts_to,
            sensor_external_ids=[sensor_external_id] if sensor_external_id else None,
            metrics=[metric] if metric else None,
        )
    except (TypeError, ValueError) as exc:
        raise HttpError(400, str(exc))
    return {"from": ts_from, "to": ts_to, "count": len(rows), "stats": _rows_out(rows)}


@ingestion_router.get("/readings/rollup")
def readings_rollup(
    request,
    ts_from: str = Query(..., alias="from"),
    ts_to: str = Query(..., alias="to"),
    granularity: str = "hour",
    sensor_external_id: str | None = None,
    metric: str | None = None,
):
    """Hourly or daily rollups per (sensor, metric) over [from, to) (UTC)."""
    try:
        rows = rollup_readings(
            start=ts_from,
            end=ts_to,
            granularity=granularity,
            sensor_external_ids=[sensor_external_id] if sensor_external_id else None,
            metrics=[metric] if metric else None,
        )
    except ValueError as exc:
        raise HttpError(400, str(exc))
    return {
        "from": ts_from,
        "to": ts_to,
        "granularity": granularity,
        "count": len(rows),
        "rollup": _rows_out(rows),
    }
