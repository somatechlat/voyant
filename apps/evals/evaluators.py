"""Built-in evaluator library (the AIP Evals built-in evaluators, first slice).

Each evaluator is a pure function registered into
:mod:`apps.evals.registry` under a stable key:

    exact_match, regex, numeric_range, numeric_tolerance, keyword, levenshtein

plus ``llm_judge`` (registered by :mod:`apps.evals.llm_judge`, imported below).

Scoring contract
----------------
* ``score`` is always in [0.0, 1.0]: binary 0/1 for predicate evaluators
  (exact/regex/range/tolerance), graded for keyword (matched fraction) and
  levenshtein (normalized similarity), graded [0,1] from the judge.
* A target output that simply does not satisfy the check (wrong text, wrong
  number, non-numeric text for a numeric check) is a **verdict** — score 0,
  ``passed=False``, with the reason recorded in ``details``.
* Authoring/config errors (bad params, non-numeric ``expected``, invalid regex)
  **raise** — they are never converted into a score (RULES §14 fail-closed).
"""

from __future__ import annotations

import json
import math
import re
from typing import Any

from apps.evals import llm_judge  # noqa: F401  (registers the llm_judge evaluator)
from apps.evals.errors import EvaluatorParamsError
from apps.evals.registry import EvalCall, EvalOutcome, register_evaluator

# ── Param helpers (all strict: unknown keys and wrong types raise) ─────────


def _check_keys(params: dict[str, Any], allowed: set[str], required: set[str]) -> None:
    unknown = sorted(set(params) - allowed)
    if unknown:
        raise EvaluatorParamsError(f"unknown params {unknown}; allowed: {sorted(allowed)}")
    missing = sorted(k for k in required if k not in params)
    if missing:
        raise EvaluatorParamsError(f"missing required params {missing}")


def _as_bool(params: dict[str, Any], key: str, default: bool) -> bool:
    value = params.get(key, default)
    if not isinstance(value, bool):
        raise EvaluatorParamsError(f"param {key!r} must be a bool, got {value!r}")
    return value


def _as_number(value: Any, what: str) -> float:
    """Parse a finite float from a JSON value. Raises on anything else."""
    if isinstance(value, bool):
        raise EvaluatorParamsError(f"{what} must be a number, got a bool")
    if isinstance(value, (int, float)):
        parsed = float(value)
    elif isinstance(value, str):
        try:
            parsed = float(value.strip())
        except ValueError as exc:
            raise EvaluatorParamsError(f"{what} must be numeric, got {value!r}") from exc
    else:
        raise EvaluatorParamsError(f"{what} must be numeric, got {type(value).__name__}")
    if not math.isfinite(parsed):
        raise EvaluatorParamsError(f"{what} must be finite, got {parsed}")
    return parsed


def _optional_number(params: dict[str, Any], key: str) -> float | None:
    if key not in params or params[key] is None:
        return None
    return _as_number(params[key], key)


def _as_text(value: Any, what: str) -> str:
    """Deterministic text rendering of a JSON value for text comparison."""
    if isinstance(value, str):
        return value
    if value is None:
        return ""
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (int, float)):
        return str(value)
    if isinstance(value, (dict, list)):
        return json.dumps(value, sort_keys=True, ensure_ascii=False)
    raise EvaluatorParamsError(f"{what} of type {type(value).__name__} has no text form")


def _try_numeric(value: Any) -> float | None:
    """Best-effort numeric parse of a target output; ``None`` if not numeric."""
    try:
        return _as_number(value, "output")
    except EvaluatorParamsError:
        return None


# ── exact_match ────────────────────────────────────────────────────────────


def _validate_exact(params: dict[str, Any]) -> dict[str, Any]:
    _check_keys(params, {"case_sensitive", "strip"}, set())
    return {
        "case_sensitive": _as_bool(params, "case_sensitive", True),
        "strip": _as_bool(params, "strip", True),
    }


def _evaluate_exact(call: EvalCall) -> EvalOutcome:
    actual = _as_text(call.output, "output")
    expected = _as_text(call.expected, "expected")
    if call.params["strip"]:
        actual, expected = actual.strip(), expected.strip()
    if not call.params["case_sensitive"]:
        actual, expected = actual.casefold(), expected.casefold()
    passed = actual == expected
    return EvalOutcome(
        1.0 if passed else 0.0,
        passed,
        {"actual": actual, "expected": expected},
    )


register_evaluator(
    "exact_match",
    _evaluate_exact,
    validate_params=_validate_exact,
    description="Output must equal the expected value as text (optional strip/casefold).",
)

# ── regex ──────────────────────────────────────────────────────────────────


