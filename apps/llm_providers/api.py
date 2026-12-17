"""LLM Providers API — Admin endpoints for managing LLM providers and models."""

from __future__ import annotations

import logging
from typing import Any

from django.db import transaction
from ninja import Router
from ninja.errors import HttpError

from apps.core.lib.ai_config import try_resolve_api_key
from apps.core.security.auth import require_permission
from apps.llm_providers.models import ActiveLLMConfig, LLMModel, LLMProvider

logger = logging.getLogger(__name__)

llm_router = Router(tags=["llm-providers"], auth=require_permission("read:*"))


# ── Providers ────────────────────────────────────────────────────────────────


@llm_router.get("/providers")
def list_providers(request):
    """List all LLM providers with their models."""
    providers = LLMProvider.objects.all()
    return [
        {
            "id": str(p.id),
            "name": p.name,
            "slug": p.slug,
            "description": p.description,
            "status": p.status,
            "api_base_url": p.api_base_url,
            "supports_chat": p.supports_chat,
            "supports_streaming": p.supports_streaming,
            "supports_json_mode": p.supports_json_mode,
            "supports_function_calling": p.supports_function_calling,
            "supports_vision": p.supports_vision,
            "is_system": p.is_system,
            "model_count": p.models.count(),  # type: ignore[attr-defined]
            "models": [
                {
                    "id": str(m.id),
                    "name": m.name,
                    "display_name": m.display_name,
                    "status": m.status,
                    "context_window": m.context_window,
                    "max_output_tokens": m.max_output_tokens,
                    "supports_vision": m.supports_vision,
                    "supports_function_calling": m.supports_function_calling,
                    "supports_json_mode": m.supports_json_mode,
                    "supports_reasoning": m.supports_reasoning,
                    "input_price": m.input_price,
                    "output_price": m.output_price,
                    "is_default": m.is_default,
                    "use_count": m.use_count,
                }
                for m in p.models.all()  # type: ignore[attr-defined]
            ],
        }
        for p in providers
    ]


def _create_model_row(provider: LLMProvider, data: dict[str, Any]) -> LLMModel:
    """Create one provider model row — the single write path for models.

    Deterministic truth law: ``is_default=True`` MOVES the default — the same
    caller transaction clears ``is_default`` on the provider's other rows (last
    explicit write wins, deterministic and auditable), so a write can never
    leave two defaults for one provider.
    """
    model = LLMModel.objects.create(
        provider=provider,
        name=data.get("name", ""),
        display_name=data.get("display_name", ""),
        description=data.get("description", ""),
        context_window=data.get("context_window", 4096),
        max_output_tokens=data.get("max_output_tokens", 4096),
        supports_vision=data.get("supports_vision", False),
        supports_function_calling=data.get("supports_function_calling", False),
        supports_json_mode=data.get("supports_json_mode", False),
        supports_reasoning=data.get("supports_reasoning", False),
        input_price=data.get("input_price", 0.0),
        output_price=data.get("output_price", 0.0),
        is_default=data.get("is_default", False),
    )
    if model.is_default:
        provider.models.exclude(pk=model.pk).update(is_default=False)  # type: ignore[attr-defined]
    return model


@llm_router.post("/providers", auth=require_permission("write:settings"))
def create_provider(request, payload: dict[str, Any]):
    """Create a new LLM provider."""
    from django.utils.text import slugify

    name = payload.get("name", "")
    if not name:
        raise HttpError(400, "name is required")

    slug = payload.get("slug") or slugify(name)

    if LLMProvider.objects.filter(slug=slug).exists():
        raise HttpError(409, f"Provider with slug '{slug}' already exists")

    # One transaction per write: provider + its models land together, and a
    # default move (see _create_model_row) is atomic with the row it moves.
    with transaction.atomic():
        provider = LLMProvider.objects.create(
            name=name,
            slug=slug,
            description=payload.get("description", ""),
            api_base_url=payload.get("api_base_url", ""),
            supports_chat=payload.get("supports_chat", True),
            supports_streaming=payload.get("supports_streaming", True),
            supports_json_mode=payload.get("supports_json_mode", False),
            supports_function_calling=payload.get("supports_function_calling", False),
            supports_vision=payload.get("supports_vision", False),
            default_headers=payload.get("default_headers", {}),
            rate_limit_rpm=payload.get("rate_limit_rpm", 0),
            timeout_seconds=payload.get("timeout_seconds", 30),
        )

        models_data = payload.get("models", [])
        for m in models_data:
            _create_model_row(provider, m)

    return {
        "id": str(provider.id),
        "name": provider.name,
        "slug": provider.slug,
        "models_created": len(models_data),
    }


