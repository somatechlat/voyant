"""Airbyte client shared types: job status enum and client configuration."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import StrEnum
from typing import Any

# =============================================================================
# Airbyte Job States
# =============================================================================


class AirbyteJobStatus(StrEnum):
    """
    Enumeration representing the possible states of an Airbyte synchronization job.
    """

    PENDING = "pending"
    RUNNING = "running"
    INCOMPLETE = "incomplete"
    FAILED = "failed"
    SUCCEEDED = "succeeded"
    CANCELLED = "cancelled"


# =============================================================================
# Client Configuration
# =============================================================================


@dataclass
class AirbyteClientConfig:
    """
    Configuration settings for the Airbyte client.

    Attributes:
        base_url (str): The base URL for the Airbyte API.
        timeout_seconds (float): Default timeout for HTTP requests in seconds.
        max_retries (int): Maximum number of retries for transient HTTP errors.
        cb_failure_threshold (int): Number of consecutive failures before the circuit opens.
        cb_recovery_timeout (float): Time (in seconds) the circuit
            stays open before trying to close.
        cb_success_threshold (int): Number of successful requests
            in half-open state required to close.
        api_key (Optional[str]): API key for bearer token authentication.
        basic_auth_user (Optional[str]): Username for basic authentication.
        basic_auth_password (Optional[str]): Password for basic authentication.
    """

    base_url: str = ""
    timeout_seconds: float = 30.0
    max_retries: int = 3

    # Circuit breaker settings.
    cb_failure_threshold: int = 5
    cb_recovery_timeout: float = 60.0
    cb_success_threshold: int = 3

    # Authentication credentials.
    api_key: str | None = None
    basic_auth_user: str | None = None
    basic_auth_password: str | None = None


# =============================================================================
# Health Check Result
# =============================================================================


@dataclass(frozen=True)
class AirbyteHealth:
    """Typed outcome of an Airbyte health probe.

    Fail-closed contract: when ``healthy`` is False the real failure is always
    reported in ``error`` (message), ``error_type`` (exception class name) and
    ``details`` — a failed probe is never silently reduced to a bare ``False``.
    """

    healthy: bool
    checked_at: datetime
    error: str | None = None
    error_type: str | None = None
    details: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        """Serialize the result (e.g. for health endpoints)."""
        return {
            "healthy": self.healthy,
            "checked_at": self.checked_at.isoformat(),
            "error": self.error,
            "error_type": self.error_type,
            "details": dict(self.details),
        }

