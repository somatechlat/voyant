"""Shared pieces of the model-to-ontology binding service (VOY-F-069)."""

from __future__ import annotations

import logging
from datetime import UTC, datetime
from typing import Any

from apps.approvals.models import ApprovalRequest
from apps.governance.models_receipts import Receipt
from apps.governance.receipts import ReceiptLedger
from apps.ml_platform.models import ModelEndpoint, ModelVersion

logger = logging.getLogger(__name__)

#: Resource type of the ONE rebind approval item (shared approvals queue).
BINDING_RESOURCE_TYPE = "ModelBinding"
#: Verb carried in the approval item metadata (disambiguates within the item).
REBIND_VERB = "model.binding_rebind"

BINDING_CREATED_ACTION = "model.binding_created"
BINDING_DENIED_ACTION = "model.binding_denied"
REBIND_REQUESTED_ACTION = "model.binding_rebind_requested"
REBIND_APPLIED_ACTION = "model.binding_rebound"
REBIND_DENIED_ACTION = "model.binding_rebind_denied"
MATERIALIZED_ACTION = "model.prediction_materialized"
MATERIALIZATION_DENIED_ACTION = "model.materialization_denied"
UNDONE_ACTION = "model.prediction_undone"

_AUTO_APPROVER = "system-auto-approve"
SYSTEM_ACTOR = "system:binding-service"
_OBJECT_SCAN_LIMIT = 1000


class BindingError(Exception):
    """A named, fail-closed refusal of the binding lifecycle (receipted)."""

    def __init__(self, code: str, message: str, receipt_id: str | None = None):
        self.code = code
        self.receipt_id = receipt_id
        super().__init__(message)


def _utcnow():
    return datetime.now(UTC)


def _refuse(
    tenant_id: str,
    *,
    action: str,
    resource_id: str,
    actor: str,
    actor_lane: str,
    code: str,
    message: str,
    details: dict[str, Any] | None = None,
    request_id: str = "",
) -> BindingError:
    payload = {"code": code, "message": message, **(details or {})}
    receipt = ReceiptLedger.write(
        tenant_id,
        kind=Receipt.Kind.DENIAL,
        action=action,
        actor=actor or "unknown",
        actor_lane=actor_lane,
        resource_type=BINDING_RESOURCE_TYPE,
        resource_id=resource_id,
        outcome=Receipt.Outcome.DENIED,
        request_id=request_id,
        details=payload,
        undo={"undoable": False},
    )
    logger.warning("Binding refused: code=%s resource=%s receipt=%s", code, resource_id, receipt.id)
    return BindingError(code, message, receipt.id)


def _active_endpoint_for(tenant_id: str, model_version: ModelVersion) -> ModelEndpoint | None:
    return ModelEndpoint.objects.filter(
        tenant_id=tenant_id,
        model_version=model_version,
        status=ModelEndpoint.STATUS_ACTIVE,
    ).first()


def _human_decided(request: ApprovalRequest) -> bool:
    approver = (request.approver_id or "").strip()
    if not approver or approver == _AUTO_APPROVER:
        return False
    return approver != request.requester_id
