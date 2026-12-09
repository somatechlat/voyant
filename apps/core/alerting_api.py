"""Alerting API endpoints (Ninja router)."""

from __future__ import annotations

import logging
from typing import Any

from apps.core.alerting_engine import AlertEngine
from apps.core.alerting_models import AlertNotification, AlertRule

logger = logging.getLogger("apps.core.alerting")

# =============================================================================
# API Endpoints (Ninja Router)
# =============================================================================


def get_alerting_router():
    """
    Get the alerting API router.

    Separated to avoid circular imports.
    """
    from ninja import Field, Router, Schema

    from apps.core.middleware import get_tenant_id
    from apps.core.security.auth import require_permission

    router = Router(tags=["alerting"], auth=require_permission("read:*"))

    # ------------------------------------------------------------------
    # Schemas
    # ------------------------------------------------------------------

    class AlertRuleCreateRequest(Schema):
        """Request to create an alert rule."""

        name: str = Field(..., description="Rule name")
        description: str = Field("", description="Rule description")
        condition: dict[str, Any] = Field(
            ...,
            description="Condition: {metric, operator, threshold, labels}",
        )
        severity: str = Field("warning", description="Severity level")
        channels: list[dict[str, Any]] = Field(
            default_factory=list,
            description="Notification channels",
        )
        enabled: bool = Field(True, description="Whether the rule is enabled")
        cooldown_seconds: int = Field(
            300, description="Cooldown period in seconds"
        )
        labels: dict[str, Any] = Field(
            default_factory=dict, description="Additional labels"
        )

    class AlertRuleUpdateRequest(Schema):
        """Request to update an alert rule."""

        name: str | None = None
        description: str | None = None
        condition: dict[str, Any] | None = None
        severity: str | None = None
        channels: list[dict[str, Any]] | None = None
        enabled: bool | None = None
        cooldown_seconds: int | None = None
        labels: dict[str, Any] | None = None
        status: str | None = None

    class AlertRuleResponse(Schema):
        """Response for an alert rule."""

        id: str
        name: str
        description: str
        condition: dict[str, Any]
        severity: str
        channels: list[dict[str, Any]]
        status: str
        enabled: bool
        cooldown_seconds: int
        labels: dict[str, Any]
        fire_count: int
        last_evaluated_at: str | None
        last_fired_at: str | None
        created_by: str
        created_at: str
        updated_at: str

    class AlertRuleListResponse(Schema):
        """List of alert rules."""

        rules: list[AlertRuleResponse]
        total: int

    class AlertNotificationResponse(Schema):
        """Response for an alert notification."""

        id: str
        rule_id: str
        rule_name: str = ""
        severity: str
        message: str
        status: str
        metric_value: float | None
        threshold: float | None
        labels: dict[str, Any]
        context: dict[str, Any]
        acknowledged_by: str
        acknowledged_at: str | None
        resolved_at: str | None
        channel_results: list[dict[str, Any]]
        created_at: str

    class AlertNotificationListResponse(Schema):
        """List of alert notifications."""

        notifications: list[AlertNotificationResponse]
        total: int

    class AcknowledgeRequest(Schema):
        """Request to acknowledge an alert notification."""

        acknowledged_by: str = Field(..., description="User acknowledging")

    class EvaluateResponse(Schema):
        """Response from rule evaluation."""

        evaluated: int
        triggered: int
        results: list[dict[str, Any]]

    class MetricCheckRequest(Schema):
        """Request to check a metric threshold."""

        metric_name: str = Field(..., description="Prometheus metric name")
        threshold: float = Field(..., description="Threshold value")
        operator: str = Field(">", description="Comparison operator")
        labels: dict[str, str] = Field(
            default_factory=dict, description="Label filters"
        )

    class MetricCheckResponse(Schema):
        """Response from metric threshold check."""

        checked: bool
        metric_name: str
        metric_value: float | None = None
        threshold: float = 0
        operator: str = ""
        triggered: bool = False
        message: str = ""

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def _rule_to_response(rule: AlertRule) -> AlertRuleResponse:
        return AlertRuleResponse(
            id=str(rule.id),
            name=rule.name,
            description=rule.description,
            condition=rule.condition,
            severity=rule.severity,
            channels=rule.channels or [],
            status=rule.status,
            enabled=rule.enabled,
            cooldown_seconds=rule.cooldown_seconds,
            labels=rule.labels or {},
            fire_count=rule.fire_count,
            last_evaluated_at=(
                rule.last_evaluated_at.isoformat()
                if rule.last_evaluated_at
                else None
            ),
            last_fired_at=(
                rule.last_fired_at.isoformat() if rule.last_fired_at else None
            ),
            created_by=rule.created_by,
            created_at=rule.created_at.isoformat(),
            updated_at=rule.updated_at.isoformat(),
        )

    def _notif_to_response(
        notif: AlertNotification,
    ) -> AlertNotificationResponse:
        return AlertNotificationResponse(
            id=str(notif.id),
            rule_id=str(notif.rule_id),
            rule_name=notif.rule.name if notif.rule_id else "",
            severity=notif.severity,
            message=notif.message,
            status=notif.status,
            metric_value=notif.metric_value,
            threshold=notif.threshold,
            labels=notif.labels or {},
            context=notif.context or {},
            acknowledged_by=notif.acknowledged_by,
            acknowledged_at=(
                notif.acknowledged_at.isoformat()
                if notif.acknowledged_at
                else None
            ),
            resolved_at=(
                notif.resolved_at.isoformat() if notif.resolved_at else None
            ),
            channel_results=notif.channel_results or [],
            created_at=notif.created_at.isoformat(),
        )

    # ------------------------------------------------------------------
    # Alert Rules CRUD
    # ------------------------------------------------------------------

    @router.post(
        "/rules",
        response=AlertRuleResponse,
        auth=require_permission("write:alerting"),
    )
    def create_alert_rule(request, payload: AlertRuleCreateRequest):
        """Create a new alert rule."""
        tenant_id = get_tenant_id(request)

        # Validate condition structure
        condition = payload.condition
        if "metric" not in condition:
            from ninja.errors import HttpError

            raise HttpError(400, "Condition must include 'metric' field")
        if "operator" not in condition:
            from ninja.errors import HttpError

            raise HttpError(400, "Condition must include 'operator' field")
        if "threshold" not in condition:
            from ninja.errors import HttpError

            raise HttpError(400, "Condition must include 'threshold' field")

        rule = AlertRule.objects.create(
            name=payload.name,
            description=payload.description,
            condition=payload.condition,
            severity=payload.severity,
            channels=payload.channels,
            enabled=payload.enabled,
            cooldown_seconds=payload.cooldown_seconds,
            labels=payload.labels,
            tenant_id=tenant_id,
            status="active",
        )

        logger.info(
            "Created alert rule '%s' (id=%s) for tenant %s",
            rule.name,
            rule.id,
            tenant_id,
        )
        return _rule_to_response(rule)

    @router.get(
        "/rules",
        response=AlertRuleListResponse,
    )
    def list_alert_rules(
        request,
        severity: str | None = None,
        enabled: bool | None = None,
        status: str | None = None,
        limit: int = 50,
        offset: int = 0,
    ):
        """List alert rules with optional filtering."""
        tenant_id = get_tenant_id(request)
        qs = AlertRule.objects.filter(tenant_id=tenant_id)

        if severity:
            qs = qs.filter(severity=severity)
        if enabled is not None:
            qs = qs.filter(enabled=enabled)
        if status:
            qs = qs.filter(status=status)

        total = qs.count()
        rules = qs[offset : offset + limit]

        return AlertRuleListResponse(
            rules=[_rule_to_response(r) for r in rules],
            total=total,
        )

    @router.get(
        "/rules/{rule_id}",
        response=AlertRuleResponse,
    )
    def get_alert_rule(request, rule_id: str):
        """Get an alert rule by ID."""
        tenant_id = get_tenant_id(request)
        rule = AlertRule.objects.filter(
            id=rule_id, tenant_id=tenant_id
        ).first()
        if not rule:
            from ninja.errors import HttpError

            raise HttpError(404, f"Alert rule {rule_id} not found")
        return _rule_to_response(rule)

    @router.put(
        "/rules/{rule_id}",
        response=AlertRuleResponse,
        auth=require_permission("write:alerting"),
    )
    def update_alert_rule(
        request, rule_id: str, payload: AlertRuleUpdateRequest
    ):
        """Update an existing alert rule."""
        tenant_id = get_tenant_id(request)
        rule = AlertRule.objects.filter(
            id=rule_id, tenant_id=tenant_id
        ).first()
        if not rule:
            from ninja.errors import HttpError

            raise HttpError(404, f"Alert rule {rule_id} not found")

        update_fields = []
        for field_name, value in payload.dict(exclude_unset=True).items():
            if value is not None:
                setattr(rule, field_name, value)
                update_fields.append(field_name)

        if update_fields:
            update_fields.append("updated_at")
            rule.save(update_fields=update_fields)

        return _rule_to_response(rule)

    @router.delete(
        "/rules/{rule_id}",
        auth=require_permission("write:alerting"),
    )
    def delete_alert_rule(request, rule_id: str):
        """Delete an alert rule."""
        tenant_id = get_tenant_id(request)
        rule = AlertRule.objects.filter(
            id=rule_id, tenant_id=tenant_id
        ).first()
        if not rule:
            from ninja.errors import HttpError

            raise HttpError(404, f"Alert rule {rule_id} not found")

        rule.delete()
        return {"status": "deleted", "rule_id": rule_id}

    # ------------------------------------------------------------------
    # Notifications
    # ------------------------------------------------------------------

    @router.get(
        "/notifications",
        response=AlertNotificationListResponse,
    )
    def list_notifications(
        request,
        rule_id: str | None = None,
        severity: str | None = None,
        status: str | None = None,
        limit: int = 50,
        offset: int = 0,
    ):
        """List alert notifications with optional filtering."""
        tenant_id = get_tenant_id(request)
        qs = AlertNotification.objects.filter(
            tenant_id=tenant_id
        ).select_related("rule")

        if rule_id:
            qs = qs.filter(rule_id=rule_id)
        if severity:
            qs = qs.filter(severity=severity)
        if status:
            qs = qs.filter(status=status)

        total = qs.count()
        notifs = qs[offset : offset + limit]

        return AlertNotificationListResponse(
            notifications=[_notif_to_response(n) for n in notifs],
            total=total,
        )

    @router.post(
        "/notifications/{notification_id}/acknowledge",
        auth=require_permission("write:alerting"),
    )
    def acknowledge_notification(
        request, notification_id: str, payload: AcknowledgeRequest
    ):
        """Acknowledge an alert notification."""
        tenant_id = get_tenant_id(request)
        notif = AlertNotification.objects.filter(
            id=notification_id, tenant_id=tenant_id
        ).first()
        if not notif:
            from ninja.errors import HttpError

            raise HttpError(404, f"Notification {notification_id} not found")

        if notif.status != "firing":
            from ninja.errors import HttpError

            raise HttpError(
                400,
                f"Notification is {notif.status}, only firing alerts can be acknowledged",
            )

        notif.acknowledge(payload.acknowledged_by)
        return {
            "status": "acknowledged",
            "notification_id": notification_id,
            "acknowledged_by": payload.acknowledged_by,
        }

    # ------------------------------------------------------------------
    # Evaluation & Metric Checking
    # ------------------------------------------------------------------

    @router.post(
        "/evaluate",
        response=EvaluateResponse,
        auth=require_permission("write:alerting"),
    )
    def evaluate_rules(request):
        """Evaluate all active alert rules."""
        tenant_id = get_tenant_id(request)
        results = AlertEngine.evaluate_all_rules(tenant_id)
        triggered_count = sum(1 for r in results if r.get("triggered"))

        return EvaluateResponse(
            evaluated=len(results),
            triggered=triggered_count,
            results=results,
        )

    @router.post(
        "/check-metric",
        response=MetricCheckResponse,
    )
    def check_metric(request, payload: MetricCheckRequest):
        """
        Quick-check a metric against a threshold.

        Useful for ad-hoc monitoring and dashboard widgets.
        """
        result = AlertEngine.check_metric_threshold(
            metric_name=payload.metric_name,
            threshold=payload.threshold,
            op=payload.operator,
            labels=payload.labels or None,
        )
        return MetricCheckResponse(
            checked=result.get("checked", False),
            metric_name=result.get("metric_name", ""),
            metric_value=result.get("metric_value"),
            threshold=result.get("threshold", 0),
            operator=result.get("operator", ""),
            triggered=result.get("triggered", False),
            message=result.get("message", ""),
        )

    return router
