"""Ontology API — Objects, Link Types, Links and Traversal endpoints.

Endpoint functions moved verbatim from apps/ontology/api.py.
"""

from __future__ import annotations

from ninja.errors import HttpError

from apps.core.middleware import get_tenant_id
from apps.core.security.auth import require_permission
from apps.ontology.api_router import ontology_router
from apps.ontology.models import Link
from apps.ontology.schemas import (
    BatchCreateIn,
    CreateLinkIn,
    CreateLinkTypeIn,
    CreateObjectIn,
    TraverseIn,
    UpdateLinkTypeIn,
    UpdateObjectIn,
    UpsertIn,
)

# ── Objects: CRUD + Batch + Upsert ───────────────────────────────────────────


def _principal(request) -> tuple[list[str], str]:
    """Caller roles + actor for the gated model-derived property read."""
    auth = getattr(request, "auth", None)
    return list(getattr(auth, "roles", None) or []), str(getattr(auth, "user_id", "") or "")


def _object_payload(request, obj) -> dict:
    from apps.ml_platform.binding_read import object_model_properties

    roles, actor = _principal(request)
    properties, model_properties = object_model_properties(obj, roles=roles, actor=actor)
    return {
        "id": str(obj.id),
        "object_type": str(obj.object_type_id),  # type: ignore[attr-defined]
        "object_type_name": obj.object_type.name,
        "properties": properties,
        "model_properties": model_properties,
        "version": obj.version,
        "tenant_id": obj.tenant_id,
        "created_at": obj.created_at.isoformat(),
    }


@ontology_router.get("/objects")
def list_objects(request, object_type_id: str | None = None, limit: int = 100):
    """List objects, optionally filtered by type."""
    from apps.ontology.services import ObjectService

    tenant_id = get_tenant_id(request)
    qs = ObjectService.list(tenant_id, object_type_id=object_type_id)[:limit]
    return [_object_payload(request, o) for o in qs]


@ontology_router.get("/objects/{object_id}")
def get_object(request, object_id: str):
    """Get a single object by ID."""
    from apps.ontology.services import ObjectService

    tenant_id = get_tenant_id(request)
    try:
        obj = ObjectService.get(tenant_id, object_id)
    except Exception:
        raise HttpError(404, "Object not found")
    return _object_payload(request, obj)


@ontology_router.post("/objects", auth=require_permission("write:ontology"))
def create_object(request, payload: CreateObjectIn):
    """Create a new object instance."""
    from apps.ontology.services import ObjectService

    tenant_id = get_tenant_id(request)
    try:
        obj = ObjectService.create(tenant_id, payload.object_type_id, payload.properties)
        return {
            "id": str(obj.id),
            "object_type": str(obj.object_type_id),  # type: ignore[attr-defined]
            "properties": obj.properties,
            "version": obj.version,
            "tenant_id": obj.tenant_id,
        }
    except Exception as exc:
        raise HttpError(400, str(exc))


@ontology_router.put("/objects/{object_id}", auth=require_permission("write:ontology"))
def update_object(request, object_id: str, payload: UpdateObjectIn):
    """Update an existing object."""
    from apps.ontology.services import ObjectService

    tenant_id = get_tenant_id(request)
    try:
        obj = ObjectService.update(
            tenant_id, object_id, payload.properties, version=payload.version
        )
        return {
            "id": str(obj.id),
            "object_type": str(obj.object_type_id),  # type: ignore[attr-defined]
            "properties": obj.properties,
            "version": obj.version,
            "tenant_id": obj.tenant_id,
        }
    except Exception as exc:
        raise HttpError(400, str(exc))


@ontology_router.delete("/objects/{object_id}", auth=require_permission("write:ontology"))
def delete_object(request, object_id: str):
    """Soft-delete an object."""
    from apps.ontology.services import ObjectService

    tenant_id = get_tenant_id(request)
    try:
        ObjectService.soft_delete(tenant_id, object_id)
        return {"status": "deleted", "id": object_id}
    except Exception as exc:
        raise HttpError(400, str(exc))


