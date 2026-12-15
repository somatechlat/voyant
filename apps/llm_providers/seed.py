"""LLM Providers — Seed data with common providers and models.

Run: docker exec voyant_api python apps/llm_providers/seed.py
"""

from __future__ import annotations

import os

PROVIDERS = [
    {
        "name": "Groq",
        "slug": "groq",
        "description": "Ultra-fast LLM inference. OpenAI-compatible API.",
        "api_base_url": "https://api.groq.com/openai/v1",
        "supports_chat": True,
        "supports_streaming": True,
        "supports_json_mode": True,
        "supports_function_calling": True,
        "supports_vision": False,
        "is_system": True,
        "models": [
            {
                "name": "openai/gpt-oss-120b",
                "display_name": "GPT-OSS 120B",
                "description": "Open-source GPT model, 120B parameters. Fast inference on Groq.",
                "context_window": 131072,
                "max_output_tokens": 32768,
                "supports_json_mode": True,
                "supports_function_calling": True,
                "supports_reasoning": True,
                "input_price": 0.0,
                "output_price": 0.0,
                "is_default": True,
            },
            {
                "name": "openai/gpt-oss-20b",
                "display_name": "GPT-OSS 20B",
                "description": "Open-source GPT model, 20B parameters. Fastest inference.",
                "context_window": 131072,
                "max_output_tokens": 32768,
                "supports_json_mode": True,
                "supports_function_calling": True,
                "supports_reasoning": True,
                "input_price": 0.0,
                "output_price": 0.0,
            },
            {
                "name": "llama-3.3-70b-versatile",
                "display_name": "Llama 3.3 70B Versatile",
                "description": "Meta's Llama 3.3 70B. Best general-purpose model on Groq.",
                "context_window": 131072,
                "max_output_tokens": 32768,
                "supports_json_mode": True,
                "supports_function_calling": True,
                "input_price": 0.59,
                "output_price": 0.79,
            },
            {
                "name": "llama-3.1-8b-instant",
                "display_name": "Llama 3.1 8B Instant",
                "description": "Meta's Llama 3.1 8B. Ultra-fast, low cost.",
                "context_window": 131072,
                "max_output_tokens": 8192,
                "supports_json_mode": True,
                "input_price": 0.05,
                "output_price": 0.08,
            },
            {
                "name": "mixtral-8x7b-32768",
                "display_name": "Mixtral 8x7B",
                "description": "Mistral's mixture-of-experts model.",
                "context_window": 32768,
                "max_output_tokens": 32768,
                "supports_json_mode": True,
                "supports_function_calling": True,
                "input_price": 0.24,
                "output_price": 0.24,
            },
        ],
    },
    {
        "name": "OpenAI",
        "slug": "openai",
        "description": "OpenAI API. Industry standard.",
        "api_base_url": "https://api.openai.com/v1",
        "supports_chat": True,
        "supports_streaming": True,
        "supports_json_mode": True,
        "supports_function_calling": True,
        "supports_vision": True,
        "is_system": True,
        "models": [
            {
                "name": "gpt-4o",
                "display_name": "GPT-4o",
                "description": "OpenAI's flagship multimodal model.",
                "context_window": 128000,
                "max_output_tokens": 16384,
                "supports_vision": True,
                "supports_json_mode": True,
                "supports_function_calling": True,
                "input_price": 2.50,
                "output_price": 10.00,
                "is_default": True,
            },
            {
                "name": "gpt-4o-mini",
                "display_name": "GPT-4o Mini",
                "description": "Fast, cheap GPT-4o variant.",
                "context_window": 128000,
                "max_output_tokens": 16384,
                "supports_vision": True,
                "supports_json_mode": True,
                "supports_function_calling": True,
                "input_price": 0.15,
                "output_price": 0.60,
            },
            {
                "name": "o3-mini",
                "display_name": "o3-mini",
                "description": "OpenAI's reasoning model.",
                "context_window": 200000,
                "max_output_tokens": 100000,
                "supports_json_mode": True,
                "supports_function_calling": True,
                "supports_reasoning": True,
                "input_price": 1.10,
                "output_price": 4.40,
            },
        ],
    },
    {
        "name": "Anthropic",
        "slug": "anthropic",
        "description": "Anthropic Claude API.",
        "api_base_url": "https://api.anthropic.com/v1",
        "supports_chat": True,
        "supports_streaming": True,
        "supports_json_mode": False,
        "supports_function_calling": True,
        "supports_vision": True,
        "is_system": True,
        "models": [
            {
                "name": "claude-sonnet-4-20250514",
                "display_name": "Claude Sonnet 4",
                "description": "Anthropic's latest Sonnet model. Best balance of speed and intelligence.",
                "context_window": 200000,
                "max_output_tokens": 16384,
                "supports_vision": True,
                "supports_function_calling": True,
                "input_price": 3.00,
                "output_price": 15.00,
                "is_default": True,
            },
            {
                "name": "claude-3-5-haiku-20241022",
                "display_name": "Claude 3.5 Haiku",
                "description": "Anthropic's fastest model. Low cost.",
                "context_window": 200000,
                "max_output_tokens": 8192,
                "supports_vision": True,
                "supports_function_calling": True,
                "input_price": 0.80,
                "output_price": 4.00,
            },
        ],
    },
    {
        "name": "MiMo (Xiaomi)",
        "slug": "mimo",
        "description": "Xiaomi MiMo models. OpenAI-compatible API.",
        "api_base_url": "https://token-plan-sgp.xiaomimimo.com/v1",
        # Credential lives at the single point (settings.LLM_API_KEY, loaded from
        # the gitignored secrets store). The registry stores no key material and
        # never reads the environment for it.
        # Capability flags per the official mimo.mi.com V2.6 model pages
        # (2026-12-15): omni-modal input (text/image/video/audio), Deep
        # Thinking, Tool Call, Streaming, Structured Output.
        "supports_chat": True,
        "supports_streaming": True,
        "supports_json_mode": True,
        "supports_function_calling": True,
        "supports_vision": True,
        "is_system": True,
        # MiMo V2.6 model set (specs: mimo.mi.com model pages, 2026-12-15; USD
        # prices are pay-as-you-go per 1M tokens, cache miss; Token Plan is
        # credit-based). Model precedence (RULES §13): the PRIMARY model is
        # settings.LLM_MODEL (mimo-v2.6-flash) and the FALLBACK is
        # settings.LLM_MODEL_FALLBACKS (mimo-v2.6-pro) — the registry never
        # overrides the primary. The top-tier mimo-v2.6-pro-ultraspeed is
        # MANUAL ONLY (switch settings.LLM_MODEL to use it): 10x the pro tier
        # cost, so it must never be is_default nor auto-added to the chain.
        "models": [
            {
                "name": "mimo-v2.6-flash",
                "display_name": "MiMo-V2.6-Flash",
                "description": (
                    "PRIMARY intent model (settings.LLM_MODEL). Full-modality "
                    "low-cost reasoning model; best balance for high-frequency "
                    "calls. Token Plan: 100/200 credits per 1M in/out."
                ),
                "context_window": 1_048_576,
                "max_output_tokens": 131_072,
                "supports_vision": True,
                "supports_json_mode": True,
                "supports_function_calling": True,
                "supports_reasoning": True,
                "input_price": 0.14,
                "output_price": 0.28,
                "is_default": True,
            },
            {
                "name": "mimo-v2.6-pro",
                "display_name": "MiMo-V2.6-Pro",
                "description": (
                    "Model-level FALLBACK (settings.LLM_MODEL_FALLBACKS). "
                    "Flagship reasoning model. Token Plan: 300/600 credits per "
                    "1M in/out."
                ),
                "context_window": 1_048_576,
                "max_output_tokens": 131_072,
                "supports_vision": True,
                "supports_json_mode": True,
                "supports_function_calling": True,
                "supports_reasoning": True,
                "input_price": 0.435,
                "output_price": 0.87,
                "is_default": False,
            },
            {
                "name": "mimo-v2.6-pro-ultraspeed",
                "display_name": "MiMo-V2.6-Pro-UltraSpeed",
                "description": (
                    "MANUAL top-tier: pro quality at up to 20x output speed. "
                    "10x the pro tier cost (Token Plan: 3000/6000 credits per "
                    "1M in/out) — use only by switching settings.LLM_MODEL; "
                    "never auto-selected."
                ),
                "context_window": 1_048_576,
                "max_output_tokens": 131_072,
                "supports_vision": True,
                "supports_json_mode": True,
                "supports_function_calling": True,
                "supports_reasoning": True,
                "input_price": 4.35,
                "output_price": 8.70,
                "is_default": False,
            },
        ],
    },
    {
        "name": "Google",
        "slug": "google",
        "description": "Google Gemini API.",
        "api_base_url": "https://generativelanguage.googleapis.com/v1beta/openai",
        "supports_chat": True,
        "supports_streaming": True,
        "supports_json_mode": True,
        "supports_function_calling": True,
        "supports_vision": True,
        "is_system": True,
        "models": [
            {
                "name": "gemini-2.5-flash",
                "display_name": "Gemini 2.5 Flash",
                "description": "Google's fast multimodal model.",
                "context_window": 1048576,
                "max_output_tokens": 65536,
                "supports_vision": True,
                "supports_json_mode": True,
                "supports_function_calling": True,
                "supports_reasoning": True,
                "input_price": 0.15,
                "output_price": 0.60,
                "is_default": True,
            },
            {
                "name": "gemini-2.5-pro",
                "display_name": "Gemini 2.5 Pro",
                "description": "Google's most capable model.",
                "context_window": 1048576,
                "max_output_tokens": 65536,
                "supports_vision": True,
                "supports_json_mode": True,
                "supports_function_calling": True,
                "supports_reasoning": True,
                "input_price": 1.25,
                "output_price": 10.00,
            },
        ],
    },
    {
        "name": "Mistral",
        "slug": "mistral",
        "description": "Mistral AI API.",
        "api_base_url": "https://api.mistral.ai/v1",
        "supports_chat": True,
        "supports_streaming": True,
        "supports_json_mode": True,
        "supports_function_calling": True,
        "supports_vision": False,
        "is_system": True,
        "models": [
            {
                "name": "mistral-large-latest",
                "display_name": "Mistral Large",
                "description": "Mistral's flagship model.",
                "context_window": 128000,
                "max_output_tokens": 32768,
                "supports_json_mode": True,
                "supports_function_calling": True,
                "input_price": 2.00,
                "output_price": 6.00,
                "is_default": True,
            },
            {
                "name": "mistral-small-latest",
                "display_name": "Mistral Small",
                "description": "Mistral's fast, cheap model.",
                "context_window": 32000,
                "max_output_tokens": 32768,
                "supports_json_mode": True,
                "supports_function_calling": True,
                "input_price": 0.10,
                "output_price": 0.30,
            },
        ],
    },
    {
        "name": "DeepSeek",
        "slug": "deepseek",
        "description": "DeepSeek API. Strong reasoning models.",
        "api_base_url": "https://api.deepseek.com/v1",
        "supports_chat": True,
        "supports_streaming": True,
        "supports_json_mode": True,
        "supports_function_calling": True,
        "supports_vision": False,
        "is_system": True,
        "models": [
            {
                "name": "deepseek-chat",
                "display_name": "DeepSeek V3",
                "description": "DeepSeek V3 general-purpose model.",
                "context_window": 65536,
                "max_output_tokens": 8192,
                "supports_json_mode": True,
                "supports_function_calling": True,
                "input_price": 0.14,
                "output_price": 0.28,
                "is_default": True,
            },
            {
                "name": "deepseek-reasoner",
                "display_name": "DeepSeek R1",
                "description": "DeepSeek R1 reasoning model.",
                "context_window": 65536,
                "max_output_tokens": 8192,
                "supports_reasoning": True,
                "input_price": 0.55,
                "output_price": 2.19,
            },
        ],
    },
]


