"""Unified policy-decision gate (AEGIS) — the single enforcement point.

Given a ``(viewer, resource, action, row/column context)`` tuple, the gate
consults every AEGIS policy layer and returns one of **ALLOW / MASK / DENY**:

1. **RBAC** — the viewer must hold the required permission (``*`` is the
   administrative wildcard, mirroring ``apps.core.security.auth.User``).
2. **ABAC** — ``apps.governance.abac`` subject/resource/environment attribute
   policies (deny-overrides within the layer).
3. **Cell security** — ``apps.governance.cell_security`` table×column×row
   policies with ``$viewer.*`` row conditions.
4. **Classifications (CBAC)** — ``DataClassification`` levels require an
   explicit viewer clearance; ``requires_masking`` yields MASK directives.

Combining algorithm — **deny-overrides** across layers: any request-level DENY
(RBAC / ABAC / classification clearance / cell security for a specifically
requested column) → **DENY**; otherwise any MASK contribution → **MASK**;
otherwise any explicit grant → **ALLOW**; otherwise → **DENY**
(``missing policy = DENY``: no policy grant, no access).

MASK decisions carry per-column :class:`ColumnDirective` objects (redaction spec
in ``apps.governance.masking``).  When a *column sweep* (no single ``column`` in
the request) hits a cell-security DENY, the directive marks the cell as
suppressed (value → NULL) while the row stays visible — exactly the semantics of
``CellSecurityEngine.apply_cell_masks``.  When the request targets that specific
column, a cell DENY denies the request outright.

Every decision carries a structured ``AuditRecord`` (see
``apps.governance.enforcement_audit``, re-exported here) and emits it through a
pluggable ``AuditSink`` (structured ``voyant.audit`` log by default).

Fail-closed contract: no policy grant → DENY; policy-store failure →
:class:`PolicyStoreError` (raised, never swallowed); unknown classification
level / unknown mask type → DENY / ``ValueError``; audit sink failures propagate
— an unrecorded decision is not a decision; cell policies whose row conditions
cannot be verified apply their protective effect (see
``apps.governance.enforcement_decision``).

The decision logic (:func:`decide_access` and the per-layer helpers in
``enforcement_decision``) is pure: policy objects are duck-typed and never
fetched there.  Loading lives in :func:`load_policy_bundle` (``enforcement_types``),
and the engines' canonical condition matchers are reused so the gate cannot
drift from them.

GOV-F-003/004/006/007/011/012 — closes the "cell-security + ABAC are enforced on
no data path" gap (v4.1 deep-dive Part C, C4/C6).
"""

from __future__ import annotations

import logging
from collections.abc import Mapping, Sequence
from typing import Any

from apps.governance.enforcement_audit import (  # noqa: F401  (re-exported API)
    AuditRecord,
    AuditSink,
    DjangoAuditSink,
    LoggingAuditSink,
)
from apps.governance.enforcement_decision import (  # noqa: F401  (re-exported API)
    cell_evaluation,
    decide_access,
)
from apps.governance.enforcement_types import (  # noqa: F401  (re-exported API)
    CLASSIFICATION_RANKS,
    AccessAction,
    AccessDecision,
    AccessDeniedError,
    AccessRequest,
    CellEvaluation,
    ColumnDirective,
    Effect,
    PolicyBundle,
    PolicyStoreError,
    ResourceRef,
    Viewer,
    load_policy_bundle,
)

__all__ = [
    "AccessAction",
    "AccessDecision",
    "AccessDeniedError",
    "AccessRequest",
    "AuditRecord",
    "AuditSink",
    "CellEvaluation",
    "ColumnDirective",
    "DjangoAuditSink",
    "Effect",
    "EnforcementGate",
    "LoggingAuditSink",
    "PolicyBundle",
    "PolicyStoreError",
    "ResourceRef",
    "Viewer",
    "cell_evaluation",
    "decide_access",
    "load_policy_bundle",
]

logger = logging.getLogger("voyant.governance")


class EnforcementGate:
    """The single enforcement point other subsystems call.

    The policy bundle is loaded once per gate instance — construct one gate per
    request/query so decisions always see current policies (or inject a
    :class:`PolicyBundle` for pure evaluation)::

        gate = EnforcementGate(tenant_id="acme", audit_sink=DjangoAuditSink())
        decision = gate.check(AccessRequest(viewer, ResourceRef("table", "orders")))
    """

    def __init__(
        self,
        *,
        tenant_id: str,
        bundle: PolicyBundle | None = None,
        audit_sink: AuditSink | None = None,
    ) -> None:
        self._tenant_id = tenant_id
        self._bundle = bundle
        self._audit_sink: AuditSink = audit_sink if audit_sink is not None else LoggingAuditSink()

    def decide(self, request: AccessRequest) -> AccessDecision:
        """Evaluate *request* and emit its audit record."""
        decision = decide_access(request, self._bundle_or_load(), tenant_id=self._tenant_id)
        if decision.audit is not None:
            self.emit(decision.audit)
        return decision

    def check(self, request: AccessRequest) -> AccessDecision:
        """Like :meth:`decide` but raises :class:`AccessDeniedError` on DENY."""
        decision = self.decide(request)
        if decision.effect is Effect.DENY:
            raise AccessDeniedError(decision)
        return decision

    def resolve_cell(
        self,
        viewer: Viewer,
        table: str,
        column: str,
        row: Mapping[str, Any] | None,
    ) -> CellEvaluation:
        """Row-aware cell-security lookup used while rendering result sets.

        Rendering enforces decisions already audited at query level; per-cell
        lookups are not re-audited individually."""
        return cell_evaluation(self._bundle_or_load().cell_policies, viewer, table, column, row)

    def cell_columns_for(self, tables: Sequence[str]) -> frozenset[str]:
        """Column names covered by cell policies for *tables* (for render sweeps)."""
        wanted = set(tables)
        return frozenset(
            policy.column_name
            for policy in self._bundle_or_load().cell_policies
            if policy.table_name in wanted
        )

    def emit(self, record: AuditRecord) -> None:
        """Emit an audit record through the configured sink."""
        self._audit_sink.emit(record)

    def _bundle_or_load(self) -> PolicyBundle:
        if self._bundle is None:
            self._bundle = load_policy_bundle(self._tenant_id)
        return self._bundle
