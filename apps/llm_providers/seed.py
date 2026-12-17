"""LLM Providers — active-config reconciliation. Ships NO seed rows.

A fresh install has an EMPTY provider registry: providers and models are
OPERATOR configuration data, added through screen 18's ONE write surface
(O-18 · ``POST /v1/llm/providers`` / ``POST /v1/llm/providers/{id}/models``).
Nothing here plants rows — a seeded catalog would be product content and a
brand leak (D-02 · never-seed-a-default law: ``no configurado`` / an empty
registry is the honest initial state).

This module only reconciles the ``ActiveLLMConfig`` "intent" DISPLAY record
with the behaviour configured in Django settings (RULES §13): the engine's
behaviour comes from settings, and the registry is operator data — the
reconciliation mirrors one onto the other's display row, never inventing
either.

Run: docker exec voyant_api python apps/llm_providers/seed.py
"""

from __future__ import annotations

import os


def seed_active_intent_config() -> None:
    """Reconcile the active intent LLM config with the settings primary.

    The ``ActiveLLMConfig`` "intent" record is display/reconciliation data; the
    engine's behaviour comes from settings (RULES §13). It must therefore
    mirror ``settings.LLM_PROVIDER`` / ``settings.LLM_MODEL`` and their
    sampling values — never a hardcoded provider/model pair. Fail-closed: a
    configured primary missing from the registry raises — the operator must
    register their provider/model rows through screen 18's write surface
    first. When the intent engine is disabled (``LLM_PROVIDER="none"``), a
    stale record is explicitly deleted — there is no active intent model in
    that state, and keeping one would be a lie.
    """
    from django.conf import settings as django_settings

    from apps.llm_providers.models import ActiveLLMConfig, LLMModel, LLMProvider

    engine_enabled = (
        django_settings.INTENT_ENGINE_ENABLED and django_settings.LLM_PROVIDER != "none"
    )
    if not engine_enabled:
        ActiveLLMConfig.objects.filter(purpose=ActiveLLMConfig.PURPOSE_INTENT).delete()
        return

    provider = LLMProvider.objects.filter(slug=django_settings.LLM_PROVIDER).first()
    if provider is None:
        raise RuntimeError(
            f"Cannot reconcile the active intent config: provider "
            f"'{django_settings.LLM_PROVIDER}' (settings.LLM_PROVIDER) is not in "
            f"the registry. Register it through screen 18's write surface "
            f"(POST /v1/llm/providers) first (fail-closed)."
        )
    model = LLMModel.objects.filter(provider=provider, name=django_settings.LLM_MODEL).first()
    if model is None:
        raise RuntimeError(
            f"Cannot reconcile the active intent config: model "
            f"'{django_settings.LLM_MODEL}' (settings.LLM_MODEL) is not "
            f"registered for provider '{provider.slug}'. Register it through "
            f"screen 18's write surface or fix settings (fail-closed)."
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
    """CLI entry point: reconcile the active intent config from the registry.

    Plants NO providers/models — the registry is operator data (see module
    docstring). On an empty registry with the engine enabled this refuses
    fail-closed until the operator registers their provider/model rows.
    """

    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "voyant_project.settings")
    import django

    django.setup()

    seed_active_intent_config()

    from apps.llm_providers.models import LLMModel, LLMProvider

    print(
        f"Registry: {LLMProvider.objects.count()} providers, "
        f"{LLMModel.objects.count()} models (operator data — never seeded)"
    )
    print("Active intent config reconciled with settings.")


if __name__ == "__main__":
    seed()
