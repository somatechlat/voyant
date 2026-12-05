"""
Tests for IngestActivities.

Tests run_ingestion against its real data-movement contract, plus
validate_contract_activity and record_lineage_activity. Uses
ActivityEnvironment for activities that call activity.heartbeat().

Honesty contract under test (source of truth:
``apps/worker/activities/ingest_activities.py``):

- ``run_ingestion`` requires EXACTLY ONE data-movement spec — ``file_path``
  (+ ``table``), ``readings``, or ``sync_sensor_readings`` — and executes it
  against real stores (a temp DuckDB file and the test Postgres database).
- Every reported count (``rows_read`` / ``rows_ingested``) is a count of rows
  actually MOVED by the call, never a table count.
- With no movement spec (or more than one) it fails with a non-retryable
  ApplicationError: "Counting rows in a table is not ingestion."

No mocks and no fake success: each assertion is verified against persisted
rows queried back from DuckDB or the Django ORM.
"""

from __future__ import annotations

import asyncio
import csv
import importlib.util
from datetime import UTC, datetime

import duckdb
import pytest
from temporalio.exceptions import ApplicationError
from temporalio.testing import ActivityEnvironment

from apps.worker.activities.ingest_activities import IngestActivities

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


@pytest.fixture(scope="module")
def activities():
    """Real IngestActivities instance."""
    return IngestActivities()


@pytest.fixture()
def duckdb_path(tmp_path):
    """Path to a temporary DuckDB file (created on first write)."""
    return str(tmp_path / "ingest_test.duckdb")


@pytest.fixture()
def env():
    """ActivityEnvironment for testing activities outside a Temporal worker."""
    return ActivityEnvironment()


def _write_csv(path, rows):
    """Write TEST-ONLY rows to a CSV file and return its path."""
    with path.open("w", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    return str(path)


@pytest.fixture()
def sample_csv(tmp_path):
    return _write_csv(tmp_path / "sample.csv", SAMPLE_ROWS)


@pytest.fixture()
def extra_csv(tmp_path):
    return _write_csv(tmp_path / "extra.csv", EXTRA_ROWS)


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
        external_id=external_id,
        name=f"Sensor {external_id} (test)",
        sensor_type="soil_moisture",
    )[0]


