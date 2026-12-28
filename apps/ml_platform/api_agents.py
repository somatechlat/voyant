"""ML Platform API — Agent Definition and Agent Evaluation endpoints.

Endpoint functions moved verbatim from apps/ml_platform/api.py.

Activation is the two-step law (07 G-03 · AC-08-903 · PLAN-M3-02): a passing
CRUCIBLE gate + a human-decided approval item in ``/approvals``. Both the
explicit ``POST /agents/{id}/activate`` verb and the ``PUT`` status update
route through ``apps.ml_platform.activation`` — no path can set ``status`` to
``active`` without passing the eval gate AND the human decision.
"""

from __future__ import annotations

import json
from typing import Any

from ninja import Body
from ninja.errors import HttpError

from apps.core.middleware import get_current_user as get_context_user
from apps.core.middleware import get_tenant_id
from apps.core.security.auth import require_permission
from apps.ml_platform.api_router import ml_router

# ── Agent Definition endpoints ──────────────────────────────────────────────


@ml_router.get("/agents", auth=require_permission("read:ml"))
def list_agents(request):
    """List all agent definitions."""
    from apps.ml_platform.models import AgentDefinition

    tenant_id = get_tenant_id(request)
    agents = AgentDefinition.objects.filter(tenant_id=tenant_id).order_by("-created_at")
    return [
        {
            "id": str(a.id),
            "name": a.name,
            "status": a.status,
            "model": a.model_name,
            "tools_count": len(a.tools),
            "created_at": a.created_at.isoformat(),
        }
        for a in agents
    ]


@ml_router.post("/agents", auth=require_permission("write:ml"))
def create_agent(request, payload: dict[str, Any] = Body(...)):
    """Create a new agent definition."""
    from apps.ml_platform.models import AgentDefinition

    tenant_id = get_tenant_id(request)
    agent = AgentDefinition.objects.create(
        tenant_id=tenant_id,
        name=payload.get("name", ""),
        description=payload.get("description", ""),
        system_prompt=payload.get("system_prompt", ""),
        model_provider=payload.get("model_provider", ""),
        model_name=payload.get("model_name", ""),
        temperature=payload.get("temperature", 0.1),
        max_tokens=payload.get("max_tokens", 4096),
        tools=payload.get("tools", []),
        guardrails=payload.get("guardrails", {}),
    )
    return {"id": str(agent.id), "name": agent.name, "status": agent.status}


@ml_router.get("/agents/{agent_id}", auth=require_permission("read:ml"))
def get_agent(request, agent_id: str):
    """Get agent definition with evaluations."""
    from apps.ml_platform.models import AgentDefinition

    tenant_id = get_tenant_id(request)
    agent = AgentDefinition.objects.filter(id=agent_id, tenant_id=tenant_id).first()
    if not agent:
        raise HttpError(404, "Agent not found")
    evals = agent.evaluations.all().order_by("-completed_at")[:10]  # type: ignore[attr-defined]
    return {
        "id": str(agent.id),
        "name": agent.name,
        "status": agent.status,
        "system_prompt": agent.system_prompt,
        "model_provider": agent.model_provider,
        "model_name": agent.model_name,
        "temperature": agent.temperature,
        "max_tokens": agent.max_tokens,
        "tools": agent.tools,
        "guardrails": agent.guardrails,
        "evaluations": [
            {
                "id": str(e.id),
                "name": e.name,
                "status": e.status,
                "overall_score": e.overall_score,
                "run_count": e.run_count,
            }
            for e in evals
        ],
    }


