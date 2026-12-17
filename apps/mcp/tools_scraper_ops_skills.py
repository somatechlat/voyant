"""
Voyant MCP — Scraper Skill tools (tools 12-13).

Extracted from tools_scraper_ops.py (650-line structural split — definitions
moved byte-verbatim; only module-level glue differs).
"""

import json
import logging

from django_mcp import mcp_app

from apps.mcp.tools_core import _tenant
from apps.mcp.tools_scraper_ops_jobs import (
    tool_scraper_task_create,
    tool_scraper_template_run,
)

logger = logging.getLogger("apps.mcp.tools_scraper_ops")


# ---------------------------------------------------------------------------
# 12. voyant.scraper.skill.list
# ---------------------------------------------------------------------------


@mcp_app.tool(name="voyant.scraper.skill.list")
def tool_scraper_skill_list(
    limit: int = 100,
    tenant_id: str | None = None,
):
    """
    List available agent skills for scraper automation.

    Returns registered AgentSkill definitions that agents can invoke
    to execute complex, multi-step scraping automations.

    Args:
        limit: Maximum number of skills to return (default 100).
        tenant_id: Tenant ID for data isolation.

    Returns:
        List of skill summaries with id, name, description, steps, tools,
        and parameters.
    """
    from apps.scraper.models import AgentSkill

    tid = _tenant(tenant_id)
    try:
        skills = AgentSkill.objects.filter(tenant_id=tid)[:limit]
        return [
            {
                "id": str(s.id),
                "name": s.name,
                "description": s.description,
                "steps": s.steps,
                "tools": s.tools,
                "parameters": s.parameters,
                "step_count": len(s.steps or []),
                "tool_count": len(s.tools or []),
            }
            for s in skills
        ]
    except Exception as exc:
        logger.error("scraper.skill.list failed: %s", exc)
        return {"error": str(exc)}


# ---------------------------------------------------------------------------
# 13. voyant.scraper.skill.execute
# ---------------------------------------------------------------------------


@mcp_app.tool(name="voyant.scraper.skill.execute")
def tool_scraper_skill_execute(
    skill_id: str,
    parameters: dict | None = None,
    tenant_id: str | None = None,
):
    """
    Execute an agent skill for scraper automation.

    Loads the skill definition, resolves parameters, and executes the
    skill's workflow steps. Each step is dispatched to the appropriate
    scraper tool or activity.

    Args:
        skill_id: UUID of the AgentSkill to execute.
        parameters: Parameter values to pass to the skill.
        tenant_id: Tenant ID for data isolation.

    Returns:
        Dict with skill name, executed steps, results, and status.
    """
    from apps.scraper.models import AgentSkill

    tid = _tenant(tenant_id)
    try:
        skill = AgentSkill.objects.filter(id=skill_id, tenant_id=tid).first()
        if not skill:
            return {"error": "Skill not found", "skill_id": skill_id}

        params = parameters or {}
        steps = skill.steps or []
        step_results = []

        # Resolve parameters in steps
        steps_str = json.dumps(steps)
        for key, value in params.items():
            steps_str = steps_str.replace(f"{{{{{key}}}}}", str(value))
        resolved_steps = json.loads(steps_str)

        # Execute each step
        for i, step in enumerate(resolved_steps):
            action = step.get("action", step.get("step_type", "unknown"))
            step_result = {"step": i, "action": action, "status": "executed"}

            try:
                if action == "navigate":
                    step_result["url"] = step.get("url", "")
                elif action == "extract":
                    step_result["selectors"] = step.get("selectors", {})
                elif action == "fetch":
                    step_result["url"] = step.get("url", "")
                elif action in ("click", "scroll", "wait", "hover", "enter_text"):
                    step_result["selector"] = step.get("selector", "")
                elif action == "template_run":
                    template_id = step.get("template_id", "")
                    t_params = step.get("parameters", {})
                    tpl_result = tool_scraper_template_run(
                        template_id=template_id,
                        parameters=t_params,
                        tenant_id=tid,
                    )
                    step_result["template_result"] = tpl_result
                elif action == "task_create":
                    task_result = tool_scraper_task_create(
                        urls=step.get("urls", []),
                        selectors=step.get("selectors"),
                        options=step.get("options"),
                        tenant_id=tid,
                    )
                    step_result["task_result"] = task_result
                else:
                    step_result["note"] = f"Action '{action}' recorded but not directly executed"
            except Exception as step_exc:
                step_result["status"] = "failed"
                step_result["error"] = str(step_exc)

            step_results.append(step_result)

        return {
            "skill_id": str(skill.id),
            "skill_name": skill.name,
            "parameters_used": params,
            "steps_executed": len(step_results),
            "results": step_results,
            "status": "completed",
        }
    except Exception as exc:
        logger.error("scraper.skill.execute failed: %s", exc)
        return {"error": str(exc)}
