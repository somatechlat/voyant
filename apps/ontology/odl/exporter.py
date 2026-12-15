"""ODL exporter — project the runtime store back into canonical ODL.

``export_package`` reads one tenant's active schema rows (the models stay
authoritative) and rebuilds an
:class:`~apps.ontology.odl.document.OntologyPackage`; ``render_odl`` writes
it as canonical YAML (deterministic key/element order, defaults omitted).
The package header is caller-supplied: package identity lives in the file,
not in the runtime store (ADR-007 Decision 5).

Round-trip fidelity — ``parse_odl(render_odl(export_package(...)))`` equals
the applied package on a clean scope — is enforced, not hoped for. After an
update apply the exported elements carry the store's auto-bumped schema
versions (the store is authoritative; export reports store truth). The
guarantees:

* every stored JSON blob (parameters, criteria, effects, undo rules, struct
  fields, interface properties) is shape-checked against the runtime rule
  vocabulary and re-exported verbatim where possible;
* property types are reconstructed from the ``$odl.type_ref`` provenance
  (written by the applier) and must resolve inside the exported set;
* state that cannot be represented as valid ODL raises
  :class:`~apps.ontology.odl.errors.OdlExportError` — for example a primary
  key column with no matching property, ``undo_rules`` on a non-undoable
  action, or a rule referencing an undeclared property;
* as a backstop, the rendered document is re-parsed with the real validator;
  if the store's rows are mutually inconsistent (say an interface contract
  its members do not satisfy), export fails closed instead of emitting a
  document that cannot be loaded back.
"""

from __future__ import annotations

from typing import Any

import yaml

from apps.ontology.models import (
    ActionType,
    Interface,
    LinkType,
    ObjectType,
    Property,
    StructType,
    ValueType,
)
from apps.ontology.odl.document import (
    ACTION_STATUSES,
    CARDINALITIES,
    PARAMETER_TYPES,
    PRIMITIVE_TYPES,
    ActionTypeDef,
    InterfaceDef,
    InterfacePropertyDef,
    LinkTypeDef,
    ObjectTypeDef,
    OntologyHeader,
    OntologyPackage,
    ParameterDef,
    PropertyDef,
    StructFieldDef,
    StructTypeDef,
    ValueTypeDef,
)
from apps.ontology.odl.errors import OdlError, OdlExportError
from apps.ontology.odl.rules import (
    CRITERIA,
    SIDE_EFFECTS,
    UNDO_RULES,
    check_rule_entry,
    rule_field_refs,
)
from apps.ontology.odl.schema import ID_PATTERN, parse_odl


def _fail(pointer: str, message: str, remediation: str = "") -> None:
    raise OdlExportError(message, pointer=pointer, remediation=remediation)


def _require_str(value: Any, pointer: str, what: str) -> str:
    if not isinstance(value, str):
        _fail(pointer, f"{what} must be a string, found {type(value).__name__}", "Fix the row.")
    return value


def _require_id(value: Any, pointer: str, what: str) -> str:
    text = _require_str(value, pointer, what)
    if not ID_PATTERN.fullmatch(text):
        _fail(
            pointer,
            f"{what} {text!r} is not a valid ODL slug",
            "Rename it to match [A-Za-z][A-Za-z0-9_]* before exporting.",
        )
    return text


def _require_rule_list(
    value: Any, kind: str, pointer: str, property_ids: set[str]
) -> tuple[dict[str, Any], ...]:
    """Shape-check one stored runtime rule list and return it verbatim."""
    if not value:
        return ()
    if not isinstance(value, list):
        _fail(pointer, f"stored {kind} must be a list", "Fix the row.")
    out: list[dict[str, Any]] = []
    for index, entry in enumerate(value):
        entry_pointer = f"{pointer}/{index}"
        if not isinstance(entry, dict):
            _fail(entry_pointer, f"stored {kind} entry must be a mapping", "Fix the row.")
        messages = check_rule_entry(kind, entry)
        if messages:
            _fail(
                entry_pointer,
                f"stored {kind} entry is not valid ODL: {'; '.join(messages)}",
                "Rewrite the row to the runtime rule vocabulary "
                "(see apps/ontology/action_handlers.py).",
            )
        for ref in rule_field_refs(entry, kind):
            if ref not in property_ids:
                _fail(
                    entry_pointer,
                    f"stored {kind} entry references undeclared property {ref!r}",
                    "Declare the property on the target object type or fix the rule.",
                )
        out.append(dict(entry))
    return tuple(out)


