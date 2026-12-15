"""
Ontology Engine — Service Layer.

Business logic for Object Types, Object Instances, Link Types,
and Link Instances. All methods accept explicit tenant_id to
enforce isolation at the service boundary.

ONT-F-006: Schema update with backward-compatibility checks
ONT-F-013: Batch operations
ONT-F-014: Upsert
ONT-F-017: Optimistic concurrency
ONT-F-023: Referential integrity
ONT-F-024: Cascading operations
ONT-F-025: Inverse link navigation
ONT-F-032: Multi-hop traversal
ONT-F-033: Filtered traversal
"""

from __future__ import annotations

import builtins  # noqa: F401
import logging
from typing import Any

from django.db import transaction
from django.db.models import Q, QuerySet  # noqa: F401
from django.utils import timezone

from apps.core.events import publish_ontology_change
from apps.ontology.models import (
    Cardinality,
    Link,
    LinkType,
    Object,  # noqa: F401
    ObjectType,  # noqa: F401
    Property,  # noqa: F401
)
from apps.ontology.services_core import ObjectService, ObjectTypeService
from apps.ontology.validators import ValidationError, validate_properties  # noqa: F401

logger = logging.getLogger(__name__)

# =========================================================================
# Link Type Service
# =========================================================================


class LinkTypeService:
    """ONT-F-020 to ONT-F-025: Link type CRUD + referential integrity."""

    @staticmethod
    def list(tenant_id: str) -> QuerySet[LinkType]:
        return LinkType.objects.filter(
            tenant_id=tenant_id, deleted_at__isnull=True
        ).order_by("name")

    @staticmethod
    def get(tenant_id: str, lt_id: str) -> LinkType:
        return LinkType.objects.get(
            tenant_id=tenant_id, id=lt_id, deleted_at__isnull=True
        )

    @staticmethod
    @transaction.atomic
    def create(
        tenant_id: str,
        *,
        name: str,
        source_object_type_id: str,
        target_object_type_id: str,
        cardinality: str = Cardinality.ONE_TO_MANY,
        description: str = "",
        properties_schema: dict | None = None,
        inverse_name: str = "",
    ) -> LinkType:
        """ONT-F-020/021: Create link type with referential integrity."""
        # Validate source/target exist in same tenant
        ObjectTypeService.get(tenant_id, source_object_type_id)
        ObjectTypeService.get(tenant_id, target_object_type_id)

        lt = LinkType.objects.create(
            tenant_id=tenant_id,
            name=name,
            description=description,
            source_object_type_id=source_object_type_id,
            target_object_type_id=target_object_type_id,
            cardinality=cardinality,
            properties_schema=properties_schema,
            inverse_name=inverse_name,
        )
        logger.info("Created link type %s/%s", tenant_id, name)
        publish_ontology_change(
            tenant_id,
            "link_type.created",
            "LinkType",
            str(lt.id),
            {"name": name},
        )
        return lt

    @staticmethod
    def soft_delete(tenant_id: str, lt_id: str) -> None:
        lt = LinkTypeService.get(tenant_id, lt_id)
        if lt.instances.filter(deleted_at__isnull=True).exists():  # type: ignore[attr-defined]
            raise ValidationError(
                [
                    {
                        "field": "link_type",
                        "code": "has_instances",
                        "message": "Cannot delete link type with active instances",
                    }
                ]
            )
        lt.deleted_at = timezone.now()
        lt.save(update_fields=["deleted_at", "updated_at"])
        publish_ontology_change(
            tenant_id,
            "link_type.deleted",
            "LinkType",
            lt_id,
        )


# =========================================================================
# Link Instance Service
# =========================================================================


