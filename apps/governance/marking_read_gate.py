"""Read-gate bridge for the shared marking decision (ADR-006 decision 6).

GraphQL, MCP, search and LLM-context read paths call these helpers so every
gate asks the same :func:`gate_decision` and writes the same denial receipt.

A record carries either an explicit ``marking`` mapping or a
``resource_type``/``resource_id`` pair resolved against the stored
:class:`MarkingAttachment`. Stored markings are fail-closed (an unknown stored
marking is the lattice greatest); an unmarked resource carries the lattice
least marking.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from typing import Any

from apps.governance.marking_lattice import Marking, MarkingError, default_lattice
from apps.governance.markings_service import effective_marking, gate_decision

__all__ = [
    "filter_object_properties",
    "filter_records",
    "record_allowed",
    "record_marking",
]


def _parse_or_greatest(raw: Any) -> Marking:
    lattice = default_lattice()
    try:
        return lattice.parse_dict(dict(raw) if isinstance(raw, Mapping) else {})
    except MarkingError:
        return lattice.greatest()


def record_marking(
    tenant_id: str,
    record: Mapping[str, Any],
    *,
    resource_type: str = "",
    id_field: str = "id",
) -> tuple[Marking, str, str]:
    """Resolve ``(marking, resource_type, resource_id)`` for one result record."""
    explicit = record.get("marking")
    rtype = str(record.get("resource_type") or resource_type)
    rid = str(record.get("resource_id") or record.get(id_field) or "")
    if isinstance(explicit, Mapping) and explicit:
        return _parse_or_greatest(explicit), rtype, rid
    if rtype and rid:
        return effective_marking(tenant_id, rtype, rid), rtype, rid
    return default_lattice().least(), rtype, rid


def filter_records(
    tenant_id: str,
    *,
    gate: str,
    records: Iterable[Mapping[str, Any]],
    roles: Iterable[str],
    actor: str = "",
    resource_type: str = "",
    id_field: str = "id",
    correlation_id: str = "",
) -> list[dict[str, Any]]:
    """Return only records whose resolved marking the caller clearance allows."""
    allowed: list[dict[str, Any]] = []
    for record in records:
        if not isinstance(record, Mapping):
            continue
        marking, rtype, rid = record_marking(
            tenant_id, record, resource_type=resource_type, id_field=id_field
        )
        if gate_decision(
            tenant_id,
            gate=gate,
            marking=marking,
            roles=roles,
            actor=actor,
            resource_type=rtype,
            resource_id=rid,
            correlation_id=correlation_id,
        ):
            allowed.append(dict(record))
    return allowed


def record_allowed(
    tenant_id: str,
    *,
    gate: str,
    record: Mapping[str, Any],
    roles: Iterable[str],
    actor: str = "",
    resource_type: str = "",
    id_field: str = "id",
    correlation_id: str = "",
) -> bool:
    """Decide one result record through the shared gate."""
    marking, rtype, rid = record_marking(
        tenant_id, record, resource_type=resource_type, id_field=id_field
    )
    return gate_decision(
        tenant_id,
        gate=gate,
        marking=marking,
        roles=roles,
        actor=actor,
        resource_type=rtype,
        resource_id=rid,
        correlation_id=correlation_id,
    )


def filter_object_properties(
    tenant_id: str,
    *,
    gate: str,
    object_type_name: str,
    objects: Iterable[Mapping[str, Any]],
    roles: Iterable[str],
    actor: str = "",
    correlation_id: str = "",
) -> list[dict[str, Any]]:
    """Drop property keys whose stored property marking denies the caller.

    Property markings use the resource id ``<ObjectType>.<property>`` (the
    documented property id convention). A denied property key is REMOVED from
    the returned record (never rendered, never sent to a model).
    """
    role_list = list(roles)
    filtered: list[dict[str, Any]] = []
    for obj in objects:
        if not isinstance(obj, Mapping):
            continue
        props = obj.get("properties")
        if not isinstance(props, Mapping):
            filtered.append(dict(obj))
            continue
        kept: dict[str, Any] = {}
        for key, value in props.items():
            resource_id = f"{object_type_name}.{key}"
            marking = effective_marking(tenant_id, "property", resource_id)
            if gate_decision(
                tenant_id,
                gate=gate,
                marking=marking,
                roles=role_list,
                actor=actor,
                resource_type="property",
                resource_id=resource_id,
                correlation_id=correlation_id,
            ):
                kept[key] = value
        record = dict(obj)
        record["properties"] = kept
        filtered.append(record)
    return filtered
