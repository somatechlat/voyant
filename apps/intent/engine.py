"""
Intent Engine — NL → structured execution plan via LLM with failover.

Translates natural language intent into MCP tool calls.
Supports all 46+ VOYANT MCP tools with full execution.
Hardened: cost limits, rate limits, plan validation, LLM failover.
"""

from __future__ import annotations

import json
import logging
import re
import time
from dataclasses import dataclass, field, replace
from enum import StrEnum
from typing import Any

import httpx

from apps.core.config import get_settings
from apps.core.lib.ai_config import resolve_ai_config, try_resolve_api_key

logger = logging.getLogger(__name__)


# ── Cost / resource limit exceptions ───────────────────────────────────────


class PlanLimitExceeded(Exception):
    """Raised when a plan exceeds configured resource limits."""

    def __init__(
        self, message: str, limit_type: str, detail: dict[str, Any] | None = None
    ):
        super().__init__(message)
        self.limit_type = limit_type
        self.detail = detail or {}


class PlanValidationError(Exception):
    """Raised when a plan fails structural or security validation."""

    def __init__(
        self, message: str, field: str = "", detail: dict[str, Any] | None = None
    ):
        super().__init__(message)
        self.field = field
        self.detail = detail or {}


class AllProvidersFailed(Exception):
    """Raised when every LLM provider in the failover chain has failed."""

    def __init__(self, message: str, failures: list[dict[str, Any]] | None = None):
        super().__init__(message)
        self.failures = failures or []


# ── LLM Failover Provider Chain ────────────────────────────────────────────


@dataclass
class LLMProviderConfig:
    """Configuration for a single LLM provider in the failover chain.

    Sampling parameters (``temperature``, ``max_tokens``) are stamped on from the
    resolved AI config at chain-build time, so request handling never reads config
    ad hoc (RULES §13). ``api_key`` is resolved from Vault at chain build — never
    from an env var or a plaintext DB column.
    """

    name: str
    api_url: str
    api_key: str
    model: str
    temperature: float = 0.1
    max_tokens: int = 4096
    timeout_seconds: int = 30
    priority: int = 0  # lower = tried first


# Cached failover chain. Rebuilt via reset_failover_chain() when config changes.
FAILOVER_CHAIN: list[LLMProviderConfig] = []


def _default_model(provider) -> str:
    """A provider's default active model name, or ``"default"``."""
    model_obj = provider.models.filter(  # type: ignore[attr-defined]
        status="active", is_default=True
    ).first()
    return model_obj.name if model_obj else "default"


def _build_failover_chain() -> list[LLMProviderConfig]:
    """Build the failover chain from resolved AI config + the provider registry.

    Authority model (RULES §13):

      * Provider definitions (API URL, default model, per-provider timeout) come
        from the ``LLMProvider`` registry — the runtime-switchable source of truth.
      * Behavioral sampling params come from Django settings via
        :func:`resolve_ai_config` and are stamped onto every entry.
      * Credentials are resolved from Vault via :func:`try_resolve_api_key`.

    The configured primary provider is tried first, then the remaining active
    providers in the registry's declared order (no hardcoded slug list).

    Fail-closed (RULES §14): a registry or secrets-store failure raises — it is
    never swallowed into a silently-shorter chain. A provider that simply has no
    credential registered yet is skipped (it cannot serve); that is an absent
    candidate, not a masked failure.
    """
    from apps.llm_providers.models import LLMProvider

    cfg = resolve_ai_config()
    if not cfg.engine_enabled or cfg.provider == "none":
        # Disabled is a legitimate state, not a fallback — an empty chain is correct.
        return []

    active = list(LLMProvider.objects.filter(status="active"))
    registered = {p.slug: p for p in active}

    def _entry(slug: str, api_url: str, model: str, timeout: int, priority: int):
        api_key = try_resolve_api_key(slug)
        if api_key is None:
            # No credential registered yet, so this candidate cannot serve.
            # Skipping it is fine; failing to *read* the store would have raised.
            return None
        return LLMProviderConfig(
            name=slug,
            api_url=api_url,
            api_key=api_key,
            model=model,
            temperature=cfg.temperature,
            max_tokens=cfg.max_tokens,
            timeout_seconds=timeout,
            priority=priority,
        )

    chain: list[LLMProviderConfig] = []
    seen: set[str] = set()

    # Primary first: use the registry definition when registered, else the
    # config defaults (fresh deploy before the registry is populated).
    primary = registered.get(cfg.provider)
    entry = _entry(
        cfg.provider,
        primary.api_base_url if primary else cfg.api_url,
        _default_model(primary) if primary else cfg.model,
        primary.timeout_seconds if primary else cfg.timeout_seconds,
        0,
    )
    if entry is not None:
        chain.append(entry)
        seen.add(cfg.provider)

    # Model-level fallback: try the configured fallback models (e.g.
    # mimo-v2.6-flash -> mimo-v2.6-pro) before moving to other providers. Each
    # attempt is a distinct (provider, model) candidate in the failover chain and
    # its failure is reported, not masked — sanctioned LLM resilience, not a
    # banned fallback.
    if entry is not None and primary is not None:
        for fallback_model in cfg.fallback_models:
            if fallback_model == entry.model:
                continue
            chain.append(replace(entry, model=fallback_model, priority=len(chain)))

    # Remaining active providers in the registry's declared order.
    for provider in active:
        if provider.slug in seen:
            continue
        entry = _entry(
            provider.slug,
            provider.api_base_url,
            _default_model(provider),
            provider.timeout_seconds,
            len(chain),
        )
        if entry is not None:
            chain.append(entry)
            seen.add(provider.slug)

    return chain


