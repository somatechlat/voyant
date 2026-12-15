"""
Admin panel endpoints — ontology & audit log.

Extracted from api.py (650-line structural split — definitions moved
byte-verbatim; only module-level glue differs).
"""

from __future__ import annotations

from ninja.errors import HttpError

from apps.admin_panel.api_base import admin_router
from apps.admin_panel.schemas import AuditLogItem, ObjectTypeListItem, PropertyListItem

# ── Ontology ─────────────────────────────────────────────────────────────────


@admin_router.get("/ontology/types", response=list[ObjectTypeListItem])
def list_object_types(request, tenant_id: str | None = None):
    """List all ontology object types."""
    from apps.ontology.models import Object, ObjectType, Property

    qs = ObjectType.objects.filter(deleted_at__isnull=True)
    if tenant_id:
        qs = qs.filter(tenant_id=tenant_id)

    result = []
    for ot in qs.order_by("name"):
        prop_count = Property.objects.filter(object_type=ot).count()
        instance_count = Object.objects.filter(
            object_type=ot, deleted_at__isnull=True
        ).count()
        result.append(
            ObjectTypeListItem(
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


@admin_router.get(
    "/ontology/types/{type_id}/properties", response=list[PropertyListItem]
)
def list_properties(request, type_id: str):
    """List properties for an object type."""
    from apps.ontology.models import ObjectType, Property

    ot = ObjectType.objects.filter(id=type_id).first()
    if not ot:
        raise HttpError(404, "Object type not found")

    return [
        PropertyListItem(
            id=str(p.id),
            name=p.name,
            property_type=p.property_type,
            required=p.required,
            object_type_name=ot.name,
        )
        for p in Property.objects.filter(object_type=ot).order_by("name")
    ]


@admin_router.get("/ontology/links")
def list_link_types(request, tenant_id: str | None = None):
    """List all link types."""
    from apps.ontology.models import LinkType

    qs = LinkType.objects.filter(deleted_at__isnull=True)
    if tenant_id:
        qs = qs.filter(tenant_id=tenant_id)

    return [
        {
            "id": str(lt.id),
            "name": lt.name,
            "source_type": lt.source_object_type.name,
            "target_type": lt.target_object_type.name,
            "cardinality": lt.cardinality,
            "tenant_id": lt.tenant_id,
        }
        for lt in qs.order_by("name")
    ]


# ── Audit Log ────────────────────────────────────────────────────────────────


@admin_router.get("/audit", response=list[AuditLogItem])
def list_audit_logs(
    request,
    action: str | None = None,
    actor: str | None = None,
    resource_type: str | None = None,
    tenant_id: str | None = None,
    limit: int = 100,
):
    """List audit log entries with filtering."""
    from apps.core.models import AuditLog

    qs = AuditLog.objects.all()
    if action:
        qs = qs.filter(action__icontains=action)
    if actor:
        qs = qs.filter(actor__icontains=actor)
    if resource_type:
        qs = qs.filter(resource_type=resource_type)
    if tenant_id:
        qs = qs.filter(tenant_id=tenant_id)

    return [
        AuditLogItem(
            id=str(a.id),
            actor=a.actor,
            action=a.action,
            resource_type=a.resource_type,
            resource_id=a.resource_id,
            outcome=a.outcome,
            details=a.details,
            ip_address=str(a.ip_address) if a.ip_address else None,
            created_at=a.created_at.isoformat(),
        )
        for a in qs.order_by("-created_at")[:limit]
    ]
