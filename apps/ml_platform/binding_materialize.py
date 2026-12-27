"""Model-to-ontology binding materialization and undo (VOY-F-069).

Materialization is the single governed write path:

* features come from ``FeatureServeService.serve_batch`` (the real feature
  store serving path);
* predictions come from ``ModelServingEngine.batch_predict`` on the active
  endpoint of the bound model version (the real serving path);
* object properties are written through ``ObjectService.update`` (schema
  validation + version bump);
* every prediction row (``PredictionValue``) stores the model version, the
  computed-at timestamp, the lineage run id, the marking derived from the
  inputs and the previous property value (for undo);
* a lineage build is emitted through ``emit_marked_build`` with the feature
  group and model version as declared inputs and one output node per object;
* receipts record every denial, materialization and inverse (undo). Undo is a
  NEW run (new run id) that restores the prior values and writes an inverse
  receipt linked to the original receipt.
"""

from __future__ import annotations

import uuid
from typing import Any

from django.db import transaction

from apps.features.services import FeatureServeService
from apps.governance.marking_lattice import Marking
from apps.governance.markings_service import attach_marking, effective_marking
from apps.governance.models_receipts import Receipt
from apps.governance.receipts import ReceiptLedger
from apps.lineage.markings_facet import emit_marked_build
from apps.lineage.urns import NodeSpec
from apps.ml_platform.binding_common import (
    _OBJECT_SCAN_LIMIT,
    BINDING_RESOURCE_TYPE,
    MATERIALIZATION_DENIED_ACTION,
    MATERIALIZED_ACTION,
    UNDONE_ACTION,
    _active_endpoint_for,
    _refuse,
    _utcnow,
)
from apps.ml_platform.models import ModelBinding, PredictionValue
from apps.ml_platform.serving import get_serving_engine
from apps.ontology.models import Object
from apps.ontology.services import ObjectService

__all__ = ["materialize_binding", "undo_materialization"]


def _lineage_specs(
    binding: ModelBinding,
    run_id: str,
    outputs: list[tuple[Object, Any]],
) -> tuple[list[NodeSpec], NodeSpec, list[NodeSpec]]:
    inputs = [
        NodeSpec(
            urn=f"dataset:feature_group:{binding.feature_group_id}",
            name=binding.feature_group.name,
            description="feature group serving input for model binding",
            metadata={
                "kind": "feature_group",
                "feature_group_id": str(binding.feature_group_id),
                "input_mapping": binding.input_mapping,
            },
        ),
        NodeSpec(
            urn=f"object:model_version:{binding.model_version_id}",
            name=f"model version {binding.model_version_id}",
            description="bound model version that produced the prediction",
            metadata={
                "kind": "model_version",
                "model_version_id": str(binding.model_version_id),
                "binding_id": str(binding.id),
            },
        ),
    ]
    process = NodeSpec(
        urn=f"action:model_binding:{binding.id}",
        name=f"model binding {binding.target_property}",
        description="materialization run of a model-to-ontology binding",
        metadata={
            "kind": "model_binding",
            "binding_id": str(binding.id),
            "run_id": run_id,
            "target_property": binding.target_property,
            "object_type_id": str(binding.object_type_id),
        },
    )
    out_specs = [
        NodeSpec(
            urn=f"object:ontology_object:{obj.id}",
            name=f"{binding.object_type.name} {obj.id}",
            description=f"ontology object property {binding.target_property}",
            metadata={
                "kind": "ontology_object",
                "object_id": str(obj.id),
                "object_type_id": str(binding.object_type_id),
                "object_type_name": binding.object_type.name,
                "property_name": binding.target_property,
                "binding_id": str(binding.id),
                "model_version_id": str(binding.model_version_id),
                "run_id": run_id,
            },
        )
        for obj, _value in outputs
    ]
    return inputs, process, out_specs


