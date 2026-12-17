"""Screen-18 registry surface honesty (D-02 · never-seed-a-default).

With no operator rows the ``/v1/llm/providers|models`` surface is EMPTY and
holds zero brand strings; whatever an operator types round-trips verbatim
(their config data, not product content). The connection test refuses
honestly when no model resolves — never a brand default.
"""

from __future__ import annotations

import json
import re

import pytest
from django.test import RequestFactory
from ninja.errors import HttpError

from apps.llm_providers import api as llm_api
from apps.llm_providers.models import LLMModel, LLMProvider

pytestmark = pytest.mark.django_db

BRAND_RE = re.compile(
    r"openai|anthropic|claude|gemini|mistral|llama|deepseek|qwen|groq|grok"
    r"|gpt-[0-9o]|whisper|dall-?e|sora|midjourney|perplexity|cohere|command-r"
    r"|sonnet|haiku|glm-[0-9]|kimi|minimax|phi-[0-9]|mimo|xiaomi",
    re.IGNORECASE,
)


def request_for():
    return RequestFactory().get("/v1/llm/providers")


class _FakeResponse:
    elapsed = type("Elapsed", (), {"total_seconds": lambda self: 0.01})()

    def raise_for_status(self) -> None:
        return None

    def json(self) -> dict:
        return {"choices": [{"message": {"content": "OK"}}], "usage": {}}


class TestFreshRegistryIsEmpty:
    def test_provider_and_model_lists_are_empty_on_a_fresh_install(self):
        assert llm_api.list_providers(request_for()) == []
        assert llm_api.list_models(request_for()) == []

    def test_empty_surface_carries_zero_brand_strings(self):
        body = json.dumps(llm_api.list_providers(request_for())) + json.dumps(
            llm_api.list_models(request_for())
        )
        assert BRAND_RE.search(body) is None


class TestOperatorRowsRoundTripVerbatim:
    def test_create_provider_and_models_stored_as_typed(self):
        req = request_for()
        created = llm_api.create_provider(
            req,
            {
                "name": "prov-governed",
                "slug": "prov-governed",
                "description": "operator description",
                "api_base_url": "https://llm.invalid/v1",
                "models": [{"name": "cfg-governed-01", "display_name": "cfg display"}],
            },
        )
        assert created["slug"] == "prov-governed"

        (provider,) = llm_api.list_providers(req)
        assert provider["name"] == "prov-governed"
        assert provider["description"] == "operator description"
        assert provider["api_base_url"] == "https://llm.invalid/v1"

        (model,) = llm_api.list_models(req)
        assert model["name"] == "cfg-governed-01"
        assert model["display_name"] == "cfg display"
        assert model["provider_slug"] == "prov-governed"

    def test_add_model_round_trips_verbatim(self):
        req = request_for()
        llm_api.create_provider(req, {"name": "prov-governed", "slug": "prov-governed"})
        (provider,) = llm_api.list_providers(req)

        llm_api.add_model(req, provider["id"], {"name": "cfg-explicit-01"})

        (model,) = llm_api.list_models(req)
        assert model["name"] == "cfg-explicit-01"


class TestConnectionTestNeverSeedsAModel:
    def test_refuses_when_no_model_resolves(self):
        req = request_for()
        provider = LLMProvider.objects.create(
            name="prov-governed",
            slug="prov-governed",
            api_base_url="https://llm.invalid/v1",
        )

        with pytest.raises(HttpError) as exc:
            llm_api.test_provider(req, {"provider_id": str(provider.id)})
        assert exc.value.status_code == 400
        assert "no model resolves" in str(exc.value)

    def test_registered_model_row_is_used_verbatim(self, monkeypatch):
        captured: dict = {}
        monkeypatch.setattr("httpx.post", _capture_post(captured))
        monkeypatch.setattr(
            "apps.llm_providers.api.try_resolve_api_key", lambda slug: "key-under-test"
        )
        req = request_for()
        provider = LLMProvider.objects.create(
            name="prov-governed",
            slug="prov-governed",
            api_base_url="https://llm.invalid/v1",
        )
        model = LLMModel.objects.create(provider=provider, name="cfg-governed-01")

        result = llm_api.test_provider(
            req, {"provider_id": str(provider.id), "model_id": str(model.id)}
        )

        assert result["status"] == "success"
        assert captured["json"]["model"] == "cfg-governed-01"

    def test_explicit_payload_model_is_used_verbatim(self, monkeypatch):
        captured: dict = {}
        monkeypatch.setattr("httpx.post", _capture_post(captured))
        monkeypatch.setattr(
            "apps.llm_providers.api.try_resolve_api_key", lambda slug: "key-under-test"
        )
        req = request_for()
        provider = LLMProvider.objects.create(
            name="prov-governed",
            slug="prov-governed",
            api_base_url="https://llm.invalid/v1",
        )

        result = llm_api.test_provider(
            req, {"provider_id": str(provider.id), "model": "cfg-explicit-01"}
        )

        assert result["status"] == "success"
        assert captured["json"]["model"] == "cfg-explicit-01"


def _capture_post(captured: dict):
    def fake_post(url, *, headers, json, timeout):
        captured.update({"url": url, "headers": headers, "json": json, "timeout": timeout})
        return _FakeResponse()

    return fake_post
