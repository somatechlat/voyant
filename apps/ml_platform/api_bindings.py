"""Model-to-ontology binding API (Phase 1.5 · VOY-F-069).

Tenant-scoped endpoints under ``/v1/ml``:

* ``POST /ml/bindings`` — create a binding (model version + object type/target
  property + feature group + input mapping);
* ``GET /ml/bindings`` / ``GET /ml/bindings/{id}`` — read bindings + revision
  audit trail;
* ``POST /ml/bindings/{id}/materialize`` — run batch serving predictions and
  write the target property (receipt + lineage + marking + PredictionValue);
* ``POST /ml/bindings/{id}/undo`` — undo one materialization run (new run id,
  restored values, inverse receipt referencing the original);
* ``POST /ml/bindings/{id}/rebind`` — request a human-approved rebind to a new
  model version (ONE ``action_execution`` approval item);
* ``POST /ml/bindings/{id}/apply-rebind`` — apply the approved, human-decided
  item (fail-closed with a denial receipt otherwise);
* ``GET /ml/bindings/{id}/values`` — read materialized prediction values with
  model version, gated by the shared marking decision (tenant markings).

Refusals map to HTTP: ``*_not_found`` -> 404 (cross-tenant included),
``already_bound`` -> 409, all other fail-closed refusals -> 403.
"""

from __future__ import annotations

from typing import Any

from ninja import Body
from ninja.errors import HttpError

from apps.core.middleware import get_tenant_id
from apps.core.security.auth import require_permission
from apps.governance.marking_lattice import MarkingError, default_lattice
from apps.governance.markings_service import gate_decision
from apps.governance.models_receipts import Receipt
from apps.ml_platform.api_router import ml_router
from apps.ml_platform.binding_materialize import (
    materialize_binding,
    undo_materialization,
)
from apps.ml_platform.binding_read import latest_prediction_rows
from apps.ml_platform.binding_service import (
    BindingError,
    apply_rebind,
    create_binding,
    request_rebind,
    serialize_binding,
    serialize_revision,
)
from apps.ml_platform.models import ModelBinding
from apps.ontology.models import Object

_RESOURCE = "ModelBinding"


def _actor(request) -> str:
    return str(getattr(getattr(request, "auth", None), "user_id", "") or "")


def _roles(request) -> list[str]:
    return list(getattr(getattr(request, "auth", None), "roles", None) or [])


def _http_error(exc: BindingError) -> HttpError:
    code = exc.code
    if code.endswith("_not_found"):
        status = 404
    elif code == "already_bound":
        status = 409
    else:
        status = 403
    suffix = f" (receipt {exc.receipt_id})" if exc.receipt_id else ""
    return HttpError(status, f"{code}: {exc}{suffix}")


def _get_binding(tenant_id: str, binding_id: str) -> ModelBinding:
    binding = (
        ModelBinding.objects.select_related(
            "model_version", "model_version__registered_model", "object_type", "feature_group"
        )
        .filter(tenant_id=tenant_id, id=binding_id)
        .first()
    )
    if binding is None:
        raise HttpError(404, "Binding not found")
    return binding


@ml_router.get("/bindings")
def list_bindings(request, object_type_id: str | None = None):
    tenant_id = get_tenant_id(request)
    qs = ModelBinding.objects.filter(tenant_id=tenant_id).order_by("-created_at")
    if object_type_id:
        qs = qs.filter(object_type_id=object_type_id)
    return [serialize_binding(b) for b in qs]


@ml_router.post("/bindings", auth=require_permission("write:ml"))
def create_binding_endpoint(request, payload: dict[str, Any] = Body(...)):
    tenant_id = get_tenant_id(request)
    try:
        binding = create_binding(
            tenant_id,
            model_version_id=str(payload.get("model_version_id") or ""),
            object_type_id=str(payload.get("object_type_id") or ""),
            target_property=str(payload.get("target_property") or ""),
            feature_group_id=str(payload.get("feature_group_id") or ""),
            entity_key_property=str(payload.get("entity_key_property") or ""),
            input_mapping=payload.get("input_mapping"),
            actor=_actor(request) or "unknown",
        )
    except BindingError as exc:
        raise _http_error(exc)
    return serialize_binding(binding)