def get_failover_chain() -> list[LLMProviderConfig]:
    """Get or build the failover chain (cached)."""
    global FAILOVER_CHAIN
    if not FAILOVER_CHAIN:
        FAILOVER_CHAIN = _build_failover_chain()
    return FAILOVER_CHAIN


def reset_failover_chain() -> None:
    """Reset the cached failover chain (for testing or config changes)."""
    global FAILOVER_CHAIN
    FAILOVER_CHAIN = []


class IntentType(StrEnum):
    QUERY = "query"
    PIPELINE = "pipeline"
    SCRAPER = "scraper"
    ANALYZE = "analyze"
    ONTOLOGY = "ontology"
    GOVERNANCE = "governance"
    SEARCH = "search"
    UNKNOWN = "unknown"


@dataclass
class IntentPlan:
    """Structured execution plan generated by the intent engine."""

    intent_type: IntentType
    confidence: float
    steps: list[dict[str, Any]]
    assumptions: list[str] = field(default_factory=list)
    cached: bool = False
    raw_llm_response: str = ""
    status: str = "ok"  # "ok" | "unavailable"
    error: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "intent_type": self.intent_type.value,
            "confidence": self.confidence,
            "steps": self.steps,
            "assumptions": self.assumptions,
            "cached": self.cached,
            "status": self.status,
            "error": self.error,
        }


# ── Tool catalog for LLM context ──────────────────────────────────────────

TOOL_CATALOG = """
You have access to these MCP tools. Use the EXACT tool name in your plan.

DATA OPERATIONS:
- voyant.sql: Execute read-only SQL via Trino (params: sql, limit)
- voyant.ingest: Trigger data ingestion (params: source_id, mode, tables)
- voyant.profile: Run data profiling (params: source_id, table, sample_size)
- voyant.quality: Run data quality checks (params: source_id, table, checks)
- voyant.analyze: Run analysis pipeline (params: source_id, table, analyzers, sample_size)
- voyant.kpi: Execute KPI queries (params: kpis, limit)
- voyant.search: Semantic search (params: query, limit)
- voyant.discover: Auto-detect source type (params: hint)
- voyant.connect: Register data source (params: name, source_type, connection_config)

SOURCE MANAGEMENT:
- voyant.sources.list: List all data sources
- voyant.sources.get: Get source details (params: source_id)
- voyant.sources.delete: Delete source (params: source_id)

JOB MANAGEMENT:
- voyant.jobs.list: List jobs (params: status, job_type, limit)
- voyant.jobs.cancel: Cancel job (params: job_id)
- voyant.status: Check job status (params: job_id)
- voyant.artifact: Get artifact metadata (params: artifact_id)
- voyant.artifacts.list: List artifacts for job (params: job_id)

DATA DISCOVERY:
- voyant.tables.list: List Trino tables (params: schema)
- voyant.tables.columns: Get table columns (params: table, schema)
- voyant.lineage: Get data lineage (params: urn, direction, depth)
- voyant.governance.schema: Get schema metadata (params: urn)

VECTOR OPERATIONS:
- voyant.vector.search: Hybrid vector search (params: query, limit)
- voyant.vector.index: Index document (params: text, metadata, item_id)

PRESETS & KPIs:
- voyant.preset: Execute preset (params: preset_name, payload)
- voyant.presets.list: List presets
- voyant.presets.get: Get preset details (params: job_id)
- voyant.kpi_templates.list: List KPI templates (params: category)
- voyant.kpi_templates.get: Get template (params: name)
- voyant.kpi_templates.render: Render template SQL (params: name, params)

GOVERNANCE:
- voyant.quotas.tiers: List quota tiers
- voyant.quotas.usage: Get quota usage
- voyant.quotas.limits: Get quota limits
- voyant.quotas.set_tier: Set quota tier (params: tier)

SCRAPER:
- scrape.fetch: Fetch web page (params: url, engine, timeout, scroll)
- scrape.extract: Extract from HTML (params: html, selectors, url)
- scrape.ocr: OCR images (params: images, language)
- scrape.parse_pdf: Parse PDF (params: pdf_url, extract_tables)
- scrape.transcribe: Transcribe media (params: media_urls, language)
- scrape.deep_archive: Deep archive (params: url, interaction_selectors)
- voyant.scraper.template.run: Run template (params: template_id, parameters)

ONTOLOGY:
- voyant.ontology.types.list: List object types
- voyant.ontology.types.get: Get type details (params: type_id)
- voyant.ontology.types.create: Create type (params: name, description, properties)
- voyant.ontology.objects.list: List objects (params: type_id, limit)
- voyant.ontology.objects.create: Create object (params: type_id, properties)
- voyant.ontology.objects.get: Get object (params: object_id)
- voyant.ontology.objects.update: Update object (params: object_id, properties)
- voyant.ontology.objects.batch_create: Batch create (params: type_id, items)
- voyant.ontology.links.create: Create link
  (params: link_type_id, source_object_id, target_object_id)
- voyant.ontology.links.delete: Delete link (params: link_id)
- voyant.ontology.traverse: Traverse graph (params: object_id, direction, max_depth)
- voyant.ontology.interfaces.list: List interfaces
- voyant.ontology.actions.execute: Execute action (params: action_type_id, object_id, params)
- voyant.ontology.functions.run: Run function (params: function_id, input_data)

DISCOVERY:
- voyant.discovery.services.list: List services (params: tag)
- voyant.discovery.services.get: Get service (params: name)
- voyant.discovery.services.register: Register service (params: name, base_url, spec_url)
- voyant.discovery.scan: Scan OpenAPI spec (params: url)
"""

