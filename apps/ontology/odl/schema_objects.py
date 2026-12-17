"""ODL v1 section builders — value/struct types, object/link types, interfaces.

Split out of :mod:`apps.ontology.odl.schema` to keep both modules focused.
Builders take the shared :class:`~apps.ontology.odl.schema.Validator`, use
its key/scalar helpers (which accumulate every violation), and return the
typed definitions once the section is walked. Referential checks against
other sections run in the schema module's final phase.
"""

from __future__ import annotations

from typing import Any

from apps.ontology.odl.document import (
    CARDINALITIES,
    PRIMITIVE_TYPES,
    RESERVED_METADATA_KEYS,
    InterfaceDef,
    InterfacePropertyDef,
    LinkTypeDef,
    ObjectTypeDef,
    PropertyDef,
    StructFieldDef,
    StructTypeDef,
    ValueTypeDef,
)
from apps.ontology.odl.loader import Path
from apps.ontology.odl.schema import Validator

#: Canonical model-native cardinality per accepted YAML spelling.
_CARDINALITY_ALIASES = {
    "one_to_one": "one_to_one",
    "one-to-one": "one_to_one",
    "one_to_many": "one_to_many",
    "one-to-many": "one_to_many",
    "many_to_many": "many_to_many",
    "many-to-many": "many_to_many",
}

_MANY_TO_ONE_HELP = (
    "The runtime LinkType has no distinct many-to-one mode: declare it as "
    "'one-to-many' with 'from' and 'to' swapped and set 'inverse_name'."
)


def _build_property(
    validator: Validator,
    mapping: dict[str, Any],
    path: Path,
) -> PropertyDef | None:
    """Validate one ``object_types[].properties[]`` entry."""
    validator.check_keys(
        mapping,
        path,
        {"id", "type", "required", "default", "description", "validation", "metadata"},
        {"id", "type"},
        "property",
    )
    prop_id = validator.get_id(mapping, path, "property")
    type_str = validator.get_str(mapping, "type", path, "property", required=True)
    if type_str:
        validator.queue_type(
            type_str, (*path, "type"), f"property '{prop_id or path[-1]}'", allow_enum=True
        )
    validation = validator.check_constraints(
        mapping.get("validation"), (*path, "validation"), "validation"
    )
    if type_str:
        validator.check_enum_needs_values(type_str, validation, (*path, "type"))
    default = mapping.get("default")
    if type_str == "enum" and default is not None:
        allowed = validation.get("enum_values")
        if isinstance(allowed, list) and default not in allowed:
            validator.error(
                (*path, "default"),
                f"default {default!r} is not one of the enum_values",
                "Pick a default from enum_values.",
            )
    metadata_raw = mapping.get("metadata")
    metadata: dict[str, Any] = {}
    if metadata_raw is not None:
        mapping_value = validator.expect_mapping(metadata_raw, (*path, "metadata"), "metadata")
        if mapping_value is not None:
            for key in sorted(set(mapping_value) & RESERVED_METADATA_KEYS):
                validator.error(
                    (*path, "metadata", key),
                    f"metadata key {key!r} is reserved",
                    "'description' and '$odl' are owned by the ODL compiler; use other keys.",
                )
            metadata = {
                key: value
                for key, value in mapping_value.items()
                if key not in RESERVED_METADATA_KEYS
            }
    required = validator.get_bool(mapping, "required", path, "property")
    description = validator.get_str(mapping, "description", path, "property")
    if not prop_id or not type_str:
        return None
    return PropertyDef(
        id=prop_id,
        type=type_str,
        required=required,
        default=default,
        description=description,
        validation=dict(validation),
        metadata=metadata,
    )


