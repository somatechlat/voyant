"""The ONE CRUCIBLE eval gate (PLAN-M3-02 · AC-07-006 · O-04 gate truth).

No agent activates without a passing gate.  :func:`evaluate_gate` is the single
source of the activation precondition — exactly one gate per concern
(RFP-CL-004) — and ``apps.ml_platform.activation`` is its consumer on every
activation path (service + API).  The gate is the hard precondition of the
two-step activation law (07 G-03 · AC-08-903): it gates even *requesting*
activation, and the human decision item that follows is never replaced by it.

Fail-closed law (RFP-S08: ``not-evaluated`` = deny):

* no suites attached to the agent → the gate cannot pass (``no_suites_attached``);
* an attached suite with no completed run against the bound target → the gate
  is unrun (``gate_unrun``) and blocks;
* a case × evaluator verdict of ``NULL`` (not-evaluated) → blocks
  (``not_evaluated``) — a missing verdict is never a pass;
* a failing case verdict → blocks (``gate_failed``) with a **per-case diff**
  (AC-07-006): expected vs. the recorded target output per failing case;
* a ``failed`` run is not evidence — only ``status="completed"`` runs count.

Evidence matching ("report pass on the target build"): a run is evidence for
the bound agent when it ran the bound suite with ``EvalRun.target_label`` equal
to the binding's ``target_label`` — the name of the agent target executed per
case.  The latest completed run is the verdict for the current build.

Aggregate metrics (``scope="aggregate"``) carry ``passed=NULL`` by design and
are informational only; the per-case verdicts are the gate truth.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from apps.evals.models import EvalGateBinding, EvalMetric, EvalRun

__all__ = [
    "CaseDiff",
    "GateVerdict",
    "SuiteGateResult",
    "bind_suite",
    "evaluate_gate",
]

# ── Verdict vocabulary (fail-closed: only CODE_PASS may activate) ──────────

CODE_PASS = "gate_pass"
CODE_NO_SUITES = "no_suites_attached"
CODE_UNRUN = "gate_unrun"
CODE_NOT_EVALUATED = "not_evaluated"
CODE_FAILED = "gate_failed"

SUITE_PASS = "pass"
SUITE_UNRUN = "unrun"
SUITE_NOT_EVALUATED = "not-evaluated"
SUITE_FAILED = "failed"

REASON_FAILED = "failed"
REASON_NOT_EVALUATED = "not-evaluated"


@dataclass(frozen=True)
class CaseDiff:
    """One per-case verdict entry — the failing/not-evaluated side of a diff.

    ``expected`` is the suite's expected output; ``output`` is the target
    output the metric scored (``None`` when older metrics predate the field —
    never fabricated).
    """

    suite_id: str
    suite_name: str
    case_name: str
    evaluator_key: str
    evaluator_label: str
    expected: Any
    output: Any
    score: float | None
    passed: bool | None
    reason: str

    def as_dict(self) -> dict[str, Any]:
        return {
            "suite_id": self.suite_id,
            "suite_name": self.suite_name,
            "case_name": self.case_name,
            "evaluator_key": self.evaluator_key,
            "evaluator_label": self.evaluator_label,
            "expected": self.expected,
            "output": self.output,
            "score": self.score,
            "passed": self.passed,
            "reason": self.reason,
        }


@dataclass(frozen=True)
class SuiteGateResult:
    """The gate verdict of one attached suite on its latest completed run."""

    suite_id: str
    suite_name: str
    target_label: str
    run_id: str  # "" when no completed run exists (gate unrun)
    status: str  # "pass" | "unrun" | "not-evaluated" | "failed"
    case_diffs: tuple[CaseDiff, ...] = ()

    def as_dict(self) -> dict[str, Any]:
        return {
            "suite_id": self.suite_id,
            "suite_name": self.suite_name,
            "target_label": self.target_label,
            "run_id": self.run_id,
            "status": self.status,
            "case_diffs": [d.as_dict() for d in self.case_diffs],
        }


@dataclass(frozen=True)
class GateVerdict:
    """The ONE eval-gate verdict for one agent's activation."""

    passed: bool
    code: str
    reasons: tuple[str, ...] = ()
    suites: tuple[SuiteGateResult, ...] = ()
    case_diffs: tuple[CaseDiff, ...] = field(default_factory=tuple)

    def as_dict(self) -> dict[str, Any]:
        return {
            "passed": self.passed,
            "code": self.code,
            "reasons": list(self.reasons),
            "suites": [s.as_dict() for s in self.suites],
            "case_diffs": [d.as_dict() for d in self.case_diffs],
        }


