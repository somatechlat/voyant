"""Integration tests: readings -> DuckDB analytics (real SQL, real results).

Part A exercises the DuckDB analytics engine (upsert + query helpers) against a
real DuckDB file. The rows inserted there are TEST-ONLY fabricated telemetry
clearly marked below — the assertions verify the SQL semantics of the helpers.

Part B exercises the full path (sensors store -> DuckDB export -> query helpers
and the ``run_ingestion`` export/push specs). It requires the ``apps.sensors``
module (contract: docs/INTEGRATION_SOMAFOOD.md) and skips when the module is not
installed in the working tree.

Run: uv run pytest tests/integration/ -q
"""

from __future__ import annotations

import importlib.util
from datetime import UTC, datetime

import pytest
from temporalio.exceptions import ApplicationError

from apps.ingestion.lib.readings_analytics import (
    latest_per_sensor_metric,
    rollup,
    sync_sensor_readings,
    upsert_readings,
    window_stats,
)

pytestmark = pytest.mark.integration

SENSORS_AVAILABLE = importlib.util.find_spec("apps.sensors") is not None
requires_sensors = pytest.mark.skipif(
    not SENSORS_AVAILABLE,
    reason="apps.sensors not installed — coded against docs/INTEGRATION_SOMAFOOD.md contract",
)

SENSOR_A = "sf-farm1-secA-probe-01"
SENSOR_B = "sf-farm2-secC-probe-07"
TENANT = "test-tenant-readings-export"

# TEST-ONLY fabricated telemetry rows (not real agronomy data).
FIXTURE_ROWS = [
    {
        "reading_id": "r1",
        "sensor_id": "s1",
        "sensor_external_id": SENSOR_A,
        "ts": datetime(2026, 12, 1, 0, 0),
        "metric": "soil_moisture",
        "value": 0.30,
        "quality": "ok",
    },
    {
        "reading_id": "r2",
        "sensor_id": "s1",
        "sensor_external_id": SENSOR_A,
        "ts": datetime(2026, 12, 1, 1, 0),
        "metric": "soil_moisture",
        "value": 0.50,
        "quality": "ok",
    },
    {
        "reading_id": "r3",
        "sensor_id": "s1",
        "sensor_external_id": SENSOR_A,
        "ts": datetime(2026, 12, 1, 2, 0),
        "metric": "soil_moisture",
        "value": 0.40,
        "quality": "suspect",
    },
    {
        "reading_id": "r4",
        "sensor_id": "s2",
        "sensor_external_id": SENSOR_B,
        "ts": datetime(2026, 12, 1, 1, 30),
        "metric": "air_temperature",
        "value": 21.5,
        "quality": "ok",
    },
]


class TestUpsertSemantics:
    """upsert_readings writes real rows and reports real counts."""

    def test_upsert_counts_writes_not_table_totals(self, duckdb_path):
        first = upsert_readings(FIXTURE_ROWS[:2], db_path=duckdb_path)
        assert first["rows_written"] == 2
        assert first["rows_appended"] == 2
        assert first["rows_replaced"] == 0
        assert first["table_rows_total"] == 2

        # Same natural keys again: replaced in place, no duplicates.
        again = upsert_readings(FIXTURE_ROWS[:2], db_path=duckdb_path)
        assert again["rows_written"] == 2
        assert again["rows_replaced"] == 2
        assert again["rows_appended"] == 0
        assert again["table_rows_total"] == 2

        merged = upsert_readings(FIXTURE_ROWS, db_path=duckdb_path)
        assert merged["rows_written"] == 4
        assert merged["rows_replaced"] == 2
        assert merged["rows_appended"] == 2
        assert merged["table_rows_total"] == 4

    def test_value_correction_replaces_point(self, duckdb_path):
        corrected = dict(FIXTURE_ROWS[0], value=0.99)
        upsert_readings([FIXTURE_ROWS[0]], db_path=duckdb_path)
        upsert_readings([corrected], db_path=duckdb_path)

        latest = latest_per_sensor_metric(
            db_path=duckdb_path, metrics=["soil_moisture"],
            sensor_external_ids=[SENSOR_A],
        )
        assert latest == [
            {
                "sensor_external_id": SENSOR_A,
                "metric": "soil_moisture",
                "ts": datetime(2026, 12, 1, 0, 0),
                "value": 0.99,
                "quality": "ok",
            }
        ]


