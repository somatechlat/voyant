"""Single export path with policy propagation (Phase 1.6 · VOY-F-086).

One service answers every export and derived-artifact read:

* **Policy at export time** — active row filters drop rows, active column masks
  transform cells through the shared masking vocabulary, and column/source
  markings denied to the caller redact the cell through the shared
  :func:`gate_decision` (gate ``export``), which writes the denial receipt.
* **Stamp** — every export carries policy metadata (tenant, actor, policies
  applied, markings, timestamp, hash) inside the file.
* **Re-import** — the stamp is read back, the hash is verified, the current
  source policies are re-applied and a caller without source clearance is
  denied with a receipt. A cross-tenant stamp is refused.
* **Derived copies** — caches, embeddings and reports inherit the join of their
  source markings; reading one asks the same decision (gate ``rest``) and a
  denial receipt is written.
* **Receipts** — every export, re-import, derived registration and download
  writes a receipt; every denial writes a denial receipt.

Fail-closed rules (VOY-ARCH-LAW-00): an unknown format, an unevaluable row
filter (``custom_sql``), a missing stamp or a hash mismatch refuses the
operation instead of letting data out.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from typing import Any

from django.core.exceptions import ValidationError

from apps.governance.export_codec import build_content, parse_content, to_body
from apps.governance.export_common import (
    DERIVED_KINDS,
    EXPORT_FORMATS,
    ExportDenied,
    ExportError,
    ExportNotFound,
    ExportRefused,
    deny_receipt,
    now_iso,
    sha256_hex,
)
from apps.governance.export_policies import apply_export_policies, derived_marking
from apps.governance.marking_lattice import MarkingError, default_lattice
from apps.governance.markings_service import (
    effective_marking,
    gate_decision,
    join_derivation,
)
from apps.governance.models_exports import ExportArtifact
from apps.governance.models_receipts import Receipt
from apps.governance.receipts import ReceiptLedger

__all__ = [
    "DERIVED_KINDS",
    "EXPORT_FORMATS",
    "ExportDenied",
    "ExportError",
    "ExportNotFound",
    "ExportRefused",
    "apply_export_policies",
    "authorize_download",
    "create_export",
    "parse_content",
    "read_derived_artifact",
    "read_export_artifact",
    "register_derived_artifact",
    "reimport_export",
    "serialize_artifact",
]


# ── Public service operations ─────────────────────────────────────────────


def create_export(
    tenant_id: str,
    *,
    table_name: str,
    columns: Sequence[str] | None = None,
    rows: Iterable[Mapping[str, Any]],
    actor: str,
    roles: Iterable[str],
    format: str = "json",
    source_resource_type: str = "table",
    source_resource_id: str = "",
    correlation_id: str = "",
) -> ExportArtifact:
    """The ONE export path: apply policies, stamp the file, receipt the export."""
    if format not in EXPORT_FORMATS:
        raise ExportRefused("unknown_format", f"unknown export format {format!r}")
    if not table_name:
        raise ExportRefused("table_required", "table_name is required")
    role_list = list(roles)
    source_id = source_resource_id or table_name
    source_marking = effective_marking(tenant_id, source_resource_type, source_id)
    if not gate_decision(
        tenant_id,
        gate="export",
        marking=source_marking,
        roles=role_list,
        actor=actor,
        resource_type=source_resource_type,
        resource_id=source_id,
        correlation_id=correlation_id,
    ):
        raise ExportDenied(
            "missing_clearance",
            "export denied: caller clearance does not dominate the source marking",
        )

    raw_rows = [dict(row) for row in rows]
    column_list = list(columns or []) or sorted({key for row in raw_rows for key in row})
    applied = apply_export_policies(
        tenant_id,
        table_name=table_name,
        columns=column_list,
        rows=raw_rows,
        actor=actor,
        roles=role_list,
        correlation_id=correlation_id,
    )
    derived, markings = derived_marking(
        tenant_id,
        source_resource_type=source_resource_type,
        source_resource_id=source_id,
        table_name=table_name,
        columns=column_list,
        actor=actor,
        correlation_id=correlation_id,
    )
    stamp_base = {
        "tenant_id": tenant_id,
        "actor": actor,
        "roles": sorted(role_list),
        "source": {
            "resource_type": source_resource_type,
            "resource_id": source_id,
            "table_name": table_name,
        },
        "format": format,
        "row_count": len(applied.rows),
        "policies_applied": applied.policies_applied,
        "markings": markings,
        "timestamp": now_iso(),
    }
    content, digest, stamp = build_content(applied.rows, column_list, stamp_base, format)
    artifact = ExportArtifact.objects.create(
        tenant_id=tenant_id,
        artifact_kind=ExportArtifact.ArtifactKind.EXPORT,
        name=f"{table_name}.{format}",
        source_resource_type=source_resource_type,
        source_resource_id=source_id,
        format=format,
        content=content,
        content_hash=digest,
        row_count=len(applied.rows),
        marking_level=derived.level,
        marking_compartments=sorted(derived.compartments),
        policy_stamp=stamp,
        actor=actor,
    )
    ReceiptLedger.write(
        tenant_id,
        kind=Receipt.Kind.MUTATION,
        action="export.created",
        actor=actor,
        actor_lane=Receipt.Lane.USER,
        resource_type="ExportArtifact",
        resource_id=str(artifact.id),
        outcome=Receipt.Outcome.SUCCESS,
        after={
            "artifact_id": str(artifact.id),
            "content_hash": digest,
            "row_count": len(applied.rows),
            "marking": derived.as_dict(),
        },
        details={
            "table_name": table_name,
            "format": format,
            "policies_applied": applied.policies_applied,
            "masked_cells": applied.masked_cells,
            "markings": markings,
        },
        undo={"undoable": False},
    )
    return artifact


def _get_artifact(tenant_id: str, artifact_id: str, kinds: Sequence[str]) -> ExportArtifact:
    try:
        row = ExportArtifact.objects.filter(
            tenant_id=tenant_id, id=artifact_id, artifact_kind__in=list(kinds)
        ).first()
    except (ValueError, ValidationError):
        row = None
    if row is None:
        raise ExportNotFound("artifact_not_found", f"artifact {artifact_id} not found")
    return row


def _gate_artifact(
    tenant_id: str,
    row: ExportArtifact,
    *,
    gate: str,
    actor: str,
    roles: Iterable[str],
    correlation_id: str = "",
) -> None:
    try:
        marking = default_lattice().parse(row.marking_level, row.marking_compartments or [])
    except MarkingError:
        marking = default_lattice().greatest()
    if not gate_decision(
        tenant_id,
        gate=gate,
        marking=marking,
        roles=roles,
        actor=actor,
        resource_type="ExportArtifact",
        resource_id=str(row.id),
        correlation_id=correlation_id,
    ):
        raise ExportDenied(
            "missing_clearance",
            "access denied: caller clearance does not dominate the artifact marking",
        )


def read_export_artifact(
    tenant_id: str,
    artifact_id: str,
    *,
    actor: str,
    roles: Iterable[str],
    correlation_id: str = "",
) -> ExportArtifact:
    """Read one exported file through the export gate (denial receipted)."""
    row = _get_artifact(tenant_id, artifact_id, (ExportArtifact.ArtifactKind.EXPORT,))
    _gate_artifact(
        tenant_id, row, gate="export", actor=actor, roles=roles, correlation_id=correlation_id
    )
    return row


def reimport_export(
    tenant_id: str,
    *,
    content: str,
    format: str = "json",
    actor: str,
    roles: Iterable[str],
    correlation_id: str = "",
) -> tuple[ExportArtifact, list[dict[str, Any]]]:
    """Read the stamp, verify the hash, re-apply current policies, register derived."""
    role_list = list(roles)
    try:
        stamp, rows, columns = parse_content(content, format)
    except ExportError:
        raise
    except ValueError as exc:
        raise ExportRefused("stamp_invalid", f"policy stamp cannot be read: {exc}") from exc
    body = to_body(rows, columns, format)
    if sha256_hex(body) != stamp.get("content_hash"):
        raise ExportRefused(
            "stamp_hash_mismatch",
            "export stamp hash does not match the content — re-import refused",
        )
    if stamp.get("tenant_id") != tenant_id:
        receipt_id = deny_receipt(
            tenant_id,
            action="export.reimport_denied",
            actor=actor,
            resource_type="ExportArtifact",
            resource_id=str(stamp.get("source", {}).get("resource_id", "")),
            details={"code": "cross_tenant", "stamp_tenant_id": stamp.get("tenant_id")},
        )
        raise ExportDenied(
            "cross_tenant",
            "export stamp belongs to another tenant",
            receipt_id=receipt_id,
        )
    source = stamp.get("source") or {}
    table_name = str(source.get("table_name") or "")
    source_type = str(source.get("resource_type") or "table")
    source_id = str(source.get("resource_id") or table_name)
    source_marking = effective_marking(tenant_id, source_type, source_id)
    if not gate_decision(
        tenant_id,
        gate="export",
        marking=source_marking,
        roles=role_list,
        actor=actor,
        resource_type=source_type,
        resource_id=source_id,
        correlation_id=correlation_id,
    ):
        raise ExportDenied(
            "missing_clearance",
            "re-import denied: caller clearance does not dominate the current source marking",
        )
    applied = apply_export_policies(
        tenant_id,
        table_name=table_name,
        columns=columns,
        rows=rows,
        actor=actor,
        roles=role_list,
        correlation_id=correlation_id,
    )
    stamp_derived_raw = (stamp.get("markings") or {}).get("derived") or {}
    try:
        stamp_marking = default_lattice().parse_dict(dict(stamp_derived_raw))
    except MarkingError:
        stamp_marking = default_lattice().greatest()
    combined = join_derivation(
        tenant_id,
        inputs=[source_marking, stamp_marking],
        actor=actor,
        correlation_id=correlation_id,
    )
    artifact = ExportArtifact.objects.create(
        tenant_id=tenant_id,
        artifact_kind=ExportArtifact.ArtifactKind.REIMPORT,
        name=f"{table_name}.{format}",
        source_resource_type=source_type,
        source_resource_id=source_id,
        format=format,
        content=content,
        content_hash=str(stamp.get("content_hash", "")),
        row_count=len(applied.rows),
        marking_level=combined.level,
        marking_compartments=sorted(combined.compartments),
        policy_stamp=stamp,
        actor=actor,
    )
    ReceiptLedger.write(
        tenant_id,
        kind=Receipt.Kind.MUTATION,
        action="export.reimported",
        actor=actor,
        actor_lane=Receipt.Lane.USER,
        resource_type="ExportArtifact",
        resource_id=str(artifact.id),
        outcome=Receipt.Outcome.SUCCESS,
        after={
            "artifact_id": str(artifact.id),
            "row_count": len(applied.rows),
            "marking": combined.as_dict(),
        },
        details={
            "source_content_hash": stamp.get("content_hash"),
            "policies_applied": applied.policies_applied,
            "masked_cells": applied.masked_cells,
        },
        undo={"undoable": False},
    )
    return artifact, applied.rows


def register_derived_artifact(
    tenant_id: str,
    *,
    artifact_kind: str,
    name: str,
    source_resource_type: str,
    source_resource_id: str,
    content: str = "",
    actor: str,
    roles: Iterable[str],
    correlation_id: str = "",
) -> ExportArtifact:
    """Register a derived copy; it inherits the join of its source markings."""
    if artifact_kind not in DERIVED_KINDS:
        raise ExportRefused(
            "unknown_artifact_kind",
            f"derived artifact kind must be one of {list(DERIVED_KINDS)}",
        )
    role_list = list(roles)
    source_marking = effective_marking(tenant_id, source_resource_type, source_resource_id)
    if not gate_decision(
        tenant_id,
        gate="export",
        marking=source_marking,
        roles=role_list,
        actor=actor,
        resource_type=source_resource_type,
        resource_id=source_resource_id,
        correlation_id=correlation_id,
    ):
        raise ExportDenied(
            "missing_clearance",
            "derived artifact refused: caller clearance does not dominate the source marking",
        )
    derived = join_derivation(
        tenant_id,
        inputs=[source_marking],
        actor=actor,
        correlation_id=correlation_id,
    )
    digest = sha256_hex(content) if content else ""
    stamp = {
        "tenant_id": tenant_id,
        "actor": actor,
        "source": {
            "resource_type": source_resource_type,
            "resource_id": source_resource_id,
            "table_name": "",
        },
        "markings": {"source": source_marking.as_dict(), "derived": derived.as_dict()},
        "timestamp": now_iso(),
        "content_hash": digest,
    }
    artifact = ExportArtifact.objects.create(
        tenant_id=tenant_id,
        artifact_kind=artifact_kind,
        name=name,
        source_resource_type=source_resource_type,
        source_resource_id=source_resource_id,
        format="raw",
        content=content,
        content_hash=digest,
        row_count=0,
        marking_level=derived.level,
        marking_compartments=sorted(derived.compartments),
        policy_stamp=stamp,
        actor=actor,
    )
    ReceiptLedger.write(
        tenant_id,
        kind=Receipt.Kind.MUTATION,
        action="derived_artifact.registered",
        actor=actor,
        actor_lane=Receipt.Lane.USER,
        resource_type="ExportArtifact",
        resource_id=str(artifact.id),
        outcome=Receipt.Outcome.SUCCESS,
        after={
            "artifact_id": str(artifact.id),
            "artifact_kind": artifact_kind,
            "marking": derived.as_dict(),
        },
        details={"source": stamp["source"], "content_hash": digest},
        undo={"undoable": False},
    )
    return artifact


def read_derived_artifact(
    tenant_id: str,
    artifact_id: str,
    *,
    actor: str,
    roles: Iterable[str],
    correlation_id: str = "",
) -> ExportArtifact:
    """Read a derived copy through the shared gate (denial receipted)."""
    derived_kinds = (
        ExportArtifact.ArtifactKind.REIMPORT,
        *DERIVED_KINDS,
    )
    row = _get_artifact(tenant_id, artifact_id, derived_kinds)
    _gate_artifact(
        tenant_id, row, gate="rest", actor=actor, roles=roles, correlation_id=correlation_id
    )
    return row


def authorize_download(
    tenant_id: str,
    *,
    resource_type: str,
    resource_id: str,
    actor: str,
    roles: Iterable[str],
    correlation_id: str = "",
) -> None:
    """Gate any file download through the export decision and receipt it."""
    marking = effective_marking(tenant_id, resource_type, resource_id)
    if not gate_decision(
        tenant_id,
        gate="export",
        marking=marking,
        roles=roles,
        actor=actor,
        resource_type=resource_type,
        resource_id=resource_id,
        correlation_id=correlation_id,
    ):
        raise ExportDenied(
            "missing_clearance",
            "download denied: caller clearance does not dominate the artifact marking",
        )
    ReceiptLedger.write(
        tenant_id,
        kind=Receipt.Kind.MUTATION,
        action="export.downloaded",
        actor=actor,
        actor_lane=Receipt.Lane.USER,
        resource_type=resource_type,
        resource_id=resource_id,
        outcome=Receipt.Outcome.SUCCESS,
        details={"correlation_id": correlation_id},
        undo={"undoable": False},
    )


def serialize_artifact(row: ExportArtifact, *, include_content: bool = False) -> dict[str, Any]:
    """Wire shape of one export or derived artifact."""
    body: dict[str, Any] = {
        "id": str(row.id),
        "artifact_kind": row.artifact_kind,
        "name": row.name,
        "source_resource_type": row.source_resource_type,
        "source_resource_id": row.source_resource_id,
        "format": row.format,
        "row_count": row.row_count,
        "marking": {
            "level": row.marking_level,
            "compartments": list(row.marking_compartments or []),
        },
        "policy_stamp": row.policy_stamp,
        "content_hash": row.content_hash,
        "created_at": row.created_at.isoformat(),
    }
    if include_content:
        body["content"] = row.content
    return body
