"""ODL v1 schema validator — structural and referential, all-or-nothing.

``validate_document`` turns strict YAML data (see :mod:`apps.ontology.odl.loader`)
into a :class:`~apps.ontology.odl.document.OntologyPackage`, or raises
:class:`~apps.ontology.odl.errors.OdlValidationError` carrying **every**
violation with a JSON-pointer location, source line/column and remediation
text. Validation is all-or-nothing: one error means nothing is applied.

Rules enforced (ADR-007 §"Validation rules"):

* unknown top-level keys and unknown element keys are errors (fail-closed);
* element ids are stable slugs, globally unique within the package and not
  shadowing primitive type names;
* referential integrity: link endpoints, interface members, action targets,
  criteria/effect/undo field references and every property/field ``type``
  reference must resolve inside the package;
* every object type declares ``identity`` naming exactly one of its own
  properties (the runtime store keeps a single ``primary_key_column``);
* property ``type`` may be a primitive, a ``value_types``/``struct_types``
  reference, or ``enum`` with an ``enum_values`` validation rule;
* struct reference graphs must be acyclic and interface contracts must hold
  for every declared member;
* action ids are ``<object_type_id>.<verb>`` and their criteria/effects/undo
  blocks use the runtime rule vocabulary (see :mod:`apps.ontology.odl.rules`);
* the ``ontology`` header version is well-formed semver.

What v1 **rejects** (rather than silently ignores — PD-1): YAML anchors and
aliases, ``functions``/``policies`` sections, ``computed`` property types,
``effects`` and ``security`` blocks on actions, ``undo.strategy`` (no runtime
implementation), ``metadata`` bags on elements without a metadata column,
``display`` render hints, and ``many-to-one`` cardinality (express it as
``one-to-many`` with ``from``/``to`` swapped and ``inverse_name`` set).
"""

from __future__ import annotations

import re
from typing import TYPE_CHECKING, Any

from apps.ontology.odl.document import (
    PRIMITIVE_TYPES,
    VALIDATION_KEYS,
    StructTypeDef,
    ValueTypeDef,
)
from apps.ontology.odl.errors import ErrorDetail, ErrorList, OdlValidationError
from apps.ontology.odl.loader import Path, SourceMap, load_yaml_document

if TYPE_CHECKING:
    from apps.ontology.odl.document import (
        InterfaceDef,
        ObjectTypeDef,
        OntologyHeader,
        OntologyPackage,
    )

#: Element/property ids: an ASCII letter followed by letters, digits or
#: underscores. Ids double as runtime row names, so no dots or dashes.
ID_PATTERN = re.compile(r"^[A-Za-z][A-Za-z0-9_]*$")

#: Package version: strict ``MAJOR.MINOR.PATCH`` semver (optional pre/build).
SEMVER_PATTERN = re.compile(
    r"^(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)"
    r"(?:-[0-9A-Za-z.-]+)?(?:\+[0-9A-Za-z.-]+)?$"
)

_ROOT_KEYS = frozenset(
    {
        "ontology",
        "value_types",
        "struct_types",
        "object_types",
        "link_types",
        "interfaces",
        "action_types",
    }
)

_REJECTED_ROOT_KEYS = {
    "functions": "'functions' is not loadable in ODL v1 (Function support lands with "
    "the computed-property work); remove the section or use a later ODL version.",
    "policies": "'policies' is not loadable in ODL v1 (governance policy models are "
    "compiled in the ADR-006 workstream); remove the section.",
}

#: name -> (kind, base_type) for every valid value/struct type in the package.
TypeIndex = dict[str, tuple[str, str]]


