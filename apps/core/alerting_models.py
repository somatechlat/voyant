"""Alerting data models (AlertRule, AlertNotification)."""

from __future__ import annotations

from django.db import models
from django.utils import timezone

from apps.core.models import TenantModel, UUIDModel

# =============================================================================
# Models
# =============================================================================


class AlertRule(TenantModel, UUIDModel):
    """
    An alerting rule that defines a condition to monitor.

    Rules are evaluated periodically by the AlertEngine against
    current metrics and application state.
    """

    class Severity(models.TextChoices):
        """Alert severity levels."""

        INFO = "info", "Info"
        WARNING = "warning", "Warning"
        ERROR = "error", "Error"
        CRITICAL = "critical", "Critical"

    class Status(models.TextChoices):
        """Rule status."""

        ACTIVE = "active", "Active"
        PAUSED = "paused", "Paused"
        DISABLED = "disabled", "Disabled"

    name = models.CharField(
        max_length=255,
        db_index=True,
        help_text="Human-readable rule name",
    )
    description = models.TextField(
        blank=True,
        default="",
        help_text="Description of what this rule monitors",
    )
    condition = models.JSONField(
        help_text=(
            "Condition definition as JSON. "
            "Structure: {metric, operator, threshold, duration_seconds, labels}"
        ),
    )
    severity = models.CharField(
        max_length=16,
        choices=Severity.choices,
        default=Severity.WARNING,
        db_index=True,
    )
    channels = models.JSONField(
        default=list,
        help_text=(
            "List of notification channels: "
            "[{'type': 'email', 'target': 'ops@company.com'}, "
            "{'type': 'webhook', 'url': 'https://hooks.example.com/alert'}]"
        ),
    )
    status = models.CharField(
        max_length=16,
        choices=Status.choices,
        default=Status.ACTIVE,
        db_index=True,
    )
    enabled = models.BooleanField(
        default=True,
        db_index=True,
        help_text="Whether this rule is actively evaluated",
    )
    cooldown_seconds = models.PositiveIntegerField(
        default=300,
        help_text="Minimum seconds between consecutive alerts for this rule",
    )
    labels = models.JSONField(
        default=dict,
        blank=True,
        help_text="Additional labels for filtering and grouping",
    )
    last_evaluated_at = models.DateTimeField(
        null=True,
        blank=True,
        help_text="When this rule was last evaluated",
    )
    last_fired_at = models.DateTimeField(
        null=True,
        blank=True,
        help_text="When this rule last fired an alert",
    )
    fire_count = models.PositiveIntegerField(
        default=0,
        help_text="Total number of times this rule has fired",
    )
    created_by = models.CharField(
        max_length=256,
        blank=True,
        default="",
        help_text="User or service that created this rule",
    )

    class Meta:  # type: ignore[reportIncompatibleVariableOverride]
        db_table = "voyant_alert_rule"
        verbose_name = "Alert Rule"
        verbose_name_plural = "Alert Rules"
        ordering = ["-updated_at"]
        indexes = [
            models.Index(fields=["tenant_id", "status", "-updated_at"]),
            models.Index(fields=["tenant_id", "enabled", "severity"]),
            models.Index(fields=["tenant_id", "-last_fired_at"]),
        ]

    def __str__(self) -> str:
        return f"AlertRule({self.name} [{self.severity}] {self.status})"

    def is_in_cooldown(self) -> bool:
        """Check if the rule is in cooldown period."""
        if not self.last_fired_at:
            return False
        elapsed = (timezone.now() - self.last_fired_at).total_seconds()
        return elapsed < self.cooldown_seconds


class AlertNotification(TenantModel, UUIDModel):
    """
    A notification generated when an alert rule fires.

    Tracks the alert lifecycle from firing to acknowledgment.
    """

    class Status(models.TextChoices):
        """Notification status."""

        FIRING = "firing", "Firing"
        ACKNOWLEDGED = "acknowledged", "Acknowledged"
        RESOLVED = "resolved", "Resolved"
        SILENCED = "silenced", "Silenced"

    rule = models.ForeignKey(
        AlertRule,
        on_delete=models.CASCADE,
        related_name="notifications",
        help_text="The rule that generated this notification",
    )
    severity = models.CharField(
        max_length=16,
        choices=AlertRule.Severity.choices,
        db_index=True,
        help_text="Severity of the alert",
    )
    message = models.TextField(
        help_text="Human-readable alert message",
    )
    status = models.CharField(
        max_length=16,
        choices=Status.choices,
        default=Status.FIRING,
        db_index=True,
    )
    metric_value = models.FloatField(
        null=True,
        blank=True,
        help_text="The metric value that triggered the alert",
    )
    threshold = models.FloatField(
        null=True,
        blank=True,
        help_text="The threshold that was breached",
    )
    labels = models.JSONField(
        default=dict,
        blank=True,
        help_text="Labels from the rule and metric at time of firing",
    )
    context = models.JSONField(
        default=dict,
        blank=True,
        help_text="Additional context (metric name, duration, etc.)",
    )
    acknowledged_by = models.CharField(
        max_length=256,
        blank=True,
        default="",
        help_text="User who acknowledged this alert",
    )
    acknowledged_at = models.DateTimeField(
        null=True,
        blank=True,
        help_text="When this alert was acknowledged",
    )
    resolved_at = models.DateTimeField(
        null=True,
        blank=True,
        help_text="When this alert was resolved",
    )
    channel_results = models.JSONField(
        default=list,
        blank=True,
        help_text="Results of notification delivery per channel",
    )

    class Meta:  # type: ignore[reportIncompatibleVariableOverride]
        db_table = "voyant_alert_notification"
        verbose_name = "Alert Notification"
        verbose_name_plural = "Alert Notifications"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["tenant_id", "status", "-created_at"]),
            models.Index(fields=["rule", "-created_at"]),
            models.Index(fields=["tenant_id", "severity", "-created_at"]),
        ]

    def __str__(self) -> str:
        return (
            f"AlertNotification({self.rule.name if self.rule_id else 'unknown'} "
            f"[{self.severity}] {self.status})"
        )

    def acknowledge(self, user: str) -> None:
        """Mark this notification as acknowledged."""
        self.status = self.Status.ACKNOWLEDGED
        self.acknowledged_by = user
        self.acknowledged_at = timezone.now()
        self.save(
            update_fields=[
                "status",
                "acknowledged_by",
                "acknowledged_at",
                "updated_at",
            ]
        )

    def resolve(self) -> None:
        """Mark this notification as resolved."""
        self.status = self.Status.RESOLVED
        self.resolved_at = timezone.now()
        self.save(
            update_fields=["status", "resolved_at", "updated_at"]
        )

