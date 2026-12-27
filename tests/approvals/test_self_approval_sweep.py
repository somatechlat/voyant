"""Phase 1.7 — T-05 self-approval guard sweep (AC-07-003).

Inventory of every approval-capable endpoint and UI control in the tree, and
the real-stack proof that:

* the ONE decision gate (``apps/approvals/decision_gate.py::gate_decision`` via
  ``ApprovalService.approve`` / ``reject``) refuses the requester's own
  decision on every verb that holds an approval item — service DENY with a
  denial receipt, state unchanged;
* only ``apps/approvals/services.py`` writes an approval decision status (no
  module patches the decision state directly);
* every decision UI control consumes the frozen server verdict
  (``can_decide`` / ``decide_block_reason``) — none re-derives the verdict
  from ``requester_id`` (SR-08);
* verbs that have no approval item yet are recorded honestly below (they are
  owed at M6/M7, not claimed as guarded).

Approval-capable surfaces (verb → module):
  approvals queue approve/reject → apps/approvals/api.py
  enable (schedule)              → apps/scraper/scheduler/service.py
  enable (agent activation)      → apps/ml_platform/activation.py
  deploy (model version)         → apps/ml_platform/api_serving.py
  release (scenario merge)       → apps/ontology/scenario_merge.py
  rebind (model binding)         → apps/ml_platform/binding_service.py
"""

from __future__ import annotations

import json
import re
import uuid
from pathlib import Path

import pytest
from django.test import Client

from apps.approvals.decision_gate import ApprovalRefused
from apps.approvals.models import ApprovalRequest
from apps.approvals.services import ApprovalService
from apps.core.config import get_settings
from apps.evals.gate import bind_suite
from apps.evals.models import EvalSuite, EvalTestCase, Evaluator
from apps.evals.runner import SuiteRunner
from apps.governance.models_receipts import Receipt
from apps.ml_platform.activation import ActivationDenied, apply_activation, request_activation
from apps.ml_platform.models import AgentDefinition
from apps.ontology.scenario_merge import (
    ScenarioMergeRefused,
    apply_scenario_merge,
    request_scenario_merge,
)
from apps.ontology.scenarios import ScenarioService
from apps.scraper.models import ScrapeJob, ScrapeSchedule
from apps.scraper.scheduler.service import ScheduleEnableRefused, apply_enable, request_enable
from tests.auth_support import TokenSession, jwks_patched

pytestmark = pytest.mark.django_db

ROOT = Path(__file__).resolve().parents[2]

#: verb → module that owns the approval request / decision surface.
APPROVAL_SURFACES = {
    "approve/reject (approvals queue)": "apps/approvals/api.py",
    "enable (schedule)": "apps/scraper/scheduler/service.py",
    "enable (agent activation)": "apps/ml_platform/activation.py",
    "deploy (model version)": "apps/ml_platform/api_serving.py",
    "release (scenario merge)": "apps/ontology/scenario_merge.py",
    "rebind (model binding)": "apps/ml_platform/binding_service.py",
}

#: Decision UI controls → module; each must consume the server verdict.
DECISION_UI_CONTROLS = {
    "approvals decision bar": "dashboard/src/components/approvals/approval-decision-bar.ts",
    "approvals inbox view": "dashboard/src/views/view-approvals.ts",
    "shell inbox pane": "dashboard/src/components/shell/shell-inbox-pane.ts",
}

#: Verbs with NO approval item in the tree yet — honest gap record (owed at
#: M6/M7). The paths below hold the direct write; the test fails when one of
#: them grows an approval path so this table stays true.
VERBS_WITHOUT_APPROVAL_ITEM = {
    "publish": ("apps/dashboard_builder/api.py", "dashboard publish approval is AC-11-904 (M7)"),
    "train": ("apps/ml_platform/mlflow_runs.py", "no training-run verb exists (M6 V3)"),
    "release manifest": (
        "apps/versioning/api.py",
        "manifest release is a permissioned direct write; human-only release gate is M6",
    ),
    "share": ("apps/workspaces/api.py", "marketplace share approval is AC-21-011 (M7)"),
}

_TOKENS = TokenSession()


@pytest.fixture(autouse=True)
def _identity():
    with jwks_patched():
        yield
        _TOKENS.unbind()


def _tenant() -> str:
    return f"tenant-t05-sweep-{uuid.uuid4().hex[:8]}"


def _source(rel: str) -> str:
    return (ROOT / rel).read_text(encoding="utf-8")


def _headers(tenant: str, uid: str) -> dict[str, str]:
    return _TOKENS.headers(tenant=tenant, uid=uid, bind_context=True)


# ---------------------------------------------------------------------------
# Source sweep — one decision writer, every surface on the shared gate, every
# decision control on the server verdict.
# ---------------------------------------------------------------------------


