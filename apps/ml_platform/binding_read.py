"""Gated read path for model-derived object properties (Phase 1.5 · VOY-F-069).

Reading an ontology object returns the model-derived property together with
its model version, computed-at timestamp and lineage run id (acceptance a).
Every prediction row is checked against the shared marking decision
(``gate_decision``, gate ``rest``) using the caller's roles; a denied value is
never returned (the object property key is masked and the denied value is
omitted — fail-closed, with a denial receipt written by the gate).
"""

from __future__ import annotations

from collections.abc import Iterable
from typing import Any

from django.db.models import OuterRef, Subquery

from apps.governance.marking_lattice import Marking, MarkingError, default_lattice
from apps.governance.markings_service import gate_decision
from apps.ml_platform.models import PredictionValue

__all__ = ["MASKED_VALUE", "latest_prediction_rows", "object_model_properties"]

MASKED_VALUE = "■ redacted"


def _row_marking(row: PredictionValue) -> Marking:
    try:
        return default_lattice().parse(row.marking_level, row.marking_compartments or ())
    except MarkingError:
        return default_lattice().greatest()


def latest_prediction_rows(
    tenant_id: str, *, object_id: str | None = None, binding_id: str | None = None
):
    """Latest, non-undone prediction value per (object, property)."""
    base = PredictionValue.objects.filter(tenant_id=tenant_id, undone_by_run_id="")
    if object_id is not None:
        base = base.filter(object_id=object_id)
    if binding_id is not None:
        base = base.filter(binding_id=binding_id)
    newest = (
        base.filter(object_id=OuterRef("object_id"), property_name=OuterRef("property_name"))
        .order_by("-computed_at", "-created_at")
        .values("id")[:1]
    )
    return (
        PredictionValue.objects.filter(
            tenant_id=tenant_id,
            undone_by_run_id="",
            id__in=Subquery(newest),
        )
        .select_related("model_version", "model_version__registered_model", "binding")
        .order_by("object_id", "property_name")
    )


def object_model_properties(
    obj,
    *,
    roles: Iterable[str],
    actor: str = "",
) -> tuple[dict[str, Any], dict[str, dict[str, Any]]]:
    """Return ``(gated_properties, model_properties)`` for one ontology object.

    ``gated_properties`` is the object's property dict with any denied
    model-derived property key replaced by the masked marker. ``model_properties``
    maps allowed property names to value + model version + computed-at +
    lineage run id metadata.
    """
    tenant_id = obj.tenant_id
    rows = list(
        latest_prediction_rows(tenant_id, object_id=str(obj.id)).filter(
            object__object_type_id=obj.object_type_id
        )
    )
    properties = dict(obj.properties or {})
    model_properties: dict[str, dict[str, Any]] = {}
    object_type_name = obj.object_type.name
    for row in rows:
        property_resource_id = f"{object_type_name}.{row.property_name}"
        allowed = gate_decision(
            tenant_id,
            gate="rest",
            marking=_row_marking(row),
            roles=list(roles),
            actor=actor,
            resource_type="property",
            resource_id=property_resource_id,
        )
        if not allowed:
            properties[row.property_name] = MASKED_VALUE
            model_properties.pop(row.property_name, None)
            continue
        properties[row.property_name] = row.value
        model_properties[row.property_name] = {
            "value": row.value,
            "model_version": {
                "id": str(row.model_version_id),
                "version": row.model_version.version,
                "model_name": row.model_version.registered_model.name,
            },
            "model_version_id": str(row.model_version_id),
            "computed_at": row.computed_at.isoformat(),
            "lineage_run_id": row.lineage_run_id,
            "binding_id": str(row.binding_id),
        }
    return properties, model_properties
