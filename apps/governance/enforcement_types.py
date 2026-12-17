"""Value objects for the AEGIS enforcement gate.

Types only — no decision logic (that lives in ``enforcement_decision``) and no
I/O beyond :func:`load_policy_bundle`, which is the single place policies are
fetched so decision logic stays pure and testable.  Everything is re-exported
from ``apps.governance.enforcement``; import from there.

GOV-F-011/012
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any

from apps.governance.enforcement_audit import AuditRecord
from apps.governance.masking import MaskSpec

__all__ = [
    "CLASSIFICATION_RANKS",
    "AccessAction",
    "AccessDecision",
    "AccessDeniedError",
    "AccessRequest",
    "CellEvaluation",
    "ColumnDirective",
    "Effect",
    "PolicyBundle",
    "PolicyStoreError",
    "ResourceRef",
    "Viewer",
    "load_policy_bundle",
]

_NO_GRANT_REASON = "no applicable policy grant (default deny)"

#: Classification levels ordered from least to most restricted (CBAC lattice).
CLASSIFICATION_RANKS: Mapping[str, int] = {
    "public": 0,
    "internal": 1,
    "confidential": 2,
    "restricted": 3,
}


class AccessAction(StrEnum):
    """The action being attempted on a resource."""

    READ = "read"
    WRITE = "write"
    DELETE = "delete"
    EXPORT = "export"
    EXECUTE = "execute"


class Effect(StrEnum):
    """Policy effect — also the gate's final decision value."""

    ALLOW = "allow"
    MASK = "mask"
    DENY = "deny"


class PolicyStoreError(RuntimeError):
    """Raised when the governance policy store cannot be read (fail-closed)."""


# ---------------------------------------------------------------------------
# Request / identity value objects
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class Viewer:
    """The subject of an access request.

    ``permissions`` follow the ``apps.core.security.auth`` vocabulary (e.g.
    ``"read:table:orders"``, ``"execute:sql"``, wildcard ``"*"``); ``clearances``
    hold granted CBAC classification levels.
    """

    user_id: str
    roles: tuple[str, ...] = ()
    permissions: tuple[str, ...] = ()
    clearances: tuple[str, ...] = ()
    attributes: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not self.user_id:
            raise ValueError("Viewer identity is required: an empty user_id cannot be audited.")

    def has_permission(self, permission: str) -> bool:
        """True if the viewer holds *permission* (or the ``*`` wildcard)."""
        return "*" in self.permissions or permission in self.permissions

    def subject_attributes(self) -> dict[str, Any]:
        """Attribute dict for ABAC subject matching and ``$viewer.*`` resolution."""
        attrs = dict(self.attributes)
        attrs["id"] = self.user_id
        attrs["roles"] = list(self.roles)
        attrs["clearances"] = list(self.clearances)
        return attrs


@dataclass(frozen=True)
class ResourceRef:
    """The object of an access request (e.g. a table, dataset or object type)."""

    resource_type: str = "table"
    resource_id: str = ""
    attributes: Mapping[str, Any] = field(default_factory=dict)

    def as_attributes(self) -> dict[str, Any]:
        """Attribute dict for ABAC resource matching."""
        attrs = dict(self.attributes)
        attrs["type"] = self.resource_type
        attrs["id"] = self.resource_id
        return attrs


@dataclass(frozen=True)
class AccessRequest:
    """A fully-described access attempt.

    ``columns`` lists the columns of interest (e.g. the projected result
    columns); ``column``/``row`` narrow the request to one cell so cell
    security can return a request-level DENY.
    """

    viewer: Viewer
    resource: ResourceRef
    action: AccessAction = AccessAction.READ
    required_permission: str | None = None
    columns: tuple[str, ...] = ()
    column: str | None = None
    row: Mapping[str, Any] | None = None
    environment: Mapping[str, Any] = field(default_factory=dict)

    @property
    def permission(self) -> str:
        """The permission this request requires (explicit or derived)."""
        if self.required_permission is not None:
            if not self.required_permission.strip():
                raise ValueError("required_permission must be non-empty when provided.")
            return self.required_permission
        res = self.resource
        return f"{self.action.value}:{res.resource_type}:{res.resource_id}"


