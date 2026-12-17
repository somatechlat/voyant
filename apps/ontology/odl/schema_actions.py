"""ODL v1 section builder — action types.

Actions are the declarative registry over the real action runtime
(:mod:`apps.ontology.action_executor`): ``submission_criteria`` compile
verbatim into ``ActionType.rules``, ``side_effects`` into
``ActionType.side_effects``, ``undo`` into ``undoable``/``undo_rules``,
``approvals`` into ``requires_approval`` and ``required_permission`` into
the permission gate. The rule dicts use exactly the runtime vocabulary
(:mod:`apps.ontology.odl.rules`), so applied packages execute unchanged.

ADR-007 items deliberately rejected here (no runtime target yet):
``effects``, ``security`` blocks and ``undo.strategy`` — each fails with
an actionable error instead of being dropped.
"""

from __future__ import annotations

from typing import Any

from apps.ontology.odl.document import (
    ACTION_STATUSES,
    PARAMETER_TYPES,
    ActionTypeDef,
    ParameterDef,
)
from apps.ontology.odl.loader import Path
from apps.ontology.odl.rules import (
    CRITERIA,
    SIDE_EFFECTS,
    UNDO_RULES,
    check_rule_entry,
    rule_field_refs,
)
from apps.ontology.odl.schema import ID_PATTERN, Validator

_ACTION_KEYS = {
    "id",
    "description",
    "status",
    "version",
    "parameters",
    "submission_criteria",
    "side_effects",
    "undo",
    "approvals",
    "required_permission",
}

_REJECTED_ACTION_KEYS = {
    "effects": "'effects' is not loadable in ODL v1 (ActionType has no effects "
    "field); declare post-execution behavior under 'side_effects'.",
    "security": "'security' blocks compile to ADR-006 governance policies, which "
    "ODL v1 does not load; use 'required_permission' and 'approvals' for now.",
    "target": "the action target is derived from the '<object_type_id>.<verb>' id; "
    "remove the redundant key.",
}


def _build_action_id(validator: Validator, mapping: dict[str, Any], ipath: Path) -> tuple[str, str]:
    """Validate ``<object_type_id>.<verb>`` and register the id."""
    raw = validator.get_str(mapping, "id", ipath, "action type", required=True)
    if not raw:
        return "", ""
    parts = raw.split(".")
    if len(parts) != 2 or not all(ID_PATTERN.fullmatch(p) for p in parts):
        validator.error(
            (*ipath, "id"),
            f"action id {raw!r} must be '<object_type_id>.<verb>'",
            "Both parts match [A-Za-z][A-Za-z0-9_]*, e.g. 'order.approve'.",
        )
        return "", ""
    target, verb = parts
    if validator.declared_ids.get(target) != "object_types":
        validator.error(
            (*ipath, "id"),
            f"action target {target!r} is not a declared object type",
            "The id prefix must name an id declared under object_types.",
        )
        return raw, ""
    validator.register_id(raw, "action_types", (*ipath, "id"), ipath)
    return raw, verb


def _build_parameters(validator: Validator, entries: Any, path: Path) -> list[ParameterDef]:
    if entries is None:
        return []
    items = validator.expect_list(entries, path, "'parameters'")
    if items is None:
        return []
    out: list[ParameterDef] = []
    seen: set[str] = set()
    for index, raw in enumerate(items):
        ppath = (*path, index)
        mapping = validator.expect_mapping(raw, ppath, "parameter")
        if mapping is None:
            continue
        validator.check_keys(
            mapping,
            ppath,
            {"id", "type", "required", "default", "description"},
            {"id", "type"},
            "parameter",
        )
        param_id = validator.get_id(mapping, ppath, "parameter")
        type_str = validator.get_str(mapping, "type", ppath, "parameter", required=True)
        if type_str and type_str not in PARAMETER_TYPES:
            validator.error(
                (*ppath, "type"),
                f"parameter type {type_str!r} is not executable by the action runtime",
                "Use one of: " + ", ".join(sorted(PARAMETER_TYPES)) + ".",
            )
            type_str = ""
        if param_id and param_id in seen:
            validator.error(
                (*ppath, "id"),
                f"parameter id {param_id!r} is declared twice",
                "Parameter ids must be unique within an action.",
            )
            continue
        if param_id:
            seen.add(param_id)
        if param_id and type_str:
            out.append(
                ParameterDef(
                    id=param_id,
                    type=type_str,
                    required=validator.get_bool(mapping, "required", ppath, "parameter"),
                    default=mapping.get("default"),
                    description=validator.get_str(mapping, "description", ppath, "parameter"),
                )
            )
    return out


def _check_rules_block(
    validator: Validator,
    entries: Any,
    path: Path,
    kind: str,
    target_props: set[str] | None,
) -> tuple[list[dict[str, Any]], bool]:
    """Validate one rule list; returns (rules, has_permission_check)."""
    if entries is None:
        return [], False
    items = validator.expect_list(entries, path, f"'{kind}'")
    if items is None:
        return [], False
    out: list[dict[str, Any]] = []
    has_permission_check = False
    for index, raw in enumerate(items):
        rpath = (*path, index)
        mapping = validator.expect_mapping(raw, rpath, f"{kind} entry")
        if mapping is None:
            continue
        messages = check_rule_entry(kind, mapping)
        for message in messages:
            validator.error(
                rpath,
                f"{kind} entry: {message}",
                "Use the runtime rule vocabulary (see apps/ontology/action_handlers.py).",
            )
        if messages:
            continue
        if mapping.get("type") == "permission_check":
            has_permission_check = True
        if target_props is not None:
            for ref in rule_field_refs(mapping, kind):
                if ref not in target_props:
                    validator.error(
                        rpath,
                        f"{kind} entry references undeclared property {ref!r}",
                        "Criteria/effects may only reference declared properties "
                        "of the target object type.",
                    )
        out.append(dict(mapping))
    return out, has_permission_check


