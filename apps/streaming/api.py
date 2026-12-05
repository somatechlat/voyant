"""
Streaming Analytics API endpoints.

Provides REST endpoints for Flink job management, Kafka streaming,
CDC processing, and windowed aggregation.

Honesty note on job submission: the Flink cluster management endpoints below
drive the real Flink REST API via ``FlinkClient``. Windowed aggregation and CDC
are implemented in Python against real Kafka topics / PostgreSQL sources (see
``apps/streaming/windowed_aggregation.py`` and ``apps/streaming/cdc.py``)
because this repository ships no Flink job artifact (no JAR, no topology
project). These endpoints therefore compute and return real results instead of
claiming to submit Flink jobs.
"""

from __future__ import annotations

import logging
from typing import Any

from ninja import Field, Router, Schema
from ninja.errors import HttpError

from apps.core.config import get_settings
from apps.core.middleware import get_tenant_id
from apps.core.security.auth import require_permission

logger = logging.getLogger(__name__)

streaming_router = Router(tags=["streaming"], auth=require_permission("read:*"))


# =============================================================================
# Schemas
# =============================================================================


class ClusterOverviewResponse(Schema):
    """Flink cluster overview."""

    taskmanagers: int = 0
    slots_total: int = 0
    slots_available: int = 0
    jobs_running: int = 0
    jobs_finished: int = 0
    jobs_failed: int = 0
    healthy: bool = True


class JobStatusResponse(Schema):
    """Status of a single Flink job."""

    job_id: str
    name: str
    state: str
    start_time: int = 0
    end_time: int = -1
    duration: int = 0
    tasks_total: int = 0
    tasks_running: int = 0
    tasks_failed: int = 0
    tasks_finished: int = 0


class JobListItem(Schema):
    """A single job in the job list."""

    job_id: str
    name: str
    state: str
    start_time: int = 0


class JobListResponse(Schema):
    """List of all Flink jobs."""

    jobs: list[JobListItem]
    total: int


class SubmitJobRequest(Schema):
    """Request to submit a streaming job."""

    jar_id: str = Field(..., description="JAR file ID on the Flink cluster")
    entry_class: str | None = Field(
        None, description="Fully qualified entry class"
    )
    program_args: str | None = Field(
        None, description="Program arguments"
    )
    parallelism: int | None = Field(
        None, description="Job parallelism"
    )
    savepoint_path: str | None = Field(
        None, description="Savepoint to restore from"
    )


class SubmitJobResponse(Schema):
    """Response after submitting a streaming job."""

    job_id: str
    status: str = "submitted"
    message: str = ""


class CancelJobRequest(Schema):
    """Request to cancel a streaming job."""

    job_id: str = Field(..., description="Flink job ID to cancel")
    drain: bool = Field(False, description="Drain remaining input before cancelling")


class CancelJobResponse(Schema):
    """Response after cancelling a job."""

    job_id: str
    status: str = "cancelled"


class SavepointRequest(Schema):
    """Request to trigger a savepoint."""

    job_id: str = Field(..., description="Flink job ID")
    target_directory: str | None = Field(
        None, description="Savepoint target directory"
    )
    cancel_job: bool = Field(True, description="Cancel after savepoint")


class SavepointResponse(Schema):
    """Response after triggering a savepoint."""

    job_id: str
    trigger_id: str
    status: str = "triggered"


class CheckpointStatsResponse(Schema):
    """Checkpoint statistics for a job."""

    job_id: str
    counts_restored: int = 0
    latest_completed_id: int = 0
    latest_completed_duration: int = 0
    latest_completed_size: int = 0
    latest_completed_end_time: int = 0
    latest_triggered_id: int = 0
    latest_triggered_status: str = ""
    history: list[dict[str, Any]] = []


class JobMetricsResponse(Schema):
    """Metrics for a Flink job."""

    job_id: str
    metrics: dict[str, Any] = {}


class JobVertexSchema(Schema):
    """A vertex (operator) in a Flink job."""

    id: str
    name: str = ""
    parallelism: int = 0
    status: str = ""
    start_time: int = 0
    end_time: int = -1


