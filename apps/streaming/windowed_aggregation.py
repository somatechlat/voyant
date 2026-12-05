"""
Tumbling-window aggregation engine for sensor reading streams.

This module implements REAL windowed aggregation in Python. The repository
ships no Flink job artifact (no JAR, no topology project), so no Flink job is
submitted for windowed aggregation — see `apps/streaming/api.py` and
`apps/streaming/windowed_job.py`, which run this engine against real Kafka
topics and return/produce genuinely computed windows.

Message contract (the "reading envelope"). Messages on the source topic must be
JSON objects. Two layouts are accepted:

1. Envelope layout (same shape as the HTTP sensor ingest API):
       {"external_id": "greenhouse-01",
        "ts": 1764931200.5,            # epoch SECONDS (fractional ok) or ISO-8601
        "values": {"soil_moisture": 41.2, "air_temp": 23.5},
        "quality": "ok"}               # optional string

2. Flat layout — numeric fields at the top level act as metrics:
       {"external_id": "greenhouse-01", "ts": "2026-12-05T10:00:00Z",
        "soil_moisture": 41.2}

Rules:
- ``ts`` is required. Epoch seconds (int/float) or ISO-8601 (naive values are
  treated as UTC). Messages without a parseable ``ts`` are skipped and counted.
- ``field_name`` resolves from ``values`` first, then the top level. If
  ``field_name`` is omitted for a value aggregation (sum/avg/min/max), every
  numeric metric in ``values`` (or every numeric top-level field except ``ts``
  and grouping fields) is aggregated as its own series, giving one window per
  metric — i.e. "per sensor per metric" with ``group_by=["external_id"]``.
- ``group_by`` fields resolve from the top level first, then ``values``. A
  missing grouping field yields ``None`` in the window's ``group`` mapping.
- Messages whose metrics are not numeric (bool is not numeric here) do not
  contribute samples; nothing is coerced from strings.
- Windows are tumbling and aligned to the epoch:
  ``window_start = floor(ts / size) * size``.
- Late samples for already-closed windows are dropped and counted.
"""

from __future__ import annotations

import math
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any

# Aggregation names accepted by the engine.
AGGREGATIONS = ("count", "sum", "avg", "min", "max")


# =============================================================================
# Timestamps
# =============================================================================


def parse_timestamp(value: Any) -> float | None:
    """
    Parse an event timestamp into epoch seconds.

    Accepts int/float epoch seconds (fractional allowed) or ISO-8601 strings
    (``Z`` suffix supported; naive datetimes are interpreted as UTC).

    Returns:
        Epoch seconds as float, or None if the value cannot be parsed.
    """
    if isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        ts = float(value)
        return ts if math.isfinite(ts) else None
    if isinstance(value, str):
        text = value.strip()
        if not text:
            return None
        try:
            dt = datetime.fromisoformat(text.replace("Z", "+00:00"))
        except ValueError:
            return None
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=UTC)
        return dt.timestamp()
    return None


# =============================================================================
# Reading parsing
# =============================================================================


@dataclass(frozen=True)
class Reading:
    """A single parsed sensor reading ready for aggregation."""

    ts: float
    labels: dict[str, Any]
    metrics: dict[str, float]


def _is_number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _resolve_label(payload: dict[str, Any], name: str) -> Any:
    """Resolve a grouping field from the top level first, then ``values``."""
    if name in payload and name != "values":
        value = payload[name]
    else:
        values = payload.get("values")
        value = values.get(name) if isinstance(values, dict) else None
    if isinstance(value, (str, int, float, bool)) or value is None:
        return value if not isinstance(value, bool) else value
    return str(value)


def parse_reading(
    payload: Any,
    group_by: Sequence[str] = (),
) -> tuple[Reading | None, str | None]:
    """
    Parse one JSON-decoded message into a Reading.

    Args:
        payload: The decoded message body (must be a JSON object).
        group_by: Field names to capture as group labels.

    Returns:
        ``(reading, None)`` on success or ``(None, reason)`` when the message
        does not satisfy the contract (the reason is for structured logging).
    """
    if not isinstance(payload, dict):
        return None, "payload_not_object"

    ts = parse_timestamp(payload.get("ts"))
    if ts is None:
        return None, "missing_or_invalid_ts"

    labels = {name: _resolve_label(payload, name) for name in group_by}

    metrics: dict[str, float] = {}
    values = payload.get("values")
    if isinstance(values, dict):
        for name, value in values.items():
            if _is_number(value):
                metrics[str(name)] = float(value)
    if not metrics:
        # Flat layout: numeric top-level fields are metrics.
        for name, value in payload.items():
            if name in ("ts", "values") or name in labels:
                continue
            if _is_number(value):
                metrics[str(name)] = float(value)

    if not metrics:
        return None, "no_numeric_metrics"

    return Reading(ts=ts, labels=labels, metrics=metrics), None


# =============================================================================
# Window results
# =============================================================================


@dataclass(frozen=True)
class WindowResult:
    """One closed tumbling window for a single (group, metric) series."""

    window_start: float
    window_end: float
    group: dict[str, Any]
    metric: str
    aggregation: str
    value: float
    samples: int

    def to_event(self, job_id: str) -> dict[str, Any]:
        """Serialize to the documented window event (sink topic payload)."""
        return {
            "schema": "voyant.windowed_aggregation.v1",
            "job_id": job_id,
            "window_start": self.window_start,
            "window_end": self.window_end,
            "group": self.group,
            "metric": self.metric,
            "aggregation": self.aggregation,
            "value": self.value,
            "samples": self.samples,
        }


