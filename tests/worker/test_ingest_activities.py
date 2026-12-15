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

import pytest
from temporalio.exceptions import ApplicationError

from .ingest_activities_support import EXTRA_ROWS, RESULT_KEYS, SAMPLE_ROWS, _query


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