@ml_router.put("/agents/{agent_id}", auth=require_permission("write:ml"))
def update_agent(request, agent_id: str, payload: dict[str, Any] = Body(...)):
    """Update an agent definition.

    ``status`` is not an ordinary field: a transition to ``active`` is the
    two-step activation (07 G-03 · AC-08-903) — CRUCIBLE gate + human approval
    item — and runs through ``apps.ml_platform.activation`` (the former blind
    ``setattr`` bypass is closed; neither law can be bypassed here). Without an
    approved human-decided item the transition is refused 403 with its receipt.
    Deactivating statuses (``draft``/``archived``) are ordinary lifecycle
    writes; re-activating later opens a NEW approval item.
    """
    from apps.ml_platform.activation import (
        ActivationDenied,
        apply_activation,
        request_activation,
    )
    from apps.ml_platform.models import AgentDefinition

    tenant_id = get_tenant_id(request)
    agent = AgentDefinition.objects.filter(id=agent_id, tenant_id=tenant_id).first()
    if not agent:
        raise HttpError(404, "Agent not found")
    for field in [
        "name",
        "description",
        "system_prompt",
        "model_provider",
        "model_name",
        "temperature",
        "max_tokens",
        "tools",
        "guardrails",
    ]:
        if field in payload:
            setattr(agent, field, payload[field])
    if "status" in payload:
        new_status = payload["status"]
        if new_status == "active":
            if agent.status != "active":
                user = get_context_user()
                actor = user.user_id if user else "system"
                try:
                    request_activation(agent, actor=actor)
                    apply_activation(agent, actor=actor)
                except ActivationDenied as exc:
                    raise HttpError(
                        403,
                        f"{exc.code} · {exc} · denial receipt {exc.denial_receipt_id}",
                    ) from exc
        elif new_status in ("draft", "archived"):
            agent.status = new_status
        else:
            raise HttpError(400, f"unknown agent status {new_status!r}")
    agent.save()
    return {"id": str(agent.id), "name": agent.name, "status": agent.status}


@ml_router.post("/agents/{agent_id}/activate", auth=require_permission("write:ml"))
def activate_agent_endpoint(request, agent_id: str):
    """Request agent activation — the two-step law (07 G-03 · PLAN-M3-02).

    A failing or unrun CRUCIBLE gate is refused with 403 carrying the denial
    receipt id (AC-07-006); no approval item is opened. A passing gate opens
    the ONE human approval item (``agent.activation_requested`` receipt) and
    the agent stays ``draft`` — the item lands ``pending-approval`` until a
    **human** decides it. When such a grant already landed, this verb applies
    it (``agent.activated`` receipt); a rejected/expired item is refused 403
    with its rejection receipt. Re-POSTing never opens a second item.
    """
    from apps.ml_platform.activation import (
        ActivationDenied,
        apply_activation,
        find_activation_grant,
        request_activation,
    )
    from apps.ml_platform.models import AgentDefinition

    tenant_id = get_tenant_id(request)
    agent = AgentDefinition.objects.filter(id=agent_id, tenant_id=tenant_id).first()
    if not agent:
        raise HttpError(404, "Agent not found")
    if agent.status == "active":
        return {"id": str(agent.id), "name": agent.name, "status": "active"}
    user = get_context_user()
    actor = user.user_id if user else "system"
    try:
        item = request_activation(agent, actor=actor)
        grant = find_activation_grant(
            tenant_id, str(agent.id), exclude_request_id=agent.activation_approval_id
        )
        if grant is not None:
            apply_activation(agent, actor=actor)
            return {
                "id": str(agent.id),
                "name": agent.name,
                "status": agent.status,
                "activation": "active",
                "approval_request_id": str(grant.id),
            }
        return {
            "id": str(agent.id),
            "name": agent.name,
            "status": agent.status,
            "activation": "pending-approval",
            "approval_request_id": str(item.id),
        }
    except ActivationDenied as exc:
        raise HttpError(
            403, f"{exc.code} · {exc} · denial receipt {exc.denial_receipt_id}"
        ) from exc


@ml_router.delete("/agents/{agent_id}", auth=require_permission("write:ml"))
def delete_agent(request, agent_id: str):
    """Delete an agent definition."""
    from apps.ml_platform.models import AgentDefinition

    tenant_id = get_tenant_id(request)
    deleted, _ = AgentDefinition.objects.filter(id=agent_id, tenant_id=tenant_id).delete()
    if not deleted:
        raise HttpError(404, "Agent not found")
    return {"status": "deleted"}


