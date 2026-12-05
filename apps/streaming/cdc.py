"""
Change-data capture (CDC) engine for PostgreSQL sources.

This module implements REAL change capture in Python: the repository ships no
Flink CDC connector JAR and no Debezium deployment, so CDC streams are captured
here and published as JSON change events to a Kafka sink topic (see
``apps/streaming/api.py`` and ``apps/streaming/cdc_capture.py``).

Capture semantics — stated honestly:

- Supported source: PostgreSQL (``postgres://`` / ``postgresql://`` connection
  strings) via ``psycopg`` 3. Other engines raise :class:`CDCError`; nothing is
  faked for them.
- ``snapshot``/``initial`` mode reads every row of the requested tables
  (bounded per table) and emits it as a change event with ``op: "r"``.
- ``streaming`` mode is POLLING-based incremental capture, not WAL-based CDC.
  It requires a monotonically increasing cursor column (e.g. an integer PK or
  an ``updated_at`` timestamp) and re-reads rows whose cursor value advanced
  since the last poll, emitting them with ``op: "c"``. This cannot distinguish
  INSERT from UPDATE and does NOT capture DELETEs. True WAL-based CDC requires
  a logical-decoding tool (e.g. Debezium) and is out of scope here.

Change event envelope (sink topic payload):

    {"schema": "voyant.cdc.v1",
     "op": "r" | "c",
     "source": {"schema": "public", "table": "sensor_readings"},
     "ts": 1764931200.123,            # capture time, epoch seconds
     "cursor": 42,                    # cursor column value (streaming mode)
     "after": {"id": 1, ...}}         # full row, JSON-encoded

Row value encoding: datetime/date/time → ISO-8601 strings, Decimal → float
(double precision), bytes → base64 str, UUID → str, everything else via
``str()``. Nothing is invented — only columns that actually exist are emitted.
"""

from __future__ import annotations

import base64
import logging
import time
from collections.abc import Iterator
from dataclasses import dataclass, field
from datetime import UTC, date, datetime
from datetime import time as dtime
from decimal import Decimal
from typing import Any
from uuid import UUID

logger = logging.getLogger(__name__)

EVENT_SCHEMA = "voyant.cdc.v1"


class CDCError(Exception):
    """Raised when CDC capture is misconfigured or the source is unusable."""


# =============================================================================
# Row / event encoding
# =============================================================================


def json_safe(value: Any) -> Any:
    """Encode a PostgreSQL value as JSON-safe data (see module docstring)."""
    if value is None or isinstance(value, (bool, int, float, str)):
        return value
    if isinstance(value, Decimal):
        return float(value)
    if isinstance(value, datetime):
        return value.isoformat()
    if isinstance(value, date):
        return value.isoformat()
    if isinstance(value, dtime):
        return value.isoformat()
    if isinstance(value, (bytes, bytearray, memoryview)):
        return base64.b64encode(bytes(value)).decode("ascii")
    if isinstance(value, UUID):
        return str(value)
    return str(value)


@dataclass(frozen=True)
class ChangeEvent:
    """One captured change (a snapshot row or a polled row change)."""

    op: str
    schema_name: str
    table: str
    ts: float
    cursor: Any
    after: dict[str, Any]

    def to_event(self) -> dict[str, Any]:
        """Serialize to the documented change event envelope."""
        return {
            "schema": EVENT_SCHEMA,
            "op": self.op,
            "source": {"schema": self.schema_name, "table": self.table},
            "ts": self.ts,
            "cursor": json_safe(self.cursor),
            "after": self.after,
        }


# =============================================================================
# Source validation
# =============================================================================


@dataclass(frozen=True)
class TableInfo:
    """Columns present on a source table (as reported by information_schema)."""

    schema_name: str
    table: str
    columns: tuple[str, ...]


def _require_psycopg():
    try:
        import psycopg
    except ImportError as exc:
        raise CDCError(
            "psycopg is not installed; CDC capture requires psycopg 3."
        ) from exc
    return psycopg


def quote_identifier(name: str) -> str:
    """
    Quote a PostgreSQL identifier (standard double-quote escaping).

    Used instead of ``psycopg.sql`` so query construction stays pure and
    unit-testable while remaining injection-safe: values are always bound as
    parameters, identifiers are the only interpolated parts and are escaped.
    """
    if not isinstance(name, str) or not name:
        raise CDCError("Identifier names must be non-empty strings.")
    return '"' + name.replace('"', '""') + '"'


def connect_source(source_connection_string: str, timeout_seconds: int = 10) -> Any:
    """
    Open a psycopg connection to the source database.

    Raises:
        CDCError: For non-PostgreSQL sources or connection failures.
    """
    dsn = (source_connection_string or "").strip()
    if not dsn.lower().startswith(("postgres://", "postgresql://")):
        raise CDCError(
            "Only PostgreSQL sources are supported "
            "(connection string must start with postgres:// or postgresql://)."
        )
    psycopg = _require_psycopg()
    try:
        conn = psycopg.connect(dsn, connect_timeout=timeout_seconds)
    except Exception as exc:
        raise CDCError(f"Cannot connect to source database: {exc}") from exc
    return conn