class Validator:
    """Accumulates every schema violation while building the package."""

    def __init__(self, data: Any, sourcemap: SourceMap, filename: str) -> None:
        self.data = data
        self.sourcemap = sourcemap
        self.filename = filename
        self.errors: ErrorList = []
        # id -> section name, registered as soon as an id validates, so a
        # reference to a broken element reports once instead of cascading.
        self.declared_ids: dict[str, str] = {}
        self.id_paths: dict[str, Path] = {}
        self.prop_ids_by_type: dict[str, set[str]] = {}
        # (path, type string, human context, bare enum allowed?)
        self.pending_types: list[tuple[Path, str, str, bool]] = []
        self.type_index: TypeIndex = {}

    # -- error plumbing ---------------------------------------------------

    def error(self, path: Path, message: str, remediation: str = "") -> None:
        located = self.sourcemap.locate(path)
        line, column = located if located is not None else (None, None)
        self.errors.append(
            ErrorDetail(
                pointer=SourceMap.pointer(path),
                message=message,
                remediation=remediation,
                line=line,
                column=column,
            )
        )

    # -- shared key/scalar checks ----------------------------------------

    def check_keys(
        self,
        mapping: dict[str, Any],
        path: Path,
        allowed: set[str],
        required: set[str],
        what: str,
        unknown_remediations: dict[str, str] | None = None,
    ) -> None:
        for key in sorted(required - set(mapping)):
            self.error(
                path,
                f"{what} is missing required key '{key}'",
                f"Add '{key}:' to this {what}.",
            )
        for key in sorted(set(mapping) - allowed):
            remediation = "ODL v1 rejects unknown keys; remove it or use a later ODL version."
            if unknown_remediations and key in unknown_remediations:
                remediation = unknown_remediations[key]
            self.error(
                (*path, key),
                f"unknown key '{key}' in {what}",
                remediation,
            )

    def expect_mapping(self, value: Any, path: Path, what: str) -> dict[str, Any] | None:
        if value is None:
            self.error(path, f"{what} must be a mapping, got empty", f"Give {what} its keys.")
            return None
        if not isinstance(value, dict):
            self.error(path, f"{what} must be a mapping", f"Rewrite {what} as 'key: value' lines.")
            return None
        return value

    def expect_list(self, value: Any, path: Path, what: str) -> list[Any] | None:
        if value is None:
            self.error(path, f"{what} must be a list, got empty", f"Give {what} a '- ' item list.")
            return None
        if not isinstance(value, list):
            self.error(path, f"{what} must be a list", f"Rewrite {what} as '- ' items.")
            return None
        return value

    def get_str(
        self,
        mapping: dict[str, Any],
        key: str,
        path: Path,
        what: str,
        *,
        required: bool = False,
        default: str = "",
    ) -> str:
        value = mapping.get(key)
        if value is None:
            if required:
                self.error(
                    (*path, key),
                    f"{what} requires '{key}'",
                    f"Add a value for '{key}'.",
                )
            return default
        if not isinstance(value, str):
            self.error(
                (*path, key),
                f"{what} '{key}' must be a string",
                "Quote the value if YAML resolved it to another type.",
            )
            return default
        if required and value == "":
            self.error((*path, key), f"{what} '{key}' must not be empty", "Give it a value.")
            return default
        return value

    def get_bool(self, mapping: dict[str, Any], key: str, path: Path, what: str) -> bool:
        value = mapping.get(key)
        if value is None:
            return False
        if not isinstance(value, bool):
            self.error(
                (*path, key), f"{what} '{key}' must be true or false", "Use 'true' or 'false'."
            )
            return False
        return value

    def get_version(self, mapping: dict[str, Any], path: Path, what: str) -> int:
        value = mapping.get("version")
        if value is None:
            return 1
        if isinstance(value, bool) or not isinstance(value, int) or value < 1:
            self.error(
                (*path, "version"),
                f"{what} 'version' must be an integer >= 1",
                "Use a positive integer schema version.",
            )
            return 1
        return value

    def get_id(
        self,
        mapping: dict[str, Any],
        path: Path,
        what: str,
        *,
        register: str = "",
    ) -> str:
        """Validate the ``id`` key; optionally register it for uniqueness."""
        raw = self.get_str(mapping, "id", path, what, required=True)
        if not raw:
            return ""
        if not ID_PATTERN.fullmatch(raw):
            self.error(
                (*path, "id"),
                f"{what} id {raw!r} is not a valid slug",
                "Ids match [A-Za-z][A-Za-z0-9_]* (they become runtime row names).",
            )
            return ""
        if register:
            self.register_id(raw, register, (*path, "id"), path)
        return raw

    def register_id(self, element_id: str, section: str, id_path: Path, elem_path: Path) -> None:
        if element_id in PRIMITIVE_TYPES:
            self.error(
                id_path,
                f"id {element_id!r} shadows a primitive type name",
                "Rename it; primitive names are reserved so type references stay unambiguous.",
            )
            return
        if element_id in self.declared_ids:
            first = self.sourcemap.locate(self.id_paths[element_id])
            where = f" (first declared at line {first[0]})" if first else ""
            self.error(
                id_path,
                f"id {element_id!r} is already declared in {self.declared_ids[element_id]}{where}",
                "Ids are the package-wide merge keys and must be unique.",
            )
            return
        self.declared_ids[element_id] = section
        self.id_paths[element_id] = id_path
        if section in ("object_types",):
            self.prop_ids_by_type.setdefault(element_id, set())

    # -- shared value checks ---------------------------------------------

    def check_constraints(self, value: Any, path: Path, what: str) -> dict[str, Any]:
        """Validate a validation/constraint mapping; returns it (or {})."""
        if value is None:
            return {}
        mapping = self.expect_mapping(value, path, what)
        if mapping is None:
            return {}
        for key in sorted(set(mapping) - VALIDATION_KEYS):
            self.error(
                (*path, key),
                f"unknown {what} key {key!r}",
                "Supported keys: " + ", ".join(sorted(VALIDATION_KEYS)) + ".",
            )
        rule = mapping.get("regex")
        if rule is not None:
            if not isinstance(rule, str):
                self.error(
                    (*path, "regex"), f"{what} 'regex' must be a string", "Quote the pattern."
                )
            else:
                try:
                    re.compile(rule)
                except re.error as exc:
                    self.error(
                        (*path, "regex"),
                        f"{what} 'regex' does not compile: {exc}",
                        "Fix the regular expression.",
                    )
        for key in ("min", "max"):
            if key in mapping and (
                isinstance(mapping[key], bool) or not isinstance(mapping[key], (int, float))
            ):
                self.error((*path, key), f"{what} '{key}' must be a number", "Use a numeric bound.")
        for key in ("min_length", "max_length"):
            if key in mapping and (
                isinstance(mapping[key], bool)
                or not isinstance(mapping[key], int)
                or mapping[key] < 0
            ):
                self.error(
                    (*path, key),
                    f"{what} '{key}' must be an integer >= 0",
                    "Use a non-negative length bound.",
                )
        if "enum_values" in mapping:
            values = mapping["enum_values"]
            if (
                not isinstance(values, list)
                or not values
                or not all(isinstance(v, (str, int, float, bool)) for v in values)
            ):
                self.error(
                    (*path, "enum_values"),
                    f"{what} 'enum_values' must be a non-empty list of scalars",
                    "List the allowed values.",
                )
        return mapping

    def check_enum_needs_values(
        self, type_str: str, validation: dict[str, Any], path: Path
    ) -> None:
        if type_str == "enum" and not validation.get("enum_values"):
            self.error(
                path,
                "type 'enum' requires an 'enum_values' validation rule",
                "Add validation: {enum_values: [...]} or use a value type.",
            )

    def queue_type(self, type_str: str, path: Path, where: str, *, allow_enum: bool) -> None:
        """Record a type reference for the final resolution phase."""
        if not isinstance(type_str, str) or type_str == "":
            self.error(path, f"{where} type must be a non-empty string", "Name a type.")
            return
        if type_str == "enum" and not allow_enum:
            self.error(
                path,
                f"{where} cannot use bare 'enum' (there is no validation slot here)",
                "Wrap the enum in a value_types entry with enum_values and reference it.",
            )
            return
        self.pending_types.append((path, type_str, where, allow_enum))


