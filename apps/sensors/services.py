"""Write path for the sensor capture module.

All device pushes funnel through :func:`store_reading`; device provisioning
goes through :func:`register_sensor` and :func:`rotate_token`. The plaintext
device token exists only in the return value of the two provisioning
functions and is never persisted.
"""

from __future__ import annotations

import math
from datetime import UTC, datetime

from django.db import transaction
from django.utils import timezone

from apps.sensors import auth
from apps.sensors.models import (
    Sensor,
    SensorIngestEvent,
    SensorReading,
    SensorType,
)

METRIC_KEY_MAX_LENGTH = 128


class SensorValidationError(ValueError):
    """Raised when ingest or registration input is invalid."""


class SensorConflictError(ValueError):
    """Raised when a registration conflicts with an existing sensor."""


def register_sensor(
    *,
    tenant_id: str,
    external_id: str,
    name: str,
    sensor_type: str,
    unit: str | None = None,
    location_lat: float | None = None,
    location_lng: float | None = None,
    farm_ref: str = "",
    section_ref: str = "",
    metadata: dict | None = None,
    realm: str = "",
) -> tuple[Sensor, str]:
    """
    Register a device and generate its ingest token exactly once.

    Args:
        tenant_id: Owning tenant identifier.
        external_id: Device hardware/EUI identifier (globally unique).
        name: Human-readable device name.
        sensor_type: ``SensorType`` catalog code.
        unit: Unit of measure; defaults to the sensor type unit.
        location_lat: Latitude of the device (WGS84).
        location_lng: Longitude of the device (WGS84).
        farm_ref: External SomaFood farm identifier (decoupled reference).
        section_ref: External SomaFood section identifier (decoupled reference).
        metadata: Arbitrary device metadata.
        realm: RBAC realm for isolation — the caller's stated realm claim
            (never invented; blank is refused).

    Returns:
        The created sensor and the plaintext device token (returned once).

    Raises:
        SensorValidationError: If the sensor type code is unknown, input is
            invalid, or the caller states no realm identity.
        SensorConflictError: If a sensor with ``external_id`` already exists.
    """
    # VOY-ARCH-LAW-00 §7 (no fallbacks): a realm is never invented — the realm
    # scopes every read of the device and its readings, so a device is never
    # registered into an unclaimed realm.
    if not (realm or "").strip():
        raise SensorValidationError(
            "register_sensor: realm identity required — state the caller's "
            "realm claim; a realm is never invented and a device is never "
            "registered into an unclaimed realm"
        )
    if not external_id or not external_id.strip():
        raise SensorValidationError("external_id must not be empty")
    if not name or not name.strip():
        raise SensorValidationError("name must not be empty")

    try:
        stype = SensorType.objects.get(code=sensor_type)
    except SensorType.DoesNotExist:
        raise SensorValidationError(f"Unknown sensor type: {sensor_type!r}") from None

    if Sensor.objects.filter(external_id=external_id).exists():
        raise SensorConflictError(f"Sensor already registered: {external_id!r}")

    token = auth.generate_device_token()
    sensor = Sensor.objects.create(
        tenant_id=tenant_id,
        realm=realm,
        external_id=external_id,
        name=name,
        sensor_type=stype,
        unit=unit if unit is not None else stype.unit,
        location_lat=location_lat,
        location_lng=location_lng,
        farm_ref=farm_ref,
        section_ref=section_ref,
        metadata=metadata or {},
        auth_token_hash=auth.hash_device_token(token),
    )
    return sensor, token


def rotate_token(*, sensor: Sensor) -> str:
    """
    Replace a device's ingest token with a freshly generated one.

    Args:
        sensor: The device whose token is rotated.

    Returns:
        The new plaintext device token (returned once).
    """
    token = auth.generate_device_token()
    sensor.auth_token_hash = auth.hash_device_token(token)
    sensor.save(update_fields=["auth_token_hash", "updated_at"])
    return token


def store_reading(
    *,
    sensor: Sensor,
    ts: datetime,
    values: dict[str, float],
    quality: str = "ok",
    source_ip: str | None = None,
) -> list[SensorReading]:
    """
    Persist one timeseries row per metric for a single device push.

    Writes the readings, advances ``sensor.last_seen_at`` to the receipt time
    and records a :class:`SensorIngestEvent` audit row in one transaction.

    Args:
        sensor: The device that pushed the readings.
        ts: Measurement timestamp (naive values are treated as UTC).
        values: Mapping of metric key to measured value.
        quality: Quality flag (``ok``, ``suspect`` or ``bad``).
        source_ip: Source IP address of the push (audit only).

    Returns:
        The created reading rows, in ``values`` insertion order.

    Raises:
        SensorValidationError: If values, quality or ts are invalid.
    """
    if not values:
        raise SensorValidationError("values must contain at least one metric")
    valid_qualities = {choice.value for choice in SensorReading.Quality}
    if quality not in valid_qualities:
        raise SensorValidationError(
            f"quality must be one of {sorted(valid_qualities)} (got {quality!r})"
        )

    normalized: dict[str, float] = {}
    for metric, value in values.items():
        if not isinstance(metric, str) or not metric.strip():
            raise SensorValidationError("metric keys must be non-empty strings")
        if len(metric) > METRIC_KEY_MAX_LENGTH:
            raise SensorValidationError(
                f"metric key too long (max {METRIC_KEY_MAX_LENGTH}): {metric!r}"
            )
        try:
            numeric = float(value)
        except (TypeError, ValueError):
            raise SensorValidationError(
                f"value for metric {metric!r} must be numeric (got {value!r})"
            ) from None
        if not math.isfinite(numeric):
            raise SensorValidationError(
                f"value for metric {metric!r} must be finite (got {value!r})"
            )
        normalized[metric] = numeric

    if not isinstance(ts, datetime):
        raise SensorValidationError("ts must be a datetime")
    if timezone.is_naive(ts):
        ts = ts.replace(tzinfo=UTC)

    received_at = timezone.now()
    with transaction.atomic():
        readings = SensorReading.objects.bulk_create(
            [
                SensorReading(
                    tenant_id=sensor.tenant_id,
                    realm=sensor.realm,
                    sensor=sensor,
                    ts=ts,
                    metric=metric,
                    value=value,
                    quality=quality,
                )
                for metric, value in normalized.items()
            ]
        )
        sensor.last_seen_at = received_at
        sensor.save(update_fields=["last_seen_at", "updated_at"])
        SensorIngestEvent.objects.create(
            tenant_id=sensor.tenant_id,
            realm=sensor.realm,
            sensor=sensor,
            payload={
                "external_id": sensor.external_id,
                "ts": ts.isoformat(),
                "values": normalized,
                "quality": quality,
            },
            ip=source_ip,
        )
    return list(readings)
