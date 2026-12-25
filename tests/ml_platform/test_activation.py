"""Agent activation tests (PLAN-M3-02 · AC-07-006 · AC-08-903 · TEST LAW 1).

Agent activation is the two-step law (07 G-03 · J3) and neither step can be
skipped — at the service layer AND at the API layer (the explicit
``POST /ml/agents/{id}/activate`` verb and the ``PUT`` status update both run
the same law):

1. **CRUCIBLE gate** — impossible without a passing gate; a failing or unrun
   gate blocks with a denial receipt; ``not-evaluated`` fails closed. The gate
   is the hard precondition of even *requesting* activation, never an approval.
2. **Human decision** — the request opens exactly ONE ``action_execution``
   approval item carrying the gate verdict as evidence; ``status="active"``
   takes effect only on an approved, human-decided item. Reject/timeout ⇒
   never active; REJECT-SELF refuses the activation item service-side.

The two evaluation systems stay labeled distinctly (AC-08-008): CRUCIBLE
``AgentEvaluation`` scores can never satisfy the gate.
"""

from __future__ import annotations

import pytest
from django.test import RequestFactory
from ninja.errors import HttpError

from apps.approvals.decision_gate import ApprovalRefused
from apps.approvals.models import ApprovalRequest, ApprovalRule
from apps.approvals.services import ApprovalService
from apps.core.config import get_settings
from apps.core.models import AuditLog
from apps.evals.gate import bind_suite, evaluate_gate
from apps.evals.models import EvalMetric, EvalSuite, EvalTestCase, Evaluator
from apps.evals.runner import SuiteRunner
from apps.governance.models_receipts import Receipt
from apps.ml_platform.activation import (
    ACTIVATED_ACTION,
    ACTIVATION_AUDIT_ACTION,
    ACTIVATION_DENIED_ACTION,
    ACTIVATION_REJECTED_ACTION,
    ACTIVATION_REQUESTED_ACTION,
    ActivationDenied,
    apply_activation,
    is_activation_granted,
    request_activation,
)
from apps.ml_platform.api_agents import activate_agent_endpoint, update_agent
from apps.ml_platform.models import AgentDefinition, AgentEvaluation
from tests.auth_support import TokenSession, jwks_patched

pytestmark = pytest.mark.django_db

TENANT = "tenant-activation"
TARGET = "agent-build-a"

#: Real RS256 identities (VOY-ARCH-LAW-00, P0-E test sweep): the bare
#: X-Tenant-ID header-trust convention is gone. One genuinely signed,
#: genuinely validated ``voyant-admin`` principal (the RBACManager's
#: documented unfiltered path — the fixture rows here are realm-less) is
#: bound exactly as ``RBACMiddleware`` binds it, because these tests drive
#: direct service calls (eval runner, activation) and RequestFactory handler
#: calls alike and each reads the bound principal.
_TOKENS = TokenSession()


@pytest.fixture(autouse=True)
def _real_identity_boundary():
    with jwks_patched():
        _TOKENS.headers(tenant=TENANT, uid="u-activation", bind_context=True)
        yield
    _TOKENS.unbind()


def make_agent(name="agent-under-test"):
    return AgentDefinition.objects.create(
        tenant_id=TENANT,
        name=name,
        system_prompt="You are a governed agent.",
    )


def make_suite(name):
    suite = EvalSuite.objects.create(tenant_id=TENANT, name=name)
    for order, (case_name, case_input, expected) in enumerate(
        (("c1", "alpha", "alpha"), ("c2", "beta", "beta"))
    ):
        EvalTestCase.objects.create(
            tenant_id=TENANT,
            suite=suite,
            name=case_name,
            input=case_input,
            expected=expected,
            order=order,
        )
    Evaluator.objects.create(
        tenant_id=TENANT, suite=suite, key="exact_match", label="exact", params={}
    )
    return suite


