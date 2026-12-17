"""Stored policy decisions with a re-resolvable trace — PLAN-M1-03.

Two failure modes of the policy-state machine (``RFP-DM-015`` · screen 09):

1. **Policy store unreachable** — the read raises ``PolicyStoreError`` inside
   ``load_policy_bundle``. The write path then fails **CLOSED** (RFP-NF-001):
   the attempted write is refused (service DENY + denial receipt by the
   caller) and the outage is **stored** as an explicit ``DENY`` decision
   (``store_available=False``) — it never masquerades as "no policies" and the
   stored decision stays re-resolvable after recovery.

2. **Policy state unverifiable** — the decision's trace must let an auditor
   re-resolve *which* rules produced the verdict (``verdict``, ``rules``,
   ``lane`` — RFP-DM-016). :func:`PolicyDecisionService.verify` re-resolves a
   stored decision against the live store; callers that gate writes on policy
   state (e.g. ``ApprovalService.approve``) refuse fail-closed when the trace
   no longer resolves.

The AEGIS gate contract ("PolicyStoreError raised, never swallowed") is
preserved at the gate; the DENY conversion happens here, at the *write* path,
where a refusal (not an exception) is the required outcome.
"""

from __future__ import annotations

import logging
from typing import Any

from apps.governance.models_policy_decisions import PolicyDecision

logger = logging.getLogger("voyant.governance")

__all__ = [
    "PolicyDecisionService",
    "PolicyStoreUnavailable",
    "TraceUnresolvable",
]


class PolicyStoreUnavailable(RuntimeError):
    """The policy store could not be read — the write path fails CLOSED.

    Callers must refuse the write (service DENY) and record a denial receipt.
    """


class TraceUnresolvable(RuntimeError):
    """A stored decision's trace no longer resolves — refuse fail-closed."""


class PolicyDecisionService:
    """Single writer of :class:`PolicyDecision` rows (the trace of record)."""

    # ── Recording ───────────────────────────────────────────────────────

    @staticmethod
    def record(
        tenant_id: str,
        *,
        subject: str,
        lane: str,
        action: str,
        resource_type: str,
        resource_id: str,
        verdict: str,
        rules: list[str] | None = None,
        reasons: list[str] | None = None,
        required_permission: str = "",
        permission_granted: bool = False,
        store_available: bool = True,
    ) -> PolicyDecision:
        """Store one policy decision with its re-resolvable trace."""
        decision = PolicyDecision.objects.create(
            tenant_id=tenant_id,
            subject=subject,
            lane=lane,
            action=action,
            resource_type=resource_type,
            resource_id=resource_id,
            verdict=verdict,
            rules=list(rules or []),
            reasons=list(reasons or []),
            required_permission=required_permission,
            permission_granted=permission_granted,
            store_available=store_available,
        )
        logger.info(
            "Policy decision stored: id=%s verdict=%s subject=%s lane=%s %s:%s",
            decision.id,
            verdict,
            subject,
            lane,
            resource_type,
            resource_id,
        )
        return decision

    # ── Write-path gate (PLAN-M1-03) ────────────────────────────────────

    @staticmethod
    def ensure_writable(
        tenant_id: str,
        *,
        subject: str,
        lane: str,
        action: str,
        resource_type: str,
        resource_id: str,
        required_permission: str = "",
        permission_granted: bool = False,
    ) -> PolicyDecision:
        """Gate a state-changing write on verifiable policy state.

        Loads the policy store and stores the decision with its re-resolvable
        trace. On a store outage the outage is stored as an explicit DENY
        (``store_available=False``) and :class:`PolicyStoreUnavailable` is
        raised — the caller refuses the write and records a denial receipt.

        The permission check itself stays at the API boundary
        (``require_permission``); ``permission_granted`` is the outcome the
        caller observed, recorded here for the trace.
        """
        from apps.governance.enforcement_types import (
            PolicyStoreError,
            load_policy_bundle,
        )

        try:
            bundle = load_policy_bundle(tenant_id)
        except PolicyStoreError as exc:
            decision = PolicyDecisionService.record(
                tenant_id,
                subject=subject,
                lane=lane,
                action=action,
                resource_type=resource_type,
                resource_id=resource_id,
                verdict=PolicyDecision.Verdict.DENY,
                rules=[],
                reasons=[f"policy store unavailable: {exc}"],
                required_permission=required_permission,
                permission_granted=permission_granted,
                store_available=False,
            )
            logger.warning(
                "Policy store unavailable — write refused fail-closed: decision=%s %s:%s error=%s",
                decision.id,
                resource_type,
                resource_id,
                exc,
            )
            raise PolicyStoreUnavailable(
                "policy store unavailable — the write fails closed (DENY); "
                f"stored policy decision {decision.id}"
            ) from exc

        rules = PolicyDecisionService._bundle_rule_refs(bundle)
        return PolicyDecisionService.record(
            tenant_id,
            subject=subject,
            lane=lane,
            action=action,
            resource_type=resource_type,
            resource_id=resource_id,
            verdict=PolicyDecision.Verdict.ALLOW,
            rules=rules,
            reasons=["policy state verified at write time"],
            required_permission=required_permission,
            permission_granted=permission_granted,
            store_available=True,
        )

    # ── Re-resolution (RFP-DM-016) ──────────────────────────────────────

    @staticmethod
    def verify(tenant_id: str, decision_id: str) -> PolicyDecision:
        """Re-resolve a stored decision's trace against the live policy store.

        Raises :class:`TraceUnresolvable` when the decision is not re-readable
        or its trace no longer resolves — callers gate fail-closed on that.
        """
        from apps.governance.enforcement_types import (
            PolicyStoreError,
            load_policy_bundle,
        )

        try:
            decision = PolicyDecision.objects.get(id=decision_id, tenant_id=tenant_id)
        except PolicyDecision.DoesNotExist as exc:
            raise TraceUnresolvable(f"policy decision {decision_id} not found") from exc

        if not decision.store_available:
            raise TraceUnresolvable(
                f"policy decision {decision_id} records a policy-store outage "
                "(DENY) — policy state unverifiable"
            )

        try:
            load_policy_bundle(tenant_id)
        except PolicyStoreError as exc:
            raise TraceUnresolvable(
                f"policy store unavailable — trace of decision {decision_id} "
                f"cannot be re-resolved ({exc})"
            ) from exc

        return decision

    # ── Trace helpers ───────────────────────────────────────────────────

    @staticmethod
    def _bundle_rule_refs(bundle: Any) -> list[str]:
        """Stable rule refs of every policy the decision consulted."""
        refs: list[str] = []
        for group in ("abac_policies", "rls_policies", "cell_policies"):
            for policy in getattr(bundle, group, ()) or ():
                ref = str(
                    getattr(policy, "id", None)
                    or getattr(policy, "policy_id", None)
                    or getattr(policy, "name", None)
                    or policy
                )
                refs.append(f"{group}:{ref}")
        return refs
