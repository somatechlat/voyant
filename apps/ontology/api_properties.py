"""Ontology API — Shared Properties and Value Types endpoints.

Endpoint functions moved verbatim from apps/ontology/api.py.
"""

from __future__ import annotations

from ninja.errors import HttpError

from apps.core.middleware import get_tenant_id
from apps.core.security.auth import require_permission
from apps.ontology.api_router import ontology_router
from apps.ontology.models import SharedProperty, ValueType
from apps.ontology.schemas import (
    CreateSharedPropertyIn,
    CreateValueTypeIn,
    SharedPropertyOut,
    UpdateSharedPropertyIn,
    UpdateValueTypeIn,
    ValueTypeOut,
)

# ── Shared Properties ────────────────────────────────────────────────────────


@ontology_router.get("/shared-properties", response=list[SharedPropertyOut])
def list_shared_properties(request):
    """List all shared properties."""
    tenant_id = get_tenant_id(request)
    props = SharedProperty.objects.filter(tenant_id=tenant_id, deleted_at__isnull=True)
    return [
        SharedPropertyOut(
            id=str(p.id),
            name=p.name,
            property_type=p.property_type,
            description=p.description,
            used_by_count=p.used_by_types.count(),
            tenant_id=p.tenant_id,
        )
        for p in props
    ]


@ontology_router.post(
    "/shared-properties",
    response=SharedPropertyOut,
    auth=require_permission("write:ontology"),
)
def create_shared_property(request, payload: CreateSharedPropertyIn):
    """Create a new shared property."""
    tenant_id = get_tenant_id(request)
    prop = SharedProperty.objects.create(
        tenant_id=tenant_id,
        name=payload.name,
        property_type=payload.property_type,
        description=payload.description,
        default_value=payload.default_value,
        validation_rules=payload.validation_rules,
    )
    return SharedPropertyOut(
        id=str(prop.id),
        name=prop.name,
        property_type=prop.property_type,
        description=prop.description,
        tenant_id=prop.tenant_id,
    )


# ── Value Types ──────────────────────────────────────────────────────────────


@ontology_router.get("/value-types", response=list[ValueTypeOut])
def list_value_types(request):
    """List all value types."""
    tenant_id = get_tenant_id(request)
    vts = ValueType.objects.filter(tenant_id=tenant_id, deleted_at__isnull=True)
    return [
        ValueTypeOut(
            id=str(v.id),
            name=v.name,
            base_type=v.base_type,
            version=v.version,
            constraints=v.constraints,
            is_system=v.is_system,
            tenant_id=v.tenant_id,
        )
        for v in vts
    ]


@ontology_router.post(
    "/value-types", response=ValueTypeOut, auth=require_permission("write:ontology")
)
def create_value_type(request, payload: CreateValueTypeIn):
    """Create a new value type."""
    tenant_id = get_tenant_id(request)
    vt = ValueType.objects.create(
        tenant_id=tenant_id,
        name=payload.name,
        base_type=payload.base_type,
        description=payload.description,
        constraints=payload.constraints,
    )
    return ValueTypeOut(
        id=str(vt.id),
        name=vt.name,
        base_type=vt.base_type,
        version=vt.version,
        constraints=vt.constraints,
        tenant_id=vt.tenant_id,
    )


# ── Shared Properties: GET(id) / PUT / DELETE ────────────────────────────────


@ontology_router.get("/shared-properties/{prop_id}")
def get_shared_property(request, prop_id: str):
    """Get a single shared property by ID."""
    tenant_id = get_tenant_id(request)
    sp = SharedProperty.objects.filter(
        tenant_id=tenant_id, id=prop_id, deleted_at__isnull=True
    ).first()
    if not sp:
        raise HttpError(404, "Shared property not found")
    return {
        "id": str(sp.id),
        "name": sp.name,
        "property_type": sp.property_type,
        "description": sp.description,
        "default_value": sp.default_value,
        "validation_rules": sp.validation_rules,
        "used_by_types": [str(t.id) for t in sp.used_by_types.all()],
        "tenant_id": sp.tenant_id,
        "created_at": sp.created_at.isoformat(),
    }