# ---------------------------------------------------------------------------
# Decision value objects
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class ColumnDirective:
    """Per-column handling attached to a MASK decision."""

    column: str
    effect: Effect
    mask: MaskSpec = field(default_factory=MaskSpec)
    reason: str = ""
    policy_ref: str = ""

    def as_dict(self) -> dict[str, Any]:
        return {
            "column": self.column,
            "effect": self.effect.value,
            "mask_type": self.mask.mask_type,
            "reason": self.reason,
            "policy_ref": self.policy_ref,
        }


@dataclass(frozen=True)
class CellEvaluation:
    """Row-aware cell-security outcome for one cell.

    ``effect`` is ``None`` when no cell policy applies to the cell.
    """

    effect: Effect | None
    mask: MaskSpec = field(default_factory=MaskSpec)
    policy_ref: str = ""
    reason: str = ""


@dataclass(frozen=True)
class AccessDecision:
    """The gate's verdict for one access request."""

    effect: Effect
    reasons: tuple[str, ...] = ()
    policy_refs: tuple[str, ...] = ()
    column_directives: tuple[ColumnDirective, ...] = ()
    mask_all_columns: bool = False
    audit: AuditRecord | None = None

    @property
    def allowed(self) -> bool:
        return self.effect is not Effect.DENY

    def directive_for(self, column: str) -> ColumnDirective | None:
        for directive in self.column_directives:
            if directive.column == column:
                return directive
        return None


class AccessDeniedError(PermissionError):
    """Raised by ``EnforcementGate.check`` for a DENY decision."""

    def __init__(self, decision: AccessDecision) -> None:
        self.decision = decision
        detail = "; ".join(decision.reasons) or _NO_GRANT_REASON
        super().__init__(f"access denied ({decision.effect.value}): {detail}")


# ---------------------------------------------------------------------------
# Policy bundle (loaded out-of-band; decision logic stays pure)
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class PolicyBundle:
    """Policy objects consulted by the gate (``cell_policies`` in priority
    ascending order — first match wins).  Loaded out-of-band so decision logic
    stays pure.
    """

    abac_policies: Sequence[Any] = ()
    cell_policies: Sequence[Any] = ()
    classifications: Sequence[Any] = ()


def load_policy_bundle(tenant_id: str) -> PolicyBundle:
    """Load the tenant's active policies from the governance store.

    Raises :class:`PolicyStoreError` if the store cannot be read — a policy
    store that cannot be read must never masquerade as "no policies", which
    would silently allow access.

    The reads run inside a savepoint: a failing store query must roll back
    only itself, never poison the caller's transaction. The denial it causes
    is AUDITED, and that audit write has to succeed while the policy store is
    down.
    """
    try:
        from django.db import transaction

        from apps.governance.abac import ABACPolicy
        from apps.governance.cell_security import CellSecurityPolicy
        from apps.governance.models import DataClassification

        with transaction.atomic():
            abac = tuple(
                ABACPolicy.objects.filter(
                    tenant_id=tenant_id, status=ABACPolicy.STATUS_ACTIVE
                ).order_by("priority")
            )
            cell = tuple(
                CellSecurityPolicy.objects.filter(
                    tenant_id=tenant_id, status=CellSecurityPolicy.STATUS_ACTIVE
                ).order_by("priority", "-created_at")
            )
            classifications = tuple(DataClassification.objects.filter(tenant_id=tenant_id))
    except Exception as exc:
        raise PolicyStoreError(
            f"governance policy store unavailable for tenant {tenant_id!r}"
        ) from exc
    return PolicyBundle(abac_policies=abac, cell_policies=cell, classifications=classifications)
