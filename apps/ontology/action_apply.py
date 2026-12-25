"""Property-level helpers for the action executor.

Extracted from ``action_executor.py`` to keep the module under the
650-line house limit (RULES / check_file_length gate).
"""

from __future__ import annotations

from typing import Any


def apply_params_to_object(obj: Any, params: dict[str, Any]) -> dict[str, Any]:
    """Merge param values into object properties; return the diff of changes."""
    changes: dict[str, Any] = {}
    for key, value in params.items():
        old_value = obj.properties.get(key)
        if old_value != value:
            changes[key] = {"old": old_value, "new": value}
            obj.properties[key] = value
    return changes


def full_revert(obj: Any, execution: Any) -> list[str]:
    """Revert all properties to the snapshot taken before execution."""
    reverted = []
    for key, old_val in execution.previous_values.items():
        current = obj.properties.get(key)
        if current != old_val:
            obj.properties[key] = old_val
            reverted.append(key)
    # Remove keys that were added during the action
    for key in list(obj.properties.keys()):
        if key not in execution.previous_values:
            del obj.properties[key]
            reverted.append(key)
    return reverted