def _require_prop_list(value: Any, pointer: str) -> tuple[InterfacePropertyDef, ...]:
    """Shape-check a stored ``[{"name", "type"}]`` interface property list."""
    if not value:
        return ()
    if not isinstance(value, list):
        _fail(pointer, "stored interface properties must be a list", "Fix the row.")
    out: list[InterfacePropertyDef] = []
    for index, entry in enumerate(value):
        entry_pointer = f"{pointer}/{index}"
        if not isinstance(entry, dict) or set(entry) != {"name", "type"}:
            _fail(
                entry_pointer,
                "stored interface property must be a {'name', 'type'} mapping",
                "Fix the row.",
            )
        out.append(
            InterfacePropertyDef(
                id=_require_id(entry["name"], entry_pointer, "interface property name"),
                type=_require_str(entry["type"], entry_pointer, "interface property type"),
            )
        )
    return tuple(out)


def _require_struct_fields(value: Any, pointer: str) -> tuple[StructFieldDef, ...]:
    """Shape-check a stored struct ``fields`` list."""
    if not isinstance(value, list) or not value:
        _fail(pointer, "stored struct fields must be a non-empty list", "Fix the row.")
    out: list[StructFieldDef] = []
    for index, entry in enumerate(value):
        entry_pointer = f"{pointer}/{index}"
        if not isinstance(entry, dict):
            _fail(entry_pointer, "stored struct field must be a mapping", "Fix the row.")
        unknown = set(entry) - {"name", "type", "required", "description"}
        if unknown or not {"name", "type"} <= set(entry):
            _fail(
                entry_pointer,
                f"stored struct field has unexpected keys {sorted(unknown)}",
                "Fields carry name/type/required/description only.",
            )
        out.append(
            StructFieldDef(
                id=_require_id(entry["name"], entry_pointer, "struct field name"),
                type=_require_str(entry["type"], entry_pointer, "struct field type"),
                required=bool(entry.get("required", False)),
                description=_require_str(
                    entry.get("description", ""), entry_pointer, "struct field description"
                ),
            )
        )
    return tuple(out)


def _require_parameters(value: Any, pointer: str) -> tuple[ParameterDef, ...]:
    """Shape-check a stored action parameter list."""
    if not value:
        return ()
    if not isinstance(value, list):
        _fail(pointer, "stored action parameters must be a list", "Fix the row.")
    out: list[ParameterDef] = []
    for index, entry in enumerate(value):
        entry_pointer = f"{pointer}/{index}"
        if not isinstance(entry, dict):
            _fail(entry_pointer, "stored action parameter must be a mapping", "Fix the row.")
        unknown = set(entry) - {"name", "type", "required", "default", "description"}
        if unknown or not {"name", "type", "required"} <= set(entry):
            _fail(
                entry_pointer,
                f"stored action parameter has unexpected keys {sorted(unknown)}",
                "Parameters carry name/type/required/default/description only.",
            )
        param_type = _require_str(entry["type"], entry_pointer, "parameter type")
        if param_type not in PARAMETER_TYPES:
            _fail(
                entry_pointer,
                f"stored parameter type {param_type!r} is not executable",
                "Use one of: " + ", ".join(sorted(PARAMETER_TYPES)) + ".",
            )
        out.append(
            ParameterDef(
                id=_require_id(entry["name"], entry_pointer, "parameter name"),
                type=param_type,
                required=bool(entry["required"]),
                default=entry.get("default"),
                description=_require_str(
                    entry.get("description", ""), entry_pointer, "parameter description"
                ),
            )
        )
    return tuple(out)


def _property_def(row: Property, pointer: str, type_index: dict[str, Any]) -> PropertyDef:
    """Rebuild one property definition from its stored row."""
    metadata = dict(row.metadata or {})
    type_ref = metadata.pop("$odl", None)
    if type_ref is not None:
        if not isinstance(type_ref, dict) or not isinstance(type_ref.get("type_ref"), str):
            _fail(
                f"{pointer}/metadata/$odl",
                "stored $odl provenance is malformed",
                "It must be {'type_ref': '<value/struct type id>'}.",
            )
        type_str = type_ref["type_ref"]
    else:
        type_str = _require_str(row.property_type, f"{pointer}/property_type", "property type")
    if type_str not in PRIMITIVE_TYPES and type_str not in type_index:
        _fail(
            f"{pointer}/type",
            f"property type {type_str!r} does not resolve to a primitive or a "
            "value/struct type in the exported set",
            "Declare the referenced value/struct type or fix the row.",
        )
    if type_str == "enum" and not (row.validation_rules or {}).get("enum_values"):
        _fail(
            f"{pointer}/validation",
            "stored enum property has no enum_values rule",
            "Add validation_rules.enum_values to the row.",
        )
    return PropertyDef(
        id=_require_id(row.name, f"{pointer}/name", "property name"),
        type=type_str,
        required=bool(row.required),
        default=row.default_value,
        description=_require_str(
            metadata.pop("description", ""), f"{pointer}/metadata", "property description"
        ),
        validation=dict(row.validation_rules or {}),
        metadata=metadata,
    )