def run_suite(suite, *, target_label, passing=True):
    outputs = {"alpha": "alpha", "beta": "beta" if passing else "BETA"}
    return SuiteRunner(lambda case_input: outputs[case_input]).run(
        suite,
        target_label=target_label,
        tenant_id=TENANT,
        # The caller's verified realm claim (the API passes the principal's
        # realm — apps/evals/runner.py refuses an unclaimed realm, VOY-ARCH-LAW-00).
        realm=get_settings().keycloak_realm,
    )


def gate_ready(name, suite_name):
    """An agent whose bound suite has a passing run on the bound target."""
    agent = make_agent(name)
    suite = make_suite(suite_name)
    bind_suite(TENANT, str(agent.id), suite, target_label=TARGET)
    run = run_suite(suite, target_label=TARGET, passing=True)
    return agent, run


def denial_receipts():
    return Receipt.objects.filter(
        tenant_id=TENANT, kind=Receipt.Kind.DENIAL, action=ACTIVATION_DENIED_ACTION
    )


def receipts(action):
    return Receipt.objects.filter(tenant_id=TENANT, action=action)


def activation_items(agent):
    return ApprovalRequest.objects.filter(
        tenant_id=TENANT,
        request_type=ApprovalRequest.RequestType.ACTION_EXECUTION,
        resource_type="AgentDefinition",
        resource_id=str(agent.id),
    )


def request_for(tenant=TENANT, method="post"):
    factory = RequestFactory()
    maker = getattr(factory, method)
    return maker(
        "/v1/ml/agents/",
        headers=_TOKENS.headers(tenant=tenant, uid="u-activation", bind_context=False),
    )


class TestActivationService:
    """The CRUCIBLE gate half (unchanged law) — now gating *requesting*."""

    def test_activation_without_gate_is_impossible(self):
        agent = make_agent("svc-no-suites")

        with pytest.raises(ActivationDenied) as exc:
            request_activation(agent, actor="admin-1")
        assert exc.value.code == "eval_gate_no_suites_attached"

        agent.refresh_from_db()
        assert agent.status == "draft"  # state never changed
        assert not activation_items(agent).exists()  # no item without a gate
        (denial,) = denial_receipts()
        assert denial.outcome == Receipt.Outcome.DENIED
        assert denial.resource_id == str(agent.id)
        assert denial.details["code"] == "eval_gate_no_suites_attached"
        assert denial.details["gate"]["passed"] is False
        assert exc.value.denial_receipt_id == str(denial.id)

    def test_unrun_gate_blocks_with_denial_receipt(self):
        agent = make_agent("svc-unrun")
        suite = make_suite("svc-unrun-suite")
        bind_suite(TENANT, str(agent.id), suite, target_label=TARGET)

        with pytest.raises(ActivationDenied) as exc:
            request_activation(agent, actor="admin-1")
        assert exc.value.code == "eval_gate_gate_unrun"
        agent.refresh_from_db()
        assert agent.status == "draft"
        assert not activation_items(agent).exists()
        (denial,) = denial_receipts()
        assert denial.details["gate"]["suites"][0]["status"] == "unrun"

    def test_failing_gate_blocks_with_per_case_diff_in_receipt(self):
        agent = make_agent("svc-failing")
        suite = make_suite("svc-failing-suite")
        bind_suite(TENANT, str(agent.id), suite, target_label=TARGET)
        run_suite(suite, target_label=TARGET, passing=False)

        with pytest.raises(ActivationDenied) as exc:
            request_activation(agent, actor="admin-1")
        assert exc.value.code == "eval_gate_gate_failed"
        agent.refresh_from_db()
        assert agent.status == "draft"
        (denial,) = denial_receipts()
        (diff,) = denial.details["gate"]["case_diffs"]
        assert diff["case_name"] == "c2"
        assert diff["expected"] == "beta"
        assert diff["output"] == "BETA"

    def test_not_evaluated_blocks_fail_closed(self):
        agent = make_agent("svc-not-evaluated")
        suite = make_suite("svc-ne-suite")
        bind_suite(TENANT, str(agent.id), suite, target_label=TARGET)
        run = run_suite(suite, target_label=TARGET, passing=True)
        run.metrics.filter(scope=EvalMetric.Scope.CASE, test_case__name="c2").update(passed=None)

        with pytest.raises(ActivationDenied) as exc:
            request_activation(agent, actor="admin-1")
        assert exc.value.code == "eval_gate_not_evaluated"
        agent.refresh_from_db()
        assert agent.status == "draft"

    def test_agent_evaluation_scores_do_not_satisfy_the_gate(self):
        """AC-08-008: the CRUCIBLE gate never reads AgentEvaluation scores."""
        agent = make_agent("svc-two-systems")
        AgentEvaluation.objects.create(
            tenant_id=TENANT,
            agent=agent,
            name="legacy-eval",
            status="completed",
            overall_score=1.0,
            run_count=5,
            passed_count=5,
        )

        with pytest.raises(ActivationDenied) as exc:
            request_activation(agent, actor="admin-1")
        assert exc.value.code == "eval_gate_no_suites_attached"
        assert evaluate_gate(TENANT, str(agent.id)).passed is False


