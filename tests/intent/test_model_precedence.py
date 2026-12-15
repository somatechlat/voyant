"""Model precedence: the PRIMARY model is settings.LLM_MODEL — never the
registry's default model.

The registry supplies only infrastructure (API URL, timeout) and FALLBACK
candidates. Model-level fallbacks come from settings.LLM_MODEL_FALLBACKS; the
manual top-tier model (mimo-v2.6-pro-ultraspeed) is never auto-selected.
"""

from __future__ import annotations

import pytest

from apps.intent.engine_providers import _build_failover_chain, reset_failover_chain
from apps.llm_providers.models import LLMModel, LLMProvider

# Test-only credential placeholder (RULES §5: test data, clearly test-only).
TEST_API_KEY = "unit-test-key-not-a-real-secret"

REGISTRY_DEFAULT_DECOY = "MiMo-7B-RL"  # the retired model the old seed defaulted to


@pytest.fixture
def settings_overrides(settings):
    """Wire settings to the real MiMo V2.6 primary/fallback configuration."""
    settings.LLM_PROVIDER = "mimo"
    settings.LLM_MODEL = "mimo-v2.6-flash"
    settings.LLM_MODEL_FALLBACKS = ["mimo-v2.6-pro"]
    settings.LLM_API_KEY = TEST_API_KEY
    settings.LLM_API_URL = "https://token-plan-sgp.xiaomimimo.com/v1"
    settings.LLM_TIMEOUT_SECONDS = 30
    settings.INTENT_ENGINE_ENABLED = True
    reset_failover_chain()
    yield settings
    reset_failover_chain()


def _make_provider(slug: str, api_base_url: str, models: list[dict], timeout: int = 30):
    provider = LLMProvider.objects.create(
        name=slug,
        slug=slug,
        api_base_url=api_base_url,
        timeout_seconds=timeout,
    )
    for model in models:
        LLMModel.objects.create(provider=provider, **model)
    return provider


def _mimo_provider(models: list[dict], timeout: int = 30):
    return _make_provider(
        "mimo",
        "https://token-plan-sgp.xiaomimimo.com/v1",
        models,
        timeout=timeout,
    )


MIMO_MODELS = [
    {"name": REGISTRY_DEFAULT_DECOY, "is_default": True},  # stale default — must lose
    {"name": "mimo-v2.6-flash", "is_default": False},
    {"name": "mimo-v2.6-pro"},
    {"name": "mimo-v2.6-pro-ultraspeed"},
]


@pytest.mark.django_db
class TestPrimaryModelPrecedence:
    def test_primary_is_settings_model_not_registry_default(self, settings_overrides):
        _mimo_provider(MIMO_MODELS)

        chain = _build_failover_chain()

        assert chain, "chain must not be empty with a configured credential"
        assert chain[0].model == settings_overrides.LLM_MODEL
        assert chain[0].model == "mimo-v2.6-flash"
        assert chain[0].model != REGISTRY_DEFAULT_DECOY
        assert REGISTRY_DEFAULT_DECOY not in [c.model for c in chain]

    def test_model_fallbacks_come_from_settings(self, settings_overrides):
        _mimo_provider(MIMO_MODELS)

        chain = _build_failover_chain()

        assert [c.model for c in chain] == [
            settings_overrides.LLM_MODEL,
            *settings_overrides.LLM_MODEL_FALLBACKS,
        ]
        assert [c.priority for c in chain] == [0, 1]

    def test_manual_top_tier_is_never_auto_selected(self, settings_overrides):
        _mimo_provider(MIMO_MODELS)

        chain = _build_failover_chain()

        assert "mimo-v2.6-pro-ultraspeed" not in [c.model for c in chain]

    def test_registry_supplies_infrastructure_for_primary(self, settings_overrides):
        provider = _mimo_provider(MIMO_MODELS, timeout=77)

        chain = _build_failover_chain()

        assert chain[0].name == provider.slug
        assert chain[0].api_url == provider.api_base_url
        assert chain[0].timeout_seconds == 77

    def test_unregistered_provider_still_uses_settings_model(self, settings_overrides):
        """Fresh deploy: no registry rows. The primary model and fallbacks come
        from settings; infrastructure falls back to the settings defaults."""
        chain = _build_failover_chain()

        assert [c.model for c in chain] == [
            settings_overrides.LLM_MODEL,
            *settings_overrides.LLM_MODEL_FALLBACKS,
        ]
        assert chain[0].api_url == settings_overrides.LLM_API_URL
        assert chain[0].timeout_seconds == settings_overrides.LLM_TIMEOUT_SECONDS


@pytest.mark.django_db
class TestRegistrySuppliesFallbackCandidatesOnly:
    def test_other_provider_default_model_is_a_fallback_candidate(
        self, settings_overrides, monkeypatch
    ):
        _mimo_provider(MIMO_MODELS)
        _make_provider(
            "deepseek",
            "https://api.deepseek.com/v1",
            [{"name": "deepseek-chat", "is_default": True}],
        )
        # Enumerate candidates as if every provider had a credential; the real
        # single-credential resolution is covered by the next test.
        monkeypatch.setattr(
            "apps.intent.engine_providers.try_resolve_api_key",
            lambda slug: TEST_API_KEY,
        )

        chain = _build_failover_chain()

        names_models = [(c.name, c.model) for c in chain]
        assert names_models[0] == ("mimo", "mimo-v2.6-flash")
        assert ("deepseek", "deepseek-chat") in names_models
        # The primary slot never carries a registry default model.
        assert chain[0].model == settings_overrides.LLM_MODEL

    def test_provider_without_default_model_supplies_no_candidate(
        self, settings_overrides, monkeypatch
    ):
        """No placeholder model name is ever fabricated for a provider that
        declares no active default model (RULES §14)."""
        _mimo_provider(MIMO_MODELS)
        _make_provider("nodemodel", "https://example.invalid/v1", [])
        monkeypatch.setattr(
            "apps.intent.engine_providers.try_resolve_api_key",
            lambda slug: TEST_API_KEY,
        )

        chain = _build_failover_chain()

        assert all(c.name != "nodemodel" for c in chain)
        assert all(c.model != "default" for c in chain)

    def test_provider_without_credential_is_skipped(self, settings_overrides):
        """With real credential resolution (one credential, one configured
        provider), a non-configured provider supplies no candidate."""
        _mimo_provider(MIMO_MODELS)
        _make_provider(
            "deepseek",
            "https://api.deepseek.com/v1",
            [{"name": "deepseek-chat", "is_default": True}],
        )

        chain = _build_failover_chain()

        assert [c.name for c in chain] == ["mimo", "mimo"]
