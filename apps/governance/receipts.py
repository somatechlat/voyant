"""Forward-only receipts ledger service — the PKG-G undo contract.

``ReceiptLedger`` is the single writer of the receipt book
(``apps.governance.models_receipts``):

* :func:`ReceiptLedger.write` appends one receipt. Both lanes write the
  identical shape into ONE forward-only ledger (VOY-UIUX-D-01).
* :func:`ReceiptLedger.undo` **is** PLAN-M1-02: undo writes an **inverse
  receipt** referencing its parent while the parent row stays byte-untouched.
  The ledger is never edited and never rolled back; there is **no undo tool in
  any gateway catalog and none may ever be added** (O-13) — undo exists only as
  this human-decided ledger verb.

Undo is gated fail-closed (G-15 · AC-15-007):

* human-only — the caller-declared lane must be ``user``; ``agent``/``system``
  never undo (agents may not "manually invert to fake an undo");
* the parent's policy trace must be re-resolvable and the policy store must be
  readable — "you may not invert an authorization you cannot verify"; a store
  outage disables undo and stays DENY;
* exactly once — at most one inverse receipt may exist per parent (DB
  constraint + service guard);
* the data-plane inverse runs through the ONE inverse executor
  (RFP-DM-011: ``ActionExecutor.undo`` for ``ontology.action_execution``
  receipts). Every refusal is explanatory (``UndoRefused.code``) and receipted
  — an undo that did not happen never leaves a silent trace.

Principal→lane binding (who is really human) belongs to the sessions plane
(screens 13/24); this service enforces the declared lane fail-closed and the
identity laws that are enforceable here.
"""

from __future__ import annotations

import logging
from typing import Any

from apps.governance.models_policy_decisions import PolicyDecision
from apps.governance.models_receipts import Receipt

logger = logging.getLogger("voyant.governance")

__all__ = [
    "ReceiptLedger",
    "UndoRefused",
]

#: Inverse executors registered for the undo contract (RFP-DM-011: the
#: single-action undo engine is the ONLY inverse executor). One entry per
#: receipt class that has a real data-plane inverse; anything unregistered is
#: refused fail-closed — never a receiptless silent revert.
ONTOLOGY_ACTION_EXECUTION = "ontology.action_execution"


class UndoRefused(Exception):
    """An undo the ledger refused — explanatory, fail-closed, receipted.

    ``code`` is the refusal class surfaced as a disabled state by the screen
    (``not_undoable`` / ``invalid_status`` / ``already_undone`` /
    ``policy_store_unavailable`` / ``unresolvable_trace`` / ``human_only`` /
    ``no_inverse_executor``).
    """

    def __init__(self, code: str, message: str, denial_receipt_id: str | None = None):
        self.code = code
        self.denial_receipt_id = denial_receipt_id
        super().__init__(message)