def seed_registry() -> tuple[int, int]:
    """Upsert the provider/model registry from the ``PROVIDERS`` seed data.

    Exactly one model per provider is left with ``is_default=True`` — the seeded
    default, so a stale default from an older seed (e.g. the retired
    MiMo-7B-RL) cannot linger alongside it. Non-seeded rows are never deleted.

    Returns ``(created_providers, created_models)``.
    """
    from apps.llm_providers.models import LLMModel, LLMProvider

    created_providers = 0
    created_models = 0

    for p_data in PROVIDERS:
        # Copy before popping: PROVIDERS must stay intact so seeding is
        # re-runnable in the same process (tests, repeated admin runs).
        p_data = dict(p_data)
        models_data = p_data.pop("models", [])

        provider, created = LLMProvider.objects.update_or_create(
            slug=p_data["slug"],
            defaults=p_data,
        )
        if created:
            created_providers += 1

        for m_data in models_data:
            model_obj, created = LLMModel.objects.update_or_create(
                provider=provider,
                name=m_data["name"],
                defaults=m_data,
            )
            if created:
                created_models += 1
            if m_data.get("is_default"):
                # Exactly one default model per provider: a stale default from
                # an older seed (e.g. the retired MiMo-7B-RL) must not linger
                # alongside the seeded one.
                (
                    provider.models.filter(is_default=True)  # type: ignore[attr-defined]
                    .exclude(pk=model_obj.pk)
                    .update(is_default=False)
                )

    return created_providers, created_models


