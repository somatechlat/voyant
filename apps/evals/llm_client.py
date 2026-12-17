"""Chat-completion client for the eval engine (LLM judge + LLM target).

Single-point configuration (RULES §13/§14):

* Behavior (provider slug, model, sampling, timeout) comes from Django settings
  via :func:`apps.core.lib.ai_config.resolve_ai_config`.
* Provider *infrastructure* (API base URL, per-provider timeout) comes from the
  ``LLMProvider`` registry in :mod:`apps.llm_providers`, with the same precedence
  the intent engine uses: the registry supplies infrastructure only; the model
  is always ``settings.LLM_MODEL`` and is never overridden by a registry flag.
* The credential is resolved from the secrets store via
  :func:`apps.core.lib.ai_config.resolve_api_key` — never from an env var, a
  plaintext DB column, or code.

Model resolution (D-02 — zero brand strings, never a silent fallback): the
working model is the **explicit** ``judge_model`` the caller supplied (the
governed config id carried on the run config), or else the governed config's
model. If neither resolves a model, the call REFUSES with
:class:`LLMChatError` and the eval run fails honestly — never a brand default,
never a fabricated score.

Fail-closed: a missing credential, a non-2xx response, or a response without a
usable message raises :class:`LLMChatError`. There is exactly ONE configured
provider and NO silent model failover — an eval judge must score against the
model it was configured with, deterministically.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Protocol

import httpx

from apps.core.lib.ai_config import resolve_ai_config, resolve_api_key
from apps.evals.errors import LLMChatError


@dataclass(frozen=True)
class ChatModelConfig:
    """Resolved chat-call configuration (includes the credential)."""

    provider_slug: str
    model: str
    api_url: str
    api_key: str
    temperature: float
    max_tokens: int
    timeout_seconds: int


def resolve_chat_model_config(*, model_override: str | None = None) -> ChatModelConfig:
    """Build the chat-call config from settings + the provider registry + secrets.

    ``model_override`` is the explicit ``judge_model`` id supplied by the caller
    (a governed config id from screen 18's registry). It wins over the governed
    default; when neither resolves a model the call refuses fail-closed.
    """
    cfg = resolve_ai_config()
    if cfg.provider == "none":
        raise LLMChatError(
            "No LLM provider is configured (settings.LLM_PROVIDER == 'none'); "
            "the eval LLM client refuses to run without a provider (fail-closed)."
        )
    api_key = resolve_api_key(cfg.provider)

    model = (model_override or "").strip() or cfg.model
    if not model:
        raise LLMChatError(
            "No judge model resolves: the governed config (screen 18 · "
            "/v1/llm/models) supplies no model and no explicit judge_model was "
            "supplied. Refusing to call without a model (fail-closed) — never a "
            "brand fallback, never a fabricated score."
        )

    from apps.llm_providers.models import LLMProvider

    registered = LLMProvider.objects.filter(slug=cfg.provider, status="active").first()
    api_url = registered.api_base_url if registered else cfg.api_url
    timeout_seconds = registered.timeout_seconds if registered else cfg.timeout_seconds

    return ChatModelConfig(
        provider_slug=cfg.provider,
        model=model,
        api_url=api_url.rstrip("/"),
        api_key=api_key,
        temperature=cfg.temperature,
        max_tokens=cfg.max_tokens,
        timeout_seconds=timeout_seconds,
    )


class LLMChatClient(Protocol):
    """What the judge and the LLM target need from a chat model."""

    def complete(
        self,
        *,
        system: str,
        user: str,
        temperature: float = 0.0,
        max_tokens: int = 1024,
        json_mode: bool = False,
    ) -> str:
        """Return the assistant message content for one chat completion."""
        ...


class DefaultLLMClient:
    """Industry-standard ``/chat/completions`` wire-protocol call against the
    configured provider (provider-agnostic transport contract)."""

    def __init__(self, config: ChatModelConfig) -> None:
        self._config = config

    def complete(
        self,
        *,
        system: str,
        user: str,
        temperature: float = 0.0,
        max_tokens: int = 1024,
        json_mode: bool = False,
    ) -> str:
        payload: dict[str, Any] = {
            "model": self._config.model,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            "temperature": temperature,
            "max_tokens": max_tokens,
        }
        if json_mode:
            payload["response_format"] = {"type": "json_object"}
        try:
            response = httpx.post(
                f"{self._config.api_url}/chat/completions",
                headers={
                    "Authorization": f"Bearer {self._config.api_key}",
                    "Content-Type": "application/json",
                },
                json=payload,
                timeout=self._config.timeout_seconds,
            )
            response.raise_for_status()
            data = response.json()
        except (httpx.HTTPError, ValueError) as exc:
            raise LLMChatError(
                f"LLM call to provider {self._config.provider_slug!r} "
                f"(model {self._config.model!r}) failed: {exc}"
            ) from exc

        try:
            content = data["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError) as exc:
            raise LLMChatError(
                f"LLM response from provider {self._config.provider_slug!r} has no "
                f"choices[0].message.content: {data!r}"
            ) from exc
        if not isinstance(content, str) or not content:
            raise LLMChatError(
                f"LLM response content from provider {self._config.provider_slug!r} "
                f"is empty or not text: {content!r}"
            )
        return content


def get_default_llm_client(*, model_override: str | None = None) -> DefaultLLMClient:
    """Client for the single configured provider (resolved on every call).

    ``model_override`` is an explicit caller-supplied judge/model id; it wins
    over the governed default and never silently falls back to a brand string.
    """
    return DefaultLLMClient(resolve_chat_model_config(model_override=model_override))