@ontology_router.post("/objects/batch", auth=require_permission("write:ontology"))
def batch_create_objects(request, payload: BatchCreateIn):
    """Batch create 1000+ objects."""
    from apps.ontology.services import ObjectService

    tenant_id = get_tenant_id(request)
    try:
        objects = ObjectService.batch_create(tenant_id, payload.object_type_id, payload.items)
        return {
            "created": len(objects),
            "ids": [str(o.id) for o in objects],
        }
    except Exception as exc:
        raise HttpError(400, str(exc))


@ontology_router.post("/objects/upsert", auth=require_permission("write:ontology"))
def upsert_objects(request, payload: UpsertIn):
    """Upsert objects by unique key property."""
    from apps.ontology.services import ObjectService

    tenant_id = get_tenant_id(request)
    try:
        objects = ObjectService.upsert(
            tenant_id, payload.object_type_id, payload.key_property, payload.items
        )
        return {
            "processed": len(objects),
            "ids": [str(o.id) for o in objects],
        }
    except Exception as exc:
        raise HttpError(400, str(exc))


# ── Link Types: CRUD ─────────────────────────────────────────────────────────


@ontology_router.get("/link-types")
def list_link_types(request):
    """List all link types."""
    from apps.ontology.services import LinkTypeService

    tenant_id = get_tenant_id(request)
    lts = LinkTypeService.list(tenant_id)
    return [
        {
            "id": str(lt.id),
            "name": lt.name,
            "description": lt.description,
            "source_object_type": str(lt.source_object_type_id),  # type: ignore[attr-defined]
            "source_object_type_name": lt.source_object_type.name,
            "target_object_type": str(lt.target_object_type_id),  # type: ignore[attr-defined]
            "target_object_type_name": lt.target_object_type.name,
            "cardinality": lt.cardinality,
            "properties_schema": lt.properties_schema,
            "inverse_name": lt.inverse_name,
            "instance_count": lt.instances.filter(deleted_at__isnull=True).count(),  # type: ignore[attr-defined]
            "tenant_id": lt.tenant_id,
        }
        for lt in lts
    ]


@ontology_router.get("/link-types/{lt_id}")
def get_link_type(request, lt_id: str):
    """Get a single link type by ID."""
    from apps.ontology.services import LinkTypeService

    tenant_id = get_tenant_id(request)
    try:
        lt = LinkTypeService.get(tenant_id, lt_id)
    except Exception:
        raise HttpError(404, "Link type not found")
    return {
        "id": str(lt.id),
        "name": lt.name,
        "description": lt.description,
        "source_object_type": str(lt.source_object_type_id),  # type: ignore[attr-defined]
        "target_object_type": str(lt.target_object_type_id),  # type: ignore[attr-defined]
        "cardinality": lt.cardinality,
        "properties_schema": lt.properties_schema,
        "inverse_name": lt.inverse_name,
        "tenant_id": lt.tenant_id,
        "created_at": lt.created_at.isoformat(),
    }


@ontology_router.post("/link-types", auth=require_permission("write:ontology"))
def create_link_type(request, payload: CreateLinkTypeIn):
    """Create a new link type."""
    from apps.ontology.services import LinkTypeService

    tenant_id = get_tenant_id(request)
    try:
        lt = LinkTypeService.create(
            tenant_id,
            name=payload.name,
            source_object_type_id=payload.source_object_type_id,
            target_object_type_id=payload.target_object_type_id,
            cardinality=payload.cardinality,
            description=payload.description,
            properties_schema=payload.properties_schema,
            inverse_name=payload.inverse_name,
        )
        return {
            "id": str(lt.id),
            "name": lt.name,
            "description": lt.description,
            "cardinality": lt.cardinality,
            "tenant_id": lt.tenant_id,
        }
    except Exception as exc:
        raise HttpError(400, str(exc))


