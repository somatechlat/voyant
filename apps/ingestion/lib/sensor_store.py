"""Adapter to the `apps.sensors` timeseries store.

This module is the single place where ``apps.ingestion`` binds to the sensor
module (owned by the sensors module team). The binding contract is documented
in ``docs/INTEGRATION_SOMAFOOD.md`` and is:

- models: ``apps.sensors.models.SensorType``, ``Sensor`` (field ``external_id``),
  ``SensorReading`` (fields: ``sensor`` FK, ``ts`` DateTime, ``metric`` Char,
  ``value`` Float, ``quality`` Char with choices ``ok | suspect | bad``).
- service: ``apps.sensors.services.store_reading(*, sensor, ts, values: dict,
  quality="ok", source_ip=None)`` which persists one ``SensorReading`` row per
  ``{metric: value}`` point and returns the created rows.

If ``apps.sensors`` is not installed, the functions here raise
:class:`SensorStoreUnavailable` with an explicit message. They never fabricate
success.
"""

from __future__ import annotations

import importlib
import logging
from collections.abc import Iterable, Mapping, Sequence
from datetime import UTC, datetime
from typing import Any

logger = logging.getLogger(__name__)

_SENSOR_MODELS_MODULE = "apps.sensors.models"
_STORE_READING_MODULE = "apps.sensors.services"

QUALITY_DEFAULT = "ok"


class SensorStoreUnavailable(RuntimeError):
    """Raised when the apps.sensors store cannot be imported."""


def _import_sensor_models():
    """Import apps.sensors.models or raise SensorStoreUnavailable."""
    try:
        return importlib.import_module(_SENSOR_MODELS_MODULE)
    except ImportError as exc:
        raise SensorStoreUnavailable(
            f"Sensor store unavailable: cannot import '{_SENSOR_MODELS_MODULE}' "
            f"({exc}). The apps.sensors module must be installed to push or "
            "export sensor readings."
        ) from exc


def _import_store_reading():
    """Import the store_reading service function or raise SensorStoreUnavailable."""
    try:
        module = importlib.import_module(_STORE_READING_MODULE)
    except ImportError as exc:
        raise SensorStoreUnavailable(
            f"Sensor store unavailable: cannot import '{_STORE_READING_MODULE}' ({exc})."
        ) from exc
    fn = getattr(module, "store_reading", None)
    if not callable(fn):
        raise SensorStoreUnavailable(
            f"Sensor store unavailable: '{_STORE_READING_MODULE}' has no "
            "callable 'store_reading'."
        )
    return fn


def _to_utc_naive(ts: datetime | str) -> datetime:
    """Normalize a datetime or ISO-8601 string to naive UTC."""
    if isinstance(ts, str):
        ts = datetime.fromisoformat(ts.replace("Z", "+00:00"))
    if not isinstance(ts, datetime):
        raise TypeError(f"ts must be a datetime or ISO-8601 string, got {type(ts).__name__}")
    if ts.tzinfo is not None:
        ts = ts.astimezone(UTC).replace(tzinfo=None)
    return ts


def _to_utc_aware(ts: datetime | str) -> datetime:
    """Normalize a datetime or ISO-8601 string to timezone-aware UTC."""
    naive = _to_utc_naive(ts)
    return naive.replace(tzinfo=UTC)


def resolve_sensor(external_id: str):
    """Return the ``Sensor`` instance for ``external_id``.

    Raises:
        SensorStoreUnavailable: apps.sensors is not installed.
        LookupError: no sensor is registered under ``external_id``.
    """
    if not external_id or not isinstance(external_id, str):
        raise ValueError("sensor_external_id must be a non-empty string")
    models = _import_sensor_models()
    sensor = (
        models.Sensor.objects.filter(external_id=external_id)
        .order_by("pk")
        .first()
    )
    if sensor is None:
        raise LookupError(f"No sensor registered with external_id={external_id!r}")
    return sensor


def push_readings(readings: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    """Persist reading payloads into the sensors store via ``store_reading``.

    Each payload entry: ``{"sensor_external_id": str, "ts": datetime | ISO str,
    "values": {metric: number}, "quality"?: "ok"|"suspect"|"bad",
    "source_ip"?: str}``.

    Returns real counts: ``readings_received`` (payload entries processed) and
    ``points_written`` (``SensorReading`` rows actually created by the store).
    """
    store_reading = _import_store_reading()

    points_written = 0
    for index, entry in enumerate(readings):
        try:
            external_id = entry["sensor_external_id"]
            ts = entry["ts"]
            values = entry["values"]
        except (KeyError, TypeError) as exc:
            raise ValueError(f"reading[{index}] is missing required field: {exc}") from exc

        if not isinstance(values, Mapping) or not values:
            raise ValueError(f"reading[{index}].values must be a non-empty object")
        quality = entry.get("quality") or QUALITY_DEFAULT
        sensor = resolve_sensor(str(external_id))
        created = store_reading(
            sensor=sensor,
            ts=_to_utc_aware(ts),
            values=dict(values),
            quality=quality,
            source_ip=entry.get("source_ip"),
        )
        points_written += len(created)

    return {
        "readings_received": len(readings),
        "points_written": points_written,
    }


def iter_reading_rows(
    *,
    since: datetime | str | None = None,
    until: datetime | str | None = None,
    sensor_external_ids: Sequence[str] | None = None,
    batch_size: int = 2000,
) -> Iterable[dict[str, Any]]:
    """Yield ``SensorReading`` rows normalized for the DuckDB ``sensor_readings`` table.

    Yields dicts with keys: ``reading_id``, ``sensor_id``, ``sensor_external_id``,
    ``ts`` (naive UTC), ``metric``, ``value``, ``quality``.

    Raises:
        SensorStoreUnavailable: apps.sensors is not installed.
    """
    models = _import_sensor_models()

    qs = models.SensorReading.objects.select_related("sensor").order_by("ts", "pk")
    if since is not None:
        qs = qs.filter(ts__gte=_to_utc_aware(since))
    if until is not None:
        qs = qs.filter(ts__lt=_to_utc_aware(until))
    if sensor_external_ids:
        qs = qs.filter(sensor__external_id__in=list(sensor_external_ids))

    for reading in qs.iterator(chunk_size=batch_size):
        sensor = reading.sensor
        external_id = getattr(sensor, "external_id", None)
        if not external_id:
            raise ValueError(
                f"SensorReading {reading.pk} references a sensor without external_id"
            )
        yield {
            "reading_id": str(reading.pk),
            "sensor_id": str(sensor.pk),
            "sensor_external_id": str(external_id),
            "ts": _to_utc_naive(reading.ts),
            "metric": str(reading.metric),
            "value": None if reading.value is None else float(reading.value),
            "quality": str(reading.quality),
        }
