"""
Action Execution Engine — ONT-F-027 / ONT-F-028.

Executes ActionType definitions against Object instances with:
  - Parameter validation against the action's JSON schema
  - Pre-condition rule checking (status, fields, permissions)
  - Post-execution side effects (audit log, webhooks, field updates)
  - Undo support via recorded previous state

All methods enforce tenant isolation and follow the project's
TenantModel / UUIDModel patterns.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field  # noqa: F401
from typing import Any

import httpx  # noqa: F401
from django.db import models, transaction

from apps.core.models import AuditLog, TenantModel, UUIDModel  # noqa: F401
from apps.ontology.action_apply import apply_params_to_object, full_revert
from apps.ontology.action_handlers import (  # noqa: F401
    _PARAM_TYPE_MAP,
    _RULE_HANDLERS,
    _SIDE_EFFECT_HANDLERS,
    _UNDO_HANDLERS,
    ActorRequiredError,
    _check_param_type,
    _rule_field_exists,
    _rule_field_value,
    _rule_permission_check,
    _rule_status_check,
    _side_effect_audit_log,
    _side_effect_field_update,
    _side_effect_notification,
    _side_effect_webhook,
    _undo_field_revert,
    _undo_status_revert,
    default_permission_check,
    require_actor,
)
from apps.ontology.action_results import ActionResult, UndoResult
from apps.ontology.models import ActionType, Object

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Execution history model
# ---------------------------------------------------------------------------


class ActionExecution(TenantModel, UUIDModel):
    """
    Records each action execution for undo support and audit trail.

    ONT-F-028: Stores previous_values so that undo can revert changes.
    """

    STATUS_SUCCESS = "success"
    STATUS_FAILED = "failed"
    STATUS_UNDONE = "undone"
    STATUS_CHOICES = [
        (STATUS_SUCCESS, "Success"),
        (STATUS_FAILED, "Failed"),
        (STATUS_UNDONE, "Undone"),
    ]

    action_type = models.ForeignKey(
        ActionType,
        on_delete=models.PROTECT,
        related_name="executions",
    )
    target_object = models.ForeignKey(
        Object,
        on_delete=models.PROTECT,
        related_name="action_executions",
    )
    params = models.JSONField(default=dict, blank=True)
    previous_values = models.JSONField(
        default=dict,
        blank=True,
        help_text="Snapshot of object properties before execution (for undo)",
    )
    changes = models.JSONField(
        default=dict,
        blank=True,
        help_text="Diff of changes applied during execution",
    )
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_SUCCESS)
    actor = models.CharField(max_length=256, blank=True, default="")
    errors = models.JSONField(default=list, blank=True)

    class Meta(TenantModel.Meta, UUIDModel.Meta):
        db_table = "ontology_action_execution"
        indexes = [
            models.Index(
                fields=["tenant_id", "action_type_id"],
                name="idx_exec_tenant_action",
            ),
            models.Index(
                fields=["tenant_id", "target_object_id"],
                name="idx_exec_tenant_obj",
            ),
        ]

    def __str__(self) -> str:
        return f"Execution({self.action_type_id} on {self.target_object_id} [{self.status}])"  # type: ignore[attr-defined]


# ---------------------------------------------------------------------------
# ActionExecutor
# ---------------------------------------------------------------------------


class ActionExecutor:
    """
    Central engine for executing ActionType operations on Object instances.

    ONT-F-027: Validates params → checks pre-condition rules → applies
    side effects → records execution for undo.

    Usage::

        executor = ActionExecutor()
        result = executor.execute(tenant_id, action_type_id, object_id, params)
    """

    # Injectable permission check; defaults to the authenticated user's
    # derived permissions via :func:`default_permission_check`.
    permission_checker: Any = staticmethod(default_permission_check)

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def execute(
        self,
        tenant_id: str,
        action_type_id: str,
        object_id: str,
        params: dict[str, Any],
        *,
        actor: str = "",
    ) -> ActionResult:
        """
        ONT-F-027: Execute an action on an object instance.

        Steps:
          1. Load ActionType (must be active) and Object (must exist).
          2. If ActionType.requires_approval, create an approval request instead.
          3. Validate parameters against the action's parameter schema.
          4. Check pre-condition rules against the object.
          5. Record previous state, apply changes, run side effects.

        Args:
            tenant_id: Tenant identifier for isolation.
            action_type_id: UUID of the ActionType to execute.
            object_id: UUID of the target Object.
            params: User-supplied parameters.
            actor: User or service performing the action.

        Returns:
            ActionResult with success flag, changes, and any errors.

        Raises:
            ActorRequiredError: the caller named no actor. VOY-ARCH-LAW-00 —
                the source must state its actor explicitly (a genuinely
                system-initiated execution passes ``actor="system"``); the
                chain never reaches a receipt sink with an invented one.
        """
        actor = require_actor(actor)

        # 1. Load and validate action type + target object
        action_type, error = self._load_action_type(tenant_id, action_type_id)
        if error:
            return ActionResult(success=False, errors=[error])

        # 2. Approval gate — if the action type requires approval, create a
        #    request instead of executing immediately.
        if action_type.requires_approval:  # type: ignore[union-attr]
            return self._request_approval(
                tenant_id,
                action_type,  # type: ignore[reportArgumentType]
                object_id,
                params,
                actor=actor,
            )

        obj, error = self._load_object(tenant_id, object_id)
        if error:
            return ActionResult(success=False, errors=[error])

        # 2. Validate params
        param_errors = self.validate_params(action_type, params)  # type: ignore[reportArgumentType]
        if param_errors:
            return ActionResult(success=False, errors=param_errors)

        # 3. Check pre-condition rules
        violations = self.check_rules(
            action_type,
            obj,
            tenant_id=tenant_id,
            actor=actor,  # type: ignore[reportArgumentType]
        )
        if violations:
            return ActionResult(success=False, errors=violations)

        # 4. Snapshot, apply, execute side effects, record
        return self._commit_execution(
            tenant_id,
            action_type,  # type: ignore[reportArgumentType]
            obj,  # type: ignore[reportArgumentType]
            params,
            actor=actor,
        )

    def validate_params(
        self,
        action_type: ActionType,
        params: dict[str, Any],
    ) -> list[dict[str, str]]:
        """
        ONT-F-027: Validate user-supplied parameters against the action's schema.

        The ``parameters`` field on ActionType is a list of param definitions:
        ``[{"name": "reason", "type": "string", "required": true}, ...]``

        Returns:
            List of error dicts. Empty list means validation passed.
        """
        errors: list[dict[str, str]] = []
        schema: list[dict[str, Any]] = action_type.parameters or []

        for param_def in schema:
            name = param_def.get("name", "")
            param_type = param_def.get("type", "string")
            required = param_def.get("required", False)
            value = params.get(name)

            # Required check
            if value is None:
                if required:
                    errors.append(
                        {
                            "field": name,
                            "code": "required",
                            "message": f"Parameter '{name}' is required",
                        }
                    )
                continue

            # Type check
            type_ok = _check_param_type(value, param_type)
            if not type_ok:
                errors.append(
                    {
                        "field": name,
                        "code": "invalid_type",
                        "message": f"Parameter '{name}' expects {param_type}, got {type(value).__name__}",
                    }
                )

        return errors

    def check_rules(
        self,
        action_type: ActionType,
        obj: Object,
        *,
        tenant_id: str = "",
        actor: str = "",
    ) -> list[dict[str, str]]:
        """
        ONT-F-027: Check pre-condition rules against the target object.

        Supported rule types:
          - status_check: object.properties[field] == value
          - field_exists:  required field is present in object.properties
          - field_value:   object.properties[field] == expected value
          - permission_check: caller has the required_permission

        Returns:
            List of violation dicts. Empty list means all rules passed.
        """
        violations: list[dict[str, str]] = []
        rules: list[dict[str, Any]] = action_type.rules or []

        for rule in rules:
            rule_type = rule.get("type", "")
            handler = _RULE_HANDLERS.get(rule_type)
            if handler is None:
                violations.append(
                    {
                        "code": "unknown_rule",
                        "message": f"Unknown rule type '{rule_type}'",
                    }
                )
                continue

            result = handler(
                rule=rule,
                obj=obj,
                action_type=action_type,
                tenant_id=tenant_id,
                actor=actor,
                permission_checker=self.permission_checker,
            )
            if result is not None:
                violations.append(result)

        return violations

    def execute_side_effects(
        self,
        action_type: ActionType,
        obj: Object,
        changes: dict[str, Any],
        *,
        tenant_id: str = "",
        actor: str = "",
    ) -> list[str]:
        """
        ONT-F-027: Execute post-action side effects.

        Supported side effect types:
          - notification: write a notification event to the application log
          - webhook: POST to a URL via httpx
          - audit_log: write to AuditLog model
          - field_update: update additional object properties

        Returns:
            List of side effect type names that were executed.
        """
        # VOY-ARCH-LAW-00: the chain carries its named actor into every
        # receipt sink — an unnamed actor raises here, before any side effect
        # runs (and is never absorbed by a handler's error log below).
        require_actor(actor)
        executed: list[str] = []
        effects: list[dict[str, Any]] = action_type.side_effects or []

        for effect in effects:
            effect_type = effect.get("type", "")
            handler = _SIDE_EFFECT_HANDLERS.get(effect_type)
            if handler is None:
                logger.warning("Unknown side effect type '%s', skipping", effect_type)
                continue

            try:
                handler(
                    effect=effect,
                    action_type=action_type,
                    obj=obj,
                    changes=changes,
                    tenant_id=tenant_id,
                    actor=actor,
                )
                executed.append(effect_type)
            except ActorRequiredError:
                # A programming error (unnamed actor) is never absorbed as a
                # "failed side effect" — it fails loudly (VOY-ARCH-LAW-00).
                raise
            except Exception:
                logger.exception(
                    "Side effect '%s' failed for action %s", effect_type, action_type.id
                )

        return executed

    def undo(
        self,
        tenant_id: str,
        action_id: str,
    ) -> UndoResult:
        """
        ONT-F-028: Undo a previously executed action.

        Only works if the action type is undoable and the execution
        record is in 'success' status.

        Args:
            tenant_id: Tenant identifier for isolation.
            action_id: UUID of the ActionExecution to undo.

        Returns:
            UndoResult with success flag and reverted field names.
        """
        try:
            execution = ActionExecution.objects.get(
                tenant_id=tenant_id,
                id=action_id,
            )
        except ActionExecution.DoesNotExist:
            return UndoResult(
                success=False,
                errors=[{"code": "not_found", "message": "Action execution not found"}],
            )

        if execution.status == ActionExecution.STATUS_UNDONE:
            return UndoResult(
                success=False,
                action_id=action_id,
                errors=[
                    {
                        "code": "already_undone",
                        "message": "Action has already been undone",
                    }
                ],
            )

        if execution.status != ActionExecution.STATUS_SUCCESS:
            return UndoResult(
                success=False,
                action_id=action_id,
                errors=[
                    {
                        "code": "invalid_status",
                        "message": f"Cannot undo execution with status '{execution.status}'",
                    }
                ],
            )

        action_type = execution.action_type
        if not action_type.undoable:
            return UndoResult(
                success=False,
                action_id=action_id,
                errors=[
                    {
                        "code": "not_undoable",
                        "message": "This action type does not support undo",
                    }
                ],
            )

        # Apply undo rules
        reverted_fields: list[str] = []
        undo_rules: list[dict[str, Any]] = action_type.undo_rules or []
        obj = execution.target_object

        with transaction.atomic():
            for rule in undo_rules:
                rule_type = rule.get("type", "")
                handler = _UNDO_HANDLERS.get(rule_type)
                if handler is None:
                    logger.warning("Unknown undo rule type '%s', skipping", rule_type)
                    continue

                reverted = handler(
                    rule=rule,
                    obj=obj,
                    execution=execution,
                )
                reverted_fields.extend(reverted)

            # If no explicit undo rules, fall back to full property revert
            if not undo_rules:
                reverted_fields = full_revert(obj, execution)

            obj.version += 1
            obj.save(update_fields=["properties", "version", "updated_at"])

            execution.status = ActionExecution.STATUS_UNDONE
            execution.save(update_fields=["status", "updated_at"])

        logger.info(
            "Undone action execution %s on %s/%s (reverted: %s)",
            action_id,
            tenant_id,
            execution.target_object_id,  # type: ignore[attr-defined]
            reverted_fields,
        )

        return UndoResult(
            success=True,
            action_id=action_id,
            object_id=str(execution.target_object_id),  # type: ignore[attr-defined]
            reverted_fields=reverted_fields,
        )

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _load_action_type(
        tenant_id: str,
        action_type_id: str,
    ) -> tuple[ActionType | None, dict[str, str] | None]:
        """Load an active ActionType or return an error dict."""
        try:
            at = ActionType.objects.get(
                tenant_id=tenant_id,
                id=action_type_id,
                deleted_at__isnull=True,
            )
        except ActionType.DoesNotExist:
            return None, {"code": "not_found", "message": "ActionType not found"}
        if at.status != ActionType.STATUS_ACTIVE:
            return None, {
                "code": "inactive",
                "message": f"ActionType status is '{at.status}'",
            }
        return at, None

    @staticmethod
    def _load_object(
        tenant_id: str,
        object_id: str,
    ) -> tuple[Object | None, dict[str, str] | None]:
        """Load an Object or return an error dict."""
        try:
            obj = Object.objects.get(
                tenant_id=tenant_id,
                id=object_id,
                deleted_at__isnull=True,
            )
        except Object.DoesNotExist:
            return None, {"code": "not_found", "message": "Target object not found"}
        return obj, None

    def _commit_execution(
        self,
        tenant_id: str,
        action_type: ActionType,
        obj: Object,
        params: dict[str, Any],
        *,
        actor: str = "",
    ) -> ActionResult:
        """Snapshot previous state, apply changes, run side effects, record.

        VOY-ARCH-LAW-00: the recorded ``ActionExecution.actor`` is exactly
        what the caller named at the source — an unnamed actor raises
        (:class:`ActorRequiredError`), never an invented identity.
        """
        actor = require_actor(actor)
        with transaction.atomic():
            previous_values = dict(obj.properties)
            changes = apply_params_to_object(obj, params)
            obj.version += 1
            obj.save(update_fields=["properties", "version", "updated_at"])

            side_effects_run = self.execute_side_effects(
                action_type,
                obj,
                changes,
                tenant_id=tenant_id,
                actor=actor,
            )

            execution = ActionExecution.objects.create(
                tenant_id=tenant_id,
                action_type=action_type,
                target_object=obj,
                params=params,
                previous_values=previous_values,
                changes=changes,
                status=ActionExecution.STATUS_SUCCESS,
                actor=actor,
            )

        logger.info(
            "Executed action %s on %s/%s (execution=%s)",
            action_type.name,
            tenant_id,
            str(obj.id),
            execution.id,
        )
        return ActionResult(
            success=True,
            action_id=str(execution.id),
            object_id=str(obj.id),
            changes=changes,
            side_effects_executed=side_effects_run,
        )

    @staticmethod
    def _request_approval(
        tenant_id: str,
        action_type: ActionType,
        object_id: str,
        params: dict[str, Any],
        *,
        actor: str = "",
    ) -> ActionResult:
        """
        Create an approval request instead of executing the action.

        Returns an ActionResult with ``success=False`` and metadata about
        the created approval request so the caller knows execution is
        deferred pending approval.
        """
        from apps.approvals.services import ApprovalService

        # VOY-ARCH-LAW-00: the approval item's requester is exactly what the
        # caller named at the source — an empty actor raises (never
        # `or "system"`): an unattributed approval request forges receipts.
        actor = require_actor(actor)

        approval = ApprovalService.request_action_approval(
            tenant_id=tenant_id,
            # VOY-ARCH-LAW-00 (P0-F reported, lead-fixed): the approval is for
            # acting on THIS action type — the realm is the resource's stated
            # claim (cf. `realm=run.realm` / `realm=dataset.realm`), never an
            # invented default.
            realm=action_type.realm,
            action_type_id=str(action_type.id),
            action_type_name=action_type.name,
            object_id=object_id,
            requester_id=actor,
            params=params,
        )

        logger.info(
            "Action '%s' requires approval — created request %s",
            action_type.name,
            approval.id,
        )

        return ActionResult(
            success=False,
            action_id=str(action_type.id),
            object_id=object_id,
            errors=[
                {
                    "code": "approval_required",
                    "message": (
                        f"Action '{action_type.name}' requires approval before execution. "
                        f"Approval request {approval.id} has been created."
                    ),
                    "approval_request_id": str(approval.id),
                    "approval_status": approval.status,
                }
            ],
        )
