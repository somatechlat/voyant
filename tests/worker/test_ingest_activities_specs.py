"""run_ingestion readings-spec and sync_sensor_readings export-spec tests."""

from __future__ import annotations

from datetime import UTC, datetime

import pytest
from temporalio.exceptions import ApplicationError

from .ingest_activities_support import (
    SENSOR_EXT,
    _query,
    _register_sensor,
    _run_ingestion,
    requires_sensors,
)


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
