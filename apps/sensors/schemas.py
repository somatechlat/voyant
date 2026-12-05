"""Shared Ninja schemas for the sensor capture API."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from ninja import Field, Schema

from apps.sensors.models import Sensor

QualityLiteral = Literal["ok", "suspect", "bad"]


class SensorOut(Schema):
    """Sensor registry entry."""

    id: str
    external_id: str
    name: str
    sensor_type: str
    unit: str
    status: str
    location_lat: float | None = None
    location_lng: float | None = None
    farm_ref: str
    section_ref: str
    metadata: dict[str, Any]
    last_seen_at: str | None = None
    is_active: bool
    tenant_id: str
    created_at: str


class RegisterSensorOut(Schema):
    """Registration response: the sensor plus its device token (returned once)."""

    sensor: SensorOut
    device_token: str


class RotateTokenOut(Schema):
    """Token rotation response: the new device token (returned once)."""

    external_id: str
    device_token: str


class ReadingIn(Schema):
    """A single device push carrying one value per metric."""

    ts: datetime | None = Field(
        None, description="Measurement timestamp (ISO 8601); defaults to receipt time"
    )
    values: dict[str, float] = Field(
        ..., min_length=1, description="Mapping of metric key to measured value"
    )
    quality: QualityLiteral = "ok"


class StoredReadingOut(Schema):
    """One persisted timeseries row."""

    metric: str
    value: float
    ts: str
    quality: str


class StoreReadingsOut(Schema):
    """Result of storing a single push."""

    sensor: str
    count: int
    stored: list[StoredReadingOut]


class ReadingOut(Schema):
    """Queried timeseries row."""

    ts: str
    metric: str
    value: float
    quality: str


def sensor_to_out(sensor: Sensor) -> SensorOut:
    """Map a :class:`Sensor` model instance to its API representation."""
    return SensorOut(
        id=str(sensor.id),
        external_id=sensor.external_id,
        name=sensor.name,
        sensor_type=sensor.sensor_type.code,
        unit=sensor.unit,
        status=sensor.status,
        location_lat=float(sensor.location_lat) if sensor.location_lat is not None else None,
        location_lng=float(sensor.location_lng) if sensor.location_lng is not None else None,
        farm_ref=sensor.farm_ref,
        section_ref=sensor.section_ref,
        metadata=sensor.metadata,
        last_seen_at=sensor.last_seen_at.isoformat() if sensor.last_seen_at else None,
        is_active=sensor.is_active,
        tenant_id=sensor.tenant_id,
        created_at=sensor.created_at.isoformat(),
    )


def reading_to_out(reading) -> StoredReadingOut:
    """Map a :class:`SensorReading` model instance to its API representation."""
    return StoredReadingOut(
        metric=reading.metric,
        value=reading.value,
        ts=reading.ts.isoformat(),
        quality=reading.quality,
    )
