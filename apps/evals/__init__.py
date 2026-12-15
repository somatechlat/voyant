"""CRUCIBLE (10) — AI Evals & Assurance (Palantir AIP Evals analog).

Domain: eval suites (test cases + evaluator configurations), suite runs against
target functions / agent callbacks, per-case + aggregate metrics, a pluggable
evaluator registry (exact/regex/numeric range/numeric tolerance/keyword/
Levenshtein/LLM-judge), and a Django Ninja REST surface.

Fail-closed by contract (RULES §14): unknown evaluator keys, invalid evaluator
params, malformed judge verdicts, and target/evaluator failures all raise —
nothing degrades silently.

Importing any ``apps.evals.*`` module registers the built-in evaluator library
into the pluggable registry (side effect below), so the runner, the REST API,
MCP tools, and tests all see the full built-in set without ad-hoc wiring.
"""

from apps.evals import evaluators as _evaluators  # noqa: F401  (registers built-ins)