# ---------------------------------------------------------------------------
# Final cross-reference phase
# ---------------------------------------------------------------------------


def build_type_index(
    validator: Validator,
    value_types: list[ValueTypeDef],
    struct_types: list[StructTypeDef],
) -> TypeIndex:
    """name -> (kind, base_type) for every valid value/struct type."""
    index: TypeIndex = {}
    for value_type in value_types:
        index[value_type.id] = ("value_type", value_type.base_type)
    for struct_type in struct_types:
        index[struct_type.id] = ("struct_type", "struct")
    validator.type_index = index
    return index


def resolve_type_string(
    validator: Validator, type_str: str, path: Path, where: str
) -> tuple[str, str] | None:
    """Resolve one queued type reference; ``None`` on failure (already reported)."""
    if type_str in PRIMITIVE_TYPES:
        return ("primitive", type_str)
    resolved = validator.type_index.get(type_str)
    if resolved is None:
        if type_str in validator.declared_ids:
            validator.error(
                path,
                f"{where} type {type_str!r} is declared under "
                f"{validator.declared_ids[type_str]} but its definition failed validation",
                "Fix that definition first; this reference then resolves.",
            )
            return None
        known = ", ".join(sorted(PRIMITIVE_TYPES | set(validator.type_index)))
        validator.error(
            path,
            f"{where} type {type_str!r} does not resolve to a primitive, value type or struct type",
            f"Declare it under value_types/struct_types or use one of: {known}.",
        )
        return None
    return resolved


