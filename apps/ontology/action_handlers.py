"""Action Execution Engine — permission hook, param checking and handlers.

Definitions moved verbatim from apps/ontology/action_executor.py.
"""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING, Any

import httpx

from apps.core.models import AuditLog

if TYPE_CHECKING:
    from apps.ontology.action_executor import ActionExecution
    from apps.ontology.models import ActionType, Object

# Same logger name as the pre-split action_executor.py so log output is unchanged.
logger = logging.getLogger("apps.ontology.action_executor")


class ActorRequiredError(ValueError):
    """A receipt-writing sink was handed an empty actor — programming error.

    VOY-ARCH-LAW-00: a sink NEVER invents an actor.  The chain entry
    (``ActionExecutor.execute``) and every audit/approval sink validate the
    named actor their caller passed; a genuinely system-initiated execution
    passes ``actor="system"`` explicitly at its call site (a truthful label
    written at the source).  An empty/missing actor raises here instead of
    being silently replaced with ``"system"`` and receipted under an invented
    identity.
    """


def require_actor(actor: str) -> str:
    """Validate the named actor of a write path (the source must state it)."""
    if not (actor or "").strip():
        raise ActorRequiredError(
            "actor is required: the caller must name its actor explicitly at "
            "the source (a sink never invents one — VOY-ARCH-LAW-00)"
        )
    return actor


# ---------------------------------------------------------------------------
# Permission checker hook
# ---------------------------------------------------------------------------


def default_permission_check(tenant_id: str, actor: str, permission: str) -> bool:
    """
    ONT-F-027: Check ``permission`` for the current caller.

    Delegates to the authenticated user's derived permissions — the same
    machinery enforced by ``apps.core.security.auth.require_permission``.
    When no user is in context the check DENIES (fail-closed, named refusal
    ``permission_denied``): no principal means no permission, in every
    environment — the former ``_auth_disabled()`` allow was a dev-mode
    bypass and is gone (VOY-ARCH-LAW-00). ``actor`` is informational:
    identity comes from the request context, not from the free-form actor
    string.
    """
    from apps.core.middleware import get_current_user

    user = get_current_user()
    if user is None:
        logger.warning(
            "permission denied (no principal in context): tenant=%r actor=%r "
            "permission=%r — no principal means no permission "
            "(VOY-ARCH-LAW-00 fail-closed)",
            tenant_id,
            actor,
            permission,
        )
        return False
    return bool(user.has_permission(permission))


# ---------------------------------------------------------------------------
# Parameter type checking
# ---------------------------------------------------------------------------

_PARAM_TYPE_MAP: dict[str, tuple[type, ...]] = {
    "string": (str,),
    "integer": (int,),
    "float": (float, int),
    "boolean": (bool,),
    "array": (list,),
    "object": (dict,),
}


def _check_param_type(value: Any, param_type: str) -> bool:
    """Return True if *value* matches the expected *param_type*."""
    expected = _PARAM_TYPE_MAP.get(param_type)
    if expected is None:
        return True  # Unknown type → accept anything
    return (
        isinstance(value, expected) and not isinstance(value, bool)
        if param_type == "integer"
        else isinstance(value, expected)
    )


# ---------------------------------------------------------------------------
# Rule handlers
# ---------------------------------------------------------------------------


def _rule_status_check(
    *,
    rule: dict[str, Any],
    obj: Object,
    **_: Any,
) -> dict[str, str] | None:
    """
    ONT-F-027: Verify object has expected status field value.

    Rule format: ``{"type": "status_check", "field": "status", "value": "open"}``
    Defaults to checking ``status`` property.
    """
    field_name = rule.get("field", "status")
    expected = rule.get("value")
    actual = obj.properties.get(field_name)
    if actual != expected:
        return {
            "code": "status_check_failed",
            "message": f"Expected {field_name}='{expected}', got '{actual}'",
        }
    return None


def _rule_field_exists(
    *,
    rule: dict[str, Any],
    obj: Object,
    **_: Any,
) -> dict[str, str] | None:
    """
    ONT-F-027: Verify required field is present in object properties.

    Rule format: ``{"type": "field_exists", "field": "assignee"}``
    """
    field_name = rule.get("field", "")
    if field_name not in obj.properties or obj.properties[field_name] is None:
        return {
            "code": "field_missing",
            "message": f"Required field '{field_name}' is missing or null",
        }
    return None


def _rule_field_value(
    *,
    rule: dict[str, Any],
    obj: Object,
    **_: Any,
) -> dict[str, str] | None:
    """
    ONT-F-027: Verify field matches expected value.

    Rule format: ``{"type": "field_value", "field": "priority", "value": "high"}``
    """
    field_name = rule.get("field", "")
    expected = rule.get("value")
    actual = obj.properties.get(field_name)
    if actual != expected:
        return {
            "code": "field_value_mismatch",
            "message": f"Field '{field_name}' expected '{expected}', got '{actual}'",
        }
    return None


def _rule_permission_check(
    *,
    rule: dict[str, Any],
    action_type: ActionType,
    tenant_id: str,
    actor: str,
    permission_checker: Any,
    **_: Any,
) -> dict[str, str] | None:
    """
    ONT-F-027: Verify caller has the required permission.

    Rule format: ``{"type": "permission_check"}``
    Uses ``action_type.required_permission``.
    """
    permission = action_type.required_permission
    if not permission:
        return None  # No permission required

    if not permission_checker(tenant_id, actor, permission):
        return {
            "code": "permission_denied",
            "message": f"Actor '{actor}' lacks permission '{permission}'",
        }
    return None