def seed_active_intent_config() -> None:
    """Reconcile the active intent LLM config with the settings primary.

    The ``ActiveLLMConfig`` "intent" record is display/reconciliation data; the
    engine's behaviour comes from settings (RULES §13). It must therefore
    mirror ``settings.LLM_PROVIDER`` / ``settings.LLM_MODEL`` and their
    sampling values — never a hardcoded provider/model pair. Fail-closed: a
    configured primary missing from the registry raises. When the intent engine
    is disabled (``LLM_PROVIDER="none"``), a stale record is explicitly deleted —
    there is no active intent model in that state, and keeping one would be a
    lie.
    """
    from django.conf import settings as django_settings

    from apps.llm_providers.models import ActiveLLMConfig, LLMModel, LLMProvider

    engine_enabled = (
        django_settings.INTENT_ENGINE_ENABLED
        and django_settings.LLM_PROVIDER != "none"
    )
    if not engine_enabled:
        ActiveLLMConfig.objects.filter(purpose=ActiveLLMConfig.PURPOSE_INTENT).delete()
        return

    provider = LLMProvider.objects.filter(slug=django_settings.LLM_PROVIDER).first()
    if provider is None:
        raise RuntimeError(
            f"Cannot seed the active intent config: provider "
            f"'{django_settings.LLM_PROVIDER}' (settings.LLM_PROVIDER) is not in "
            f"the registry. Run the full seed first (fail-closed)."
        )
    model = LLMModel.objects.filter(
        provider=provider, name=django_settings.LLM_MODEL
    ).first()
    if model is None:
        raise RuntimeError(
            f"Cannot seed the active intent config: model "
            f"'{django_settings.LLM_MODEL}' (settings.LLM_MODEL) is not "
            f"registered for provider '{provider.slug}'. Fix the seed or "
            f"settings (fail-closed)."
        )

    ActiveLLMConfig.objects.update_or_create(
        purpose=ActiveLLMConfig.PURPOSE_INTENT,
        defaults={
            "provider": provider,
            "model": model,
            "temperature": django_settings.LLM_TEMPERATURE,
            "max_tokens": django_settings.LLM_MAX_TOKENS,
            "timeout_seconds": django_settings.LLM_TIMEOUT_SECONDS,
        },
    )


def seed() -> None:
    """Seed LLM providers and models into the database (CLI entry point)."""

    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "voyant_project.settings")
    import django

    django.setup()

    created_providers, created_models = seed_registry()
    seed_active_intent_config()

    from apps.llm_providers.models import LLMModel, LLMProvider

    total_providers = LLMProvider.objects.count()
    total_models = LLMModel.objects.count()
    print(f"Seeded: {created_providers} providers, {created_models} models")
    print(f"Total:  {total_providers} providers, {total_models} models")


if __name__ == "__main__":
    seed()