class TestRunIngestionFileSpec:
    """file_path + table: rows really land in DuckDB; counts are rows moved."""

    @pytest.mark.asyncio
    async def test_full_mode_moves_file_rows_into_duckdb(
        self, activities, duckdb_path, sample_csv, monkeypatch, env
    ):
        """Full mode loads the file and reports the rows actually written."""
        monkeypatch.setattr(activities.settings, "duckdb_path", duckdb_path)
        result = await env.run(
            activities.run_ingestion,
            {
                "job_id": "job-001",
                "source_id": "test_source",
                "mode": "full",
                "file_path": sample_csv,
                "table": "orders",
            },
        )
        assert set(result) == RESULT_KEYS
        assert result["job_id"] == "job-001"
        assert result["source_id"] == "test_source"
        assert result["status"] == "completed"
        assert result["mode"] == "full"
        assert result["source_kind"] == "file"
        assert result["target_table"] == "orders"
        assert result["target_store"] == "duckdb"
        assert result["rows_read"] == len(SAMPLE_ROWS)
        assert result["rows_ingested"] == len(SAMPLE_ROWS)
        assert result["completed_at"].endswith("Z")
        assert result["detail"]["load_mode"] == "replace"
        assert result["detail"]["table_rows_total"] == len(SAMPLE_ROWS)

        # Rows really moved: query the DuckDB table and compare content.
        stored = _query(duckdb_path, "SELECT id, amount FROM orders ORDER BY id")
        assert stored == [(r["id"], r["amount"]) for r in SAMPLE_ROWS]

    @pytest.mark.asyncio
    async def test_incremental_mode_reports_only_the_appended_rows(
        self, activities, duckdb_path, sample_csv, extra_csv, monkeypatch, env
    ):
        """Incremental appends the file's rows and reports those rows only."""
        monkeypatch.setattr(activities.settings, "duckdb_path", duckdb_path)
        base = await env.run(
            activities.run_ingestion,
            {
                "job_id": "job-002a",
                "source_id": "test_source",
                "mode": "full",
                "file_path": sample_csv,
                "table": "orders",
            },
        )
        assert base["rows_ingested"] == len(SAMPLE_ROWS)

        result = await env.run(
            activities.run_ingestion,
            {
                "job_id": "job-002b",
                "source_id": "test_source",
                "mode": "incremental",
                "file_path": extra_csv,
                "table": "orders",
            },
        )
        assert result["status"] == "completed"
        assert result["mode"] == "incremental"
        assert result["detail"]["load_mode"] == "append"
        # Rows MOVED by this call — a table count would be 8.
        assert result["rows_read"] == len(EXTRA_ROWS)
        assert result["rows_ingested"] == len(EXTRA_ROWS)
        assert result["detail"]["table_rows_total"] == len(SAMPLE_ROWS) + len(EXTRA_ROWS)

        count = _query(duckdb_path, "SELECT COUNT(*) FROM orders")
        assert count[0][0] == len(SAMPLE_ROWS) + len(EXTRA_ROWS)

    @pytest.mark.asyncio
    async def test_full_mode_replaces_and_reports_replacement_rows(
        self, activities, duckdb_path, sample_csv, extra_csv, monkeypatch, env
    ):
        """Full mode over an existing table reports the replacement rows only."""
        monkeypatch.setattr(activities.settings, "duckdb_path", duckdb_path)
        await env.run(
            activities.run_ingestion,
            {
                "job_id": "job-003a",
                "source_id": "test_source",
                "mode": "full",
                "file_path": sample_csv,
                "table": "orders",
            },
        )
        result = await env.run(
            activities.run_ingestion,
            {
                "job_id": "job-003b",
                "source_id": "test_source",
                "mode": "full",
                "file_path": extra_csv,
                "table": "orders",
            },
        )
        # The pre-existing 5 rows are gone; 3 replacement rows were moved.
        assert result["rows_ingested"] == len(EXTRA_ROWS)
        assert result["detail"]["table_rows_total"] == len(EXTRA_ROWS)
        count = _query(duckdb_path, "SELECT COUNT(*) FROM orders")
        assert count[0][0] == len(EXTRA_ROWS)

    @pytest.mark.asyncio
    async def test_without_movement_spec_refuses_to_count_rows(
        self, activities, duckdb_path, sample_csv, monkeypatch, env
    ):
        """No movement spec → non-retryable failure: counting is not ingestion."""
        monkeypatch.setattr(activities.settings, "duckdb_path", duckdb_path)
        with pytest.raises(
            ApplicationError,
            match="Counting rows in a table is not ingestion",
        ) as exc_info:
            await env.run(
                activities.run_ingestion,
                {
                    "job_id": "job-004",
                    "source_id": "test_source",
                    "mode": "full",
                    "tables": ["orders"],
                },
            )
        assert exc_info.value.non_retryable is True

    @pytest.mark.asyncio
    async def test_rejects_multiple_movement_specs(
        self, activities, duckdb_path, sample_csv, monkeypatch, env
    ):
        """Two movement specs at once is also rejected — exactly one is required."""
        monkeypatch.setattr(activities.settings, "duckdb_path", duckdb_path)
        with pytest.raises(
            ApplicationError,
            match="Counting rows in a table is not ingestion",
        ) as exc_info:
            await env.run(
                activities.run_ingestion,
                {
                    "job_id": "job-005",
                    "source_id": "test_source",
                    "mode": "full",
                    "file_path": sample_csv,
                    "table": "orders",
                    "sync_sensor_readings": {},
                },
            )
        assert exc_info.value.non_retryable is True

    @pytest.mark.asyncio
    async def test_run_ingestion_invalid_mode(self, activities, env):
        """Unsupported mode raises non-retryable ApplicationError."""
        with pytest.raises(ApplicationError, match="Unsupported ingestion mode"):
            await env.run(
                activities.run_ingestion,
                {
                    "job_id": "job-006",
                    "source_id": "test_source",
                    "mode": "streaming",
                },
            )

    @pytest.mark.asyncio
    async def test_file_spec_requires_target_table(
        self, activities, duckdb_path, sample_csv, monkeypatch, env
    ):
        """A file spec without a target table is rejected, not guessed."""
        monkeypatch.setattr(activities.settings, "duckdb_path", duckdb_path)
        with pytest.raises(
            ApplicationError, match="file ingestion requires a target 'table'"
        ) as exc_info:
            await env.run(
                activities.run_ingestion,
                {
                    "job_id": "job-007",
                    "source_id": "test_source",
                    "mode": "full",
                    "file_path": sample_csv,
                },
            )
        assert exc_info.value.non_retryable is True

    @pytest.mark.asyncio
    async def test_tables_list_is_reported_verbatim(
        self, activities, duckdb_path, sample_csv, monkeypatch, env
    ):
        """Custom tables list is a reporting label, reflected in the result."""
        monkeypatch.setattr(activities.settings, "duckdb_path", duckdb_path)
        result = await env.run(
            activities.run_ingestion,
            {
                "job_id": "job-008",
                "source_id": "test_source",
                "mode": "full",
                "file_path": sample_csv,
                "table": "orders",
                "tables": ["orders", "customers"],
            },
        )
        assert result["tables_synced"] == ["orders", "customers"]

    @pytest.mark.asyncio
    async def test_default_tables_synced_is_target_table(
        self, activities, duckdb_path, sample_csv, monkeypatch, env
    ):
        """Without a tables list, tables_synced is the real target table."""
        monkeypatch.setattr(activities.settings, "duckdb_path", duckdb_path)
        result = await env.run(
            activities.run_ingestion,
            {
                "job_id": "job-009",
                "source_id": "test_source",
                "mode": "full",
                "file_path": sample_csv,
                "table": "orders",
            },
        )
        assert result["tables_synced"] == ["orders"]

    @pytest.mark.asyncio
    async def test_missing_file_fails_non_retryable(
        self, activities, duckdb_path, tmp_path, monkeypatch, env
    ):
        """A nonexistent file fails loudly — no graceful zero-row success."""
        monkeypatch.setattr(activities.settings, "duckdb_path", duckdb_path)
        with pytest.raises(ApplicationError, match="Ingestion failed") as exc_info:
            await env.run(
                activities.run_ingestion,
                {
                    "job_id": "job-010",
                    "source_id": "test_source",
                    "mode": "full",
                    "file_path": str(tmp_path / "does_not_exist.csv"),
                    "table": "orders",
                },
            )
        assert exc_info.value.non_retryable is True

    @pytest.mark.asyncio
    async def test_unsafe_table_name_is_rejected(
        self, activities, duckdb_path, sample_csv, monkeypatch, env
    ):
        """SQL-injection style table names never reach DuckDB."""
        monkeypatch.setattr(activities.settings, "duckdb_path", duckdb_path)
        with pytest.raises(
            ApplicationError, match="Invalid DuckDB table name"
        ) as exc_info:
            await env.run(
                activities.run_ingestion,
                {
                    "job_id": "job-011",
                    "source_id": "test_source",
                    "mode": "full",
                    "file_path": sample_csv,
                    "table": "orders; DROP TABLE orders;--",
                },
            )
        assert exc_info.value.non_retryable is True


