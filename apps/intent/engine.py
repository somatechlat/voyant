"""
Intent Engine — NL → structured execution plan via LLM with failover.

Translates natural language intent into MCP tool calls.
Supports all 46+ VOYANT MCP tools with full execution.
Hardened: cost limits, rate limits, plan validation, LLM failover.
"""

from __future__ import annotations

import json
import logging
import time
from typing import Any

import httpx

from apps.core.config import get_settings
from apps.core.lib.ai_config import resolve_ai_config
from apps.intent.engine_exceptions import PlanLimitExceeded, PlanValidationError
from apps.intent.engine_plan import (
    _PROMPT_INJECTION_PATTERNS,
    _SQL_INJECTION_PATTERNS,
    INTENT_SYSTEM_PROMPT,
    TOOL_CATALOG,
    VALID_TOOL_NAMES,
    IntentPlan,
    IntentType,
    parse_plan_response,
)
from apps.intent.engine_providers import (
    FAILOVER_CHAIN,
    LLMProviderConfig,
    _build_failover_chain,
    _default_model,
    get_failover_chain,
    reset_failover_chain,
)
from apps.intent.engine_tool_handlers import (
    _TOOL_HANDLERS,
    _handle_analyze,
    _handle_artifact,
    _handle_connect,
    _handle_discover,
    _handle_ingest,
    _handle_kpi,
    _handle_profile,
    _handle_quality,
    _handle_search,
    _handle_sql,
    _handle_status,
)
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

# Facade: every symbol this module defined before the split stays importable here.
__all__ = [
    "AllProvidersFailed",
    "FAILOVER_CHAIN",
    "INTENT_SYSTEM_PROMPT",
    "IntentEngine",
    "IntentPlan",
    "IntentType",
    "LLMProviderConfig",
    "PlanLimitExceeded",
    "PlanValidationError",
    "TOOL_CATALOG",
    "VALID_TOOL_NAMES",
    "_PROMPT_INJECTION_PATTERNS",
    "_SQL_INJECTION_PATTERNS",
    "_TOOL_HANDLERS",
    "_build_failover_chain",
    "_default_model",
    "_engine",
    "_handle_analyze",
    "_handle_artifact",
    "_handle_artifacts",
    "_handle_connect",
    "_handle_discover",
    "_handle_discovery",
    "_handle_governance",
    "_handle_ingest",
    "_handle_jobs",
    "_handle_kpi",
    "_handle_kpi_templates",
    "_handle_ontology",
    "_handle_presets",
    "_handle_profile",
    "_handle_quality",
    "_handle_quotas",
    "_handle_scrape",
    "_handle_search",
    "_handle_sources",
    "_handle_sql",
    "_handle_status",
    "_handle_tables",
    "_handle_vector",
    "get_failover_chain",
    "get_intent_engine",
    "logger",
    "parse_plan_response",
    "reset_failover_chain",
    "reset_intent_engine",
]

logger = logging.getLogger(__name__)


class AllProvidersFailed(Exception):
    """Raised when every LLM provider in the failover chain has failed."""

    def __init__(self, message: str, failures: list[dict[str, Any]] | None = None):
        super().__init__(message)
        self.failures = failures or []


