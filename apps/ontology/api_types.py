"""Ontology API — Object Types, Interfaces and Struct Types endpoints.

Endpoint functions moved verbatim from apps/ontology/api.py.
"""

from __future__ import annotations

from ninja.errors import HttpError

from apps.core.middleware import get_tenant_id
from apps.core.security.auth import require_permission
from apps.ontology.api_router import ontology_router
from apps.ontology.models import Interface, Object, Property, StructType
from apps.ontology.schemas import (
    CreateInterfaceIn,
    CreateObjectTypeIn,
    CreateStructTypeIn,
    InterfaceOut,
    ObjectTypeOut,
    StructTypeOut,
    UpdateInterfaceIn,
    UpdateObjectTypeIn,
    UpdateStructTypeIn,
)

# ── Object Types ─────────────────────────────────────────────────────────────


@ontology_router.get("/types", response=list[ObjectTypeOut])
def list_object_types(request, include_deleted: bool = False):
    """List all object types for the current tenant."""
    from apps.ontology.services import ObjectTypeService

    tenant_id = get_tenant_id(request)
    types = ObjectTypeService.list(tenant_id, include_deleted=include_deleted)
    result = []
    for ot in types:
        prop_count = Property.objects.filter(object_type=ot).count()
        instance_count = Object.objects.filter(
            object_type=ot, deleted_at__isnull=True
        ).count()
        result.append(
            ObjectTypeOut(
                id=str(ot.id),
                name=ot.name,
                description=ot.description,
                version=ot.version,
                property_count=prop_count,
                instance_count=instance_count,
                tenant_id=ot.tenant_id,
                created_at=ot.created_at.isoformat(),
            )
        )
    return result


@ontology_router.post(
    "/types", response=ObjectTypeOut, auth=require_permission("write:ontology")
)
def create_object_type(request, payload: CreateObjectTypeIn):
    """Create a new object type."""
    from apps.ontology.services import ObjectTypeService

    tenant_id = get_tenant_id(request)
    try:
        ot = ObjectTypeService.create(tenant_id, payload.name, payload.description)  # type: ignore[reportCallIssue]
        return ObjectTypeOut(
            id=str(ot.id),
            name=ot.name,
            description=ot.description,
            version=ot.version,
            property_count=0,
            instance_count=0,
            tenant_id=ot.tenant_id,
            created_at=ot.created_at.isoformat(),
        )
    except Exception as exc:
        raise HttpError(400, str(exc))


@ontology_router.get("/types/{type_id}")
def get_object_type(request, type_id: str):
    """Get object type with its properties."""
    from apps.ontology.services import ObjectTypeService

    tenant_id = get_tenant_id(request)
    try:
        ot = ObjectTypeService.get(tenant_id, type_id)
    except Exception:
        raise HttpError(404, "Object type not found")

    props = Property.objects.filter(object_type=ot)
    return {
        "id": str(ot.id),
        "name": ot.name,
        "description": ot.description,
        "version": ot.version,
        "tenant_id": ot.tenant_id,
        "properties": [
            {
                "id": str(p.id),
                "name": p.name,
                "property_type": p.property_type,
                "required": p.required,
                "default_value": p.default_value,
                "validation_rules": p.validation_rules,
            }
            for p in props
        ],
    }


# ── Interfaces ───────────────────────────────────────────────────────────────


@ontology_router.get("/interfaces", response=list[InterfaceOut])
def list_interfaces(request):
    """List all interfaces."""
    tenant_id = get_tenant_id(request)
    ifaces = Interface.objects.filter(tenant_id=tenant_id, deleted_at__isnull=True)
    return [
        InterfaceOut(
            id=str(i.id),
            name=i.name,
            description=i.description,
            version=i.version,
            required_properties=i.required_properties,
            optional_properties=i.optional_properties,
            implementing_count=i.implementing_types.count(),
            tenant_id=i.tenant_id,
        )
        for i in ifaces
    ]


@ontology_router.post(
    "/interfaces", response=InterfaceOut, auth=require_permission("write:ontology")
)
def create_interface(request, payload: CreateInterfaceIn):
    """Create a new interface."""
    tenant_id = get_tenant_id(request)
    iface = Interface.objects.create(
        tenant_id=tenant_id,
        name=payload.name,
        description=payload.description,
        required_properties=payload.required_properties,
        optional_properties=payload.optional_properties,
    )
    return InterfaceOut(
        id=str(iface.id),
        name=iface.name,
        description=iface.description,
        version=iface.version,
        required_properties=iface.required_properties,
        optional_properties=iface.optional_properties,
        tenant_id=iface.tenant_id,
    )


# ── Struct Types ─────────────────────────────────────────────────────────────


@ontology_router.get("/structs", response=list[StructTypeOut])
def list_struct_types(request):
    """List all struct types."""
    tenant_id = get_tenant_id(request)
    structs = StructType.objects.filter(tenant_id=tenant_id, deleted_at__isnull=True)
    return [
        StructTypeOut(
            id=str(s.id),
            name=s.name,
            description=s.description,
            version=s.version,
            fields=s.fields,
            tenant_id=s.tenant_id,
        )
        for s in structs
    ]


@ontology_router.post(
    "/structs", response=StructTypeOut, auth=require_permission("write:ontology")
)
def create_struct_type(request, payload: CreateStructTypeIn):
    """Create a new struct type."""
    tenant_id = get_tenant_id(request)
    struct = StructType.objects.create(
        tenant_id=tenant_id,
        name=payload.name,
        description=payload.description,
        fields=payload.fields,
    )
    return StructTypeOut(
        id=str(struct.id),
        name=struct.name,
        description=struct.description,
        version=struct.version,
        fields=struct.fields,
        tenant_id=struct.tenant_id,
    )


