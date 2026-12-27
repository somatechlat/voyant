"""Model-to-ontology binding service — create and human-approved rebind (VOY-F-069).

A deployed model version is bound to an ontology object type/target property
through a named feature group and an input mapping (model input field ->
feature name). Re-binding to a new model version opens ONE human approval item
(shared approvals queue, REJECT-SELF gate) and is applied only after an
approved, human-decided item; each change is a ``BindingRevision`` row.

Materialization and undo live in :mod:`apps.ml_platform.binding_materialize`;
shared refusal receipts and constants live in :mod:`apps.ml_platform.binding_common`.
"""

from __future__ import annotations

from typing import Any

from django.db import transaction

from apps.approvals.models import ApprovalRequest
from apps.approvals.services import ApprovalService
from apps.core.models import AuditLog
from apps.governance.models_receipts import Receipt
from apps.governance.receipts import ReceiptLedger
from apps.ml_platform.binding_common import (
    BINDING_CREATED_ACTION,
    BINDING_DENIED_ACTION,
    BINDING_RESOURCE_TYPE,
    REBIND_APPLIED_ACTION,
    REBIND_DENIED_ACTION,
    REBIND_REQUESTED_ACTION,
    REBIND_VERB,
    SYSTEM_ACTOR,
    BindingError,
    _active_endpoint_for,
    _human_decided,
    _refuse,
    _utcnow,
)
from apps.ml_platform.models import BindingRevision, ModelBinding, ModelVersion
from apps.ontology.models import ObjectType, Property

__all__ = [
    "BINDING_RESOURCE_TYPE",
    "REBIND_VERB",
    "BindingError",
    "apply_rebind",
    "create_binding",
    "find_pending_rebind",
    "request_rebind",
    "serialize_binding",
    "serialize_revision",
]


def _serialize_binding(binding: ModelBinding) -> dict[str, Any]:
    return {
        "id": str(binding.id),
        "model_version_id": str(binding.model_version_id),
        "object_type_id": str(binding.object_type_id),
        "target_property": binding.target_property,
        "feature_group_id": str(binding.feature_group_id),
        "entity_key_property": binding.entity_key_property,
        "input_mapping": binding.input_mapping,
        "status": binding.status,
        "realm": binding.realm,
        "created_by": binding.created_by,
        "activated_at": binding.activated_at.isoformat() if binding.activated_at else None,
    }


def _serialize_revision(revision: BindingRevision) -> dict[str, Any]:
    return {
        "id": str(revision.id),
        "binding_id": str(revision.binding_id),
        "from_model_version_id": str(revision.from_model_version_id),
        "to_model_version_id": str(revision.to_model_version_id),
        "approval_request_id": revision.approval_request_id,
        "requester_id": revision.requester_id,
        "approver_id": revision.approver_id,
        "reason": revision.reason,
        "status": revision.status,
        "applied_at": revision.applied_at.isoformat() if revision.applied_at else None,
        "created_at": revision.created_at.isoformat(),
    }


def serialize_binding(binding: ModelBinding) -> dict[str, Any]:
    data = _serialize_binding(binding)
    data["revisions"] = [_serialize_revision(r) for r in binding.revisions.order_by("created_at")]
    return data


def serialize_revision(revision: BindingRevision) -> dict[str, Any]:
    return _serialize_revision(revision)


# ── Create binding ─────────────────────────────────────────────────────────


