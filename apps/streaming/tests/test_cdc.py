"""
Tests for the CDC capture engine.

DB access is exercised through a minimal test-only fake connection that returns
canned rows; no live database is required. Sample rows are test-only data.
"""

from __future__ import annotations

from datetime import UTC, date, datetime
from decimal import Decimal
from uuid import UUID

import pytest

from apps.streaming.cdc import (
    CDCError,
    ChangeEvent,
    connect_source,
    json_safe,
    poll_table_changes,
    quote_identifier,
    validate_tables,
)


class TestQuoteIdentifier:
    def test_quotes_and_escapes(self):
        assert quote_identifier("readings") == '"readings"'
        assert quote_identifier('a"b') == '"a""b"'

    def test_rejects_empty(self):
        with pytest.raises(CDCError):
            quote_identifier("")


# =============================================================================
# json_safe
# =============================================================================


class TestJsonSafe:
    def test_plain_values_pass_through(self):
        assert json_safe(None) is None
        assert json_safe(1) == 1
        assert json_safe(2.5) == 2.5
        assert json_safe(True) is True
        assert json_safe("x") == "x"

    def test_decimal_becomes_float(self):
        assert json_safe(Decimal("1.25")) == 1.25

    def test_temporal_becomes_iso(self):
        dt = datetime(2026, 12, 5, 10, 0, 0, tzinfo=UTC)
        assert json_safe(dt) == "2026-12-05T10:00:00+00:00"
        assert json_safe(date(2026, 12, 5)) == "2026-12-05"

    def test_bytes_become_base64(self):
        assert json_safe(b"\x00\x01") == "AAE="

    def test_uuid_becomes_str(self):
        uid = UUID("12345678-1234-5678-1234-567812345678")
        assert json_safe(uid) == "12345678-1234-5678-1234-567812345678"


class TestChangeEvent:
    def test_to_event_envelope(self):
        event = ChangeEvent(
            op="r",
            schema_name="public",
            table="readings",
            ts=1.5,
            cursor=None,
            after={"id": 1},
        ).to_event()
        assert event["schema"] == "voyant.cdc.v1"
        assert event["op"] == "r"
        assert event["source"] == {"schema": "public", "table": "readings"}
        assert event["ts"] == 1.5
        assert event["cursor"] is None
        assert event["after"] == {"id": 1}


# =============================================================================
# connect_source / validate_tables
# =============================================================================


class TestConnectSource:
    def test_rejects_non_postgres_dsn(self):
        with pytest.raises(CDCError, match="PostgreSQL"):
            connect_source("mysql://user:pass@host/db")

    def test_rejects_empty_dsn(self):
        with pytest.raises(CDCError):
            connect_source("")


class _FakeCursor:
    """Test-only double standing in for a psycopg cursor."""

    def __init__(self, results_by_query_part):
        self.results_by_query_part = results_by_query_part
        self.description = []
        self._rows = []

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def execute(self, query, params=None):
        for part, (columns, rows) in self.results_by_query_part.items():
            if part in query:
                self._rows = rows
                self.description = [
                    type("D", (), {"name": name})() for name in columns
                ]
                return
        self._rows = []
        self.description = []

    def fetchall(self):
        return self._rows


class _FakeConn:
    """Test-only double standing in for a psycopg connection."""

    def __init__(self, results_by_query_part):
        self.results_by_query_part = results_by_query_part

    def cursor(self, name=None):
        return _FakeCursor(self.results_by_query_part)


class TestValidateTables:
    def test_missing_table_raises(self):
        conn = _FakeConn({"information_schema.columns": (["column_name"], [])})
        with pytest.raises(CDCError, match="does not exist"):
            validate_tables(conn, "public", ["nope"])

    def test_missing_cursor_column_raises(self):
        conn = _FakeConn(
            {
                "information_schema.columns": (
                    ["column_name"],
                    [("id",), ("value",)],
                )
            }
        )
        with pytest.raises(CDCError, match="Cursor column"):
            validate_tables(conn, "public", ["readings"], cursor_column="updated_at")

    def test_existing_columns_pass(self):
        conn = _FakeConn(
            {
                "information_schema.columns": (
                    ["column_name"],
                    [("id",), ("updated_at",)],
                )
            }
        )
        info = validate_tables(
            conn, "public", ["readings"], cursor_column="updated_at"
        )
        assert info["readings"].columns == ("id", "updated_at")


class TestPollTableChanges:
    def test_first_run_without_cursor_captures_from_start(self):
        conn = _FakeConn(
            {
                "SELECT * FROM": (
                    ["id", "updated_at"],
                    [(1, "t1"), (2, "t2")],
                )
            }
        )
        events, cursor = poll_table_changes(
            conn, "public", "readings", "updated_at", None
        )
        assert cursor == "t2"
        assert [e.op for e in events] == ["c", "c"]
        assert events[0].after == {"id": 1, "updated_at": "t1"}
        assert events[0].cursor == "t1"

    def test_no_new_rows_keeps_cursor(self):
        conn = _FakeConn(
            {"SELECT * FROM": (["id", "updated_at"], [])}
        )
        events, cursor = poll_table_changes(
            conn, "public", "readings", "updated_at", "t2"
        )
        assert events == []
        assert cursor == "t2"
