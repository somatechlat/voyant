"""Sensor readings analytics: Postgres ``SensorReading`` → DuckDB, with SQL query helpers.

The DuckDB table ``sensor_readings`` is the analytics projection of the
``apps.sensors`` timeseries store (``SensorReading``: sensor FK, ts DateTime,
metric Char, value Float, quality Char).

Data flow (see ``docs/INTEGRATION_SOMAFOOD.md``):

    sensors store (Postgres) --sync_sensor_readings--> DuckDB sensor_readings
                                                         |-- latest_per_sensor_metric
                                                         |-- window_stats
                                                         |-- rollup (hour/day)

Timestamps are stored and returned as **naive UTC**. The sync is idempotent:
rows are upserted on the natural key ``(sensor_external_id, ts, metric)``.
"""

from __future__ import annotations

import logging
from collections.abc import Iterable, Mapping, Sequence
from contextlib import closing
from datetime import UTC, datetime
from typing import Any

import duckdb

from apps.core.config import get_settings
from apps.ingestion.lib.sensor_store import iter_reading_rows

logger = logging.getLogger(__name__)

SENSOR_READINGS_TABLE = "sensor_readings"

_GRANULARITY_SQL = {
    "hour": "hour",
    "day": "day",
}

_CREATE_TABLE_SQL = f"""
CREATE TABLE IF NOT EXISTS {SENSOR_READINGS_TABLE} (
    reading_id VARCHAR NOT NULL,
    sensor_id VARCHAR NOT NULL,
    sensor_external_id VARCHAR NOT NULL,
    ts TIMESTAMP NOT NULL,
    metric VARCHAR NOT NULL,
    value DOUBLE,
    quality VARCHAR NOT NULL,
    synced_at TIMESTAMP NOT NULL
)
"""

_INSERT_COLUMNS = (
    "reading_id",
    "sensor_id",
    "sensor_external_id",
    "ts",
    "metric",
    "value",
    "quality",
    "synced_at",
)


def _to_utc_naive(ts: datetime | str) -> datetime:
    """Normalize a datetime or ISO-8601 string to naive UTC."""
    if isinstance(ts, str):
        ts = datetime.fromisoformat(ts.replace("Z", "+00:00"))
    if not isinstance(ts, datetime):
        raise TypeError(f"ts must be a datetime or ISO-8601 string, got {type(ts).__name__}")
    if ts.tzinfo is not None:
        ts = ts.astimezone(UTC).replace(tzinfo=None)
    return ts


def _connect(db_path: str | None = None) -> duckdb.DuckDBPyConnection:
    return duckdb.connect(db_path or get_settings().duckdb_path)


def _dict_rows(result) -> list[dict[str, Any]]:
    """Convert a DuckDB result relation into a list of dicts."""
    columns = [d[0] for d in result.description]
    return [dict(zip(columns, row)) for row in result.fetchall()]


def _count_from(result, context: str) -> int:
    """Extract the integer count from a DuckDB result row, or raise.

    A malformed/empty relation is a real failure: reporting ``0`` would
    fabricate a count.
    """
    if not result or result[0] is None:
        raise RuntimeError(f"DuckDB returned no row count for {context}")
    return int(result[0])


def _filter_sql(
    prefix: str,
    sensor_external_ids: Sequence[str] | None,
    metrics: Sequence[str] | None,
    ts_column: str = "ts",
    start: datetime | None = None,
    end: datetime | None = None,
) -> tuple[str, list[Any]]:
    """Build a parameterized WHERE clause shared by the query helpers."""
    clauses: list[str] = []
    params: list[Any] = []
    if start is not None:
        clauses.append(f"{prefix}{ts_column} >= ?")
        params.append(start)
    if end is not None:
        clauses.append(f"{prefix}{ts_column} < ?")
        params.append(end)
    if sensor_external_ids:
        placeholders = ", ".join("?" for _ in sensor_external_ids)
        clauses.append(f"{prefix}sensor_external_id IN ({placeholders})")
        params.extend(str(s) for s in sensor_external_ids)
    if metrics:
        placeholders = ", ".join("?" for _ in metrics)
        clauses.append(f"{prefix}metric IN ({placeholders})")
        params.extend(str(m) for m in metrics)
    if not clauses:
        return "", params
    return " WHERE " + " AND ".join(clauses), params


def ensure_sensor_readings_table(conn: duckdb.DuckDBPyConnection) -> None:
    """Create the ``sensor_readings`` analytics table if it does not exist."""
    conn.execute(_CREATE_TABLE_SQL)


