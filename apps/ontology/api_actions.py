"""Ontology API — Action Types and Functions endpoints.

Endpoint functions moved verbatim from apps/ontology/api.py.
"""

from __future__ import annotations

from ninja.errors import HttpError

from apps.core.middleware import get_tenant_id
from apps.core.security.auth import require_permission
from apps.ontology.api_router import ontology_router
from apps.ontology.models import ActionType, Function, ObjectType
from apps.ontology.schemas import (
    ActionTypeOut,
    CreateActionTypeIn,
    CreateFunctionIn,
    FunctionOut,
    UpdateActionTypeIn,
    UpdateFunctionIn,
)

# ── Action Types ─────────────────────────────────────────────────────────────


@ontology_router.get("/actions", response=list[ActionTypeOut])
def list_action_types(request, status: str | None = None):
    """List all action types."""
    tenant_id = get_tenant_id(request)
    qs = ActionType.objects.filter(tenant_id=tenant_id, deleted_at__isnull=True)
    if status:
        qs = qs.filter(status=status)
    return [
        ActionTypeOut(
            id=str(a.id),
            name=a.name,
            description=a.description,
            status=a.status,
            version=a.version,
            target_object_type=(
                str(a.target_object_type_id) if a.target_object_type_id else None  # type: ignore[attr-defined]
            ),
            parameters=a.parameters,
            rules=a.rules,
            side_effects=a.side_effects,
            undoable=a.undoable,
            tenant_id=a.tenant_id,
        )
        for a in qs
    ]


@ontology_router.post(
    "/actions", response=ActionTypeOut, auth=require_permission("write:ontology")
)
def create_action_type(request, payload: CreateActionTypeIn):
    """Create a new action type."""
    tenant_id = get_tenant_id(request)
    target_ot = None
    if payload.target_object_type_id:
        target_ot = ObjectType.objects.filter(id=payload.target_object_type_id).first()
        if not target_ot:
            raise HttpError(404, "Target object type not found")

    action = ActionType.objects.create(
        tenant_id=tenant_id,
        name=payload.name,
        description=payload.description,
        target_object_type=target_ot,
        parameters=payload.parameters,
        rules=payload.rules,
        side_effects=payload.side_effects,
        undoable=payload.undoable,
        required_permission=payload.required_permission,
    )
    return ActionTypeOut(
        id=str(action.id),
        name=action.name,
        description=action.description,
        status=action.status,
        version=action.version,
        target_object_type=(
            str(action.target_object_type_id) if action.target_object_type_id else None  # type: ignore[attr-defined]
        ),
        parameters=action.parameters,
        rules=action.rules,
        side_effects=action.side_effects,
        undoable=action.undoable,
        tenant_id=action.tenant_id,
    )


# ── Functions ────────────────────────────────────────────────────────────────


@ontology_router.get("/functions", response=list[FunctionOut])
def list_functions(request, status: str | None = None):
    """List all functions."""
    tenant_id = get_tenant_id(request)
    qs = Function.objects.filter(tenant_id=tenant_id, deleted_at__isnull=True)
    if status:
        qs = qs.filter(status=status)
    return [
        FunctionOut(
            id=str(f.id),
            name=f.name,
            description=f.description,
            status=f.status,
            version=f.version,
            language=f.language,
            entry_point=f.entry_point,
            attached_to_type=(
                str(f.attached_to_type_id) if f.attached_to_type_id else None  # type: ignore[attr-defined]
            ),
            attached_to_action=(
                str(f.attached_to_action_id) if f.attached_to_action_id else None  # type: ignore[attr-defined]
            ),
            tenant_id=f.tenant_id,
        )
        for f in qs
    ]


@ontology_router.post(
    "/functions", response=FunctionOut, auth=require_permission("write:ontology")
)
def create_function(request, payload: CreateFunctionIn):
    """Create a new function."""
    tenant_id = get_tenant_id(request)
    func = Function.objects.create(
        tenant_id=tenant_id,
        name=payload.name,
        description=payload.description,
        language=payload.language,
        source_code=payload.source_code,
        entry_point=payload.entry_point,
        input_schema=payload.input_schema,
        output_schema=payload.output_schema,
        attached_to_type_id=payload.attached_to_type_id,
        attached_to_action_id=payload.attached_to_action_id,
        timeout_seconds=payload.timeout_seconds,
        memory_limit_mb=payload.memory_limit_mb,
    )
    return FunctionOut(
        id=str(func.id),
        name=func.name,
        description=func.description,
        status=func.status,
        version=func.version,
        language=func.language,
        entry_point=func.entry_point,
        attached_to_type=(
            str(func.attached_to_type_id) if func.attached_to_type_id else None  # type: ignore[attr-defined]
        ),
        attached_to_action=(
            str(func.attached_to_action_id) if func.attached_to_action_id else None  # type: ignore[attr-defined]
        ),
        tenant_id=func.tenant_id,
    )


# ── Action Types: GET(id) / PUT / DELETE ─────────────────────────────────────


@ontology_router.get("/actions/{action_id}")
def get_action_type(request, action_id: str):
    """Get a single action type by ID."""
    tenant_id = get_tenant_id(request)
    at = ActionType.objects.filter(
        tenant_id=tenant_id, id=action_id, deleted_at__isnull=True
    ).first()
    if not at:
        raise HttpError(404, "Action type not found")
    return {
        "id": str(at.id),
        "name": at.name,
        "description": at.description,
        "status": at.status,
        "version": at.version,
        "target_object_type": (
            str(at.target_object_type_id) if at.target_object_type_id else None  # type: ignore[attr-defined]
        ),
        "parameters": at.parameters,
        "rules": at.rules,
        "side_effects": at.side_effects,
        "undoable": at.undoable,
        "undo_rules": at.undo_rules,
        "required_permission": at.required_permission,
        "tenant_id": at.tenant_id,
        "created_at": at.created_at.isoformat(),
    }


