"""Result-set masking: apply AEGIS masking decisions to query results.

Shared applicator for governed query engines (currently the DuckDB path,
``apps.core.lib.duckdb_governance``; the Trino path converges here in a later
integration step).  Per cell, most specific wins:

1. a *matching* cell-security policy is authoritative (``$viewer.*`` row
   conditions included): allow → raw, mask → its spec, deny → NULL;
2. otherwise the gate's per-column directive (classification / cell);
3. otherwise the resolved ``ColumnMaskPolicy`` / ``ColumnMask`` spec;
4. otherwise table-level ``requires_masking`` (redact).

MASK/DENY are the protective effects and always beat "leave raw"; DENY
suppresses the cell (NULL) while the row stays visible — the semantics of
``CellSecurityEngine.apply_cell_masks``.  Redaction itself is delegated to the
single masking vocabulary (``apps.governance.masking``).

GOV-F-004 / GOV-F-007 / GOV-F-011
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from apps.core.lib.trino import QueryResult
from apps.governance.enforcement import (
    CellEvaluation,
    ColumnDirective,
    Effect,
    EnforcementGate,
    Viewer,
)
from apps.governance.masking import MaskSpec

__all__ = [
    "MaskingSummary",
    "apply_result_masking",
    "select_active_column_mask_sources",
    "select_active_column_masks",
]


@dataclass(frozen=True)
class MaskingSummary:
    """Counts describing the masking applied to one result set."""

    rows: int
    masked_cells: int
    suppressed_cells: int

    def as_reason(self) -> str:
        return (
            f"rows={self.rows} masked_cells={self.masked_cells} "
            f"suppressed_cells={self.suppressed_cells}"
        )


def _mask_applies(mask: Any, user_roles: Sequence[str], tables: Sequence[str]) -> bool:
    """Role/table scoping shared by ColumnMaskPolicy and ColumnMask (mirrors Trino)."""
    exempt: list[str] = getattr(mask, "exempt_roles", []) or []
    if any(r in exempt for r in user_roles):
        return False
    if mask.table_name != "*" and mask.table_name not in tables:
        return False
    applies: list[str] = (
        getattr(mask, "applies_to_roles", None) or getattr(mask, "roles", None) or []
    )
    return not applies or any(r in applies for r in user_roles)


def select_active_column_mask_sources(
    column_mask_policies: Sequence[Any],
    column_masks: Sequence[Any],
    tables: Sequence[str],
    user_roles: Sequence[str],
) -> dict[str, tuple[str, MaskSpec]]:
    """Resolve ``column -> (policy name, mask spec)`` (first match per family)."""
    sources: dict[str, tuple[str, MaskSpec]] = {}
    for family in (column_mask_policies, column_masks):
        for mask in family:
            if not _mask_applies(mask, user_roles, tables):
                continue
            sources.setdefault(
                mask.column_name,
                (
                    str(getattr(mask, "name", "")),
                    MaskSpec.from_policy(mask.mask_type, mask.mask_config),
                ),
            )
    return sources


def select_active_column_masks(
    column_mask_policies: Sequence[Any],
    column_masks: Sequence[Any],
    tables: Sequence[str],
    user_roles: Sequence[str],
) -> dict[str, MaskSpec]:
    """Resolve the effective mask spec per column name (first match per family)."""
    return {
        column: spec
        for column, (_name, spec) in select_active_column_mask_sources(
            column_mask_policies, column_masks, tables, user_roles
        ).items()
    }


def _cell_effect_for(
    gate: EnforcementGate,
    viewer: Viewer,
    tables: Sequence[str],
    column: str,
    row: Mapping[str, Any],
) -> CellEvaluation:
    """First cell-security match across the referenced tables (deterministic order)."""
    for table in sorted(tables):
        evaluation = gate.resolve_cell(viewer, table, column, row)
        if evaluation.effect is not None:
            return evaluation
    return CellEvaluation(None)


def _resolve_cell(
    gate: EnforcementGate,
    viewer: Viewer,
    tables: Sequence[str],
    column: str,
    row: Mapping[str, Any],
    cell_columns: frozenset[str],
    directives: Mapping[str, ColumnDirective],
    mask_all_columns: bool,
    column_mask_specs: Mapping[str, MaskSpec],
) -> tuple[Effect | None, MaskSpec]:
    """Decide the effect/spec for one cell (None effect = leave the value as-is)."""
    if column in cell_columns:
        evaluation = _cell_effect_for(gate, viewer, tables, column, row)
        if evaluation.effect is not None:
            return evaluation.effect, evaluation.mask

    directive = directives.get(column)
    if directive is not None:
        return directive.effect, directive.mask

    spec = column_mask_specs.get(column)
    if spec is not None:
        return Effect.MASK, spec

    if mask_all_columns:
        return Effect.MASK, MaskSpec("redact")

    return None, MaskSpec()


def apply_result_masking(
    result: QueryResult,
    *,
    viewer: Viewer,
    tables: Sequence[str],
    gate: EnforcementGate,
    directives: Mapping[str, ColumnDirective],
    mask_all_columns: bool,
    column_mask_specs: Mapping[str, MaskSpec],
) -> tuple[QueryResult, MaskingSummary]:
    """Apply cell-security, gate directives and column masks to a result set."""
    if not result.columns:
        return result, MaskingSummary(rows=result.row_count, masked_cells=0, suppressed_cells=0)

    cell_columns = gate.cell_columns_for(tables)
    masked_cells = 0
    suppressed_cells = 0
    new_rows: list[list[Any]] = []

    for row in result.rows:
        row_mapping = dict(zip(result.columns, row))
        new_row = list(row)
        for index, column in enumerate(result.columns):
            if index >= len(new_row):
                continue
            effect, spec = _resolve_cell(
                gate,
                viewer,
                tables,
                column,
                row_mapping,
                cell_columns,
                directives,
                mask_all_columns,
                column_mask_specs,
            )
            if effect is None or effect is Effect.ALLOW:
                continue  # no policy for the cell, or an explicit allow → raw
            if effect is Effect.DENY:
                new_row[index] = None
                suppressed_cells += 1
            else:
                new_row[index] = spec.apply(new_row[index])
                masked_cells += 1
        new_rows.append(new_row)

    summary = MaskingSummary(
        rows=len(new_rows), masked_cells=masked_cells, suppressed_cells=suppressed_cells
    )
    masked_result = QueryResult(
        columns=result.columns,
        rows=new_rows,
        row_count=result.row_count,
        truncated=result.truncated,
        execution_time_ms=result.execution_time_ms,
        query_id=result.query_id,
    )
    return masked_result, summary
