"""AC-08-013/014/015 — model-to-ontology binding (Phase 1.5 · VOY-F-069).

Real-stack nodes: Django ORM, feature store ``serve_batch``, real pickled model
artifacts deserialized by the serving engine, ``ObjectService`` validation,
shared approvals decision gate, receipt ledger, lineage emitter and the REST
API through the Django test client. Each test quotes its AC verbatim.
"""

from __future__ import annotations

import json
import uuid

import pytest
from django.test import Client

from apps.approvals.decision_gate import ApprovalRefused
from apps.approvals.models import ApprovalRequest
from apps.approvals.services import ApprovalService
from apps.core.models import AuditLog
from apps.governance.markings_service import attach_marking, effective_marking
from apps.governance.models_receipts import Receipt
from apps.lineage.markings_facet import MARKINGS_FACET
from apps.lineage.models import LineageEdge, LineageNode
from apps.ml_platform.binding_read import MASKED_VALUE
from apps.ml_platform.models import BindingRevision, ModelBinding, PredictionValue
from apps.ontology.models import Object
from tests.auth_support import TokenSession, jwks_patched
from tests.ml_platform.binding_support import (
    DEFAULT_MAPPING,
    ChurnScoreModel,
    RiskScoreModel,
    expected_v1,
    expected_v2,
    make_features,
    make_model,
    make_ontology,
)

pytestmark = pytest.mark.django_db

_TOKENS = TokenSession()


@pytest.fixture(autouse=True)
def _identity():
    with jwks_patched():
        yield
        _TOKENS.unbind()


def _tenant() -> str:
    return f"tenant-ac08-binding-{uuid.uuid4().hex[:8]}"


def _headers(tenant: str, roles=("voyant-admin",), uid: str = "u-ac08") -> dict[str, str]:
    return _TOKENS.headers(tenant=tenant, uid=uid, roles=roles)


def _post(tenant: str, path: str, payload=None, roles=("voyant-admin",), uid="u-ac08"):
    return Client().post(
        path,
        data=json.dumps(payload or {}),
        content_type="application/json",
        headers=_headers(tenant, roles=roles, uid=uid),
    )


def _get(tenant: str, path: str, roles=("voyant-admin",), uid="u-ac08"):
    return Client().get(path, headers=_headers(tenant, roles=roles, uid=uid))


def _bind(tenant: str, mv, ot, fg) -> str:
    response = _post(
        tenant,
        "/v1/ml/bindings",
        {
            "model_version_id": str(mv.id),
            "object_type_id": str(ot.id),
            "target_property": "churn_risk",
            "feature_group_id": str(fg.id),
            "entity_key_property": "customer_id",
            "input_mapping": DEFAULT_MAPPING,
        },
    )
    assert response.status_code == 200, response.content
    return response.json()["id"]


# AC-08-013 — "A model binding maps a deployed model version and feature group
# to an ontology object type target property; materialization serves features,
# runs batch predictions, writes the property through schema validation with a
# receipt, and emits lineage from the feature group and model version with the
# derived marking stored on each prediction value."


