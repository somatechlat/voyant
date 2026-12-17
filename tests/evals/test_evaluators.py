"""Unit tests for the built-in evaluator library — pass AND fail for each.

Pure functions, no DB, no network. Every score is asserted against the real
scoring math documented in apps/evals/evaluators.py.
"""

from __future__ import annotations

import math

import pytest

from apps.evals.errors import EvaluatorParamsError
from apps.evals.evaluators import levenshtein_distance
from apps.evals.registry import evaluator_keys
from tests.evals.support import run_eval

# ── Registry contents ──────────────────────────────────────────────────────


class TestBuiltinRegistry:
    def test_all_builtins_registered(self):
        keys = evaluator_keys()
        for key in (
            "exact_match",
            "regex",
            "numeric_range",
            "numeric_tolerance",
            "keyword",
            "levenshtein",
            "llm_judge",
        ):
            assert key in keys

    def test_unknown_key_raises(self):
        from apps.evals.errors import UnknownEvaluatorError

        with pytest.raises(UnknownEvaluatorError):
            run_eval("no_such_evaluator", "x")


# ── exact_match ────────────────────────────────────────────────────────────


class TestExactMatch:
    def test_pass(self):
        outcome = run_eval("exact_match", "Hello world", expected="Hello world")
        assert outcome.score == 1.0 and outcome.passed is True

    def test_fail(self):
        outcome = run_eval("exact_match", "Hello", expected="hello")
        assert outcome.score == 0.0 and outcome.passed is False

    def test_strip_normalizes_whitespace(self):
        outcome = run_eval("exact_match", "  padded  ", expected="padded")
        assert outcome.passed is True

    def test_case_insensitive(self):
        outcome = run_eval(
            "exact_match", "HeLLo", expected="hello", params={"case_sensitive": False}
        )
        assert outcome.passed is True

    def test_case_sensitive_default(self):
        outcome = run_eval("exact_match", "HeLLo", expected="hello")
        assert outcome.passed is False

    def test_numeric_expected_as_text(self):
        outcome = run_eval("exact_match", 42, expected=42)
        assert outcome.passed is True

    def test_unknown_param_raises(self):
        with pytest.raises(EvaluatorParamsError):
            run_eval("exact_match", "x", expected="x", params={"strip": "yes"})


# ── regex ──────────────────────────────────────────────────────────────────


class TestRegex:
    def test_pass(self):
        outcome = run_eval(
            "regex", "order #1234 shipped", expected=None, params={"pattern": r"#\d+"}
        )
        assert outcome.score == 1.0 and outcome.passed is True
        assert outcome.details["matched"] == "#1234"

    def test_fail(self):
        outcome = run_eval("regex", "no digits here", expected=None, params={"pattern": r"\d+"})
        assert outcome.score == 0.0 and outcome.passed is False

    def test_full_match(self):
        params = {"pattern": r"\d+", "full_match": True}
        assert run_eval("regex", "12345", params=params).passed is True
        assert run_eval("regex", "12345x", params=params).passed is False

    def test_case_insensitive(self):
        params = {"pattern": r"^yes,", "case_sensitive": False}
        assert run_eval("regex", "YES, please", params=params).passed is True

    def test_invalid_pattern_raises(self):
        with pytest.raises(EvaluatorParamsError):
            run_eval("regex", "x", params={"pattern": "("})

    def test_missing_pattern_raises(self):
        with pytest.raises(EvaluatorParamsError):
            run_eval("regex", "x", params={})


# ── numeric_range ──────────────────────────────────────────────────────────


