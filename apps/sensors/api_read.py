"""Read and management API for the sensor capture module.

Query endpoints (sensor detail and listing, reading windows, latest values
per metric) plus device token rotation. These operations are registered onto
the shared ``sensors_router`` created in apps.sensors.api_ingest: django-ninja
serves one view per path, so every method on a shared path must be registered
on the same router.
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Literal

from ninja import Query, Schema

from apps.core.middleware import get_tenant_id
from apps.core.security.auth import require_permission
from apps.sensors.api_ingest import get_sensor_or_404, sensors_router
from apps.sensors.models import Sensor, SensorReading
from apps.sensors.schemas import (
    ReadingOut,
    RotateTokenOut,
    SensorOut,
    sensor_to_out,
)
from apps.sensors.services import rotate_token

MAX_QUERY_LIMIT = 10000
MAX_LIST_LIMIT = 1000

StatusLiteral = Literal["active", "inactive", "calibrating", "decommissioned"]


class ReadingWindowOut(Schema):
    """Reading window query result, newest first."""

    sensor: str
    count: int
    readings: list[ReadingOut]


class LatestReadingsOut(Schema):
    """Latest value per metric for a device."""

    sensor: str
    latest: list[ReadingOut]


def _as_utc(value: datetime) -> datetime:
    """Normalize a datetime to UTC (naive values are treated as UTC)."""
    if value.tzinfo is None:
        return value.replace(tzinfo=UTC)
    return value


# ── Sensor listing and detail ───────────────────────────────────────────────


@sensors_router.get("", response=list[SensorOut], auth=require_permission("read:*"))
def list_sensors(
    request,
    farm_ref: str | None = None,
    section_ref: str | None = None,
    sensor_type: str | None = None,
    status: StatusLiteral | None = None,
    limit: int = Query(100, ge=1, le=MAX_LIST_LIMIT),
):
    """List sensors of the caller's tenant, optionally filtered."""
    qs = Sensor.objects.filter(tenant_id=get_tenant_id(request))
    if farm_ref is not None:
        qs = qs.filter(farm_ref=farm_ref)
    if section_ref is not None:
        qs = qs.filter(section_ref=section_ref)
    if sensor_type is not None:
        qs = qs.filter(sensor_type__code=sensor_type)
    if status is not None:
        qs = qs.filter(status=status)
    return [sensor_to_out(sensor) for sensor in qs.select_related("sensor_type")[:limit]]


@sensors_router.get("/{external_id}", response=SensorOut, auth=require_permission("read:*"))
def get_sensor_detail(request, external_id: str):
    """Sensor detail including ``last_seen_at``."""
    sensor = get_sensor_or_404(external_id, tenant_id=get_tenant_id(request))
    return sensor_to_out(sensor)


# ── Readings ────────────────────────────────────────────────────────────────


@sensors_router.get(
    "/{external_id}/readings", response=ReadingWindowOut, auth=require_permission("read:*")
)
def list_readings(
    request,
    external_id: str,
    from_: datetime | None = Query(None, alias="from"),
    to: datetime | None = None,
    metric: str | None = None,
    limit: int = Query(100, ge=1, le=MAX_QUERY_LIMIT),
):
    """Query a reading window for a device, newest first."""
    sensor = get_sensor_or_404(external_id, tenant_id=get_tenant_id(request))
    qs = SensorReading.objects.filter(sensor=sensor)
    if from_ is not None:
        qs = qs.filter(ts__gte=_as_utc(from_))
    if to is not None:
        qs = qs.filter(ts__lte=_as_utc(to))
    if metric is not None:
        qs = qs.filter(metric=metric)
    readings = list(qs.order_by("-ts")[:limit])
    return ReadingWindowOut(
        sensor=sensor.external_id,
        count=len(readings),
        readings=[
            ReadingOut(
                ts=reading.ts.isoformat(),
                metric=reading.metric,
                value=reading.value,
                quality=reading.quality,
            )
            for reading in readings
        ],
    )


@sensors_router.get(
    "/{external_id}/readings/latest",
    response=LatestReadingsOut,
    auth=require_permission("read:*"),
)
def list_latest_readings(request, external_id: str):
    """Latest value per metric for a device, newest measurement first."""
    sensor = get_sensor_or_404(external_id, tenant_id=get_tenant_id(request))
    metrics = (
        SensorReading.objects.filter(sensor=sensor)
        .values_list("metric", flat=True)
        .distinct()
    )
    readings = []
    for metric in metrics:
        reading = (
            SensorReading.objects.filter(sensor=sensor, metric=metric)
            .order_by("-ts")
            .first()
        )
        if reading is not None:
            readings.append(reading)
    readings.sort(key=lambda reading: reading.ts, reverse=True)
    return LatestReadingsOut(
        sensor=sensor.external_id,
        latest=[
            ReadingOut(
                ts=reading.ts.isoformat(),
                metric=reading.metric,
                value=reading.value,
                quality=reading.quality,
            )
            for reading in readings
        ],
    )


# ── Device token rotation ───────────────────────────────────────────────────


@sensors_router.post(
    "/{external_id}/rotate-token",
    response=RotateTokenOut,
    auth=require_permission("write:sensors"),
)
def rotate_sensor_token(request, external_id: str):
    """Rotate the device token; the new plaintext token is returned once."""
    sensor = get_sensor_or_404(external_id, tenant_id=get_tenant_id(request))
    token = rotate_token(sensor=sensor)
    return RotateTokenOut(external_id=sensor.external_id, device_token=token)