def build_object_types(validator: Validator, value: Any) -> list[ObjectTypeDef]:
    """Validate ``object_types[]`` (properties are sorted by id at build)."""
    if value is None:
        return []
    path: Path = ("object_types",)
    items = validator.expect_list(value, path, "'object_types'")
    if items is None:
        return []
    out: list[ObjectTypeDef] = []
    for index, raw in enumerate(items):
        ipath = (*path, index)
        mapping = validator.expect_mapping(raw, ipath, "object type")
        if mapping is None:
            continue
        validator.check_keys(
            mapping,
            ipath,
            {"id", "description", "version", "backing_dataset", "identity", "properties"},
            {"id", "identity", "properties"},
            "object type",
        )
        type_id = validator.get_id(mapping, ipath, "object type", register="object_types")
        props_raw = validator.expect_list(
            mapping.get("properties"), (*ipath, "properties"), "properties"
        )
        properties: list[PropertyDef] = []
        seen: set[str] = set()
        if props_raw is not None:
            if not props_raw:
                validator.error(
                    (*ipath, "properties"),
                    "object type 'properties' must not be empty",
                    "Declare at least one property.",
                )
            for pindex, praw in enumerate(props_raw):
                ppath = (*ipath, "properties", pindex)
                prop_mapping = validator.expect_mapping(praw, ppath, "property")
                if prop_mapping is None:
                    continue
                prop = _build_property(validator, prop_mapping, ppath)
                if prop is None:
                    continue
                if prop.id in seen:
                    validator.error(
                        (*ppath, "id"),
                        f"property id {prop.id!r} is declared twice on this object type",
                        "Property ids must be unique within an object type.",
                    )
                    continue
                seen.add(prop.id)
                properties.append(prop)
        properties.sort(key=lambda p: p.id)
        identity = _build_identity(validator, mapping, ipath, seen)
        description = validator.get_str(mapping, "description", ipath, "object type")
        backing_dataset = validator.get_str(mapping, "backing_dataset", ipath, "object type")
        version = validator.get_version(mapping, ipath, "object type")
        if type_id:
            validator.prop_ids_by_type[type_id] = seen
        if type_id and props_raw is not None and identity:
            out.append(
                ObjectTypeDef(
                    id=type_id,
                    identity=identity,
                    properties=tuple(properties),
                    description=description,
                    backing_dataset=backing_dataset,
                    version=version,
                )
            )
    return sorted(out, key=lambda t: t.id)


def _build_identity(
    validator: Validator,
    mapping: dict[str, Any],
    ipath: Path,
    property_ids: set[str],
) -> tuple[str, ...]:
    """Validate ``identity``: exactly one of the type's own property ids."""
    path = (*ipath, "identity")
    if "identity" not in mapping:
        return ()  # already reported as a missing required key
    raw = mapping.get("identity")
    entries = validator.expect_list(raw, path, "'identity'")
    if entries is None:
        return ()
    if len(entries) != 1:
        validator.error(
            path,
            f"'identity' must name exactly one property (got {len(entries)})",
            "The runtime store keeps a single primary_key_column; composite "
            "identity is not representable yet.",
        )
        return ()
    entry = entries[0]
    if not isinstance(entry, str) or not entry:
        validator.error(
            path, "'identity' entries must be property ids", "Name a declared property."
        )
        return ()
    if entry not in property_ids:
        validator.error(
            path,
            f"identity property {entry!r} is not declared in this object type's properties",
            "Identity keys must be non-computed properties of the type.",
        )
        return ()
    return (entry,)


