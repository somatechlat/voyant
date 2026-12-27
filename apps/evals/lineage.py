"""Eval run -> lineage event (Phase 1.4 · VOY-F-067.01).

A finished eval run writes a lineage node that links the suite, the target
agent/workflow label, the evaluator set and the score summary. The event is
emitted through the shared markings-propagation path (:mod:`apps.lineage.markings_facet`):
the suite's stored marking is the declared input, the ``run.facets.markings``
facet records inputs + joined result, and a non-least result marking is stored
on the ``eval_run`` resource so downstream read gates (Phase 1.3) apply it.
"""

from __future__ import annotations

from typing import Any

from apps.evals.models import EvalRun
from apps.governance.marking_lattice import Marking, default_lattice
from apps.governance.markings_service import attach_marking, effective_marking
from apps.lineage.markings_facet import emit_marked_build
from apps.lineage.urns import NodeSpec

__all__ = ["emit_eval_run_lineage", "eval_run_urn", "eval_suite_urn"]


def eval_suite_urn(suite_id: Any) -> str:
    """Lineage URN of an eval suite (a governed input to the run)."""
    return f"object:eval:suite:{suite_id}"


def eval_run_urn(run_id: Any) -> str:
    """Lineage URN of a finished eval run (the measured-quality node)."""
    return f"object:eval:run:{run_id}"


def emit_eval_run_lineage(run: EvalRun) -> Marking:
    """Write the eval-run lineage node + marking facet; return the marking.

    Called by :class:`apps.evals.runner.SuiteRunner` after a run completes.
    The suite's stored marking is the declared input; the joined result is
    attached to the ``eval_run`` resource when it is not the lattice least
    marking (an unmarked suite derives the least marking and writes no extra
    attachment).
    """
    suite = run.suite
    evaluators = [
        {"key": e.key, "label": e.label, "params": e.params}
        for e in suite.evaluators.order_by("order", "created_at")
    ]
    evaluator_keys = [e["key"] for e in evaluators]
    summary: dict[str, Any] = run.summary if isinstance(run.summary, dict) else {}
    suite_marking = effective_marking(run.tenant_id, "eval_suite", str(suite.id))
    suite_spec = NodeSpec(
        urn=eval_suite_urn(suite.id),
        name=suite.name,
        description=suite.description,
        metadata={
            "kind": "eval_suite",
            "suite_id": str(suite.id),
            "evaluator_keys": evaluator_keys,
            "case_count": suite.test_cases.count(),
        },
    )
    run_spec = NodeSpec(
        urn=eval_run_urn(run.id),
        name=f"eval run {run.id}",
        description=(f"eval run of suite {suite.name!r} against target {run.target_label!r}"),
        metadata={
            "kind": "eval_run",
            "run_id": str(run.id),
            "suite_id": str(suite.id),
            "suite_name": suite.name,
            "target_label": run.target_label,
            "triggered_by": run.triggered_by,
            "evaluators": evaluators,
            "evaluator_keys": evaluator_keys,
            "score_summary": summary,
        },
    )
    result = emit_marked_build(
        tenant_id=run.tenant_id,
        realm=run.realm,
        inputs=[suite_spec],
        outputs=[run_spec],
        input_markings=[suite_marking],
        origin="evals.suite_run",
        actor=run.triggered_by,
        correlation_id=str(run.id),
        derivation_id=f"eval-run:{run.id}",
        extra_metadata={
            "evals": {
                "run_id": str(run.id),
                "suite_id": str(suite.id),
                "target_label": run.target_label,
                "evaluator_keys": evaluator_keys,
                "score_summary": summary,
            }
        },
    )
    if result != default_lattice().least():
        attach_marking(
            run.tenant_id,
            resource_type="eval_run",
            resource_id=str(run.id),
            level=result.level,
            compartments=sorted(result.compartments),
            actor=run.triggered_by or "system:eval-runner",
        )
    return result
