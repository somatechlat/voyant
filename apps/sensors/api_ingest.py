"""Ingest API for the sensor capture module.

Write-side endpoints: sensor registration, single device pushes and bulk
pushes. Device pushes authenticate with the per-device bearer token
(``Authorization: Bearer <device_token>``); registration and bulk pushes
require the ``write:sensors`` service permission.

The shared ``sensors_router`` also carries the read-side endpoints defined in
apps.sensors.api_read: django-ninja serves one view per path, so every method
on a shared path must be registered on the same router.
"""

from __future__ import annotations

import ipaddress
from datetime import datetime
from typing import Any

from django.db import transaction
from django.http import HttpRequest
from django.utils import timezone
from ninja import Field, Router, Schema
from ninja.errors import HttpError

from apps.core.middleware import get_current_user, get_tenant_id
from apps.core.security.auth import require_permission
from apps.sensors.auth import authenticate_device
from apps.sensors.models import Sensor
from apps.sensors.schemas import (
    QualityLiteral,
    ReadingIn,
    RegisterSensorOut,
    StoredReadingOut,
    StoreReadingsOut,
    reading_to_out,
    sensor_to_out,
)
from apps.sensors.services import (
    SensorConflictError,
    SensorValidationError,
    register_sensor,
    store_reading,
)

sensors_router = Router(tags=["sensors"], auth=require_permission("read:*"))


# ── Helpers ─────────────────────────────────────────────────────────────────


def get_sensor_or_404(external_id: str, tenant_id: str | None = None) -> Sensor:
    """
    Resolve a device by its hardware identifier.

    Args:
        external_id: Device hardware/EUI identifier.
        tenant_id: When given, restrict the lookup to this tenant.

    Returns:
        The matching sensor.

    Raises:
        HttpError 404: If no sensor matches.
    """
    qs = Sensor.objects.filter(external_id=external_id)
    if tenant_id is not None:
        qs = qs.filter(tenant_id=tenant_id)
    sensor = qs.first()
    if sensor is None:
        raise HttpError(404, f"Sensor not found: {external_id}")
    return sensor


def require_device_identity(request: HttpRequest, external_id: str) -> Sensor:
    """
    The device plane's ONE authentication path (VOY-ARCH-LAW-00 / lane P0-E2).

    Resolves the claimed device and verifies the presented per-device token
    against its stored hash — the real ``authenticate_device`` (device-hash
    verification). This is the only code that authenticates a device: the auth
    seam (``RBACMiddleware._resolve_user`` for declared device-auth routes, see
    :mod:`apps.core.security.route_auth`) calls it before tenant binding, and
    the route calls the same function. The verified identity is memoized on the
    request, so exactly one hash verification happens per request — there is
    no second auth mechanism and no fallback chain.

    The verified device carries its own stated claim (``Sensor.tenant_id``):
    the tenant of a device push comes from the authenticated device, never
    from a header and never from an IdP principal (a device is not one).

    Args:
        request: The HTTP request carrying ``Authorization: Bearer <token>``.
        external_id: The device the request claims to act for.

    Returns:
        Sensor: the authenticated device.

    Raises:
        HttpError 401: No token presented, or the token does not match the
            device's hash — named refusal, failing closed.
        HttpError 404: No such device (``get_sensor_or_404``).
    """
    from apps.core.security.route_auth import DEVICE_IDENTITY_REQUEST_ATTR

    cached = getattr(request, DEVICE_IDENTITY_REQUEST_ATTR, None)
    if cached is not None:
        return cached
    sensor = get_sensor_or_404(external_id)
    authenticate_device(request, sensor)
    setattr(request, DEVICE_IDENTITY_REQUEST_ATTR, sensor)
    return sensor


def get_client_ip(request: HttpRequest) -> str | None:
    """Return the validated source IP of the request, or None if not parseable."""
    forwarded = request.headers.get("X-Forwarded-For", "")
    candidate = forwarded.split(",")[0].strip() if forwarded else ""
    if not candidate:
        candidate = request.META.get("REMOTE_ADDR", "") or ""
    try:
        return str(ipaddress.ip_address(candidate))
    except ValueError:
        return None


# ── Registration ────────────────────────────────────────────────────────────


class RegisterSensorIn(Schema):
    """Sensor registration payload."""

    external_id: str = Field(..., min_length=1, max_length=128)
    name: str = Field(..., min_length=1, max_length=255)
    sensor_type: str = Field(
        ..., min_length=1, max_length=64, description="SensorType catalog code"
    )
    unit: str | None = Field(None, max_length=32)
    location_lat: float | None = Field(None, ge=-90, le=90)
    location_lng: float | None = Field(None, ge=-180, le=180)
    farm_ref: str = Field("", max_length=128)
    section_ref: str = Field("", max_length=128)
    metadata: dict[str, Any] = {}