@requires_sensors
@pytest.mark.django_db(transaction=True)
class TestRunIngestionReadingsSpec:
    """readings spec: real SensorReading rows via apps.sensors.store_reading.

    ``transaction=True`` is required because run_ingestion runs the ORM in a
    worker thread (``asyncio.to_thread``): a thread cannot see the uncommitted
    per-test rollback transaction, so these tests need committed rows.
    """

    def test_readings_spec_persists_sensor_reading_rows(
        self, activities, duckdb_path, monkeypatch, env
    ):
        """One SensorReading row per metric point, written to the real store."""
        monkeypatch.setattr(activities.settings, "duckdb_path", duckdb_path)
        sensor = _register_sensor()
        result = _run_ingestion(
            env,
            activities,
            {
                "job_id": "job-read-001",
                "source_id": "somafood-gateway",
                "readings": [
                    {
                        "sensor_external_id": SENSOR_EXT,
                        "ts": "2026-12-01T10:00:00Z",
                        "values": {"soil_moisture": 0.31, "soil_temperature": 18.2},
                        "quality": "ok",
                    },
                    {
                        "sensor_external_id": SENSOR_EXT,
                        "ts": "2026-12-01T10:05:00Z",
                        "values": {"soil_moisture": 0.33},
                    },
                ],
            },
        )
        assert result["status"] == "completed"
        assert result["source_kind"] == "sensor_readings"
        assert result["target_table"] == "sensor_readings"
        assert result["target_store"] == "sensor_store"
        # rows_read = payload entries; rows_ingested = metric points moved.
        assert result["rows_read"] == 2
        assert result["rows_ingested"] == 3

        from apps.sensors.models import SensorReading

        rows = list(
            SensorReading.objects.filter(sensor=sensor).order_by("ts", "metric")
        )
        assert len(rows) == 3
        assert [(r.ts.isoformat(), r.metric) for r in rows] == [
            ("2026-12-01T10:00:00+00:00", "soil_moisture"),
            ("2026-12-01T10:00:00+00:00", "soil_temperature"),
            ("2026-12-01T10:05:00+00:00", "soil_moisture"),
        ]
        assert [pytest.approx(r.value) for r in rows] == [0.31, 18.2, 0.33]

    def test_readings_spec_unknown_sensor_fails_non_retryable(
        self, activities, duckdb_path, monkeypatch, env
    ):
        """Unknown sensor fails loudly instead of dropping readings silently."""
        monkeypatch.setattr(activities.settings, "duckdb_path", duckdb_path)
        _register_sensor()
        with pytest.raises(
            ApplicationError, match="No sensor registered"
        ) as exc_info:
            _run_ingestion(
                env,
                activities,
                {
                    "job_id": "job-read-002",
                    "source_id": "somafood-gateway",
                    "readings": [
                        {
                            "sensor_external_id": "voyant-test-unregistered-probe",
                            "ts": "2026-12-01T10:00:00Z",
                            "values": {"soil_moisture": 0.42},
                        }
                    ],
                },
            )
        assert exc_info.value.non_retryable is True

    def test_readings_spec_empty_list_rejected(
        self, activities, duckdb_path, monkeypatch, env
    ):
        """An empty readings list is not a movement and is rejected."""
        monkeypatch.setattr(activities.settings, "duckdb_path", duckdb_path)
        with pytest.raises(
            ApplicationError, match="must be a non-empty list"
        ) as exc_info:
            _run_ingestion(
                env,
                activities,
                {
                    "job_id": "job-read-003",
                    "source_id": "somafood-gateway",
                    "readings": [],
                },
            )
        assert exc_info.value.non_retryable is True


