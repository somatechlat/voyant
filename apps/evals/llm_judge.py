"""LLM-as-a-judge evaluator (AIP Evals built-in, model-backed).

The judge asks a chat model to grade one test case against a rubric and expects
a strict JSON verdict::

    {"score": <float 0..1>, "pass": <bool>, "reasoning": <str>}

Fail-closed (RULES §14): an unparseable verdict, an out-of-range score, or a
non-boolean ``pass`` raises :class:`LLMJudgeError` — a judge that cannot be
trusted never contributes a fabricated score. The chat call itself goes through
:mod:`apps.evals.llm_client`, which is mockable via ``EvalRuntime.judge_client``
(the path exercised by unit tests; no network in tests).
"""

from __future__ import annotations

import json
from typing import Any

from apps.evals.errors import EvaluatorParamsError, LLMJudgeError
from apps.evals.llm_client import get_default_llm_client
from apps.evals.registry import EvalCall, EvalOutcome, register_evaluator

JUDGE_SYSTEM_PROMPT = (
    "You are a strict evaluation judge for an AI system. Grade the SYSTEM "
    "OUTPUT against the EXPECTED answer and the RUBRIC. Respond with ONLY a "
    "JSON object of the form "
    '{"score": <float between 0.0 and 1.0>, "pass": <true|false>, '
    '"reasoning": "<one short paragraph>"}. '
    '"score" is a graded judgement in [0, 1] (1.0 = perfect). '
    '"pass" is true only when the output fully satisfies the rubric. '
    "No prose outside the JSON object."
)


def _validate_judge_params(params: dict[str, Any]) -> dict[str, Any]:
    allowed = {"rubric", "pass_threshold"}
    unknown = sorted(set(params) - allowed)
    if unknown:
        raise EvaluatorParamsError(f"unknown params {unknown}; allowed: {sorted(allowed)}")
    rubric = params.get("rubric")
    if not isinstance(rubric, str) or not rubric.strip():
        raise EvaluatorParamsError("llm_judge needs a non-empty 'rubric' string")
    threshold = params.get("pass_threshold", 0.5)
    if isinstance(threshold, bool) or not isinstance(threshold, (int, float)):
        raise EvaluatorParamsError(f"pass_threshold must be a number, got {threshold!r}")
    threshold = float(threshold)
    if not 0.0 <= threshold <= 1.0:
        raise EvaluatorParamsError(f"pass_threshold must be within [0, 1], got {threshold}")
    return {"rubric": rubric.strip(), "pass_threshold": threshold}


def _render(value: Any) -> str:
    """Deterministic text rendering of a JSON value for the judge prompt."""
    if isinstance(value, str):
        return value
    return json.dumps(value, sort_keys=True, ensure_ascii=False, default=str)


def parse_verdict(content: str) -> dict[str, Any]:
    """Parse and strictly validate a judge verdict JSON object.

    Raises :class:`LLMJudgeError` on anything that is not a well-formed verdict.
    """
    try:
        verdict = json.loads(content)
    except json.JSONDecodeError as exc:
        raise LLMJudgeError(f"judge verdict is not valid JSON: {content!r}") from exc
    if not isinstance(verdict, dict):
        raise LLMJudgeError(f"judge verdict must be a JSON object, got {verdict!r}")

    score = verdict.get("score")
    if isinstance(score, bool) or not isinstance(score, (int, float)):
        raise LLMJudgeError(f"judge verdict 'score' must be a number, got {score!r}")
    score = float(score)
    if not 0.0 <= score <= 1.0 or score != score:
        raise LLMJudgeError(f"judge verdict 'score' must be within [0, 1], got {score}")

    passed = verdict.get("pass")
    if not isinstance(passed, bool):
        raise LLMJudgeError(f"judge verdict 'pass' must be a bool, got {passed!r}")

    reasoning = verdict.get("reasoning", "")
    if not isinstance(reasoning, str):
        raise LLMJudgeError(f"judge verdict 'reasoning' must be a string, got {reasoning!r}")

    return {"score": score, "pass": passed, "reasoning": reasoning}


def _evaluate_judge(call: EvalCall) -> EvalOutcome:
    client = call.runtime.judge_client
    if client is None:
        client = get_default_llm_client(model_override=call.runtime.judge_model or None)
    user_prompt = (
        f"CASE INPUT:\n{_render(call.case_input)}\n\n"
        f"EXPECTED:\n{_render(call.expected)}\n\n"
        f"SYSTEM OUTPUT:\n{_render(call.output)}\n\n"
        f"RUBRIC:\n{call.params['rubric']}\n"
    )
    content = client.complete(
        system=JUDGE_SYSTEM_PROMPT,
        user=user_prompt,
        temperature=0.0,
        max_tokens=1024,
        json_mode=True,
    )
    verdict = parse_verdict(content)
    threshold = call.params["pass_threshold"]
    passed = verdict["score"] >= threshold
    return EvalOutcome(
        verdict["score"],
        passed,
        {
            "pass_threshold": threshold,
            "judge_passed": verdict["pass"],
            "reasoning": verdict["reasoning"],
        },
    )


register_evaluator(
    "llm_judge",
    _evaluate_judge,
    validate_params=_validate_judge_params,
    description=(
        "LLM-as-a-judge: a chat model grades the output against a rubric and "
        "returns a strict JSON verdict; score is graded [0, 1]."
    ),
)
