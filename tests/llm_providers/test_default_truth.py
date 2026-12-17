"""Deterministic truth law — one default per provider, never an arbitrary pick.

Two halves, defense in depth:

* **Write surface** — ``is_default=True`` atomically MOVES the default: the same
  transaction clears the provider's other default rows (last explicit write
  wins). A write can never leave two defaults.
* **Resolution** — pre-release rows predate enforcement (no data migration per
  precedent), so every path that consults ``is_default`` REFUSES on two or more
  defaults with ``AmbiguousDefaultModelError`` naming the ambiguity — never a
  silent ``.first()``. Zero defaults + no explicit id stays the honest refusal /
  absent-candidate shape.

Fixtures are neutral governed ids (``prov-governed`` / ``cfg-governed-01``
family) — never brand rows.
"""

from __future__ import annotations

import pytest
from django.test import RequestFactory

from apps.intent.engine_providers import _default_model as engine_default_model
from apps.llm_providers import api as llm_api
from apps.llm_providers.models import (
    AmbiguousDefaultModelError,
    LLMModel,
    LLMProvider,
    resolve_default_model,
)

pytestmark = pytest.mark.django_db


def request_for():
    return RequestFactory().post("/v1/llm/providers")


def _provider() -> LLMProvider:
    return LLMProvider.objects.create(
        name="prov-governed",
        slug="prov-governed",
        api_base_url="https://llm.invalid/v1",
    )


class TestDefaultMovesOnWrite:
    def test_add_model_with_is_default_moves_the_default(self):
        provider = _provider()
        old = LLMModel.objects.create(provider=provider, name="cfg-governed-01")
        llm_api.add_model(
            request_for(),
            str(provider.id),
            {"name": "cfg-governed-02", "is_default": True},
        )

        old.refresh_from_db()
        new = LLMModel.objects.get(provider=provider, name="cfg-governed-02")
        assert old.is_default is False  # previous default cleared
        assert new.is_default is True  # last explicit write wins

    def test_add_model_without_is_default_moves_nothing(self):
        provider = _provider()
        current = LLMModel.objects.create(
            provider=provider, name="cfg-governed-01", is_default=True
        )
        llm_api.add_model(request_for(), str(provider.id), {"name": "cfg-governed-02"})

        current.refresh_from_db()
        assert current.is_default is True
        assert LLMModel.objects.get(name="cfg-governed-02").is_default is False

    def test_create_provider_inline_defaults_are_deterministic_last_wins(self):
        llm_api.create_provider(
            request_for(),
            {
                "name": "prov-governed",
                "slug": "prov-governed",
                "models": [
                    {"name": "cfg-governed-01", "is_default": True},
                    {"name": "cfg-governed-02", "is_default": True},
                ],
            },
        )

        defaults = list(LLMModel.objects.filter(is_default=True))
        assert [m.name for m in defaults] == ["cfg-governed-02"]
        assert LLMModel.objects.filter(is_default=False).count() == 1

    def test_default_move_and_row_create_share_one_transaction(self, monkeypatch):
        """A fault after the row write rolls the whole thing back — the clear
        is atomic with the create, not a follow-up statement."""
        provider = _provider()
        old = LLMModel.objects.create(provider=provider, name="cfg-governed-01", is_default=True)
        real_create = llm_api._create_model_row

        def faulted_create(provider_, data):
            real_create(provider_, data)
            raise RuntimeError("fault after the row write")

        monkeypatch.setattr(llm_api, "_create_model_row", faulted_create)

        with pytest.raises(RuntimeError):
            llm_api.add_model(
                request_for(),
                str(provider.id),
                {"name": "cfg-governed-02", "is_default": True},
            )

        assert not LLMModel.objects.filter(name="cfg-governed-02").exists()
        old.refresh_from_db()
        assert old.is_default is True  # the move rolled back with the create


class TestResolutionRefusesAmbiguity:
    """Two defaults = pre-release rows: every is_default path refuses — the
    shared truth helper AND the intent engine's fallback-candidate lookup (the
    one resolution consumer)."""

    def _two_defaults(self) -> LLMProvider:
        provider = _provider()
        LLMModel.objects.create(provider=provider, name="cfg-governed-01", is_default=True)
        LLMModel.objects.create(provider=provider, name="cfg-governed-02", is_default=True)
        return provider

    def test_resolve_default_model_refuses_naming_the_ambiguity(self):
        provider = self._two_defaults()

        with pytest.raises(AmbiguousDefaultModelError) as exc:
            resolve_default_model(provider)

        message = str(exc.value)
        assert "'prov-governed'" in message
        assert "'cfg-governed-01'" in message
        assert "'cfg-governed-02'" in message
        assert "refusing to pick arbitrarily" in message

    def test_intent_engine_default_lookup_refuses_too(self):
        provider = self._two_defaults()

        with pytest.raises(AmbiguousDefaultModelError):
            engine_default_model(provider)

    def test_two_defaults_including_an_inactive_one_still_refuse(self):
        provider = _provider()
        LLMModel.objects.create(provider=provider, name="cfg-governed-01", is_default=True)
        LLMModel.objects.create(
            provider=provider,
            name="cfg-governed-02",
            is_default=True,
            status="inactive",
        )

        with pytest.raises(AmbiguousDefaultModelError):
            resolve_default_model(provider)


class TestZeroAndExactlyOneStayHonest:
    def test_zero_defaults_is_an_absent_candidate(self):
        provider = _provider()
        LLMModel.objects.create(provider=provider, name="cfg-governed-01")

        assert resolve_default_model(provider) is None
        assert engine_default_model(provider) is None

    def test_exactly_one_active_default_is_that_model(self):
        provider = _provider()
        only = LLMModel.objects.create(provider=provider, name="cfg-governed-01", is_default=True)

        assert resolve_default_model(provider) == only
        assert engine_default_model(provider) == "cfg-governed-01"

    def test_single_inactive_default_is_not_a_usable_candidate(self):
        provider = _provider()
        LLMModel.objects.create(
            provider=provider,
            name="cfg-governed-01",
            is_default=True,
            status="inactive",
        )

        assert resolve_default_model(provider) is None
        assert engine_default_model(provider) is None