@ml_router.get("/bindings/{binding_id}")
def get_binding(request, binding_id: str):
    tenant_id = get_tenant_id(request)
    binding = _get_binding(tenant_id, binding_id)
    return serialize_binding(binding)


@ml_router.post("/bindings/{binding_id}/materialize", auth=require_permission("write:ml"))
def materialize_binding_endpoint(request, binding_id: str):
    tenant_id = get_tenant_id(request)
    binding = _get_binding(tenant_id, binding_id)
    try:
        result = materialize_binding(binding, actor=_actor(request) or "unknown")
    except BindingError as exc:
        raise _http_error(exc)
    return result


@ml_router.post("/bindings/{binding_id}/undo", auth=require_permission("write:ml"))
def undo_binding_endpoint(request, binding_id: str, payload: dict[str, Any] = Body(...)):
    tenant_id = get_tenant_id(request)
    binding = _get_binding(tenant_id, binding_id)
    run_id = str(payload.get("run_id") or "")
    try:
        result = undo_materialization(binding, run_id=run_id, actor=_actor(request) or "unknown")
    except BindingError as exc:
        raise _http_error(exc)
    return result


@ml_router.post("/bindings/{binding_id}/rebind", auth=require_permission("write:ml"))
def rebind_binding_endpoint(request, binding_id: str, payload: dict[str, Any] = Body(...)):
    tenant_id = get_tenant_id(request)
    binding = _get_binding(tenant_id, binding_id)
    try:
        revision = request_rebind(
            binding,
            to_model_version_id=str(payload.get("model_version_id") or ""),
            actor=_actor(request) or "unknown",
            reason=str(payload.get("reason") or ""),
        )
    except BindingError as exc:
        raise _http_error(exc)
    return serialize_revision(revision)


@ml_router.post("/bindings/{binding_id}/apply-rebind", auth=require_permission("write:ml"))
def apply_rebind_endpoint(request, binding_id: str):
    tenant_id = get_tenant_id(request)
    binding = _get_binding(tenant_id, binding_id)
    try:
        updated = apply_rebind(
            binding,
            actor=_actor(request) or "unknown",
            actor_lane=Receipt.Lane.USER,
        )
    except BindingError as exc:
        raise _http_error(exc)
    return serialize_binding(updated)


@ml_router.get("/bindings/{binding_id}/values")
def list_binding_values(request, binding_id: str, object_id: str | None = None):
    tenant_id = get_tenant_id(request)
    binding = _get_binding(tenant_id, binding_id)
    if object_id:
        if not Object.objects.filter(tenant_id=tenant_id, id=object_id).exists():
            raise HttpError(404, "Object not found")
    rows = latest_prediction_rows(
        tenant_id, object_id=object_id, binding_id=str(binding.id)
    ).select_related("object", "object__object_type")
    roles = _roles(request)
    actor = _actor(request)
    values: list[dict[str, Any]] = []
    for row in rows:
        try:
            marking = default_lattice().parse(row.marking_level, row.marking_compartments or ())
        except MarkingError:
            marking = default_lattice().greatest()
        property_resource_id = f"{row.object.object_type.name}.{row.property_name}"
        allowed = gate_decision(
            tenant_id,
            gate="rest",
            marking=marking,
            roles=roles,
            actor=actor,
            resource_type="property",
            resource_id=property_resource_id,
        )
        if not allowed:
            if object_id:
                raise HttpError(
                    403,
                    f"marking_denied: property {property_resource_id} requires clearance "
                    "the caller does not hold",
                )
            continue
        values.append(
            {
                "object_id": str(row.object_id),
                "property_name": row.property_name,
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
                "marking": {"level": row.marking_level, "compartments": row.marking_compartments},
            }
        )
    return values