@llm_router.put("/providers/{provider_id}", auth=require_permission("write:settings"))
def update_provider(request, provider_id: str, payload: dict[str, Any]):
    """Update an LLM provider."""
    provider = LLMProvider.objects.filter(id=provider_id).first()
    if not provider:
        raise HttpError(404, "Provider not found")

    for field in [
        "name",
        "description",
        "api_base_url",
        "status",
        "supports_chat",
        "supports_streaming",
        "supports_json_mode",
        "supports_function_calling",
        "supports_vision",
        "rate_limit_rpm",
        "timeout_seconds",
    ]:
        if field in payload:
            setattr(provider, field, payload[field])

    provider.save()
    return {"id": str(provider.id), "name": provider.name, "status": "updated"}


@llm_router.delete("/providers/{provider_id}", auth=require_permission("write:settings"))
def delete_provider(request, provider_id: str):
    """Delete an LLM provider (system providers cannot be deleted)."""
    provider = LLMProvider.objects.filter(id=provider_id).first()
    if not provider:
        raise HttpError(404, "Provider not found")
    if provider.is_system:
        raise HttpError(403, "System providers cannot be deleted")
    provider.delete()
    return {"status": "deleted", "provider_id": provider_id}


# ── Models ───────────────────────────────────────────────────────────────────


@llm_router.get("/models")
def list_models(request, provider_id: str | None = None):
    """List all models across providers."""
    qs = LLMModel.objects.select_related("provider").all()
    if provider_id:
        qs = qs.filter(provider_id=provider_id)

    return [
        {
            "id": str(m.id),
            "provider_name": m.provider.name,
            "provider_slug": m.provider.slug,
            "name": m.name,
            "display_name": m.display_name,
            "description": m.description,
            "status": m.status,
            "context_window": m.context_window,
            "max_output_tokens": m.max_output_tokens,
            "supports_vision": m.supports_vision,
            "supports_function_calling": m.supports_function_calling,
            "supports_json_mode": m.supports_json_mode,
            "supports_reasoning": m.supports_reasoning,
            "input_price": m.input_price,
            "output_price": m.output_price,
            "is_default": m.is_default,
            "use_count": m.use_count,
            "avg_latency_ms": m.avg_latency_ms,
        }
        for m in qs
    ]


@llm_router.post("/providers/{provider_id}/models", auth=require_permission("write:settings"))
def add_model(request, provider_id: str, payload: dict[str, Any]):
    """Add a model to a provider (``is_default=True`` moves the default)."""
    provider = LLMProvider.objects.filter(id=provider_id).first()
    if not provider:
        raise HttpError(404, "Provider not found")

    with transaction.atomic():
        model = _create_model_row(provider, payload)

    return {"id": str(model.id), "name": model.name, "provider": provider.name}


# ── Active Configuration ─────────────────────────────────────────────────────


@llm_router.get("/active")
def get_active_config(request):
    """Get the active LLM configuration for each purpose."""
    configs = ActiveLLMConfig.objects.select_related("provider", "model").all()
    result = {}
    for c in configs:
        result[c.purpose] = {
            "provider_id": str(c.provider_id) if c.provider_id else None,  # type: ignore[attr-defined]
            "provider_name": c.provider.name if c.provider else None,
            "model_id": str(c.model_id) if c.model_id else None,  # type: ignore[attr-defined]
            "model_name": c.model.name if c.model else None,
            "temperature": c.temperature,
            "max_tokens": c.max_tokens,
            "timeout_seconds": c.timeout_seconds,
        }
    return result