@ontology_router.put("/link-types/{lt_id}", auth=require_permission("write:ontology"))
def update_link_type(request, lt_id: str, payload: UpdateLinkTypeIn):
    """Update an existing link type."""
    from apps.ontology.services import LinkTypeService

    tenant_id = get_tenant_id(request)
    try:
        lt = LinkTypeService.get(tenant_id, lt_id)
    except Exception:
        raise HttpError(404, "Link type not found")
    if payload.name is not None:
        lt.name = payload.name
    if payload.description is not None:
        lt.description = payload.description
    if payload.properties_schema is not None:
        lt.properties_schema = payload.properties_schema
    if payload.inverse_name is not None:
        lt.inverse_name = payload.inverse_name
    lt.save()
    return {
        "id": str(lt.id),
        "name": lt.name,
        "description": lt.description,
        "cardinality": lt.cardinality,
        "tenant_id": lt.tenant_id,
    }


@ontology_router.delete("/link-types/{lt_id}", auth=require_permission("write:ontology"))
def delete_link_type(request, lt_id: str):
    """Soft-delete a link type."""
    from apps.ontology.services import LinkTypeService

    tenant_id = get_tenant_id(request)
    try:
        LinkTypeService.soft_delete(tenant_id, lt_id)
        return {"status": "deleted", "id": lt_id}
    except Exception as exc:
        raise HttpError(400, str(exc))


# ── Links: Create / List / Delete / Traverse ─────────────────────────────────


@ontology_router.get("/links")
def list_links(request, link_type_id: str | None = None, limit: int = 100):
    """List link instances."""
    tenant_id = get_tenant_id(request)
    qs = Link.objects.filter(tenant_id=tenant_id, deleted_at__isnull=True)
    if link_type_id:
        qs = qs.filter(link_type_id=link_type_id)
    qs = qs.select_related("link_type", "source_object", "target_object")[:limit]
    return [
        {
            "id": str(lk.id),
            "link_type": str(lk.link_type_id),  # type: ignore[attr-defined]
            "link_type_name": lk.link_type.name,
            "source_object": str(lk.source_object_id),  # type: ignore[attr-defined]
            "target_object": str(lk.target_object_id),  # type: ignore[attr-defined]
            "properties": lk.properties,
            "tenant_id": lk.tenant_id,
        }
        for lk in qs
    ]


@ontology_router.post("/links", auth=require_permission("write:ontology"))
def create_link(request, payload: CreateLinkIn):
    """Create a new link instance."""
    from apps.ontology.services import LinkService

    tenant_id = get_tenant_id(request)
    try:
        link = LinkService.create(
            tenant_id,
            link_type_id=payload.link_type_id,
            source_object_id=payload.source_object_id,
            target_object_id=payload.target_object_id,
            properties=payload.properties,
        )
        return {
            "id": str(link.id),
            "link_type": str(link.link_type_id),  # type: ignore[attr-defined]
            "source_object": str(link.source_object_id),  # type: ignore[attr-defined]
            "target_object": str(link.target_object_id),  # type: ignore[attr-defined]
            "properties": link.properties,
            "tenant_id": link.tenant_id,
        }
    except Exception as exc:
        raise HttpError(400, str(exc))


@ontology_router.delete("/links/{link_id}", auth=require_permission("write:ontology"))
def delete_link(request, link_id: str):
    """Soft-delete a link."""
    from apps.ontology.services import LinkService

    tenant_id = get_tenant_id(request)
    try:
        LinkService.delete(tenant_id, link_id)
        return {"status": "deleted", "id": link_id}
    except Exception as exc:
        raise HttpError(400, str(exc))


# ── Traversal ────────────────────────────────────────────────────────────────


@ontology_router.post("/objects/{object_id}/traverse")
def traverse_object(request, object_id: str, payload: TraverseIn):
    """Traverse links from an object (multi-hop)."""
    from apps.ontology.services import LinkService

    tenant_id = get_tenant_id(request)
    try:
        results = LinkService.traverse(
            tenant_id,
            object_id,
            link_type_name=payload.link_type_name,
            direction=payload.direction,
            max_depth=min(payload.max_depth, 10),
        )
        return {"object_id": object_id, "results": results, "count": len(results)}
    except Exception as exc:
        raise HttpError(400, str(exc))
