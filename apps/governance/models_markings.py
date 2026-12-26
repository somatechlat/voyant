"""Marking models (ADR-006 · Phase 1.3).

* ``MarkingAttachment`` — one marking attached to a resource (dataset, table,
  column, object type, object instance, property, action type, agent session).
* ``DeclassificationRule`` — the ONLY way a marking is lowered:
  ``{from, to, roles, audit: required, reason_required: true}``.
* ``DeclassificationAudit`` — append-only audit row for every granted or
  denied declassification attempt (actor, roles, reason, before/after marking,
  lineage correlation id).
"""

from __future__ import annotations

from django.db import models

from apps.core.models import TenantModel, UUIDModel


class MarkingAttachment(TenantModel, UUIDModel):
    """One marking attached to one resource (tenant-scoped)."""

    class ResourceType(models.TextChoices):
        DATASET = "dataset", "Dataset"
        TABLE = "table", "Table"
        COLUMN = "column", "Column"
        OBJECT_TYPE = "object_type", "Object type"
        OBJECT_INSTANCE = "object_instance", "Object instance"
        PROPERTY = "property", "Property"
        ACTION_TYPE = "action_type", "Action type"
        AGENT_SESSION = "agent_session", "Agent session"

    resource_type = models.CharField(max_length=32, choices=ResourceType.choices)
    resource_id = models.CharField(max_length=512)
    level = models.CharField(max_length=64)
    compartments = models.JSONField(default=list, blank=True)
    updated_by = models.CharField(max_length=128, blank=True, default="")

    class Meta:  # type: ignore[reportIncompatibleVariableOverride]
        db_table = "voyant_marking_attachment"
        ordering = ["-updated_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["tenant_id", "resource_type", "resource_id"],
                name="uniq_marking_attachment_resource",
            ),
        ]
        indexes = [
            models.Index(fields=["tenant_id", "resource_type", "resource_id"]),
        ]

    def __str__(self) -> str:
        return f"MarkingAttachment({self.resource_type}:{self.resource_id}={self.level})"


class DeclassificationRule(TenantModel, UUIDModel):
    """Explicit rule that allows lowering a named marking."""

    from_level = models.CharField(max_length=64)
    from_compartments = models.JSONField(default=list, blank=True)
    to_level = models.CharField(max_length=64)
    to_compartments = models.JSONField(default=list, blank=True)
    roles = models.JSONField(default=list)
    reason_required = models.BooleanField(default=True)
    audit_required = models.BooleanField(default=True)
    active = models.BooleanField(default=True)
    name = models.CharField(max_length=255, blank=True, default="")

    class Meta:  # type: ignore[reportIncompatibleVariableOverride]
        db_table = "voyant_declassification_rule"
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"DeclassificationRule({self.from_level}->{self.to_level})"


class DeclassificationAudit(TenantModel, UUIDModel):
    """Append-only audit of one declassification attempt (granted or denied)."""

    class Decision(models.TextChoices):
        GRANTED = "granted", "Granted"
        DENIED = "denied", "Denied"

    rule_id = models.CharField(max_length=64, blank=True, default="")
    resource_type = models.CharField(max_length=32)
    resource_id = models.CharField(max_length=512)
    actor = models.CharField(max_length=128)
    actor_roles = models.JSONField(default=list)
    reason = models.TextField(blank=True, default="")
    before = models.JSONField(default=dict)
    after = models.JSONField(default=dict)
    correlation_id = models.CharField(max_length=128, blank=True, default="")
    decision = models.CharField(max_length=16, choices=Decision.choices)
    code = models.CharField(max_length=64, blank=True, default="")

    class Meta:  # type: ignore[reportIncompatibleVariableOverride]
        db_table = "voyant_declassification_audit"
        ordering = ["-created_at"]

    def save(self, *args, **kwargs):
        if not self._state.adding:
            raise ValueError("DeclassificationAudit rows are immutable (append-only)")
        super().save(*args, **kwargs)

    def __str__(self) -> str:
        return f"DeclassificationAudit({self.resource_type}:{self.resource_id}={self.decision})"
