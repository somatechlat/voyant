"""
Streaming API endpoints — windowed aggregation & CDC activities.

Extracted from api.py (650-line structural split — definitions moved
byte-verbatim; only module-level glue differs).
"""

from __future__ import annotations

import logging

from ninja.errors import HttpError

from apps.core.middleware import get_tenant_id
from apps.core.security.auth import require_permission
from apps.streaming.api_base import streaming_router
from apps.streaming.api_schemas import (
    CDCStreamRequest,
    CDCStreamResponse,
    WindowedAggregationRequest,
    WindowedAggregationResponse,
    WindowedResultSchema,
)

logger = logging.getLogger("apps.streaming.api")


# =============================================================================
# Endpoints — Streaming Activities (Windowed Aggregation & CDC)
# =============================================================================


@streaming_router.post(
    "/aggregation/windowed",
    response=WindowedAggregationResponse,
    auth=require_permission("write:streaming"),
)
def create_windowed_aggregation(request, payload: WindowedAggregationRequest):
    """
    Run a tumbling-window aggregation over a Kafka topic and publish results.

    REAL implementation: this repository ships no Flink job artifact (no JAR,
    no topology project), so no Flink job is submitted. The aggregation runs in
    Python (``apps.streaming.windowed_aggregation``) over messages actually
    present in ``source_topic``: each closed window is produced to
    ``sink_topic`` as a ``voyant.windowed_aggregation.v1`` event and the
    computed windows are returned. A run against an empty topic honestly
    returns zero windows. For continuous operation run
    ``python -m apps.streaming.windowed_job`` (same engine).

    Message contract: see ``apps/streaming/windowed_aggregation.py``.
    """
    import json
    import uuid as uuid_lib

    from apps.core.lib.metrics import record_job
    from apps.streaming import kafka_io
    from apps.streaming.windowed_aggregation import (
        AGGREGATIONS,
        TumblingWindowAggregator,
        parse_reading,
    )

    tenant_id = get_tenant_id(request)
    if payload.aggregation_type not in AGGREGATIONS:
        raise HttpError(
            400,
            f"aggregation_type must be one of {list(AGGREGATIONS)}",
        )
    if payload.window_size_seconds <= 0:
        raise HttpError(400, "window_size_seconds must be > 0")
    if payload.max_messages < 1:
        raise HttpError(400, "max_messages must be >= 1")
    if payload.idle_timeout_seconds < 1:
        raise HttpError(400, "idle_timeout_seconds must be >= 1")
    if payload.start_policy not in ("earliest", "latest"):
        raise HttpError(400, "start_policy must be 'earliest' or 'latest'")

    run_id = str(uuid_lib.uuid4())
    logger.info(
        "Windowed aggregation run %s for tenant %s: %s -> %s "
        "(size=%ss agg=%s field=%s group_by=%s)",
        run_id,
        tenant_id,
        payload.source_topic,
        payload.sink_topic,
        payload.window_size_seconds,
        payload.aggregation_type,
        payload.field_name,
        payload.group_by,
    )

    record_job("streaming_aggregation", "started")
    try:
        consumer = kafka_io.create_consumer(
            topic=payload.source_topic,
            group_id=payload.group_id,
            auto_offset_reset=payload.start_policy,
            enable_auto_commit=bool(payload.group_id),
        )
    except kafka_io.StreamingIOError as exc:
        record_job("streaming_aggregation", "failed")
        raise HttpError(503, f"Cannot consume from source topic: {exc}")

    try:
        producer = kafka_io.create_producer(
            client_id=f"voyant-windowed-{run_id}"
        )
    except kafka_io.StreamingIOError as exc:
        consumer.close()
        record_job("streaming_aggregation", "failed")
        raise HttpError(503, f"Cannot produce to sink topic: {exc}")

    try:
        raw_messages = kafka_io.consume_messages(
            consumer,
            max_messages=payload.max_messages,
            idle_timeout_seconds=float(payload.idle_timeout_seconds),
        )
        aggregator = TumblingWindowAggregator(
            window_size_seconds=payload.window_size_seconds,
            aggregation=payload.aggregation_type,
            field_name=payload.field_name,
            group_by=payload.group_by,
        )
        consumed = skipped = 0
        for raw in raw_messages:
            consumed += 1
            try:
                decoded = json.loads(raw)
            except (ValueError, UnicodeDecodeError):
                skipped += 1
                continue
            reading, reason = parse_reading(decoded, aggregator.group_by)
            if reading is None:
                skipped += 1
                logger.debug(
                    "Run %s skipping message: %s", run_id, reason
                )
                continue
            aggregator.add_reading(reading)

        windows = aggregator.close(watermark_ts=None)
        events = [w.to_event(run_id) for w in windows]
        produced = (
            kafka_io.produce_events(producer, payload.sink_topic, events)
            if events
            else 0
        )
        record_job("streaming_aggregation", "completed")
        logger.info(
            "Run %s completed: consumed=%d skipped=%d windows=%d late_dropped=%d",
            run_id,
            consumed,
            skipped,
            produced,
            aggregator.late_dropped,
        )
        return WindowedAggregationResponse(
            job_id=run_id,
            source_topic=payload.source_topic,
            sink_topic=payload.sink_topic,
            window_size_seconds=payload.window_size_seconds,
            aggregation_type=payload.aggregation_type,
            status="completed",
            messages_consumed=consumed,
            messages_skipped=skipped,
            windows_produced=produced,
            windows=[
                WindowedResultSchema(
                    window_start=w.window_start,
                    window_end=w.window_end,
                    group=w.group,
                    metric=w.metric,
                    aggregation=w.aggregation,
                    value=w.value,
                    samples=w.samples,
                )
                for w in windows
            ],
        )
    except kafka_io.StreamingIOError as exc:
        record_job("streaming_aggregation", "failed")
        raise HttpError(503, f"Windowed aggregation failed: {exc}")
    except ValueError as exc:
        record_job("streaming_aggregation", "failed")
        raise HttpError(400, f"Invalid aggregation configuration: {exc}")
    finally:
        consumer.close()


