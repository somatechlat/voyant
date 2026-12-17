"""Unit tests for the evaluator registry (pluggability) and EvalOutcome guards."""

from __future__ import annotations

import uuid

import pytest

from apps.evals.errors import InvalidEvaluatorOutcomeError, UnknownEvaluatorError
from apps.evals.registry import (
    EvalOutcome,
    get_evaluator,
    list_evaluators,
    register_evaluator,
)
from tests.evals.support import run_eval


def _unique_key(prefix: str = "test_custom") -> str:
    return f"{prefix}_{uuid.uuid4().hex[:10]}"


class TestEvalOutcome:
    def test_valid_outcome(self):
        outcome = EvalOutcome(0.5, True, {"a": 1})
        assert outcome.score == 0.5 and outcome.passed is True and outcome.details == {"a": 1}

    @pytest.mark.parametrize("score", [-0.1, 1.1, float("nan"), float("inf")])
    def test_invalid_scores_raise(self, score):
        with pytest.raises(InvalidEvaluatorOutcomeError):
            EvalOutcome(score, True)

    def test_bool_score_raises(self):
        with pytest.raises(InvalidEvaluatorOutcomeError):
            EvalOutcome(True, True)

    def test_non_bool_passed_raises(self):
        with pytest.raises(InvalidEvaluatorOutcomeError):
            EvalOutcome(1.0, "yes")

    def test_non_dict_details_raises(self):
        with pytest.raises(InvalidEvaluatorOutcomeError):
            EvalOutcome(1.0, True, ["not", "a", "dict"])

    def test_int_scores_normalize(self):
        assert EvalOutcome(0, False).score == 0.0
        assert EvalOutcome(1, True).score == 1.0


class TestRegistry:
    def test_register_and_run_custom_evaluator(self):
        key = _unique_key()

        def always_half(call):
            return EvalOutcome(0.5, False, {"note": "custom"})

        register_evaluator(
            key, always_half, validate_params=lambda p: dict(p), description="custom"
        )
        outcome = run_eval(key, "any output")
        assert outcome.score == 0.5 and outcome.details["note"] == "custom"
        assert get_evaluator(key).description == "custom"

    def test_custom_evaluator_receives_case_fields(self):
        key = _unique_key()
        seen = {}

        def capture(call):
            seen["output"] = call.output
            seen["expected"] = call.expected
            seen["case_input"] = call.case_input
            seen["params"] = call.params
            return EvalOutcome(1.0, True)

        register_evaluator(key, capture, validate_params=lambda p: {"echo": p.get("echo")})
        run_eval(key, "OUT", expected="EXP", params={"echo": "E"}, case_input="IN")
        assert seen == {
            "output": "OUT",
            "expected": "EXP",
            "case_input": "IN",
            "params": {"echo": "E"},
        }

    def test_duplicate_registration_raises(self):
        key = _unique_key()
        register_evaluator(key, lambda call: EvalOutcome(1.0, True), validate_params=dict)
        with pytest.raises(ValueError):
            register_evaluator(key, lambda call: EvalOutcome(1.0, True), validate_params=dict)

    def test_empty_key_raises(self):
        with pytest.raises(ValueError):
            register_evaluator("", lambda call: EvalOutcome(1.0, True), validate_params=dict)

    def test_unknown_key_raises(self):
        with pytest.raises(UnknownEvaluatorError):
            get_evaluator(_unique_key("missing"))

    def test_builtins_are_listed(self):
        keys = [spec.key for spec in list_evaluators()]
        assert "exact_match" in keys and "llm_judge" in keys
        assert keys == sorted(keys)

    def test_params_validator_runs_before_fn(self):
        key = _unique_key()
        calls = []

        def validator(params):
            calls.append("validate")
            raise ValueError("bad params")

        register_evaluator(key, lambda call: EvalOutcome(1.0, True), validate_params=validator)
        with pytest.raises(ValueError):
            run_eval(key, "x")
        assert calls == ["validate"]
