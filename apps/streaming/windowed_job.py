"""
Continuous windowed-aggregation job (long-running streaming process).

Runs the real tumbling-window engine in ``apps.streaming.windowed_aggregation``
as a CONTINUOUS Kafka→Kafka stream: readings are consumed from a source topic,
aggregated per (group, metric) window, and each closed window is produced to a
sink topic as a ``voyant.windowed_aggregation.v1`` event.

This is the Python streaming implementation used because the repository ships
no Flink job artifact (JAR) — see the module docstring of
``apps/streaming/windowed_aggregation.py``.

Run inside the Voyant application container/environment:

    python -m apps.streaming.windowed_job \
        --source-topic voyant.sensor.readings \
        --sink-topic voyant.sensor.aggregates \
        --window-size-seconds 60 \
        --aggregation avg \
        --group-by external_id

Configuration is via CLI flags only (RULES §13: one source per topic — no
scattered env-var config). Kafka brokers come from
``get_settings().kafka_bootstrap_servers`` via ``create_producer``/``create_consumer``.

    --source-topic          source Kafka topic (required)
    --sink-topic            sink Kafka topic (required)
    --window-size-seconds   tumbling window size (default: 60)
    --aggregation           count|sum|avg|min|max (default: avg)
    --field                 metric field (default: all metrics)
    --group-by              comma-separated group fields (default: external_id)
    --allowed-lateness      event-time slack seconds (default: 0)
    --start-policy          earliest|latest (default: earliest)
    --group-id              Kafka consumer group (default: voyant-windowed-<job id>)

Event-time semantics: a window closes once the highest observed event time
passes ``window_end + allowed_lateness``. Samples for already-closed windows
are dropped and counted. On SIGTERM/SIGINT the job flushes all open windows to
the sink topic before exiting.
"""

from __future__ import annotations

import argparse
import json
import logging
import signal
import sys
import uuid

from apps.streaming.kafka_io import (
    StreamingIOError,
    consume_messages,
    create_consumer,
    create_producer,
    produce_events,
)
from apps.streaming.windowed_aggregation import (
    AGGREGATIONS,
    TumblingWindowAggregator,
    parse_reading,
)

logger = logging.getLogger("voyant.streaming.windowed_job")

POLL_BATCH = 500
IDLE_POLL_SECONDS = 1.0
JOB_ID = str(uuid.uuid4())


class _Shutdown:
    def __init__(self) -> None:
        self.requested = False

    def handle(self, signum: int, _frame: object) -> None:
        logger.info("Signal %s received; shutting down after flush.", signum)
        self.requested = True


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m apps.streaming.windowed_job",
        description="Continuous tumbling-window aggregation over a Kafka topic.",
    )
    parser.add_argument(
        "--source-topic",
        required=True,
    )
    parser.add_argument(
        "--sink-topic",
        required=True,
    )
    parser.add_argument(
        "--window-size-seconds",
        type=int,
        default=60,
    )
    parser.add_argument(
        "--aggregation",
        choices=AGGREGATIONS,
        default="avg",
    )
    parser.add_argument(
        "--field",
        default=None,
    )
    parser.add_argument(
        "--group-by",
        default="external_id",
        help="Comma-separated group fields (empty string = single global group).",
    )
    parser.add_argument(
        "--allowed-lateness",
        type=float,
        default=0.0,
    )
    parser.add_argument(
        "--start-policy",
        choices=("earliest", "latest"),
        default="earliest",
    )
    parser.add_argument(
        "--group-id",
        default=None,
        help="Kafka consumer group (default: voyant-windowed-<job id>).",
    )
    parser.add_argument(
        "--log-level",
        choices=("DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"),
        default="INFO",
        help="Logging verbosity for this process.",
    )
    return parser


def run(args: argparse.Namespace) -> int:
    """Run the aggregation stream until a signal is received. Returns exit code."""
    if not args.source_topic or not args.sink_topic:
        logger.error("Both --source-topic and --sink-topic are required.")
        return 2

    group_by = tuple(g.strip() for g in args.group_by.split(",") if g.strip())
    shutdown = _Shutdown()
    signal.signal(signal.SIGTERM, shutdown.handle)
    signal.signal(signal.SIGINT, shutdown.handle)

    try:
        consumer = create_consumer(
            topic=args.source_topic,
            group_id=args.group_id or f"voyant-windowed-{JOB_ID}",
            auto_offset_reset=args.start_policy,
            enable_auto_commit=bool(args.group_id),
        )
        producer = create_producer(client_id=f"voyant-windowed-{JOB_ID}")
    except StreamingIOError as exc:
        logger.error("Streaming setup failed: %s", exc)
        return 1

    aggregator = TumblingWindowAggregator(
        window_size_seconds=args.window_size_seconds,
        aggregation=args.aggregation,
        field_name=args.field,
        group_by=group_by,
    )
    logger.info(
        "Job %s running: %s -> %s size=%ss agg=%s field=%s group_by=%s",
        JOB_ID,
        args.source_topic,
        args.sink_topic,
        args.window_size_seconds,
        args.aggregation,
        args.field or "<all metrics>",
        group_by,
    )

    consumed = skipped = produced = 0
    try:
        while not shutdown.requested:
            raw = consume_messages(
                consumer,
                max_messages=POLL_BATCH,
                idle_timeout_seconds=IDLE_POLL_SECONDS,
            )
            watermark: float | None = None
            for payload in raw:
                consumed += 1
                try:
                    decoded = json.loads(payload)
                except (ValueError, UnicodeDecodeError):
                    skipped += 1
                    continue
                reading, reason = parse_reading(decoded, group_by)
                if reading is None:
                    skipped += 1
                    logger.debug("Skipping message: %s", reason)
                    continue
                aggregator.add_reading(reading)
                if watermark is None or reading.ts > watermark:
                    watermark = reading.ts

            if watermark is not None:
                closed = aggregator.close(
                    watermark_ts=watermark,
                    allowed_lateness=args.allowed_lateness,
                )
                if closed:
                    produced += produce_events(
                        producer,
                        args.sink_topic,
                        [r.to_event(JOB_ID) for r in closed],
                    )
    except StreamingIOError as exc:
        logger.error("Streaming I/O failed: %s", exc)
        return 1
    finally:
        final = aggregator.close(watermark_ts=None)
        if final:
            try:
                produced += produce_events(
                    producer,
                    args.sink_topic,
                    [r.to_event(JOB_ID) for r in final],
                )
            except StreamingIOError as exc:
                logger.error("Final flush failed: %s", exc)
        consumer.close()
        logger.info(
            "Job %s stopped: consumed=%d skipped=%d windows_produced=%d late_dropped=%d",
            JOB_ID,
            consumed,
            skipped,
            produced,
            aggregator.late_dropped,
        )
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
