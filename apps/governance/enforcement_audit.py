"""Structured audit records and sinks for the AEGIS enforcement gate.

Split out of ``apps.governance.enforcement`` to keep the decision gate focused;
the gate re-exports these names so callers keep importing from
``apps.governance.enforcement``.

Every policy decision produces one :class:`AuditRecord` (pure data — the record
is part of the decision and therefore testable without any I/O) and emits it
through an :class:`AuditSink`:

* :class:`LoggingAuditSink` — machine-parseable ``voyant.audit`` log line
  (default; cannot fail);
* :class:`DjangoAuditSink` — immutable ``AuditLog`` row; write failures
  propagate, because an audit trail that silently loses entries is a compliance
  failure and must fail closed.

GOV audit-trail parity (v4.1 deep-dive Part C, C10).
"""

from __future__ import annotations

import json
import logging
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any, Protocol

__all__ = [
    "AuditRecord",
    "AuditSink",
    "DjangoAuditSink",
    "LoggingAuditSink",
]

audit_logger = logging.getLogger("voyant.audit")


@dataclass(frozen=True)
class AuditRecord:
    """Structured audit record for one policy decision.

    ``decision`` is the gate's ``Effect`` value; ``outcome`` is the persistence
    outcome vocabulary (``success`` / ``failure`` / ``denied``).  Raw row data is
    deliberately never recorded — only the fact that row context was present.
    """

    timestamp: str
    tenant_id: str
    actor: str
    action: str
    resource_type: str
    resource_id: str
    decision: str
    outcome: str
    required_permission: str
    permission_granted: bool
    reasons: tuple[str, ...] = ()
    policy_refs: tuple[str, ...] = ()
    column_directives: tuple[Mapping[str, Any], ...] = ()
    column_context: str | None = None
    row_context: bool = False

    @classmethod
    def create(
        cls,
        *,
        actor: str,
        tenant_id: str,
        action: str,
        resource_type: str,
        resource_id: str,
        decision: str,
        outcome: str,
        required_permission: str = "",
        permission_granted: bool = False,
        reasons: Sequence[str] = (),
        policy_refs: Sequence[str] = (),
        column_directives: Sequence[Mapping[str, Any]] = (),
        column_context: str | None = None,
        row_context: bool = False,
        timestamp: datetime | None = None,
    ) -> AuditRecord:
        ts = timestamp or datetime.now(UTC)
        return cls(
            timestamp=ts.isoformat(),
            tenant_id=tenant_id,
            actor=actor,
            action=action,
            resource_type=resource_type,
            resource_id=resource_id,
            decision=decision,
            outcome=outcome,
            required_permission=required_permission,
            permission_granted=permission_granted,
            reasons=tuple(reasons),
            policy_refs=tuple(policy_refs),
            column_directives=tuple(column_directives),
            column_context=column_context,
            row_context=row_context,
        )

    def to_dict(self) -> dict[str, object]:
        return {
            "timestamp": self.timestamp,
            "tenant_id": self.tenant_id,
            "actor": self.actor,
            "action": self.action,
            "resource_type": self.resource_type,
            "resource_id": self.resource_id,
            "decision": self.decision,
            "outcome": self.outcome,
            "required_permission": self.required_permission,
            "permission_granted": self.permission_granted,
            "reasons": list(self.reasons),
            "policy_refs": list(self.policy_refs),
            "column_directives": [dict(d) for d in self.column_directives],
            "column_context": self.column_context,
            "row_context": self.row_context,
        }


class AuditSink(Protocol):
    """Destination for structured audit records."""

    def emit(self, record: AuditRecord) -> None: ...


class LoggingAuditSink:
    """Emits machine-parseable audit records to the ``voyant.audit`` logger."""

    def emit(self, record: AuditRecord) -> None:
        audit_logger.info("access_decision %s", json.dumps(record.to_dict(), sort_keys=True))


class DjangoAuditSink:
    """Persists audit records to the immutable ``AuditLog`` table.

    Write failures propagate — callers fail closed rather than lose audit
    entries silently.
    """

    def emit(self, record: AuditRecord) -> None:
        from apps.core.models import AuditLog

        AuditLog.objects.create(
            actor=record.actor,
            action="access.decision",
            resource_type=record.resource_type,
            resource_id=record.resource_id or "unknown",
            outcome=record.outcome,
            details=record.to_dict(),
            tenant_id=record.tenant_id,
        )
        LoggingAuditSink().emit(record)
