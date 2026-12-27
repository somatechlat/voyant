"""Shared pieces of the export access-control path (Phase 1.6 · VOY-F-086).

Exceptions, constants, the denial-receipt helper and the applied-policy value
object live here; the codec (file stamping), the policy application and the
service operations are split into sibling modules to keep every file small.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

from apps.governance.models_receipts import Receipt
from apps.governance.receipts import ReceiptLedger

__all__ = [
    "DERIVED_KINDS",
    "EXPORT_FORMATS",
    "AppliedPolicies",
    "ExportDenied",
    "ExportError",
    "ExportNotFound",
    "ExportRefused",
    "deny_receipt",
    "now_iso",
    "sha256_hex",
]

EXPORT_FORMATS = ("json", "csv", "jsonl")
DERIVED_KINDS = ("cache", "embedding", "report")


class ExportError(ValueError):
    """Base class for export-path refusals."""


class ExportRefused(ExportError):
    """The request is malformed or cannot be enforced — refused fail-closed."""

    def __init__(self, code: str, message: str):
        self.code = code
        super().__init__(message)


class ExportDenied(ExportError):
    """The caller has no clearance for the source marking (denial receipted)."""

    def __init__(self, code: str, message: str, receipt_id: str = ""):
        self.code = code
        self.receipt_id = receipt_id
        super().__init__(message)


class ExportNotFound(ExportError):
    """The export or derived artifact does not exist in this tenant."""

    def __init__(self, code: str, message: str):
        self.code = code
        super().__init__(message)


@dataclass(frozen=True)
class AppliedPolicies:
    """Rows after row filters, column masks and column-marking redaction."""

    rows: list[dict[str, Any]]
    columns: list[str]
    policies_applied: list[dict[str, Any]]
    masked_cells: int


def deny_receipt(
    tenant_id: str,
    *,
    action: str,
    actor: str,
    resource_type: str,
    resource_id: str,
    details: dict[str, Any],
) -> str:
    """Append a denial receipt and return its id."""
    receipt = ReceiptLedger.write(
        tenant_id,
        kind=Receipt.Kind.DENIAL,
        action=action,
        actor=actor or "unknown",
        actor_lane=Receipt.Lane.USER,
        resource_type=resource_type,
        resource_id=resource_id,
        outcome=Receipt.Outcome.DENIED,
        details=details,
        undo={"undoable": False},
    )
    return str(receipt.id)


def now_iso() -> str:
    return datetime.now(UTC).isoformat()


def sha256_hex(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()
