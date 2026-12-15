"""Apache Flink REST API client with full job lifecycle management.

Structural split (650-line gate): exceptions, enums and response dataclasses
live in flink_models and the FlinkClient REST client in flink_rest. This
module re-exports every original name.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from enum import StrEnum  # noqa: F401
from pathlib import Path  # noqa: F401
from typing import Any

import httpx  # noqa: F401

from apps.core.config import get_settings  # noqa: F401

logger = logging.getLogger(__name__)


# Unreferenced anywhere in the repo (the dashboard's JobMetrics TypeScript
# interface is unrelated). Left in place rather than moved: dead code is
# reported, never split.
@dataclass
class JobMetrics:
    """Key metrics for a Flink job."""

    job_id: str
    metrics: dict[str, Any] = field(default_factory=dict)


from apps.streaming.flink_models import (  # noqa: E402, F401
    CheckpointStats,
    FlinkClientError,
    FlinkClusterUnavailableError,
    FlinkJobNotFoundError,
    FlinkJobStatus,
    JobState,
)
from apps.streaming.flink_rest import FlinkClient  # noqa: E402, F401
