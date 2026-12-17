"""Stored policy decisions with a re-resolvable trace (RFP-DM-016).

Every AEGIS policy decision taken through
``apps.governance.policy_decisions.PolicyDecisionService`` is **stored** here
with its verdict, the rule refs that produced it and the lane it was taken for
— the trace of record that screen 09/14 render and auditors re-resolve.

Fail-closed law (RFP-NF-001 · PLAN-M1-03): a policy-store outage is stored as
an explicit **DENY** decision (``store_available=False``) — it never masquerades
as "no policies" and never raises past the caller.
"""

from __future__ import annotations

from django.db import models

from apps.core.models import TenantModel, UUIDModel

__all__ = ["PolicyDecision"]


class PolicyDecision(TenantModel, UUIDModel):
    """One stored policy decision with its re-resolvable trace."""

    class Verdict(models.TextChoices):
        ALLOW = "allow", "Allow"
        MASK = "mask", "Mask"
        DENY = "deny", "Deny"

    subject = models.CharField(
        max_length=256,
        db_index=True,
        help_text="Subject (user/agent/service) the decision was taken for",
    )
    lane = models.CharField(
        max_length=16,
        default="user",
        db_index=True,
        help_text="Lane the decision was taken for: user (human) | agent | system",
    )
    action = models.CharField(max_length=32, db_index=True)
    resource_type = models.CharField(max_length=64, db_index=True)
    resource_id = models.CharField(max_length=256, db_index=True)
    verdict = models.CharField(
        max_length=8,
        choices=Verdict.choices,
        db_index=True,
        help_text="allow | mask | deny — an unreadable policy store stores DENY",
    )
    rules = models.JSONField(
        default=list,
        blank=True,
        help_text="Ordered rule/policy refs that produced the verdict (re-resolvable trace)",
    )
    reasons = models.JSONField(default=list, blank=True)
    required_permission = models.CharField(max_length=128, blank=True, default="")
    permission_granted = models.BooleanField(default=False)
    store_available = models.BooleanField(
        default=True,
        help_text="False when the policy store could not be read — decision is fail-closed DENY",
    )

    class Meta(TenantModel.Meta, UUIDModel.Meta):
        db_table = "governance_policy_decision"
        indexes = [
            models.Index(
                fields=["tenant_id", "subject", "-created_at"],
                name="idx_poldec_tenant_subject",
            ),
            models.Index(
                fields=["tenant_id", "resource_type", "resource_id"],
                name="idx_poldec_tenant_resource",
            ),
        ]

    def __str__(self) -> str:
        return (
            f"PolicyDecision({self.verdict} {self.action} {self.resource_type}:{self.resource_id})"
        )

    @property
    def allowed(self) -> bool:
        """Only an explicit ALLOW grants — MASK/DENY/unknown are fail-closed."""
        return self.verdict == self.Verdict.ALLOW

    def trace(self) -> dict:
        """The re-resolvable trace attached to the receipts it gated."""
        return {
            "policy_decision_id": str(self.id),
            "verdict": self.verdict,
            "rules": list(self.rules),
            "lane": self.lane,
        }