_RULE_HANDLERS: dict[str, Any] = {
    "status_check": _rule_status_check,
    "field_exists": _rule_field_exists,
    "field_value": _rule_field_value,
    "permission_check": _rule_permission_check,
}


# ---------------------------------------------------------------------------
# Side effect handlers
# ---------------------------------------------------------------------------


def _side_effect_notification(
    *,
    effect: dict[str, Any],
    action_type: ActionType,
    obj: Object,
    **_: Any,
) -> None:
    """
    ONT-F-027: Write a notification event to the application log.

    Delivery is log-only: no email or webhook is sent. Side effects that
    must reach external systems should use the ``webhook`` side effect.

    Side effect format: ``{"type": "notification", "channel": "email"}``

    Identity law (VOY-ARCH-LAW-00 §7): ``channel`` is the authored routing
    label — the effect's own stated value (a) passes verbatim; when the
    effect states none the log carries an honest empty (unstated) — a
    routing label is never invented.
    """
    channel = effect.get("channel", "")
    logger.info(
        "[NOTIFICATION] channel=%s action=%s object=%s",
        channel,
        action_type.name,
        obj.id,
    )


def _side_effect_webhook(
    *,
    effect: dict[str, Any],
    action_type: ActionType,
    obj: Object,
    changes: dict[str, Any],
    tenant_id: str,
    **_: Any,
) -> None:
    """
    ONT-F-027: Make an HTTP POST to a webhook URL via httpx.

    Side effect format: ``{"type": "webhook", "url": "https://example.com/hook"}``
    """
    url = effect.get("url", "")
    if not url:
        logger.warning("[WEBHOOK] No URL configured, skipping")
        return

    payload = {
        "action": action_type.name,
        "object_id": str(obj.id),
        "tenant_id": tenant_id,
        "changes": changes,
    }
    try:
        response = httpx.post(url, json=payload, timeout=10.0)
        response.raise_for_status()
        logger.info("[WEBHOOK] POST %s → %d", url, response.status_code)
    except httpx.HTTPError as exc:
        logger.error("[WEBHOOK] POST %s failed: %s", url, exc)
        raise


def _side_effect_audit_log(
    *,
    effect: dict[str, Any],
    action_type: ActionType,
    obj: Object,
    changes: dict[str, Any],
    tenant_id: str,
    actor: str,
    **_: Any,
) -> None:
    """
    ONT-F-027: Write an entry to the AuditLog model.

    Side effect format: ``{"type": "audit_log"}``
    """
    # VOY-ARCH-LAW-00: the AuditLog row's actor is exactly what the caller
    # named at the source — an empty actor raises (never `or "system"`).
    actor = require_actor(actor)
    AuditLog.objects.create(
        tenant_id=tenant_id,
        actor=actor,
        action=f"action.{action_type.name}",
        resource_type="ontology_object",
        resource_id=str(obj.id),
        outcome="success",
        details={
            "action_type_id": str(action_type.id),
            "action_type_name": action_type.name,
            "changes": changes,
        },
    )
    logger.info(
        "[AUDIT_LOG] action=%s object=%s actor=%s",
        action_type.name,
        obj.id,
        actor,
    )


def _side_effect_field_update(
    *,
    effect: dict[str, Any],
    obj: Object,
    tenant_id: str,
    **_: Any,
) -> None:
    """
    ONT-F-027: Update additional object properties from the side effect config.

    Side effect format: ``{"type": "field_update", "updates": {"reviewed": true}}``
    """
    updates = effect.get("updates", {})
    for key, value in updates.items():
        obj.properties[key] = value
    obj.save(update_fields=["properties", "updated_at"])
    logger.info(
        "[FIELD_UPDATE] object=%s updated fields: %s",
        obj.id,
        list(updates.keys()),
    )


_SIDE_EFFECT_HANDLERS: dict[str, Any] = {
    "notification": _side_effect_notification,
    "webhook": _side_effect_webhook,
    "audit_log": _side_effect_audit_log,
    "field_update": _side_effect_field_update,
}


# ---------------------------------------------------------------------------
# Undo rule handlers
# ---------------------------------------------------------------------------


def _undo_status_revert(
    *,
    rule: dict[str, Any],
    obj: Object,
    execution: ActionExecution,
) -> list[str]:
    """
    ONT-F-028: Revert object status to previous value.

    Undo rule format: ``{"type": "status_revert", "field": "status"}``
    """
    field_name = rule.get("field", "status")
    if field_name in execution.previous_values:
        obj.properties[field_name] = execution.previous_values[field_name]
        return [field_name]
    if field_name in obj.properties:
        del obj.properties[field_name]
        return [field_name]
    return []


def _undo_field_revert(
    *,
    rule: dict[str, Any],
    obj: Object,
    execution: ActionExecution,
) -> list[str]:
    """
    ONT-F-028: Revert specific field changes.

    Undo rule format: ``{"type": "field_revert", "fields": ["assignee", "priority"]}``

    Fields that existed before the action are restored to their previous
    value; fields the action added are removed. Fields that were neither
    are left untouched and not reported as reverted.
    """
    fields = rule.get("fields", [])
    reverted: list[str] = []
    for field_name in fields:
        if field_name in execution.previous_values:
            obj.properties[field_name] = execution.previous_values[field_name]
        elif field_name in obj.properties:
            del obj.properties[field_name]
        else:
            continue
        reverted.append(field_name)
    return reverted


_UNDO_HANDLERS: dict[str, Any] = {
    "status_revert": _undo_status_revert,
    "field_revert": _undo_field_revert,
}