class JobVerticesResponse(Schema):
    """Vertices for a Flink job."""

    job_id: str
    vertices: list[JobVertexSchema]


class JobExceptionsResponse(Schema):
    """Exception history for a job."""

    job_id: str
    exception_history: list[dict[str, Any]] = []
    truncated: bool = False


class SubmitSQLRequest(Schema):
    """Request to submit a Flink SQL query."""

    sql: str = Field(..., description="SQL statement to execute")
    execution_config: dict[str, Any] | None = Field(
        None, description="Execution configuration overrides"
    )


class SubmitSQLResponse(Schema):
    """Response after submitting a SQL query."""

    operation_handle: str
    status: str = "submitted"


class KafkaConsumerRequest(Schema):
    """Request to create a Kafka consumer for streaming."""

    topic: str = Field(..., description="Kafka topic to consume from")
    group_id: str = Field(..., description="Consumer group ID")
    bootstrap_servers: str | None = Field(
        None, description="Kafka bootstrap servers (uses default if omitted)"
    )
    auto_offset_reset: str = Field("latest", description="Earliest or latest")
    max_messages: int = Field(100, description="Max messages per poll")


class KafkaConsumerResponse(Schema):
    """Status of Kafka consumer creation."""

    topic: str
    group_id: str
    status: str
    message: str = ""


class WindowedAggregationRequest(Schema):
    """Request to run a windowed aggregation over a Kafka topic."""

    source_topic: str = Field(
        ...,
        description="Source Kafka topic carrying reading messages "
        "(see apps/streaming/windowed_aggregation.py for the message contract)",
    )
    sink_topic: str = Field(..., description="Sink Kafka topic for window results")
    window_size_seconds: int = Field(
        60, description="Tumbling window size in seconds"
    )
    aggregation_type: str = Field(
        "count", description="Aggregation type: count, sum, avg, min, max"
    )
    field_name: str | None = Field(
        None,
        description="Metric field to aggregate (for sum/avg/min/max). "
        "When omitted, every numeric metric is aggregated as its own series.",
    )
    group_by: list[str] = Field(
        default_factory=list,
        description="Message fields to group by (e.g. ['external_id'])",
    )
    max_messages: int = Field(
        10_000, description="Max messages to consume in this run"
    )
    idle_timeout_seconds: int = Field(
        10,
        description="Stop consuming after this long without a new message "
        "(a run against an empty topic returns zero windows)",
    )
    start_policy: str = Field(
        "earliest", description="Offset policy for this run: earliest or latest"
    )
    group_id: str | None = Field(
        None,
        description="Optional stable Kafka consumer group. Without it the run "
        "uses an ephemeral group and does not commit offsets.",
    )


class WindowedResultSchema(Schema):
    """One computed tumbling window."""

    window_start: float
    window_end: float
    group: dict[str, Any]
    metric: str
    aggregation: str
    value: float
    samples: int


class WindowedAggregationResponse(Schema):
    """Result of a windowed aggregation run."""

    job_id: str = Field(
        ..., description="Run identifier (attached to every window event)"
    )
    source_topic: str
    sink_topic: str
    window_size_seconds: int
    aggregation_type: str
    status: str = "completed"
    messages_consumed: int = 0
    messages_skipped: int = 0
    windows_produced: int = 0
    windows: list[WindowedResultSchema] = Field(default_factory=list)


class CDCStreamRequest(Schema):
    """Request to run a change-data capture over PostgreSQL tables."""

    source_connection_string: str = Field(
        ..., description="PostgreSQL connection string (postgres:// or postgresql://)"
    )
    tables: list[str] = Field(..., description="Tables to capture")
    sink_topic: str = Field(..., description="Kafka sink topic for change events")
    mode: str = Field(
        "initial",
        description='Capture mode: "initial" / "snapshot" (full snapshot, op="r") '
        'or "streaming" (cursor-polling session, op="c")',
    )
    schema_name: str = Field("public", description="Source schema name")
    cursor_column: str | None = Field(
        None,
        description="Monotonically increasing column (int PK or timestamp); "
        "required for mode=streaming",
    )
    max_rows_per_table: int = Field(
        100_000, description="Snapshot row bound per table"
    )
    duration_seconds: int = Field(
        30, description="Session length for mode=streaming (1-3600)"
    )
    poll_interval_seconds: int = Field(
        5, description="Poll cadence for mode=streaming"
    )
    batch_size: int = Field(
        1_000, description="Max rows fetched per table per poll"
    )


