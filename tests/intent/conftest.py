"""Shared fixtures for the Intent Engine adversarial suites."""

from __future__ import annotations

import pytest

from apps.intent.engine import IntentEngine, reset_intent_engine

# ── Fixtures ───────────────────────────────────────────────────────────────


@pytest.fixture
def engine(settings):
    """Create a fresh IntentEngine with the LLM disabled (pure validation).

    AI/LLM behavior is resolved from Django settings (single source of truth),
    so the LLM is disabled there — this drives generate_plan's fail-closed
    unavailable path instead of a live provider call.
    """
    reset_intent_engine()
    settings.LLM_PROVIDER = "none"
    settings.INTENT_ENGINE_ENABLED = True
    return IntentEngine()


@pytest.fixture
def tenant_id():
    return "tenant-abc-123"