class LinkService:
    """ONT-F-030 to ONT-F-034: Link instance CRUD + traversal."""

    @staticmethod
    @transaction.atomic
    def create(
        tenant_id: str,
        link_type_id: str,
        source_object_id: str,
        target_object_id: str,
        properties: dict[str, Any] | None = None,
    ) -> Link:
        """ONT-F-030/023: Create with referential integrity check."""
        lt = LinkTypeService.get(tenant_id, link_type_id)
        src = ObjectService.get(tenant_id, source_object_id)
        tgt = ObjectService.get(tenant_id, target_object_id)

        # Verify types match
        if str(src.object_type_id) != str(lt.source_object_type_id):  # type: ignore[attr-defined]
            raise ValidationError(
                [
                    {
                        "field": "source_object",
                        "code": "type_mismatch",
                        "message": (
                            f"Source object type {src.object_type.name} != expected {lt.source_object_type.name}"
                        ),
                    }
                ]
            )
        if str(tgt.object_type_id) != str(lt.target_object_type_id):  # type: ignore[attr-defined]
            raise ValidationError(
                [
                    {
                        "field": "target_object",
                        "code": "type_mismatch",
                        "message": (
                            f"Target object type {tgt.object_type.name} != expected {lt.target_object_type.name}"
                        ),
                    }
                ]
            )

        # One-to-one uniqueness
        if lt.cardinality == Cardinality.ONE_TO_ONE:
            if Link.objects.filter(
                link_type=lt,
                source_object=src,
                deleted_at__isnull=True,
            ).exists():
                raise ValidationError(
                    [
                        {
                            "field": "link",
                            "code": "duplicate",
                            "message": "One-to-one link already exists from this source",
                        }
                    ]
                )

        link = Link.objects.create(
            tenant_id=tenant_id,
            link_type=lt,
            source_object=src,
            target_object=tgt,
            properties=properties or {},
        )
        logger.info("Created link %s", link.id)
        publish_ontology_change(
            tenant_id,
            "link.created",
            "Link",
            str(link.id),
            {
                "link_type": lt.name,
                "source_object_id": source_object_id,
                "target_object_id": target_object_id,
            },
        )
        return link

    @staticmethod
    @transaction.atomic
    def delete(tenant_id: str, link_id: str) -> None:
        link = Link.objects.get(
            tenant_id=tenant_id, id=link_id, deleted_at__isnull=True
        )
        link.deleted_at = timezone.now()
        link.save(update_fields=["deleted_at", "updated_at"])
        publish_ontology_change(
            tenant_id,
            "link.deleted",
            "Link",
            link_id,
        )

    @staticmethod
    def traverse(
        tenant_id: str,
        object_id: str,
        *,
        link_type_name: str | None = None,
        direction: str = "outgoing",
        max_depth: int = 1,
        filters: dict[str, Any] | None = None,
    ) -> list[dict[str, Any]]:
        """
        ONT-F-031/032/033: Traverse links from a starting object.

        direction: 'outgoing', 'incoming', or 'both'
        max_depth: how many hops to follow (default 1 = direct links only)
        filters: reserved for future property-based filtering on intermediate objects
        """
        visited = set()
        results: list[dict[str, Any]] = []

        def _traverse(obj_id: str, depth: int):
            if depth > max_depth or obj_id in visited:
                return
            visited.add(obj_id)

            qs_out = Link.objects.filter(
                tenant_id=tenant_id,
                source_object_id=obj_id,
                deleted_at__isnull=True,
            )
            qs_in = Link.objects.filter(
                tenant_id=tenant_id,
                target_object_id=obj_id,
                deleted_at__isnull=True,
            )

            if link_type_name:
                qs_out = qs_out.filter(link_type__name=link_type_name)
                qs_in = qs_in.filter(link_type__name=link_type_name)

            if direction in ("outgoing", "both"):
                for link in qs_out.select_related("target_object", "link_type"):
                    target = link.target_object
                    results.append(
                        {
                            "link_id": str(link.id),
                            "link_type": link.link_type.name,
                            "direction": "outgoing",
                            "object_id": str(target.id),
                            "object_type": target.object_type.name,
                            "properties": target.properties,
                            "link_properties": link.properties,
                            "depth": depth,
                        }
                    )
                    _traverse(str(target.id), depth + 1)

            if direction in ("incoming", "both"):
                for link in qs_in.select_related("source_object", "link_type"):
                    source = link.source_object
                    results.append(
                        {
                            "link_id": str(link.id),
                            "link_type": link.link_type.name,
                            "direction": "incoming",
                            "object_id": str(source.id),
                            "object_type": source.object_type.name,
                            "properties": source.properties,
                            "link_properties": link.properties,
                            "depth": depth,
                        }
                    )
                    _traverse(str(source.id), depth + 1)

        _traverse(object_id, 1)
        return results
