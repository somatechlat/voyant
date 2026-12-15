"""Fail-closed contract tests for the readings analytics store.

Counts reported by the upsert/sync path must be real: a malformed DuckDB
result relation is a failure, never a fabricated ``0`` count, and a row that
is missing its required ``value`` key must raise instead of silently storing
a fabricated NULL.

Pure unit tests: the DuckDB connection is replaced by a test double. No DB.
"""

from __future__ import annotations

import pytest

from apps.ingestion.lib import readings_analytics


class _MalformedConn:
    """Test double: every result relation is empty/malformed."""

    def execute(self, sql, params=None):
        return self

    def executemany(self, sql, values):
        return self

    def fetchone(self):
        return None

    def close(self):
        pass


def _valid_row(**overrides):
    row = {
        "reading_id": "r1",
        "sensor_id": "s1",
        "sensor_external_id": "sf-probe-01",
        "ts": "2026-12-01T00:00:00Z",
        "metric": "soil_moisture",
        "value": 0.42,
        "quality": "ok",
    }
    row.update(overrides)
    return row


class TestUpsertCountsAreReal:
    def test_malformed_delete_count_raises_instead_of_defaulting_zero(self, monkeypatch):
        monkeypatch.setattr(
            readings_analytics, "_connect", lambda db_path=None: _MalformedConn()
        )
        with pytest.raises(RuntimeError, match="no row count"):
            readings_analytics.upsert_readings([_valid_row()], db_path="ignored.duckdb")

    def test_row_without_value_key_raises_instead_of_storing_null(self):
        row = _valid_row()
        del row["value"]
        with pytest.raises(KeyError):
            readings_analytics.upsert_readings([row], db_path="ignored.duckdb")


class TestSyncTotalsAreReal:
    def test_malformed_total_count_raises_instead_of_defaulting_zero(self, monkeypatch):
        monkeypatch.setattr(
            readings_analytics, "iter_reading_rows", lambda **kwargs: iter(())
        )
        monkeypatch.setattr(
            readings_analytics, "_connect", lambda db_path=None: _MalformedConn()
        )
        with pytest.raises(RuntimeError, match="no row count"):
            readings_analytics.sync_sensor_readings(db_path="ignored.duckdb")