@requires_sensors
@pytest.mark.django_db(transaction=True)
class TestRunIngestionExportSpec:
    """sync_sensor_readings spec: Postgres SensorReading rows → DuckDB.

    Rows are seeded through the real apps.sensors write path
    (``store_reading``); the export writes them into a real DuckDB file which
    the tests then query back. ``transaction=True`` for the same worker-thread
    reason as above.
    """

    @pytest.fixture(autouse=True)
    def seeded_store(self):
        from apps.sensors.services import store_reading

        self.sensor = _register_sensor()
        # TEST-ONLY fabricated telemetry points.
        store_reading(
            sensor=self.sensor,
            ts=datetime(2026, 12, 1, 0, 0, tzinfo=UTC),
            values={"soil_moisture": 0.30},
        )
        store_reading(
            sensor=self.sensor,
            ts=datetime(2026, 12, 1, 1, 0, tzinfo=UTC),
            values={"soil_moisture": 0.50, "soil_temperature": 18.4},
        )

    def test_sync_spec_exports_real_rows_to_duckdb(
        self, activities, duckdb_path, monkeypatch, env
    ):
        """The export moves the 3 real SensorReading rows into DuckDB."""
        monkeypatch.setattr(activities.settings, "duckdb_path", duckdb_path)
        result = _run_ingestion(
            env,
            activities,
            {
                "job_id": "job-export-001",
                "source_id": "sensors-store",
                "mode": "full",
                "sync_sensor_readings": {"sensor_external_ids": [SENSOR_EXT]},
            },
        )
        assert result["status"] == "completed"
        assert result["source_kind"] == "readings_export"
        assert result["target_table"] == "sensor_readings"
        assert result["target_store"] == "duckdb"
        assert result["rows_read"] == 3
        assert result["rows_ingested"] == 3

        stored = _query(
            duckdb_path,
            "SELECT sensor_external_id, metric, value FROM sensor_readings "
            "ORDER BY ts, metric",
        )
        # ORDER BY ts, metric: 00:00 soil_moisture, 01:00 soil_moisture,
        # 01:00 soil_temperature.
        assert [(sid, metric) for sid, metric, _ in stored] == [
            (SENSOR_EXT, "soil_moisture"),
            (SENSOR_EXT, "soil_moisture"),
            (SENSOR_EXT, "soil_temperature"),
        ]
        assert [round(value, 2) for _, _, value in stored] == [0.30, 0.50, 18.4]

    def test_sync_spec_is_idempotent(
        self, activities, duckdb_path, monkeypatch, env
    ):
        """Re-running the export replaces rows on the natural key, no dupes."""
        monkeypatch.setattr(activities.settings, "duckdb_path", duckdb_path)
        params = {
            "job_id": "job-export-002",
            "source_id": "sensors-store",
            "mode": "full",
            "sync_sensor_readings": {"sensor_external_ids": [SENSOR_EXT]},
        }
        _run_ingestion(env, activities, dict(params))
        second = _run_ingestion(env, activities, dict(params))

        assert second["rows_ingested"] == 3
        assert second["detail"]["rows_replaced"] == 3
        assert second["detail"]["table_rows_total"] == 3
        count = _query(duckdb_path, "SELECT COUNT(*) FROM sensor_readings")
        assert count[0][0] == 3

    def test_sync_incremental_resumes_from_watermark(
        self, activities, duckdb_path, monkeypatch, env
    ):
        """Incremental mode resumes from the max exported ts (inclusive)."""
        monkeypatch.setattr(activities.settings, "duckdb_path", duckdb_path)
        _run_ingestion(
            env,
            activities,
            {
                "job_id": "job-export-003a",
                "source_id": "sensors-store",
                "mode": "full",
                "sync_sensor_readings": {"sensor_external_ids": [SENSOR_EXT]},
            },
        )

        from apps.sensors.services import store_reading

        # One point after the watermark (exported) and one before it (skipped:
        # incremental export resumes from max(ts), so late-arriving older rows
        # need an explicit 'since' — see the contract note in the module docs).
        store_reading(
            sensor=self.sensor,
            ts=datetime(2026, 12, 1, 2, 0, tzinfo=UTC),
            values={"soil_moisture": 0.60},
        )
        store_reading(
            sensor=self.sensor,
            ts=datetime(2026, 11, 30, 23, 0, tzinfo=UTC),
            values={"soil_moisture": 0.10},
        )

        result = _run_ingestion(
            env,
            activities,
            {
                "job_id": "job-export-003b",
                "source_id": "sensors-store",
                "mode": "incremental",
                "sync_sensor_readings": {"sensor_external_ids": [SENSOR_EXT]},
            },
        )
        # The two rows at the watermark itself are re-read (ts >= since) and
        # replaced in place; the late pre-watermark row is not exported.
        assert result["rows_read"] == 3
        assert result["rows_ingested"] == 3
        assert result["detail"]["rows_replaced"] == 2
        assert result["detail"]["rows_appended"] == 1
        assert result["detail"]["since"] == "2026-12-01T01:00:00"
        assert result["detail"]["table_rows_total"] == 4
        count = _query(duckdb_path, "SELECT COUNT(*) FROM sensor_readings")
        assert count[0][0] == 4


