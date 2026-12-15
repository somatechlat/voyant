"""AI/LLM configuration resolution — single source of truth (RULES §13).

Config-authority model (locks the env / Vault / RBAC split):

  * AI/LLM *behavior* (provider slug, model, API URL, temperature, max_tokens,
    timeout, cache, intent-enabled) lives in Django ``settings.py`` as Python
    literals. Never env vars, never Vault, never a plaintext key in code. This is
    the single, **DB-free** source of truth for behavior: it resolves with no side
    effects (RULES §14), so whether the engine is enabled/disabled is decided
    deterministically and cannot be masked by a database or backend outage.
  * *Provider infrastructure* (API URL, per-provider timeout) and fallback
    candidates live in the ``LLMProvider`` registry (database) — see ADR option
    A. The registry NEVER supplies the primary model: that is always
    ``settings.LLM_MODEL`` (registry ``is_default`` flags are honored only for
    cross-provider fallback candidates). The registry is read when the failover
    chain is built (on plan generation).
  * *Credentials* (third-party API keys) are "special things" that live in the
    gitignored secrets store and surface to the engine as ``settings.LLM_API_KEY``
    — never an env var the operator sets, never a plaintext DB column, never
    committed. There is exactly ONE credential for the ONE configured provider;
    it is loaded at settings-import time. Resolution is fail-closed (RULES §14): a
    missing or unresolvable credential raises ``AIConfigError`` rather than
    silently proceeding with a blank key.
  * *Users, passwords, roles* are NOT configured here — Django auth/RBAC owns
    identity. Nothing in this module reads or stores a user credential.

There is no hidden env fallback, no DB read on the behavior path, and no silent
default-on-error: every value is reproducible from ``settings.py`` literals plus,
for credentials, the secrets store.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass

from django.conf import settings as django_settings

logger = logging.getLogger(__name__)


class AIConfigError(RuntimeError):
    """A required AI/LLM credential could not be resolved.

    Raised instead of silently degrading (RULES §14 fail-closed). Callers must
    surface this as a failure — never swallow it and continue with a blank key or
    a fabricated default.
    """


@dataclass(frozen=True)
class AIConfig:
    """Resolved behavioral AI/LLM configuration (no credentials)."""

    provider: str
    model: str
    api_url: str
    temperature: float
    max_tokens: int
    timeout_seconds: int
    cache_enabled: bool
    engine_enabled: bool
    fallback_models: tuple[str, ...] = ()


def resolve_ai_config() -> AIConfig:
    """Resolve behavioral AI/LLM config from Django settings.

    Behavior is code (``settings.py``), so this never touches the database, env,
    or a secrets store — it is deterministic and side-effect free (RULES §14).
    Because it is DB-free, the engine's disabled path stays cheap and cannot be
    taken down by a database outage.
    """
    return AIConfig(
        provider=django_settings.LLM_PROVIDER,
        model=django_settings.LLM_MODEL,
        api_url=django_settings.LLM_API_URL,
        temperature=django_settings.LLM_TEMPERATURE,
        max_tokens=django_settings.LLM_MAX_TOKENS,
        timeout_seconds=django_settings.LLM_TIMEOUT_SECONDS,
        cache_enabled=django_settings.LLM_CACHE_ENABLED,
        engine_enabled=django_settings.INTENT_ENGINE_ENABLED,
        fallback_models=tuple(django_settings.LLM_MODEL_FALLBACKS),
    )


def resolve_api_key(provider_slug: str) -> str:
    """Resolve the configured provider's API key (``settings.LLM_API_KEY``).

    There is exactly ONE credential, for the ONE configured provider
    (``settings.LLM_PROVIDER``). Fail-closed (RULES §14): if the credential is
    absent/empty, or the slug is not the configured provider, this raises
    ``AIConfigError``. It NEVER returns an empty string that would silently turn
    into an unauthenticated request downstream.
    """
    if not provider_slug:
        raise AIConfigError("Cannot resolve an API key for an empty provider slug.")
    if provider_slug != django_settings.LLM_PROVIDER:
        raise AIConfigError(
            f"No credential is configured for provider '{provider_slug}'. The "
            f"single configured LLM credential (settings.LLM_API_KEY) belongs to "
            f"'{django_settings.LLM_PROVIDER}'. Refusing to proceed (fail-closed)."
        )
    key = (getattr(django_settings, "LLM_API_KEY", "") or "").strip()
    if not key:
        raise AIConfigError(
            f"LLM_API_KEY for provider '{provider_slug}' is missing or empty (it "
            f"is loaded from the gitignored secrets store). Refusing to continue "
            f"without a key (fail-closed)."
        )
    return key


def try_resolve_api_key(provider_slug: str) -> str | None:
    """Resolve the configured provider's API key, or ``None`` if it is not usable.

    Use this only for *enumerating* candidates (e.g. building a failover chain,
    where "this candidate has no credential" is a legitimate state to skip over).
    When a key is actually required to proceed, use the strict
    :func:`resolve_api_key`, which is fail-closed.

    Returns ``None`` for any provider other than the configured one (there is a
    single credential) and for an empty/missing key.
    """
    if not provider_slug or provider_slug != django_settings.LLM_PROVIDER:
        return None
    key = (getattr(django_settings, "LLM_API_KEY", "") or "").strip()
    return key or None