def materialize_binding(
    binding: ModelBinding,
    *,
    actor: str,
    request_id: str = "",
) -> dict[str, Any]:
    """Run batch serving predictions and write them to the bound object property."""
    tenant_id = binding.tenant_id
    if binding.status != ModelBinding.STATUS_ACTIVE:
        raise _refuse(
            tenant_id,
            action=MATERIALIZATION_DENIED_ACTION,
            resource_id=str(binding.id),
            actor=actor,
            actor_lane=Receipt.Lane.USER,
            code="binding_not_active",
            message="materialization refused: binding is not active",
            request_id=request_id,
        )
    endpoint = _active_endpoint_for(tenant_id, binding.model_version)
    if endpoint is None:
        raise _refuse(
            tenant_id,
            action=MATERIALIZATION_DENIED_ACTION,
            resource_id=str(binding.id),
            actor=actor,
            actor_lane=Receipt.Lane.USER,
            code="model_not_deployed",
            message="materialization refused: bound model version has no active serving endpoint",
            request_id=request_id,
        )

    served = FeatureServeService.serve_batch(tenant_id, binding.feature_group)
    feature_data: dict[str, dict[str, Any]] = served.get("data", {})

    objects = list(
        Object.objects.filter(
            tenant_id=tenant_id,
            object_type=binding.object_type,
            deleted_at__isnull=True,
        ).order_by("created_at")[:_OBJECT_SCAN_LIMIT]
    )
    pending: list[tuple[Object, dict[str, Any]]] = []
    skipped: list[dict[str, Any]] = []
    for obj in objects:
        raw_key = (obj.properties or {}).get(binding.entity_key_property)
        if raw_key is None:
            skipped.append({"object_id": str(obj.id), "reason": "missing_entity_key"})
            continue
        row = feature_data.get(str(raw_key))
        if row is None:
            skipped.append({"object_id": str(obj.id), "reason": "no_feature_values"})
            continue
        payload: dict[str, Any] = {}
        missing: list[str] = []
        for model_field, feature_name in binding.input_mapping.items():
            if feature_name not in row:
                missing.append(feature_name)
                continue
            payload[model_field] = row[feature_name]
        if missing:
            skipped.append(
                {
                    "object_id": str(obj.id),
                    "reason": "missing_features",
                    "features": missing,
                }
            )
            continue
        pending.append((obj, payload))

    if not pending:
        raise _refuse(
            tenant_id,
            action=MATERIALIZATION_DENIED_ACTION,
            resource_id=str(binding.id),
            actor=actor,
            actor_lane=Receipt.Lane.USER,
            code="no_entities_to_materialize",
            message="materialization refused: no object matched served feature rows",
            details={"skipped": skipped, "feature_entity_count": served.get("entity_count", 0)},
            request_id=request_id,
        )

    result = get_serving_engine().batch_predict(str(endpoint.id), [p for _, p in pending])
    if result.get("errors"):
        raise _refuse(
            tenant_id,
            action=MATERIALIZATION_DENIED_ACTION,
            resource_id=str(binding.id),
            actor=actor,
            actor_lane=Receipt.Lane.USER,
            code="prediction_failed",
            message="materialization refused: batch prediction returned errors; no property was written",
            details={"errors": result["errors"], "endpoint_id": str(endpoint.id)},
            request_id=request_id,
        )
    predictions = result.get("predictions", [])
    if len(predictions) != len(pending):
        raise _refuse(
            tenant_id,
            action=MATERIALIZATION_DENIED_ACTION,
            resource_id=str(binding.id),
            actor=actor,
            actor_lane=Receipt.Lane.USER,
            code="prediction_count_mismatch",
            message="materialization refused: prediction count does not match object batch",
            details={"predictions": len(predictions), "objects": len(pending)},
            request_id=request_id,
        )

    pairs = [(obj, predictions[i]) for i, (obj, _payload) in enumerate(pending)]
    run_id = uuid.uuid4().hex
    fg_marking = effective_marking(tenant_id, "feature_group", str(binding.feature_group_id))
    mv_marking = effective_marking(tenant_id, "model_version", str(binding.model_version_id))
    inputs_specs, process_spec, output_specs = _lineage_specs(binding, run_id, pairs)
    result_marking: Marking = emit_marked_build(
        tenant_id=tenant_id,
        realm=binding.realm,
        inputs=inputs_specs,
        outputs=output_specs,
        input_markings=[fg_marking, mv_marking],
        process=process_spec,
        origin="ml.binding.materialize",
        actor=actor,
        correlation_id=run_id,
        derivation_id=f"model-binding:{binding.id}:{run_id}",
        extra_metadata={
            "model_binding": {
                "binding_id": str(binding.id),
                "run_id": run_id,
                "model_version_id": str(binding.model_version_id),
                "target_property": binding.target_property,
                "object_ids": [str(obj.id) for obj, _value in pairs],
            }
        },
    )
    property_resource_id = f"{binding.object_type.name}.{binding.target_property}"
    if result_marking.level != "UNCLASSIFIED" or result_marking.compartments:
        attach_marking(
            tenant_id,
            resource_type="property",
            resource_id=property_resource_id,
            level=result_marking.level,
            compartments=sorted(result_marking.compartments),
            actor=actor,
        )

    computed_at = _utcnow()
    written: list[dict[str, Any]] = []
    write_errors: list[dict[str, Any]] = []
    with transaction.atomic():
        for obj, prediction in pairs:
            previous_value = (obj.properties or {}).get(binding.target_property)
            # An optional property normalised to null means "no prior value".
            previous_had = previous_value is not None
            try:
                updated = ObjectService.update(
                    tenant_id, str(obj.id), {binding.target_property: prediction}
                )
            except Exception as exc:  # schema validation refusal is reported per object
                write_errors.append(
                    {"object_id": str(obj.id), "error": str(exc), "reason": "property_rejected"}
                )
                continue
            PredictionValue.objects.create(
                tenant_id=tenant_id,
                realm=binding.realm,
                binding=binding,
                object=updated,
                property_name=binding.target_property,
                value=prediction,
                model_version=binding.model_version,
                computed_at=computed_at,
                lineage_run_id=run_id,
                previous_value=previous_value,
                had_previous_value=previous_had,
                marking_level=result_marking.level,
                marking_compartments=sorted(result_marking.compartments),
            )
            written.append(
                {
                    "object_id": str(updated.id),
                    "value": prediction,
                    "object_version": updated.version,
                    "had_previous_value": previous_had,
                }
            )

    if not written:
        raise _refuse(
            tenant_id,
            action=MATERIALIZATION_DENIED_ACTION,
            resource_id=str(binding.id),
            actor=actor,
            actor_lane=Receipt.Lane.USER,
            code="no_property_written",
            message="materialization refused: every prediction was rejected by the object schema",
            details={"errors": write_errors, "run_id": run_id},
            request_id=request_id,
        )

    receipt = ReceiptLedger.write(
        tenant_id,
        kind=Receipt.Kind.MUTATION,
        action=MATERIALIZED_ACTION,
        actor=actor or "unknown",
        actor_lane=Receipt.Lane.USER,
        resource_type=BINDING_RESOURCE_TYPE,
        resource_id=str(binding.id),
        outcome=Receipt.Outcome.SUCCESS,
        before={
            "object_ids": [w["object_id"] for w in written],
            "had_previous_values": sum(1 for w in written if w["had_previous_value"]),
        },
        after={
            "run_id": run_id,
            "model_version_id": str(binding.model_version_id),
            "target_property": binding.target_property,
            "written": len(written),
            "object_ids": [w["object_id"] for w in written],
            "marking": result_marking.as_dict(),
        },
        request_id=request_id,
        details={
            "binding_id": str(binding.id),
            "run_id": run_id,
            "lineage_run_id": run_id,
            "model_version_id": str(binding.model_version_id),
            "model_version_version": binding.model_version.version,
            "model_name": binding.model_version.registered_model.name,
            "target_property": binding.target_property,
            "object_type_name": binding.object_type.name,
            "property_resource_id": property_resource_id,
            "written": written,
            "skipped": skipped,
            "errors": write_errors,
            "endpoint_id": str(endpoint.id),
            "marking": result_marking.as_dict(),
        },
        undo={
            "undoable": True,
            "run_id": run_id,
            "action": UNDONE_ACTION,
            "binding_id": str(binding.id),
        },
    )
    return {
        "binding_id": str(binding.id),
        "run_id": run_id,
        "lineage_run_id": run_id,
        "receipt_id": str(receipt.id),
        "model_version": {
            "id": str(binding.model_version_id),
            "version": binding.model_version.version,
            "model_name": binding.model_version.registered_model.name,
        },
        "target_property": binding.target_property,
        "written": written,
        "skipped": skipped,
        "errors": write_errors,
        "marking": result_marking.as_dict(),
    }


