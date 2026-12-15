"""
Streaming API endpoints — cluster management, job lifecycle, checkpoints &
metrics, and JAR management.

Extracted from api.py (650-line structural split — definitions moved
byte-verbatim; only module-level glue differs).
"""

from __future__ import annotations

from ninja.errors import HttpError

from apps.core.security.auth import require_permission
from apps.streaming.api_base import streaming_router
from apps.streaming.api_schemas import (
    CancelJobRequest,
    CancelJobResponse,
    CheckpointStatsResponse,
    ClusterConfigResponse,
    ClusterOverviewResponse,
    DeleteJARResponse,
    HealthCheckResponse,
    JARListResponse,
    JARSchema,
    JobExceptionsResponse,
    JobListItem,
    JobListResponse,
    JobMetricsResponse,
    JobStatusResponse,
    JobVertexSchema,
    JobVerticesResponse,
    SavepointRequest,
    SavepointResponse,
    SubmitJobRequest,
    SubmitJobResponse,
    TaskManagerListResponse,
    TaskManagerSchema,
)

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