def bind_suite(
    tenant_id: str,
    agent_id: str,
    suite: Any,
    *,
    target_label: str,
) -> EvalGateBinding:
    """Attach one CRUCIBLE suite to an agent for the eval gate (idempotent).

    ``target_label`` is the ``EvalRun.target_label`` the gate will accept as
    evidence of "pass on the target build" — the name of the agent target the
    suite runs against.
    """
    if not tenant_id:
        raise ValueError("tenant_id is required to bind a gate suite")
    if not agent_id:
        raise ValueError("agent_id is required to bind a gate suite")
    if not target_label or not isinstance(target_label, str):
        raise ValueError("target_label must be a non-empty string")
    binding, _created = EvalGateBinding.objects.get_or_create(
        tenant_id=tenant_id,
        agent_id=agent_id,
        suite=suite,
        defaults={"target_label": target_label},
    )
    return binding


def _suite_verdict(tenant_id: str, binding: EvalGateBinding) -> SuiteGateResult:
    """Verdict of one bound suite: latest completed run vs. the full case matrix."""
    suite = binding.suite
    run = (
        EvalRun.objects.filter(
            suite_id=suite.id,
            tenant_id=tenant_id,
            target_label=binding.target_label,
            status=EvalRun.Status.COMPLETED,
        )
        .order_by("-finished_at", "-started_at")
        .first()
    )
    if run is None:
        return SuiteGateResult(
            suite_id=str(suite.id),
            suite_name=suite.name,
            target_label=binding.target_label,
            run_id="",
            status=SUITE_UNRUN,
        )

    cases = list(suite.test_cases.order_by("order", "created_at"))
    evaluators = list(suite.evaluators.order_by("order", "created_at"))
    metrics = {
        (m.test_case_id, m.evaluator_label): m
        for m in run.metrics.filter(scope=EvalMetric.Scope.CASE)
    }

    diffs: list[CaseDiff] = []
    has_failure = False
    for case in cases:
        for evaluator in evaluators:
            metric = metrics.get((case.id, evaluator.label))
            if metric is None or metric.passed is None:
                diffs.append(
                    CaseDiff(
                        suite_id=str(suite.id),
                        suite_name=suite.name,
                        case_name=case.name,
                        evaluator_key=evaluator.key,
                        evaluator_label=evaluator.label,
                        expected=case.expected,
                        output=None if metric is None else metric.output,
                        score=None if metric is None else metric.score,
                        passed=None,
                        reason=REASON_NOT_EVALUATED,
                    )
                )
            elif metric.passed is False:
                has_failure = True
                diffs.append(
                    CaseDiff(
                        suite_id=str(suite.id),
                        suite_name=suite.name,
                        case_name=case.name,
                        evaluator_key=metric.evaluator_key,
                        evaluator_label=metric.evaluator_label,
                        expected=case.expected,
                        output=metric.output,
                        score=metric.score,
                        passed=False,
                        reason=REASON_FAILED,
                    )
                )

    if not diffs:
        status = SUITE_PASS
    elif has_failure:
        status = SUITE_FAILED
    else:
        status = SUITE_NOT_EVALUATED
    return SuiteGateResult(
        suite_id=str(suite.id),
        suite_name=suite.name,
        target_label=binding.target_label,
        run_id=str(run.id),
        status=status,
        case_diffs=tuple(diffs),
    )


def evaluate_gate(tenant_id: str, agent_id: str) -> GateVerdict:
    """The eval-gate verdict for ``agent_id`` — fail-closed, always.

    Passes only when every CRUCIBLE suite attached to the agent reports pass
    on its latest completed run against the bound target build, with every
    case × evaluator verdict explicitly ``True``.  Anything else — no suites,
    unrun, not-evaluated or failing cases — blocks with per-case diffs.
    """
    bindings = list(
        EvalGateBinding.objects.filter(tenant_id=tenant_id, agent_id=agent_id)
        .select_related("suite")
        .order_by("created_at")
    )
    if not bindings:
        return GateVerdict(
            passed=False,
            code=CODE_NO_SUITES,
            reasons=(
                f"agent {agent_id!r}: no CRUCIBLE suites attached — "
                "the eval gate cannot pass (fail-closed)",
            ),
        )

    suite_results = tuple(_suite_verdict(tenant_id, binding) for binding in bindings)
    case_diffs = tuple(diff for result in suite_results for diff in result.case_diffs)
    if all(result.status == SUITE_PASS for result in suite_results):
        return GateVerdict(
            passed=True,
            code=CODE_PASS,
            reasons=("all attached CRUCIBLE suites report pass on the target build",),
            suites=suite_results,
        )

    if any(result.status == SUITE_UNRUN for result in suite_results):
        code = CODE_UNRUN
    elif any(result.status == SUITE_NOT_EVALUATED for result in suite_results):
        code = CODE_NOT_EVALUATED
    else:
        code = CODE_FAILED
    reasons = tuple(
        f"suite {result.suite_name!r} ({result.status}, target {result.target_label!r})"
        for result in suite_results
        if result.status != SUITE_PASS
    )
    return GateVerdict(
        passed=False,
        code=code,
        reasons=reasons,
        suites=suite_results,
        case_diffs=case_diffs,
    )
