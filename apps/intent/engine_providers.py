"""LLM failover provider chain: built from the provider registry, cached, resettable."""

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
