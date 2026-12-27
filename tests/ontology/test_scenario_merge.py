"""Ontology scenario merge — human-approved gate (T-05 · Phase 1.7).

Real-stack nodes: the approvals decision gate, receipt ledger, the ontology
ORM (the merged type really lands) and the REST handler. A draft scenario
never self-approves; a pending, rejected or auto-approved item never merges.
"""

from __future__ import annotations

import uuid

import pytest
from django.test import RequestFactory

from apps.approvals.decision_gate import ApprovalRefused
from apps.approvals.models import ApprovalRequest, ApprovalRule
from apps.approvals.services import ApprovalService
from apps.governance.models_receipts import Receipt
from apps.ontology.branching_api import merge_scenario
from apps.ontology.models import ObjectType
from apps.ontology.scenario_merge import (
    MERGE_DENIED_ACTION,
    MERGED_ACTION,
    ScenarioMergeRefused,
    apply_scenario_merge,
    request_scenario_merge,
)
from apps.ontology.scenarios import ScenarioService, ScenarioStatus
from tests.auth_support import TokenSession, jwks_patched

pytestmark = pytest.mark.django_db

_TOKENS = TokenSession()


@pytest.fixture(autouse=True)
def _identity():
    with jwks_patched():
        yield
        _TOKENS.unbind()


def _tenant() -> str:
    return f"tenant-scenario-merge-{uuid.uuid4().hex[:8]}"


def _scenario(tenant: str, type_name: str = "VipCustomer"):
    svc = ScenarioService(tenant_id=tenant)
    scenario = svc.create_scenario("add vip type", "merge guard")
    svc.apply_change(scenario.id, "add_type", {"name": type_name})
    return svc, scenario


def test_draft_scenario_never_self_approves_or_merges():
    tenant = _tenant()
    svc, scenario = _scenario(tenant, "NoSelfApproveType")

    result = svc.merge_to_main(scenario.id)

    assert result.success is False
    assert "Must be approved first" in result.message
    assert scenario.status == ScenarioStatus.DRAFT
    assert not ObjectType.objects.filter(tenant_id=tenant, name="NoSelfApproveType").exists()


def test_pending_merge_item_refuses_with_denial_receipt():
    tenant = _tenant()
    svc, scenario = _scenario(tenant, "PendingMergeType")
    request_scenario_merge(scenario, actor="agent-merge", realm="default")

    with pytest.raises(ScenarioMergeRefused) as exc:
        apply_scenario_merge(scenario, actor="agent-merge")

    assert exc.value.code == "no_approved_merge"
    assert exc.value.denial_receipt_id
    denial = Receipt.objects.get(id=exc.value.denial_receipt_id)
    assert denial.kind == Receipt.Kind.DENIAL
    assert denial.action == MERGE_DENIED_ACTION
    assert denial.details["code"] == "no_approved_merge"
    scenario = svc.get_scenario(scenario.id)
    assert scenario.status == ScenarioStatus.DRAFT
    assert not ObjectType.objects.filter(tenant_id=tenant, name="PendingMergeType").exists()


def test_requester_self_approve_is_refused_with_denial_receipt():
    tenant = _tenant()
    _, scenario = _scenario(tenant, "SelfApproveMergeType")
    item = request_scenario_merge(scenario, actor="agent-merge", realm="default")

    for decide in (ApprovalService.approve, ApprovalService.reject):
        with pytest.raises(ApprovalRefused) as exc:
            decide(tenant_id=tenant, request_id=str(item.id), approver_id="agent-merge")
        assert exc.value.code == "self_approval_denied"
        receipt = Receipt.objects.get(id=exc.value.denial_receipt_id)
        assert receipt.kind == Receipt.Kind.DENIAL
        assert receipt.details["code"] == "self_approval_denied"

    item.refresh_from_db()
    assert item.status == ApprovalRequest.Status.PENDING
    assert not ObjectType.objects.filter(tenant_id=tenant, name="SelfApproveMergeType").exists()