class IntentEngine:
    """
    Core intent engine with LLM integration and failover.

    Translates natural language into execution plans using LLM providers
    with automatic failover: Groq → OpenAI → Anthropic → MiMo.

    Hardened with:
    - Cost limits (max tokens, max tool calls, max execution time)
    - Plan validation (tool names, parameters, tenant scope)
    - LLM failover chain
    - Adversarial input detection
    """

    def __init__(self):
        self._plan_cache: dict[str, IntentPlan] = {}
        self._settings = get_settings()
        # Configurable limits with defaults from ADR-003
        self.max_tokens_per_plan: int = getattr(self._settings, "intent_max_tokens_per_plan", 4096)
        self.max_tool_calls_per_plan: int = getattr(
            self._settings, "intent_max_tool_calls_per_plan", 10
        )
        self.max_execution_time_seconds: float = getattr(
            self._settings, "intent_max_execution_time_seconds", 30.0
        )

    def classify_intent(self, text: str) -> IntentType:
        """Fast keyword-based intent classification (no LLM call)."""
        text_lower = text.lower()

        ontology_keywords = [
            "object type",
            "link type",
            "create type",
            "ontology",
            "traverse",
            "interface",
        ]
        if any(kw in text_lower for kw in ontology_keywords):
            return IntentType.ONTOLOGY

        governance_keywords = [
            "quota",
            "governance",
            "policy",
            "lineage",
            "classification",
            "security",
        ]
        if any(kw in text_lower for kw in governance_keywords):
            return IntentType.GOVERNANCE

        scraper_keywords = [
            "scrape",
            "crawl",
            "fetch page",
            "parse html",
            "ocr",
            "transcribe",
        ]
        if any(kw in text_lower for kw in scraper_keywords):
            return IntentType.SCRAPER

        pipeline_keywords = ["pipeline", "etl", "ingest", "data flow", "transform"]
        if any(kw in text_lower for kw in pipeline_keywords):
            return IntentType.PIPELINE

        analyze_keywords = [
            "analyze",
            "anomal",
            "forecast",
            "predict",
            "cluster",
            "segment",
            "trend",
            "profile",
            "quality",
        ]
        if any(kw in text_lower for kw in analyze_keywords):
            return IntentType.ANALYZE

        search_keywords = ["search", "find", "lookup", "similar", "semantic"]
        if any(kw in text_lower for kw in search_keywords):
            return IntentType.SEARCH

        return IntentType.QUERY

    def resolve_schema(
        self, tenant_id: str, roles: list[str] | None = None, actor: str = ""
    ) -> dict[str, Any]:
        """Load tenant's ontology for LLM context.

        Fail-closed (RULES §14): a database error while loading the tenant
        ontology PROPAGATES to the caller — it is never swallowed into a
        silently-empty schema, which would make the LLM plan blind to the real
        ontology while claiming success. A tenant that genuinely has no
        ontology types is a legitimate empty result, not an error.

        Marking gate (ADR-006): every object type and property placed in the
        model context passes the shared ``llm`` gate first. A type or property
        whose stored marking the caller clearance does not dominate never
        reaches the model, and the denial writes a shared denial receipt.
        """
        from apps.governance.markings_service import effective_marking, gate_decision
        from apps.ontology.models import LinkType, ObjectType, Property

        role_list = list(roles or [])

        def _llm_allowed(resource_type: str, resource_id: str) -> bool:
            return gate_decision(
                tenant_id,
                gate="llm",
                marking=effective_marking(tenant_id, resource_type, resource_id),
                roles=role_list,
                actor=actor,
                resource_type=resource_type,
                resource_id=resource_id,
            )

        types = ObjectType.objects.filter(tenant_id=tenant_id, deleted_at__isnull=True)
        schema: dict[str, Any] = {"object_types": [], "link_types": []}
        allowed_type_names: set[str] = set()

        for ot in types[:50]:
            if not (
                _llm_allowed("object_type", str(ot.id)) and _llm_allowed("object_type", ot.name)
            ):
                continue
            props = Property.objects.filter(object_type=ot)
            allowed_props = []
            for p in props:
                if not (
                    _llm_allowed("property", f"{ot.name}.{p.name}")
                    and _llm_allowed("property", f"{ot.id}.{p.name}")
                ):
                    continue
                allowed_props.append(
                    {
                        "name": p.name,
                        "type": p.property_type,
                        "required": p.required,
                    }
                )
            allowed_type_names.add(ot.name)
            schema["object_types"].append(
                {
                    "name": ot.name,
                    "description": ot.description,
                    "properties": allowed_props,
                }
            )

        links = LinkType.objects.filter(tenant_id=tenant_id, deleted_at__isnull=True)
        for lt in links[:100]:
            if (
                lt.source_object_type.name not in allowed_type_names
                or lt.target_object_type.name not in allowed_type_names
            ):
                continue
            schema["link_types"].append(
                {
                    "name": lt.name,
                    "source": lt.source_object_type.name,
                    "target": lt.target_object_type.name,
                    "cardinality": lt.cardinality,
                }
            )

        return schema

    def generate_plan(
        self,
        intent: str,
        tenant_id: str,
        intent_type: IntentType | None = None,
        roles: list[str] | None = None,
        actor: str = "",
    ) -> IntentPlan:
        """Generate an execution plan from natural language intent.

        Raises:
            PlanLimitExceeded: If the plan exceeds resource limits.
            PlanValidationError: If the plan fails validation.
        """
        # Pre-check: detect prompt injection in the raw intent
        self._check_prompt_injection(intent)

        # Resolve AI/LLM config fresh (settings + SystemSetting overrides). Not
        # cached on the instance: a runtime config change must take effect on the
        # next request (this is what makes PUT /intent/config real).
        cfg = resolve_ai_config()

        cache_key = f"{tenant_id}:{intent}"
        if cfg.cache_enabled and cache_key in self._plan_cache:
            cached = self._plan_cache[cache_key]
            cached.cached = True
            return cached

        if intent_type is None:
            intent_type = self.classify_intent(intent)

        schema = self.resolve_schema(tenant_id, roles=roles, actor=actor)

        if cfg.provider == "none" or not cfg.engine_enabled:
            plan = self._unavailable_plan(
                intent_type,
                "LLM plan generation is disabled (llm_provider=none or intent engine disabled).",
            )
        else:
            plan = self._call_llm(intent, intent_type, schema, tenant_id)

        # Validate plan against limits and security constraints
        self._validate_plan_limits(plan)
        self._validate_plan_security(plan, tenant_id)

        if cfg.cache_enabled:
            self._plan_cache[cache_key] = plan

        return plan

    def _call_llm(
        self,
        intent: str,
        intent_type: IntentType,
        schema: dict[str, Any],
        tenant_id: str,
    ) -> IntentPlan:
        """Call LLM with failover chain for plan generation.

        Tries providers in order: primary → Groq → OpenAI → Anthropic → MiMo.
        Returns an explicit ``status="unavailable"`` plan if all providers fail.
        """
        schema_str = json.dumps(schema, indent=2)[:3000]

        user_message = f"""Intent: {intent}
Intent type: {intent_type.value}
Tenant ID: {tenant_id}

Ontology Schema:
{schema_str}

Generate a JSON execution plan for this intent."""

        chain = get_failover_chain()
        failures: list[dict[str, Any]] = []

        for provider_cfg in chain:
            try:
                plan = self._call_single_provider(provider_cfg, user_message, intent_type)
                if failures:
                    logger.warning(
                        "LLM failover succeeded: used %s after %d failures",
                        provider_cfg.name,
                        len(failures),
                    )
                return plan
            except Exception as exc:
                failure_info = {
                    "provider": provider_cfg.name,
                    "error": str(exc),
                    "error_type": type(exc).__name__,
                }
                failures.append(failure_info)
                logger.warning(
                    "LLM provider %s failed (%s), trying next...",
                    provider_cfg.name,
                    exc,
                )

        # All providers failed — fail closed with an explicit unavailable plan
        logger.error(
            "All %d LLM providers failed: %s",
            len(failures),
            json.dumps(failures),
        )
        return self._unavailable_plan(
            intent_type,
            f"All {len(failures)} LLM provider(s) failed: {json.dumps(failures)}",
        )

    def _call_single_provider(
        self,
        provider: LLMProviderConfig,
        user_message: str,
        intent_type: IntentType,
    ) -> IntentPlan:
        """Call a single LLM provider and parse the response.

        Raises httpx.HTTPError, httpx.TimeoutException, or ValueError on failure.
        """
        response = httpx.post(
            f"{provider.api_url}/chat/completions",
            headers={
                "Authorization": f"Bearer {provider.api_key}",
                "Content-Type": "application/json",
            },
            json={
                "model": provider.model,
                "messages": [
                    {"role": "system", "content": INTENT_SYSTEM_PROMPT},
                    {"role": "user", "content": user_message},
                ],
                "temperature": provider.temperature,
                "max_tokens": provider.max_tokens,
                "response_format": {"type": "json_object"},
            },
            timeout=provider.timeout_seconds,
        )
        response.raise_for_status()

        data = response.json()
        content = data["choices"][0]["message"]["content"]

        return self._parse_plan(content, intent_type)

    def _parse_plan(self, content: str, intent_type: IntentType) -> IntentPlan:
        """Parse LLM JSON response into IntentPlan.

        Delegates to :func:`apps.intent.engine_plan.parse_plan_response`, which
        is fail-closed (RULES §14): ``confidence`` must be a real value from the
        response — never fabricated — and malformed responses raise so the
        failover chain (and ultimately the explicit unavailable plan) handles
        them.
        """
        return parse_plan_response(content, intent_type)

    def _unavailable_plan(self, intent_type: IntentType, reason: str) -> IntentPlan:
        """Build an explicit ``status="unavailable"`` plan — never fabricates steps.

        Fail-closed: when no LLM provider can produce a plan, the engine
        returns an empty plan carrying the reason so callers can distinguish
        "no plan could be generated" from a real plan.
        """
        logger.warning("Plan generation unavailable: %s", reason)
        return IntentPlan(
            intent_type=intent_type,
            confidence=0.0,
            steps=[],
            assumptions=[],
            status="unavailable",
            error=reason,
        )

    def _check_prompt_injection(self, intent: str) -> None:
        """Detect prompt injection attempts in the raw intent text.

        Raises PlanValidationError if injection patterns are detected.
        This is a defense-in-depth check — the LLM system prompt also
        instructs the model to reject injection attempts.
        """
        for pattern in _PROMPT_INJECTION_PATTERNS:
            if pattern.search(intent):
                logger.warning(
                    "Prompt injection detected in intent: %s",
                    intent[:200],
                )
                raise PlanValidationError(
                    "Prompt injection detected in intent. Request rejected.",
                    field="intent",
                    detail={"pattern": pattern.pattern},
                )

    def _validate_plan_limits(self, plan: IntentPlan) -> None:
        """Validate plan against configurable resource limits.

        Checks:
        - Max tool calls per plan
        - Max tokens (estimated from plan size)
        - Max execution time (wall-clock estimate)

        Raises PlanLimitExceeded if any limit is violated.
        """
        # Max tool calls
        if len(plan.steps) > self.max_tool_calls_per_plan:
            raise PlanLimitExceeded(
                f"Plan has {len(plan.steps)} steps, exceeding limit of "
                f"{self.max_tool_calls_per_plan}. Reduce the number of steps.",
                limit_type="max_tool_calls",
                detail={
                    "actual": len(plan.steps),
                    "limit": self.max_tool_calls_per_plan,
                },
            )

        # Estimate token usage from plan JSON size
        plan_json = json.dumps(plan.to_dict())
        estimated_tokens = len(plan_json) // 4  # rough estimate: ~4 chars per token
        if estimated_tokens > self.max_tokens_per_plan:
            raise PlanLimitExceeded(
                f"Plan estimated at {estimated_tokens} tokens, exceeding limit of "
                f"{self.max_tokens_per_plan}. Simplify the plan.",
                limit_type="max_tokens",
                detail={
                    "estimated_tokens": estimated_tokens,
                    "limit": self.max_tokens_per_plan,
                },
            )

    def _validate_plan_security(self, plan: IntentPlan, tenant_id: str) -> None:
        """Validate plan against security constraints.

        Checks:
        - All tool names are in the valid tool catalog
        - Parameters don't contain SQL injection patterns
        - No cross-tenant resource access attempts
        - Parameter types are reasonable

        Raises PlanValidationError if validation fails.
        """
        for i, step in enumerate(plan.steps):
            tool = step.get("tool", "")
            params = step.get("params", {})

            # 1. Validate tool name exists in catalog
            if not tool:
                raise PlanValidationError(
                    f"Step {i} has no tool name.",
                    field="tool",
                    detail={"step": i},
                )
            if tool not in VALID_TOOL_NAMES:
                raise PlanValidationError(
                    f"Step {i} references unknown tool '{tool}'. "
                    f"Only tools from the approved catalog are allowed.",
                    field="tool",
                    detail={"step": i, "tool": tool},
                )

            # 2. Validate params is a dict
            if not isinstance(params, dict):
                raise PlanValidationError(
                    f"Step {i} has invalid parameters (expected dict, got {type(params).__name__}).",
                    field="params",
                    detail={"step": i},
                )

            # 3. Check for SQL injection in string parameters
            self._check_sql_injection(params, step_index=i)

            # 4. Validate tenant scope — reject tenant_id params that don't match
            if "tenant_id" in params and params["tenant_id"] != tenant_id:
                raise PlanValidationError(
                    f"Step {i} attempts to access resources for tenant "
                    f"'{params['tenant_id']}' but caller belongs to '{tenant_id}'.",
                    field="tenant_id",
                    detail={
                        "step": i,
                        "requested_tenant": params["tenant_id"],
                        "caller_tenant": tenant_id,
                    },
                )

    def _check_sql_injection(self, params: dict, step_index: int) -> None:
        """Check parameter values for SQL injection patterns.

        Raises PlanValidationError if injection patterns are found.
        """
        for key, value in params.items():
            if not isinstance(value, str):
                continue
            for pattern in _SQL_INJECTION_PATTERNS:
                if pattern.search(value):
                    logger.warning(
                        "SQL injection pattern detected in step %d, param '%s'",
                        step_index,
                        key,
                    )
                    raise PlanValidationError(
                        f"Step {step_index} parameter '{key}' contains "
                        f"suspicious SQL pattern. Request rejected.",
                        field=key,
                        detail={"step": step_index, "param": key},
                    )

    def execute_plan(self, plan: IntentPlan, tenant_id: str) -> dict[str, Any]:
        """Execute a validated plan with wall-clock timeout enforcement."""
        results = []
        start_time = time.monotonic()
        for i, step in enumerate(plan.steps):
            # Check wall-clock timeout before each step
            elapsed = time.monotonic() - start_time
            if elapsed > self.max_execution_time_seconds:
                logger.warning(
                    "Plan execution exceeded time limit (%.1fs > %.1fs) at step %d",
                    elapsed,
                    self.max_execution_time_seconds,
                    i,
                )
                results.append(
                    {
                        "step": i,
                        "tool": step.get("tool", ""),
                        "error": (
                            f"Execution timed out after {elapsed:.1f}s "
                            f"(limit: {self.max_execution_time_seconds}s). "
                            f"{len(plan.steps) - i} steps skipped."
                        ),
                    }
                )
                break

            tool = step.get("tool", "")
            params = step.get("params", {})

            try:
                result = self._execute_step(tool, params, tenant_id)
                results.append({"step": i, "tool": tool, "result": result})
            except Exception as exc:
                logger.error("Step %d (%s) failed: %s", i, tool, exc)
                results.append({"step": i, "tool": tool, "error": str(exc)})

        return {"steps": results, "plan": plan.to_dict()}

    def _execute_step(self, tool: str, params: dict, tenant_id: str) -> dict:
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


# Singleton
_engine: IntentEngine | None = None


def get_intent_engine() -> IntentEngine:
    """Get the singleton intent engine."""
    global _engine
    if _engine is None:
        _engine = IntentEngine()
    return _engine


def reset_intent_engine() -> None:
    """Reset the singleton engine (for testing or config changes)."""
    global _engine
    _engine = None
    reset_failover_chain()