def _build_undo(
    validator: Validator,
    value: Any,
    path: Path,
    target_props: set[str] | None,
) -> tuple[bool, list[dict[str, Any]]]:
    """Validate the ``undo`` block; returns (undoable, undo_rules)."""
    if value is None:
        return False, []
    mapping = validator.expect_mapping(value, path, "'undo'")
    if mapping is None:
        return False, []
    for key in sorted(set(mapping) - {"rules"}):
        validator.error(
            (*path, key),
            f"unknown key '{key}' in 'undo'",
            "ODL v1 maps undo onto ActionType.undo_rules consumed by "
            "ActionExecutor.undo; ADR-007 'undo.strategy' has no runtime "
            "implementation yet (an empty rules list performs a full revert).",
        )
    if "rules" not in mapping:
        validator.error(
            path,
            "'undo' requires a 'rules' list (possibly empty for full revert)",
            "Add 'rules: []' for snapshot-style full property revert.",
        )
        return False, []
    rules, _ = _check_rules_block(
        validator, mapping.get("rules"), (*path, "rules"), UNDO_RULES, target_props
    )
    return True, rules


def _build_approvals(validator: Validator, value: Any, path: Path) -> bool:
    if value is None:
        return False
    mapping = validator.expect_mapping(value, path, "'approvals'")
    if mapping is None:
        return False
    validator.check_keys(mapping, path, {"required"}, set(), "'approvals'")
    required = mapping.get("required")
    if required is None:
        validator.error(
            (*path, "required"),
            "'approvals' requires 'required'",
            "Set 'required: true' to gate execution behind an approval request.",
        )
        return False
    if not isinstance(required, bool):
        validator.error(
            (*path, "required"),
            "'approvals' 'required' must be true or false",
            "Use 'true' or 'false'.",
        )
        return False
    return required


def build_action_types(validator: Validator, value: Any) -> list[ActionTypeDef]:
    """Validate ``action_types[]`` (sorted by id at build)."""
    if value is None:
        return []
    path: Path = ("action_types",)
    items = validator.expect_list(value, path, "'action_types'")
    if items is None:
        return []
    out: list[ActionTypeDef] = []
    for index, raw in enumerate(items):
        ipath = (*path, index)
        mapping = validator.expect_mapping(raw, ipath, "action type")
        if mapping is None:
            continue
        validator.check_keys(
            mapping,
            ipath,
            _ACTION_KEYS,
            {"id"},
            "action type",
            unknown_remediations=_REJECTED_ACTION_KEYS,
        )
        action_id, verb = _build_action_id(validator, mapping, ipath)
        status = validator.get_str(mapping, "status", ipath, "action type") or "draft"
        if status not in ACTION_STATUSES:
            validator.error(
                (*ipath, "status"),
                f"status {status!r} must be one of " + ", ".join(sorted(ACTION_STATUSES)),
                "Use 'draft', 'active' or 'deprecated'.",
            )
            status = "draft"
        target = action_id.split(".", 1)[0] if action_id else ""
        target_props = validator.prop_ids_by_type.get(target) if target else None
        parameters = _build_parameters(validator, mapping.get("parameters"), (*ipath, "parameters"))
        criteria, has_permission_check = _check_rules_block(
            validator,
            mapping.get("submission_criteria"),
            (*ipath, "submission_criteria"),
            CRITERIA,
            target_props,
        )
        effects, _ = _check_rules_block(
            validator,
            mapping.get("side_effects"),
            (*ipath, "side_effects"),
            SIDE_EFFECTS,
            target_props,
        )
        undoable, undo_rules = _build_undo(
            validator, mapping.get("undo"), (*ipath, "undo"), target_props
        )
        requires_approval = _build_approvals(
            validator, mapping.get("approvals"), (*ipath, "approvals")
        )
        required_permission = validator.get_str(
            mapping, "required_permission", ipath, "action type"
        )
        if has_permission_check and not required_permission:
            validator.error(
                (*ipath, "required_permission"),
                "'permission_check' criteria require 'required_permission'",
                "Declare the permission the caller must hold.",
            )
        description = validator.get_str(mapping, "description", ipath, "action type")
        version = validator.get_version(mapping, ipath, "action type")
        if action_id and verb:
            out.append(
                ActionTypeDef(
                    id=action_id,
                    description=description,
                    status=status,
                    version=version,
                    parameters=tuple(parameters),
                    submission_criteria=tuple(criteria),
                    side_effects=tuple(effects),
                    undoable=undoable,
                    undo_rules=tuple(undo_rules),
                    requires_approval=requires_approval,
                    required_permission=required_permission,
                )
            )
    return sorted(out, key=lambda t: t.id)