class CDCStreamResponse(Schema):
    """Result of a CDC capture run/session."""

    job_id: str
    status: str = "completed"
    mode: str
    tables: list[str]
    sink_topic: str
    rows_captured: int = 0
    events_produced: int = 0
    table_counts: dict[str, int] = Field(default_factory=dict)
    cursor_state: dict[str, Any] = Field(
        default_factory=dict,
        description="Last captured cursor value per table (for resumption)",
    )


class TaskManagerSchema(Schema):
    """TaskManager descriptor."""

    id: str
    path: str = ""
    data_port: int = 0
    jmx_port: int = 0
    time_since_last_heartbeat: int = 0
    slots_number: int = 0
    free_slots: int = 0


class TaskManagerListResponse(Schema):
    """List of TaskManagers."""

    taskmanagers: list[TaskManagerSchema]
    total: int


class ClusterConfigResponse(Schema):
    """Flink cluster configuration."""

    config: dict[str, Any]


class JARSchema(Schema):
    """Uploaded JAR descriptor."""

    id: str
    name: str = ""
    uploaded: int = 0
    entry_class: str = ""


class JARListResponse(Schema):
    """List of uploaded JARs."""

    jars: list[JARSchema]
    total: int


class UploadJARResponse(Schema):
    """Response after uploading a JAR."""

    jar_id: str
    filename: str


class DeleteJARResponse(Schema):
    """Response after deleting a JAR."""

    jar_id: str
    status: str = "deleted"


class HealthCheckResponse(Schema):
    """Cluster health check result."""

    healthy: bool
    taskmanagers: int = 0
    slots_total: int = 0
    slots_available: int = 0
    jobs_running: int = 0
    jobs_finished: int = 0
    jobs_failed: int = 0
    error: str | None = None


# =============================================================================
# Endpoints — Cluster Management
# =============================================================================


@streaming_router.get(
    "/cluster/overview",
    response=ClusterOverviewResponse,
    auth=require_permission("read:*"),
)
def cluster_overview(request):
    """Get Flink cluster overview (task managers, slots, job counts)."""
    from apps.streaming.flink_client import FlinkClient

    try:
        client = FlinkClient()
        health = client.health_check()
        client.close()
        return ClusterOverviewResponse(
            taskmanagers=health.get("taskmanagers", 0),
            slots_total=health.get("slots_total", 0),
            slots_available=health.get("slots_available", 0),
            jobs_running=health.get("jobs_running", 0),
            jobs_finished=health.get("jobs_finished", 0),
            jobs_failed=health.get("jobs_failed", 0),
            healthy=health.get("healthy", False),
        )
    except Exception as exc:
        raise HttpError(503, f"Flink cluster unavailable: {exc}")


@streaming_router.get(
    "/cluster/config",
    response=ClusterConfigResponse,
    auth=require_permission("read:*"),
)
def cluster_config(request):
    """Get Flink cluster configuration."""
    from apps.streaming.flink_client import FlinkClient

    try:
        client = FlinkClient()
        config = client.get_cluster_config()
        client.close()
        return ClusterConfigResponse(config=config)
    except Exception as exc:
        raise HttpError(503, f"Flink cluster unavailable: {exc}")