def _validate_regex(params: dict[str, Any]) -> dict[str, Any]:
    _check_keys(params, {"pattern", "full_match", "case_sensitive"}, {"pattern"})
    pattern = params["pattern"]
    if not isinstance(pattern, str) or not pattern:
        raise EvaluatorParamsError("param 'pattern' must be a non-empty string")
    try:
        re.compile(pattern)
    except re.error as exc:
        raise EvaluatorParamsError(f"invalid regex {pattern!r}: {exc}") from exc
    return {
        "pattern": pattern,
        "full_match": _as_bool(params, "full_match", False),
        "case_sensitive": _as_bool(params, "case_sensitive", True),
    }


def _evaluate_regex(call: EvalCall) -> EvalOutcome:
    text = _as_text(call.output, "output")
    flags = 0 if call.params["case_sensitive"] else re.IGNORECASE
    matcher = re.fullmatch if call.params["full_match"] else re.search
    match = matcher(call.params["pattern"], text, flags)
    passed = match is not None
    return EvalOutcome(
        1.0 if passed else 0.0,
        passed,
        {"pattern": call.params["pattern"], "matched": match.group(0) if match else None},
    )


register_evaluator(
    "regex",
    _evaluate_regex,
    validate_params=_validate_regex,
    description="Output must match (or fully match) a regular expression.",
)

# ── numeric_range ──────────────────────────────────────────────────────────


def _validate_numeric_range(params: dict[str, Any]) -> dict[str, Any]:
    _check_keys(params, {"minimum", "maximum"}, set())
    minimum = _optional_number(params, "minimum")
    maximum = _optional_number(params, "maximum")
    if minimum is None and maximum is None:
        raise EvaluatorParamsError("numeric_range needs 'minimum' and/or 'maximum'")
    if minimum is not None and maximum is not None and minimum > maximum:
        raise EvaluatorParamsError(f"minimum {minimum} exceeds maximum {maximum}")
    return {"minimum": minimum, "maximum": maximum}


def _evaluate_numeric_range(call: EvalCall) -> EvalOutcome:
    value = _try_numeric(call.output)
    if value is None:
        return EvalOutcome(
            0.0,
            False,
            {"reason": "output_not_numeric", "output": _as_text(call.output, "output")},
        )
    minimum, maximum = call.params["minimum"], call.params["maximum"]
    in_range = (minimum is None or value >= minimum) and (maximum is None or value <= maximum)
    return EvalOutcome(
        1.0 if in_range else 0.0,
        in_range,
        {"value": value, "minimum": minimum, "maximum": maximum},
    )


register_evaluator(
    "numeric_range",
    _evaluate_numeric_range,
    validate_params=_validate_numeric_range,
    description="Parsed numeric output must lie within [minimum, maximum] (inclusive).",
)

# ── numeric_tolerance ──────────────────────────────────────────────────────


def _validate_numeric_tolerance(params: dict[str, Any]) -> dict[str, Any]:
    _check_keys(params, {"tolerance", "mode", "expected"}, {"tolerance"})
    tolerance = _as_number(params["tolerance"], "tolerance")
    if tolerance <= 0:
        raise EvaluatorParamsError(f"tolerance must be > 0, got {tolerance}")
    mode = params.get("mode", "absolute")
    if mode not in ("absolute", "relative"):
        raise EvaluatorParamsError(f"mode must be 'absolute' or 'relative', got {mode!r}")
    return {
        "tolerance": tolerance,
        "mode": mode,
        "expected": _optional_number(params, "expected"),
    }


def _evaluate_numeric_tolerance(call: EvalCall) -> EvalOutcome:
    expected_raw = call.params["expected"]
    if expected_raw is None:
        expected_raw = call.expected
    expected = _try_numeric(expected_raw)
    if expected is None:
        raise EvaluatorParamsError(
            "numeric_tolerance needs a numeric expected value (case 'expected' "
            f"or params 'expected'), got {expected_raw!r}"
        )
    value = _try_numeric(call.output)
    if value is None:
        return EvalOutcome(
            0.0,
            False,
            {"reason": "output_not_numeric", "output": _as_text(call.output, "output")},
        )
    abs_error = abs(value - expected)
    tolerance = call.params["tolerance"]
    if call.params["mode"] == "relative":
        allowed = tolerance * abs(expected) if expected != 0.0 else 0.0
    else:
        allowed = tolerance
    passed = abs_error <= allowed
    return EvalOutcome(
        1.0 if passed else 0.0,
        passed,
        {
            "value": value,
            "expected": expected,
            "abs_error": abs_error,
            "allowed_error": allowed,
            "mode": call.params["mode"],
        },
    )


register_evaluator(
    "numeric_tolerance",
    _evaluate_numeric_tolerance,
    validate_params=_validate_numeric_tolerance,
    description=(
        "Numeric output must be within an absolute or relative tolerance of the "
        "expected number."
    ),
)

# ── keyword ────────────────────────────────────────────────────────────────


def _keyword_list(params: dict[str, Any], key: str) -> list[str]:
    value = params.get(key, [])
    if not isinstance(value, list) or not all(isinstance(k, str) and k for k in value):
        raise EvaluatorParamsError(f"param {key!r} must be a list of non-empty strings")
    return list(value)