def test_ac_08_013_materialization_writes_property_with_receipt_lineage_and_marking(tmp_path):
    tenant = _tenant()
    ot, objects = make_ontology(tenant)
    fg, _ = make_features(tenant)
    _m, mv, _e = make_model(tenant, tmp_path, version=1)
    attach_marking(
        tenant,
        resource_type="feature_group",
        resource_id=str(fg.id),
        level="CONFIDENTIAL",
        compartments=["EU-PERSONAL"],
        actor="u-ac08",
    )
    binding_id = _bind(tenant, mv, ot, fg)
    result = _post(tenant, f"/v1/ml/bindings/{binding_id}/materialize")
    assert result.status_code == 200, result.content
    body = result.json()
    run_id = body["run_id"]
    assert body["written"][0]["value"] == expected_v1(24, 5000.0)
    assert body["marking"] == {"level": "CONFIDENTIAL", "compartments": ["EU-PERSONAL"]}

    obj = Object.objects.get(id=objects["c1"].id)
    assert obj.properties["churn_risk"] == expected_v1(24, 5000.0) and obj.version == 2

    receipt = Receipt.objects.get(tenant_id=tenant, action="model.prediction_materialized")
    assert receipt.details["run_id"] == run_id
    assert receipt.undo["undoable"] is True

    rows = list(PredictionValue.objects.filter(tenant_id=tenant, binding_id=binding_id))
    assert len(rows) == 2
    for row in rows:
        assert row.marking_level == "CONFIDENTIAL"
        assert row.marking_compartments == ["EU-PERSONAL"]
        assert row.lineage_run_id == run_id
        assert str(row.model_version_id) == str(mv.id)

    process_node = LineageNode.objects.get(
        tenant_id=tenant, urn=f"action:model_binding:{binding_id}"
    )
    fg_node = LineageNode.objects.get(tenant_id=tenant, urn=f"dataset:feature_group:{fg.id}")
    mv_node = LineageNode.objects.get(tenant_id=tenant, urn=f"object:model_version:{mv.id}")
    assert LineageEdge.objects.filter(
        tenant_id=tenant, source=fg_node, target=process_node, edge_type="consumes"
    ).exists()
    assert LineageEdge.objects.filter(
        tenant_id=tenant, source=mv_node, target=process_node, edge_type="consumes"
    ).exists()
    out_node = LineageNode.objects.get(
        tenant_id=tenant, urn=f"object:ontology_object:{objects['c1'].id}"
    )
    edge = LineageEdge.objects.get(
        tenant_id=tenant, source=process_node, target=out_node, edge_type="produced_by"
    )
    facet = edge.metadata[MARKINGS_FACET]
    assert facet["result"] == {"level": "CONFIDENTIAL", "compartments": ["EU-PERSONAL"]}
    assert {"level": "CONFIDENTIAL", "compartments": ["EU-PERSONAL"]} in facet["inputs"]
    stored_property = effective_marking(tenant, "property", f"{ot.name}.churn_risk")
    assert stored_property.level == "CONFIDENTIAL"


# AC-08-014 — "Reading an ontology object returns the model-derived property
# with its model version, computed-at timestamp and lineage run id, marks callers
# without clearance denied for marked predictions, and refuses cross-tenant
# access; materialization refuses a model version with no active serving
# endpoint."


def test_ac_08_014_object_read_returns_model_version_and_enforces_gate(tmp_path):
    tenant = _tenant()
    other = _tenant()
    ot, objects = make_ontology(tenant)
    fg, _ = make_features(tenant)
    _m, mv, endpoint = make_model(tenant, tmp_path, version=1)
    attach_marking(
        tenant,
        resource_type="feature_group",
        resource_id=str(fg.id),
        level="CONFIDENTIAL",
        compartments=[],
        actor="u-ac08",
    )
    binding_id = _bind(tenant, mv, ot, fg)
    materialized = _post(tenant, f"/v1/ml/bindings/{binding_id}/materialize")
    assert materialized.status_code == 200
    run_id = materialized.json()["run_id"]

    cleared = _get(
        tenant,
        f"/v1/ontology/objects/{objects['c1'].id}",
        roles=("voyant-admin", "confidential-reader"),
    )
    assert cleared.status_code == 200
    body = cleared.json()
    assert body["properties"]["churn_risk"] == expected_v1(24, 5000.0)
    derived = body["model_properties"]["churn_risk"]
    assert derived["model_version"]["version"] == 1
    assert derived["model_version"]["id"] == str(mv.id)
    assert derived["lineage_run_id"] == run_id
    assert derived["computed_at"]

    denied = _get(tenant, f"/v1/ontology/objects/{objects['c1'].id}", roles=("voyant-admin",))
    assert denied.status_code == 200
    assert denied.json()["properties"]["churn_risk"] == MASKED_VALUE
    assert "churn_risk" not in denied.json()["model_properties"]
    assert (
        _get(
            tenant,
            f"/v1/ml/bindings/{binding_id}/values?object_id={objects['c1'].id}",
            roles=("voyant-admin",),
        ).status_code
        == 403
    )

    assert _get(other, f"/v1/ml/bindings/{binding_id}").status_code == 404
    assert _post(other, f"/v1/ml/bindings/{binding_id}/materialize").status_code == 404
    assert _get(other, f"/v1/ontology/objects/{objects['c1'].id}").status_code == 404
    assert not PredictionValue.objects.filter(tenant_id=other).exists()

    endpoint.status = "inactive"
    endpoint.save(update_fields=["status", "updated_at"])
    refused = _post(tenant, f"/v1/ml/bindings/{binding_id}/materialize")
    assert refused.status_code == 403
    assert "model_not_deployed" in refused.content.decode()