def undo_materialization(
    binding: ModelBinding,
    *,
    run_id: str,
    actor: str,
    request_id: str = "",
) -> dict[str, Any]:
    """Undo one materialization run: new run id, restored values, inverse receipt."""
    tenant_id = binding.tenant_id
    rows = list(
        PredictionValue.objects.filter(
            tenant_id=tenant_id,
            binding=binding,
            lineage_run_id=run_id,
            undone_by_run_id="",
        ).order_by("computed_at", "created_at")
    )
    if not rows:
        raise _refuse(
            tenant_id,
            action=MATERIALIZATION_DENIED_ACTION,
            resource_id=str(binding.id),
            actor=actor,
            actor_lane=Receipt.Lane.USER,
            code="nothing_to_undo",
            message="undo refused: no un-undone prediction rows for that run id",
            details={"run_id": run_id},
            request_id=request_id,
        )
    original_receipt = (
        Receipt.objects.filter(
            tenant_id=tenant_id,
            action=MATERIALIZED_ACTION,
            resource_type=BINDING_RESOURCE_TYPE,
            resource_id=str(binding.id),
            details__run_id=run_id,
        )
        .order_by("-created_at")
        .first()
    )

    new_run_id = uuid.uuid4().hex
    restored: list[dict[str, Any]] = []
    with transaction.atomic():
        for row in rows:
            obj = Object.objects.filter(tenant_id=tenant_id, id=row.object_id).first()
            if obj is None:
                continue
            props = dict(obj.properties or {})
            if row.had_previous_value:
                props[row.property_name] = row.previous_value
                action_kind = "restored_previous"
            else:
                props.pop(row.property_name, None)
                action_kind = "removed_prediction"
            obj.properties = props
            obj.version += 1
            obj.save(update_fields=["properties", "version", "updated_at"])
            row.undone_by_run_id = new_run_id
            row.save(update_fields=["undone_by_run_id", "updated_at"])
            restored.append(
                {
                    "object_id": str(obj.id),
                    "property_name": row.property_name,
                    "action": action_kind,
                    "object_version": obj.version,
                }
            )
    if not restored:
        raise _refuse(
            tenant_id,
            action=MATERIALIZATION_DENIED_ACTION,
            resource_id=str(binding.id),
            actor=actor,
            actor_lane=Receipt.Lane.USER,
            code="nothing_to_undo",
            message="undo refused: prediction rows reference objects that no longer exist",
            details={"run_id": run_id},
            request_id=request_id,
        )

    receipt = ReceiptLedger.write(
        tenant_id,
        kind=Receipt.Kind.INVERSE,
        action=UNDONE_ACTION,
        actor=actor or "unknown",
        actor_lane=Receipt.Lane.USER,
        resource_type=BINDING_RESOURCE_TYPE,
        resource_id=str(binding.id),
        outcome=Receipt.Outcome.SUCCESS,
        before={
            "run_id": run_id,
            "object_ids": [r["object_id"] for r in restored],
        },
        after={
            "run_id": new_run_id,
            "restored": restored,
        },
        parent=original_receipt,
        request_id=request_id,
        details={
            "binding_id": str(binding.id),
            "references_run_id": run_id,
            "new_run_id": new_run_id,
            "original_receipt_id": str(original_receipt.id) if original_receipt else None,
            "target_property": binding.target_property,
            "restored": restored,
        },
        undo={"undoable": False, "inverts_run_id": run_id},
    )
    return {
        "binding_id": str(binding.id),
        "original_run_id": run_id,
        "run_id": new_run_id,
        "receipt_id": str(receipt.id),
        "parent_receipt_id": str(original_receipt.id) if original_receipt else None,
        "restored": restored,
    }
