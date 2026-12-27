"""Model-to-ontology binding tests (Phase 1.5 · VOY-F-069 · TEST LAW 1).

Real-stack nodes: the Django ORM, feature store ``serve_batch``, the real
pickled model artifact deserialized by the serving engine, ``ObjectService``
schema validation, the approvals decision gate, the receipt ledger and the
lineage emitter all run for real against the test database.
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
from apps.ml_platform.models import (
    BindingRevision,
    ModelBinding,
    PredictionValue,
)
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
    return f"tenant-binding-{uuid.uuid4().hex[:8]}"


def _headers(tenant: str, roles=("voyant-admin",), uid: str = "u-admin") -> dict[str, str]:
    return _TOKENS.headers(tenant=tenant, uid=uid, roles=roles)


def _post(
    tenant: str, path: str, payload: dict | None = None, roles=("voyant-admin",), uid="u-admin"
):
    return Client().post(
        path,
        data=json.dumps(payload or {}),
        content_type="application/json",
        headers=_headers(tenant, roles=roles, uid=uid),
    )


def _get(tenant: str, path: str, roles=("voyant-admin",), uid="u-admin"):
    return Client().get(path, headers=_headers(tenant, roles=roles, uid=uid))


def _create_binding(tenant: str, mv, ot, fg, *, target_property="churn_risk") -> dict:
    response = _post(
        tenant,
        "/v1/ml/bindings",
        {
            "model_version_id": str(mv.id),
            "object_type_id": str(ot.id),
            "target_property": target_property,
            "feature_group_id": str(fg.id),
            "entity_key_property": "customer_id",
            "input_mapping": DEFAULT_MAPPING,
        },
    )
    assert response.status_code == 200, response.content
    return response.json()


# AC-08-013 — binding + materialize + lineage/receipt/marking.


def test_materialize_writes_property_receipt_lineage_and_read_returns_model_version(tmp_path):
    tenant = _tenant()
    ot, objects = make_ontology(tenant)
    fg, _features = make_features(tenant)
    _model, mv, _endpoint = make_model(tenant, tmp_path, version=1)

    binding_data = _create_binding(tenant, mv, ot, fg)
    binding_id = binding_data["id"]
    assert binding_data["status"] == "active"
    assert binding_data["input_mapping"] == DEFAULT_MAPPING

    # A second binding on the same target property is refused (rebind instead).
    duplicate = _post(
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
    assert duplicate.status_code == 409

    result = _post(tenant, f"/v1/ml/bindings/{binding_id}/materialize")
    assert result.status_code == 200, result.content
    body = result.json()
    run_id = body["run_id"]
    assert body["model_version"]["version"] == 1
    assert len(body["written"]) == 2 and body["written"][0]["value"] == expected_v1(24, 5000.0)

    # Object property is written through schema validation (version bumped).
    obj = Object.objects.get(id=objects["c1"].id)
    assert obj.properties["churn_risk"] == expected_v1(24, 5000.0)
    assert obj.version == 2

    # Prediction rows carry model version, computed-at, lineage run id, marking.
    rows = list(PredictionValue.objects.filter(tenant_id=tenant, binding_id=binding_id))
    assert len(rows) == 2
    for row in rows:
        assert str(row.model_version_id) == str(mv.id)
        assert row.lineage_run_id == run_id
        assert row.computed_at is not None
        assert row.had_previous_value is False

    # Receipt: materialization with undo handle.
    receipt = Receipt.objects.get(tenant_id=tenant, action="model.prediction_materialized")
    assert receipt.resource_id == binding_id
    assert receipt.details["run_id"] == run_id
    assert receipt.undo["undoable"] is True

    # Lineage: feature group + model version -> process -> object output node.
    process_urn = f"action:model_binding:{binding_id}"
    in_urns = {f"dataset:feature_group:{fg.id}", f"object:model_version:{mv.id}"}
    process_node = LineageNode.objects.get(tenant_id=tenant, urn=process_urn)
    for urn in in_urns:
        source = LineageNode.objects.get(tenant_id=tenant, urn=urn)
        edge = LineageEdge.objects.get(
            tenant_id=tenant, source=source, target=process_node, edge_type="consumes"
        )
        assert edge.metadata["model_binding"]["run_id"] == run_id
    out_node = LineageNode.objects.get(
        tenant_id=tenant, urn=f"object:ontology_object:{objects['c1'].id}"
    )
    out_edge = LineageEdge.objects.get(
        tenant_id=tenant, source=process_node, target=out_node, edge_type="produced_by"
    )
    facet = out_edge.metadata[MARKINGS_FACET]
    assert facet["result"] == {"level": "UNCLASSIFIED", "compartments": []}
    assert out_node.metadata["model_version_id"] == str(mv.id)

    # Acceptance (a): reading the object returns the derived property + model version.
    read = _get(tenant, f"/v1/ontology/objects/{objects['c1'].id}")
    assert read.status_code == 200
    read_body = read.json()
    assert read_body["properties"]["churn_risk"] == expected_v1(24, 5000.0)
    derived = read_body["model_properties"]["churn_risk"]
    assert derived["value"] == expected_v1(24, 5000.0)
    assert derived["model_version"]["version"] == 1
    assert derived["model_version"]["id"] == str(mv.id)
    assert derived["lineage_run_id"] == run_id
    assert derived["computed_at"]
    assert derived["binding_id"] == binding_id

    values = _get(tenant, f"/v1/ml/bindings/{binding_id}/values?object_id={objects['c1'].id}")
    assert values.status_code == 200
    (value_row,) = values.json()
    assert value_row["value"] == expected_v1(24, 5000.0)
    assert value_row["model_version"]["version"] == 1


def test_materialize_refuses_model_not_deployed_and_missing_entity_rows(tmp_path):
    tenant = _tenant()
    ot, _objects = make_ontology(tenant, rows=(("c9", 1, 1.0),), type_name="Unmatched")
    fg, _ = make_features(tenant, rows=(("c1", 24, 5000.0),))
    _model, mv, endpoint = make_model(tenant, tmp_path, version=1)

    # Bound model has an active endpoint; binding creation works.
    binding = ModelBinding.objects.create(
        tenant_id=tenant,
        realm="ac-realm",
        model_version=mv,
        object_type=ot,
        target_property="churn_risk",
        feature_group=fg,
        entity_key_property="customer_id",
        input_mapping=DEFAULT_MAPPING,
        status="active",
    )
    endpoint.status = "inactive"
    endpoint.save(update_fields=["status", "updated_at"])
    refused = _post(tenant, f"/v1/ml/bindings/{binding.id}/materialize")
    assert refused.status_code == 403
    assert "model_not_deployed" in refused.content.decode()
    assert Receipt.objects.filter(
        tenant_id=tenant, kind=Receipt.Kind.DENIAL, action="model.materialization_denied"
    ).exists()

    endpoint.status = "active"
    endpoint.save(update_fields=["status", "updated_at"])
    no_match = _post(tenant, f"/v1/ml/bindings/{binding.id}/materialize")
    assert no_match.status_code == 403
    assert "no_entities_to_materialize" in no_match.content.decode()
    assert not PredictionValue.objects.filter(tenant_id=tenant).exists()


# AC-08-014 — read path, marking enforcement, cross-tenant refusal.


def test_marking_gate_masks_predictions_and_cross_tenant_is_refused(tmp_path):
    tenant = _tenant()
    other_tenant = _tenant()
    ot, objects = make_ontology(tenant)
    fg, features = make_features(tenant)
    _model, mv, _endpoint = make_model(tenant, tmp_path, version=1)
    attach_marking(
        tenant,
        resource_type="feature_group",
        resource_id=str(fg.id),
        level="CONFIDENTIAL",
        compartments=[],
        actor="u-admin",
    )
    binding = _create_binding(tenant, mv, ot, fg)
    binding_id = binding["id"]
    materialized = _post(tenant, f"/v1/ml/bindings/{binding_id}/materialize")
    assert materialized.status_code == 200
    assert materialized.json()["marking"]["level"] == "CONFIDENTIAL"

    # Derived marking propagates to the prediction rows and the property resource.
    row = PredictionValue.objects.filter(tenant_id=tenant, binding_id=binding_id).first()
    assert row.marking_level == "CONFIDENTIAL"
    property_id = f"{ot.name}.churn_risk"
    property_marking = effective_marking(tenant, "property", property_id)
    assert property_marking.level == "CONFIDENTIAL"

    # A caller without clearance is denied: masked property, no model value.
    denied_read = _get(tenant, f"/v1/ontology/objects/{objects['c1'].id}", roles=("voyant-admin",))
    assert denied_read.status_code == 200
    assert denied_read.json()["properties"]["churn_risk"] == MASKED_VALUE
    assert "churn_risk" not in denied_read.json()["model_properties"]
    assert Receipt.objects.filter(
        tenant_id=tenant, kind=Receipt.Kind.DENIAL, action="marking.access_denied"
    ).exists()

    denied_values = _get(
        tenant,
        f"/v1/ml/bindings/{binding_id}/values?object_id={objects['c1'].id}",
        roles=("voyant-admin",),
    )
    assert denied_values.status_code == 403

    # A cleared caller reads the value with model version metadata.
    cleared_read = _get(
        tenant,
        f"/v1/ontology/objects/{objects['c1'].id}",
        roles=("voyant-admin", "confidential-reader"),
    )
    assert cleared_read.status_code == 200
    cleared = cleared_read.json()
    assert cleared["properties"]["churn_risk"] == expected_v1(24, 5000.0)
    assert cleared["model_properties"]["churn_risk"]["model_version"]["version"] == 1

    cleared_values = _get(
        tenant,
        f"/v1/ml/bindings/{binding_id}/values?object_id={objects['c1'].id}",
        roles=("voyant-admin", "confidential-reader"),
    )
    assert cleared_values.status_code == 200
    assert cleared_values.json()[0]["value"] == expected_v1(24, 5000.0)

    # Cross-tenant reads/writes are refused 404 and never touch the binding.
    assert _get(other_tenant, f"/v1/ml/bindings/{binding_id}").status_code == 404
    assert _get(other_tenant, f"/v1/ml/bindings/{binding_id}/values").status_code == 404
    assert _post(other_tenant, f"/v1/ml/bindings/{binding_id}/materialize").status_code == 404
    assert (
        _post(other_tenant, f"/v1/ml/bindings/{binding_id}/undo", {"run_id": "x"}).status_code
        == 404
    )
    assert (
        _post(
            other_tenant,
            f"/v1/ml/bindings/{binding_id}/rebind",
            {"model_version_id": str(mv.id), "reason": "cross-tenant"},
        ).status_code
        == 404
    )
    assert _get(other_tenant, f"/v1/ontology/objects/{objects['c1'].id}").status_code == 404
    assert not ModelBinding.objects.filter(tenant_id=other_tenant).exists()


# AC-08-015 — human-approved rebind auditable/reversible + undo + REJECT-SELF.


def test_rebind_is_human_approved_auditable_and_undo_restores_values(tmp_path):
    tenant = _tenant()
    ot, objects = make_ontology(tenant)
    fg, _features = make_features(tenant)
    _m1, mv1, _e1 = make_model(
        tenant, tmp_path, model_name="churn", version=1, model_cls=ChurnScoreModel
    )
    _m2, mv2, _e2 = make_model(
        tenant, tmp_path, model_name="risk", version=2, model_cls=RiskScoreModel
    )
    binding = _create_binding(tenant, mv1, ot, fg)
    binding_id = binding["id"]

    first = _post(tenant, f"/v1/ml/bindings/{binding_id}/materialize")
    assert first.status_code == 200
    first_run = first.json()["run_id"]
    assert Object.objects.get(id=objects["c1"].id).properties["churn_risk"] == expected_v1(
        24, 5000.0
    )

    # Undo the first run: prior state restored (property absent), new run + inverse receipt.
    undo1 = _post(
        tenant,
        f"/v1/ml/bindings/{binding_id}/undo",
        {"run_id": first_run},
        uid="u-operator",
    )
    assert undo1.status_code == 200, undo1.content
    undo1_body = undo1.json()
    assert undo1_body["original_run_id"] == first_run
    assert undo1_body["run_id"] != first_run
    assert Object.objects.get(id=objects["c1"].id).properties.get("churn_risk") is None
    original_receipt = Receipt.objects.get(
        tenant_id=tenant, action="model.prediction_materialized", details__run_id=first_run
    )
    inverse = Receipt.objects.get(tenant_id=tenant, action="model.prediction_undone")
    assert inverse.kind == Receipt.Kind.INVERSE
    assert inverse.parent_id == original_receipt.id
    assert inverse.details["references_run_id"] == first_run

    # Undo again is refused (the run has no un-undone rows).
    again = _post(tenant, f"/v1/ml/bindings/{binding_id}/undo", {"run_id": first_run})
    assert again.status_code == 403
    assert "nothing_to_undo" in again.content.decode()

    # Re-materialize v1 so there is a value to restore after the v2 undo.
    restarted = _post(tenant, f"/v1/ml/bindings/{binding_id}/materialize")
    assert restarted.status_code == 200
    v1_run = restarted.json()["run_id"]
    v1_value = expected_v1(24, 5000.0)

    # Request rebind to v2: ONE approval item, revision pending, binding unchanged.
    requested = _post(
        tenant,
        f"/v1/ml/bindings/{binding_id}/rebind",
        {"model_version_id": str(mv2.id), "reason": "promote risk model v2"},
        uid="u-requester",
    )
    assert requested.status_code == 200, requested.content
    revision = requested.json()
    assert revision["status"] == "pending"
    approval = ApprovalRequest.objects.get(tenant_id=tenant, id=revision["approval_request_id"])
    assert approval.request_type == ApprovalRequest.RequestType.ACTION_EXECUTION
    assert approval.resource_type == "ModelBinding"
    assert approval.resource_id == binding_id
    assert approval.metadata["verb"] == "model.binding_rebind"
    assert approval.metadata["to_model_version_id"] == str(mv2.id)
    assert approval.requester_id == "u-requester"
    assert ModelBinding.objects.get(id=binding_id).model_version_id == mv1.id

    # Re-POSTing rebind returns the same pending revision (no second item).
    re_post = _post(
        tenant,
        f"/v1/ml/bindings/{binding_id}/rebind",
        {"model_version_id": str(mv2.id), "reason": "again"},
        uid="u-requester",
    )
    assert re_post.status_code == 200
    assert re_post.json()["id"] == revision["id"]
    assert (
        ApprovalRequest.objects.filter(
            tenant_id=tenant, resource_type="ModelBinding", resource_id=binding_id
        ).count()
        == 1
    )

    # Apply before approval is refused (fail-closed, receipted).
    early = _post(tenant, f"/v1/ml/bindings/{binding_id}/apply-rebind", uid="u-requester")
    assert early.status_code == 403
    assert "rebind_not_approved" in early.content.decode()
    assert ModelBinding.objects.get(id=binding_id).model_version_id == mv1.id

    # REJECT-SELF: the requester cannot approve their own rebind item.
    with pytest.raises(ApprovalRefused):
        ApprovalService.approve(tenant, str(approval.id), approver_id="u-requester")
    assert ModelBinding.objects.get(id=binding_id).model_version_id == mv1.id
    assert Receipt.objects.filter(tenant_id=tenant, kind=Receipt.Kind.DENIAL).exists()

    # A human approver approves; apply flips the binding version with audit trail.
    ApprovalService.approve(tenant, str(approval.id), approver_id="u-approver", reason="ok")
    applied = _post(tenant, f"/v1/ml/bindings/{binding_id}/apply-rebind", uid="u-operator")
    assert applied.status_code == 200, applied.content
    applied_body = applied.json()
    assert applied_body["model_version_id"] == str(mv2.id)
    (applied_rev,) = [r for r in applied_body["revisions"] if r["id"] == revision["id"]]
    assert applied_rev["status"] == "applied"
    assert applied_rev["approver_id"] == "u-approver"
    assert applied_rev["applied_at"]
    rebound_receipt = Receipt.objects.get(tenant_id=tenant, action="model.binding_rebound")
    assert rebound_receipt.before == {"model_version_id": str(mv1.id)}
    assert rebound_receipt.after["model_version_id"] == str(mv2.id)
    assert rebound_receipt.after["approver_id"] == "u-approver"
    assert rebound_receipt.undo["undoable"] is True
    assert AuditLog.objects.filter(
        tenant_id=tenant, action="model.binding.rebound", resource_id=binding_id
    ).exists()

    # No pending revision left → apply again refused.
    assert _post(tenant, f"/v1/ml/bindings/{binding_id}/apply-rebind").status_code == 403

    # Materialize v2: new prediction value, read returns model version 2.
    second = _post(tenant, f"/v1/ml/bindings/{binding_id}/materialize")
    assert second.status_code == 200
    v2_run = second.json()["run_id"]
    v2_value = expected_v2(24, 5000.0)
    assert v2_value != v1_value
    assert Object.objects.get(id=objects["c1"].id).properties["churn_risk"] == v2_value
    read = _get(tenant, f"/v1/ontology/objects/{objects['c1'].id}")
    assert read.json()["model_properties"]["churn_risk"]["model_version"]["version"] == 2

    # Undo the v2 run restores the previous v1 property value (reversibility).
    undo2 = _post(tenant, f"/v1/ml/bindings/{binding_id}/undo", {"run_id": v2_run})
    assert undo2.status_code == 200
    assert undo2.json()["restored"][0]["action"] == "restored_previous"
    restored_obj = Object.objects.get(id=objects["c1"].id)
    assert restored_obj.properties["churn_risk"] == v1_value
    read_after = _get(tenant, f"/v1/ontology/objects/{objects['c1'].id}")
    assert read_after.json()["model_properties"]["churn_risk"]["value"] == v1_value
    assert read_after.json()["model_properties"]["churn_risk"]["model_version"]["version"] == 1
    assert read_after.json()["model_properties"]["churn_risk"]["lineage_run_id"] == v1_run

    # Rebind back to v1 is a new approved change; the revision trail keeps both.
    back = _post(
        tenant,
        f"/v1/ml/bindings/{binding_id}/rebind",
        {"model_version_id": str(mv1.id), "reason": "revert to v1"},
        uid="u-requester",
    )
    assert back.status_code == 200
    back_revision = back.json()
    ApprovalService.approve(tenant, back_revision["approval_request_id"], approver_id="u-approver")
    reverted = _post(tenant, f"/v1/ml/bindings/{binding_id}/apply-rebind")
    assert reverted.status_code == 200
    assert reverted.json()["model_version_id"] == str(mv1.id)
    revisions = list(
        BindingRevision.objects.filter(tenant_id=tenant, binding_id=binding_id).order_by(
            "created_at"
        )
    )
    assert [r.status for r in revisions] == ["applied", "applied"]
    assert [str(r.to_model_version_id) for r in revisions] == [str(mv2.id), str(mv1.id)]
