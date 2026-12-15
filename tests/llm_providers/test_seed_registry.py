"""seed_registry()/seed_active_intent_config() behaviour: correct model set,
one default per provider, and an active intent config that mirrors settings —
never a hardcoded provider/model pair. Fail-closed on a missing primary.
"""

from __future__ import annotations

import pytest

from apps.llm_providers.models import ActiveLLMConfig, LLMModel, LLMProvider
from apps.llm_providers.seed import seed_active_intent_config, seed_registry

pytestmark = pytest.mark.django_db


def _mimo_defaults() -> dict[str, LLMModel]:
    provider = LLMProvider.objects.get(slug="mimo")
    return {m.name: m for m in provider.models.all()}  # type: ignore[attr-defined]


class TestSeedRegistry:
    def test_seeds_v2_6_trio_with_settings_primary_as_default(self, settings):
        seed_registry()
        models = _mimo_defaults()
        assert set(models) == {
            "mimo-v2.6-flash",
            "mimo-v2.6-pro",
            "mimo-v2.6-pro-ultraspeed",
        }
        defaults = [n for n, m in models.items() if m.is_default]
        assert defaults == [settings.LLM_MODEL]

    def test_reseed_clears_stale_default(self, settings):
        """A default left by an older seed (the retired MiMo-7B-RL) must not
        survive a reseed alongside the seeded default."""
        seed_registry()
        provider = LLMProvider.objects.get(slug="mimo")
        stale = LLMModel.objects.create(
            provider=provider, name="MiMo-7B-RL", is_default=True
        )

        seed_registry()  # idempotent re-run in the same process

        stale.refresh_from_db()
        models = _mimo_defaults()
        assert stale.is_default is False
        defaults = [n for n, m in models.items() if m.is_default]
        assert defaults == [settings.LLM_MODEL]


class TestSeedActiveIntentConfig:
    def test_mirrors_settings_primary(self, settings):
        seed_registry()
        seed_active_intent_config()

        config = ActiveLLMConfig.objects.get(purpose=ActiveLLMConfig.PURPOSE_INTENT)
        assert config.provider.slug == settings.LLM_PROVIDER
        assert config.model.name == settings.LLM_MODEL
        assert config.temperature == settings.LLM_TEMPERATURE
        assert config.max_tokens == settings.LLM_MAX_TOKENS
        assert config.timeout_seconds == settings.LLM_TIMEOUT_SECONDS

    def test_fails_closed_when_settings_model_missing_from_registry(self, settings):
        seed_registry()
        settings.LLM_MODEL = "not-in-the-registry"
        with pytest.raises(RuntimeError, match="fail-closed"):
            seed_active_intent_config()

    def test_fails_closed_when_settings_provider_missing_from_registry(self, settings):
        seed_registry()
        settings.LLM_PROVIDER = "not-in-the-registry"
        with pytest.raises(RuntimeError, match="fail-closed"):
            seed_active_intent_config()

    def test_disabled_engine_has_no_active_intent_config(self, settings):
        """With the intent engine disabled there is no active intent model; a
        stale record is explicitly deleted, not left lying."""
        seed_registry()
        seed_active_intent_config()
        assert ActiveLLMConfig.objects.filter(
            purpose=ActiveLLMConfig.PURPOSE_INTENT
        ).exists()

        settings.LLM_PROVIDER = "none"
        seed_active_intent_config()

        assert not ActiveLLMConfig.objects.filter(
            purpose=ActiveLLMConfig.PURPOSE_INTENT
        ).exists()