class TestQueryHelpers:
    """Real SQL over the synced table: latest, window stats, rollups."""

    @pytest.fixture(autouse=True)
    def seeded(self, duckdb_path):
        upsert_readings(FIXTURE_ROWS, db_path=duckdb_path)
        self.db_path = duckdb_path

    def test_latest_value_per_sensor_metric(self):
        rows = latest_per_sensor_metric(db_path=self.db_path)
        by_key = {(r["sensor_external_id"], r["metric"]): r for r in rows}
        assert set(by_key) == {
            (SENSOR_A, "soil_moisture"),
            (SENSOR_B, "air_temperature"),
        }
        assert by_key[(SENSOR_A, "soil_moisture")]["value"] == 0.40
        assert by_key[(SENSOR_A, "soil_moisture")]["ts"] == datetime(2026, 12, 1, 2, 0)
        assert by_key[(SENSOR_B, "air_temperature")]["value"] == 21.5

    def test_window_stats_min_avg_max(self):
        rows = window_stats(
            db_path=self.db_path,
            start="2026-12-01T00:00:00Z",
            end="2026-12-01T02:00:00Z",  # half-open: excludes the 02:00 point
            sensor_external_ids=[SENSOR_A],
            metrics=["soil_moisture"],
        )
        assert len(rows) == 1
        row = rows[0]
        assert row["samples"] == 2
        assert row["min_value"] == 0.30
        assert row["max_value"] == 0.50
        assert row["avg_value"] == pytest.approx(0.40)
        assert row["first_ts"] == datetime(2026, 12, 1, 0, 0)
        assert row["last_ts"] == datetime(2026, 12, 1, 1, 0)

    def test_window_stats_respects_metric_filter(self):
        rows = window_stats(
            db_path=self.db_path,
            start="2026-11-30T00:00:00Z",
            end="2026-12-02T00:00:00Z",
            metrics=["air_temperature"],
        )
        assert len(rows) == 1
        assert rows[0]["sensor_external_id"] == SENSOR_B
        assert rows[0]["max_value"] == 21.5

    def test_hourly_rollup(self):
        rows = rollup(
            db_path=self.db_path,
            start="2026-12-01T00:00:00Z",
            end="2026-12-01T03:00:00Z",
            granularity="hour",
            sensor_external_ids=[SENSOR_A],
        )
        assert [r["bucket"] for r in rows] == [
            datetime(2026, 12, 1, 0, 0),
            datetime(2026, 12, 1, 1, 0),
            datetime(2026, 12, 1, 2, 0),
        ]
        assert [r["samples"] for r in rows] == [1, 1, 1]
        assert [r["avg_value"] for r in rows] == [0.30, 0.50, 0.40]

    def test_daily_rollup_aggregates_the_day(self):
        rows = rollup(
            db_path=self.db_path,
            start="2026-12-01T00:00:00Z",
            end="2026-12-02T00:00:00Z",
            granularity="day",
            sensor_external_ids=[SENSOR_A],
        )
        assert len(rows) == 1
        assert rows[0]["bucket"] == datetime(2026, 12, 1, 0, 0)
        assert rows[0]["samples"] == 3
        assert rows[0]["min_value"] == 0.30
        assert rows[0]["max_value"] == 0.50

    def test_rollup_rejects_unknown_granularity(self):
        with pytest.raises(ValueError, match="Unsupported granularity"):
            rollup(
                db_path=self.db_path,
                start="2026-12-01T00:00:00Z",
                end="2026-12-02T00:00:00Z",
                granularity="minute",
            )


class TestSensorStoreUnavailable:
    """Without apps.sensors, the adapter fails loudly — never fakes success."""

    @pytest.mark.skipif(SENSORS_AVAILABLE, reason="apps.sensors is installed")
    def test_sync_raises_when_store_missing(self, duckdb_path):
        from apps.ingestion.lib.sensor_store import SensorStoreUnavailable

        with pytest.raises(SensorStoreUnavailable, match="Sensor store unavailable"):
            sync_sensor_readings(db_path=duckdb_path)

    @pytest.mark.skipif(SENSORS_AVAILABLE, reason="apps.sensors is installed")
    @pytest.mark.asyncio
    async def test_run_ingestion_export_fails_non_retryable(
        self, ingest_activities, activity_env
    ):
        with pytest.raises(ApplicationError, match="Sensor store unavailable") as exc_info:
            await activity_env.run(
                ingest_activities.run_ingestion,
                {
                    "job_id": "job-export-000",
                    "source_id": "sensors-store",
                    "sync_sensor_readings": {},
                },
            )
        assert exc_info.value.non_retryable is True


# ── Full path: sensors store -> DuckDB -> query helpers (needs apps.sensors) ──


