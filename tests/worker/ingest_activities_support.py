"""Shared constants and helpers for the ingest_activities test modules."""

from __future__ import annotations

import asyncio
import csv
import importlib.util

import duckdb
import pytest
from temporalio.testing import ActivityEnvironment

SENSORS_AVAILABLE = importlib.util.find_spec("apps.sensors") is not None
requires_sensors = pytest.mark.skipif(
    not SENSORS_AVAILABLE,
    reason="apps.sensors not installed",
)

SENSOR_EXT = "voyant-test-ingest-probe-01"
TENANT = "test-tenant-ingest-activities"

# TEST-ONLY fabricated rows (clearly not real business data).
SAMPLE_ROWS = [
    {"id": 1, "name": "item_1", "amount": 10},
    {"id": 2, "name": "item_2", "amount": 20},
    {"id": 3, "name": "item_3", "amount": 30},
    {"id": 4, "name": "item_4", "amount": 40},
    {"id": 5, "name": "item_5", "amount": 50},
]
EXTRA_ROWS = [
    {"id": 101, "name": "extra_1", "amount": 100},
    {"id": 102, "name": "extra_2", "amount": 200},
    {"id": 103, "name": "extra_3", "amount": 300},
]

# Exact result contract of run_ingestion (code is source of truth).
RESULT_KEYS = {
    "job_id",
    "source_id",
    "status",
    "mode",
    "source_kind",
    "target_table",
    "target_store",
    "rows_read",
    "rows_ingested",
    "tables_synced",
    "completed_at",
    "detail",
}


def _write_csv(path, rows):
    """Write TEST-ONLY rows to a CSV file and return its path."""
    with path.open("w", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    return str(path)


def _query(db_path: str, sql: str) -> list[tuple]:
    """Run a real SQL query against the DuckDB file and return its rows."""
    conn = duckdb.connect(db_path)
    try:
        return conn.execute(sql).fetchall()
    finally:
        conn.close()


def _run_ingestion(env: ActivityEnvironment, activities, params: dict) -> dict:
    """Execute run_ingestion outside a Temporal worker (own event loop).

    The sensor-store/export test classes are sync ``def`` tests because
    Django forbids synchronous ORM calls on a thread with a running event
    loop; the activity itself performs its ORM work in worker threads
    (``asyncio.to_thread``), exactly as a real Temporal worker must.
    """
    return asyncio.run(env.run(activities.run_ingestion, params))


def _register_sensor(external_id: str = SENSOR_EXT):
    """Provision a sensor through the real apps.sensors provisioning service."""
    from apps.sensors.models import SensorType
    from apps.sensors.services import register_sensor

    SensorType.objects.get_or_create(
        code="soil_moisture",
        defaults={
            "name": "Soil moisture",
            "metric_key": "soil_moisture",
            "unit": "%",
        },
    )
    return register_sensor(
        tenant_id=TENANT,
        realm="realm-test",
        external_id=external_id,
        name=f"Sensor {external_id} (test)",
        sensor_type="soil_moisture",
    )[0]
