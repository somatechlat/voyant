"""Alert rule evaluation and notification delivery engine."""

from __future__ import annotations

import logging
import operator
from typing import Any

from django.utils import timezone

from apps.core.alerting_models import AlertNotification, AlertRule

logger = logging.getLogger("apps.core.alerting")

# =============================================================================
# Condition Operators
# =============================================================================

_OPERATORS = {
    ">": operator.gt,
    ">=": operator.ge,
    "<": operator.lt,
    "<=": operator.le,
    "==": operator.eq,
    "!=": operator.ne,
}


# =============================================================================
# Alert Engine
# =============================================================================


class AlertEngine:
    """
    Evaluates alert rules against current metrics and application state.

    The engine:
    1. Loads active, enabled rules from the database.
    2. Evaluates each rule's condition against current metric values.
    3. Fires notifications for triggered rules (respecting cooldown).
    4. Delivers notifications through configured channels.
    5. Integrates with Prometheus metrics for real-time evaluation.
    """

    @staticmethod
    def evaluate_rule(rule: AlertRule) -> dict[str, Any]:
        """
        Evaluate a single alert rule against current metrics.

        Args:
            rule: The AlertRule to evaluate.

        Returns:
            Dict with evaluation result:
            {
                'triggered': bool,
                'metric_value': float | None,
                'threshold': float,
                'operator': str,
                'metric_name': str,
                'message': str,
            }
        """
        condition = rule.condition
        if not condition:
            return {
                "triggered": False,
                "metric_value": None,
                "threshold": 0,
                "operator": "",
                "metric_name": "",
                "message": "No condition defined",
            }

        metric_name = condition.get("metric", "")
        op_str = condition.get("operator", ">")
        threshold = condition.get("threshold", 0)
        labels = condition.get("labels", {})

        # Get current metric value
        metric_value = AlertEngine._get_metric_value(metric_name, labels)

        if metric_value is None:
            return {
                "triggered": False,
                "metric_value": None,
                "threshold": threshold,
                "operator": op_str,
                "metric_name": metric_name,
                "message": f"Metric '{metric_name}' not found or not available",
            }

        # Evaluate the condition
        op_func = _OPERATORS.get(op_str)
        if op_func is None:
            return {
                "triggered": False,
                "metric_value": metric_value,
                "threshold": threshold,
                "operator": op_str,
                "metric_name": metric_name,
                "message": f"Unknown operator: {op_str}",
            }

        triggered = op_func(metric_value, threshold)

        message = ""
        if triggered:
            message = (
                f"Alert: {rule.name} - "
                f"Metric '{metric_name}' value {metric_value} "
                f"{op_str} threshold {threshold}"
            )

        return {
            "triggered": triggered,
            "metric_value": metric_value,
            "threshold": threshold,
            "operator": op_str,
            "metric_name": metric_name,
            "message": message,
        }

    @staticmethod
    def _get_metric_value(
        metric_name: str, labels: dict[str, str] | None = None
    ) -> float | None:
        """
        Get the current value of a Prometheus metric.

        Integrates with the existing Prometheus client metrics
        from apps.core.lib.metrics.
        """
        try:
            from prometheus_client import REGISTRY

            # Collect all metrics from the registry
            for metric_family in REGISTRY.collect():
                if metric_family.name == metric_name:
                    for sample in metric_family.samples:
                        # Check if labels match
                        sample_labels = {
                            k: v
                            for k, v in sample.labels.items()
                            if k != "__name__"
                        }
                        if labels:
                            if all(
                                sample_labels.get(k) == v
                                for k, v in labels.items()
                            ):
                                return float(sample.value)
                        else:
                            return float(sample.value)

            return None
        except Exception as exc:
            logger.debug("Failed to get metric '%s': %s", metric_name, exc)
            return None

    @staticmethod
    def evaluate_all_rules(tenant_id: str | None = None) -> list[dict[str, Any]]:
        """
        Evaluate all active, enabled rules.

        Args:
            tenant_id: Optional tenant filter.

        Returns:
            List of evaluation results for each rule.
        """
        qs = AlertRule.objects.filter(enabled=True, status="active")
        if tenant_id:
            qs = qs.filter(tenant_id=tenant_id)

        results: list[dict[str, Any]] = []
        for rule in qs:
            try:
                result = AlertEngine.evaluate_rule(rule)

                # Update last evaluated timestamp
                rule.last_evaluated_at = timezone.now()
                rule.save(update_fields=["last_evaluated_at"])

                if result["triggered"] and not rule.is_in_cooldown():
                    notification = AlertEngine._fire_alert(rule, result)
                    result["notification_id"] = str(notification.id)
                    results.append(result)
                elif result["triggered"]:
                    result["message"] = "Rule triggered but in cooldown"
                    results.append(result)
                else:
                    results.append(result)
            except Exception as exc:
                logger.error(
                    "Error evaluating rule %s: %s", rule.id, exc
                )
                results.append(
                    {
                        "rule_id": str(rule.id),
                        "triggered": False,
                        "error": str(exc),
                    }
                )

        return results

    @staticmethod
    def _fire_alert(
        rule: AlertRule, evaluation: dict[str, Any]
    ) -> AlertNotification:
        """
        Create an alert notification and deliver through configured channels.

        Args:
            rule: The rule that triggered.
            evaluation: The evaluation result.

        Returns:
            The created AlertNotification.
        """
        notification = AlertNotification.objects.create(
            rule=rule,
            severity=rule.severity,
            message=evaluation.get("message", ""),
            metric_value=evaluation.get("metric_value"),
            threshold=evaluation.get("threshold"),
            labels=rule.labels,
            context={
                "metric_name": evaluation.get("metric_name", ""),
                "operator": evaluation.get("operator", ""),
                "rule_condition": rule.condition,
            },
            status="firing",
            tenant_id=rule.tenant_id,
        )

        # Update rule fire tracking
        rule.last_fired_at = timezone.now()
        rule.fire_count += 1
        rule.save(update_fields=["last_fired_at", "fire_count", "updated_at"])

        # Deliver notifications through configured channels
        channel_results = AlertEngine._deliver_notifications(
            rule.channels, notification
        )
        notification.channel_results = channel_results
        notification.save(update_fields=["channel_results"])

        logger.warning(
            "ALERT FIRED: %s [%s] - %s (notification=%s)",
            rule.name,
            rule.severity,
            evaluation.get("message", ""),
            notification.id,
        )

        return notification

    @staticmethod
    def _deliver_notifications(
        channels: list[dict[str, Any]], notification: AlertNotification
    ) -> list[dict[str, Any]]:
        """
        Deliver notifications through configured channels.

        Supported channel types:
        - email: Send email notification
        - webhook: POST to a webhook URL
        - log: Log-based notification (default)

        Args:
            channels: List of channel configurations.
            notification: The alert notification to deliver.

        Returns:
            List of delivery results per channel.
        """
        results: list[dict[str, Any]] = []

        for channel in channels:
            channel_type = channel.get("type", "log")
            result: dict[str, Any] = {
                "channel": channel_type,
                "delivered": False,
            }

            try:
                if channel_type == "webhook":
                    result.update(
                        AlertEngine._deliver_webhook(channel, notification)
                    )
                elif channel_type == "email":
                    result.update(
                        AlertEngine._deliver_email(channel, notification)
                    )
                else:
                    # Default: log-based delivery
                    logger.info(
                        "Alert notification [%s] %s: %s",
                        notification.severity,
                        notification.rule.name if notification.rule_id else "unknown",
                        notification.message,
                    )
                    result["delivered"] = True
                    result["method"] = "log"

            except Exception as exc:
                result["error"] = str(exc)
                logger.error(
                    "Failed to deliver alert via %s: %s",
                    channel_type,
                    exc,
                )

            results.append(result)

        return results

    @staticmethod
    def _deliver_webhook(
        channel: dict[str, Any], notification: AlertNotification
    ) -> dict[str, Any]:
        """Deliver alert notification via webhook."""
        import httpx

        url = channel.get("url", "")
        if not url:
            return {"error": "No webhook URL configured"}

        payload = {
            "notification_id": str(notification.id),
            "rule_name": notification.rule.name if notification.rule_id else "",
            "severity": notification.severity,
            "message": notification.message,
            "metric_value": notification.metric_value,
            "threshold": notification.threshold,
            "status": notification.status,
            "created_at": notification.created_at.isoformat(),
            "labels": notification.labels,
        }

        try:
            response = httpx.post(
                url,
                json=payload,
                timeout=10.0,
                headers={"Content-Type": "application/json"},
            )
            return {
                "delivered": response.status_code < 300,
                "status_code": response.status_code,
                "url": url,
            }
        except httpx.RequestError as exc:
            return {"delivered": False, "error": str(exc), "url": url}

    @staticmethod
    def _deliver_email(
        channel: dict[str, Any], notification: AlertNotification
    ) -> dict[str, Any]:
        """Deliver alert notification via email (Django email backend)."""
        try:
            from django.core.mail import send_mail

            target = channel.get("target", "")
            if not target:
                return {"error": "No email target configured"}

            subject = (
                f"[{notification.severity.upper()}] "
                f"Alert: {notification.rule.name if notification.rule_id else 'Unknown'}"
            )
            body = (
                f"Alert: {notification.message}\n\n"
                f"Severity: {notification.severity}\n"
                f"Metric Value: {notification.metric_value}\n"
                f"Threshold: {notification.threshold}\n"
                f"Time: {notification.created_at.isoformat()}\n"
            )

            send_mail(
                subject=subject,
                message=body,
                from_email="voyant-alerts@localhost",
                recipient_list=[target],
                fail_silently=False,
            )
            return {"delivered": True, "target": target, "method": "email"}
        except Exception as exc:
            return {"delivered": False, "error": str(exc)}

    @staticmethod
    def check_metric_threshold(
        metric_name: str,
        threshold: float,
        op: str = ">",
        labels: dict[str, str] | None = None,
    ) -> dict[str, Any]:
        """
        Quick check if a metric exceeds a threshold.

        Convenience method for ad-hoc metric monitoring without
        creating a full alert rule.

        Args:
            metric_name: The Prometheus metric name.
            threshold: The threshold value.
            op: Comparison operator.
            labels: Optional label filters.

        Returns:
            Dict with check result.
        """
        metric_value = AlertEngine._get_metric_value(metric_name, labels)
        if metric_value is None:
            return {
                "checked": False,
                "metric_name": metric_name,
                "message": "Metric not found",
            }

        op_func = _OPERATORS.get(op, operator.gt)
        triggered = op_func(metric_value, threshold)

        return {
            "checked": True,
            "metric_name": metric_name,
            "metric_value": metric_value,
            "threshold": threshold,
            "operator": op,
            "triggered": triggered,
        }