def _validate_keyword(params: dict[str, Any]) -> dict[str, Any]:
    _check_keys(params, {"required", "forbidden", "case_sensitive", "word_boundary"}, set())
    required = _keyword_list(params, "required")
    forbidden = _keyword_list(params, "forbidden")
    if not required and not forbidden:
        raise EvaluatorParamsError("keyword needs 'required' and/or 'forbidden' keywords")
    return {
        "required": required,
        "forbidden": forbidden,
        "case_sensitive": _as_bool(params, "case_sensitive", True),
        "word_boundary": _as_bool(params, "word_boundary", True),
    }


def _keyword_present(text: str, keyword: str, *, case_sensitive: bool, word_boundary: bool) -> bool:
    haystack = text if case_sensitive else text.casefold()
    needle = keyword if case_sensitive else keyword.casefold()
    if word_boundary:
        return re.search(r"(?<!\w)" + re.escape(needle) + r"(?!\w)", haystack) is not None
    return needle in haystack


def _evaluate_keyword(call: EvalCall) -> EvalOutcome:
    text = _as_text(call.output, "output")
    opts = {
        "case_sensitive": call.params["case_sensitive"],
        "word_boundary": call.params["word_boundary"],
    }
    found_required = [k for k in call.params["required"] if _keyword_present(text, k, **opts)]
    hit_forbidden = [k for k in call.params["forbidden"] if _keyword_present(text, k, **opts)]
    total = len(call.params["required"]) + len(call.params["forbidden"])
    hits = len(found_required) + len(call.params["forbidden"]) - len(hit_forbidden)
    passed = len(found_required) == len(call.params["required"]) and not hit_forbidden
    return EvalOutcome(
        hits / total,
        passed,
        {
            "required_found": found_required,
            "required_missing": [
                k for k in call.params["required"] if k not in found_required
            ],
            "forbidden_hit": hit_forbidden,
        },
    )


register_evaluator(
    "keyword",
    _evaluate_keyword,
    validate_params=_validate_keyword,
    description=(
        "Graded keyword checker: all 'required' keywords present and no "
        "'forbidden' keyword present to pass; score = matched fraction."
    ),
)

# ── levenshtein ────────────────────────────────────────────────────────────


def levenshtein_distance(a: str, b: str) -> int:
    """Classic Levenshtein edit distance (insert/delete/substitute), O(len(a)*len(b)."""
    if a == b:
        return 0
    if not a:
        return len(b)
    if not b:
        return len(a)
    previous = list(range(len(b) + 1))
    for i, char_a in enumerate(a, start=1):
        current = [i]
        for j, char_b in enumerate(b, start=1):
            current.append(
                min(
                    previous[j] + 1,  # deletion
                    current[j - 1] + 1,  # insertion
                    previous[j - 1] + (char_a != char_b),  # substitution
                )
            )
        previous = current
    return previous[-1]


def _validate_levenshtein(params: dict[str, Any]) -> dict[str, Any]:
    _check_keys(params, {"max_distance", "min_similarity"}, set())
    max_distance = params.get("max_distance")
    min_similarity = params.get("min_similarity")
    if max_distance is None and min_similarity is None:
        raise EvaluatorParamsError("levenshtein needs 'max_distance' and/or 'min_similarity'")
    if max_distance is not None:
        if isinstance(max_distance, bool) or not isinstance(max_distance, int) or max_distance < 0:
            raise EvaluatorParamsError(f"max_distance must be an int >= 0, got {max_distance!r}")
    if min_similarity is not None:
        min_similarity = _as_number(min_similarity, "min_similarity")
        if not 0.0 <= min_similarity <= 1.0:
            raise EvaluatorParamsError(f"min_similarity must be within [0, 1], got {min_similarity}")
    return {"max_distance": max_distance, "min_similarity": min_similarity}


def _evaluate_levenshtein(call: EvalCall) -> EvalOutcome:
    actual = _as_text(call.output, "output")
    expected = _as_text(call.expected, "expected")
    distance = levenshtein_distance(actual, expected)
    longest = max(len(actual), len(expected))
    similarity = 1.0 - distance / longest if longest else 1.0
    max_distance = call.params["max_distance"]
    min_similarity = call.params["min_similarity"]
    checks = [
        max_distance is None or distance <= max_distance,
        min_similarity is None or similarity >= min_similarity,
    ]
    passed = all(checks)
    return EvalOutcome(
        similarity,
        passed,
        {
            "distance": distance,
            "similarity": similarity,
            "max_distance": max_distance,
            "min_similarity": min_similarity,
        },
    )


register_evaluator(
    "levenshtein",
    _evaluate_levenshtein,
    validate_params=_validate_levenshtein,
    description=(
        "Graded edit-distance check: score = 1 - distance/max(len) against the "
        "expected text; passes on max_distance and/or min_similarity."
    ),
)
