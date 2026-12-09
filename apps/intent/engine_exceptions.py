"""Exception types raised by the intent engine: resource limits and plan validation."""

from __future__ import annotations

from typing import Any

# ── Cost / resource limit exceptions ───────────────────────────────────────


class PlanLimitExceeded(Exception):
    """Raised when a plan exceeds configured resource limits."""

    def __init__(
        self, message: str, limit_type: str, detail: dict[str, Any] | None = None
    ):
        super().__init__(message)
        self.limit_type = limit_type
        self.detail = detail or {}


class PlanValidationError(Exception):
    """Raised when a plan fails structural or security validation."""

    def __init__(
        self, message: str, field: str = "", detail: dict[str, Any] | None = None
    ):
        super().__init__(message)
        self.field = field
        self.detail = detail or {}