def test_only_the_approvals_service_writes_an_approval_decision():
    """No module outside ``apps/approvals/services.py`` sets APPROVED/REJECTED."""
    pattern = re.compile(r"\.status\s*=\s*ApprovalRequest\.Status\.(APPROVED|REJECTED)")
    writers: set[str] = set()
    auto_approve_markers: set[str] = set()
    for path in sorted((ROOT / "apps").rglob("*.py")):
        if "__pycache__" in path.parts or "migrations" in path.parts:
            continue
        source = path.read_text(encoding="utf-8")
        if pattern.search(source):
            writers.add(str(path.relative_to(ROOT)))
        if "Auto-approve for convenience" in source:
            auto_approve_markers.add(str(path.relative_to(ROOT)))
    assert writers == {"apps/approvals/services.py"}, (
        "T-05: approval decisions must be written only by the approvals service"
    )
    assert auto_approve_markers == set(), (
        f"T-05: a surface still auto-approves its own state: {sorted(auto_approve_markers)}"
    )


@pytest.mark.parametrize("surface", sorted(APPROVAL_SURFACES))
def test_every_approval_capable_surface_uses_the_shared_approvals_gate(surface):
    source = _source(APPROVAL_SURFACES[surface])
    assert any(
        marker in source for marker in ("ApprovalService", "gate_decision", "decision_gate")
    ), f"T-05: {surface} must route through the shared approvals gate/service"
    assert any(
        marker in source
        for marker in (
            "REJECT-SELF",
            "human_decided",
            "self_approval_denied",
            "ApprovalRefused",
            "request_deployment_approval",
        )
    ), f"T-05: {surface} must carry the self-approval refusal law"


@pytest.mark.parametrize("control", sorted(DECISION_UI_CONTROLS))
def test_every_decision_ui_control_consumes_the_server_verdict(control):
    source = _source(DECISION_UI_CONTROLS[control])
    assert "can_decide" in source, f"T-05 UI: {control} must consume can_decide"
    assert "decide_block_reason" in source, f"T-05 UI: {control} must consume decide_block_reason"
    assert "me === item.requester_id" not in source, (
        f"T-05 UI: {control} must not derive the verdict from the requester id (SR-08)"
    )


@pytest.mark.parametrize("verb", sorted(VERBS_WITHOUT_APPROVAL_ITEM))
def test_verbs_without_an_approval_item_are_recorded_honestly(verb):
    """The remaining plan verbs have no approval item yet — never claimed guarded."""
    path, owed = VERBS_WITHOUT_APPROVAL_ITEM[verb]
    source = _source(path)
    assert "ApprovalService" not in source, (
        f"T-05 sweep is stale: {verb} now holds an approval item ({owed}) — "
        "add it to the self-approve refusal suite"
    )


# ---------------------------------------------------------------------------
# Real-stack refusal per verb — requester self-approve AND self-reject are
# refused service-side with a denial receipt; the item stays pending.
# ---------------------------------------------------------------------------


def _schedule_item(tenant: str) -> tuple[ApprovalRequest, ScrapeSchedule]:
    job = ScrapeJob.objects.create(tenant_id=tenant, urls=["https://example.test/"])
    schedule = ScrapeSchedule.objects.create(
        task=job, tenant_id=tenant, cron_expr="0 6 * * *", timezone="UTC", enabled=False
    )
    item = request_enable(tenant, str(schedule.id), "agent-sweep-requester")
    return item, schedule


def _activation_item(tenant: str) -> tuple[ApprovalRequest, AgentDefinition]:
    agent = AgentDefinition.objects.create(
        tenant_id=tenant, name="agent-sweep", system_prompt="governed"
    )
    suite = EvalSuite.objects.create(tenant_id=tenant, name="sweep-suite")
    for order, (name, text) in enumerate((("c1", "alpha"), ("c2", "beta"))):
        EvalTestCase.objects.create(
            tenant_id=tenant, suite=suite, name=name, input=text, expected=text, order=order
        )
    Evaluator.objects.create(
        tenant_id=tenant, suite=suite, key="exact_match", label="exact", params={}
    )
    bind_suite(tenant, str(agent.id), suite, target_label="sweep-target")
    SuiteRunner(lambda case_input: case_input).run(
        suite,
        target_label="sweep-target",
        tenant_id=tenant,
        realm=get_settings().keycloak_realm,
    )
    item = request_activation(agent, actor="agent-sweep-requester")
    return item, agent


def _deploy_item(tenant: str) -> tuple[ApprovalRequest, None]:
    item = ApprovalService.request_deployment_approval(
        tenant_id=tenant,
        realm="default",
        model_version_id="mv-sweep-0001",
        model_name="cfg-model-01",
        version=1,
        requester_id="agent-sweep-requester",
    )
    return item, None