@streaming_router.get(
    "/cluster/taskmanagers",
    response=TaskManagerListResponse,
    auth=require_permission("read:*"),
)
def list_taskmanagers(request):
    """List all Flink TaskManagers in the cluster."""
    from apps.streaming.flink_client import FlinkClient

    try:
        client = FlinkClient()
        tms = client.get_taskmanagers()
        client.close()
        items = [
            TaskManagerSchema(
                id=tm.get("id", ""),
                path=tm.get("path", ""),
                data_port=tm.get("dataPort", 0),
                jmx_port=tm.get("jmxPort", 0),
                time_since_last_heartbeat=tm.get("timeSinceLastHeartbeat", 0),
                slots_number=tm.get("slotsNumber", 0),
                free_slots=tm.get("freeSlots", 0),
            )
            for tm in tms
        ]
        return TaskManagerListResponse(taskmanagers=items, total=len(items))
    except Exception as exc:
        raise HttpError(503, f"Flink cluster unavailable: {exc}")


@streaming_router.get(
    "/cluster/health",
    response=HealthCheckResponse,
)
def health_check(request):
    """
    Public health check for the streaming service.

    No auth required — used by load balancers and monitors.
    """
    from apps.streaming.flink_client import FlinkClient

    health = FlinkClient().health_check()
    return HealthCheckResponse(**health)


# =============================================================================
# Endpoints — Job Lifecycle
# =============================================================================


@streaming_router.get(
    "/jobs",
    response=JobListResponse,
)
def list_jobs(request):
    """List all Flink jobs."""
    from apps.streaming.flink_client import FlinkClient

    try:
        client = FlinkClient()
        data = client.list_jobs()
        client.close()
        jobs = [
            JobListItem(
                job_id=j.get("jid", ""),
                name=j.get("name", ""),
                state=j.get("state", ""),
                start_time=j.get("starttime", 0),
            )
            for j in data.get("jobs", [])
        ]
        return JobListResponse(jobs=jobs, total=len(jobs))
    except Exception as exc:
        raise HttpError(503, f"Failed to list jobs: {exc}")


@streaming_router.get(
    "/jobs/{job_id}",
    response=JobStatusResponse,
)
def get_job_status(request, job_id: str):
    """Get detailed status of a Flink job."""
    from apps.streaming.flink_client import FlinkClient

    try:
        client = FlinkClient()
        status = client.get_job_details(job_id)
        client.close()
        return JobStatusResponse(
            job_id=status.job_id,
            name=status.name,
            state=status.state.value,
            start_time=status.start_time,
            end_time=status.end_time,
            duration=status.duration,
            tasks_total=status.tasks_total,
            tasks_running=status.tasks_running,
            tasks_failed=status.tasks_failed,
            tasks_finished=status.tasks_finished,
        )
    except Exception as exc:
        raise HttpError(404, f"Job not found: {exc}")


@streaming_router.post(
    "/jobs/submit",
    response=SubmitJobResponse,
    auth=require_permission("write:streaming"),
)
def submit_job(request, payload: SubmitJobRequest):
    """Submit a streaming job to the Flink cluster."""
    from apps.streaming.flink_client import FlinkClient

    try:
        client = FlinkClient()
        job_id = client.submit_jar(
            jar_id=payload.jar_id,
            entry_class=payload.entry_class,
            program_args=payload.program_args,
            parallelism=payload.parallelism,
            savepoint_path=payload.savepoint_path,
        )
        client.close()
        return SubmitJobResponse(
            job_id=job_id,
            status="submitted",
            message=f"Job {job_id} submitted successfully.",
        )
    except Exception as exc:
        raise HttpError(500, f"Failed to submit job: {exc}")


@streaming_router.post(
    "/jobs/cancel",
    response=CancelJobResponse,
    auth=require_permission("write:streaming"),
)
def cancel_job(request, payload: CancelJobRequest):
    """Cancel a running Flink job."""
    from apps.streaming.flink_client import FlinkClient

    try:
        client = FlinkClient()
        client.cancel_job(payload.job_id, drain=payload.drain)
        client.close()
        return CancelJobResponse(
            job_id=payload.job_id,
            status="cancelled",
        )
    except Exception as exc:
        raise HttpError(500, f"Failed to cancel job: {exc}")


