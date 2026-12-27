"""Policy application for exports: row filters, column masks, markings (Phase 1.6).

All three effects use the live governance sources:

* row filters come from active ``RowSecurityPolicy`` rows (same applicability and
  filter semantics as the Trino client; an unevaluable filter type such as
  ``custom_sql`` refuses the export fail-closed);
* column masks come from active ``ColumnMaskPolicy`` / ``ColumnMask`` rows via
  the shared :func:`select_active_column_mask_sources` and the shared masking
  vocabulary;
* column markings come from stored ``MarkingAttachment`` rows resolved through
  :func:`effective_marking` and decided by the shared :func:`gate_decision`
  (gate ``export``), so a denied column is redacted and the denial receipted.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from typing import Any

from apps.core.lib.trino import TrinoClient
from apps.governance.export_common import AppliedPolicies, ExportRefused
from apps.governance.marking_lattice import Marking
from apps.governance.markings_service import effective_marking, gate_decision, join_derivation
from apps.governance.masking import MASK_REDACTED
from apps.governance.result_masking import select_active_column_mask_sources

__all__ = [
    "apply_export_policies",
    "derived_marking",
]


def _row_matches(policy: Any, row: Mapping[str, Any], actor: str, roles: Sequence[str]) -> bool:
    """Evaluate one RLS policy against a row with the Trino semantics."""
    filter_type = policy.filter_type
    config = dict(policy.filter_config or {})
    if filter_type == "user_match":
        column = config.get("column", policy.column_name or "tenant_id")
        return str(row.get(column)) == str(actor or "")
    if filter_type == "role_based":
        column = config.get("column", policy.column_name or "role")
        role_map = config.get("role_map", {}) or {}
        allowed: set[str] = set()
        for role in roles:
            values = role_map.get(role, [])
            if "*" in values:
                return True
            allowed.update(str(v) for v in values)
        return str(row.get(column)) in allowed
    raise ExportRefused(
        "row_filter_unsupported",
        f"row filter {policy.name!r} uses filter type {filter_type!r} that the export "
        "path cannot evaluate — export refused fail-closed",
    )


def _column_marking_denied(
    tenant_id: str,
    *,
    table_name: str,
    column: str,
    roles: Sequence[str],
    actor: str,
    correlation_id: str,
) -> bool:
    resource_id = f"{table_name}.{column}"
    marking = effective_marking(tenant_id, "column", resource_id)
    return not gate_decision(
        tenant_id,
        gate="export",
        marking=marking,
        roles=roles,
        actor=actor,
        resource_type="column",
        resource_id=resource_id,
        correlation_id=correlation_id,
    )


def apply_export_policies(
    tenant_id: str,
    *,
    table_name: str,
    columns: Sequence[str],
    rows: Iterable[Mapping[str, Any]],
    actor: str,
    roles: Iterable[str],
    correlation_id: str = "",
) -> AppliedPolicies:
    """Apply active row filters, column masks and column markings to rows."""
    from apps.governance.models import ColumnMask, ColumnMaskPolicy, RowSecurityPolicy

    role_list = list(roles)
    row_list = [dict(row) for row in rows]
    column_list = list(columns) or sorted({key for row in row_list for key in row})
    applied: list[dict[str, Any]] = []

    policies = list(
        RowSecurityPolicy.objects.filter(
            tenant_id=tenant_id, status="active", table_name=table_name
        ).order_by("created_at")
    )
    for policy in policies:
        if not TrinoClient._policy_applies(policy, actor, role_list):
            continue
        applied.append(
            {
                "type": "row_filter",
                "name": policy.name,
                "table": policy.table_name,
                "filter_type": policy.filter_type,
            }
        )
        row_list = [row for row in row_list if _row_matches(policy, row, actor, role_list)]

    mask_sources = select_active_column_mask_sources(
        list(ColumnMaskPolicy.objects.filter(tenant_id=tenant_id, status="active")),
        list(ColumnMask.objects.filter(tenant_id=tenant_id, status="active")),
        [table_name],
        role_list,
    )
    for column, (name, mask_spec) in mask_sources.items():
        if column in column_list:
            applied.append(
                {
                    "type": "column_mask",
                    "name": name,
                    "column": column,
                    "mask_type": mask_spec.mask_type,
                }
            )

    denied_columns: set[str] = set()
    for column in column_list:
        if _column_marking_denied(
            tenant_id,
            table_name=table_name,
            column=column,
            roles=role_list,
            actor=actor,
            correlation_id=correlation_id,
        ):
            denied_columns.add(column)
            applied.append({"type": "column_marking", "column": column})

    masked_cells = 0
    out_rows: list[dict[str, Any]] = []
    for row in row_list:
        new_row: dict[str, Any] = {}
        for key, value in row.items():
            if key in denied_columns:
                new_row[key] = None if value is None else MASK_REDACTED
                if value is not None:
                    masked_cells += 1
            elif key in mask_sources:
                _name, spec = mask_sources[key]
                new_row[key] = spec.apply(value)
                if value is not None:
                    masked_cells += 1
            else:
                new_row[key] = value
        out_rows.append(new_row)

    return AppliedPolicies(
        rows=out_rows, columns=column_list, policies_applied=applied, masked_cells=masked_cells
    )


def derived_marking(
    tenant_id: str,
    *,
    source_resource_type: str,
    source_resource_id: str,
    table_name: str,
    columns: Sequence[str],
    actor: str,
    correlation_id: str,
) -> tuple[Marking, dict[str, Any]]:
    """Join the source marking with every column marking for this export."""
    source = effective_marking(tenant_id, source_resource_type, source_resource_id)
    column_markings = {
        column: effective_marking(tenant_id, "column", f"{table_name}.{column}")
        for column in columns
    }
    derived = join_derivation(
        tenant_id,
        inputs=[source, *column_markings.values()],
        actor=actor,
        correlation_id=correlation_id,
    )
    markings = {
        "source": source.as_dict(),
        "columns": {col: marking.as_dict() for col, marking in column_markings.items()},
        "derived": derived.as_dict(),
    }
    return derived, markings
