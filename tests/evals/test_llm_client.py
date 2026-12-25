"""Judge model resolution tests (D-02 · governed-config-or-explicit-or-refuse).

The eval judge genuinely needs a working model. It resolves from the GOVERNED
config (screen 18 · ``apps/llm_providers``) or from the explicit ``judge_model``
carried on the run config; if neither resolves, the call refuses honestly and
the eval run fails with the reason — never a brand fallback, never a fabricated
score.
"""

from __future__ import annotations

import pytest
from django.test import override_settings

from apps.evals.errors import EvalExecutionError, LLMChatError
from apps.evals.llm_client import resolve_chat_model_config
from apps.evals.models import EvalMetric, EvalSuite, EvalTestCase, Evaluator
from apps.evals.runner import SuiteRunner

pytestmark = pytest.mark.django_db

GOVERNED = {
    "LLM_PROVIDER": "prov-governed",
    "LLM_MODEL": "cfg-governed-01",
    "LLM_API_KEY": "key-under-test",
    "LLM_API_URL": "https://llm.invalid/v1",
}


def make_judge_suite(name):
    suite = EvalSuite.objects.create(tenant_id="t-judge", name=name)
    EvalTestCase.objects.create(
        tenant_id="t-judge", suite=suite, name="c1", input="alpha", expected="alpha"
    )
    Evaluator.objects.create(
        tenant_id="t-judge",
        suite=suite,
        key="llm_judge",
        label="judge",
        params={"rubric": "answers match"},
    )
    return suite


class TestJudgeModelResolution:
    @override_settings(**GOVERNED)
    def test_governed_config_is_the_default_model(self):
        config = resolve_chat_model_config()
        assert config.model == "cfg-governed-01"
        assert config.provider_slug == "prov-governed"

    @override_settings(**GOVERNED)
    def test_resolves_provider_infra_with_an_empty_registry(self):
        """The judge resolution works against the honest initial state — an
        EMPTY registry (D-02 · never-seed-a-default): no ``LLMProvider`` row
        exists, so provider infrastructure (API base / timeout) falls back to
        the governed settings config and the call still resolves."""
        from apps.llm_providers.models import LLMProvider

        assert not LLMProvider.objects.exists()
        config = resolve_chat_model_config()
        assert config.model == "cfg-governed-01"
        assert config.api_url == "https://llm.invalid/v1"

    @override_settings(**GOVERNED)
    def test_explicit_judge_model_wins_over_the_governed_default(self):
        config = resolve_chat_model_config(model_override="cfg-judge-01")
        assert config.model == "cfg-judge-01"

    @override_settings(**{**GOVERNED, "LLM_MODEL": ""})
    def test_refuses_when_neither_source_resolves_a_model(self):
        with pytest.raises(LLMChatError) as exc:
            resolve_chat_model_config()
        assert "No judge model resolves" in str(exc.value)

    @override_settings(**{**GOVERNED, "LLM_MODEL": ""})
    def test_explicit_judge_model_still_resolves_when_governed_default_is_empty(self):
        config = resolve_chat_model_config(model_override="cfg-judge-01")
        assert config.model == "cfg-judge-01"

    @override_settings(**{**GOVERNED, "LLM_MODEL": ""})
    def test_blank_override_never_falls_back_to_a_brand(self):
        with pytest.raises(LLMChatError):
            resolve_chat_model_config(model_override="   ")


class TestJudgeModelFlowsThroughTheRun:
    @override_settings(**GOVERNED)
    def test_run_config_judge_model_reaches_the_judge_call(self, monkeypatch):
        seen: list[str | None] = []

        def capture(*, model_override=None):
            seen.append(model_override)
            from tests.evals.support import ScriptedJudgeClient, verdict

            return ScriptedJudgeClient(verdict(1.0, True, "ok"))

        monkeypatch.setattr("apps.evals.llm_judge.get_default_llm_client", capture)
        suite = make_judge_suite("judge-model-flow")

        run = SuiteRunner(lambda case_input: case_input).run(
            suite,
            target_label="t",
            tenant_id="t-judge",
            realm="realm-a",
            config={"judge_model": "cfg-judge-01"},
        )

        assert run.status == "completed"
        assert seen == ["cfg-judge-01"]

    @override_settings(**GOVERNED)
    def test_run_without_judge_model_resolves_from_the_governed_config(self, monkeypatch):
        seen: list[str | None] = []

        def capture(*, model_override=None):
            seen.append(model_override)
            from tests.evals.support import ScriptedJudgeClient, verdict

            return ScriptedJudgeClient(verdict(1.0, True, "ok"))

        monkeypatch.setattr("apps.evals.llm_judge.get_default_llm_client", capture)
        suite = make_judge_suite("judge-model-governed")

        run = SuiteRunner(lambda case_input: case_input).run(
            suite, target_label="t", tenant_id="t-judge", realm="realm-a"
        )

        assert run.status == "completed"
        assert seen == [None]

    @override_settings(**{**GOVERNED, "LLM_MODEL": ""})
    def test_run_refuses_honestly_when_no_model_resolves(self):
        """Neither source resolves → the run FAILS with the reason, scoreless."""
        suite = make_judge_suite("judge-model-refusal")

        with pytest.raises(EvalExecutionError) as exc:
            SuiteRunner(lambda case_input: case_input).run(
                suite, target_label="t", tenant_id="t-judge", realm="realm-a"
            )
        assert "No judge model resolves" in str(exc.value)

        (run,) = list(suite.runs.all())
        assert run.status == "failed"
        assert "No judge model resolves" in run.error
        assert not EvalMetric.objects.filter(run=run).exists()  # never a fabricated score
