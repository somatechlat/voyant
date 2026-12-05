"""Integration tests: the ingest write path (file -> DuckDB) is real data movement.

These tests exercise ``DirectFileIngester`` and the ``run_ingestion`` Temporal
activity against a real DuckDB database file. The CSV rows below are TEST-ONLY
fabricated telemetry used as input; the assertions verify the rows actually land
in DuckDB and that reported counts are rows written — never table counts.

Run: uv run pytest tests/integration/ -q
"""

from __future__ import annotations

import csv

import duckdb
import pytest
from temporalio.exceptions import ApplicationError

from apps.ingestion.lib.direct_utils import DirectFileIngester

pytestmark = pytest.mark.integration

# TEST-ONLY fabricated telemetry rows (not real agronomy data).
SAMPLE_ROWS = [
    {
        "ts": "2026-12-01T00:00:00Z",
        "sensor_external_id": "sf-farm1-secA-probe-01",
        "metric": "soil_moisture",
        "value": 0.31,
        "quality": "ok",
    },
    {
        "ts": "2026-12-01T00:15:00Z",
        "sensor_external_id": "sf-farm1-secA-probe-01",
        "metric": "soil_moisture",
        "value": 0.33,
        "quality": "ok",
    },
    {
        "ts": "2026-12-01T00:15:00Z",
        "sensor_external_id": "sf-farm1-secA-probe-01",
        "metric": "soil_temperature",
        "value": 18.4,
        "quality": "ok",
    },
]

EXTRA_ROWS = [
    {
        "ts": "2026-12-01T00:30:00Z",
        "sensor_external_id": "sf-farm1-secA-probe-01",
        "metric": "soil_moisture",
        "value": 0.35,
        "quality": "ok",
    },
    {
        "ts": "2026-12-01T00:30:00Z",
        "sensor_external_id": "sf-farm1-secA-probe-01",
        "metric": "soil_temperature",
        "value": 18.6,
        "quality": "suspect",
    },
]


def _write_csv(path, rows):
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


class TestDirectFileIngesterWritePath:
    """DirectFileIngester must move rows and report rows written honestly."""

    def test_fresh_table_rows_written_equals_file_rows(self, duckdb_path, sample_csv):
        ingester = DirectFileIngester(db_path=duckdb_path)
        try:
            result = ingester.ingest_file(sample_csv, "sensor_readings_file")
        finally:
            ingester.conn.close()

        assert result["status"] == "success"
        assert result["rows"] == len(SAMPLE_ROWS)
        assert result["rows_total"] == len(SAMPLE_ROWS)
        assert result["mode"] == "append"

        conn = duckdb.connect(duckdb_path)
        try:
            stored = conn.execute(
                "SELECT ts::VARCHAR, sensor_external_id, metric, value, quality "
                "FROM sensor_readings_file ORDER BY ts, metric"
            ).fetchall()
        finally:
            conn.close()
        assert len(stored) == len(SAMPLE_ROWS)
        assert stored[0][1] == "sf-farm1-secA-probe-01"

    def test_append_writes_only_the_new_rows(self, duckdb_path, sample_csv, extra_csv):
        ingester = DirectFileIngester(db_path=duckdb_path)
        try:
            first = ingester.ingest_file(sample_csv, "sensor_readings_file")
            second = ingester.ingest_file(extra_csv, "sensor_readings_file")
        finally:
            ingester.conn.close()

        assert first["rows"] == len(SAMPLE_ROWS)
        # Appending must actually add rows (not silently no-op) and report
        # only the rows written by this call — not the table total.
        assert second["rows"] == len(EXTRA_ROWS)
        assert second["rows_total"] == len(SAMPLE_ROWS) + len(EXTRA_ROWS)

        conn = duckdb.connect(duckdb_path)
        try:
            count = conn.execute("SELECT COUNT(*) FROM sensor_readings_file").fetchone()
        finally:
            conn.close()
        assert count[0] == len(SAMPLE_ROWS) + len(EXTRA_ROWS)

    def test_replace_rebuilds_table_from_file(self, duckdb_path, sample_csv, extra_csv):
        ingester = DirectFileIngester(db_path=duckdb_path)
        try:
            ingester.ingest_file(sample_csv, "sensor_readings_file")
            result = ingester.ingest_file(
                extra_csv, "sensor_readings_file", mode="replace"
            )
        finally:
            ingester.conn.close()

        assert result["rows"] == len(EXTRA_ROWS)
        assert result["rows_total"] == len(EXTRA_ROWS)

    def test_rejects_invalid_table_identifier(self, duckdb_path, sample_csv):
        ingester = DirectFileIngester(db_path=duckdb_path)
        try:
            with pytest.raises(Exception, match="Invalid DuckDB table name"):
                ingester.ingest_file(sample_csv, "sensor_readings_file; DROP TABLE x;--")
        finally:
            ingester.conn.close()

    def test_rejects_unknown_mode(self, duckdb_path, sample_csv):
        ingester = DirectFileIngester(db_path=duckdb_path)
        try:
            with pytest.raises(Exception, match="Unsupported ingest mode"):
                ingester.ingest_file(sample_csv, "sensor_readings_file", mode="upsert")
        finally:
            ingester.conn.close()