# ── Agent Evaluation endpoints ──────────────────────────────────────────────


@ml_router.post("/agents/{agent_id}/evaluations", auth=require_permission("write:ml"))
def create_evaluation(request, agent_id: str, payload: dict[str, Any] = Body(...)):
    """Create a new evaluation for an agent."""
    from apps.ml_platform.models import AgentDefinition, AgentEvaluation

    tenant_id = get_tenant_id(request)
    agent = AgentDefinition.objects.filter(id=agent_id, tenant_id=tenant_id).first()
    if not agent:
        raise HttpError(404, "Agent not found")
    evaluation = AgentEvaluation.objects.create(
        tenant_id=tenant_id,
        agent=agent,
        name=payload.get("name", f"eval-{agent.name}"),
        test_cases=payload.get("test_cases", []),
        judge_model=payload.get("judge_model", ""),
    )
    return {
        "id": str(evaluation.id),
        "name": evaluation.name,
        "status": evaluation.status,
    }


@ml_router.get("/agents/{agent_id}/evaluations", auth=require_permission("read:ml"))
def list_evaluations(request, agent_id: str):
    """List evaluations for an agent."""
    from apps.ml_platform.models import AgentEvaluation

    tenant_id = get_tenant_id(request)
    evals = AgentEvaluation.objects.filter(agent_id=agent_id, tenant_id=tenant_id).order_by(
        "-created_at"
    )
    return [
        {
            "id": str(e.id),
            "name": e.name,
            "status": e.status,
            "overall_score": e.overall_score,
            "run_count": e.run_count,
            "passed_count": e.passed_count,
        }
        for e in evals
    ]


@ml_router.post("/evaluations/{eval_id}/run", auth=require_permission("execute:ml"))
def run_evaluation(request, eval_id: str):
    """Run an evaluation against its test cases."""
    from apps.ml_platform.models import AgentEvaluation

    tenant_id = get_tenant_id(request)
    evaluation = AgentEvaluation.objects.filter(id=eval_id, tenant_id=tenant_id).first()
    if not evaluation:
        raise HttpError(404, "Evaluation not found")

    from django.utils import timezone

    evaluation.status = "running"
    evaluation.started_at = timezone.now()
    evaluation.save(update_fields=["status", "started_at"])

    results = []
    total_score = 0.0
    passed = 0

    for tc in evaluation.test_cases:
        input_text = tc.get("input", "")
        expected = tc.get("expected", "")
        try:
            from apps.intent.engine import get_intent_engine

            engine = get_intent_engine()
            plan = engine.generate_plan(input_text, tenant_id)
            exec_result = engine.execute_plan(plan, tenant_id)
            output = json.dumps(exec_result, default=str)[:2000]
            score = 1.0 if exec_result.get("steps") else 0.0
            if score >= 0.8:
                passed += 1
            total_score += score
            results.append(
                {
                    "input": input_text,
                    "expected": expected,
                    "output": output,
                    "score": score,
                    "tools_used": [s.get("tool", "") for s in plan.steps],
                }
            )
        except Exception as exc:
            results.append(
                {
                    "input": input_text,
                    "expected": expected,
                    "output": f"Error: {exc}",
                    "score": 0.0,
                }
            )

    evaluation.results = results
    evaluation.run_count = len(results)
    evaluation.passed_count = passed
    evaluation.overall_score = total_score / len(results) if results else 0.0
    evaluation.status = "completed"
    evaluation.completed_at = timezone.now()
    evaluation.save()

    return {
        "id": str(evaluation.id),
        "status": evaluation.status,
        "overall_score": evaluation.overall_score,
        "run_count": evaluation.run_count,
        "passed_count": evaluation.passed_count,
    }