def upsert_readings(
    rows: Iterable[Mapping[str, Any]],
    *,
    db_path: str | None = None,
) -> dict[str, Any]:
    """Upsert normalized reading rows into DuckDB ``sensor_readings``.

    Each row must provide: ``reading_id``, ``sensor_id``, ``sensor_external_id``,
    ``ts`` (datetime or ISO string), ``metric``, ``value``, ``quality``.

    The natural key ``(sensor_external_id, ts, metric)`` is unique in the table:
    an incoming row replaces an existing row with the same key. Re-running the
    upsert with the same rows does not create duplicates.

    Returns real counts: ``rows_written`` (rows placed by this call),
    ``rows_replaced`` (of those, rows that overwrote an existing key),
    ``rows_appended``, and ``table_rows_total``.
    """
    prepared: list[tuple[Any, ...]] = []
    synced_at = datetime.now(UTC).replace(tzinfo=None)
    for row in rows:
        value = row["value"]
        prepared.append(
            (
                str(row["reading_id"]),
                str(row["sensor_id"]),
                str(row["sensor_external_id"]),
                _to_utc_naive(row["ts"]),
                str(row["metric"]),
                None if value is None else float(value),
                str(row["quality"]),
                synced_at,
            )
        )

    with closing(_connect(db_path)) as conn:
        ensure_sensor_readings_table(conn)
        conn.execute(
            "CREATE OR REPLACE TEMP TABLE _incoming_sensor_readings ("
            "reading_id VARCHAR, sensor_id VARCHAR, sensor_external_id VARCHAR, "
            "ts TIMESTAMP, metric VARCHAR, value DOUBLE, quality VARCHAR, "
            "synced_at TIMESTAMP)"
        )
        conn.executemany(
            "INSERT INTO _incoming_sensor_readings VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            prepared,
        )
        deleted = conn.execute(
            f"DELETE FROM {SENSOR_READINGS_TABLE} WHERE EXISTS ("
            "SELECT 1 FROM _incoming_sensor_readings i"
            f" WHERE i.sensor_external_id = {SENSOR_READINGS_TABLE}.sensor_external_id"
            f" AND i.ts = {SENSOR_READINGS_TABLE}.ts"
            f" AND i.metric = {SENSOR_READINGS_TABLE}.metric)"
        ).fetchone()
        rows_replaced = _count_from(deleted, "upsert DELETE")

        conn.execute(
            f"INSERT INTO {SENSOR_READINGS_TABLE} "
            f"SELECT {', '.join(_INSERT_COLUMNS)} FROM _incoming_sensor_readings"
        )
        total = conn.execute(
            f"SELECT COUNT(*) FROM {SENSOR_READINGS_TABLE}"
        ).fetchone()

    rows_written = len(prepared)
    result = {
        "table": SENSOR_READINGS_TABLE,
        "rows_written": rows_written,
        "rows_replaced": rows_replaced,
        "rows_appended": rows_written - rows_replaced,
        "table_rows_total": _count_from(total, f"{SENSOR_READINGS_TABLE} total"),
    }
    logger.info("Upserted %d reading rows into DuckDB: %s", rows_written, result)
    return result


def sync_sensor_readings(
    *,
    db_path: str | None = None,
    since: datetime | str | None = None,
    until: datetime | str | None = None,
    sensor_external_ids: Sequence[str] | None = None,
    batch_size: int = 2000,
) -> dict[str, Any]:
    """Export ``SensorReading`` rows from the sensors store (Postgres) into DuckDB.

    Reads real ``SensorReading`` rows via :func:`apps.ingestion.lib.sensor_store.iter_reading_rows`
    and upserts them into the ``sensor_readings`` analytics table. The export is
    idempotent on ``(sensor_external_id, ts, metric)``.

    Args:
        db_path: DuckDB database path (defaults to ``settings.duckdb_path``).
        since: inclusive lower bound on reading ``ts`` (datetime or ISO-8601).
        until: exclusive upper bound on reading ``ts``.
        sensor_external_ids: restrict to these sensors.
        batch_size: rows fetched per ORM batch.

    Returns: ``rows_read`` (rows examined in the store), ``rows_written``,
    ``rows_replaced``, ``rows_appended``, ``table``, ``table_rows_total``,
    and the applied window.
    """
    rows_read = 0
    rows_written = 0
    rows_replaced = 0
    batch: list[dict[str, Any]] = []

    def flush() -> None:
        nonlocal rows_written, rows_replaced
        if not batch:
            return
        result = upsert_readings(batch, db_path=db_path)
        rows_written += result["rows_written"]
        rows_replaced += result["rows_replaced"]
        batch.clear()

    for row in iter_reading_rows(
        since=since,
        until=until,
        sensor_external_ids=sensor_external_ids,
        batch_size=batch_size,
    ):
        batch.append(row)
        rows_read += 1
        if len(batch) >= batch_size:
            flush()
    flush()

    with closing(_connect(db_path)) as conn:
        ensure_sensor_readings_table(conn)
        total = conn.execute(
            f"SELECT COUNT(*) FROM {SENSOR_READINGS_TABLE}"
        ).fetchone()

    result = {
        "table": SENSOR_READINGS_TABLE,
        "rows_read": rows_read,
        "rows_written": rows_written,
        "rows_replaced": rows_replaced,
        "rows_appended": rows_written - rows_replaced,
        "table_rows_total": _count_from(total, f"{SENSOR_READINGS_TABLE} total"),
        "since": since,
        "until": until,
    }
    logger.info("Synced sensor readings into DuckDB: %s", result)
    return result


