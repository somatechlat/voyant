"""Ontology Engine — Object Type and Object Instance services.

Split from apps/ontology/services.py; ``ObjectTypeService`` and
``ObjectService`` are re-exported unchanged from ``apps.ontology.services``.
"""

from __future__ import annotations

import builtins
import logging
from typing import Any

from django.db import transaction
from django.db.models import Q, QuerySet
from django.utils import timezone

from apps.core.events import publish_ontology_change
from apps.ontology.models import (
    Link,
    Object,
    ObjectType,
    Property,
)
from apps.ontology.validators import ValidationError, validate_properties

logger = logging.getLogger("apps.ontology.services")

# =========================================================================
# Object Type Service
# =========================================================================


class ObjectTypeService:
    """ONT-F-001 to ONT-F-008: Object type CRUD + schema versioning."""

    @staticmethod
    def list(tenant_id: str, *, include_deleted: bool = False) -> QuerySet[ObjectType]:
        qs = ObjectType.objects.filter(tenant_id=tenant_id)
        if not include_deleted:
            qs = qs.filter(deleted_at__isnull=True)
        return qs.order_by("name")

    @staticmethod
    def get(tenant_id: str, type_id: str) -> ObjectType:
        return ObjectType.objects.get(
            tenant_id=tenant_id,
            id=type_id,
            deleted_at__isnull=True,
        )

    @staticmethod
    @transaction.atomic
    def create(
        tenant_id: str,
        *,
        name: str,
        description: str = "",
        properties: builtins.list[dict[str, Any]],
        created_by: str = "",
    ) -> ObjectType:
        """ONT-F-001 + ONT-F-008: Create object type with properties.

        Args:
            created_by: Audit trail field for future use.
        """
        ot = ObjectType.objects.create(
            tenant_id=tenant_id,
            name=name,
            description=description,
            version=1,
        )
        for prop in properties:
            Property.objects.create(
                tenant_id=tenant_id,
                object_type=ot,
                name=prop["name"],
                property_type=prop["property_type"],
                required=prop.get("required", False),
                default_value=prop.get("default_value"),
                validation_rules=prop.get("validation_rules"),
                metadata=prop.get("metadata", {}),
            )
        logger.info("Created object type %s/%s", tenant_id, name)
        publish_ontology_change(
            tenant_id,
            "object_type.created",
            "ObjectType",
            str(ot.id),
            {"name": name},
        )
        return ot

    @staticmethod
    @transaction.atomic
    def update(
        tenant_id: str,
        type_id: str,
        *,
        name: str | None = None,
        description: str | None = None,
        properties: builtins.list[dict[str, Any]] | None = None,
    ) -> ObjectType:
        """ONT-F-006: Update with backward-compatibility checks + version bump."""
        ot = ObjectTypeService.get(tenant_id, type_id)

        if name is not None:
            ot.name = name
        if description is not None:
            ot.description = description

        if properties is not None:
            # Backward-compatibility: only allow additions and required changes,
            # not removals or type changes of existing required fields.
            existing = {p.name: p for p in ot.properties.all()}  # type: ignore[attr-defined]
            for prop in properties:
                if prop["name"] in existing:
                    old = existing[prop["name"]]
                    # Type change on a required field is forbidden
                    if old.required and old.property_type != prop.get(
                        "property_type", old.property_type
                    ):
                        raise ValidationError(
                            [
                                {
                                    "field": prop["name"],
                                    "code": "incompatible_change",
                                    "message": (
                                        f"Cannot change type of required property "
                                        f"'{prop['name']}' from {old.property_type} to "
                                        f"{prop.get('property_type')}"
                                    ),
                                }
                            ]
                        )
                    old.property_type = prop.get("property_type", old.property_type)
                    old.required = prop.get("required", old.required)
                    old.default_value = prop.get("default_value", old.default_value)
                    old.validation_rules = prop.get(
                        "validation_rules", old.validation_rules
                    )
                    old.metadata = prop.get("metadata", old.metadata)
                    old.save()
                else:
                    # New property — always allowed
                    Property.objects.create(
                        tenant_id=tenant_id,
                        object_type=ot,
                        name=prop["name"],
                        property_type=prop["property_type"],
                        required=prop.get("required", False),
                        default_value=prop.get("default_value"),
                        validation_rules=prop.get("validation_rules"),
                        metadata=prop.get("metadata", {}),
                    )

        ot.version += 1
        ot.save()
        logger.info("Updated object type %s/%s to v%d", tenant_id, ot.name, ot.version)
        publish_ontology_change(
            tenant_id,
            "object_type.updated",
            "ObjectType",
            str(ot.id),
            {"name": ot.name, "version": ot.version},
        )
        return ot

    @staticmethod
    def soft_delete(tenant_id: str, type_id: str) -> None:
        """ONT-F-007: Soft-delete."""
        ot = ObjectTypeService.get(tenant_id, type_id)
        # Refuse if instances exist
        if ot.instances.filter(deleted_at__isnull=True).exists():  # type: ignore[attr-defined]
            raise ValidationError(
                [
                    {
                        "field": "object_type",
                        "code": "has_instances",
                        "message": "Cannot delete object type with active instances",
                    }
                ]
            )
        ot.deleted_at = timezone.now()
        ot.save(update_fields=["deleted_at", "updated_at"])
        logger.info("Soft-deleted object type %s/%s", tenant_id, type_id)
        publish_ontology_change(
            tenant_id,
            "object_type.deleted",
            "ObjectType",
            type_id,
        )