def build_link_types(validator: Validator, value: Any) -> list[LinkTypeDef]:
    """Validate ``link_types[]`` (endpoints must be declared object types)."""
    if value is None:
        return []
    path: Path = ("link_types",)
    items = validator.expect_list(value, path, "'link_types'")
    if items is None:
        return []
    out: list[LinkTypeDef] = []
    for index, raw in enumerate(items):
        ipath = (*path, index)
        mapping = validator.expect_mapping(raw, ipath, "link type")
        if mapping is None:
            continue
        validator.check_keys(
            mapping,
            ipath,
            {"id", "from", "to", "cardinality", "description", "inverse_name", "properties_schema"},
            {"id", "from", "to", "cardinality"},
            "link type",
            unknown_remediations={
                "version": (
                    "Link types have no schema version in the runtime store "
                    "(LinkType has no version column); version the package header instead."
                ),
            },
        )
        link_id = validator.get_id(mapping, ipath, "link type", register="link_types")
        endpoints = {}
        for key in ("from", "to"):
            target = validator.get_str(mapping, key, ipath, "link type", required=True)
            if target and validator.declared_ids.get(target) != "object_types":
                validator.error(
                    (*ipath, key),
                    f"link endpoint {target!r} is not a declared object type",
                    "Reference an id declared under object_types.",
                )
                target = ""
            endpoints[key] = target
        cardinality = _build_cardinality(validator, mapping, ipath)
        description = validator.get_str(mapping, "description", ipath, "link type")
        inverse_name = validator.get_str(mapping, "inverse_name", ipath, "link type")
        if len(inverse_name) > 255:
            validator.error(
                (*ipath, "inverse_name"),
                "'inverse_name' must be at most 255 characters",
                "Shorten the inverse name.",
            )
            inverse_name = ""
        properties_schema = mapping.get("properties_schema")
        if properties_schema is not None and not isinstance(properties_schema, dict):
            validator.error(
                (*ipath, "properties_schema"),
                "'properties_schema' must be a JSON Schema mapping",
                "Declare it as a mapping (e.g. {type: object, properties: {...}}).",
            )
            properties_schema = None
        if link_id and all(endpoints.values()) and cardinality:
            out.append(
                LinkTypeDef(
                    id=link_id,
                    from_type=endpoints["from"],
                    to_type=endpoints["to"],
                    cardinality=cardinality,
                    description=description,
                    inverse_name=inverse_name,
                    properties_schema=properties_schema,
                )
            )
    return sorted(out, key=lambda t: t.id)


def _build_cardinality(validator: Validator, mapping: dict[str, Any], ipath: Path) -> str:
    raw = validator.get_str(mapping, "cardinality", ipath, "link type", required=True)
    if not raw:
        return ""
    if raw.replace("-", "_") == "many_to_one":
        validator.error(
            (*ipath, "cardinality"),
            "cardinality 'many-to-one' has no distinct runtime mode",
            _MANY_TO_ONE_HELP,
        )
        return ""
    canonical = _CARDINALITY_ALIASES.get(raw)
    if canonical is None:
        validator.error(
            (*ipath, "cardinality"),
            f"cardinality {raw!r} must be one of "
            + ", ".join(sorted(CARDINALITIES | {"many-to-one"})),
            _MANY_TO_ONE_HELP,
        )
        return ""
    return canonical


def _build_interface_props(
    validator: Validator,
    entries: Any,
    path: Path,
    what: str,
    seen: set[str],
) -> list[InterfacePropertyDef]:
    """Validate one interface property list (``{id, type}`` entries)."""
    if entries is None:
        return []
    items = validator.expect_list(entries, path, what)
    if items is None:
        return []
    out: list[InterfacePropertyDef] = []
    for index, raw in enumerate(items):
        ppath = (*path, index)
        mapping = validator.expect_mapping(raw, ppath, what[:-1])
        if mapping is None:
            continue
        validator.check_keys(mapping, ppath, {"id", "type"}, {"id", "type"}, what[:-1])
        prop_id = validator.get_id(mapping, ppath, what[:-1])
        type_str = validator.get_str(mapping, "type", ppath, what[:-1], required=True)
        if type_str:
            validator.queue_type(
                type_str, (*ppath, "type"), f"{what[:-1]} '{prop_id or index}'", allow_enum=False
            )
        if prop_id and prop_id in seen:
            validator.error(
                (*ppath, "id"),
                f"interface property {prop_id!r} is declared twice (required/optional)",
                "Interface property ids must be unique across both lists.",
            )
            continue
        if prop_id and type_str:
            seen.add(prop_id)
            out.append(InterfacePropertyDef(id=prop_id, type=type_str))
    return out