class TestHumanDecision:
    """The human half (07 G-03 · AC-08-903): gate evidence, human decision."""

    def test_request_opens_exactly_one_item_with_gate_evidence(self):
        agent, run = gate_ready("one-item", "one-item-suite")

        item = request_activation(agent, actor="admin-1", reason="ship it")
        again = request_activation(agent, actor="admin-1")

        assert again.id == item.id  # re-requesting never opens a second item
        (only,) = list(activation_items(agent))
        assert only.id == item.id
        assert only.status == ApprovalRequest.Status.PENDING
        assert only.requester_id == "admin-1"
        assert only.metadata["verb"] == "agent.activation"
        assert only.metadata["gate"] == {
            "code": "gate_pass",
            "passed": True,
            "run_ids": [str(run.id)],
        }
        (receipt,) = receipts(ACTIVATION_REQUESTED_ACTION)
        assert receipt.kind == Receipt.Kind.MUTATION
        assert receipt.details["gate"]["run_ids"] == [str(run.id)]
        assert receipt.after["approval_request_id"] == str(item.id)

    def test_activation_impossible_before_human_approve(self):
        """Even with a PASSING gate the agent stays draft until a human says so."""
        agent, _ = gate_ready("needs-human", "needs-human-suite")

        with pytest.raises(ActivationDenied) as exc:
            request_activation(agent, actor="admin-1")
            apply_activation(agent, actor="admin-1")
        assert exc.value.code == "no_approved_activation"

        agent.refresh_from_db()
        assert agent.status == "draft"
        assert not is_activation_granted(agent)
        assert activation_items(agent).get().status == ApprovalRequest.Status.PENDING

    def test_human_approve_applies_and_receipts(self):
        agent, run = gate_ready("approve-applies", "approve-applies-suite")
        item = request_activation(agent, actor="admin-1")

        ApprovalService.approve(
            TENANT, str(item.id), approver_id="lead-9", reason="gate evidence checked"
        )
        assert apply_activation(agent, actor="admin-1") is agent

        agent.refresh_from_db()
        assert agent.status == "active"
        assert agent.activation_approval_id == str(item.id)
        assert is_activation_granted(agent)
        (mutation,) = receipts(ACTIVATED_ACTION)
        assert mutation.before == {"status": "draft"}
        assert mutation.after == {
            "status": "active",
            "approval_request_id": str(item.id),
        }
        assert mutation.details["approver_id"] == "lead-9"
        assert mutation.details["gate"]["run_ids"] == [str(run.id)]
        audit = AuditLog.objects.get(tenant_id=TENANT, action=ACTIVATION_AUDIT_ACTION)
        assert audit.details["from"] == "draft"
        assert audit.details["to"] == "active"
        assert audit.details["approver_id"] == "lead-9"
        assert not denial_receipts().exists()

    def test_grant_is_consumed_exactly_once(self):
        """Re-activating after a deactivation opens a NEW approval item."""
        agent, _ = gate_ready("consumed", "consumed-suite")
        item = request_activation(agent, actor="admin-1")
        ApprovalService.approve(TENANT, str(item.id), approver_id="lead-9")
        apply_activation(agent)
        update_agent(request_for(method="put"), str(agent.id), {"status": "draft"})
        agent.refresh_from_db()

        with pytest.raises(ActivationDenied) as exc:
            request_activation(agent, actor="admin-1")
            apply_activation(agent, actor="admin-1")
        assert exc.value.code == "no_approved_activation"
        agent.refresh_from_db()
        assert agent.status == "draft"  # the consumed grant never re-grants
        assert activation_items(agent).count() == 2  # a fresh item was opened

    def test_reject_leaves_inactive_with_rejection_receipt(self):
        agent, _ = gate_ready("reject-stays", "reject-stays-suite")
        item = request_activation(agent, actor="admin-1")

        ApprovalService.reject(TENANT, str(item.id), approver_id="lead-9", reason="no")
        with pytest.raises(ActivationDenied) as exc:
            apply_activation(agent, actor="admin-1")
        assert exc.value.code == "activation_rejected"

        agent.refresh_from_db()
        assert agent.status == "draft"
        assert not is_activation_granted(agent)
        (rejection,) = receipts(ACTIVATION_REJECTED_ACTION)
        assert rejection.kind == Receipt.Kind.DENIAL
        assert rejection.outcome == Receipt.Outcome.DENIED
        assert rejection.details["code"] == "activation_rejected"

    def test_timeout_item_never_activates(self):
        agent, _ = gate_ready("timeout-stays", "timeout-stays-suite")
        item = request_activation(agent, actor="admin-1")
        item.status = ApprovalRequest.Status.EXPIRED
        item.save(update_fields=["status"])

        with pytest.raises(ActivationDenied) as exc:
            apply_activation(agent, actor="admin-1")
        assert exc.value.code == "activation_expired"
        agent.refresh_from_db()
        assert agent.status == "draft"

    def test_reject_self_on_the_activation_item_refuses_with_denial_receipt(self):
        """REJECT-SELF (AC-AG-003) on THIS item: the requester never decides it."""
        agent, _ = gate_ready("reject-self", "reject-self-suite")
        item = request_activation(agent, actor="admin-1")

        for verb in (ApprovalService.approve, ApprovalService.reject):
            with pytest.raises(ApprovalRefused) as exc:
                verb(TENANT, str(item.id), approver_id="admin-1")
            assert "REJECT-SELF" in str(exc.value)
            assert exc.value.denial_receipt_id

        item.refresh_from_db()
        assert item.status == ApprovalRequest.Status.PENDING  # undecidable by self
        agent.refresh_from_db()
        assert agent.status == "draft"
        for verb in ("approved", "rejected"):
            assert Receipt.objects.filter(
                tenant_id=TENANT,
                kind=Receipt.Kind.DENIAL,
                action=f"approval.{verb}",
                details__code="self_approval_denied",
            ).exists()

    def test_auto_approve_rule_never_activates(self):
        """Activation approval is human-only: a rule's auto-approval is not one."""
        agent, _ = gate_ready("human-only", "human-only-suite")
        ApprovalRule.objects.create(
            tenant_id=TENANT,
            name="auto-approve-everything",
            request_type=ApprovalRequest.RequestType.ACTION_EXECUTION,
            auto_approve_conditions={"max_risk_score": 9999},
            enabled=True,
        )

        item = request_activation(agent, actor="admin-1")
        assert item.status == ApprovalRequest.Status.APPROVED
        assert item.approver_id == "system-auto-approve"

        with pytest.raises(ActivationDenied) as exc:
            apply_activation(agent, actor="admin-1")
        assert exc.value.code == "human_only"
        agent.refresh_from_db()
        assert agent.status == "draft"
        assert not is_activation_granted(agent)
        (denial,) = denial_receipts()
        assert denial.details["code"] == "human_only"


