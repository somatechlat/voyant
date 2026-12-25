"""Small helpers for the governed DuckDB query path.

Extracted from ``duckdb_governance.py`` to keep that module under the
650-line house limit (RULES / check_file_length gate).
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any


def merge_directives(target: dict[str, Any], directives: Sequence[Any]) -> None:
    """Merge per-table directives; DENY (suppression) is the most protective."""
    from apps.core.lib.duckdb_governance import Effect

    for directive in directives:
        current = target.get(directive.column)
        if current is None or (current.effect is Effect.MASK and directive.effect is Effect.DENY):
            target[directive.column] = directive


def duckdb_parameters(
    parameters: Sequence[Any] | Mapping[str, Any] | None,
) -> Sequence[Any] | Mapping[str, Any]:
    """duckdb's execute() takes no parameters argument when none are supplied."""
    return parameters if parameters is not None else []
