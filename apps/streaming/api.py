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

Structural split (650-line gate): schemas live in api_schemas, the shared
router in api_base, and the endpoint groups in api_cluster (cluster, jobs,
checkpoints & metrics, JARs) and api_windowed_cdc (windowed aggregation &
CDC). This module re-exports every schema and endpoint under its original
name and re-exports streaming_router; importing it registers the complete
route table in the original order.
"""

from __future__ import annotations

import logging
from typing import Any  # noqa: F401

from ninja import Field, Router, Schema  # noqa: F401
from ninja.errors import HttpError  # noqa: F401

from apps.core.middleware import get_tenant_id  # noqa: F401
from apps.core.security.auth import require_permission  # noqa: F401

logger = logging.getLogger(__name__)


# Unreferenced anywhere in the repo (no /jars/upload endpoint exists — JAR
# upload goes through the Temporal activities, see apps/streaming/activities.py).
# Left in place rather than moved: dead code is reported, never split.
class UploadJARResponse(Schema):
    """Response after uploading a JAR."""

    jar_id: str
    filename: str


# Re-exported router, schemas and endpoints. Import order matches the original
# route registration order.
from apps.streaming.api_base import streaming_router  # noqa: E402, F401, I001
from apps.streaming.api_schemas import (  # noqa: E402, F401
    CDCStreamRequest,
    CDCStreamResponse,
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
    WindowedAggregationRequest,
    WindowedAggregationResponse,
    WindowedResultSchema,
)
from apps.streaming.api_cluster import (  # noqa: E402, F401
    cancel_job,
    cluster_config,
    cluster_overview,
    delete_jar,
    get_checkpoints,
    get_job_exceptions,
    get_job_metrics,
    get_job_status,
    get_job_vertices,
    health_check,
    list_jars,
    list_jobs,
    list_taskmanagers,
    submit_job,
    trigger_savepoint,
)
from apps.streaming.api_windowed_cdc import (  # noqa: E402, F401
    create_cdc_processing,
    create_windowed_aggregation,
)