class ReceiptLedger:
    """Append-only receipt book. Every method is stateless and tenant-scoped."""

    # ── Write ───────────────────────────────────────────────────────────

    @staticmethod
    def write(
        tenant_id: str,
        *,
        action: str,
        actor: str,
        resource_type: str,
        resource_id: str,
        kind: str = Receipt.Kind.MUTATION,
        actor_lane: str = Receipt.Lane.USER,
        outcome: str = Receipt.Outcome.SUCCESS,
        before: Any = None,
        after: Any = None,
        policy_decision: PolicyDecision | None = None,
        lineage_impact: Any = None,
        undo: dict[str, Any] | None = None,
        request_id: str = "",
        details: dict[str, Any] | None = None,
        parent: Receipt | None = None,
    ) -> Receipt:
        """Append one receipt (before/after, policy trace, lineage, lane, undo handle).

        ``None`` artifacts stay ``None`` — a missing before/after, policy
        decision or lineage edge renders as "not recorded", never fabricated
        (AC-15-001). ``parent`` links an inverse (undo) receipt to the receipt
        it inverts — the link is written with the row, never back-filled.
        """
        return Receipt.objects.create(
            tenant_id=tenant_id,
            kind=kind,
            parent=parent,
            action=action,
            actor=actor,
            actor_lane=actor_lane,
            resource_type=resource_type,
            resource_id=resource_id,
            outcome=outcome,
            before=before,
            after=after,
            policy_trace=policy_decision.trace() if policy_decision else None,
            lineage_impact=lineage_impact,
            undo=undo or {},
            request_id=request_id,
            details=details or {},
        )

    # ── Read ───────────────────────────────────────────────────────────

    @staticmethod
    def query(tenant_id: str, **filters: Any) -> list[Receipt]:
        """Read receipts of the tenant — the ledger stays readable at all times."""
        return list(Receipt.objects.filter(tenant_id=tenant_id, **filters).order_by("created_at"))

    # ── Undo (PLAN-M1-02) ──────────────────────────────────────────────

    @staticmethod
    def undo(
        tenant_id: str,
        receipt_id: str,
        *,
        actor: str,
        reason: str = "",
        actor_lane: str = Receipt.Lane.USER,
        request_id: str = "",
    ) -> Receipt:
        """Undo one mutation receipt by writing its INVERSE receipt.

        The parent receipt is never edited or deleted. The data-plane inverse
        runs through the registered inverse executor before the inverse receipt
        is written; every refusal raises :class:`UndoRefused` and leaves a
        denial receipt (service DENY with denial receipt — AC-AG-003 class).
        """
        parent = Receipt.objects.get(id=receipt_id, tenant_id=tenant_id)

        def refuse(code: str, message: str) -> UndoRefused:
            denial = ReceiptLedger.write(
                tenant_id,
                kind=Receipt.Kind.DENIAL,
                action="ledger.undo_denied",
                actor=actor,
                actor_lane=actor_lane,
                resource_type="Receipt",
                resource_id=str(parent.id),
                outcome=Receipt.Outcome.DENIED,
                request_id=request_id,
                details={"code": code, "reason": reason, "message": message},
            )
            logger.warning(
                "Undo refused: receipt=%s code=%s actor=%s denial=%s",
                parent.id,
                code,
                actor,
                denial.id,
            )
            return UndoRefused(code, message, denial_receipt_id=str(denial.id))

        # G-15: undo authority is human-only — agents and `role = System` never.
        if actor_lane != Receipt.Lane.USER:
            raise refuse(
                "human_only",
                "undo is human-only (G-15): agents never undo receipts",
            )

        handle = parent.undo or {}
        if parent.kind != Receipt.Kind.MUTATION or not handle.get("undoable"):
            raise refuse(
                "not_undoable",
                f"receipt {parent.id} declares no undo handle — nothing to invert",
            )

        # AC-15-007: you may not invert an authorization you cannot verify.
        try:
            from apps.governance.enforcement_types import load_policy_bundle

            load_policy_bundle(tenant_id)
        except Exception as exc:  # PolicyStoreError and transport failures
            raise refuse(
                "policy_store_unavailable",
                f"policy store unavailable — undo disabled fail-closed ({exc})",
            ) from exc

        trace = parent.policy_trace or {}
        trace_id = trace.get("policy_decision_id")
        if (
            not trace_id
            or not PolicyDecision.objects.filter(id=trace_id, tenant_id=tenant_id).exists()
        ):
            raise refuse(
                "unresolvable_trace",
                f"policy trace of receipt {parent.id} is not re-resolvable — "
                "undo disabled fail-closed",
            )

        # Exactly-once: at most one inverse receipt per parent (DB constraint
        # `uniq_receipt_inverse_per_parent` is the backstop).
        if Receipt.objects.filter(parent=parent, kind=Receipt.Kind.INVERSE).exists():
            raise refuse("already_undone", f"receipt {parent.id} is already undone")

        executor_result = ReceiptLedger._run_inverse_executor(tenant_id, parent, handle, refuse)

        inverse = ReceiptLedger.write(
            tenant_id,
            kind=Receipt.Kind.INVERSE,
            action=handle.get("inverse_action") or f"undo.{parent.action}",
            actor=actor,
            actor_lane=actor_lane,
            resource_type=parent.resource_type,
            resource_id=parent.resource_id,
            outcome=Receipt.Outcome.SUCCESS,
            before=parent.after,
            after=parent.before,
            policy_decision=None,
            lineage_impact=parent.lineage_impact,
            undo={"undoable": False},
            request_id=request_id,
            parent=parent,
            details={
                "parent_receipt_id": str(parent.id),
                "parent_action": parent.action,
                "reason": reason,
                "executor": handle.get("executor", ""),
                "executor_result": executor_result,
            },
        )
        logger.info(
            "Undo written: parent=%s inverse=%s actor=%s",
            parent.id,
            inverse.id,
            actor,
        )
        return inverse

    @staticmethod
    def _run_inverse_executor(
        tenant_id: str,
        parent: Receipt,
        handle: dict[str, Any],
        refuse,
    ) -> dict[str, Any]:
        """Run the ONE inverse executor for the parent's subject (RFP-DM-011)."""
        executor = handle.get("executor", "")
        if executor != ONTOLOGY_ACTION_EXECUTION:
            raise refuse(
                "no_inverse_executor",
                f"no inverse executor registered for {executor!r} — undo refused "
                "fail-closed (never a silent revert)",
            )
        from apps.ontology.action_executor import ActionExecutor

        result = ActionExecutor().undo(tenant_id, str(handle.get("subject_id", "")))
        if not result.success:
            error = result.errors[0] if result.errors else {}
            code = error.get("code", "undo_failed")
            raise refuse(code, error.get("message", "the inverse executor refused the undo"))
        return {
            "action_id": result.action_id,
            "object_id": result.object_id,
            "reverted_fields": list(result.reverted_fields),
        }