def resolve_pending_types(validator: Validator) -> None:
    for path, type_str, where, _allow_enum in validator.pending_types:
        resolve_type_string(validator, type_str, path, where)


def check_struct_cycles(
    validator: Validator,
    struct_types: list[StructTypeDef],
    refs: dict[str, list[tuple[str, Path]]],
) -> None:
    """Reject self-referential or mutually recursive struct definitions."""
    graph: dict[str, list[str]] = {t.id: [] for t in struct_types}
    ref_paths: dict[tuple[str, str], Path] = {}
    struct_ids = set(graph)
    for struct_id, entries in refs.items():
        for type_str, ref_path in entries:
            if type_str in struct_ids:
                graph[struct_id].append(type_str)
                ref_paths[(struct_id, type_str)] = ref_path
    state: dict[str, int] = {}

    def visit(node: str, stack: list[str]) -> None:
        state[node] = 1
        for target in graph[node]:
            if state.get(target) == 1:
                cycle = (
                    stack[stack.index(target) :] + [target] if target in stack else [node, target]
                )
                validator.error(
                    ref_paths.get((node, target), ()),
                    "struct reference cycle: " + " -> ".join(cycle),
                    "Struct types must nest finitely; break the cycle.",
                )
            elif state.get(target) is None:
                visit(target, stack + [target])
        state[node] = 2

    for struct_id in graph:
        if state.get(struct_id) is None:
            visit(struct_id, [struct_id])


# ---------------------------------------------------------------------------
# Public entry points
# ---------------------------------------------------------------------------


def validate_document(data: Any, sourcemap: SourceMap, filename: str) -> OntologyPackage:
    """Validate loaded YAML *data* into an :class:`OntologyPackage`.

    Raises:
        OdlValidationError: with every violation, when the data is not
            valid ODL v1.
    """
    from apps.ontology.odl.document import OntologyPackage
    from apps.ontology.odl.schema_actions import build_action_types
    from apps.ontology.odl.schema_objects import (
        build_interfaces,
        build_link_types,
        build_object_types,
        build_struct_types,
        build_value_types,
    )

    validator = Validator(data, sourcemap, filename)
    if not isinstance(data, dict):
        validator.error(
            (), "root of an ODL document must be a mapping", "Wrap content in top-level keys."
        )
        raise OdlValidationError(validator.errors, filename=filename)
    for key in sorted(set(data) - _ROOT_KEYS):
        remediation = _REJECTED_ROOT_KEYS.get(
            key, "ODL v1 rejects unknown top-level keys; remove it or use a later ODL version."
        )
        validator.error((key,), f"unknown top-level key {key!r}", remediation)
    if "ontology" not in data:
        validator.error(
            ("ontology",),
            "missing required 'ontology' header",
            "Add an 'ontology:' header with id and version.",
        )
        # Placeholder (errors abort below); no cascade of header-field errors.
        header = _build_header(validator, {"id": "invalid", "version": "0.0.0"})
    else:
        header = _build_header(validator, data["ontology"])
    value_types = build_value_types(validator, data.get("value_types"))
    struct_types, struct_refs = build_struct_types(validator, data.get("struct_types"))
    build_type_index(validator, value_types, struct_types)
    object_types = build_object_types(validator, data.get("object_types"))
    link_types = build_link_types(validator, data.get("link_types"))
    interfaces, interface_paths = build_interfaces(validator, data.get("interfaces"))
    action_types = build_action_types(validator, data.get("action_types"))
    resolve_pending_types(validator)
    check_struct_cycles(validator, struct_types, struct_refs)
    _check_interface_conformance(validator, interfaces, object_types, interface_paths)

    if validator.errors:
        raise OdlValidationError(validator.errors, filename=filename)
    return OntologyPackage(
        header=header,
        value_types=tuple(value_types),
        struct_types=tuple(struct_types),
        object_types=tuple(object_types),
        link_types=tuple(link_types),
        interfaces=tuple(interfaces),
        action_types=tuple(action_types),
    )


