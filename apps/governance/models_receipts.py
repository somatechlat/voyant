"""Forward-only receipts ledger model — the mutation history of record.

A **receipt** is one immutable, forward-only record of one mutation: before /
after values, the policy decision that allowed it, its lineage impact, the lane
(human/agent) and an undo handle (RFP-NF-002 · RFP-DM-008).

Ledger laws enforced here (PLAN-M1-02 · RFP-DM-009/010 · ``15-receipts-ledger.md``):

* Receipt rows are immutable for **everyone** — no edit, no delete, no bulk
  rewrite. Destructive deletes of the subjects keep their receipts.
* The ledger is forward-only: undo is an **inverse receipt** referencing its
  parent (``parent`` FK), never a silent revert. Exactly one inverse receipt
  may ever exist per parent (DB constraint — the ``already_undone`` law at the
  receipt layer).
* There is **no undo tool in any gateway catalog and none may ever be added**
  (O-13). Undo is a human-decided ledger verb (``apps.governance.receipts``),
  never a tool.

``before`` / ``after`` / ``policy_trace`` / ``lineage_impact`` are nullable JSON:
``None`` renders as an explicit "not recorded" chip on screen 15 — a missing
artifact is never fabricated (AC-15-001).
"""

from __future__ import annotations

from django.db import models

from apps.core.models import RBACManager, TenantModel, UUIDModel

__all__ = [
    "Receipt",
    "ReceiptImmutableError",
]


class ReceiptImmutableError(RuntimeError):
    """Raised on any attempt to edit, delete or bulk-rewrite a receipt row.

    Receipts are immutable for everyone — ``role = System`` included
    (``15-receipts-ledger.md`` §8: "nobody — receipts are immutable").
    """


class ReceiptQuerySet(models.QuerySet):
    """QuerySet whose bulk mutators hard-fail — receipts are append-only."""

    def update(self, **kwargs):
        raise ReceiptImmutableError(
            "receipts are immutable: queryset update() is forbidden on the forward-only ledger"
        )

    def bulk_update(self, objs, fields, batch_size=None):
        raise ReceiptImmutableError(
            "receipts are immutable: bulk_update() is forbidden on the forward-only ledger"
        )

    def delete(self):
        raise ReceiptImmutableError(
            "receipts are immutable: delete() is forbidden on the forward-only "
            "ledger — destructive deletes of subjects keep receipts"
        )


class ReceiptManager(RBACManager):
    """RBAC-scoped manager bound to the immutable (append-only) queryset."""

    _queryset_class = ReceiptQuerySet


class Receipt(TenantModel, UUIDModel):
    """One immutable receipt in the forward-only ledger."""

    class Kind(models.TextChoices):
        MUTATION = "mutation", "Mutation"
        DENIAL = "denial", "Denial (refused service-side)"
        INVERSE = "inverse", "Inverse (undo of its parent)"

    class Lane(models.TextChoices):
        USER = "user", "Human user"
        AGENT = "agent", "Agent"
        SYSTEM = "system", "System"

    class Outcome(models.TextChoices):
        SUCCESS = "success", "Success"
        FAILURE = "failure", "Failure"
        DENIED = "denied", "Denied"

    kind = models.CharField(
        max_length=16,
        choices=Kind.choices,
        default=Kind.MUTATION,
        db_index=True,
        help_text="mutation | denial | inverse — an inverse receipt undoes its parent",
    )
    action = models.CharField(
        max_length=128,
        db_index=True,
        help_text="Receipted action (e.g. 'approval.approved', 'dsr.erasure_executed')",
    )
    actor = models.CharField(
        max_length=256,
        help_text="Principal that performed (or attempted) the action",
    )
    actor_lane = models.CharField(
        max_length=16,
        choices=Lane.choices,
        default=Lane.USER,
        help_text="Lane label of the actor: user (human) | agent | system",
    )
    resource_type = models.CharField(max_length=64, db_index=True)
    resource_id = models.CharField(max_length=256, db_index=True)
    outcome = models.CharField(
        max_length=16,
        choices=Outcome.choices,
        default=Outcome.SUCCESS,
        db_index=True,
    )
    before = models.JSONField(
        null=True,
        blank=True,
        default=None,
        help_text="State before the mutation — null renders as 'no before/after recorded'",
    )
    after = models.JSONField(
        null=True,
        blank=True,
        default=None,
        help_text="State after the mutation — null renders as 'no before/after recorded'",
    )
    policy_trace = models.JSONField(
        null=True,
        blank=True,
        default=None,
        help_text=(
            "Verbatim policy decision that gated the write: "
            '{"policy_decision_id", "verdict", "rules", "lane"} — null renders '
            'as "no policy decision recorded"'
        ),
    )
    lineage_impact = models.JSONField(
        null=True,
        blank=True,
        default=None,
        help_text=('Lineage edge/impact of the write — null renders as "no lineage edge recorded"'),
    )
    undo = models.JSONField(
        default=dict,
        blank=True,
        help_text=(
            "Undo handle: {undoable, inverse_action, executor, subject_id, "
            "undo_rules} — undo writes an inverse receipt referencing this one"
        ),
    )
    parent = models.ForeignKey(
        "self",
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="inverses",
        help_text="Parent receipt of an inverse (undo) receipt — never edited",
    )
    request_id = models.CharField(
        max_length=64,
        blank=True,
        default="",
        db_index=True,
        help_text="X-Request-ID of the originating call",
    )
    details = models.JSONField(default=dict, blank=True)

    objects = ReceiptManager()

    class Meta(TenantModel.Meta, UUIDModel.Meta):
        db_table = "governance_receipt"
        constraints = [
            models.UniqueConstraint(
                fields=["parent"],
                condition=models.Q(kind="inverse"),
                name="uniq_receipt_inverse_per_parent",
            ),
        ]
        indexes = [
            models.Index(
                fields=["tenant_id", "action", "-created_at"],
                name="idx_receipt_tenant_action",
            ),
            models.Index(
                fields=["tenant_id", "resource_type", "resource_id"],
                name="idx_receipt_tenant_resource",
            ),
            models.Index(
                fields=["tenant_id", "actor", "-created_at"],
                name="idx_receipt_tenant_actor",
            ),
        ]

    def __str__(self) -> str:
        return f"Receipt({self.action} {self.resource_type}:{self.resource_id})"

    def save(self, *args, **kwargs):
        if not self._state.adding:
            raise ReceiptImmutableError(
                f"receipt {self.id} is immutable: rows are append-only "
                "(forward-only ledger) — write an inverse receipt to undo"
            )
        return super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ReceiptImmutableError(
            f"receipt {self.id} is immutable: delete() is forbidden "
            "(destructive deletes of subjects keep receipts)"
        )

    @property
    def is_undoable(self) -> bool:
        """True when the receipt declares a live undo handle."""
        return bool(self.undo and self.undo.get("undoable"))
