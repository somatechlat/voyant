"""MCP result gate — the shared marking decision applied to tool output.

Every result returned by an MCP tool passes the shared marking gate with
``gate="mcp"`` before it reaches the caller. Ontology object records are
filtered against their stored ``object_instance`` marking; a single-object
result that is denied becomes :data:`MARKING_DENIED` (the gateway then returns
a structured denial with zero payload leakage). Property keys whose stored
``property`` marking denies the caller are removed. Lists are filtered item by
item. Denials write the shared denial receipt (``gate_decision``).
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from apps.governance.marking_read_gate import filter_object_properties, record_allowed

__all__ = ["MARKING_DENIED", "gate_mcp_result"]

#: Sentinel: a single-result call was denied by the marking gate.
MARKING_DENIED = object()


def _is_ontology_object(item: Any) -> bool:
    return (
        isinstance(item, Mapping)
        and bool(item.get("object_type"))
        and bool(item.get("id"))
        and ("object_type_id" in item or "properties" in item)
    )


def _gate_object(caller: Any, item: Mapping[str, Any]) -> dict[str, Any] | None:
    object_id = str(item.get("id"))
    if not record_allowed(
        caller.tenant_id,
        gate="mcp",
        record={"id": object_id},
        roles=caller.roles,
        actor=caller.subject,
        resource_type="object_instance",
    ):
        return None
    object_type_name = str(item.get("object_type") or "")
    if object_type_name and isinstance(item.get("properties"), Mapping):
        rows = filter_object_properties(
            caller.tenant_id,
            gate="mcp",
            object_type_name=object_type_name,
            objects=[item],
            roles=caller.roles,
            actor=caller.subject,
        )
        return rows[0] if rows else None
    return dict(item)


def gate_mcp_result(caller: Any, result: Any) -> Any:
    """Apply the shared marking gate to a tool result.

    Returns :data:`MARKING_DENIED` when a single ontology object is denied,
    the filtered list/dict otherwise. Non-object payloads pass unchanged.
    """
    if isinstance(result, list):
        filtered: list[Any] = []
        for item in result:
            if _is_ontology_object(item):
                gated = _gate_object(caller, item)
                if gated is not None:
                    filtered.append(gated)
            else:
                filtered.append(item)
        return filtered
    if isinstance(result, Mapping):
        if isinstance(result.get("results"), list):
            record = dict(result)
            record["results"] = gate_mcp_result(caller, result["results"])
            return record
        if _is_ontology_object(result):
            gated = _gate_object(caller, result)
            if gated is None:
                return MARKING_DENIED
            return gated
    return result