# ── Object Types: GET / PUT / DELETE ─────────────────────────────────────────


@ontology_router.put("/types/{type_id}", auth=require_permission("write:ontology"))
def update_object_type(request, type_id: str, payload: UpdateObjectTypeIn):
    """Update an existing object type."""
    from apps.ontology.services import ObjectTypeService

    tenant_id = get_tenant_id(request)
    try:
        ot = ObjectTypeService.update(
            tenant_id,
            type_id,
            name=payload.name,
            description=payload.description,
            properties=payload.properties,
        )
        return {
            "id": str(ot.id),
            "name": ot.name,
            "description": ot.description,
            "version": ot.version,
            "tenant_id": ot.tenant_id,
        }
    except Exception as exc:
        raise HttpError(400, str(exc))


@ontology_router.delete("/types/{type_id}", auth=require_permission("write:ontology"))
def delete_object_type(request, type_id: str):
    """Soft-delete an object type."""
    from apps.ontology.services import ObjectTypeService

    tenant_id = get_tenant_id(request)
    try:
        ObjectTypeService.soft_delete(tenant_id, type_id)
        return {"status": "deleted", "id": type_id}
    except Exception as exc:
        raise HttpError(400, str(exc))


# ── Interfaces: GET(id) / PUT / DELETE ───────────────────────────────────────


@ontology_router.get("/interfaces/{iface_id}")
def get_interface(request, iface_id: str):
    """Get a single interface by ID."""
    tenant_id = get_tenant_id(request)
    iface = Interface.objects.filter(
        tenant_id=tenant_id, id=iface_id, deleted_at__isnull=True
    ).first()
    if not iface:
        raise HttpError(404, "Interface not found")
    return {
        "id": str(iface.id),
        "name": iface.name,
        "description": iface.description,
        "version": iface.version,
        "required_properties": iface.required_properties,
        "optional_properties": iface.optional_properties,
        "implementing_types": [str(t.id) for t in iface.implementing_types.all()],
        "tenant_id": iface.tenant_id,
        "created_at": iface.created_at.isoformat(),
    }


@ontology_router.put(
    "/interfaces/{iface_id}", auth=require_permission("write:ontology")
)
def update_interface(request, iface_id: str, payload: UpdateInterfaceIn):
    """Update an existing interface."""
    tenant_id = get_tenant_id(request)
    iface = Interface.objects.filter(
        tenant_id=tenant_id, id=iface_id, deleted_at__isnull=True
    ).first()
    if not iface:
        raise HttpError(404, "Interface not found")
    if payload.name is not None:
        iface.name = payload.name
    if payload.description is not None:
        iface.description = payload.description
    if payload.required_properties is not None:
        iface.required_properties = payload.required_properties
    if payload.optional_properties is not None:
        iface.optional_properties = payload.optional_properties
    iface.version += 1
    iface.save()
    return {
        "id": str(iface.id),
        "name": iface.name,
        "description": iface.description,
        "version": iface.version,
        "tenant_id": iface.tenant_id,
    }


@ontology_router.delete(
    "/interfaces/{iface_id}", auth=require_permission("write:ontology")
)
def delete_interface(request, iface_id: str):
    """Soft-delete an interface."""
    tenant_id = get_tenant_id(request)
    iface = Interface.objects.filter(
        tenant_id=tenant_id, id=iface_id, deleted_at__isnull=True
    ).first()
    if not iface:
        raise HttpError(404, "Interface not found")
    from django.utils import timezone

    iface.deleted_at = timezone.now()
    iface.save(update_fields=["deleted_at", "updated_at"])
    return {"status": "deleted", "id": iface_id}


# ── Struct Types: GET(id) / PUT / DELETE ─────────────────────────────────────


@ontology_router.get("/structs/{struct_id}")
def get_struct_type(request, struct_id: str):
    """Get a single struct type by ID."""
    tenant_id = get_tenant_id(request)
    st = StructType.objects.filter(
        tenant_id=tenant_id, id=struct_id, deleted_at__isnull=True
    ).first()
    if not st:
        raise HttpError(404, "Struct type not found")
    return {
        "id": str(st.id),
        "name": st.name,
        "description": st.description,
        "version": st.version,
        "fields": st.fields,
        "tenant_id": st.tenant_id,
        "created_at": st.created_at.isoformat(),
    }


@ontology_router.put("/structs/{struct_id}", auth=require_permission("write:ontology"))
def update_struct_type(request, struct_id: str, payload: UpdateStructTypeIn):
    """Update an existing struct type."""
    tenant_id = get_tenant_id(request)
    st = StructType.objects.filter(
        tenant_id=tenant_id, id=struct_id, deleted_at__isnull=True
    ).first()
    if not st:
        raise HttpError(404, "Struct type not found")
    if payload.name is not None:
        st.name = payload.name
    if payload.description is not None:
        st.description = payload.description
    if payload.fields is not None:
        st.fields = payload.fields
    st.version += 1
    st.save()
    return {
        "id": str(st.id),
        "name": st.name,
        "description": st.description,
        "version": st.version,
        "fields": st.fields,
        "tenant_id": st.tenant_id,
    }


@ontology_router.delete(
    "/structs/{struct_id}", auth=require_permission("write:ontology")
)
def delete_struct_type(request, struct_id: str):
    """Soft-delete a struct type."""
    tenant_id = get_tenant_id(request)
    st = StructType.objects.filter(
        tenant_id=tenant_id, id=struct_id, deleted_at__isnull=True
    ).first()
    if not st:
        raise HttpError(404, "Struct type not found")
    from django.utils import timezone

    st.deleted_at = timezone.now()
    st.save(update_fields=["deleted_at", "updated_at"])
    return {"status": "deleted", "id": struct_id}