class TestRunIngestionFileMovement:
    """run_ingestion with a file spec must move rows and report rows written."""

    @pytest.mark.asyncio
    async def test_full_mode_replaces_table(
        self, ingest_activities, activity_env, sample_csv
    ):
        from apps.worker.activities.ingest_activities import IngestActivities

        assert isinstance(ingest_activities, IngestActivities)
        result = await activity_env.run(
            ingest_activities.run_ingestion,
            {
                "job_id": "job-file-001",
                "source_id": "somafood-telemetry-export",
                "mode": "full",
                "file_path": sample_csv,
                "table": "sensor_readings_file",
            },
        )
        assert result["status"] == "completed"
        assert result["source_kind"] == "file"
        assert result["target_store"] == "duckdb"
        assert result["rows_read"] == len(SAMPLE_ROWS)
        assert result["rows_ingested"] == len(SAMPLE_ROWS)
        assert result["tables_synced"] == ["sensor_readings_file"]
        assert result["completed_at"].endswith("Z")

    @pytest.mark.asyncio
    async def test_incremental_mode_appends(
        self, ingest_activities, activity_env, sample_csv
    ):
        await activity_env.run(
            ingest_activities.run_ingestion,
            {
                "job_id": "job-file-002",
                "source_id": "somafood-telemetry-export",
                "mode": "incremental",
                "file_path": sample_csv,
                "table": "sensor_readings_file",
            },
        )
        result = await activity_env.run(
            ingest_activities.run_ingestion,
            {
                "job_id": "job-file-003",
                "source_id": "somafood-telemetry-export",
                "mode": "incremental",
                "file_path": sample_csv,
                "table": "sensor_readings_file",
            },
        )
        # Second incremental load appends the same rows again — the count
        # reported must be the rows written by this call.
        assert result["rows_ingested"] == len(SAMPLE_ROWS)
        assert result["detail"]["table_rows_total"] == 2 * len(SAMPLE_ROWS)

        conn = duckdb.connect(ingest_activities.settings.duckdb_path)
        try:
            count = conn.execute("SELECT COUNT(*) FROM sensor_readings_file").fetchone()
        finally:
            conn.close()
        assert count[0] == 2 * len(SAMPLE_ROWS)

    @pytest.mark.asyncio
    async def test_missing_movement_spec_fails_non_retryable(
        self, ingest_activities, activity_env
    ):
        """Counting rows is not ingestion: a spec-less job must fail honestly."""
        with pytest.raises(ApplicationError, match="data-movement spec") as exc_info:
            await activity_env.run(
                ingest_activities.run_ingestion,
                {"job_id": "job-file-004", "source_id": "test_source", "mode": "full"},
            )
        assert exc_info.value.non_retryable is True

    @pytest.mark.asyncio
    async def test_two_movement_specs_rejected(self, ingest_activities, activity_env, sample_csv):
        with pytest.raises(ApplicationError, match="exactly one data-movement spec"):
            await activity_env.run(
                ingest_activities.run_ingestion,
                {
                    "job_id": "job-file-005",
                    "source_id": "src",
                    "file_path": sample_csv,
                    "table": "sensor_readings_file",
                    "readings": [],
                },
            )

    @pytest.mark.asyncio
    async def test_invalid_mode_rejected(self, ingest_activities, activity_env):
        with pytest.raises(ApplicationError, match="Unsupported ingestion mode"):
            await activity_env.run(
                ingest_activities.run_ingestion,
                {
                    "job_id": "job-file-006",
                    "source_id": "src",
                    "mode": "streaming",
                    "file_path": "x.csv",
                    "table": "sensor_readings_file",
                },
            )

    @pytest.mark.asyncio
    async def test_file_spec_requires_table(self, ingest_activities, activity_env, sample_csv):
        with pytest.raises(ApplicationError, match="target 'table'"):
            await activity_env.run(
                ingest_activities.run_ingestion,
                {
                    "job_id": "job-file-007",
                    "source_id": "src",
                    "file_path": sample_csv,
                },
            )
