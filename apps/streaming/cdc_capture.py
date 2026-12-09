"""
Continuous CDC capture job (long-running streaming process).

Runs the real polling-based capture engine in ``apps.streaming.cdc`` as a
long-lived process: rows from the configured PostgreSQL tables whose cursor
column advanced are published to the sink Kafka topic as
``voyant.cdc.v1`` change events. Cursor positions are persisted to a JSON state
file (atomic tmp+rename writes) so restarts resume instead of re-reading.

Honesty note: this is cursor-polling change capture, not WAL-based CDC. It
cannot distinguish INSERT from UPDATE and does not capture DELETEs. See the
module docstring of ``apps/streaming/cdc.py``.

Run inside the Voyant application container/environment:

    python -m apps.streaming.cdc_capture \
        --tables sensor_readings,sensor_status \
        --sink-topic voyant.sensor.cdc \
        --cursor-column updated_at

Configuration is via CLI flags only (RULES §13: one source per topic — no
scattered env-var config). The source DSN comes from the common configuration
system (``apps.core.config.get_settings().database_url``) unless explicitly
overridden with ``--source``; Kafka brokers come from
``get_settings().kafka_bootstrap_servers`` via ``create_producer``.

    --source               PostgreSQL DSN (default: settings.database_url)
    --tables               comma-separated tables (required)
    --schema               schema name (default: public)
    --sink-topic           sink Kafka topic (required)
    --cursor-column        monotonic cursor column (required)
    --poll-interval-seconds  poll cadence (default: 5)
    --batch-size           max rows per table per poll (default: 1000)
    --state-dir            cursor state dir (default: ./cdc_state)
"""

from __future__ import annotations

import argparse
import json
import logging
import signal
import sys
import time
from pathlib import Path
from typing import Any

from apps.core.config import get_settings
from apps.streaming.cdc import (
    CDCError,
    connect_source,
    poll_table_changes,
    validate_tables,
)
from apps.streaming.kafka_io import (
    StreamingIOError,
    create_producer,
    produce_events,
)

logger = logging.getLogger("voyant.streaming.cdc_capture")

STATE_FILE = "cdc_cursors.json"


class _Shutdown:
    def __init__(self) -> None:
        self.requested = False

    def handle(self, signum: int, _frame: object) -> None:
        logger.info("Signal %s received; shutting down.", signum)
        self.requested = True


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m apps.streaming.cdc_capture",
        description="Polling-based PostgreSQL CDC capture to a Kafka topic.",
    )
    parser.add_argument(
        "--source",
        default=None,
        help=(
            "PostgreSQL DSN to capture from. Defaults to the primary database "
            "URL resolved by apps.core.config (single source for connection URLs)."
        ),
    )
    parser.add_argument(
        "--tables",
        required=True,
        help="Comma-separated table names.",
    )
    parser.add_argument(
        "--schema",
        default="public",
    )
    parser.add_argument(
        "--sink-topic",
        required=True,
    )
    parser.add_argument(
        "--cursor-column",
        required=True,
    )
    parser.add_argument(
        "--poll-interval-seconds",
        type=float,
        default=5.0,
    )
    parser.add_argument(
        "--batch-size",
        type=int,
        default=1000,
    )
    parser.add_argument(
        "--state-dir",
        default="./cdc_state",
    )
    parser.add_argument(
        "--log-level",
        choices=("DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"),
        default="INFO",
        help="Logging verbosity for this process.",
    )
    return parser


def load_cursors(state_dir: Path) -> dict[str, Any]:
    """Load persisted per-table cursors; empty dict when absent/corrupt."""
    path = state_dir / STATE_FILE
    if not path.exists():
        return {}
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (ValueError, OSError) as exc:
        logger.warning("Cursor state unreadable (%s); starting from zero.", exc)
        return {}


def save_cursors(state_dir: Path, cursors: dict[str, Any]) -> None:
    """Persist cursors atomically (tmp file + rename)."""
    state_dir.mkdir(parents=True, exist_ok=True)
    path = state_dir / STATE_FILE
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(cursors, default=str), encoding="utf-8")
    tmp.replace(path)


def run(args: argparse.Namespace) -> int:
    # Connection URLs resolve from the common configuration system (RULES §13);
    # --source is an explicit invocation-time override only.
    source = args.source or get_settings().database_url
    tables = [t.strip() for t in args.tables.split(",") if t.strip()]
    if not source or not tables or not args.sink_topic or not args.cursor_column:
        logger.error(
            "A source database URL (settings.database_url or --source), --tables, "
            "--sink-topic and --cursor-column are required."
        )
        return 2

    shutdown = _Shutdown()
    signal.signal(signal.SIGTERM, shutdown.handle)
    signal.signal(signal.SIGINT, shutdown.handle)

    state_dir = Path(args.state_dir)
    cursors = load_cursors(state_dir)

    try:
        conn = connect_source(source)
        validate_tables(conn, args.schema, tables, cursor_column=args.cursor_column)
        producer = create_producer(client_id="voyant-cdc-capture")
    except (CDCError, StreamingIOError) as exc:
        logger.error("CDC setup failed: %s", exc)
        return 1

    logger.info(
        "CDC capture running: source tables=%s schema=%s -> %s cursor=%s",
        tables,
        args.schema,
        args.sink_topic,
        args.cursor_column,
    )

    produced_total = 0
    try:
        while not shutdown.requested:
            for table in tables:
                state_key = f"{args.schema}.{table}"
                try:
                    events, new_cursor = poll_table_changes(
                        conn,
                        args.schema,
                        table,
                        args.cursor_column,
                        cursors.get(state_key),
                        batch_size=args.batch_size,
                    )
                except CDCError as exc:
                    logger.error("Poll failed for %s: %s", state_key, exc)
                    conn.rollback()
                    continue
                if events:
                    produced_total += produce_events(
                        producer,
                        args.sink_topic,
                        [e.to_event() for e in events],
                        key_fn=lambda e: f"{e['source']['schema']}.{e['source']['table']}",
                    )
                    cursors[state_key] = new_cursor
                    save_cursors(state_dir, cursors)
                    logger.info(
                        "Captured %d change(s) from %s (cursor=%s)",
                        len(events),
                        state_key,
                        new_cursor,
                    )
                conn.rollback()
            time.sleep(args.poll_interval_seconds)
    finally:
        save_cursors(state_dir, cursors)
        conn.close()
        logger.info("CDC capture stopped: events_produced=%d", produced_total)
    return 0


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    logging.basicConfig(
        level=args.log_level,
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
    )
    return run(args)


if __name__ == "__main__":
    sys.exit(main())
