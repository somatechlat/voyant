"""Shared test support objects for the CRUCIBLE (10) eval engine suites.

Imported as ``evals.support`` (tests/evals is a package; pytest's prepend
import mode puts ``tests/`` on ``sys.path``).
"""

from __future__ import annotations

import json

from apps.evals.registry import EvalCall, EvalRuntime


class ScriptedJudgeClient:
    """Mock chat client: records calls, returns scripted verdict content.

    This is the sanctioned mock of the LLM provider for the judge path — no
    network, deterministic content per call.
    """

    def __init__(self, *contents: str) -> None:
        self._contents = list(contents)
        self.calls: list[dict] = []

    def complete(
        self,
        *,
        system: str,
        user: str,
        temperature: float = 0.0,
        max_tokens: int = 1024,
        json_mode: bool = False,
    ) -> str:
        self.calls.append(
            {
                "system": system,
                "user": user,
                "temperature": temperature,
                "max_tokens": max_tokens,
                "json_mode": json_mode,
            }
        )
        if not self._contents:
            raise AssertionError("ScriptedJudgeClient exhausted: no scripted content left")
        return self._contents.pop(0)


def verdict(score: float, passed: bool, reasoning: str = "test verdict") -> str:
    """Render a strict judge-verdict JSON payload."""
    return json.dumps({"score": score, "pass": passed, "reasoning": reasoning})


def make_call(
    output,
    expected=None,
    case_input=None,
    params: dict | None = None,
    runtime: EvalRuntime | None = None,
) -> EvalCall:
    """Build an EvalCall for direct evaluator unit tests."""
    kwargs = {
        "output": output,
        "expected": expected,
        "case_input": case_input if case_input is not None else "case input",
        "params": params or {},
    }
    if runtime is not None:
        kwargs["runtime"] = runtime
    return EvalCall(**kwargs)


def run_eval(key: str, output, expected=None, params: dict | None = None, case_input=None):
    """Validate params and execute a registered evaluator on one call."""
    from apps.evals.registry import get_evaluator

    spec = get_evaluator(key)
    normalized = spec.validate_params(params or {})
    return spec.fn(make_call(output, expected=expected, case_input=case_input, params=normalized))


# ── Deterministic run targets for API/runner integration tests ─────────────


def echo_target(case_input) -> str:
    """Deterministic test target: uppercases the case input."""
    return str(case_input).upper()


def exploding_target(case_input) -> str:
    """Deterministic test target that always fails."""
    raise RuntimeError("target exploded")


def ensure_test_targets() -> None:
    """Idempotently register the deterministic test targets."""
    from apps.evals.errors import UnknownTargetError
    from apps.evals.targets import get_target, register_target

    for name, fn in (
        ("test_echo_target", echo_target),
        ("test_exploding_target", exploding_target),
    ):
        try:
            get_target(name)
        except UnknownTargetError:
            register_target(name, fn)


ensure_test_targets()