class TestNumericRange:
    def test_pass_inside(self):
        outcome = run_eval("numeric_range", 5, params={"minimum": 0, "maximum": 10})
        assert outcome.score == 1.0 and outcome.passed is True

    def test_bounds_inclusive(self):
        params = {"minimum": 0, "maximum": 10}
        assert run_eval("numeric_range", 0, params=params).passed is True
        assert run_eval("numeric_range", 10, params=params).passed is True

    def test_fail_outside(self):
        outcome = run_eval("numeric_range", 11, params={"minimum": 0, "maximum": 10})
        assert outcome.score == 0.0 and outcome.passed is False

    def test_numeric_string_parsed(self):
        assert run_eval("numeric_range", " 3.5 ", params={"minimum": 3}).passed is True

    def test_minimum_only(self):
        assert run_eval("numeric_range", 1e9, params={"minimum": 5}).passed is True
        assert run_eval("numeric_range", 4, params={"minimum": 5}).passed is False

    def test_non_numeric_output_is_a_verdict(self):
        outcome = run_eval("numeric_range", "not a number", params={"minimum": 0})
        assert outcome.score == 0.0 and outcome.passed is False
        assert outcome.details["reason"] == "output_not_numeric"

    def test_bool_output_is_not_numeric(self):
        outcome = run_eval("numeric_range", True, params={"minimum": 0})
        assert outcome.details["reason"] == "output_not_numeric"

    def test_no_bounds_raises(self):
        with pytest.raises(EvaluatorParamsError):
            run_eval("numeric_range", 1, params={})

    def test_inverted_bounds_raise(self):
        with pytest.raises(EvaluatorParamsError):
            run_eval("numeric_range", 1, params={"minimum": 10, "maximum": 0})


# ── numeric_tolerance ──────────────────────────────────────────────────────


class TestNumericTolerance:
    def test_pass_absolute(self):
        outcome = run_eval(
            "numeric_tolerance", 3.14, expected=3.0, params={"tolerance": 0.2}
        )
        assert outcome.score == 1.0 and outcome.passed is True
        assert outcome.details["abs_error"] == pytest.approx(0.14)
        assert outcome.details["allowed_error"] == pytest.approx(0.2)

    def test_fail_absolute(self):
        outcome = run_eval(
            "numeric_tolerance", 3.5, expected=3.0, params={"tolerance": 0.2}
        )
        assert outcome.score == 0.0 and outcome.passed is False

    def test_params_expected_overrides_case_expected(self):
        outcome = run_eval(
            "numeric_tolerance", 10.0, expected=999.0, params={"tolerance": 0.5, "expected": 10.2}
        )
        assert outcome.passed is True

    def test_relative_mode(self):
        params = {"tolerance": 0.05, "mode": "relative"}
        assert run_eval("numeric_tolerance", 104.0, expected=100.0, params=params).passed is True
        assert run_eval("numeric_tolerance", 110.0, expected=100.0, params=params).passed is False

    def test_relative_mode_zero_expected_requires_exact(self):
        params = {"tolerance": 0.5, "mode": "relative"}
        assert run_eval("numeric_tolerance", 0.0, expected=0.0, params=params).passed is True
        outcome = run_eval("numeric_tolerance", 0.1, expected=0.0, params=params)
        assert outcome.passed is False
        assert outcome.details["allowed_error"] == 0.0

    def test_non_numeric_output_is_a_verdict(self):
        outcome = run_eval("numeric_tolerance", "oops", expected=1.0, params={"tolerance": 0.1})
        assert outcome.details["reason"] == "output_not_numeric"

    def test_non_numeric_expected_raises(self):
        with pytest.raises(EvaluatorParamsError):
            run_eval("numeric_tolerance", 1.0, expected="abc", params={"tolerance": 0.1})

    def test_non_positive_tolerance_raises(self):
        with pytest.raises(EvaluatorParamsError):
            run_eval("numeric_tolerance", 1.0, expected=1.0, params={"tolerance": 0})

    def test_bad_mode_raises(self):
        with pytest.raises(EvaluatorParamsError):
            run_eval(
                "numeric_tolerance", 1.0, expected=1.0, params={"tolerance": 1, "mode": "loose"}
            )


# ── keyword ────────────────────────────────────────────────────────────────