def build_interfaces(
    validator: Validator, value: Any
) -> tuple[list[InterfaceDef], dict[str, Path]]:
    """Validate ``interfaces[]``; returns defs plus their source paths."""
    paths: dict[str, Path] = {}
    if value is None:
        return [], paths
    path: Path = ("interfaces",)
    items = validator.expect_list(value, path, "'interfaces'")
    if items is None:
        return [], paths
    out: list[InterfaceDef] = []
    for index, raw in enumerate(items):
        ipath = (*path, index)
        mapping = validator.expect_mapping(raw, ipath, "interface")
        if mapping is None:
            continue
        validator.check_keys(
            mapping,
            ipath,
            {
                "id",
                "members",
                "required_properties",
                "optional_properties",
                "description",
                "version",
            },
            {"id", "members", "required_properties"},
            "interface",
        )
        interface_id = validator.get_id(mapping, ipath, "interface", register="interfaces")
        if interface_id:
            paths[interface_id] = ipath
        members = _build_members(validator, mapping.get("members"), (*ipath, "members"))
        seen: set[str] = set()
        required = _build_interface_props(
            validator,
            mapping.get("required_properties"),
            (*ipath, "required_properties"),
            "required_properties",
            seen,
        )
        optional = _build_interface_props(
            validator,
            mapping.get("optional_properties"),
            (*ipath, "optional_properties"),
            "optional_properties",
            seen,
        )
        description = validator.get_str(mapping, "description", ipath, "interface")
        version = validator.get_version(mapping, ipath, "interface")
        if interface_id and members:
            out.append(
                InterfaceDef(
                    id=interface_id,
                    members=tuple(members),
                    required_properties=tuple(required),
                    optional_properties=tuple(optional),
                    description=description,
                    version=version,
                )
            )
    return sorted(out, key=lambda t: t.id), paths


def _build_members(validator: Validator, entries: Any, path: Path) -> list[str]:
    """Validate an interface member list (declared object type ids)."""
    items = validator.expect_list(entries, path, "'members'")
    if items is None:
        return []
    if not items:
        validator.error(path, "'members' must not be empty", "List at least one object type.")
        return []
    out: list[str] = []
    seen: set[str] = set()
    for index, entry in enumerate(entries):
        mpath = (*path, index)
        if not isinstance(entry, str) or not entry:
            validator.error(
                mpath, "member must be an object type id", "Reference an object_types id."
            )
            continue
        if validator.declared_ids.get(entry) != "object_types":
            validator.error(
                mpath,
                f"member {entry!r} is not a declared object type",
                "Reference an id declared under object_types.",
            )
            continue
        if entry in seen:
            validator.error(mpath, f"member {entry!r} is listed twice", "List each member once.")
            continue
        seen.add(entry)
        out.append(entry)
    return sorted(out)


# ---------------------------------------------------------------------------
# Value and struct type sections
# ---------------------------------------------------------------------------


def build_value_types(validator: Validator, value: Any) -> list[ValueTypeDef]:
    """Validate ``value_types[]`` into value-type definitions."""
    if value is None:
        return []
    path: Path = ("value_types",)
    items = validator.expect_list(value, path, "'value_types'")
    if items is None:
        return []
    out: list[ValueTypeDef] = []
    for index, raw in enumerate(items):
        ipath = (*path, index)
        mapping = validator.expect_mapping(raw, ipath, "value type")
        if mapping is None:
            continue
        validator.check_keys(
            mapping,
            ipath,
            {"id", "base_type", "description", "constraints", "version"},
            {"id", "base_type"},
            "value type",
        )
        type_id = validator.get_id(mapping, ipath, "value type", register="value_types")
        base_type = validator.get_str(mapping, "base_type", ipath, "value type", required=True)
        if base_type and base_type not in PRIMITIVE_TYPES:
            validator.error(
                (*ipath, "base_type"),
                f"value type base_type {base_type!r} is not a primitive type",
                "Use one of: " + ", ".join(sorted(PRIMITIVE_TYPES)) + ".",
            )
        constraints = validator.check_constraints(
            mapping.get("constraints"), (*ipath, "constraints"), "constraint"
        )
        validator.check_enum_needs_values(base_type, constraints, (*ipath, "constraints"))
        description = validator.get_str(mapping, "description", ipath, "value type")
        version = validator.get_version(mapping, ipath, "value type")
        if type_id and base_type in PRIMITIVE_TYPES:
            out.append(
                ValueTypeDef(
                    id=type_id,
                    base_type=base_type,
                    description=description,
                    constraints=dict(constraints),
                    version=version,
                )
            )
    return sorted(out, key=lambda t: t.id)


