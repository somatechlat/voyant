"""Fail-closed contract tests for DirectFileIngester (file → DuckDB ingestion).

A DuckDB error must never be treated as "the table is missing": that misreads
a real failure as absence and silently DROPs a live table. Table absence is
only ever established through the explicit catalog lookup (``_table_exists``).
"""

from __future__ import annotations

import duckdb
import pytest

from apps.core.lib.errors import IngestionError
from apps.ingestion.lib.direct_utils import DirectFileIngester


class _ExplodingConn:
    """Test double: every query fails with a duckdb.Error."""

    def execute(self, *args, **kwargs):
        raise duckdb.Error("simulated DuckDB failure")


class _CountFailingConn:
    """Test double: COUNT queries on ``table`` fail; everything else delegates."""

    def __init__(self, real, table: str):
        self._real = real
        self._table = table

    def execute(self, sql, *args, **kwargs):
        head = sql.lstrip().upper()
        if head.startswith("SELECT COUNT(*)") and f"FROM {self._table}" in sql:
            raise duckdb.Error("simulated count failure")
        return self._real.execute(sql, *args, **kwargs)

    def __getattr__(self, name):
        return getattr(self._real, name)


class TestRowCountIsNotASwallow:
    def test_count_error_propagates_instead_of_reporting_missing_table(self):
        ingester = DirectFileIngester(":memory:")
        ingester.conn = _ExplodingConn()
        with pytest.raises(duckdb.Error, match="simulated DuckDB failure"):
            ingester._table_row_count("t_data")

    def test_table_existence_comes_from_the_catalog_not_from_errors(self):
        ingester = DirectFileIngester(":memory:")
        try:
            assert ingester._table_exists("t_data") is False
            ingester.conn.execute("CREATE TABLE t_data (x INTEGER)")
            assert ingester._table_exists("t_data") is True
        finally:
            ingester.conn.close()


class TestIngestFileFailsClosed:
    def test_count_failure_never_drops_the_live_table(self, tmp_path):
        db_path = str(tmp_path / "data.duckdb")
        first_csv = tmp_path / "first.csv"
        first_csv.write_text("id,name\n1,Alice\n2,Bob\n")
        second_csv = tmp_path / "second.csv"
        second_csv.write_text("id,name\n3,Carol\n")

        ingester = DirectFileIngester(db_path=db_path)
        try:
            result = ingester.ingest_file(str(first_csv), "t_data")
            assert result["rows"] == 2

            ingester.conn = _CountFailingConn(ingester.conn, "t_data")
            with pytest.raises(IngestionError, match="Direct ingestion failed"):
                ingester.ingest_file(str(second_csv), "t_data", mode="append")

            # The pre-existing rows must survive: a count error may never be
            # misread as "table missing" (which would DROP + rebuild the table).
            stored = ingester.conn.execute(
                "SELECT id FROM t_data ORDER BY id"
            ).fetchall()
            assert [row[0] for row in stored] == [1, 2]
        finally:
            ingester.conn.close()

    def test_missing_table_is_created_with_real_counts(self, tmp_path):
        db_path = str(tmp_path / "data.duckdb")
        csv1 = tmp_path / "a.csv"
        csv1.write_text("id,name\n1,Alice\n2,Bob\n")
        csv2 = tmp_path / "b.csv"
        csv2.write_text("id,name\n3,Carol\n4,Dave\n5,Eve\n")

        ingester = DirectFileIngester(db_path=db_path)
        try:
            first = ingester.ingest_file(str(csv1), "t_data")
            assert first["rows"] == 2
            assert first["rows_total"] == 2

            second = ingester.ingest_file(str(csv2), "t_data")
            assert second["rows"] == 3
            assert second["rows_total"] == 5

            replaced = ingester.ingest_file(str(csv1), "t_data", mode="replace")
            assert replaced["rows"] == 2
            assert replaced["rows_total"] == 2
        finally:
            ingester.conn.close()