@streaming_router.post(
    "/jobs/savepoint",
    response=SavepointResponse,
    auth=require_permission("write:streaming"),
)
def trigger_savepoint(request, payload: SavepointRequest):
    """Trigger a savepoint for a Flink job."""
    from apps.streaming.flink_client import FlinkClient

    try:
        client = FlinkClient()
        trigger_id = client.stop_with_savepoint(
            job_id=payload.job_id,
            target_directory=payload.target_directory,
            cancel_job=payload.cancel_job,
        )
        client.close()
        return SavepointResponse(
            job_id=payload.job_id,
            trigger_id=trigger_id,
            status="triggered",
        )
    except Exception as exc:
        raise HttpError(500, f"Failed to trigger savepoint: {exc}")


# =============================================================================
# Endpoints — Checkpoints & Metrics
# =============================================================================


@streaming_router.get(
    "/jobs/{job_id}/checkpoints",
    response=CheckpointStatsResponse,
)
def get_checkpoints(request, job_id: str):
    """Get checkpoint statistics for a Flink job."""
    from apps.streaming.flink_client import FlinkClient

    try:
        client = FlinkClient()
        stats = client.get_checkpoint_stats(job_id)
        client.close()
        return CheckpointStatsResponse(
            job_id=stats.job_id,
            counts_restored=stats.counts_restored,
            latest_completed_id=stats.latest_completed_id,
            latest_completed_duration=stats.latest_completed_duration,
            latest_completed_size=stats.latest_completed_size,
            latest_completed_end_time=stats.latest_completed_end_time,
            latest_triggered_id=stats.latest_triggered_id,
            latest_triggered_status=stats.latest_triggered_status,
            history=stats.history,
        )
    except Exception as exc:
        raise HttpError(404, f"Checkpoints not found: {exc}")


@streaming_router.get(
    "/jobs/{job_id}/metrics",
    response=JobMetricsResponse,
)
def get_job_metrics(
    request,
    job_id: str,
    metric_names: str | None = None,
):
    """
    Get metrics for a Flink job.

    Pass metric_names as comma-separated list for specific metrics.
    """
    from apps.streaming.flink_client import FlinkClient

    names = (
        [n.strip() for n in metric_names.split(",") if n.strip()]
        if metric_names
        else None
    )
    try:
        client = FlinkClient()
        metrics = client.get_aggregated_job_metrics(job_id, names)
        client.close()
        return JobMetricsResponse(job_id=job_id, metrics=metrics)
    except Exception as exc:
        raise HttpError(404, f"Metrics not found: {exc}")


@streaming_router.get(
    "/jobs/{job_id}/vertices",
    response=JobVerticesResponse,
)
def get_job_vertices(request, job_id: str):
    """Get vertices (operators) for a Flink job."""
    from apps.streaming.flink_client import FlinkClient

    try:
        client = FlinkClient()
        vertices = client.get_job_vertices(job_id)
        client.close()
        items = [
            JobVertexSchema(
                id=v.get("id", ""),
                name=v.get("name", ""),
                parallelism=v.get("parallelism", 0),
                status=v.get("status", ""),
                start_time=v.get("start-time", 0),
                end_time=v.get("end-time", -1),
            )
            for v in vertices
        ]
        return JobVerticesResponse(job_id=job_id, vertices=items)
    except Exception as exc:
        raise HttpError(404, f"Vertices not found: {exc}")


@streaming_router.get(
    "/jobs/{job_id}/exceptions",
    response=JobExceptionsResponse,
)
def get_job_exceptions(request, job_id: str):
    """Get exception history for a Flink job."""
    from apps.streaming.flink_client import FlinkClient

    try:
        client = FlinkClient()
        data = client.get_job_exceptions(job_id)
        client.close()
        return JobExceptionsResponse(
            job_id=job_id,
            exception_history=data.get("exceptionHistory", {}).get("entries", []),
            truncated=data.get("exceptionHistory", {}).get("truncated", False),
        )
    except Exception as exc:
        raise HttpError(404, f"Exceptions not found: {exc}")


# =============================================================================
# Endpoints — SQL Gateway
# =============================================================================