def create_binding(
    tenant_id: str,
    *,
    model_version_id: str,
    object_type_id: str,
    target_property: str,
    feature_group_id: str,
    entity_key_property: str,
    input_mapping: dict[str, Any] | None,
    actor: str,
    realm: str = "",
    request_id: str = "",
) -> ModelBinding:
    """Bind a deployed model version to an ontology object type/target property."""
    from apps.features.models import FeatureGroup

    mv = ModelVersion.objects.filter(tenant_id=tenant_id, id=model_version_id).first()
    if mv is None:
        raise _refuse(
            tenant_id,
            action=BINDING_DENIED_ACTION,
            resource_id=str(model_version_id),
            actor=actor,
            actor_lane=Receipt.Lane.USER,
            code="model_version_not_found",
            message="binding refused: model version not found for this tenant",
            request_id=request_id,
        )
    ot = ObjectType.objects.filter(
        tenant_id=tenant_id, id=object_type_id, deleted_at__isnull=True
    ).first()
    if ot is None:
        raise _refuse(
            tenant_id,
            action=BINDING_DENIED_ACTION,
            resource_id=str(object_type_id),
            actor=actor,
            actor_lane=Receipt.Lane.USER,
            code="object_type_not_found",
            message="binding refused: object type not found for this tenant",
            request_id=request_id,
        )
    fg = FeatureGroup.objects.filter(tenant_id=tenant_id, id=feature_group_id).first()
    if fg is None:
        raise _refuse(
            tenant_id,
            action=BINDING_DENIED_ACTION,
            resource_id=str(feature_group_id),
            actor=actor,
            actor_lane=Receipt.Lane.USER,
            code="feature_group_not_found",
            message="binding refused: feature group not found for this tenant",
            request_id=request_id,
        )
    property_names = set(
        Property.objects.filter(tenant_id=tenant_id, object_type=ot).values_list("name", flat=True)
    )
    if target_property not in property_names:
        raise _refuse(
            tenant_id,
            action=BINDING_DENIED_ACTION,
            resource_id=str(ot.id),
            actor=actor,
            actor_lane=Receipt.Lane.USER,
            code="target_property_not_found",
            message=f"binding refused: property {target_property!r} is not declared on the object type",
            request_id=request_id,
        )
    if entity_key_property not in property_names:
        raise _refuse(
            tenant_id,
            action=BINDING_DENIED_ACTION,
            resource_id=str(ot.id),
            actor=actor,
            actor_lane=Receipt.Lane.USER,
            code="entity_key_property_not_found",
            message=(
                f"binding refused: entity key property {entity_key_property!r} "
                "is not declared on the object type"
            ),
            request_id=request_id,
        )
    mapping = dict(input_mapping or {})
    if not mapping:
        raise _refuse(
            tenant_id,
            action=BINDING_DENIED_ACTION,
            resource_id=str(ot.id),
            actor=actor,
            actor_lane=Receipt.Lane.USER,
            code="input_mapping_required",
            message="binding refused: input_mapping must map model fields to feature names",
            request_id=request_id,
        )
    feature_names = set(fg.features.values_list("name", flat=True))
    for model_field, feature_name in mapping.items():
        if not isinstance(model_field, str) or not isinstance(feature_name, str):
            raise _refuse(
                tenant_id,
                action=BINDING_DENIED_ACTION,
                resource_id=str(ot.id),
                actor=actor,
                actor_lane=Receipt.Lane.USER,
                code="input_mapping_invalid",
                message="binding refused: input_mapping keys and values must be strings",
                request_id=request_id,
            )
        if feature_name not in feature_names:
            raise _refuse(
                tenant_id,
                action=BINDING_DENIED_ACTION,
                resource_id=str(fg.id),
                actor=actor,
                actor_lane=Receipt.Lane.USER,
                code="unknown_feature",
                message=f"binding refused: feature {feature_name!r} is not in the feature group",
                request_id=request_id,
            )
    if _active_endpoint_for(tenant_id, mv) is None:
        raise _refuse(
            tenant_id,
            action=BINDING_DENIED_ACTION,
            resource_id=str(mv.id),
            actor=actor,
            actor_lane=Receipt.Lane.USER,
            code="model_not_deployed",
            message="binding refused: model version has no active serving endpoint",
            request_id=request_id,
        )
    existing = ModelBinding.objects.filter(
        tenant_id=tenant_id,
        object_type=ot,
        target_property=target_property,
        status=ModelBinding.STATUS_ACTIVE,
    ).first()
    if existing is not None:
        raise _refuse(
            tenant_id,
            action=BINDING_DENIED_ACTION,
            resource_id=str(existing.id),
            actor=actor,
            actor_lane=Receipt.Lane.USER,
            code="already_bound",
            message=(
                f"binding refused: property {target_property!r} already has an active binding "
                f"({existing.id}); request a rebind instead"
            ),
            request_id=request_id,
        )
    binding = ModelBinding.objects.create(
        tenant_id=tenant_id,
        realm=realm or mv.realm,
        model_version=mv,
        object_type=ot,
        target_property=target_property,
        feature_group=fg,
        entity_key_property=entity_key_property,
        input_mapping=mapping,
        status=ModelBinding.STATUS_ACTIVE,
        created_by=actor,
        activated_at=_utcnow(),
    )
    ReceiptLedger.write(
        tenant_id,
        kind=Receipt.Kind.MUTATION,
        action=BINDING_CREATED_ACTION,
        actor=actor or "unknown",
        actor_lane=Receipt.Lane.USER,
        resource_type=BINDING_RESOURCE_TYPE,
        resource_id=str(binding.id),
        outcome=Receipt.Outcome.SUCCESS,
        before=None,
        after=_serialize_binding(binding),
        request_id=request_id,
        details={
            "binding_id": str(binding.id),
            "model_version_id": str(mv.id),
            "object_type_id": str(ot.id),
            "target_property": target_property,
            "feature_group_id": str(fg.id),
            "input_mapping": mapping,
        },
        undo={"undoable": False},
    )
    return binding