def _build_header(validator: Validator, value: Any) -> OntologyHeader:
    from apps.ontology.odl.document import OntologyHeader

    path: Path = ("ontology",)
    mapping = validator.expect_mapping(value, path, "'ontology' header")
    if mapping is None:
        return OntologyHeader(id="invalid", version="0.0.0")
    validator.check_keys(
        mapping,
        path,
        {"id", "version", "description", "markings"},
        {"id", "version"},
        "'ontology' header",
    )
    header_id = validator.get_str(mapping, "id", path, "'ontology' header", required=True)
    if header_id and not ID_PATTERN.fullmatch(header_id):
        validator.error(
            (*path, "id"),
            f"package id {header_id!r} is not a valid slug",
            "Package ids match [A-Za-z][A-Za-z0-9_]*.",
        )
        header_id = ""
    version = validator.get_str(mapping, "version", path, "'ontology' header", required=True)
    if version and not SEMVER_PATTERN.fullmatch(version):
        validator.error(
            (*path, "version"),
            f"package version {version!r} is not MAJOR.MINOR.PATCH semver",
            'Use e.g. "1.0.0" (quote it — unquoted 1.0 is a YAML number).',
        )
        version = ""
    description = validator.get_str(mapping, "description", path, "'ontology' header")
    markings: list[str] = []
    raw_markings = mapping.get("markings")
    if raw_markings is not None:
        entries = validator.expect_list(raw_markings, (*path, "markings"), "'markings'")
        if entries is not None:
            for index, marking in enumerate(entries):
                mpath = (*path, "markings", index)
                if not isinstance(marking, str) or not ID_PATTERN.fullmatch(marking):
                    validator.error(
                        mpath,
                        f"marking {marking!r} is not a valid slug",
                        "Markings name slots of the ADR-006 lattice and must be slugs.",
                    )
                else:
                    markings.append(marking)
    return OntologyHeader(
        id=header_id or "invalid",
        version=version or "0.0.0",
        description=description,
        markings=tuple(sorted(set(markings))),
    )


def _check_interface_conformance(
    validator: Validator,
    interfaces: list[InterfaceDef],
    object_types: list[ObjectTypeDef],
    interface_paths: dict[str, Path],
) -> None:
    """Every member must satisfy the interface's property contract."""
    by_id = {t.id: t for t in object_types}

    def compatible(interface_type: str, member_type: str) -> bool:
        if interface_type == member_type:
            return True
        left = validator.type_index.get(interface_type)
        right = validator.type_index.get(member_type)
        if interface_type in PRIMITIVE_TYPES:
            left = ("primitive", interface_type)
        if member_type in PRIMITIVE_TYPES:
            right = ("primitive", member_type)
        return left is not None and right is not None and left[1] == right[1]

    for interface in interfaces:
        interface_path = interface_paths.get(interface.id, ("interfaces",))
        for member_id in interface.members:
            member = by_id.get(member_id)
            if member is None:
                continue  # unresolved member already reported
            member_types = {p.id: p.type for p in member.properties}
            for prop in interface.required_properties:
                member_type = member_types.get(prop.id)
                if member_type is None:
                    validator.error(
                        interface_path,
                        f"member {member_id!r} of interface {interface.id!r} does not "
                        f"declare required property {prop.id!r}",
                        "Add the property to the member object type or drop it from the contract.",
                    )
                elif not compatible(prop.type, member_type):
                    validator.error(
                        interface_path,
                        f"member {member_id!r} property {prop.id!r} has type "
                        f"{member_type!r}, incompatible with interface type {prop.type!r}",
                        "Align the property types (or use a value type with the same base).",
                    )
            for prop in interface.optional_properties:
                member_type = member_types.get(prop.id)
                if member_type is not None and not compatible(prop.type, member_type):
                    validator.error(
                        interface_path,
                        f"member {member_id!r} property {prop.id!r} has type "
                        f"{member_type!r}, incompatible with interface type {prop.type!r}",
                        "Align the property types (or use a value type with the same base).",
                    )


def parse_odl(source: str, *, filename: str = "<string>") -> OntologyPackage:
    """Parse and validate ODL source text into an :class:`OntologyPackage`.

    Raises:
        OdlParseError: when the source is not valid strict YAML.
        OdlValidationError: when the document violates the ODL v1 schema.
    """
    data, sourcemap = load_yaml_document(source, filename=filename)
    return validate_document(data, sourcemap, filename)


def parse_odl_file(path: str) -> OntologyPackage:
    """Parse and validate an ODL file (UTF-8)."""
    with open(path, encoding="utf-8") as handle:
        return parse_odl(handle.read(), filename=path)


__all__ = [
    "ID_PATTERN",
    "SEMVER_PATTERN",
    "TypeIndex",
    "Validator",
    "build_type_index",
    "check_struct_cycles",
    "parse_odl",
    "parse_odl_file",
    "resolve_pending_types",
    "resolve_type_string",
    "validate_document",
]