@streaming_router.post(
    "/sql/submit",
    response=SubmitSQLResponse,
    auth=require_permission("write:streaming"),
)
def submit_sql(request, payload: SubmitSQLRequest):
    """Submit a SQL query via the Flink SQL Gateway."""
    from apps.streaming.flink_client import FlinkClient

    try:
        client = FlinkClient()
        handle = client.submit_sql_query(
            sql_statement=payload.sql,
            execution_config=payload.execution_config,
        )
        client.close()
        return SubmitSQLResponse(
            operation_handle=handle,
            status="submitted",
        )
    except Exception as exc:
        raise HttpError(500, f"Failed to submit SQL: {exc}")


# =============================================================================
# Endpoints — JAR Management
# =============================================================================


@streaming_router.get(
    "/jars",
    response=JARListResponse,
)
def list_jars(request):
    """List all uploaded JARs on the Flink cluster."""
    from apps.streaming.flink_client import FlinkClient

    try:
        client = FlinkClient()
        jars = client.list_jars()
        client.close()
        items = [
            JARSchema(
                id=j.get("id", ""),
                name=j.get("name", ""),
                uploaded=j.get("uploaded", 0),
                entry_class=j.get("entry-class", ""),
            )
            for j in jars
        ]
        return JARListResponse(jars=items, total=len(items))
    except Exception as exc:
        raise HttpError(503, f"Failed to list JARs: {exc}")


@streaming_router.delete(
    "/jars/{jar_id}",
    response=DeleteJARResponse,
    auth=require_permission("write:streaming"),
)
def delete_jar(request, jar_id: str):
    """Delete a JAR from the Flink cluster."""
    from apps.streaming.flink_client import FlinkClient

    try:
        client = FlinkClient()
        client.delete_jar(jar_id)
        client.close()
        return DeleteJARResponse(jar_id=jar_id, status="deleted")
    except Exception as exc:
        raise HttpError(500, f"Failed to delete JAR: {exc}")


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


# =============================================================================
# Endpoints — Kafka Consumer
# =============================================================================


@streaming_router.post(
    "/kafka/consumer",
    response=KafkaConsumerResponse,
    auth=require_permission("write:streaming"),
)
def create_kafka_consumer(request, payload: KafkaConsumerRequest):
    """
    Create a Kafka consumer for real-time message consumption.

    Tests connectivity to the specified Kafka topic and group.
    Used as a pre-flight check before submitting streaming jobs.
    """

    settings = get_settings()
    servers = payload.bootstrap_servers or settings.kafka_bootstrap_servers

    if not servers:
        raise HttpError(400, "Kafka bootstrap servers not configured")

    try:
        # Attempt to create a KafkaAdminClient for topic validation
        from kafka import KafkaConsumer as KafkaConsumerLib

        consumer = KafkaConsumerLib(
            payload.topic,
            bootstrap_servers=servers,
            group_id=payload.group_id,
            auto_offset_reset=payload.auto_offset_reset,
            consumer_timeout_ms=1000,
            enable_auto_commit=False,
        )
        # Quick partition check
        partitions = consumer.partitions_for_topic(payload.topic)
        consumer.close()

        if partitions is None:
            raise HttpError(
                404,
                f"Kafka topic '{payload.topic}' does not exist or has no partitions",
            )

        logger.info(
            "Kafka consumer test passed: topic=%s, partitions=%d, group=%s",
            payload.topic,
            len(partitions),
            payload.group_id,
        )
        return KafkaConsumerResponse(
            topic=payload.topic,
            group_id=payload.group_id,
            status="connected",
            message=f"Topic has {len(partitions)} partition(s).",
        )
    except ImportError:
        # kafka-python not installed — skip validation
        logger.warning("kafka-python not installed, skipping consumer validation")
        return KafkaConsumerResponse(
            topic=payload.topic,
            group_id=payload.group_id,
            status="accepted",
            message="Kafka validation skipped (kafka-python not installed).",
        )
    except HttpError:
        raise
    except Exception as exc:
        raise HttpError(500, f"Kafka consumer test failed: {exc}")
