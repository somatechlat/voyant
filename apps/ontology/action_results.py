"""Action Execution Engine — result dataclasses.

Definitions moved verbatim from apps/ontology/action_executor.py.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

# ---------------------------------------------------------------------------
# Result dataclasses
# ---------------------------------------------------------------------------


@dataclass
class ActionResult:
    """Result returned by ActionExecutor.execute()."""

    success: bool
    action_id: str | None = None
    object_id: str | None = None
    changes: dict[str, Any] = field(default_factory=dict)
    side_effects_executed: list[str] = field(default_factory=list)
    errors: list[dict[str, str]] = field(default_factory=list)


@dataclass
class UndoResult:
    """Result returned by ActionExecutor.undo()."""

    success: bool
    action_id: str | None = None
    object_id: str | None = None
    reverted_fields: list[str] = field(default_factory=list)
    errors: list[dict[str, str]] = field(default_factory=list)