def test_human_approve_then_apply_merges_and_receipts():
    tenant = _tenant()
    svc, scenario = _scenario(tenant, "ApprovedMergeType")
    item = request_scenario_merge(scenario, actor="agent-merge", realm="default")

    ApprovalService.approve(tenant, str(item.id), approver_id="human-lead", reason="checked diff")
    result = apply_scenario_merge(scenario, actor="agent-merge")

    assert result.success is True
    assert result.applied_changes == 1
    scenario = svc.get_scenario(scenario.id)
    assert scenario.status == ScenarioStatus.MERGED
    assert ObjectType.objects.filter(tenant_id=tenant, name="ApprovedMergeType").exists()
    merged = Receipt.objects.get(tenant_id=tenant, kind=Receipt.Kind.MUTATION, action=MERGED_ACTION)
    assert merged.details["approval_request_id"] == str(item.id)
    assert merged.details["approver_id"] == "human-lead"
    assert merged.after["status"] == ScenarioStatus.MERGED


def test_rejected_item_never_merges():
    tenant = _tenant()
    svc, scenario = _scenario(tenant, "RejectedMergeType")
    item = request_scenario_merge(scenario, actor="agent-merge", realm="default")
    ApprovalService.reject(tenant, str(item.id), approver_id="human-lead", reason="not now")

    with pytest.raises(ScenarioMergeRefused) as exc:
        apply_scenario_merge(scenario, actor="agent-merge")

    assert exc.value.code == "merge_rejected"
    assert Receipt.objects.filter(id=exc.value.denial_receipt_id).exists()
    assert svc.get_scenario(scenario.id).status == ScenarioStatus.DRAFT
    assert not ObjectType.objects.filter(tenant_id=tenant, name="RejectedMergeType").exists()


def test_auto_approve_rule_never_merges():
    tenant = _tenant()
    _, scenario = _scenario(tenant, "AutoApproveMergeType")
    ApprovalRule.objects.create(
        tenant_id=tenant,
        name="auto-approve-everything",
        request_type=ApprovalRequest.RequestType.ACTION_EXECUTION,
        auto_approve_conditions={"max_risk_score": 9999},
        enabled=True,
    )

    item = request_scenario_merge(scenario, actor="agent-merge", realm="default")
    assert item.status == ApprovalRequest.Status.APPROVED
    assert item.approver_id == "system-auto-approve"

    with pytest.raises(ScenarioMergeRefused) as exc:
        apply_scenario_merge(scenario, actor="agent-merge")
    assert exc.value.code == "human_only"
    assert Receipt.objects.filter(id=exc.value.denial_receipt_id).exists()
    assert not ObjectType.objects.filter(tenant_id=tenant, name="AutoApproveMergeType").exists()


def test_merge_endpoint_returns_pending_then_applies_after_human_approval():
    tenant = _tenant()
    svc, scenario = _scenario(tenant, "EndpointMergeType")
    headers = _TOKENS.headers(tenant=tenant, uid="agent-merge", bind_context=True)
    request = RequestFactory().post(f"/v1/ontology/scenarios/{scenario.id}/merge", headers=headers)

    first = merge_scenario(request, scenario.id)
    assert first["status"] == "pending-approval"
    assert first["approval_request_id"]
    assert not ObjectType.objects.filter(tenant_id=tenant, name="EndpointMergeType").exists()

    ApprovalService.approve(tenant, first["approval_request_id"], approver_id="human-lead")
    second = merge_scenario(request, scenario.id)

    assert second["status"] == "merged"
    assert second["success"] is True
    assert second["approval_request_id"] == first["approval_request_id"]
    assert svc.get_scenario(scenario.id).status == ScenarioStatus.MERGED
    assert ObjectType.objects.filter(tenant_id=tenant, name="EndpointMergeType").exists()