class TestActivationApi:
    def test_activate_endpoint_denied_carries_denial_receipt_id(self):
        agent = make_agent("api-no-gate")

        with pytest.raises(HttpError) as exc:
            activate_agent_endpoint(request_for(), str(agent.id))
        assert exc.value.status_code == 403
        (denial,) = denial_receipts()
        assert str(denial.id) in str(exc.value)
        agent.refresh_from_db()
        assert agent.status == "draft"
        assert not activation_items(agent).exists()

    def test_activate_endpoint_requests_human_decision(self):
        agent, _ = gate_ready("api-pending", "api-pending-suite")

        result = activate_agent_endpoint(request_for(), str(agent.id))

        assert result["activation"] == "pending-approval"
        assert result["approval_request_id"] == str(activation_items(agent).get().id)
        agent.refresh_from_db()
        assert agent.status == "draft"  # requesting is not activating

    def test_activate_endpoint_applies_after_human_approve(self):
        agent, _ = gate_ready("api-approved", "api-approved-suite")
        first = activate_agent_endpoint(request_for(), str(agent.id))
        ApprovalService.approve(TENANT, first["approval_request_id"], approver_id="lead-9")

        result = activate_agent_endpoint(request_for(), str(agent.id))

        assert result["activation"] == "active"
        assert result["approval_request_id"] == first["approval_request_id"]
        agent.refresh_from_db()
        assert agent.status == "active"
        assert receipts(ACTIVATED_ACTION).count() == 1

    def test_put_status_active_cannot_bypass_the_gate(self):
        """The former blind setattr('status') bypass is closed — law 1."""
        agent = make_agent("api-put-bypass")

        with pytest.raises(HttpError) as exc:
            update_agent(request_for(method="put"), str(agent.id), {"status": "active"})
        assert exc.value.status_code == 403
        agent.refresh_from_db()
        assert agent.status == "draft"

    def test_put_status_active_cannot_bypass_the_human_decision(self):
        """Law 2: a passing gate alone never activates through PUT either."""
        agent, _ = gate_ready("api-put-human", "api-put-human-suite")

        with pytest.raises(HttpError) as exc:
            update_agent(request_for(method="put"), str(agent.id), {"status": "active"})
        assert exc.value.status_code == 403
        assert "no_approved_activation" in str(exc.value)
        agent.refresh_from_db()
        assert agent.status == "draft"
        assert activation_items(agent).get().status == ApprovalRequest.Status.PENDING

    def test_put_status_active_applies_after_human_approve(self):
        agent, _ = gate_ready("api-put-approved", "api-put-approved-suite")
        item = request_activation(agent, actor="admin-1")
        ApprovalService.approve(TENANT, str(item.id), approver_id="lead-9")

        result = update_agent(request_for(method="put"), str(agent.id), {"status": "active"})

        assert result["status"] == "active"
        assert receipts(ACTIVATED_ACTION).count() == 1

    def test_deactivating_status_stays_an_ordinary_write(self):
        agent = make_agent("api-put-archive")
        result = update_agent(request_for(method="put"), str(agent.id), {"status": "archived"})
        assert result["status"] == "archived"

    def test_unknown_status_is_refused(self):
        agent = make_agent("api-put-unknown")
        with pytest.raises(HttpError) as exc:
            update_agent(request_for(method="put"), str(agent.id), {"status": "bogus"})
        assert exc.value.status_code == 400