@ontology_router.put("/actions/{action_id}", auth=require_permission("write:ontology"))
def update_action_type(request, action_id: str, payload: UpdateActionTypeIn):
    """Update an existing action type."""
    tenant_id = get_tenant_id(request)
    at = ActionType.objects.filter(
        tenant_id=tenant_id, id=action_id, deleted_at__isnull=True
    ).first()
    if not at:
        raise HttpError(404, "Action type not found")
    if payload.name is not None:
        at.name = payload.name
    if payload.description is not None:
        at.description = payload.description
    if payload.status is not None:
        at.status = payload.status
    if payload.target_object_type_id is not None:
        ot = ObjectType.objects.filter(id=payload.target_object_type_id).first()
        if not ot:
            raise HttpError(404, "Target object type not found")
        at.target_object_type = ot
    if payload.parameters is not None:
        at.parameters = payload.parameters
    if payload.rules is not None:
        at.rules = payload.rules
    if payload.side_effects is not None:
        at.side_effects = payload.side_effects
    if payload.undoable is not None:
        at.undoable = payload.undoable
    if payload.required_permission is not None:
        at.required_permission = payload.required_permission
    at.version += 1
    at.save()
    return {
        "id": str(at.id),
        "name": at.name,
        "description": at.description,
        "status": at.status,
        "version": at.version,
        "tenant_id": at.tenant_id,
    }


@ontology_router.delete(
    "/actions/{action_id}", auth=require_permission("write:ontology")
)
def delete_action_type(request, action_id: str):
    """Soft-delete an action type."""
    tenant_id = get_tenant_id(request)
    at = ActionType.objects.filter(
        tenant_id=tenant_id, id=action_id, deleted_at__isnull=True
    ).first()
    if not at:
        raise HttpError(404, "Action type not found")
    from django.utils import timezone

    at.deleted_at = timezone.now()
    at.save(update_fields=["deleted_at", "updated_at"])
    return {"status": "deleted", "id": action_id}


# ── Functions: GET(id) / PUT / DELETE ────────────────────────────────────────


@ontology_router.get("/functions/{func_id}")
def get_function(request, func_id: str):
    """Get a single function by ID."""
    tenant_id = get_tenant_id(request)
    fn = Function.objects.filter(
        tenant_id=tenant_id, id=func_id, deleted_at__isnull=True
    ).first()
    if not fn:
        raise HttpError(404, "Function not found")
    return {
        "id": str(fn.id),
        "name": fn.name,
        "description": fn.description,
        "status": fn.status,
        "version": fn.version,
        "language": fn.language,
        "source_code": fn.source_code,
        "entry_point": fn.entry_point,
        "input_schema": fn.input_schema,
        "output_schema": fn.output_schema,
        "attached_to_type": (
            str(fn.attached_to_type_id) if fn.attached_to_type_id else None  # type: ignore[attr-defined]
        ),
        "attached_to_action": (
            str(fn.attached_to_action_id) if fn.attached_to_action_id else None  # type: ignore[attr-defined]
        ),
        "timeout_seconds": fn.timeout_seconds,
        "memory_limit_mb": fn.memory_limit_mb,
        "tenant_id": fn.tenant_id,
        "created_at": fn.created_at.isoformat(),
    }


@ontology_router.put("/functions/{func_id}", auth=require_permission("write:ontology"))
def update_function(request, func_id: str, payload: UpdateFunctionIn):
    """Update an existing function."""
    tenant_id = get_tenant_id(request)
    fn = Function.objects.filter(
        tenant_id=tenant_id, id=func_id, deleted_at__isnull=True
    ).first()
    if not fn:
        raise HttpError(404, "Function not found")
    if payload.name is not None:
        fn.name = payload.name
    if payload.description is not None:
        fn.description = payload.description
    if payload.status is not None:
        fn.status = payload.status
    if payload.language is not None:
        fn.language = payload.language
    if payload.source_code is not None:
        fn.source_code = payload.source_code
    if payload.entry_point is not None:
        fn.entry_point = payload.entry_point
    if payload.input_schema is not None:
        fn.input_schema = payload.input_schema
    if payload.output_schema is not None:
        fn.output_schema = payload.output_schema
    if payload.attached_to_type_id is not None:
        fn.attached_to_type_id = payload.attached_to_type_id or None  # type: ignore[attr-defined]
    if payload.attached_to_action_id is not None:
        fn.attached_to_action_id = payload.attached_to_action_id or None  # type: ignore[attr-defined]
    if payload.timeout_seconds is not None:
        fn.timeout_seconds = payload.timeout_seconds
    if payload.memory_limit_mb is not None:
        fn.memory_limit_mb = payload.memory_limit_mb
    fn.version += 1
    fn.save()
    return {
        "id": str(fn.id),
        "name": fn.name,
        "description": fn.description,
        "status": fn.status,
        "version": fn.version,
        "language": fn.language,
        "tenant_id": fn.tenant_id,
    }


@ontology_router.delete(
    "/functions/{func_id}", auth=require_permission("write:ontology")
)
def delete_function(request, func_id: str):
    """Soft-delete a function."""
    tenant_id = get_tenant_id(request)
    fn = Function.objects.filter(
        tenant_id=tenant_id, id=func_id, deleted_at__isnull=True
    ).first()
    if not fn:
        raise HttpError(404, "Function not found")
    from django.utils import timezone

    fn.deleted_at = timezone.now()
    fn.save(update_fields=["deleted_at", "updated_at"])
    return {"status": "deleted", "id": func_id}
