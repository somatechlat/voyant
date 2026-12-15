"""Seed data vs settings: the MiMo model set and its precedence must agree.

The seed declares exactly the correct MiMo V2.6 model set — primary
``settings.LLM_MODEL`` (mimo-v2.6-flash), fallback
``settings.LLM_MODEL_FALLBACKS`` (mimo-v2.6-pro), manual top-tier
mimo-v2.6-pro-ultraspeed — and the registry default must be the settings
primary, never a different model. Pure data tests — no DB.
"""

from __future__ import annotations

from django.conf import settings

from apps.llm_providers.seed import PROVIDERS

EXPECTED_MIMO_MODELS = {
    "mimo-v2.6-flash",
    "mimo-v2.6-pro",
    "mimo-v2.6-pro-ultraspeed",
}


def _mimo_models() -> dict[str, dict]:
    provider = next(p for p in PROVIDERS if p["slug"] == "mimo")
    return {m["name"]: m for m in provider["models"]}


class TestMimoModelSet:
    """The seeded MiMo model set is exactly the V2.6 trio."""

    def test_model_set_is_the_v2_6_trio(self):
        assert set(_mimo_models()) == EXPECTED_MIMO_MODELS

    def test_registry_default_is_the_settings_primary(self):
        """The registry's is_default model must be settings.LLM_MODEL."""
        defaults = [n for n, m in _mimo_models().items() if m.get("is_default")]
        assert defaults == [settings.LLM_MODEL]
        assert settings.LLM_MODEL in EXPECTED_MIMO_MODELS

    def test_settings_fallbacks_are_seeded_and_not_default(self):
        models = _mimo_models()
        assert settings.LLM_MODEL_FALLBACKS, "a real fallback model is required"
        for name in settings.LLM_MODEL_FALLBACKS:
            assert name in models
            assert not models[name].get("is_default")

    def test_manual_top_tier_is_never_auto_selected(self):
        """mimo-v2.6-pro-ultraspeed is manual-only: not primary, not fallback,
        not default — its 10x cost forbids automatic selection."""
        models = _mimo_models()
        top_tier = "mimo-v2.6-pro-ultraspeed"
        assert top_tier in models
        assert not models[top_tier].get("is_default")
        assert settings.LLM_MODEL != top_tier
        assert top_tier not in settings.LLM_MODEL_FALLBACKS

    def test_stale_7b_rl_is_not_in_the_model_set(self):
        """The retired MiMo-7B-RL is no longer seeded."""
        assert "MiMo-7B-RL" not in _mimo_models()