# ── Rebind (human-approved change) ─────────────────────────────────────────


def find_pending_rebind(binding: ModelBinding) -> BindingRevision | None:
    return (
        binding.revisions.filter(status=BindingRevision.STATUS_PENDING)
        .order_by("created_at")
        .first()
    )


def request_rebind(
    binding: ModelBinding,
    *,
    to_model_version_id: str,
    actor: str,
    reason: str = "",
    request_id: str = "",
) -> BindingRevision:
    """Open ONE human approval item to rebind the binding to a new model version."""
    tenant_id = binding.tenant_id
    if binding.status != ModelBinding.STATUS_ACTIVE:
        raise _refuse(
            tenant_id,
            action=REBIND_DENIED_ACTION,
            resource_id=str(binding.id),
            actor=actor,
            actor_lane=Receipt.Lane.USER,
            code="binding_not_active",
            message="rebind refused: binding is not active",
            request_id=request_id,
        )
    to_mv = ModelVersion.objects.filter(tenant_id=tenant_id, id=to_model_version_id).first()
    if to_mv is None:
        raise _refuse(
            tenant_id,
            action=REBIND_DENIED_ACTION,
            resource_id=str(binding.id),
            actor=actor,
            actor_lane=Receipt.Lane.USER,
            code="model_version_not_found",
            message="rebind refused: target model version not found for this tenant",
            request_id=request_id,
        )
    if str(to_mv.id) == str(binding.model_version_id):
        raise _refuse(
            tenant_id,
            action=REBIND_DENIED_ACTION,
            resource_id=str(binding.id),
            actor=actor,
            actor_lane=Receipt.Lane.USER,
            code="already_bound_to_version",
            message="rebind refused: binding already points at that model version",
            request_id=request_id,
        )
    if _active_endpoint_for(tenant_id, to_mv) is None:
        raise _refuse(
            tenant_id,
            action=REBIND_DENIED_ACTION,
            resource_id=str(binding.id),
            actor=actor,
            actor_lane=Receipt.Lane.USER,
            code="model_not_deployed",
            message="rebind refused: target model version has no active serving endpoint",
            request_id=request_id,
        )
    pending = find_pending_rebind(binding)
    if pending is not None:
        return pending
    approval = ApprovalService.create_request(
        tenant_id=tenant_id,
        request_type=ApprovalRequest.RequestType.ACTION_EXECUTION,
        resource_type=BINDING_RESOURCE_TYPE,
        resource_id=str(binding.id),
        requester_id=actor,
        reason=reason or "Re-bind model-to-ontology binding to a new model version",
        metadata={
            "verb": REBIND_VERB,
            "binding_id": str(binding.id),
            "from_model_version_id": str(binding.model_version_id),
            "to_model_version_id": str(to_mv.id),
        },
        realm=binding.realm,
    )
    revision = BindingRevision.objects.create(
        tenant_id=tenant_id,
        realm=binding.realm,
        binding=binding,
        from_model_version=binding.model_version,
        to_model_version=to_mv,
        approval_request_id=str(approval.id),
        requester_id=actor,
        reason=reason,
        status=BindingRevision.STATUS_PENDING,
    )
    ReceiptLedger.write(
        tenant_id,
        kind=Receipt.Kind.MUTATION,
        action=REBIND_REQUESTED_ACTION,
        actor=actor or "unknown",
        actor_lane=Receipt.Lane.USER,
        resource_type=BINDING_RESOURCE_TYPE,
        resource_id=str(binding.id),
        outcome=Receipt.Outcome.SUCCESS,
        before={"model_version_id": str(binding.model_version_id)},
        after={
            "model_version_id": str(binding.model_version_id),
            "approval_request_id": str(approval.id),
            "revision_id": str(revision.id),
            "pending_to_model_version_id": str(to_mv.id),
        },
        request_id=request_id,
        details={
            "verb": REBIND_VERB,
            "approval_request_id": str(approval.id),
            "from_model_version_id": str(binding.model_version_id),
            "to_model_version_id": str(to_mv.id),
        },
        undo={"undoable": False},
    )
    return revision