def _register_sensor(external_id: str):
    """Provision a sensor via the real apps.sensors provisioning service.

    Ensures the ``soil_moisture`` SensorType catalog entry exists (it is seeded
    by apps.sensors migration 0002; the ``transaction=True`` DB teardown flush
    wipes seed rows between tests, so re-ensure it here). Then registers the
    device through the real provisioning service. Contract:
    docs/INTEGRATION_SOMAFOOD.md.
    """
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
        farm_ref="farm-test-01",
        section_ref="section-test-A",
    )[0]


@requires_sensors
@pytest.mark.django_db(transaction=True)
class TestFullReadingsExportPath:
    """SensorReading rows (Postgres) exported to DuckDB and queried for real.

    ``transaction=True`` because ``run_ingestion`` executes the ORM in a worker
    thread (``asyncio.to_thread``): a thread cannot see the uncommitted
    per-test rollback transaction, so this class needs committed rows.
    """

    @pytest.fixture(autouse=True)
    def seeded_store(self, duckdb_path):
        from apps.ingestion.lib.sensor_store import push_readings

        self.duckdb_path = duckdb_path
        self.sensor = _register_sensor(SENSOR_A)
        pushed = push_readings(
            [
                {
                    "sensor_external_id": SENSOR_A,
                    "ts": "2026-12-01T00:00:00Z",
                    "values": {"soil_moisture": 0.30},
                    "quality": "ok",
                },
                {
                    "sensor_external_id": SENSOR_A,
                    "ts": "2026-12-01T01:00:00Z",
                    "values": {"soil_moisture": 0.50, "soil_temperature": 18.4},
                    "quality": "ok",
                },
            ]
        )
        assert pushed["readings_received"] == 2
        assert pushed["points_written"] == 3

    def test_export_moves_rows_and_is_idempotent(self):
        first = sync_sensor_readings(db_path=self.duckdb_path)
        assert first["rows_read"] == 3
        assert first["rows_written"] == 3
        assert first["table_rows_total"] == 3

        second = sync_sensor_readings(db_path=self.duckdb_path)
        assert second["rows_written"] == 3
        assert second["rows_replaced"] == 3
        assert second["table_rows_total"] == 3

    def test_query_helpers_see_exported_rows(self):
        sync_sensor_readings(db_path=self.duckdb_path)
        latest = latest_per_sensor_metric(
            db_path=self.duckdb_path, sensor_external_ids=[SENSOR_A]
        )
        by_metric = {r["metric"]: r for r in latest}
        assert by_metric["soil_moisture"]["value"] == 0.50
        assert by_metric["soil_temperature"]["value"] == 18.4

        stats = window_stats(
            db_path=self.duckdb_path,
            start="2026-12-01T00:00:00Z",
            end="2026-12-02T00:00:00Z",
            sensor_external_ids=[SENSOR_A],
            metrics=["soil_moisture"],
        )
        assert stats[0]["samples"] == 2
        assert stats[0]["min_value"] == 0.30
        assert stats[0]["max_value"] == 0.50

    @pytest.mark.asyncio
    async def test_run_ingestion_export_spec(self, ingest_activities, activity_env):
        result = await activity_env.run(
            ingest_activities.run_ingestion,
            {
                "job_id": "job-export-001",
                "source_id": "sensors-store",
                "mode": "full",
                "sync_sensor_readings": {"sensor_external_ids": [SENSOR_A]},
            },
        )
        assert result["source_kind"] == "readings_export"
        assert result["target_store"] == "duckdb"
        assert result["rows_read"] == 3
        assert result["rows_ingested"] == 3

    @pytest.mark.asyncio
    async def test_run_ingestion_push_spec(self, ingest_activities, activity_env):
        result = await activity_env.run(
            ingest_activities.run_ingestion,
            {
                "job_id": "job-push-001",
                "source_id": "somafood-gateway",
                "readings": [
                    {
                        "sensor_external_id": SENSOR_A,
                        "ts": datetime(2026, 12, 1, 2, 0, tzinfo=UTC),
                        "values": {"soil_moisture": 0.42},
                        "quality": "ok",
                    }
                ],
            },
        )
        assert result["source_kind"] == "sensor_readings"
        assert result["target_store"] == "sensor_store"
        assert result["rows_read"] == 1
        assert result["rows_ingested"] == 1

    @pytest.mark.asyncio
    async def test_run_ingestion_push_unknown_sensor_fails(
        self, ingest_activities, activity_env
    ):
        with pytest.raises(ApplicationError, match="No sensor registered"):
            await activity_env.run(
                ingest_activities.run_ingestion,
                {
                    "job_id": "job-push-002",
                    "source_id": "somafood-gateway",
                    "readings": [
                        {
                            "sensor_external_id": "sf-unknown-probe-99",
                            "ts": "2026-12-01T02:00:00Z",
                            "values": {"soil_moisture": 0.42},
                        }
                    ],
                },
            )