@sensors_router.post(
    "", response={201: RegisterSensorOut}, auth=require_permission("write:sensors")
)
def register_sensor_endpoint(request, payload: RegisterSensorIn):
    """Register a sensor. Returns the device token once; only its hash is stored."""
    # Realm identity (VOY-ARCH-LAW-00 §7 — no fallbacks): the verified realm
    # claim of the principal (mirroring the capsule surface's
    # ``_require_tenant_identity``) — a device is never registered into an
    # unclaimed realm; a missing claim is REFUSED with a named 403.
    realm = (getattr(get_current_user(), "realm", "") or "").strip()
    if not realm:
        raise HttpError(
            403,
            "register_sensor: authenticated token has no realm claim; "
            "refusing to register a device into an unclaimed realm",
        )
    try:
        sensor, token = register_sensor(
            tenant_id=get_tenant_id(request),
            external_id=payload.external_id,
            name=payload.name,
            sensor_type=payload.sensor_type,
            unit=payload.unit,
            location_lat=payload.location_lat,
            location_lng=payload.location_lng,
            farm_ref=payload.farm_ref,
            section_ref=payload.section_ref,
            metadata=payload.metadata,
            realm=realm,
        )
    except SensorConflictError as exc:
        raise HttpError(409, str(exc)) from exc
    except SensorValidationError as exc:
        raise HttpError(422, str(exc)) from exc
    return 201, RegisterSensorOut(sensor=sensor_to_out(sensor), device_token=token)


# ── Device push ─────────────────────────────────────────────────────────────


@sensors_router.post("/{external_id}/readings", response={201: StoreReadingsOut}, auth=None)
def push_readings(request, external_id: str, payload: ReadingIn):
    """
    Device push: store one reading per metric.

    Declared DEVICE-auth route (``apps/core/security/route_auth.py``): the
    route's ONE auth is the per-device token —
    ``require_device_identity`` (real device-hash verification via
    ``apps.sensors.auth.authenticate_device``); ``Authorization: Bearer
    <device_token>`` per the published wire contract. No JWT is accepted here
    and no fallback chain exists (a JWT presented on this route is refused by
    the device-hash check with the named 401). The authenticated device's own
    claim (``sensor.tenant_id``) scopes the write — never a header.
    """
    sensor = require_device_identity(request, external_id)
    ts = payload.ts or timezone.now()
    try:
        readings = store_reading(
            sensor=sensor,
            ts=ts,
            values=payload.values,
            quality=payload.quality,
            source_ip=get_client_ip(request),
        )
    except SensorValidationError as exc:
        raise HttpError(422, str(exc)) from exc
    return 201, StoreReadingsOut(
        sensor=sensor.external_id,
        count=len(readings),
        stored=[reading_to_out(reading) for reading in readings],
    )


# ── Bulk push ───────────────────────────────────────────────────────────────


class BatchItemIn(Schema):
    """One item of a bulk push."""

    external_id: str = Field(..., min_length=1, max_length=128)
    ts: datetime | None = None
    values: dict[str, float] = Field(..., min_length=1)
    quality: QualityLiteral = "ok"


class BatchReadingsIn(Schema):
    """Bulk push payload."""

    readings: list[BatchItemIn] = Field(..., min_length=1)


class BatchItemOut(Schema):
    """Per-device result of a bulk push."""

    external_id: str
    count: int
    stored: list[StoredReadingOut]


class BatchResultOut(Schema):
    """Bulk push result (all-or-nothing: 422 stores nothing)."""

    accepted: int
    stored: int
    results: list[BatchItemOut]


class BatchItemErrorOut(Schema):
    """Per-item error of a rejected bulk push."""

    index: int
    external_id: str
    error: str


class BatchErrorOut(Schema):
    """Bulk push rejection detail."""

    message: str
    errors: list[BatchItemErrorOut]


class _BatchRejected(Exception):
    """Internal: aborts the bulk transaction so nothing is stored."""

    def __init__(self, errors: list[dict[str, Any]]) -> None:
        super().__init__("batch rejected")
        self.errors = errors


@sensors_router.post(
    "/readings:batch",
    response={201: BatchResultOut, 422: BatchErrorOut},
    auth=require_permission("write:sensors"),
)
def push_readings_batch(request, payload: BatchReadingsIn):
    """
    Bulk push for gateways and fleet collectors (service permission required).

    All items are validated first: if any item is invalid the whole batch is
    rejected with 422 and nothing is stored.
    """
    errors: list[dict[str, Any]] = []
    results: list[BatchItemOut] = []
    total_rows = 0
    source_ip = get_client_ip(request)
    try:
        with transaction.atomic():
            for index, item in enumerate(payload.readings):
                sensor = Sensor.objects.filter(external_id=item.external_id).first()
                if sensor is None:
                    errors.append(
                        {
                            "index": index,
                            "external_id": item.external_id,
                            "error": "unknown sensor",
                        }
                    )
                    continue
                try:
                    readings = store_reading(
                        sensor=sensor,
                        ts=item.ts or timezone.now(),
                        values=item.values,
                        quality=item.quality,
                        source_ip=source_ip,
                    )
                except SensorValidationError as exc:
                    errors.append(
                        {
                            "index": index,
                            "external_id": item.external_id,
                            "error": str(exc),
                        }
                    )
                    continue
                total_rows += len(readings)
                results.append(
                    BatchItemOut(
                        external_id=sensor.external_id,
                        count=len(readings),
                        stored=[reading_to_out(reading) for reading in readings],
                    )
                )
            if errors:
                raise _BatchRejected(errors)
    except _BatchRejected as exc:
        return 422, BatchErrorOut(
            message="Batch contains invalid readings; nothing was stored",
            errors=[BatchItemErrorOut(**error) for error in exc.errors],
        )
    return 201, BatchResultOut(accepted=len(results), stored=total_rows, results=results)