class _Exporter:
    """Reads one tenant's schema rows into an :class:`OntologyPackage`."""

    def __init__(self, tenant_id: str) -> None:
        self.tenant_id = tenant_id
        # name -> (kind, base_type): what property/field types may resolve to.
        self.type_index: dict[str, tuple[str, str]] = {
            t.name: ("value_type", t.base_type) for t in self.rows(ValueType)
        }
        self.type_index.update(
            {t.name: ("struct_type", "struct") for t in self.rows(StructType)}
        )

    def rows(self, model: Any) -> list[Any]:
        query = model.objects.filter(tenant_id=self.tenant_id)
        if hasattr(model, "deleted_at"):
            query = query.filter(deleted_at__isnull=True)
        return list(query.order_by("name"))

    def build_package(self, header: OntologyHeader) -> OntologyPackage:
        value_types = [
            ValueTypeDef(
                id=_require_id(t.name, f"/value_types/{i}", "value type name"),
                base_type=_require_str(t.base_type, f"/value_types/{i}", "base type"),
                description=t.description or "",
                constraints=dict(t.constraints or {}),
                version=t.version,
            )
            for i, t in enumerate(self.rows(ValueType))
        ]
        struct_types = [
            StructTypeDef(
                id=_require_id(t.name, f"/struct_types/{i}", "struct type name"),
                fields=_require_struct_fields(t.fields, f"/struct_types/{i}/fields"),
                description=t.description or "",
                version=t.version,
            )
            for i, t in enumerate(self.rows(StructType))
        ]
        object_types = self._export_object_types()
        link_types = self._export_link_types({t.id for t in object_types})
        interfaces = self._export_interfaces({t.id for t in object_types})
        action_types = self._export_action_types({t.id: t for t in object_types})
        return OntologyPackage(
            header=header,
            value_types=tuple(value_types),
            struct_types=tuple(struct_types),
            object_types=tuple(object_types),
            link_types=tuple(link_types),
            interfaces=tuple(interfaces),
            action_types=tuple(action_types),
        )

    def _export_object_types(self) -> list[ObjectTypeDef]:
        out: list[ObjectTypeDef] = []
        for index, row in enumerate(self.rows(ObjectType)):
            pointer = f"/object_types/{index}"
            prop_rows = list(
                Property.objects.filter(
                    tenant_id=self.tenant_id, object_type_id=row.id
                ).order_by("name")
            )
            properties = tuple(
                _property_def(prop, f"{pointer}/properties/{i}", self.type_index)
                for i, prop in enumerate(prop_rows)
            )
            prop_ids = {p.id for p in properties}
            pk_column = _require_str(
                row.primary_key_column, f"{pointer}/identity", "primary_key_column"
            )
            if pk_column not in prop_ids:
                _fail(
                    f"{pointer}/identity",
                    f"primary_key_column {pk_column!r} has no matching property on "
                    f"{row.name!r}",
                    "ODL identity must name a declared property; fix the row or add it.",
                )
            out.append(
                ObjectTypeDef(
                    id=_require_id(row.name, f"{pointer}/id", "object type name"),
                    identity=(pk_column,),
                    properties=properties,
                    description=row.description or "",
                    backing_dataset=row.backing_dataset or "",
                    version=row.version,
                )
            )
        return out

    def _export_link_types(self, object_ids: set[str]) -> list[LinkTypeDef]:
        out: list[LinkTypeDef] = []
        for index, row in enumerate(self.rows(LinkType)):
            pointer = f"/link_types/{index}"
            if row.cardinality not in CARDINALITIES:
                _fail(
                    f"{pointer}/cardinality",
                    f"stored cardinality {row.cardinality!r} is not an ODL cardinality",
                    "Fix the row to one of: " + ", ".join(sorted(CARDINALITIES)) + ".",
                )
            for label, endpoint in (("from", row.source_object_type), ("to", row.target_object_type)):
                if endpoint.name not in object_ids or endpoint.deleted_at is not None:
                    _fail(
                        f"{pointer}/{label}",
                        f"link endpoint {endpoint.name!r} is not an active exported "
                        "object type",
                        "Restore the object type or the link type cannot be exported.",
                    )
            schema = row.properties_schema
            if schema is not None and not isinstance(schema, dict):
                _fail(
                    f"{pointer}/properties_schema",
                    "stored properties_schema is not a mapping",
                    "Fix the row.",
                )
            out.append(
                LinkTypeDef(
                    id=_require_id(row.name, f"{pointer}/id", "link type name"),
                    from_type=row.source_object_type.name,
                    to_type=row.target_object_type.name,
                    cardinality=row.cardinality,
                    description=row.description or "",
                    inverse_name=row.inverse_name or "",
                    properties_schema=dict(schema) if schema is not None else None,
                )
            )
        return out

    def _export_interfaces(self, object_ids: set[str]) -> list[InterfaceDef]:
        out: list[InterfaceDef] = []
        for index, row in enumerate(self.rows(Interface)):
            pointer = f"/interfaces/{index}"
            members = [m.name for m in row.implementing_types.all()]
            for member in members:
                if member not in object_ids:
                    _fail(
                        f"{pointer}/members",
                        f"interface member {member!r} is not an active exported object type",
                        "Restore the object type or drop it from the interface.",
                    )
            out.append(
                InterfaceDef(
                    id=_require_id(row.name, f"{pointer}/id", "interface name"),
                    members=tuple(sorted(members)),
                    required_properties=_require_prop_list(
                        row.required_properties, f"{pointer}/required_properties"
                    ),
                    optional_properties=_require_prop_list(
                        row.optional_properties, f"{pointer}/optional_properties"
                    ),
                    description=row.description or "",
                    version=row.version,
                )
            )
        return out

    def _export_action_types(self, object_types: dict[str, ObjectTypeDef]) -> list[ActionTypeDef]:
        out: list[ActionTypeDef] = []
        for index, row in enumerate(self.rows(ActionType)):
            pointer = f"/action_types/{index}"
            # Action ids follow the '<object_type>.<verb>' grammar — both
            # halves are slugs; the full id is not (it contains a dot).
            action_id = _require_str(row.name, f"{pointer}/id", "action name")
            target = action_id.split(".", 1)
            if len(target) != 2 or not all(ID_PATTERN.fullmatch(p) for p in target):
                _fail(
                    f"{pointer}/id",
                    f"action name {action_id!r} is not '<object_type>.<verb>' with "
                    "slug parts",
                    "Rename the action to the ODL id grammar before exporting.",
                )
            if target[0] not in object_types:
                _fail(
                    f"{pointer}/id",
                    f"action name {action_id!r} is not '<object_type>.<verb>' over an "
                    "exported object type",
                    "Rename the action to the ODL id grammar before exporting.",
                )
            if row.status not in ACTION_STATUSES:
                _fail(
                    f"{pointer}/status",
                    f"stored action status {row.status!r} is not an ODL status",
                    "Fix the row to draft/active/deprecated.",
                )
            prop_ids = {p.id for p in object_types[target[0]].properties}
            criteria = _require_rule_list(row.rules, CRITERIA, f"{pointer}/submission_criteria", prop_ids)
            effects = _require_rule_list(
                row.side_effects, SIDE_EFFECTS, f"{pointer}/side_effects", prop_ids
            )
            undoable = bool(row.undoable)
            undo_rules = _require_rule_list(
                row.undo_rules if undoable else (), UNDO_RULES, f"{pointer}/undo/rules", prop_ids
            )
            if not undoable and row.undo_rules:
                _fail(
                    f"{pointer}/undo",
                    "stored undo_rules on a non-undoable action are not representable",
                    "Set undoable or clear undo_rules on the row.",
                )
            permission = row.required_permission or ""
            if any(r.get("type") == "permission_check" for r in criteria) and not permission:
                _fail(
                    f"{pointer}/required_permission",
                    "permission_check criteria require a required_permission",
                    "Set required_permission on the row.",
                )
            out.append(
                ActionTypeDef(
                    id=action_id,
                    description=row.description or "",
                    status=row.status,
                    version=row.version,
                    parameters=_require_parameters(row.parameters, f"{pointer}/parameters"),
                    submission_criteria=criteria,
                    side_effects=effects,
                    undoable=undoable,
                    undo_rules=undo_rules,
                    requires_approval=bool(row.requires_approval),
                    required_permission=permission,
                )
            )
        return out


def export_package(tenant_id: str, *, header: OntologyHeader) -> OntologyPackage:
    """Export *tenant_id*'s active runtime schema rows as an ODL package.

    The caller supplies the package ``header`` (id/version/…) — package
    identity is file-level, not stored on rows.
    """
    if not tenant_id:
        raise OdlExportError("tenant_id must be a non-empty string")
    return _Exporter(tenant_id).build_package(header)


def render_odl(package: OntologyPackage) -> str:
    """Render *package* as canonical ODL YAML (deterministic output)."""
    text = yaml.safe_dump(
        package.to_doc(),
        sort_keys=False,
        allow_unicode=True,
        default_flow_style=False,
        width=100,
    )
    # Backstop: exported documents must load back as valid ODL, always.
    try:
        parse_odl(text, filename="<exported>")
    except OdlError as exc:
        raise OdlExportError(
            f"exported document does not re-parse as valid ODL: {exc}",
            remediation="The runtime rows are mutually inconsistent; fix them first.",
        ) from exc
    return text


__all__ = ["export_package", "render_odl"]