@dataclass
class _WindowAccumulator:
    """Running stats for one window (enough for count/sum/avg/min/max)."""

    samples: int = 0
    total: float = 0.0
    minimum: float = field(default_factory=lambda: math.inf)
    maximum: float = field(default_factory=lambda: -math.inf)

    def add(self, value: float) -> None:
        self.samples += 1
        self.total += value
        self.minimum = min(self.minimum, value)
        self.maximum = max(self.maximum, value)


# =============================================================================
# Aggregator
# =============================================================================


class TumblingWindowAggregator:
    """
    Event-time tumbling-window aggregator.

    Samples are added per (group, metric) series; windows are aligned to the
    epoch and closed when the observed watermark passes
    ``window_end + allowed_lateness``. In batch use, call
    :meth:`close` with ``watermark_ts=None`` to close every open window.
    """

    def __init__(
        self,
        window_size_seconds: int,
        aggregation: str,
        field_name: str | None = None,
        group_by: Sequence[str] = (),
    ) -> None:
        if window_size_seconds <= 0:
            raise ValueError("window_size_seconds must be > 0")
        if aggregation not in AGGREGATIONS:
            raise ValueError(
                f"aggregation must be one of {AGGREGATIONS}, got {aggregation!r}"
            )
        self.window_size_seconds = float(window_size_seconds)
        self.aggregation = aggregation
        self.field_name = field_name
        self.group_by = tuple(group_by)
        self._windows: dict[
            tuple[float, tuple[tuple[str, Any], ...], str], _WindowAccumulator
        ] = {}
        self._closed_until: float = -math.inf
        self.samples_added = 0
        self.late_dropped = 0

    # -- ingest -------------------------------------------------------------

    def add_sample(
        self,
        ts: float,
        group: dict[str, Any],
        metric: str,
        value: float,
    ) -> bool:
        """Add one numeric sample. Returns False when the sample is too late."""
        if ts < self._closed_until:
            self.late_dropped += 1
            return False
        size = self.window_size_seconds
        window_start = math.floor(ts / size) * size
        key = (window_start, tuple(sorted(group.items())), metric)
        acc = self._windows.get(key)
        if acc is None:
            acc = _WindowAccumulator()
            self._windows[key] = acc
        acc.add(value)
        self.samples_added += 1
        return True

    def add_reading(self, reading: Reading) -> int:
        """
        Add a parsed reading, honouring ``field_name`` selection.

        Returns:
            Number of series samples added.
        """
        added = 0
        if self.field_name is not None:
            value = reading.metrics.get(self.field_name)
            if value is not None:
                if self.add_sample(reading.ts, dict(reading.labels), self.field_name, value):
                    added += 1
        else:
            for metric, value in reading.metrics.items():
                if self.add_sample(reading.ts, dict(reading.labels), metric, value):
                    added += 1
        return added

    # -- close --------------------------------------------------------------

    def close(
        self,
        watermark_ts: float | None = None,
        allowed_lateness: float = 0.0,
    ) -> list[WindowResult]:
        """
        Close windows and return their results.

        Args:
            watermark_ts: Highest observed event time. Windows with
                ``window_end + allowed_lateness <= watermark_ts`` are closed.
                ``None`` closes every open window (batch/final flush).
            allowed_lateness: Extra event-time slack before closing.

        Returns:
            Closed windows sorted by (window_start, group, metric).
        """
        results: list[WindowResult] = []
        remaining: dict[
            tuple[float, tuple[tuple[str, Any], ...], str], _WindowAccumulator
        ] = {}

        for (window_start, group_items, metric), acc in self._windows.items():
            window_end = window_start + self.window_size_seconds
            if watermark_ts is not None and (
                window_end + allowed_lateness > watermark_ts
            ):
                remaining[(window_start, group_items, metric)] = acc
                continue
            group = dict(group_items)
            if self.aggregation == "count":
                value = float(acc.samples)
            elif self.aggregation == "sum":
                value = acc.total
            elif self.aggregation == "avg":
                value = acc.total / acc.samples
            elif self.aggregation == "min":
                value = acc.minimum
            else:  # "max"
                value = acc.maximum
            results.append(
                WindowResult(
                    window_start=window_start,
                    window_end=window_end,
                    group=group,
                    metric=metric,
                    aggregation=self.aggregation,
                    value=value,
                    samples=acc.samples,
                )
            )
            self._closed_until = max(self._closed_until, window_end)

        self._windows = remaining
        results.sort(
            key=lambda r: (
                r.window_start,
                sorted(r.group.items()),
                r.metric,
            )
        )
        return results

    @property
    def open_windows(self) -> int:
        """Number of windows still open (not yet closed)."""
        return len(self._windows)


# =============================================================================
# Batch convenience
# =============================================================================


def aggregate_payloads(
    payloads: Iterable[Any],
    window_size_seconds: int,
    aggregation: str,
    field_name: str | None = None,
    group_by: Sequence[str] = (),
) -> tuple[list[WindowResult], dict[str, int]]:
    """
    Aggregate an iterable of JSON-decoded messages in one batch pass.

    Returns:
        ``(windows, stats)`` where stats counts ``consumed``, ``skipped`` and
        the skip reasons seen.
    """
    aggregator = TumblingWindowAggregator(
        window_size_seconds=window_size_seconds,
        aggregation=aggregation,
        field_name=field_name,
        group_by=group_by,
    )
    stats: dict[str, int] = {"consumed": 0, "skipped": 0, "samples": 0}
    for payload in payloads:
        stats["consumed"] += 1
        reading, reason = parse_reading(payload, aggregator.group_by)
        if reading is None:
            stats["skipped"] += 1
            key = f"skip_{reason}"
            stats[key] = stats.get(key, 0) + 1
            continue
        stats["samples"] += aggregator.add_reading(reading)
    windows = aggregator.close(watermark_ts=None)
    stats["late_dropped"] = aggregator.late_dropped
    return windows, stats
