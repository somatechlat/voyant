"""
Request/response schemas for the streaming API.

Extracted from api.py (650-line structural split — definitions moved
byte-verbatim; only module-level glue differs).
"""

from __future__ import annotations

from typing import Any

from ninja import Field, Schema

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
