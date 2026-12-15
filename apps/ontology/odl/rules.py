"""ODL rule shape checks — the runtime rule vocabularies, in one place.

ODL v1 deliberately does **not** invent a parallel expression language for
action criteria/effects/undo. The action runtime
(:mod:`apps.ontology.action_handlers`) already consumes structured rule
dictionaries; ODL authors declare exactly those, and the compiler stores
them verbatim in ``ActionType.rules`` / ``side_effects`` / ``undo_rules``.
That makes applied packages immediately executable and round-trip exact.

This module holds the shape vocabulary (allowed/required keys per rule
type) and the pure checks. Callers add locations:

* :mod:`apps.ontology.odl.schema` attaches JSON pointers and line numbers
  and raises :class:`~apps.ontology.odl.errors.OdlValidationError`;
* :mod:`apps.ontology.odl.exporter` turns messages into
  :class:`~apps.ontology.odl.errors.OdlExportError` when stored rows were
  written outside ODL and no longer match the vocabulary.
"""

from __future__ import annotations

from typing import Any

from apps.ontology.odl.document import (
    CRITERIA_TYPES,
    SIDE_EFFECT_TYPES,
    UNDO_RULE_TYPES,
)

CRITERIA = "submission_criteria"
SIDE_EFFECTS = "side_effects"
UNDO_RULES = "undo_rules"

RULE_KINDS = (CRITERIA, SIDE_EFFECTS, UNDO_RULES)

# Exact key sets per rule type ("type" is always required and checked
# separately). Each spec is (allowed_keys, required_keys).
def _spec(*keys: str) -> tuple[frozenset[str], frozenset[str]]:
    full = frozenset({"type", *keys})
    return full, full


_CRITERIA_KEYS: dict[str, tuple[frozenset[str], frozenset[str]]] = {
    "status_check": _spec("field", "value"),
    "field_value": _spec("field", "value"),
    "field_exists": _spec("field"),
    "permission_check": _spec(),
}

_SIDE_EFFECT_KEYS: dict[str, tuple[frozenset[str], frozenset[str]]] = {
    "notification": _spec("channel"),
    "webhook": _spec("url"),
    "audit_log": _spec(),
    "field_update": _spec("updates"),
}

_UNDO_KEYS: dict[str, tuple[frozenset[str], frozenset[str]]] = {
    "status_revert": _spec("field"),
    "field_revert": _spec("fields"),
}

_SPECS: dict[str, dict[str, tuple[frozenset[str], frozenset[str]]]] = {
    CRITERIA: _CRITERIA_KEYS,
    SIDE_EFFECTS: _SIDE_EFFECT_KEYS,
    UNDO_RULES: _UNDO_KEYS,
}

_VOCABULARIES: dict[str, frozenset[str]] = {
    CRITERIA: CRITERIA_TYPES,
    SIDE_EFFECTS: SIDE_EFFECT_TYPES,
    UNDO_RULES: UNDO_RULE_TYPES,
}


def _is_str(value: Any) -> bool:
    return isinstance(value, str) and value != ""


def _check_entry_shape(kind: str, entry: dict[str, Any]) -> list[str]:
    """Validate keys/types of one rule dict against its spec."""
    messages: list[str] = []
    rule_type = entry.get("type")
    if not _is_str(rule_type):
        return ["'type' must be a non-empty string"]
    specs = _SPECS[kind]
    if rule_type not in specs:
        vocabulary = ", ".join(sorted(_VOCABULARIES[kind]))
        return [f"unknown {kind} type {rule_type!r} (supported: {vocabulary})"]
    allowed, required = specs[rule_type]
    for key in sorted(required - set(entry)):
        messages.append(f"{rule_type!r} rule is missing required key {key!r}")
    for key in sorted(set(entry) - allowed):
        messages.append(f"{rule_type!r} rule has unknown key {key!r}")
    if rule_type in ("status_check", "field_value", "status_revert") and "field" in entry:
        if not _is_str(entry["field"]):
            messages.append("'field' must be a non-empty string")
    if rule_type == "notification" and not _is_str(entry.get("channel")):
        messages.append("'channel' must be a non-empty string")
    if rule_type == "webhook":
        url = entry.get("url")
        if not _is_str(url) or not url.startswith(("http://", "https://")):
            messages.append("'url' must be an http(s) URL")
    if rule_type == "field_update":
        updates = entry.get("updates")
        if not isinstance(updates, dict) or not updates:
            messages.append("'updates' must be a non-empty mapping")
        elif not all(isinstance(key, str) and key for key in updates):
            messages.append("'updates' keys must be non-empty strings")
    if rule_type == "field_revert":
        fields = entry.get("fields")
        if (
            not isinstance(fields, list)
            or not fields
            or not all(_is_str(f) for f in fields)
        ):
            messages.append("'fields' must be a non-empty list of property names")
    return messages


def check_rule_entry(kind: str, entry: dict[str, Any]) -> list[str]:
    """Validate one rule dict; returns its shape-violation messages.

    ``kind`` is one of :data:`RULE_KINDS`. An empty return means the entry is
    a well-formed runtime rule dict.
    """
    if kind not in _SPECS:
        raise ValueError(f"unknown rule kind {kind!r}")
    return _check_entry_shape(kind, entry)


def rule_field_refs(entry: dict[str, Any], kind: str) -> tuple[str, ...]:
    """Property names this rule entry references (for referential checks).

    Raises:
        ValueError: when *kind* is not a known rule kind.
    """
    if kind not in _SPECS:
        raise ValueError(f"unknown rule kind {kind!r}")
    rule_type = entry.get("type")
    if rule_type in ("status_check", "field_value", "field_exists", "status_revert"):
        field = entry.get("field")
        return (field,) if isinstance(field, str) and field else ()
    if rule_type == "field_revert":
        fields = entry.get("fields")
        if isinstance(fields, list):
            return tuple(f for f in fields if isinstance(f, str) and f)
        return ()
    if rule_type == "field_update":
        updates = entry.get("updates")
        if isinstance(updates, dict):
            return tuple(key for key in updates if isinstance(key, str) and key)
        return ()
    return ()


__all__ = [
    "CRITERIA",
    "RULE_KINDS",
    "SIDE_EFFECTS",
    "UNDO_RULES",
    "check_rule_entry",
    "rule_field_refs",
]
