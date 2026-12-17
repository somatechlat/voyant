"""LLM failover provider chain: built from settings + the provider registry, cached, resettable.

Model precedence (RULES §13): the PRIMARY model is always ``settings.LLM_MODEL``;
the registry supplies only infrastructure and FALLBACK candidates.
"""

from __future__ import annotations

from dataclasses import dataclass, replace

from apps.core.lib.ai_config import resolve_ai_config, try_resolve_api_key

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


def _default_model(provider) -> str | None:
    """A registry provider's default active model name, or ``None``.

    Used ONLY for registry-supplied FALLBACK candidates (other providers in the
    chain). The PRIMARY model is always ``settings.LLM_MODEL`` — a registry
    ``is_default`` flag never overrides it. A provider with no active default
    model supplies no candidate (``None``) and is skipped: no placeholder model
    name is ever fabricated (RULES §14).

    Deterministic truth law: resolution delegates to
    :func:`apps.llm_providers.models.resolve_default_model`, which REFUSES with
    ``AmbiguousDefaultModelError`` when the data holds two or more defaults for
    the provider — never an arbitrary pick between them. The refusal propagates
    through chain build (fail-closed, never swallowed into a silently-shorter
    chain).
    """
    from apps.llm_providers.models import resolve_default_model

    model_obj = resolve_default_model(provider)
    return model_obj.name if model_obj else None


def _build_failover_chain() -> list[LLMProviderConfig]:
    """Build the failover chain from resolved AI config + the provider registry.

    Authority model (RULES §13) — model precedence is fixed and one-way:

      * The PRIMARY model is ALWAYS ``settings.LLM_MODEL`` (``cfg.model``).
        The registry's ``is_default`` model NEVER overrides it. The registry
        supplies only infrastructure (API URL, per-provider timeout) and
        FALLBACK candidates.
      * Model-level fallbacks come from ``settings.LLM_MODEL_FALLBACKS`` and are
        tried on the primary provider before moving to other providers. A
        manual top-tier model (the operator's most expensive configured model)
        is never auto-added to the chain — switching to it is a settings change.
      * Remaining active registry providers are cross-provider fallback
        candidates, each carrying its registry default model.
      * Behavioral sampling params come from Django settings via
        :func:`resolve_ai_config` and are stamped onto every entry.
      * Credentials are resolved from Vault via :func:`try_resolve_api_key`.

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

    # Primary first. The MODEL is settings.LLM_MODEL (cfg.model) — the registry
    # contributes infrastructure only (API URL, per-provider timeout); when the
    # provider is not registered yet (fresh deploy), the settings defaults
    # stand in. A registry default model must never overwrite the primary.
    primary = registered.get(cfg.provider)
    entry = _entry(
        cfg.provider,
        primary.api_base_url if primary else cfg.api_url,
        cfg.model,
        primary.timeout_seconds if primary else cfg.timeout_seconds,
        0,
    )
    if entry is not None:
        chain.append(entry)
        seen.add(cfg.provider)

        # Model-level fallback: try the configured fallback models
        # (settings.LLM_MODEL_FALLBACKS) before moving to other providers.
        # These are settings-declared, so they do not depend on the registry.
        # Each attempt is a distinct (provider, model) candidate in the failover
        # chain and its failure is reported, not masked — sanctioned LLM
        # resilience, not a banned fallback.
        for fallback_model in cfg.fallback_models:
            if fallback_model == entry.model:
                continue
            chain.append(replace(entry, model=fallback_model, priority=len(chain)))

    # Remaining active providers in the registry's declared order — these are
    # the registry-supplied FALLBACK candidates, carrying their registry default
    # model (never the primary, which stays settings.LLM_MODEL).
    for provider in active:
        if provider.slug in seen:
            continue
        model = _default_model(provider)
        if model is None:
            # The provider declares no usable default model, so it supplies no
            # candidate. Absent candidate — not a masked failure.
            continue
        entry = _entry(
            provider.slug,
            provider.api_base_url,
            model,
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
