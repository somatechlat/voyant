"""Unit tests for the LLM-judge evaluator path with a mocked provider.

No network anywhere: the judge is exercised through ``EvalRuntime.judge_client``
(the mock provider). Malformed or out-of-contract verdicts must raise — a
judge that cannot be trusted never contributes a score.
"""

from __future__ import annotations

import pytest

from apps.evals.errors import EvaluatorParamsError, LLMJudgeError
from apps.evals.llm_judge import parse_verdict
from apps.evals.registry import EvalRuntime, get_evaluator
from tests.evals.support import ScriptedJudgeClient, make_call, run_eval, verdict

_UNSET = object()


def judge_call(output, expected=None, params=None, client=_UNSET):
    """Build an EvalCall carrying a judge client in its runtime.

    Omit ``client`` for a scripted 0.9/True judge; pass ``client=None``
    explicitly to exercise the default-provider path.
    """
    if client is _UNSET:
        client = ScriptedJudgeClient(verdict(0.9, True))
    spec = get_evaluator("llm_judge")
    normalized = spec.validate_params(params or {"rubric": "must be polite"})
    runtime = EvalRuntime(judge_client=client)
    return spec.fn(make_call(output, expected=expected, params=normalized, runtime=runtime))


class TestJudgeVerdictParsing:
    def test_valid_verdict(self):
        parsed = parse_verdict(verdict(0.75, False, "wrong tone"))
        assert parsed == {"score": 0.75, "pass": False, "reasoning": "wrong tone"}

    def test_not_json_raises(self):
        with pytest.raises(LLMJudgeError):
            parse_verdict("The answer is good, score 0.9")

    def test_fenced_json_raises(self):
        with pytest.raises(LLMJudgeError):
            parse_verdict('```json\n{"score": 1, "pass": true, "reasoning": ""}\n```')

    def test_non_object_raises(self):
        with pytest.raises(LLMJudgeError):
            parse_verdict("[1, 2, 3]")

    @pytest.mark.parametrize("content", ['{"pass": true}', '{"score": "0.9", "pass": true}'])
    def test_missing_or_non_numeric_score_raises(self, content):
        with pytest.raises(LLMJudgeError):
            parse_verdict(content)

    @pytest.mark.parametrize("score", [-0.1, 1.5, float("nan")])
    def test_out_of_range_score_raises(self, score):
        with pytest.raises(LLMJudgeError):
            parse_verdict(f'{{"score": {score}, "pass": true, "reasoning": ""}}')

    def test_bool_score_raises(self):
        with pytest.raises(LLMJudgeError):
            parse_verdict('{"score": true, "pass": true, "reasoning": ""}')

    def test_non_bool_pass_raises(self):
        with pytest.raises(LLMJudgeError):
            parse_verdict('{"score": 0.9, "pass": "yes", "reasoning": ""}')

    def test_non_string_reasoning_raises(self):
        with pytest.raises(LLMJudgeError):
            parse_verdict('{"score": 0.9, "pass": true, "reasoning": 42}')


class TestJudgeEvaluation:
    def test_passing_verdict_scores(self):
        outcome = judge_call("polite answer", expected="polite answer")
        assert outcome.score == 0.9 and outcome.passed is True
        assert outcome.details["judge_passed"] is True
        assert outcome.details["pass_threshold"] == 0.5
        assert outcome.details["reasoning"] == "test verdict"

    def test_failing_verdict_scores(self):
        client = ScriptedJudgeClient(verdict(0.2, False, "rude"))
        outcome = judge_call("rude answer", client=client)
        assert outcome.score == 0.2 and outcome.passed is False
        assert outcome.details["judge_passed"] is False

    def test_threshold_is_deterministic_over_judge_pass_flag(self):
        # The judge says pass=true but its score is below the configured
        # threshold: the deterministic threshold wins, and the judge's own flag
        # is preserved in details for auditability.
        client = ScriptedJudgeClient(verdict(0.6, True, "borderline"))
        outcome = judge_call(
            "ok answer", params={"rubric": "r", "pass_threshold": 0.8}, client=client
        )
        assert outcome.score == 0.6
        assert outcome.passed is False
        assert outcome.details["judge_passed"] is True

    def test_threshold_zero_passes_any_score(self):
        client = ScriptedJudgeClient(verdict(0.1, False))
        outcome = judge_call("weak", params={"rubric": "r", "pass_threshold": 0.0}, client=client)
        assert outcome.passed is True

    def test_prompt_contains_case_and_rubric(self):
        client = ScriptedJudgeClient(verdict(1.0, True))
        judge_call(
            "the output", expected="the expected", params={"rubric": "be exact"}, client=client
        )
        call = client.calls[0]
        assert call["json_mode"] is True
        assert call["temperature"] == 0.0
        assert "be exact" in call["user"]
        assert "the output" in call["user"]
        assert "the expected" in call["user"]
        assert "JSON" in call["system"]

    def test_malformed_verdict_raises(self):
        client = ScriptedJudgeClient("not json at all")
        with pytest.raises(LLMJudgeError):
            judge_call("x", client=client)

    def test_default_client_used_when_none_injected(self, monkeypatch):
        client = ScriptedJudgeClient(verdict(0.7, True, "via default client"))
        monkeypatch.setattr("apps.evals.llm_judge.get_default_llm_client", lambda **_: client)
        outcome = judge_call("x", expected="y", client=None)
        assert outcome.score == 0.7
        assert len(client.calls) == 1

    def test_non_string_output_rendered_for_judge(self):
        client = ScriptedJudgeClient(verdict(1.0, True))
        judge_call({"answer": 42}, expected={"answer": 42}, client=client)
        assert '{"answer": 42}' in client.calls[0]["user"]


class TestJudgeParamValidation:
    @pytest.mark.parametrize(
        "params",
        [
            {},
            {"rubric": ""},
            {"rubric": "   "},
            {"rubric": 42},
            {"rubric": "ok", "pass_threshold": -0.1},
            {"rubric": "ok", "pass_threshold": 1.1},
            {"rubric": "ok", "pass_threshold": "0.5"},
            {"rubric": "ok", "temperature": 0.2},
        ],
    )
    def test_invalid_params_raise(self, params):
        with pytest.raises(EvaluatorParamsError):
            run_eval("llm_judge", "x", params=params)

    def test_valid_params_normalize(self):
        spec = get_evaluator("llm_judge")
        assert spec.validate_params({"rubric": "  r  "}) == {
            "rubric": "r",
            "pass_threshold": 0.5,
        }