def latest_per_sensor_metric(
    *,
    db_path: str | None = None,
    sensor_external_ids: Sequence[str] | None = None,
    metrics: Sequence[str] | None = None,
) -> list[dict[str, Any]]:
    """Latest value per (sensor, metric) in the DuckDB analytics table.

    Returns rows: ``{sensor_external_id, metric, ts, value, quality}`` with
    ``ts`` the timestamp of the most recent point (ties broken by ``synced_at``).
    """
    where, params = _filter_sql(
        "", sensor_external_ids, metrics, ts_column="ts"
    )
    sql = (
        "SELECT sensor_external_id, metric, ts, value, quality FROM ("
        "SELECT sensor_external_id, metric, ts, value, quality, "
        "ROW_NUMBER() OVER ("
        "PARTITION BY sensor_external_id, metric "
        "ORDER BY ts DESC, synced_at DESC"
        ") AS rn "
        f"FROM {SENSOR_READINGS_TABLE}{where}"
        ") WHERE rn = 1 "
        "ORDER BY sensor_external_id, metric"
    )
    with closing(_connect(db_path)) as conn:
        ensure_sensor_readings_table(conn)
        return _dict_rows(conn.execute(sql, params))


def window_stats(
    *,
    start: datetime | str,
    end: datetime | str,
    db_path: str | None = None,
    sensor_external_ids: Sequence[str] | None = None,
    metrics: Sequence[str] | None = None,
) -> list[dict[str, Any]]:
    """Min/avg/max and sample counts per (sensor, metric) over ``[start, end)``.

    Returns rows: ``{sensor_external_id, metric, samples, min_value, avg_value,
    max_value, first_ts, last_ts}``. The window is half-open: ``start <= ts < end``.
    """
    start_dt = _to_utc_naive(start)
    end_dt = _to_utc_naive(end)
    where, params = _filter_sql(
        "", sensor_external_ids, metrics, ts_column="ts", start=start_dt, end=end_dt
    )
    sql = (
        "SELECT sensor_external_id, metric, "
        "COUNT(*) AS samples, "
        "MIN(value) AS min_value, "
        "AVG(value) AS avg_value, "
        "MAX(value) AS max_value, "
        "MIN(ts) AS first_ts, "
        "MAX(ts) AS last_ts "
        f"FROM {SENSOR_READINGS_TABLE}{where} "
        "GROUP BY sensor_external_id, metric "
        "ORDER BY sensor_external_id, metric"
    )
    with closing(_connect(db_path)) as conn:
        ensure_sensor_readings_table(conn)
        return _dict_rows(conn.execute(sql, params))


def rollup(
    *,
    start: datetime | str,
    end: datetime | str,
    granularity: str = "hour",
    db_path: str | None = None,
    sensor_external_ids: Sequence[str] | None = None,
    metrics: Sequence[str] | None = None,
) -> list[dict[str, Any]]:
    """Hourly or daily rollups per (sensor, metric) over ``[start, end)``.

    Returns rows: ``{bucket, sensor_external_id, metric, samples, min_value,
    avg_value, max_value}`` where ``bucket`` is the truncated UTC timestamp.

    Raises:
        ValueError: ``granularity`` is not ``"hour"`` or ``"day"``.
    """
    if granularity not in _GRANULARITY_SQL:
        raise ValueError(
            f"Unsupported granularity: {granularity!r}. Supported: {sorted(_GRANULARITY_SQL)}"
        )
    start_dt = _to_utc_naive(start)
    end_dt = _to_utc_naive(end)
    where, params = _filter_sql(
        "", sensor_external_ids, metrics, ts_column="ts", start=start_dt, end=end_dt
    )
    sql = (
        "SELECT CAST(date_trunc("
        f"'{_GRANULARITY_SQL[granularity]}', ts) AS TIMESTAMP) AS bucket, "
        "sensor_external_id, metric, "
        "COUNT(*) AS samples, "
        "MIN(value) AS min_value, "
        "AVG(value) AS avg_value, "
        "MAX(value) AS max_value "
        f"FROM {SENSOR_READINGS_TABLE}{where} "
        "GROUP BY 1, sensor_external_id, metric "
        "ORDER BY 1, sensor_external_id, metric"
    )
    with closing(_connect(db_path)) as conn:
        ensure_sensor_readings_table(conn)
        return _dict_rows(conn.execute(sql, params))
