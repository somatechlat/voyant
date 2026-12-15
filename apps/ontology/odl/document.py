"""ODL v1 document model — parsed representation and canonical rendering.

This module defines the typed document model the parser validates into and
the exporter renders from. Every dataclass is plain value-semantic data
(``==`` is field-by-field) so round-trip fidelity is asserted by comparing
parsed documents, independent of YAML spelling.

Canonicalisation rules (applied by :mod:`apps.ontology.odl.schema` at parse
time and mirrored by the ``to_doc`` renderers here):

* section element lists and object-type ``properties`` are sorted by ``id``;
  interface ``members`` are sorted too. Order is not semantic for them.
* struct ``fields``, action ``parameters`` and every criteria/effect rule
  list keep their declaration order (they are stored as ordered JSON lists).
* ``markings`` are sorted and de-duplicated.
* defaults are materialised in the dataclasses (``version=1``,
  ``required=False``, …) and omitted again on render, so ``version: 1`` and
  an absent ``version`` are the same document.
* ``cardinality`` is stored model-native (``one_to_many``) and rendered in the
  ADR-007 spelling (``one-to-many``); the parser accepts both.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

# ---------------------------------------------------------------------------
# Language vocabularies (kept in lock-step with the runtime consumers:
# apps.ontology.validators, apps.ontology.action_handlers)
# ---------------------------------------------------------------------------

#: Property/struct-field value types — exactly :class:`PropertyType` values.
PRIMITIVE_TYPES: frozenset[str] = frozenset(
    {
        "string",
        "integer",
        "float",
        "boolean",
        "date",
        "timestamp",
        "enum",
        "array",
        "map",
        "struct",
        "geopoint",
    }
)

#: Action parameter types — exactly ``_PARAM_TYPE_MAP`` in action_handlers.py.
PARAMETER_TYPES: frozenset[str] = frozenset(
    {"string", "integer", "float", "boolean", "array", "object"}
)

#: Property validation rule keys — exactly ``_RULE_VALIDATORS`` in validators.py.
VALIDATION_KEYS: frozenset[str] = frozenset(
    {"regex", "min", "max", "min_length", "max_length", "enum_values"}
)

#: Link cardinalities — exactly :class:`Cardinality` values (model-native).
CARDINALITIES: frozenset[str] = frozenset(
    {"one_to_one", "one_to_many", "many_to_many"}
)

#: Canonical ADR-007 spelling rendered in exported YAML.
CARDINALITY_RENDER: dict[str, str] = {
    "one_to_one": "one-to-one",
    "one_to_many": "one-to-many",
    "many_to_many": "many-to-many",
}

ACTION_STATUSES: frozenset[str] = frozenset({"draft", "active", "deprecated"})

#: Submission criteria rule types — exactly ``_RULE_HANDLERS`` keys.
CRITERIA_TYPES: frozenset[str] = frozenset(
    {"status_check", "field_exists", "field_value", "permission_check"}
)

#: Side effect types — exactly ``_SIDE_EFFECT_HANDLERS`` keys.
SIDE_EFFECT_TYPES: frozenset[str] = frozenset(
    {"notification", "webhook", "audit_log", "field_update"}
)

#: Undo rule types — exactly ``_UNDO_HANDLERS`` keys.
UNDO_RULE_TYPES: frozenset[str] = frozenset({"status_revert", "field_revert"})

#: Reserved keys inside a property ``metadata`` bag (used for ODL provenance).
RESERVED_METADATA_KEYS: frozenset[str] = frozenset({"description", "$odl"})


def _passthrough(value: Any) -> Any:
    """Copy a JSON value with every mapping's keys recursively sorted.

    Constraint bags, metadata, rule entries and JSON Schemas pass through
    the runtime store verbatim; the database (jsonb) does not preserve key
    order, so canonical rendering sorts these keys to keep round-trips
    byte-identical regardless of storage order.
    """
    if isinstance(value, dict):
        return {key: _passthrough(value[key]) for key in sorted(value)}
    if isinstance(value, list):
        return [_passthrough(item) for item in value]
    return value


# ---------------------------------------------------------------------------
# Document dataclasses
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class OntologyHeader:
    """The ``ontology:`` package header."""

    id: str
    version: str
    description: str = ""
    markings: tuple[str, ...] = ()

    def to_doc(self) -> dict[str, Any]:
        doc: dict[str, Any] = {"id": self.id, "version": self.version}
        if self.description:
            doc["description"] = self.description
        if self.markings:
            doc["markings"] = list(self.markings)
        return doc


@dataclass(frozen=True)
class ValueTypeDef:
    """A reusable domain value constraint (``value_types[]``)."""

    id: str
    base_type: str
    description: str = ""
    constraints: dict[str, Any] = field(default_factory=dict)
    version: int = 1

    def to_doc(self) -> dict[str, Any]:
        doc: dict[str, Any] = {"id": self.id, "base_type": self.base_type}
        if self.description:
            doc["description"] = self.description
        if self.constraints:
            doc["constraints"] = _passthrough(self.constraints)
        if self.version != 1:
            doc["version"] = self.version
        return doc


@dataclass(frozen=True)
class StructFieldDef:
    """One field of a struct type."""

    id: str
    type: str
    required: bool = False
    description: str = ""

    def to_doc(self) -> dict[str, Any]:
        doc: dict[str, Any] = {"id": self.id, "type": self.type}
        if self.required:
            doc["required"] = True
        if self.description:
            doc["description"] = self.description
        return doc


@dataclass(frozen=True)
class StructTypeDef:
    """A nested composite type (``struct_types[]``)."""

    id: str
    fields: tuple[StructFieldDef, ...]
    description: str = ""
    version: int = 1

    def to_doc(self) -> dict[str, Any]:
        doc: dict[str, Any] = {
            "id": self.id,
            "fields": [f.to_doc() for f in self.fields],
        }
        if self.description:
            doc["description"] = self.description
        if self.version != 1:
            doc["version"] = self.version
        return doc


@dataclass(frozen=True)
class PropertyDef:
    """One property of an object type (``object_types[].properties[]``)."""

    id: str
    type: str
    required: bool = False
    default: Any = None
    description: str = ""
    validation: dict[str, Any] = field(default_factory=dict)
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_doc(self) -> dict[str, Any]:
        doc: dict[str, Any] = {"id": self.id, "type": self.type}
        if self.required:
            doc["required"] = True
        if self.default is not None:
            doc["default"] = _passthrough(self.default)
        if self.description:
            doc["description"] = self.description
        if self.validation:
            doc["validation"] = _passthrough(self.validation)
        if self.metadata:
            doc["metadata"] = _passthrough(self.metadata)
        return doc


@dataclass(frozen=True)
class ObjectTypeDef:
    """An object type with its properties (``object_types[]``)."""

    id: str
    identity: tuple[str, ...]
    properties: tuple[PropertyDef, ...]
    description: str = ""
    backing_dataset: str = ""
    version: int = 1

    def to_doc(self) -> dict[str, Any]:
        doc: dict[str, Any] = {
            "id": self.id,
            "identity": list(self.identity),
            "properties": [p.to_doc() for p in self.properties],
        }
        if self.description:
            doc["description"] = self.description
        if self.backing_dataset:
            doc["backing_dataset"] = self.backing_dataset
        if self.version != 1:
            doc["version"] = self.version
        return doc


@dataclass(frozen=True)
class LinkTypeDef:
    """A relationship type between two object types (``link_types[]``).

    Link types carry no element ``version``: the runtime ``LinkType`` store
    has no version column, so a declared version could not persist or
    round-trip. The link grammar rejects the key outright.
    """

    id: str
    from_type: str
    to_type: str
    cardinality: str
    description: str = ""
    inverse_name: str = ""
    properties_schema: dict[str, Any] | None = None

    def to_doc(self) -> dict[str, Any]:
        doc: dict[str, Any] = {
            "id": self.id,
            "from": self.from_type,
            "to": self.to_type,
            "cardinality": CARDINALITY_RENDER[self.cardinality],
        }
        if self.description:
            doc["description"] = self.description
        if self.inverse_name:
            doc["inverse_name"] = self.inverse_name
        if self.properties_schema is not None:
            doc["properties_schema"] = _passthrough(self.properties_schema)
        return doc


@dataclass(frozen=True)
class InterfacePropertyDef:
    """One property slot of an interface contract."""

    id: str
    type: str

    def to_doc(self) -> dict[str, Any]:
        return {"id": self.id, "type": self.type}


@dataclass(frozen=True)
class InterfaceDef:
    """A multi-type contract (``interfaces[]``)."""

    id: str
    members: tuple[str, ...]
    required_properties: tuple[InterfacePropertyDef, ...] = ()
    optional_properties: tuple[InterfacePropertyDef, ...] = ()
    description: str = ""
    version: int = 1

    def to_doc(self) -> dict[str, Any]:
        doc: dict[str, Any] = {
            "id": self.id,
            "members": list(self.members),
            "required_properties": [p.to_doc() for p in self.required_properties],
        }
        if self.optional_properties:
            doc["optional_properties"] = [p.to_doc() for p in self.optional_properties]
        if self.description:
            doc["description"] = self.description
        if self.version != 1:
            doc["version"] = self.version
        return doc


@dataclass(frozen=True)
class ParameterDef:
    """One action parameter."""

    id: str
    type: str
    required: bool = False
    default: Any = None
    description: str = ""

    def to_doc(self) -> dict[str, Any]:
        doc: dict[str, Any] = {"id": self.id, "type": self.type}
        if self.required:
            doc["required"] = True
        if self.default is not None:
            doc["default"] = _passthrough(self.default)
        if self.description:
            doc["description"] = self.description
        return doc


@dataclass(frozen=True)
class ActionTypeDef:
    """A declarative action type (``action_types[]``).

    ``submission_criteria``, ``side_effects`` and ``undo_rules`` hold the
    runtime rule dictionaries consumed verbatim by
    :class:`apps.ontology.action_executor.ActionExecutor`, so an applied
    package is immediately executable.
    """

    id: str
    description: str = ""
    status: str = "draft"
    version: int = 1
    parameters: tuple[ParameterDef, ...] = ()
    submission_criteria: tuple[dict[str, Any], ...] = ()
    side_effects: tuple[dict[str, Any], ...] = ()
    undoable: bool = False
    undo_rules: tuple[dict[str, Any], ...] = ()
    requires_approval: bool = False
    required_permission: str = ""

    @property
    def target(self) -> str:
        """Target object type id, derived from the ``<target>.<verb>`` id."""
        return self.id.split(".", 1)[0]

    @property
    def verb(self) -> str:
        return self.id.split(".", 1)[1]

    def to_doc(self) -> dict[str, Any]:
        doc: dict[str, Any] = {"id": self.id}
        if self.description:
            doc["description"] = self.description
        if self.status != "draft":
            doc["status"] = self.status
        if self.version != 1:
            doc["version"] = self.version
        if self.parameters:
            doc["parameters"] = [p.to_doc() for p in self.parameters]
        if self.submission_criteria:
            doc["submission_criteria"] = [_passthrough(dict(r)) for r in self.submission_criteria]
        if self.side_effects:
            doc["side_effects"] = [_passthrough(dict(r)) for r in self.side_effects]
        if self.undoable:
            doc["undo"] = {"rules": [_passthrough(dict(r)) for r in self.undo_rules]}
        if self.requires_approval:
            doc["approvals"] = {"required": True}
        if self.required_permission:
            doc["required_permission"] = self.required_permission
        return doc


@dataclass(frozen=True)
class OntologyPackage:
    """A fully parsed and validated ODL v1 package."""

    header: OntologyHeader
    value_types: tuple[ValueTypeDef, ...] = ()
    struct_types: tuple[StructTypeDef, ...] = ()
    object_types: tuple[ObjectTypeDef, ...] = ()
    link_types: tuple[LinkTypeDef, ...] = ()
    interfaces: tuple[InterfaceDef, ...] = ()
    action_types: tuple[ActionTypeDef, ...] = ()

    def to_doc(self) -> dict[str, Any]:
        """Render the canonical JSON-mappable document (YAML's machine form)."""
        doc: dict[str, Any] = {"ontology": self.header.to_doc()}
        if self.value_types:
            doc["value_types"] = [t.to_doc() for t in self.value_types]
        if self.struct_types:
            doc["struct_types"] = [t.to_doc() for t in self.struct_types]
        if self.object_types:
            doc["object_types"] = [t.to_doc() for t in self.object_types]
        if self.link_types:
            doc["link_types"] = [t.to_doc() for t in self.link_types]
        if self.interfaces:
            doc["interfaces"] = [t.to_doc() for t in self.interfaces]
        if self.action_types:
            doc["action_types"] = [t.to_doc() for t in self.action_types]
        return doc

    def object_type_by_id(self, type_id: str) -> ObjectTypeDef | None:
        for object_type in self.object_types:
            if object_type.id == type_id:
                return object_type
        return None

    def resolve_type(self, type_str: str) -> tuple[str, str, str] | None:
        """Resolve a property/field ``type`` string.

        Returns ``(kind, base_type, ref)`` where *kind* is ``"primitive"``,
        ``"value_type"`` or ``"struct_type"``, or ``None`` when the string
        resolves to nothing in this package.
        """
        if type_str in PRIMITIVE_TYPES:
            return ("primitive", type_str, "")
        for value_type in self.value_types:
            if value_type.id == type_str:
                return ("value_type", value_type.base_type, type_str)
        for struct_type in self.struct_types:
            if struct_type.id == type_str:
                return ("struct_type", "struct", type_str)
        return None


__all__ = [
    "ACTION_STATUSES",
    "CARDINALITIES",
    "CARDINALITY_RENDER",
    "CRITERIA_TYPES",
    "PARAMETER_TYPES",
    "PRIMITIVE_TYPES",
    "RESERVED_METADATA_KEYS",
    "SIDE_EFFECT_TYPES",
    "UNDO_RULE_TYPES",
    "VALIDATION_KEYS",
    "ActionTypeDef",
    "InterfaceDef",
    "InterfacePropertyDef",
    "LinkTypeDef",
    "ObjectTypeDef",
    "OntologyHeader",
    "OntologyPackage",
    "ParameterDef",
    "PropertyDef",
    "StructFieldDef",
    "StructTypeDef",
    "ValueTypeDef",
]
