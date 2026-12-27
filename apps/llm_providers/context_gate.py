"""LLM-context allowlist gate (ADR-006 decision 6).

Every record placed into a model prompt passes the shared marking decision
with ``gate="llm"`` first. The allowlist is positive-only: a record whose
stored marking the caller clearance does not dominate never reaches the model,
and the denial writes a shared denial receipt.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from typing import Any

from apps.governance.marking_read_gate import filter_records

__all__ = ["filter_llm_context"]


def filter_llm_context(
    tenant_id: str,
    *,
    records: Iterable[Mapping[str, Any]],
    roles: Iterable[str],
    actor: str = "",
    correlation_id: str = "",
) -> list[dict[str, Any]]:
    """Return only the records a model may see for this caller (fail-closed)."""
    return filter_records(
        tenant_id,
        gate="llm",
        records=records,
        roles=roles,
        actor=actor,
        correlation_id=correlation_id,
    )