# =========================================================================
# Object Instance Service
# =========================================================================


class ObjectService:
    """ONT-F-010 to ONT-F-017: Object instance CRUD + batch + upsert + versioning."""

    @staticmethod
    def list(tenant_id: str, object_type_id: str | None = None) -> QuerySet[Object]:
        qs = Object.objects.filter(tenant_id=tenant_id, deleted_at__isnull=True)
        if object_type_id:
            qs = qs.filter(object_type_id=object_type_id)
        return qs.order_by("-created_at")

    @staticmethod
    def get(tenant_id: str, object_id: str) -> Object:
        return Object.objects.get(
            tenant_id=tenant_id,
            id=object_id,
            deleted_at__isnull=True,
        )

    @staticmethod
    @transaction.atomic
    def create(
        tenant_id: str,
        object_type_id: str,
        properties: dict[str, Any],
        *,
        created_by: str = "",
    ) -> Object:
        """ONT-F-010/011: Create with schema validation."""
        ot = ObjectTypeService.get(tenant_id, object_type_id)
        prop_defs = list(ot.properties.all())  # type: ignore[attr-defined]

        normalised, errors = validate_properties(properties, prop_defs)
        if errors:
            raise ValidationError(errors)

        obj = Object.objects.create(
            tenant_id=tenant_id,
            object_type=ot,
            properties=normalised,
            version=1,
        )
        logger.info("Created object %s in type %s", obj.id, ot.name)
        publish_ontology_change(
            tenant_id,
            "object.created",
            "Object",
            str(obj.id),
            {"object_type": ot.name},
        )
        return obj

    @staticmethod
    @transaction.atomic
    def update(
        tenant_id: str,
        object_id: str,
        properties: dict[str, Any],
        *,
        version: int | None = None,
    ) -> Object:
        """ONT-F-011/017: Update with validation + optimistic concurrency."""
        obj = ObjectService.get(tenant_id, object_id)

        if version is not None and obj.version != version:
            raise ValidationError(
                [
                    {
                        "field": "version",
                        "code": "conflict",
                        "message": f"Version mismatch: expected {version}, got {obj.version}",
                    }
                ]
            )

        ot = obj.object_type
        prop_defs = list(ot.properties.all())

        # Merge with existing properties for partial updates
        merged = {**obj.properties, **properties}
        normalised, errors = validate_properties(merged, prop_defs)
        if errors:
            raise ValidationError(errors)

        obj.properties = normalised
        obj.version += 1
        obj.save(update_fields=["properties", "version", "updated_at"])
        logger.info("Updated object %s to v%d", obj.id, obj.version)
        publish_ontology_change(
            tenant_id,
            "object.updated",
            "Object",
            str(obj.id),
            {"object_type": ot.name, "version": obj.version},
        )
        return obj

    @staticmethod
    def soft_delete(tenant_id: str, object_id: str) -> None:
        """ONT-F-016: Soft-delete with retention."""
        obj = ObjectService.get(tenant_id, object_id)
        # Check for active links
        active_links = Link.objects.filter(
            Q(source_object=obj) | Q(target_object=obj),
            deleted_at__isnull=True,
        )
        if active_links.exists():
            raise ValidationError(
                [
                    {
                        "field": "object",
                        "code": "has_links",
                        "message": "Cannot delete object with active links",
                    }
                ]
            )
        obj.deleted_at = timezone.now()
        obj.save(update_fields=["deleted_at", "updated_at"])
        publish_ontology_change(
            tenant_id,
            "object.deleted",
            "Object",
            object_id,
        )

    @staticmethod
    @transaction.atomic
    def batch_create(
        tenant_id: str,
        object_type_id: str,
        items: builtins.list[dict[str, Any]],
    ) -> builtins.list[Object]:
        """ONT-F-013: Batch create 1000+ objects."""
        ot = ObjectTypeService.get(tenant_id, object_type_id)
        prop_defs = list(ot.properties.all())  # type: ignore[attr-defined]
        created = []

        for item in items:
            normalised, errors = validate_properties(item, prop_defs)
            if errors:
                raise ValidationError(errors)
            obj = Object(
                tenant_id=tenant_id,
                object_type=ot,
                properties=normalised,
                version=1,
            )
            created.append(obj)

        return Object.objects.bulk_create(created)

    @staticmethod
    @transaction.atomic
    def upsert(
        tenant_id: str,
        object_type_id: str,
        key_property: str,
        items: builtins.list[dict[str, Any]],
    ) -> builtins.list[Object]:
        """ONT-F-014: Upsert by a unique key property."""
        results = []
        for item in items:
            key_val = item.get(key_property)
            if key_val is None:
                raise ValidationError(
                    [
                        {
                            "field": key_property,
                            "code": "required",
                            "message": f"Upsert key '{key_property}' is missing",
                        }
                    ]
                )
            existing = Object.objects.filter(
                tenant_id=tenant_id,
                object_type_id=object_type_id,
                properties__contains={key_property: key_val},
                deleted_at__isnull=True,
            ).first()
            if existing:
                obj = ObjectService.update(tenant_id, str(existing.id), item)
            else:
                obj = ObjectService.create(tenant_id, object_type_id, item)
            results.append(obj)
        return results


