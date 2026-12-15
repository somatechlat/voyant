"""
Flink client exceptions, enums and response dataclasses.

Extracted from flink_client.py (650-line structural split — definitions moved
byte-verbatim; only module-level glue differs).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any

# =============================================================================
# Exceptions
# =============================================================================


class FlinkClientError(Exception):
    """Base exception for Flink client errors."""


class FlinkJobNotFoundError(FlinkClientError):
    """Raised when a Flink job is not found."""


class FlinkClusterUnavailableError(FlinkClientError):
    """Raised when the Flink cluster is unreachable."""


# =============================================================================
# Enums & Dataclasses
# =============================================================================


class JobState(StrEnum):
    """Flink job lifecycle states."""

    INITIALIZING = "INITIALIZING"
    CREATED = "CREATED"
    RUNNING = "RUNNING"
    FAILING = "FAILING"
    FAILED = "FAILED"
    CANCELLING = "CANCELLING"
    CANCELED = "CANCELED"
    FINISHED = "FINISHED"
    RESTARTING = "RESTARTING"
    SUSPENDED = "SUSPENDED"
    RECONCILING = "RECONCILING"


@dataclass
class FlinkJobStatus:
    """Structured representation of a Flink job status."""

    job_id: str
    name: str
    state: JobState
    start_time: int = 0
    end_time: int = -1
    duration: int = 0
    tasks_total: int = 0
    tasks_running: int = 0
    tasks_failed: int = 0
    tasks_canceling: int = 0
    tasks_canceled: int = 0
    tasks_finished: int = 0

    @classmethod
    def from_api(cls, data: dict[str, Any]) -> FlinkJobStatus:
        """Construct from Flink REST API /jobs/{id} response."""
        tasks = data.get("tasks", {})
        return cls(
            job_id=data.get("jid", ""),
            name=data.get("name", ""),
            state=JobState(data.get("state", "CREATED")),
            start_time=data.get("start-time", 0),
            end_time=data.get("end-time", -1),
            duration=data.get("duration", 0),
            tasks_total=tasks.get("total", 0),
            tasks_running=tasks.get("RUNNING", 0),
            tasks_failed=tasks.get("FAILED", 0),
            tasks_canceling=tasks.get("CANCELING", 0),
            tasks_canceled=tasks.get("CANCELED", 0),
            tasks_finished=tasks.get("FINISHED", 0),
        )


@dataclass
class CheckpointStats:
    """Checkpoint statistics for a Flink job."""

    job_id: str
    counts_restored: int = 0
    latest_completed_id: int = 0
    latest_completed_duration: int = 0
    latest_completed_size: int = 0
    latest_completed_end_time: int = 0
    latest_triggered_id: int = 0
    latest_triggered_status: str = ""
    history: list[dict[str, Any]] = field(default_factory=list)

    @classmethod
    def from_api(cls, job_id: str, data: dict[str, Any]) -> CheckpointStats:
        """Construct from Flink REST API /jobs/{id}/checkpoints response."""
        counts = data.get("counts", {})
        latest = data.get("latest", {})
        completed = latest.get("completed", {})
        triggered = data.get("latest", {}).get("triggered", {})
        history_raw = data.get("history", [])

        return cls(
            job_id=job_id,
            counts_restored=counts.get("restored", 0),
            latest_completed_id=completed.get("id", 0),
            latest_completed_duration=completed.get("duration", 0),
            latest_completed_size=completed.get("size", 0),
            latest_completed_end_time=completed.get("end-to-end-duration", 0),
            latest_triggered_id=triggered.get("id", 0),
            latest_triggered_status=triggered.get("status", ""),
            history=[
                {
                    "id": h.get("id", 0),
                    "status": h.get("status", ""),
                    "duration": h.get("duration", 0),
                    "end_to_end_duration": h.get("end-to-end-duration", 0),
                }
                for h in history_raw[:10]  # Keep last 10
            ],
        )
