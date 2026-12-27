"""Intent plan execution — step routing and wall-clock timeout enforcement.

Split out of :mod:`apps.intent.engine` to stay under the 650-line file gate;
the ``IntentEngine`` methods delegate here so ``engine._execute_step`` remains
the patchable seam used by tests.
"""

from __future__ import annotations

import logging
import time
from typing import Any

from apps.intent.engine_plan import IntentPlan
from apps.intent.engine_tool_handlers import _TOOL_HANDLERS
from apps.intent.engine_tool_prefix import (
    _handle_artifacts,
    _handle_discovery,
    _handle_governance,
    _handle_jobs,
    _handle_kpi_templates,
    _handle_ontology,
    _handle_presets,
    _handle_quotas,
    _handle_scrape,
    _handle_sources,
    _handle_tables,
    _handle_vector,
)

logger = logging.getLogger(__name__)


def execute_plan(engine: Any, plan: IntentPlan, tenant_id: str) -> dict[str, Any]:
    """Execute a validated plan with wall-clock timeout enforcement."""
    results = []
    start_time = time.monotonic()
    for i, step in enumerate(plan.steps):
        # Check wall-clock timeout before each step
        elapsed = time.monotonic() - start_time
        if elapsed > engine.max_execution_time_seconds:
            logger.warning(
                "Plan execution exceeded time limit (%.1fs > %.1fs) at step %d",
                elapsed,
                engine.max_execution_time_seconds,
                i,
            )
            results.append(
                {
                    "step": i,
                    "tool": step.get("tool", ""),
                    "error": (
                        f"Execution timed out after {elapsed:.1f}s "
                        f"(limit: {engine.max_execution_time_seconds}s). "
                        f"{len(plan.steps) - i} steps skipped."
                    ),
                }
            )
            break

        tool = step.get("tool", "")
        params = step.get("params", {})

        try:
            result = engine._execute_step(tool, params, tenant_id)
            results.append({"step": i, "tool": tool, "result": result})
        except Exception as exc:
            logger.error("Step %d (%s) failed: %s", i, tool, exc)
            results.append({"step": i, "tool": tool, "error": str(exc)})

    return {"steps": results, "plan": plan.to_dict()}


def execute_step(tool: str, params: dict, tenant_id: str) -> dict:
    """Execute a single plan step by routing to the correct service."""
    handler = _TOOL_HANDLERS.get(tool)
    if handler:
        return handler(params, tenant_id)

    prefix_handlers = {
        "voyant.ontology.": _handle_ontology,
        "voyant.discovery.": _handle_discovery,
        "voyant.quotas.": _handle_quotas,
        "voyant.kpi_templates.": _handle_kpi_templates,
        "voyant.presets.": _handle_presets,
        "voyant.vector.": _handle_vector,
        "voyant.sources.": _handle_sources,
        "voyant.jobs.": _handle_jobs,
        "voyant.artifacts.": _handle_artifacts,
        "voyant.tables.": _handle_tables,
        "voyant.governance.": _handle_governance,
        "voyant.scraper.": _handle_scrape,
        "scrape.": _handle_scrape,
    }
    for prefix, handler in prefix_handlers.items():
        if tool.startswith(prefix):
            return handler(tool, params, tenant_id)

    logger.warning("No handler for tool %s — reporting unsupported", tool)
    return {
        "status": "unsupported",
        "error": f"No executor for tool: {tool}",
    }
