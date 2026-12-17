"""Pluggable evaluator registry.

An evaluator is a pure function over one test case's result:

    evaluate(call: EvalCall) -> EvalOutcome

``EvalCall`` carries the target's output, the case's expected value and input,
the evaluator's validated params, and a small runtime handle (today: the
LLM-judge chat client). Pure evaluators ignore ``runtime``.

Third-party evaluators plug in via :func:`register_evaluator` — the same
mechanism the built-ins use (Palantir's "function-backed custom evaluators").
Registration is import-time and deterministic; duplicate keys raise.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

from apps.evals.errors import (
    InvalidEvaluatorOutcomeError,
    UnknownEvaluatorError,
)

# ── Call / outcome value objects ────────────────────────────────────────────


@dataclass(frozen=True)
class EvalCall:
    """Everything an evaluator may look at for a single test case."""

    output: Any
    expected: Any
    case_input: Any
    params: dict[str, Any]
    runtime: EvalRuntime = field(default_factory=lambda: EvalRuntime())


@dataclass(frozen=True)
class EvalRuntime:
    """Per-run services handed to evaluators that need external calls.

    ``judge_client`` is the LLM chat client used by the ``llm_judge``
    evaluator. ``None`` means "use the default configured provider client"
    (see :mod:`apps.evals.llm_client`).

    ``judge_model`` is the explicit judge model id carried on the run config
    (``config["judge_model"]`` — a governed config id from screen 18's
    registry). Empty means "resolve from the governed config"; if neither
    resolves a model the judge call refuses fail-closed (D-02 — never a brand
    fallback).
    """

    judge_client: Any | None = None
    judge_model: str = ""


@dataclass(frozen=True)
class EvalOutcome:
    """A single evaluator's verdict for a single test case.

    ``score`` is a real number in [0.0, 1.0] (graded where the math is graded,
    binary 0/1 where the check is binary). Out-of-range or non-finite scores
    are rejected at construction — a fabricated score cannot exist.
    """

    score: float
    passed: bool
    details: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if isinstance(self.score, bool) or not isinstance(self.score, (int, float)):
            raise InvalidEvaluatorOutcomeError(
                f"score must be a number, got {type(self.score).__name__}"
            )
        score = float(self.score)
        if not (0.0 <= score <= 1.0) or score != score:  # NaN check
            raise InvalidEvaluatorOutcomeError(f"score must be within [0, 1], got {score}")
        if not isinstance(self.passed, bool):
            raise InvalidEvaluatorOutcomeError(
                f"passed must be a bool, got {type(self.passed).__name__}"
            )
        if not isinstance(self.details, dict):
            raise InvalidEvaluatorOutcomeError("details must be a dict")
        object.__setattr__(self, "score", score)


# ── Registry ───────────────────────────────────────────────────────────────

EvaluatorFn = Callable[[EvalCall], EvalOutcome]
ParamsValidator = Callable[[dict[str, Any]], dict[str, Any]]


@dataclass(frozen=True)
class EvaluatorSpec:
    """A registered evaluator: its key, function, and params contract."""

    key: str
    fn: EvaluatorFn
    validate_params: ParamsValidator
    description: str


_REGISTRY: dict[str, EvaluatorSpec] = {}


def register_evaluator(
    key: str,
    fn: EvaluatorFn,
    *,
    validate_params: ParamsValidator,
    description: str = "",
) -> EvaluatorSpec:
    """Register an evaluator under ``key`` (pluggable extension point).

    Raises ``ValueError`` on an empty key or a duplicate key — registrations
    never silently overwrite each other.
    """
    if not key or not isinstance(key, str):
        raise ValueError("evaluator key must be a non-empty string")
    if key in _REGISTRY:
        raise ValueError(f"evaluator {key!r} is already registered")
    spec = EvaluatorSpec(key=key, fn=fn, validate_params=validate_params, description=description)
    _REGISTRY[key] = spec
    return spec


def get_evaluator(key: str) -> EvaluatorSpec:
    """Resolve a registered evaluator or raise ``UnknownEvaluatorError``."""
    spec = _REGISTRY.get(key)
    if spec is None:
        known = ", ".join(sorted(_REGISTRY)) or "<none>"
        raise UnknownEvaluatorError(f"unknown evaluator {key!r}; registered: {known}")
    return spec


def list_evaluators() -> list[EvaluatorSpec]:
    """All registered evaluators, sorted by key."""
    return [_REGISTRY[k] for k in sorted(_REGISTRY)]


def evaluator_keys() -> list[str]:
    """Registered evaluator keys, sorted."""
    return sorted(_REGISTRY)


def clear_registry_for_tests() -> None:
    """Testing hook: drop all registrations (used only by unit tests)."""
    _REGISTRY.clear()