class TestKeyword:
    def test_all_required_present_passes(self):
        outcome = run_eval(
            "keyword",
            "The invoice is overdue and unpaid.",
            params={"required": ["invoice", "overdue"]},
        )
        assert outcome.score == 1.0 and outcome.passed is True

    def test_partial_match_is_graded(self):
        outcome = run_eval(
            "keyword",
            "The invoice is fine.",
            params={"required": ["invoice", "overdue"]},
        )
        assert outcome.score == 0.5 and outcome.passed is False
        assert outcome.details["required_missing"] == ["overdue"]

    def test_forbidden_keyword_fails(self):
        outcome = run_eval(
            "keyword",
            "I cannot help with that.",
            params={"required": ["help"], "forbidden": ["cannot"]},
        )
        assert outcome.passed is False
        assert outcome.details["forbidden_hit"] == ["cannot"]
        assert outcome.score == pytest.approx(0.5)  # 1 hit of 2 checks

    def test_forbidden_absent_full_score(self):
        outcome = run_eval(
            "keyword",
            "happy to help",
            params={"required": ["help"], "forbidden": ["cannot"]},
        )
        assert outcome.score == 1.0 and outcome.passed is True

    def test_word_boundary_default(self):
        outcome = run_eval("keyword", "a scary tale", params={"required": ["car"]})
        assert outcome.passed is False

    def test_substring_mode(self):
        outcome = run_eval(
            "keyword",
            "a scary tale",
            params={"required": ["car"], "word_boundary": False},
        )
        assert outcome.passed is True

    def test_case_insensitive(self):
        outcome = run_eval(
            "keyword",
            "URGENT: please read",
            params={"required": ["urgent"], "case_sensitive": False},
        )
        assert outcome.passed is True

    def test_empty_keyword_lists_raise(self):
        with pytest.raises(EvaluatorParamsError):
            run_eval("keyword", "text", params={"required": [], "forbidden": []})

    def test_non_string_keyword_raises(self):
        with pytest.raises(EvaluatorParamsError):
            run_eval("keyword", "text", params={"required": [1]})


# ── levenshtein ────────────────────────────────────────────────────────────


class TestLevenshtein:
    def test_distance_math(self):
        assert levenshtein_distance("kitten", "sitting") == 3
        assert levenshtein_distance("", "abc") == 3
        assert levenshtein_distance("abc", "") == 3
        assert levenshtein_distance("same", "same") == 0

    def test_pass_max_distance(self):
        outcome = run_eval(
            "levenshtein", "hallo", expected="hello", params={"max_distance": 1}
        )
        assert outcome.passed is True
        assert outcome.details["distance"] == 1
        assert outcome.score == pytest.approx(1 - 1 / 5)

    def test_fail_max_distance(self):
        outcome = run_eval(
            "levenshtein", "hallo", expected="hello", params={"max_distance": 0}
        )
        assert outcome.passed is False
        assert outcome.score == pytest.approx(0.8)

    def test_pass_min_similarity(self):
        outcome = run_eval(
            "levenshtein", "abcd", expected="abce", params={"min_similarity": 0.7}
        )
        assert outcome.passed is True
        assert outcome.score == pytest.approx(0.75)

    def test_fail_min_similarity(self):
        outcome = run_eval(
            "levenshtein", "abcd", expected="abce", params={"min_similarity": 0.9}
        )
        assert outcome.passed is False

    def test_both_thresholds_must_hold(self):
        outcome = run_eval(
            "levenshtein",
            "abcXYZ",
            expected="abc",
            params={"max_distance": 10, "min_similarity": 0.9},
        )
        assert outcome.details["distance"] == 3
        assert outcome.passed is False  # similarity 0.5 < 0.9 despite distance <= 10

    def test_identical_full_score(self):
        outcome = run_eval("levenshtein", "same", expected="same", params={"max_distance": 0})
        assert outcome.score == 1.0 and outcome.passed is True

    def test_empty_strings(self):
        outcome = run_eval("levenshtein", "", expected="", params={"min_similarity": 1.0})
        assert outcome.score == 1.0 and outcome.passed is True

    def test_no_threshold_raises(self):
        with pytest.raises(EvaluatorParamsError):
            run_eval("levenshtein", "a", expected="b", params={})

    def test_negative_max_distance_raises(self):
        with pytest.raises(EvaluatorParamsError):
            run_eval("levenshtein", "a", expected="b", params={"max_distance": -1})

    def test_similarity_is_never_negative(self):
        outcome = run_eval("levenshtein", "a", expected="abcdefghij", params={"max_distance": 100})
        assert 0.0 <= outcome.score <= 1.0
        assert outcome.score == pytest.approx(1 - 9 / 10)


def test_scores_are_finite_and_in_unit_interval():
    for key, output, expected, params in [
        ("exact_match", "a", "a", {}),
        ("regex", "a", None, {"pattern": "a"}),
        ("numeric_range", 1, None, {"minimum": 0}),
        ("numeric_tolerance", 1, 1, {"tolerance": 1}),
        ("keyword", "a b", None, {"required": ["a"]}),
        ("levenshtein", "a", "b", {"max_distance": 5}),
    ]:
        outcome = run_eval(key, output, expected=expected, params=params)
        assert math.isfinite(outcome.score)
        assert 0.0 <= outcome.score <= 1.0
