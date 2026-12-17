"""Bootstrap honesty: the registry is NEVER seeded, and the active-intent
reconciliation mirrors settings fail-closed (D-02 · never-seed-a-default).

A fresh install has an EMPTY registry — the seed/boot entry plants ZERO rows.
The reconciliation only mirrors the settings primary into the
``ActiveLLMConfig`` display record once the operator has registered matching
rows through screen 18's write surface; fixtures are neutral ids
(``cfg-governed-01``-style) and never brand rows.
"""

from __future__ import annotations

import pytest
from django.test import override_settings

from apps.llm_providers.models import ActiveLLMConfig, LLMModel, LLMProvider
from apps.llm_providers.seed import seed, seed_active_intent_config

pytestmark = pytest.mark.django_db

GOVERNED = {
    "LLM_PROVIDER": "prov-governed",
    "LLM_MODEL": "cfg-governed-01",
    "LLM_TEMPERATURE": 0.2,
    "LLM_MAX_TOKENS": 2048,
    "LLM_TIMEOUT_SECONDS": 45,
    "INTENT_ENGINE_ENABLED": True,
}


def _register_operator_rows() -> tuple[LLMProvider, LLMModel]:
    """Rows exactly as an operator creates them through screen 18's write
    surface (neutral governed ids — never seeded, never brand rows)."""
    provider = LLMProvider.objects.create(
        name="prov-governed",
        slug="prov-governed",
        api_base_url="https://llm.invalid/v1",
    )
    model = LLMModel.objects.create(provider=provider, name="cfg-governed-01")
    return provider, model


class TestSeedPlantsNothing:
    def test_fresh_registry_is_empty(self):
        assert not LLMProvider.objects.exists()
        assert not LLMModel.objects.exists()

    def test_bootstrap_plants_zero_rows_when_the_engine_is_disabled(self):
        """The seed ships nothing: running the full boot entry leaves the
        registry untouched — an empty registry is the honest initial state."""
        with override_settings(INTENT_ENGINE_ENABLED=False):
            seed_active_intent_config()
            seed()

        assert not LLMProvider.objects.exists()
        assert not LLMModel.objects.exists()
        assert not ActiveLLMConfig.objects.exists()

    def test_bootstrap_refuses_fail_closed_without_operator_rows(self):
        """With the engine enabled and no operator rows, the reconciliation
        refuses with the reason — it never invents a provider/model row."""
        with override_settings(**GOVERNED):
            with pytest.raises(RuntimeError, match="fail-closed"):
                seed_active_intent_config()

        assert not LLMProvider.objects.exists()
        assert not LLMModel.objects.exists()
        assert not ActiveLLMConfig.objects.exists()


class TestSeedActiveIntentConfig:
    def test_mirrors_settings_primary(self):
        provider, model = _register_operator_rows()
        with override_settings(**GOVERNED):
            seed_active_intent_config()

        config = ActiveLLMConfig.objects.get(purpose=ActiveLLMConfig.PURPOSE_INTENT)
        assert config.provider == provider
        assert config.model == model
        assert config.temperature == GOVERNED["LLM_TEMPERATURE"]
        assert config.max_tokens == GOVERNED["LLM_MAX_TOKENS"]
        assert config.timeout_seconds == GOVERNED["LLM_TIMEOUT_SECONDS"]

    def test_fails_closed_when_settings_model_missing_from_registry(self):
        _register_operator_rows()
        with override_settings(**{**GOVERNED, "LLM_MODEL": "cfg-absent-01"}):
            with pytest.raises(RuntimeError, match="fail-closed"):
                seed_active_intent_config()

    def test_fails_closed_when_settings_provider_missing_from_registry(self):
        _register_operator_rows()
        with override_settings(**{**GOVERNED, "LLM_PROVIDER": "prov-absent"}):
            with pytest.raises(RuntimeError, match="fail-closed"):
                seed_active_intent_config()

    def test_disabled_engine_has_no_active_intent_config(self):
        """With the intent engine disabled there is no active intent model; a
        stale record is explicitly deleted, not left lying."""
        _register_operator_rows()
        with override_settings(**GOVERNED):
            seed_active_intent_config()
        assert ActiveLLMConfig.objects.filter(purpose=ActiveLLMConfig.PURPOSE_INTENT).exists()

        with override_settings(**{**GOVERNED, "LLM_PROVIDER": "none"}):
            seed_active_intent_config()

        assert not ActiveLLMConfig.objects.filter(purpose=ActiveLLMConfig.PURPOSE_INTENT).exists()
