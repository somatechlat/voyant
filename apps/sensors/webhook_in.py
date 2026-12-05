"""Inbound gateway webhook receiver for the sensor capture module.

Accepts a generic, vendor-neutral gateway event and maps it to a device push.
Documented payload shape::

    {
        "device_id": "eui-0004a30b001c0530",
        "ts": "2026-12-05T10:00:00Z",
        "values": {"soilHumidity": 41.2, "airTemp": 21.5},
        "quality": "ok"
    }

``ts`` is optional and defaults to the receipt time; ``quality`` is optional
(``ok``, ``suspect`` or ``bad``). The gateway field-to-metric mapping is
configurable per device through the sensor's ``metadata["webhook_field_map"]``
table, e.g. ``{"soilHumidity": "soil_moisture", "airTemp": "air_temperature"}``.
Fields absent from the mapping table pass through unchanged and become the
metric key. Unknown devices are rejected with 404; nothing is invented or
inferred beyond this documented shape.
"""

from __future__ import annotations

from datetime import datetime

from django.utils import timezone
from ninja import Field, Router, Schema
from ninja.errors import HttpError

from apps.core.security.auth import require_permission
from apps.sensors.api_ingest import get_client_ip, get_sensor_or_404
from apps.sensors.schemas import QualityLiteral, StoreReadingsOut, reading_to_out
from apps.sensors.services import SensorValidationError, store_reading

sensors_webhook_router = Router(
    tags=["sensors-webhook"], auth=require_permission("write:sensors")
)

WEBHOOK_FIELD_MAP_KEY = "webhook_field_map"


class WebhookEventIn(Schema):
    """Generic gateway event (vendor-neutral)."""

    device_id: str = Field(..., min_length=1, max_length=128)
    ts: datetime | None = None
    values: dict[str, float] = Field(..., min_length=1)
    quality: QualityLiteral = "ok"


@sensors_webhook_router.post("/ingest/webhook", response={201: StoreReadingsOut})
def ingest_webhook(request, payload: WebhookEventIn):
    """Map a gateway event onto a device push and store it."""
    sensor = get_sensor_or_404(payload.device_id)
    field_map = sensor.metadata.get(WEBHOOK_FIELD_MAP_KEY) or {}
    if not isinstance(field_map, dict):
        raise HttpError(
            422,
            f"sensor metadata '{WEBHOOK_FIELD_MAP_KEY}' must be a mapping of "
            "payload field to metric key",
        )
    mapped_values = {
        field_map.get(field, field): value for field, value in payload.values.items()
    }
    try:
        readings = store_reading(
            sensor=sensor,
            ts=payload.ts or timezone.now(),
            values=mapped_values,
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