def validate_tables(
    conn: Any,
    schema_name: str,
    tables: list[str],
    cursor_column: str | None = None,
) -> dict[str, TableInfo]:
    """
    Verify the requested tables (and cursor column) really exist.

    Returns:
        Mapping of table name to :class:`TableInfo`.

    Raises:
        CDCError: If any table or the cursor column is missing.
    """
    found: dict[str, TableInfo] = {}
    try:
        with conn.cursor() as cur:
            for table in tables:
                cur.execute(
                    """
                    SELECT column_name
                    FROM information_schema.columns
                    WHERE table_schema = %s AND table_name = %s
                    ORDER BY ordinal_position
                    """,
                    (schema_name, table),
                )
                columns = tuple(row[0] for row in cur.fetchall())
                if not columns:
                    raise CDCError(
                        f"Table '{schema_name}.{table}' does not exist "
                        "or has no columns visible to the source user."
                    )
                if cursor_column is not None and cursor_column not in columns:
                    raise CDCError(
                        f"Cursor column '{cursor_column}' does not exist on "
                        f"'{schema_name}.{table}' (columns: {', '.join(columns)})."
                    )
                found[table] = TableInfo(schema_name, table, columns)
    except CDCError:
        raise
    except Exception as exc:
        raise CDCError(f"Source validation query failed: {exc}") from exc
    return found


# =============================================================================
# Capture
# =============================================================================


def snapshot_table(
    conn: Any,
    schema_name: str,
    table: str,
    max_rows: int = 100_000,
    batch_size: int = 1_000,
) -> Iterator[ChangeEvent]:
    """
    Emit every row of a table as a change event with ``op: "r"``.

    Uses a server-side cursor so large tables stream in batches instead of
    loading fully into memory.
    """
    _require_psycopg()

    now = time.time()
    query = (
        f"SELECT * FROM {quote_identifier(schema_name)}.{quote_identifier(table)}"
    )
    with conn.cursor(name=f"voyant_snapshot_{table}") as cur:
        try:
            cur.execute(query)
        except Exception as exc:
            raise CDCError(
                f"Snapshot query failed for '{schema_name}.{table}': {exc}"
            ) from exc
        emitted = 0
        while emitted < max_rows:
            try:
                rows = cur.fetchmany(min(batch_size, max_rows - emitted))
            except Exception as exc:
                raise CDCError(
                    f"Snapshot fetch failed for '{schema_name}.{table}': {exc}"
                ) from exc
            if not rows:
                break
            columns = [desc.name for desc in cur.description]
            for row in rows:
                after = {
                    col: json_safe(val) for col, val in zip(columns, row)
                }
                emitted += 1
                yield ChangeEvent(
                    op="r",
                    schema_name=schema_name,
                    table=table,
                    ts=now,
                    cursor=None,
                    after=after,
                )


def poll_table_changes(
    conn: Any,
    schema_name: str,
    table: str,
    cursor_column: str,
    last_cursor: Any,
    batch_size: int = 1_000,
) -> tuple[list[ChangeEvent], Any]:
    """
    Poll one table for rows whose cursor value advanced past ``last_cursor``.

    Returns:
        ``(events, new_cursor)`` where ``new_cursor`` is the highest cursor
        value seen (or ``last_cursor`` unchanged when nothing is new).
    """
    # A None cursor (first run) starts from the oldest row; later polls only
    # see rows whose cursor value advanced past the last captured one.
    table_ref = (
        f"{quote_identifier(schema_name)}.{quote_identifier(table)}"
    )
    cursor_ref = quote_identifier(cursor_column)
    if last_cursor is None:
        query = (
            f"SELECT * FROM {table_ref} WHERE {cursor_ref} IS NOT NULL "
            f"ORDER BY {cursor_ref} ASC LIMIT %s"
        )
        query_params: tuple[Any, ...] = (batch_size,)
    else:
        query = (
            f"SELECT * FROM {table_ref} WHERE {cursor_ref} > %s "
            f"ORDER BY {cursor_ref} ASC LIMIT %s"
        )
        query_params = (last_cursor, batch_size)

    now = time.time()
    try:
        with conn.cursor() as cur:
            cur.execute(query, query_params)
            columns = [desc.name for desc in cur.description]
            rows = cur.fetchall()
    except Exception as exc:
        raise CDCError(
            f"Cursor poll failed for '{schema_name}.{table}': {exc}"
        ) from exc

    events: list[ChangeEvent] = []
    cursor = last_cursor
    cursor_index = columns.index(cursor_column)
    for row in rows:
        after = {col: json_safe(val) for col, val in zip(columns, row)}
        cursor = row[cursor_index]
        events.append(
            ChangeEvent(
                op="c",
                schema_name=schema_name,
                table=table,
                ts=now,
                cursor=cursor,
                after=after,
            )
        )
    return events, cursor


@dataclass
class CaptureStats:
    """Per-table capture counters for one run/session."""

    rows_captured: int = 0
    events_produced: int = 0
    table_counts: dict[str, int] = field(default_factory=dict)
    cursor_state: dict[str, Any] = field(default_factory=dict)

    def record(self, table: str, events: list[ChangeEvent], produced: int) -> None:
        self.rows_captured += len(events)
        self.events_produced += produced
        self.table_counts[table] = self.table_counts.get(table, 0) + len(events)


def utc_now_iso() -> str:
    """Current UTC time as an ISO-8601 string (for logs/responses)."""
    return datetime.now(UTC).isoformat()