def apply_rebind(
    binding: ModelBinding,
    *,
    actor: str = SYSTEM_ACTOR,
    request_id: str = "",
    actor_lane: str = Receipt.Lane.SYSTEM,
) -> ModelBinding:
    """Apply the human decision on the pending rebind; fail-closed, receipted."""
    tenant_id = binding.tenant_id
    pending = find_pending_rebind(binding)
    if pending is None:
        raise _refuse(
            tenant_id,
            action=REBIND_DENIED_ACTION,
            resource_id=str(binding.id),
            actor=actor,
            actor_lane=actor_lane,
            code="no_pending_rebind",
            message="rebind refused: no pending rebind revision for this binding",
            request_id=request_id,
        )
    approval = ApprovalRequest.objects.filter(
        tenant_id=tenant_id, id=pending.approval_request_id
    ).first()
    if approval is None:
        raise _refuse(
            tenant_id,
            action=REBIND_DENIED_ACTION,
            resource_id=str(binding.id),
            actor=actor,
            actor_lane=actor_lane,
            code="approval_item_not_found",
            message="rebind refused: approval item for the pending revision was not found",
            request_id=request_id,
        )
    if approval.status in (ApprovalRequest.Status.REJECTED, ApprovalRequest.Status.EXPIRED):
        pending.status = (
            BindingRevision.STATUS_REJECTED
            if approval.status == ApprovalRequest.Status.REJECTED
            else BindingRevision.STATUS_EXPIRED
        )
        pending.approver_id = approval.approver_id or ""
        pending.save(update_fields=["status", "approver_id", "updated_at"])
        raise _refuse(
            tenant_id,
            action=REBIND_DENIED_ACTION,
            resource_id=str(binding.id),
            actor=actor,
            actor_lane=actor_lane,
            code=f"rebind_{approval.status}",
            message=(
                f"rebind refused: the human decision was {approval.status} "
                "(the binding keeps its current model version)"
            ),
            details={"approval_request_id": str(approval.id)},
            request_id=request_id,
        )
    if approval.status != ApprovalRequest.Status.APPROVED:
        raise _refuse(
            tenant_id,
            action=REBIND_DENIED_ACTION,
            resource_id=str(binding.id),
            actor=actor,
            actor_lane=actor_lane,
            code="rebind_not_approved",
            message="rebind refused: approval item is not approved yet",
            details={"approval_request_id": str(approval.id)},
            request_id=request_id,
        )
    if not _human_decided(approval):
        raise _refuse(
            tenant_id,
            action=REBIND_DENIED_ACTION,
            resource_id=str(binding.id),
            actor=actor,
            actor_lane=actor_lane,
            code="human_only",
            message=(
                "rebind refused: the approval item was not decided by a human "
                "(auto-approve and self decisions never rebind a model)"
            ),
            details={"approval_request_id": str(approval.id)},
            request_id=request_id,
        )
    if _active_endpoint_for(tenant_id, pending.to_model_version) is None:
        raise _refuse(
            tenant_id,
            action=REBIND_DENIED_ACTION,
            resource_id=str(binding.id),
            actor=actor,
            actor_lane=actor_lane,
            code="model_not_deployed",
            message="rebind refused: target model version has no active serving endpoint",
            details={"approval_request_id": str(approval.id)},
            request_id=request_id,
        )

    before_model_version_id = str(binding.model_version_id)
    with transaction.atomic():
        binding.model_version = pending.to_model_version
        binding.approval_request_id = str(approval.id)
        binding.save(update_fields=["model_version", "approval_request_id", "updated_at"])
        pending.status = BindingRevision.STATUS_APPLIED
        pending.approver_id = approval.approver_id
        pending.applied_at = _utcnow()
        pending.save(update_fields=["status", "approver_id", "applied_at", "updated_at"])

    ReceiptLedger.write(
        tenant_id,
        kind=Receipt.Kind.MUTATION,
        action=REBIND_APPLIED_ACTION,
        actor=actor or SYSTEM_ACTOR,
        actor_lane=actor_lane,
        resource_type=BINDING_RESOURCE_TYPE,
        resource_id=str(binding.id),
        outcome=Receipt.Outcome.SUCCESS,
        before={"model_version_id": before_model_version_id},
        after={
            "model_version_id": str(binding.model_version_id),
            "approval_request_id": str(approval.id),
            "approver_id": approval.approver_id,
            "revision_id": str(pending.id),
        },
        request_id=request_id,
        details={
            "verb": REBIND_VERB,
            "revision_id": str(pending.id),
            "approval_request_id": str(approval.id),
            "approver_id": approval.approver_id,
            "from_model_version_id": before_model_version_id,
            "to_model_version_id": str(binding.model_version_id),
        },
        undo={
            "undoable": True,
            "via": REBIND_VERB,
            "previous_model_version_id": before_model_version_id,
        },
    )
    AuditLog.objects.create(
        actor=actor or SYSTEM_ACTOR,
        action="model.binding.rebound",
        resource_type=BINDING_RESOURCE_TYPE,
        resource_id=str(binding.id),
        outcome="success",
        details={
            "from_model_version_id": before_model_version_id,
            "to_model_version_id": str(binding.model_version_id),
            "approval_request_id": str(approval.id),
            "approver_id": approval.approver_id,
            "revision_id": str(pending.id),
        },
        tenant_id=tenant_id,
    )
    return binding
