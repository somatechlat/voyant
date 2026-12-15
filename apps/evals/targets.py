"""Target registry — what an eval suite runs *against*.

A target is a callable ``fn(case_input) -> output``. The registry lets REST
clients name a target ("llm_completion", or an agent callback registered by a
deployment) without the HTTP layer ever executing arbitrary callables.

Built-in target:

* ``llm_completion`` — sends the case input as a user message to the single
  configured chat provider (via :mod:`apps.evals.llm_client`) and returns the
  assistant text. This makes a suite runnable end-to-end against the real
  configured model with no extra wiring.

Agent targets (e.g. somaAgent01 capsule callbacks) are registered at startup
with :func:`register_target` — same plug-in contract as the evaluator registry.
"""

from __future__ import annotations

import json
from collections.abc import Callable
from typing import Any

from apps.evals.errors import UnknownTargetError
from apps.evals.llm_client import get_default_llm_client

TargetFn = Callable[[Any], Any]

_TARGETS: dict[str, TargetFn] = {}

TARGET_SYSTEM_PROMPT = (
    "You are the system under evaluation. Answer the user's input directly "
    "and completely; your reply is scored by an evaluation suite."
)


def register_target(name: str, fn: TargetFn) -> None:
    """Register a target callable under ``name``.

    Raises ``ValueError`` on an empty name or a duplicate — registrations never
    silently overwrite each other.
    """
    if not name or not isinstance(name, str):
        raise ValueError("target name must be a non-empty string")
    if name in _TARGETS:
        raise ValueError(f"target {name!r} is already registered")
    _TARGETS[name] = fn


def get_target(name: str) -> TargetFn:
    """Resolve a registered target or raise ``UnknownTargetError``."""
    fn = _TARGETS.get(name)
    if fn is None:
        known = ", ".join(sorted(_TARGETS)) or "<none>"
        raise UnknownTargetError(f"unknown target {name!r}; registered: {known}")
    return fn


def list_targets() -> list[str]:
    """Registered target names, sorted."""
    return sorted(_TARGETS)


def llm_completion_target(case_input: Any) -> str:
    """Built-in target: one chat completion for the case input."""
    if isinstance(case_input, str):
        user_message = case_input
    else:
        user_message = json.dumps(case_input, sort_keys=True, ensure_ascii=False, default=str)
    return get_default_llm_client().complete(
        system=TARGET_SYSTEM_PROMPT,
        user=user_message,
    )


register_target("llm_completion", llm_completion_target)