def build_struct_types(
    validator: Validator, value: Any
) -> tuple[list[StructTypeDef], dict[str, list[tuple[str, Path]]]]:
    """Validate ``struct_types[]``; returns defs plus field type refs for cycle checks."""
    refs: dict[str, list[tuple[str, Path]]] = {}
    if value is None:
        return [], refs
    path: Path = ("struct_types",)
    items = validator.expect_list(value, path, "'struct_types'")
    if items is None:
        return [], refs
    out: list[StructTypeDef] = []
    for index, raw in enumerate(items):
        ipath = (*path, index)
        mapping = validator.expect_mapping(raw, ipath, "struct type")
        if mapping is None:
            continue
        validator.check_keys(
            mapping,
            ipath,
            {"id", "fields", "description", "version"},
            {"id", "fields"},
            "struct type",
        )
        struct_id = validator.get_id(mapping, ipath, "struct type", register="struct_types")
        fields_raw = validator.expect_list(mapping.get("fields"), (*ipath, "fields"), "fields")
        fields = _build_struct_fields(validator, struct_id, fields_raw, (*ipath, "fields"), refs)
        if struct_id and fields_raw is not None and not fields_raw:
            validator.error(
                (*ipath, "fields"),
                "struct type 'fields' must not be empty",
                "Declare at least one field.",
            )
        description = validator.get_str(mapping, "description", ipath, "struct type")
        version = validator.get_version(mapping, ipath, "struct type")
        if struct_id and fields:
            out.append(
                StructTypeDef(
                    id=struct_id,
                    fields=tuple(fields),
                    description=description,
                    version=version,
                )
            )
    return sorted(out, key=lambda t: t.id), refs


def _build_struct_fields(
    validator: Validator,
    struct_id: str,
    items: list[Any] | None,
    path: Path,
    refs: dict[str, list[tuple[str, Path]]],
) -> list[StructFieldDef]:
    """Validate one struct type's field list (declaration order preserved)."""
    if items is None:
        return []
    out: list[StructFieldDef] = []
    seen: set[str] = set()
    for index, raw in enumerate(items):
        fpath = (*path, index)
        mapping = validator.expect_mapping(raw, fpath, "struct field")
        if mapping is None:
            continue
        validator.check_keys(
            mapping,
            fpath,
            {"id", "type", "required", "description"},
            {"id", "type"},
            "struct field",
        )
        field_id = validator.get_id(mapping, fpath, "struct field")
        if field_id and field_id in seen:
            validator.error(
                (*fpath, "id"),
                f"field id {field_id!r} is declared twice in this struct",
                "Field ids must be unique within a struct.",
            )
            field_id = ""
        if field_id:
            seen.add(field_id)
        type_str = validator.get_str(mapping, "type", fpath, "struct field", required=True)
        if type_str:
            validator.queue_type(
                type_str, (*fpath, "type"), f"field '{field_id or index}'", allow_enum=False
            )
            if struct_id:
                refs.setdefault(struct_id, []).append((type_str, (*fpath, "type")))
        required = validator.get_bool(mapping, "required", fpath, "struct field")
        description = validator.get_str(mapping, "description", fpath, "struct field")
        if field_id and type_str:
            out.append(
                StructFieldDef(
                    id=field_id,
                    type=type_str,
                    required=required,
                    description=description,
                )
            )
    return out
