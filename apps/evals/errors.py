"""Eval engine exception hierarchy.

Every failure mode in the eval engine raises one of these — never a silent
default, never a fabricated score (RULES §14 fail-closed).
"""

from __future__ import annotations


class EvalError(Exception):
    """Base class for every eval engine failure."""


class UnknownEvaluatorError(EvalError):
    """An evaluator key is not present in the registry."""


class EvaluatorParamsError(EvalError):
    """Evaluator params are missing, malformed, or contain unknown keys."""


class InvalidEvaluatorOutcomeError(EvalError):
    """An evaluator returned something that is not a valid EvalOutcome."""


class UnknownTargetError(EvalError):
    """A target function name is not present in the target registry."""


class EvalRunError(EvalError):
    """A run cannot be started (empty suite, empty evaluator set, ...)."""


class EvalExecutionError(EvalError):
    """A target callback or evaluator raised while a run was executing.

    The run row is persisted with status ``failed`` and the error text before
    this is raised; partial per-case metrics written earlier remain readable.
    """


class LLMChatError(EvalError):
    """An LLM chat-completion call failed or returned an unusable response."""


class LLMJudgeError(EvalError):
    """The LLM judge returned a verdict that cannot be trusted or parsed."""