def _merge_item(tenant: str):
    svc = ScenarioService(tenant_id=tenant)
    scenario = svc.create_scenario("sweep-scenario", "merge guard")
    svc.apply_change(scenario.id, "add_type", {"name": "SweepType"})
    item = request_scenario_merge(scenario, actor="agent-sweep-requester", realm="default")
    return item, scenario, svc


VERB_FACTORIES = {
    "enable-schedule": _schedule_item,
    "enable-activation": _activation_item,
    "deploy": _deploy_item,
    "release-merge": _merge_item,
}


@pytest.mark.parametrize("verb", sorted(VERB_FACTORIES))
def test_requester_self_approve_and_self_reject_are_refused_with_denial_receipt(verb):
    tenant = _tenant()
    created = VERB_FACTORIES[verb](tenant)
    item = created[0]
    assert item.status == ApprovalRequest.Status.PENDING
    requester = item.requester_id

    for decide in (ApprovalService.approve, ApprovalService.reject):
        with pytest.raises(ApprovalRefused) as exc:
            decide(tenant_id=tenant, request_id=str(item.id), approver_id=requester, reason="self")
        assert exc.value.code == "self_approval_denied"
        assert exc.value.denial_receipt_id
        receipt = Receipt.objects.get(id=exc.value.denial_receipt_id)
        assert receipt.kind == Receipt.Kind.DENIAL
        assert receipt.outcome == Receipt.Outcome.DENIED
        assert receipt.details["code"] == "self_approval_denied"
        assert receipt.resource_id == str(item.id)

    item.refresh_from_db()
    assert item.status == ApprovalRequest.Status.PENDING
    assert not Receipt.objects.filter(
        tenant_id=tenant,
        kind=Receipt.Kind.MUTATION,
        action__in=["approval.approved", "approval.rejected"],
        resource_id=str(item.id),
    ).exists()


def test_refused_self_approval_never_enables_a_schedule_or_activates_an_agent():
    tenant = _tenant()
    schedule_item, schedule = _schedule_item(tenant)
    with pytest.raises(ApprovalRefused):
        ApprovalService.approve(
            tenant_id=tenant, request_id=str(schedule_item.id), approver_id="agent-sweep-requester"
        )
    with pytest.raises(ScheduleEnableRefused) as schedule_exc:
        apply_enable(tenant, str(schedule.id))
    assert schedule_exc.value.denial_receipt_id
    schedule.refresh_from_db()
    assert schedule.enabled is False

    activation_item, agent = _activation_item(tenant)
    with pytest.raises(ApprovalRefused):
        ApprovalService.approve(
            tenant_id=tenant,
            request_id=str(activation_item.id),
            approver_id="agent-sweep-requester",
        )
    with pytest.raises(ActivationDenied) as activation_exc:
        apply_activation(agent, actor="agent-sweep-requester")
    assert activation_exc.value.code == "no_approved_activation"
    assert activation_exc.value.denial_receipt_id
    agent.refresh_from_db()
    assert agent.status == "draft"


def test_refused_self_approval_never_merges_a_scenario():
    tenant = _tenant()
    item, scenario, svc = _merge_item(tenant)
    with pytest.raises(ApprovalRefused):
        ApprovalService.approve(
            tenant_id=tenant, request_id=str(item.id), approver_id="agent-sweep-requester"
        )
    with pytest.raises(ScenarioMergeRefused) as exc:
        apply_scenario_merge(scenario, actor="agent-sweep-requester")
    assert exc.value.code == "no_approved_merge"
    assert exc.value.denial_receipt_id
    scenario = svc.get_scenario(scenario.id)
    assert scenario.status == "draft"


# ---------------------------------------------------------------------------
# API surface — PUT /v1/approvals/{id}/approve as the requester is 403 with
# the denial receipt id, and no decision receipt is written.
# ---------------------------------------------------------------------------


def test_requester_self_approve_api_is_403_with_denial_receipt():
    tenant = _tenant()
    item, _ = _deploy_item(tenant)

    response = Client().put(
        f"/v1/approvals/{item.id}/approve",
        data=json.dumps({"reason": "self-approval attempt"}),
        content_type="application/json",
        headers=_headers(tenant, "agent-sweep-requester"),
    )

    assert response.status_code == 403, response.content
    body = response.content.decode()
    assert "REJECT-SELF" in body
    denial = Receipt.objects.filter(
        tenant_id=tenant,
        kind=Receipt.Kind.DENIAL,
        action="approval.approved",
        resource_id=str(item.id),
        details__code="self_approval_denied",
    ).get()
    assert str(denial.id) in body
    item.refresh_from_db()
    assert item.status == ApprovalRequest.Status.PENDING
    assert not Receipt.objects.filter(
        tenant_id=tenant,
        kind=Receipt.Kind.MUTATION,
        action="approval.approved",
        resource_id=str(item.id),
    ).exists()