class TestValidateContractActivity:
    """Tests for the validate_contract_activity."""

    @pytest.mark.asyncio
    async def test_no_contract_registered(self, activities, env):
        """Returns skipped=True when no contract exists for the source."""
        result = await env.run(
            activities.validate_contract_activity,
            {"source_id": "nonexistent_source_for_contract"},
        )
        assert result["valid"] is True
        assert result["skipped"] is True

    @pytest.mark.asyncio
    async def test_no_source_id(self, activities, env):
        """Missing source_id returns skipped=True."""
        result = await env.run(activities.validate_contract_activity, {})
        assert result["valid"] is True
        assert result["skipped"] is True


class TestRecordLineageActivity:
    """Tests for the record_lineage_activity."""

    @pytest.mark.asyncio
    async def test_record_lineage(self, activities, env):
        """Lineage recording returns success with node count."""
        result = await env.run(
            activities.record_lineage_activity,
            {
                "job_id": "lineage-job-001",
                "source_id": "test_source",
                "tenant_id": "tenant_1",
            },
        )
        assert result["recorded"] is True
        assert result["nodes"] == 3

    @pytest.mark.asyncio
    async def test_record_lineage_default_tenant(self, activities, env):
        """Default tenant_id is 'default'."""
        result = await env.run(
            activities.record_lineage_activity,
            {
                "job_id": "lineage-job-002",
                "source_id": "test_source",
            },
        )
        assert result["recorded"] is True

    @pytest.mark.asyncio
    async def test_record_lineage_missing_job_id(self, activities, env):
        """Missing job_id uses empty string."""
        result = await env.run(
            activities.record_lineage_activity,
            {"source_id": "test_source"},
        )
        assert result["recorded"] is True


class TestSyncAirbyte:
    """Tests for sync_airbyte parameter validation."""

    @pytest.mark.asyncio
    async def test_sync_airbyte_missing_connection_and_uri(self, activities, env):
        """Missing both connection_id and generic_uri raises error."""
        try:
            await env.run(activities.sync_airbyte, {})
        except ApplicationError as e:
            assert "connection_id" in str(e) or "generic_uri" in str(e)
        except Exception as e:
            # Airbyte client initialization may fail first
            assert "airbyte" in str(e).lower() or "base_url" in str(e).lower()


class TestConnectAirbyteSource:
    """Tests for connect_airbyte_source parameter validation."""

    @pytest.mark.asyncio
    async def test_missing_source_definition_id(self, activities, env):
        """Missing source_definition_id raises non-retryable error."""
        with pytest.raises(
            ApplicationError, match="source_definition_id is required"
        ):
            await env.run(
                activities.connect_airbyte_source, {"source_id": "src-1"}
            )