# AC-08-015 — "Re-binding to a new model version requires an approved
# human-decided approval item with self-approval refused, leaves a revision
# audit trail with receipts, and undo restores the prior object property values
# in a new run with an inverse receipt that references the original run."


def test_ac_08_015_rebind_human_approved_and_undo_restores_values(tmp_path):
    tenant = _tenant()
    ot, objects = make_ontology(tenant)
    fg, _ = make_features(tenant)
    _m1, mv1, _e1 = make_model(
        tenant, tmp_path, model_name="churn", version=1, model_cls=ChurnScoreModel
    )
    _m2, mv2, _e2 = make_model(
        tenant, tmp_path, model_name="risk", version=2, model_cls=RiskScoreModel
    )
    binding_id = _bind(tenant, mv1, ot, fg)

    first = _post(tenant, f"/v1/ml/bindings/{binding_id}/materialize", uid="u-operator")
    assert first.status_code == 200
    v1_run = first.json()["run_id"]
    v1_value = expected_v1(24, 5000.0)

    requested = _post(
        tenant,
        f"/v1/ml/bindings/{binding_id}/rebind",
        {"model_version_id": str(mv2.id), "reason": "promote v2"},
        uid="u-requester",
    )
    assert requested.status_code == 200
    revision = requested.json()
    approval_id = revision["approval_request_id"]
    assert ApprovalRequest.objects.filter(
        tenant_id=tenant,
        id=approval_id,
        request_type=ApprovalRequest.RequestType.ACTION_EXECUTION,
        resource_type="ModelBinding",
        resource_id=binding_id,
    ).exists()

    # Unapproved apply refused; self-approval refused (REJECT-SELF).
    assert (
        _post(tenant, f"/v1/ml/bindings/{binding_id}/apply-rebind", uid="u-requester").status_code
        == 403
    )
    with pytest.raises(ApprovalRefused):
        ApprovalService.approve(tenant, approval_id, approver_id="u-requester")
    assert ModelBinding.objects.get(id=binding_id).model_version_id == mv1.id

    ApprovalService.approve(tenant, approval_id, approver_id="u-approver", reason="ok")
    applied = _post(tenant, f"/v1/ml/bindings/{binding_id}/apply-rebind", uid="u-operator")
    assert applied.status_code == 200
    assert applied.json()["model_version_id"] == str(mv2.id)
    assert Receipt.objects.filter(
        tenant_id=tenant, action="model.binding_rebind_requested"
    ).exists()
    rebound = Receipt.objects.get(tenant_id=tenant, action="model.binding_rebound")
    assert rebound.after["approver_id"] == "u-approver"
    assert AuditLog.objects.filter(tenant_id=tenant, action="model.binding.rebound").exists()
    stored_rev = BindingRevision.objects.get(tenant_id=tenant, id=revision["id"])
    assert stored_rev.status == "applied" and stored_rev.approver_id == "u-approver"

    second = _post(tenant, f"/v1/ml/bindings/{binding_id}/materialize")
    assert second.status_code == 200
    v2_run = second.json()["run_id"]
    assert Object.objects.get(id=objects["c1"].id).properties["churn_risk"] == expected_v2(
        24, 5000.0
    )

    undo = _post(tenant, f"/v1/ml/bindings/{binding_id}/undo", {"run_id": v2_run})
    assert undo.status_code == 200, undo.content
    undo_body = undo.json()
    assert undo_body["original_run_id"] == v2_run
    assert undo_body["run_id"] != v2_run
    assert Object.objects.get(id=objects["c1"].id).properties["churn_risk"] == v1_value
    original = Receipt.objects.get(
        tenant_id=tenant, action="model.prediction_materialized", details__run_id=v2_run
    )
    inverse = Receipt.objects.get(tenant_id=tenant, id=undo_body["receipt_id"])
    assert inverse.kind == Receipt.Kind.INVERSE
    assert inverse.parent_id == original.id
    assert inverse.details["references_run_id"] == v2_run
    read = _get(tenant, f"/v1/ontology/objects/{objects['c1'].id}")
    assert read.json()["model_properties"]["churn_risk"]["model_version"]["version"] == 1
    assert read.json()["model_properties"]["churn_risk"]["lineage_run_id"] == v1_run