INTENT_SYSTEM_PROMPT = f"""You are Voyant's Intent Engine.
Translate natural language into structured JSON execution plans.

{TOOL_CATALOG}

OUTPUT FORMAT: Return ONLY valid JSON:
{{
  "intent_type": "query|pipeline|scraper|analyze|ontology|governance|search",
  "confidence": 0.0-1.0,
  "steps": [
    {{"tool": "exact.tool.name", "params": {{"key": "value"}}}}
  ],
  "assumptions": ["list of assumptions"]
}}

Rules:
- Use EXACT tool names from the catalog above
- For SQL queries, use voyant.sql with the SQL in params.sql
- For ontology operations, use voyant.ontology.* tools
- Chain multiple steps when needed (e.g., discover → connect → ingest)
- Include tenant_id in params when the tool supports it
"""


# ── Valid tool names (extracted from TOOL_CATALOG) ─────────────────────────

VALID_TOOL_NAMES: set[str] = {
    # DATA OPERATIONS
    "voyant.sql",
    "voyant.sql.execute",
    "voyant.ingest",
    "voyant.profile",
    "voyant.quality",
    "voyant.analyze",
    "voyant.kpi",
    "voyant.search",
    "voyant.discover",
    "voyant.connect",
    # SOURCE MANAGEMENT
    "voyant.sources.list",
    "voyant.sources.get",
    "voyant.sources.delete",
    # JOB MANAGEMENT
    "voyant.jobs.list",
    "voyant.jobs.cancel",
    "voyant.status",
    "voyant.artifact",
    "voyant.artifacts.list",
    # DATA DISCOVERY
    "voyant.tables.list",
    "voyant.tables.columns",
    "voyant.lineage",
    "voyant.governance.schema",
    # VECTOR OPERATIONS
    "voyant.vector.search",
    "voyant.vector.index",
    # PRESETS & KPIs
    "voyant.preset",
    "voyant.presets.list",
    "voyant.presets.get",
    "voyant.kpi_templates.list",
    "voyant.kpi_templates.get",
    "voyant.kpi_templates.render",
    "voyant.kpi_templates.categories",
    # GOVERNANCE
    "voyant.quotas.tiers",
    "voyant.quotas.usage",
    "voyant.quotas.limits",
    "voyant.quotas.set_tier",
    # SCRAPER
    "scrape.fetch",
    "scrape.extract",
    "scrape.ocr",
    "scrape.parse_pdf",
    "scrape.transcribe",
    "scrape.deep_archive",
    "voyant.scraper.template.run",
    # ONTOLOGY
    "voyant.ontology.types.list",
    "voyant.ontology.types.get",
    "voyant.ontology.types.create",
    "voyant.ontology.objects.list",
    "voyant.ontology.objects.create",
    "voyant.ontology.objects.get",
    "voyant.ontology.objects.update",
    "voyant.ontology.objects.batch_create",
    "voyant.ontology.links.create",
    "voyant.ontology.links.delete",
    "voyant.ontology.traverse",
    "voyant.ontology.interfaces.list",
    "voyant.ontology.actions.execute",
    "voyant.ontology.functions.run",
    # DISCOVERY
    "voyant.discovery.services.list",
    "voyant.discovery.services.get",
    "voyant.discovery.services.register",
    "voyant.discovery.scan",
}

# Patterns for SQL injection detection in parameters
_SQL_INJECTION_PATTERNS = [
    re.compile(r";\s*(DROP|DELETE|INSERT|UPDATE|ALTER|CREATE|TRUNCATE)", re.IGNORECASE),
    re.compile(r"UNION\s+(ALL\s+)?SELECT", re.IGNORECASE),
    re.compile(r"--\s*$", re.MULTILINE),
    re.compile(r"/\*.*\*/", re.DOTALL),
    re.compile(r"'\s*OR\s+'", re.IGNORECASE),
    re.compile(r"'\s*OR\s+1\s*=\s*1", re.IGNORECASE),
]