@ontology_router.put(
    "/shared-properties/{prop_id}", auth=require_permission("write:ontology")
)
def update_shared_property(request, prop_id: str, payload: UpdateSharedPropertyIn):
    """Update an existing shared property."""
    tenant_id = get_tenant_id(request)
    sp = SharedProperty.objects.filter(
        tenant_id=tenant_id, id=prop_id, deleted_at__isnull=True
    ).first()
    if not sp:
        raise HttpError(404, "Shared property not found")
    if payload.name is not None:
        sp.name = payload.name
    if payload.property_type is not None:
        sp.property_type = payload.property_type
    if payload.description is not None:
        sp.description = payload.description
    if payload.default_value is not None:
        sp.default_value = payload.default_value
    if payload.validation_rules is not None:
        sp.validation_rules = payload.validation_rules
    sp.save()
    return {
        "id": str(sp.id),
        "name": sp.name,
        "property_type": sp.property_type,
        "description": sp.description,
        "tenant_id": sp.tenant_id,
    }


@ontology_router.delete(
    "/shared-properties/{prop_id}", auth=require_permission("write:ontology")
)
def delete_shared_property(request, prop_id: str):
    """Soft-delete a shared property."""
    tenant_id = get_tenant_id(request)
    sp = SharedProperty.objects.filter(
        tenant_id=tenant_id, id=prop_id, deleted_at__isnull=True
    ).first()
    if not sp:
        raise HttpError(404, "Shared property not found")
    from django.utils import timezone

    sp.deleted_at = timezone.now()
    sp.save(update_fields=["deleted_at", "updated_at"])
    return {"status": "deleted", "id": prop_id}


# ── Value Types: GET(id) / PUT / DELETE ──────────────────────────────────────


@ontology_router.get("/value-types/{vt_id}")
def get_value_type(request, vt_id: str):
    """Get a single value type by ID."""
    tenant_id = get_tenant_id(request)
    vt = ValueType.objects.filter(
        tenant_id=tenant_id, id=vt_id, deleted_at__isnull=True
    ).first()
    if not vt:
        raise HttpError(404, "Value type not found")
    return {
        "id": str(vt.id),
        "name": vt.name,
        "base_type": vt.base_type,
        "version": vt.version,
        "constraints": vt.constraints,
        "is_system": vt.is_system,
        "tenant_id": vt.tenant_id,
        "created_at": vt.created_at.isoformat(),
    }


@ontology_router.put("/value-types/{vt_id}", auth=require_permission("write:ontology"))
def update_value_type(request, vt_id: str, payload: UpdateValueTypeIn):
    """Update an existing value type."""
    tenant_id = get_tenant_id(request)
    vt = ValueType.objects.filter(
        tenant_id=tenant_id, id=vt_id, deleted_at__isnull=True
    ).first()
    if not vt:
        raise HttpError(404, "Value type not found")
    if vt.is_system:
        raise HttpError(400, "Cannot modify system value types")
    if payload.name is not None:
        vt.name = payload.name
    if payload.description is not None:
        vt.description = payload.description
    if payload.base_type is not None:
        vt.base_type = payload.base_type
    if payload.constraints is not None:
        vt.constraints = payload.constraints
    vt.version += 1
    vt.save()
    return {
        "id": str(vt.id),
        "name": vt.name,
        "base_type": vt.base_type,
        "version": vt.version,
        "constraints": vt.constraints,
        "tenant_id": vt.tenant_id,
    }


@ontology_router.delete(
    "/value-types/{vt_id}", auth=require_permission("write:ontology")
)
def delete_value_type(request, vt_id: str):
    """Soft-delete a value type."""
    tenant_id = get_tenant_id(request)
    vt = ValueType.objects.filter(
        tenant_id=tenant_id, id=vt_id, deleted_at__isnull=True
    ).first()
    if not vt:
        raise HttpError(404, "Value type not found")
    if vt.is_system:
        raise HttpError(400, "Cannot delete system value types")
    from django.utils import timezone

    vt.deleted_at = timezone.now()
    vt.save(update_fields=["deleted_at", "updated_at"])
    return {"status": "deleted", "id": vt_id}