@streaming_router.post(
    "/cdc/process",
    response=CDCStreamResponse,
    auth=require_permission("write:streaming"),
)
def create_cdc_processing(request, payload: CDCStreamRequest):
    """
    Capture changes from PostgreSQL tables into a Kafka sink topic.

    REAL implementation: this repository ships no Flink CDC connector JAR and
    no Debezium deployment, so no Flink job is submitted. Capture runs in
    Python (``apps.streaming.cdc``):

    - mode="initial"/"snapshot": reads every row of each table (bounded by
      ``max_rows_per_table``) and produces it to ``sink_topic`` as a
      ``voyant.cdc.v1`` change event with ``op="r"``.
    - mode="streaming": a bounded cursor-polling session (``duration_seconds``)
      that re-reads rows whose ``cursor_column`` value advanced and produces
      them with ``op="c"``. This is polling-based change capture — it cannot
      distinguish INSERT from UPDATE and does not capture DELETEs (true
      WAL-based CDC needs logical decoding, e.g. Debezium).

    Returns real capture counts and the per-table cursor state so callers can
    resume incrementally. For continuous capture run
    ``python -m apps.streaming.cdc_capture`` (same engine, persisted cursors).
    """
    import time
    import uuid as uuid_lib

    from apps.core.lib.metrics import record_job
    from apps.streaming import kafka_io
    from apps.streaming.cdc import (
        CaptureStats,
        CDCError,
        connect_source,
        poll_table_changes,
        snapshot_table,
        validate_tables,
    )

    tenant_id = get_tenant_id(request)
    mode = payload.mode.strip().lower()
    if mode not in ("initial", "snapshot", "streaming"):
        raise HttpError(
            400, "mode must be 'initial', 'snapshot' or 'streaming'"
        )
    if not payload.tables:
        raise HttpError(400, "tables must not be empty")
    if mode == "streaming":
        if not payload.cursor_column:
            raise HttpError(
                400,
                "cursor_column is required for mode=streaming "
                "(a monotonically increasing column, e.g. an int PK or updated_at)",
            )
        if not 1 <= payload.duration_seconds <= 3600:
            raise HttpError(400, "duration_seconds must be between 1 and 3600")
        if payload.poll_interval_seconds < 1:
            raise HttpError(400, "poll_interval_seconds must be >= 1")
    if not 1 <= payload.batch_size <= 10_000:
        raise HttpError(400, "batch_size must be between 1 and 10000")
    if payload.max_rows_per_table < 1:
        raise HttpError(400, "max_rows_per_table must be >= 1")

    job_id = str(uuid_lib.uuid4())
    logger.info(
        "CDC run %s for tenant %s: mode=%s tables=%s -> %s",
        job_id,
        tenant_id,
        mode,
        payload.tables,
        payload.sink_topic,
    )

    record_job("streaming_cdc", "started")
    try:
        conn = connect_source(payload.source_connection_string)
    except CDCError as exc:
        record_job("streaming_cdc", "failed")
        raise HttpError(502, f"Source database unavailable: {exc}")

    try:
        try:
            validate_tables(
                conn,
                payload.schema_name,
                payload.tables,
                cursor_column=payload.cursor_column,
            )
        except CDCError as exc:
            record_job("streaming_cdc", "failed")
            raise HttpError(400, f"Source validation failed: {exc}")

        try:
            producer = kafka_io.create_producer(
                client_id=f"voyant-cdc-{job_id}"
            )
        except kafka_io.StreamingIOError as exc:
            record_job("streaming_cdc", "failed")
            raise HttpError(503, f"Cannot produce to sink topic: {exc}")

        stats = CaptureStats()
        try:
            if mode in ("initial", "snapshot"):
                for table in payload.tables:
                    events = list(
                        snapshot_table(
                            conn,
                            payload.schema_name,
                            table,
                            max_rows=payload.max_rows_per_table,
                            batch_size=payload.batch_size,
                        )
                    )
                    produced = (
                        kafka_io.produce_events(
                            producer, payload.sink_topic,
                            [e.to_event() for e in events],
                        )
                        if events
                        else 0
                    )
                    stats.record(table, events, produced)
            else:
                cursors: dict[str, object] = {
                    table: None for table in payload.tables
                }
                deadline = time.monotonic() + payload.duration_seconds
                while time.monotonic() < deadline:
                    for table in payload.tables:
                        events, new_cursor = poll_table_changes(
                            conn,
                            payload.schema_name,
                            table,
                            payload.cursor_column,
                            cursors[table],
                            batch_size=payload.batch_size,
                        )
                        produced = (
                            kafka_io.produce_events(
                                producer, payload.sink_topic,
                                [e.to_event() for e in events],
                            )
                            if events
                            else 0
                        )
                        if events:
                            stats.record(table, events, produced)
                            cursors[table] = new_cursor
                    conn.rollback()
                    remaining = deadline - time.monotonic()
                    if remaining > 0:
                        time.sleep(
                            min(float(payload.poll_interval_seconds), remaining)
                        )
                stats.cursor_state = {
                    f"{payload.schema_name}.{table}": cursor
                    for table, cursor in cursors.items()
                    if cursor is not None
                }
        except kafka_io.StreamingIOError as exc:
            record_job("streaming_cdc", "failed")
            raise HttpError(503, f"CDC capture failed: {exc}")
        except CDCError as exc:
            record_job("streaming_cdc", "failed")
            raise HttpError(502, f"CDC capture failed: {exc}")

        record_job("streaming_cdc", "completed")
        logger.info(
            "CDC run %s completed: rows=%d produced=%d per_table=%s",
            job_id,
            stats.rows_captured,
            stats.events_produced,
            stats.table_counts,
        )
        return CDCStreamResponse(
            job_id=job_id,
            status="completed",
            mode=mode,
            tables=payload.tables,
            sink_topic=payload.sink_topic,
            rows_captured=stats.rows_captured,
            events_produced=stats.events_produced,
            table_counts=stats.table_counts,
            cursor_state=stats.cursor_state,
        )
    finally:
        conn.close()