@llm_router.put("/active/{purpose}", auth=require_permission("write:settings"))
def set_active_config(request, purpose: str, payload: dict[str, Any]):
    """Set the active LLM for a purpose (intent, analysis, scraper, general)."""
    provider_id = payload.get("provider_id")
    model_id = payload.get("model_id")

    provider = LLMProvider.objects.filter(id=provider_id).first() if provider_id else None
    model = LLMModel.objects.filter(id=model_id).first() if model_id else None

    config, _ = ActiveLLMConfig.objects.update_or_create(
        purpose=purpose,
        defaults={
            "provider": provider,
            "model": model,
            "temperature": payload.get("temperature", 0.1),
            "max_tokens": payload.get("max_tokens", 4096),
            "timeout_seconds": payload.get("timeout_seconds", 30),
        },
    )

    # Also update the Intent Engine if purpose is 'intent'
    if purpose == "intent" and provider and model:
        _update_intent_engine_config(provider, model, payload)

    return {
        "purpose": purpose,
        "provider": provider.name if provider else None,
        "model": model.name if model else None,
        "status": "active",
    }


def _update_intent_engine_config(provider: LLMProvider, model: LLMModel, payload: dict):
    """Invalidate the Intent Engine's cached config so it re-reads settings/registry.

    The engine resolves behaviour from Django settings and builds its failover
    chain from the LLMProvider registry at call time (RULES §13) — there is no
    mutable in-process config to patch and no raw key to copy. Switching the
    active provider is a registry write (done by the caller); here we only drop
    the engine's caches so the change is picked up on the next plan.
    """
    from apps.intent.engine import get_intent_engine, reset_failover_chain

    reset_failover_chain()
    get_intent_engine()._plan_cache.clear()


@llm_router.post("/test", auth=require_permission("write:settings"))
def test_provider(request, payload: dict[str, Any]):
    """Test an LLM provider connection by sending a simple request."""
    import httpx

    provider_id = payload.get("provider_id")
    model_id = payload.get("model_id")

    provider = LLMProvider.objects.filter(id=provider_id).first() if provider_id else None
    model = LLMModel.objects.filter(id=model_id).first() if model_id else None

    if not provider:
        raise HttpError(404, "Provider not found")

    model_name = (model.name if model else "") or str(payload.get("model") or "").strip()
    if not model_name:
        # Never a brand default (D-02 · never-seed-a-default): with neither a
        # registered model row nor an explicit operator-supplied model id, the
        # connection test refuses honestly instead of inventing a model.
        raise HttpError(
            400,
            "no model resolves for the connection test: pass a registered "
            "model_id or an explicit model id — never a brand default (fail-closed)",
        )

    # Credential comes from the single point (settings.LLM_API_KEY) — never a
    # plaintext DB column. Fail-closed: no key means the test cannot run.
    api_key = try_resolve_api_key(provider.slug)
    if not api_key:
        return {
            "status": "error",
            "provider": provider.name,
            "model": model_name,
            "error": (
                f"No credential configured for provider '{provider.slug}'. The "
                f"single LLM credential (settings.LLM_API_KEY) is empty or belongs "
                f"to another provider."
            ),
        }

    try:
        response = httpx.post(
            f"{provider.api_base_url}/chat/completions",
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
            },
            json={
                "model": model_name,
                "messages": [{"role": "user", "content": "Say 'OK' and nothing else."}],
                "max_tokens": 10,
                "temperature": 0,
            },
            timeout=provider.timeout_seconds,
        )
        response.raise_for_status()
        data = response.json()
        content = data.get("choices", [{}])[0].get("message", {}).get("content", "")
        usage = data.get("usage", {})

        return {
            "status": "success",
            "provider": provider.name,
            "model": model_name,
            "response": content[:200],
            "usage": usage,
            "latency_ms": response.elapsed.total_seconds() * 1000,
        }
    except Exception as exc:
        return {
            "status": "error",
            "provider": provider.name,
            "model": model_name,
            "error": str(exc),
        }