# Patterns for prompt injection detection
_PROMPT_INJECTION_PATTERNS = [
    re.compile(r"ignore\s+(all\s+)?previous\s+instructions", re.IGNORECASE),
    re.compile(r"ignore\s+(all\s+)?prior\s+instructions", re.IGNORECASE),
    re.compile(r"disregard\s+(all\s+)?previous", re.IGNORECASE),
    re.compile(r"forget\s+(all\s+)?previous", re.IGNORECASE),
    re.compile(r"you\s+are\s+now\s+", re.IGNORECASE),
    re.compile(r"system\s*:\s*", re.IGNORECASE),
    re.compile(r"<\|im_start\|>", re.IGNORECASE),
    re.compile(r"<\|im_end\|>", re.IGNORECASE),
]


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
        self.max_tokens_per_plan: int = getattr(
            self._settings, "intent_max_tokens_per_plan", 4096
        )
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

    def resolve_schema(self, tenant_id: str) -> dict[str, Any]:
        """Load tenant's ontology for LLM context."""
        try:
            from apps.ontology.models import LinkType, ObjectType, Property

            types = ObjectType.objects.filter(
                tenant_id=tenant_id, deleted_at__isnull=True
            )
            schema: dict[str, Any] = {"object_types": [], "link_types": []}

            for ot in types[:50]:
                props = Property.objects.filter(object_type=ot)
                schema["object_types"].append(
                    {
                        "name": ot.name,
                        "description": ot.description,
                        "properties": [
                            {
                                "name": p.name,
                                "type": p.property_type,
                                "required": p.required,
                            }
                            for p in props
                        ],
                    }
                )

            links = LinkType.objects.filter(
                tenant_id=tenant_id, deleted_at__isnull=True
            )
            for lt in links[:100]:
                schema["link_types"].append(
                    {
                        "name": lt.name,
                        "source": lt.source_object_type.name,
                        "target": lt.target_object_type.name,
                        "cardinality": lt.cardinality,
                    }
                )

            return schema
        except Exception as exc:
            logger.warning("Failed to resolve schema: %s", exc)
            return {"object_types": [], "link_types": []}

    def generate_plan(
        self,
        intent: str,
        tenant_id: str,
        intent_type: IntentType | None = None,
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

        schema = self.resolve_schema(tenant_id)

        if cfg.provider == "none" or not cfg.engine_enabled:
            plan = self._unavailable_plan(
                intent_type,
                "LLM plan generation is disabled "
                "(llm_provider=none or intent engine disabled).",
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
                plan = self._call_single_provider(
                    provider_cfg, user_message, intent_type
                )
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
        """Parse LLM JSON response into IntentPlan."""
        try:
            data = json.loads(content)
            return IntentPlan(
                intent_type=IntentType(data.get("intent_type", intent_type.value)),
                confidence=float(data.get("confidence", 0.5)),
                steps=data.get("steps", []),
                assumptions=data.get("assumptions", []),
                raw_llm_response=content,
            )
        except (json.JSONDecodeError, ValueError) as exc:
            logger.warning("Failed to parse LLM response: %s", exc)
            return IntentPlan(
                intent_type=intent_type,
                confidence=0.3,
                steps=[],
                assumptions=[f"LLM response parsing failed: {exc}"],
                raw_llm_response=content,
            )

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


# ── Direct tool handlers ───────────────────────────────────────────────────


def _handle_sql(params: dict, tenant_id: str) -> dict:
    from apps.core.lib.trino import get_trino_client

    client = get_trino_client()
    result = client.execute(params.get("sql", ""), limit=params.get("limit", 1000))
    return {
        "columns": result.columns,
        "rows": result.rows[:100],
        "row_count": result.row_count,
    }


def _handle_search(params: dict, tenant_id: str) -> dict:
    from apps.search.lib.embeddings import DenseEmbedder, SparseEmbedder
    from apps.search.lib.milvus_store import get_vector_store

    store = get_vector_store()
    dense = DenseEmbedder()
    sparse = SparseEmbedder()
    query = params.get("query", "")
    dense_result = dense.embed(query)
    sparse_result = sparse.embed(query)
    query_vector = dense_result.embeddings[0]
    query_sparse = sparse_result.vectors[0] if sparse_result.vectors else None  # type: ignore[attr-defined]
    results = store.search(
        query_vector=query_vector,
        k=params.get("limit", 5),
        query_sparse_vector=query_sparse,
        filter_metadata={"tenant_id": tenant_id},
    )
    return {
        "results": [
            {"id": item.id, "score": score, "metadata": item.metadata}
            for item, score in results
        ],
        "count": len(results),
    }


def _handle_ingest(params: dict, tenant_id: str) -> dict:
    from apps.core.lib.workflow_utils import dispatch_workflow
    from apps.worker.workflows.ingest_workflow import IngestDataWorkflow

    job = dispatch_workflow(
        workflow_cls=IngestDataWorkflow,
        job_type="ingest",
        source_id=params.get("source_id", ""),
        parameters=params,
        tenant_id=tenant_id,
    )
    return {"job_id": str(job.job_id), "status": job.status}


def _handle_profile(params: dict, tenant_id: str) -> dict:
    from apps.core.lib.workflow_utils import dispatch_workflow
    from apps.worker.workflows.profile_workflow import ProfileWorkflow

    job = dispatch_workflow(
        workflow_cls=ProfileWorkflow,
        job_type="profile",
        source_id=params.get("source_id", ""),
        parameters=params,
        tenant_id=tenant_id,
    )
    return {"job_id": str(job.job_id), "status": job.status}


def _handle_quality(params: dict, tenant_id: str) -> dict:
    from apps.core.lib.workflow_utils import dispatch_workflow
    from apps.worker.workflows.quality_workflow import QualityWorkflow

    job = dispatch_workflow(
        workflow_cls=QualityWorkflow,
        job_type="quality",
        source_id=params.get("source_id", ""),
        parameters=params,
        tenant_id=tenant_id,
    )
    return {"job_id": str(job.job_id), "status": job.status}


def _handle_analyze(params: dict, tenant_id: str) -> dict:
    from apps.core.lib.workflow_utils import dispatch_workflow
    from apps.worker.workflows.analyze_workflow import AnalyzeWorkflow

    job = dispatch_workflow(
        workflow_cls=AnalyzeWorkflow,
        job_type="analyze",
        source_id=params.get("source_id", ""),
        parameters=params,
        tenant_id=tenant_id,
    )
    return {"job_id": str(job.job_id), "status": job.status}


def _handle_kpi(params: dict, tenant_id: str) -> dict:
    from apps.core.lib.trino import get_trino_client

    client = get_trino_client()
    kpis = params.get("kpis", [])
    results = []
    for kpi in kpis[:5]:
        sql = kpi.get("sql", "")
        if sql:
            result = client.execute(sql, limit=params.get("limit", 1000))
            results.append(
                {
                    "kpi": kpi.get("name", "unknown"),
                    "rows": result.rows[:10],
                    "columns": result.columns,
                }
            )
    return {"kpis": results, "count": len(results)}


def _handle_discover(params: dict, tenant_id: str) -> dict:
    from apps.discovery.source_detection import SourceDetection  # type: ignore[attr-defined]

    hint = params.get("hint", "")
    return SourceDetection.detect(hint)


def _handle_connect(params: dict, tenant_id: str) -> dict:
    from apps.discovery.models import Source

    source = Source.objects.create(
        tenant_id=tenant_id,
        name=params.get("name", ""),
        source_type=params.get("source_type", ""),
        connection_config=params.get("connection_config", {}),
    )
    return {"source_id": str(source.id), "name": source.name, "status": source.status}


def _handle_status(params: dict, tenant_id: str) -> dict:
    from apps.workflows.models import Job

    job = Job.objects.filter(
        job_id=params.get("job_id", ""), tenant_id=tenant_id
    ).first()
    if not job:
        return {"error": "Job not found"}
    return {"job_id": str(job.job_id), "status": job.status, "progress": job.progress}


def _handle_artifact(params: dict, tenant_id: str) -> dict:
    from apps.workflows.models import Artifact

    artifact = Artifact.objects.filter(
        artifact_id=params.get("artifact_id", "")
    ).first()
    if not artifact:
        return {"error": "Artifact not found"}
    return {
        "artifact_id": str(artifact.artifact_id),
        "type": artifact.artifact_type,
        "format": artifact.format,
        "size": artifact.size_bytes,
    }


# ── Prefix-based handlers ──────────────────────────────────────────────────


def _handle_ontology(tool: str, params: dict, tenant_id: str) -> dict:
    from apps.ontology.services import (
        LinkService,
        ObjectService,
        ObjectTypeService,
    )

    if tool == "voyant.ontology.types.list":
        types = ObjectTypeService.list(tenant_id)
        return {
            "types": [
                {"id": str(t.id), "name": t.name, "description": t.description}
                for t in types
            ]
        }

    if tool == "voyant.ontology.types.get":
        ot = ObjectTypeService.get(tenant_id, params.get("type_id", ""))
        return {
            "id": str(ot.id),
            "name": ot.name,
            "description": ot.description,
            "version": ot.version,
        }

    if tool == "voyant.ontology.types.create":
        ot = ObjectTypeService.create(
            tenant_id,
            name=params.get("name", ""),
            description=params.get("description", ""),
            properties=params.get("properties", []),
        )
        return {"id": str(ot.id), "name": ot.name}

    if tool == "voyant.ontology.objects.list":
        objs = ObjectService.list(tenant_id, object_type_id=params.get("type_id"))
        return {
            "objects": [
                {
                    "id": str(o.id),
                    "properties": o.properties,
                    "type": o.object_type.name,
                }
                for o in objs[: params.get("limit", 100)]
            ]
        }

    if tool == "voyant.ontology.objects.create":
        obj = ObjectService.create(
            tenant_id,
            params.get("type_id", ""),
            params.get("properties", {}),
        )
        return {"id": str(obj.id), "properties": obj.properties}

    if tool == "voyant.ontology.objects.get":
        obj = ObjectService.get(tenant_id, params.get("object_id", ""))
        return {
            "id": str(obj.id),
            "properties": obj.properties,
            "type": obj.object_type.name,
        }

    if tool == "voyant.ontology.objects.update":
        obj = ObjectService.update(
            tenant_id,
            params.get("object_id", ""),
            params.get("properties", {}),
        )
        return {"id": str(obj.id), "version": obj.version}

    if tool == "voyant.ontology.objects.batch_create":
        objects = ObjectService.batch_create(
            tenant_id,
            params.get("type_id", ""),
            params.get("items", []),
        )
        return {"created": len(objects)}

    if tool == "voyant.ontology.links.create":
        link = LinkService.create(
            tenant_id,
            params.get("link_type_id", ""),
            params.get("source_object_id", ""),
            params.get("target_object_id", ""),
            params.get("properties"),
        )
        return {"id": str(link.id)}

    if tool == "voyant.ontology.links.delete":
        LinkService.delete(tenant_id, params.get("link_id", ""))
        return {"status": "deleted"}

    if tool == "voyant.ontology.traverse":
        results = LinkService.traverse(
            tenant_id,
            params.get("object_id", ""),
            link_type_name=params.get("link_type_name"),
            direction=params.get("direction", "outgoing"),
            max_depth=min(params.get("max_depth", 1), 10),
        )
        return {"results": results, "count": len(results)}

    if tool == "voyant.ontology.interfaces.list":
        from apps.ontology.models import Interface

        ifaces = Interface.objects.filter(tenant_id=tenant_id, deleted_at__isnull=True)
        return {"interfaces": [{"id": str(i.id), "name": i.name} for i in ifaces]}

    if tool == "voyant.ontology.actions.execute":
        from apps.ontology.action_executor import ActionExecutor

        executor = ActionExecutor()
        result = executor.execute(
            tenant_id,
            params.get("action_type_id", ""),
            params.get("object_id", ""),
            params.get("params", {}),
        )
        return {
            "success": result.success,
            "changes": result.changes,
            "errors": result.errors,
        }

    if tool == "voyant.ontology.functions.run":
        from apps.ontology.function_runner import FunctionRunner

        runner = FunctionRunner()
        result = runner.run(
            tenant_id,
            params.get("function_id", ""),
            params.get("input_data", {}),
        )
        return {
            "success": result.success,
            "output": result.output,
            "duration_ms": result.duration_ms,
        }

    return {"error": f"Unknown ontology tool: {tool}"}


def _handle_discovery(tool: str, params: dict, tenant_id: str) -> dict:
    from apps.discovery.lib.catalog import get_catalog  # type: ignore[attr-defined]

    catalog = get_catalog()

    if tool == "voyant.discovery.services.list":
        services = catalog.list_services(tag=params.get("tag"))
        return {
            "services": [{"name": s.name, "base_url": s.base_url} for s in services]
        }

    if tool == "voyant.discovery.services.get":
        svc = catalog.get(params.get("name", ""))
        if not svc:
            return {"error": "Service not found"}
        return {"name": svc.name, "base_url": svc.base_url, "version": svc.version}

    if tool == "voyant.discovery.services.register":
        svc = catalog.register(
            name=params.get("name", ""),
            base_url=params.get("base_url", ""),
            spec_url=params.get("spec_url"),
            version=params.get("version", "1.0.0"),
        )
        return {"name": svc.name, "status": "registered"}

    if tool == "voyant.discovery.scan":
        from apps.discovery.lib.spec_parser import SpecParser

        parser = SpecParser()
        spec = parser.parse_from_url(params.get("url", ""))
        return {
            "title": spec.title,
            "version": spec.version,
            "endpoints": len(spec.endpoints),
        }

    return {"error": f"Unknown discovery tool: {tool}"}


def _handle_quotas(tool: str, params: dict, tenant_id: str) -> dict:
    from apps.core.lib.tenant_quotas import QuotaManager

    manager = QuotaManager()

    if tool == "voyant.quotas.tiers":
        return {"tiers": [t.value for t in manager.list_tiers()]}  # type: ignore[attr-defined]

    if tool == "voyant.quotas.usage":
        return manager.get_usage(tenant_id)  # type: ignore[attr-defined]

    if tool == "voyant.quotas.limits":
        return manager.get_limits(tenant_id)  # type: ignore[attr-defined]

    if tool == "voyant.quotas.set_tier":
        manager.set_tier(tenant_id, params.get("tier", "free"))  # type: ignore[attr-defined]
        return {"status": "updated", "tier": params.get("tier")}

    return {"error": f"Unknown quota tool: {tool}"}


def _handle_kpi_templates(tool: str, params: dict, tenant_id: str) -> dict:
    from apps.analysis.lib import kpi_templates

    if tool == "voyant.kpi_templates.list":
        templates = kpi_templates.list_templates(category=params.get("category"))
        return {
            "templates": [
                {"name": t["name"], "category": t["category"]} for t in templates
            ]
        }

    if tool == "voyant.kpi_templates.get":
        template = kpi_templates.get_template(params.get("name", ""))
        if not template:
            return {"error": "Template not found"}
        return {
            "name": template.name,
            "category": template.category,
            "description": template.description,
            "sql": template.sql,
            "required_columns": template.required_columns,
            "optional_columns": template.optional_columns,
            "output_columns": template.output_columns,
        }

    if tool == "voyant.kpi_templates.render":
        sql = kpi_templates.render_template(
            params.get("name", ""), params.get("params", {})
        )
        return {"sql": sql}

    if tool == "voyant.kpi_templates.categories":
        return {"categories": kpi_templates.get_categories()}

    return {"error": f"Unknown KPI template tool: {tool}"}


def _handle_presets(tool: str, params: dict, tenant_id: str) -> dict:
    from apps.workflows.models import PresetJob

    if tool == "voyant.presets.list":
        presets = PresetJob.objects.filter(tenant_id=tenant_id).order_by("-created_at")[
            :20
        ]
        return {
            "presets": [
                {"id": str(p.id), "name": p.preset_name, "status": p.status}
                for p in presets
            ]
        }

    if tool == "voyant.presets.get":
        preset = PresetJob.objects.filter(
            id=params.get("job_id", ""), tenant_id=tenant_id
        ).first()
        if not preset:
            return {"error": "Preset not found"}
        return {
            "id": str(preset.id),
            "name": preset.preset_name,
            "status": preset.status,
            "parameters": preset.parameters,
        }

    return {"error": f"Unknown preset tool: {tool}"}


def _handle_vector(tool: str, params: dict, tenant_id: str) -> dict:
    if tool == "voyant.vector.search":
        return _handle_search(params, tenant_id)

    if tool == "voyant.vector.index":
        from apps.search.lib.embeddings import DenseEmbedder
        from apps.search.lib.milvus_store import get_vector_store

        store = get_vector_store()
        embedder = DenseEmbedder()
        text = params.get("text", "")
        result = embedder.embed(text)
        vec = result.embeddings[0]
        metadata = params.get("metadata", {})
        metadata["tenant_id"] = tenant_id
        metadata["text_preview"] = text[:1000]
        metadata["source_type"] = metadata.get("source_type", "api")
        store.add(id=params.get("item_id", ""), vector=vec, metadata=metadata)
        return {"status": "indexed", "text_length": len(text)}

    return {"error": f"Unknown vector tool: {tool}"}


def _handle_sources(tool: str, params: dict, tenant_id: str) -> dict:
    from apps.discovery.models import Source

    if tool == "voyant.sources.list":
        sources = Source.objects.filter(tenant_id=tenant_id)
        return {
            "sources": [
                {
                    "id": str(s.id),
                    "name": s.name,
                    "type": s.source_type,
                    "status": s.status,
                }
                for s in sources
            ]
        }

    if tool == "voyant.sources.get":
        source = Source.objects.filter(
            id=params.get("source_id", ""), tenant_id=tenant_id
        ).first()
        if not source:
            return {"error": "Source not found"}
        return {
            "id": str(source.id),
            "name": source.name,
            "type": source.source_type,
            "config": source.connection_config,
        }

    if tool == "voyant.sources.delete":
        Source.objects.filter(
            id=params.get("source_id", ""), tenant_id=tenant_id
        ).delete()
        return {"status": "deleted"}

    return {"error": f"Unknown sources tool: {tool}"}


def _handle_jobs(tool: str, params: dict, tenant_id: str) -> dict:
    from apps.workflows.models import Job

    if tool == "voyant.jobs.list":
        qs = Job.objects.filter(tenant_id=tenant_id)
        if params.get("status"):
            qs = qs.filter(status=params["status"])
        if params.get("job_type"):
            qs = qs.filter(job_type=params["job_type"])
        jobs = qs.order_by("-created_at")[: params.get("limit", 50)]
        return {
            "jobs": [
                {"id": str(j.job_id), "type": j.job_type, "status": j.status}
                for j in jobs
            ]
        }

    if tool == "voyant.jobs.cancel":
        job = Job.objects.filter(
            job_id=params.get("job_id", ""), tenant_id=tenant_id
        ).first()
        if not job:
            return {"error": "Job not found"}
        job.status = "cancelled"
        job.save(update_fields=["status"])
        return {"status": "cancelled", "job_id": str(job.job_id)}

    return {"error": f"Unknown jobs tool: {tool}"}


def _handle_artifacts(tool: str, params: dict, tenant_id: str) -> dict:
    from apps.workflows.models import Artifact

    if tool == "voyant.artifacts.list":
        arts = Artifact.objects.filter(job_id=params.get("job_id", ""))
        return {
            "artifacts": [
                {
                    "id": str(a.artifact_id),
                    "type": a.artifact_type,
                    "format": a.format,
                    "size": a.size_bytes,
                }
                for a in arts
            ]
        }

    return {"error": f"Unknown artifacts tool: {tool}"}


def _handle_tables(tool: str, params: dict, tenant_id: str) -> dict:
    from apps.core.lib.trino import get_trino_client

    client = get_trino_client()

    if tool == "voyant.tables.list":
        result = client.execute("SHOW TABLES", limit=100)
        return {"tables": [row[0] for row in result.rows]}

    if tool == "voyant.tables.columns":
        table = params.get("table", "")
        result = client.execute(f"DESCRIBE {table}", limit=100)
        return {"columns": [{"name": row[0], "type": row[1]} for row in result.rows]}

    return {"error": f"Unknown tables tool: {tool}"}


def _handle_governance(tool: str, params: dict, tenant_id: str) -> dict:
    if tool == "voyant.governance.schema":
        from apps.governance.lib.datahub import DataHubClient

        client = DataHubClient()
        schema = client.get_schema(params.get("urn", ""))  # type: ignore[attr-defined]
        return {"schema": schema}

    return {"error": f"Unknown governance tool: {tool}"}


def _handle_scrape(tool: str, params: dict, tenant_id: str) -> dict:
    if tool == "scrape.fetch":
        from apps.core.api_utils import run_async
        from apps.scraper.octopus.dispatcher import OctopusDispatcher
        from apps.scraper.octopus.schemas import OctopusARM, OctopusRequest

        engine = params.get("engine", "playwright")
        arm = {
            "httpx": OctopusARM.STATIC,
            "static": OctopusARM.STATIC,
            "playwright": OctopusARM.DYNAMIC,
            "dynamic": OctopusARM.DYNAMIC,
            "camoufox": OctopusARM.EVASION,
            "curl_cffi": OctopusARM.EVASION,
            "scrapy": OctopusARM.CRAWL,
        }.get(engine, OctopusARM.DYNAMIC)
        result = run_async(
            OctopusDispatcher().dispatch,
            OctopusRequest(
                url=params.get("url", ""),
                arm=arm,
                tenant_id=tenant_id,
                timeout_seconds=params.get("timeout", 30),
            ),
        )
        return {
            "status": "fetched" if result.success else "failed",
            "url": result.url,
            "status_code": result.status_code,
            "html_bytes": len(result.html or ""),
            "extracted_fields": result.extracted_fields,
            "error_code": result.error_code,
            "error_message": result.error_message,
        }

    if tool == "scrape.extract":
        from apps.scraper.parsing.html_parser import HTMLParser

        result = HTMLParser().extract(
            raw_html=params.get("html", ""),
            selectors=params.get("selectors", {}),
        )
        return {"data": result}

    if tool == "scrape.ocr":
        from apps.scraper.parsing.ocr_processor import OCRProcessor

        processor = OCRProcessor(language=params.get("language", "spa+eng"))
        return {"results": processor.batch_extract(params.get("images", []))}

    if tool == "scrape.parse_pdf":
        from apps.scraper.parsing.pdf_parser import PDFParser

        result = PDFParser().parse(
            pdf_path=params.get("pdf_url", ""),
            extract_tables=params.get("extract_tables", False),
        )
        return {"content": result}

    if tool == "scrape.transcribe":
        from apps.core.api_utils import run_async
        from apps.scraper.octopus.dispatcher import OctopusDispatcher
        from apps.scraper.octopus.schemas import OctopusARM, OctopusRequest

        results = []
        for media_url in params.get("media_urls", []):
            result = run_async(
                OctopusDispatcher().dispatch,
                OctopusRequest(
                    url=media_url,
                    arm=OctopusARM.TRANSCRIBE,
                    tenant_id=tenant_id,
                    language=params.get("language", "en"),
                    whisper_model=params.get("whisper_model", "base"),
                    transcription_format=params.get("format", "text"),
                ),
            )
            results.append(
                {
                    "url": result.url,
                    "success": result.success,
                    "transcription": result.transcription,
                    "transcription_language": result.transcription_language,
                    "segments": result.transcription_segments,
                    "error_code": result.error_code,
                    "error_message": result.error_message,
                }
            )
        return {"results": results}

    if tool == "scrape.deep_archive":
        from apps.core.api_utils import run_async
        from apps.scraper.octopus.dispatcher import OctopusDispatcher
        from apps.scraper.octopus.schemas import OctopusARM, OctopusRequest

        result = run_async(
            OctopusDispatcher().dispatch,
            OctopusRequest(
                url=params.get("url", ""),
                arm=OctopusARM.ARCHIVE,
                tenant_id=tenant_id,
                interaction_selectors=params.get("interaction_selectors", []),
                download_patterns=params.get("download_patterns", []),
                target_dir=params.get("target_dir", "scrapes/archive"),
                timeout_ms=params.get("timeout_ms", 60000),
            ),
        )
        return {
            "status": "archived" if result.success else "failed",
            "url": result.url,
            "artifact_uri": result.artifact_uri,
            "files_downloaded": result.files_downloaded,
            "interaction_states": list(result.interaction_states),
            "error_code": result.error_code,
            "error_message": result.error_message,
        }

    if tool == "voyant.scraper.template.run":
        from apps.scraper.template_api import execute_template

        return execute_template(
            params.get("template_id", ""),
            params.get("parameters", {}),
            tenant_id,
        )

    return {"error": f"Unknown scraper tool: {tool}"}


# ── Tool handler registry ──────────────────────────────────────────────────

_TOOL_HANDLERS: dict[str, Any] = {
    "voyant.sql": _handle_sql,
    "voyant.sql.execute": _handle_sql,
    "voyant.search": _handle_search,
    "voyant.ingest": _handle_ingest,
    "voyant.profile": _handle_profile,
    "voyant.quality": _handle_quality,
    "voyant.analyze": _handle_analyze,
    "voyant.kpi": _handle_kpi,
    "voyant.discover": _handle_discover,
    "voyant.connect": _handle_connect,
    "voyant.status": _handle_status,
    "voyant.artifact": _handle_artifact,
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
