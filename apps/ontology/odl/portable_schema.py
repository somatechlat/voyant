"""Portable-export schema mapping — the Voyant ontology vocabulary and graphs.

This module is the single source of truth for how ODL v1 concepts map onto
standard semantic-web vocabulary: the namespace, the IRI slots, the
ODL-property-type -> OWL-range table, the ``voyant:`` annotation vocabulary,
and the JSON-LD 1.1 ``@graph`` construction. The serialisers (OWL RDF/XML,
JSON-LD text, OSI bundle) live in
:mod:`apps.ontology.odl.export_portable` and the REST surface in
:mod:`apps.ontology.odl.api_portable`.

Namespace
---------

``VOYANT_NS`` is the documented Voyant ontology namespace
``https://voyant.example/ontology#``. Every exported element gets a stable
IRI derived from its ODL id inside a per-kind slot (slots keep elements of
different kinds collision-free even when their ODL ids coincide, since ODL
ids are only unique within their section):

======================================  ======================================
ODL element                             IRI
======================================  ======================================
``ontology`` header                     ``{VOYANT_NS}ontology/{id}``
object type                             ``{VOYANT_NS}type/{id}``
interface                               ``{VOYANT_NS}interface/{id}``
struct type                             ``{VOYANT_NS}struct/{id}``
value type                              ``{VOYANT_NS}valuetype/{id}``
link type (``owl:ObjectProperty``)      ``{VOYANT_NS}link/{id}``
link inverse property                   ``{VOYANT_NS}inverse/{id}``
property / struct field                 ``{VOYANT_NS}prop/{owner}/{id}``
action type (``owl:NamedIndividual``)   ``{VOYANT_NS}action/{id}``
======================================  ======================================

IRIs are tenant-neutral: nothing in a portable export ever references a
tenant id. Identity of the document itself is the ODL package header
(``id`` + ``version``), exactly like the canonical ODL file.

ODL property type -> OWL range mapping (``ODL_TYPE_RANGES``)
------------------------------------------------------------

==============  =================  ===========================================
ODL type        OWL range          Notes
==============  =================  ===========================================
``string``      ``xsd:string``
``integer``     ``xsd:integer``
``float``       ``xsd:double``
``boolean``     ``xsd:boolean``
``date``        ``xsd:date``
``timestamp``   ``xsd:dateTime``   ODL ``timestamp`` is the datetime concept
``enum``        ``xsd:string``     allowed values exported as the
                                   ``voyant:enumValues`` annotation (see below)
``array``       ``voyant:JsonLiteral``  documented opaque type
``map``         ``voyant:JsonLiteral``  documented opaque type
``struct``      ``voyant:JsonLiteral``  documented opaque type
``geopoint``    ``voyant:JsonLiteral``  documented opaque type
==============  =================  ===========================================

ODL v1 has no ``decimal``, ``datetime`` or ``json`` primitives (see
``PRIMITIVE_TYPES`` in :mod:`apps.ontology.odl.document`); the table above
covers the real vocabulary and ``ODL_TYPE_RANGES`` is asserted to cover it
exactly at import time and in the tests. ``voyant:JsonLiteral`` is declared
as an ``rdfs:Datatype`` in every OWL export and documents values that ODL
carries as canonical JSON literals; it is deliberately an **opaque documented
type**, not an ``owl:AnnotationProperty``, so array/map/struct/geopoint
properties keep real ``owl:DatatypeProperty`` semantics (domain, identity,
requiredness) instead of degrading to annotations.

Constraint rendering — documented choices
-----------------------------------------

* ``enum`` value sets, value-type constraints (``regex``, ``min``, ``max``, …)
  and struct composition are exported as **annotations**
  (``voyant:enumValues``, ``voyant:constraints``, ``voyant:typeRef``, …), not
  as ``owl:Restriction`` / ``owl:oneOf`` facets: OWL 2 DL only supports XSD
  facets on built-in datatypes, and ODL constraints are enforced by the
  runtime validators either way. Annotations keep the export lossless and
  round-trippable without pretending to be DL reasoning rules.
* Object-type ``identity`` becomes ``owl:FunctionalProperty`` on the identity
  property plus ``voyant:identityKey``/``voyant:identityProperty`` annotations.
* Link cardinality is exported as structural property characteristics:
  ``one-to-one`` -> functional + inverse-functional, ``one-to-many`` ->
  inverse-functional, ``many-to-many`` -> neither, plus the exact ADR-007
  spelling in the ``voyant:cardinality`` annotation.
* ODL v1 has no class inheritance; interface conformance is exported as
  ``rdfs:subClassOf`` from every member class to the interface class (the
  interface is the named supertype contract).
* Action types are exported as ``owl:NamedIndividual``s of the vocabulary
  class ``voyant:ActionType`` — they are registry entries, not classes — with
  their runtime rule bags as canonical-JSON annotations and
  ``voyant:actionTarget`` pointing at the target object-type class.

Determinism
-----------

Every mapping here is order-stable: element order follows the canonical ODL
order (re-parse canonicalisation), annotation keys are sorted, constraint
bags are canonical JSON (sorted keys, compact). The same document therefore
produces the same graph, the same RDF/XML and the same JSON-LD bytes.
"""

from __future__ import annotations

import json
from typing import Any

from apps.ontology.odl.document import (
    CARDINALITY_RENDER,
    PRIMITIVE_TYPES,
    ActionTypeDef,
    InterfaceDef,
    LinkTypeDef,
    OntologyPackage,
    PropertyDef,
    StructFieldDef,
)
from apps.ontology.odl.errors import OdlExportError

# ---------------------------------------------------------------------------
# Standard namespaces
# ---------------------------------------------------------------------------

RDF_NS = "http://www.w3.org/1999/02/22-rdf-syntax-ns#"
RDFS_NS = "http://www.w3.org/2000/01/rdf-schema#"
OWL_NS = "http://www.w3.org/2002/07/owl#"
XSD_NS = "http://www.w3.org/2001/XMLSchema#"

#: The documented Voyant ontology namespace.
VOYANT_NS = "https://voyant.example/ontology#"

RDF = f"{{{RDF_NS}}}"  # Clark-notation prefix used by xml.etree
RDFS = f"{{{RDFS_NS}}}"
OWL = f"{{{OWL_NS}}}"

# XSD datatypes used as property ranges.
XSD_STRING = XSD_NS + "string"
XSD_INTEGER = XSD_NS + "integer"
XSD_DOUBLE = XSD_NS + "double"
XSD_BOOLEAN = XSD_NS + "boolean"
XSD_DATE = XSD_NS + "date"
XSD_DATETIME = XSD_NS + "dateTime"

#: The documented opaque type for values ODL carries as canonical JSON
#: literals (``array``, ``map``, ``struct`` and ``geopoint`` properties).
JSON_LITERAL = VOYANT_NS + "JsonLiteral"

#: ODL types rendered as opaque JSON literals (documented above).
OPAQUE_JSON_TYPES: frozenset[str] = frozenset({"array", "map", "struct", "geopoint"})

#: Complete ODL primitive type -> OWL range mapping. Covers
#: :data:`~apps.ontology.odl.document.PRIMITIVE_TYPES` exactly — asserted at
#: import time and by the type-mapping tests.
ODL_TYPE_RANGES: dict[str, str] = {
    "string": XSD_STRING,
    "integer": XSD_INTEGER,
    "float": XSD_DOUBLE,
    "boolean": XSD_BOOLEAN,
    "date": XSD_DATE,
    "timestamp": XSD_DATETIME,
    "enum": XSD_STRING,
    "array": JSON_LITERAL,
    "map": JSON_LITERAL,
    "struct": JSON_LITERAL,
    "geopoint": JSON_LITERAL,
}

# ---------------------------------------------------------------------------
# Annotation vocabulary (declared in every OWL export, sorted by name)
# ---------------------------------------------------------------------------

#: ``voyant:`` annotation/object property local names, with their kind.
VOCABULARY_PROPERTIES: dict[str, str] = {
    "actionTarget": "object",  # owl:ObjectProperty (action -> class)
    "backingDataset": "annotation",
    "baseType": "annotation",
    "cardinality": "annotation",
    "constraints": "annotation",
    "defaultValue": "annotation",
    "enumValues": "annotation",
    "identityKey": "annotation",
    "identityProperty": "annotation",
    "inverseName": "annotation",
    "marking": "annotation",
    "metadata": "annotation",
    "odlType": "annotation",
    "odlVersion": "annotation",
    "optionalProperties": "annotation",
    "parameters": "annotation",
    "propertiesSchema": "annotation",
    "required": "annotation",
    "requiredPermission": "annotation",
    "requiredProperties": "annotation",
    "requiresApproval": "annotation",
    "sideEffects": "annotation",
    "status": "annotation",
    "submissionCriteria": "annotation",
    "typeRef": "annotation",
    "undoRules": "annotation",
    "undoable": "annotation",
    "validation": "annotation",
}

#: The vocabulary class every action type individual instantiates.
ACTION_TYPE_CLASS = VOYANT_NS + "ActionType"

#: ODL language version stamped on every export (``voyant:odlVersion``).
ODL_LANGUAGE_VERSION = "1"

if set(ODL_TYPE_RANGES) != set(PRIMITIVE_TYPES):  # pragma: no cover - import gate
    raise RuntimeError(
        "ODL_TYPE_RANGES must cover the ODL v1 primitive vocabulary exactly; "
        "update the documented mapping table above when the vocabulary changes."
    )


# ---------------------------------------------------------------------------
# IRI slots
# ---------------------------------------------------------------------------


def ontology_iri(package_id: str) -> str:
    return f"{VOYANT_NS}ontology/{package_id}"


def class_iri(type_id: str) -> str:
    return f"{VOYANT_NS}type/{type_id}"


def interface_iri(interface_id: str) -> str:
    return f"{VOYANT_NS}interface/{interface_id}"


def struct_iri(struct_id: str) -> str:
    return f"{VOYANT_NS}struct/{struct_id}"


def value_type_iri(value_type_id: str) -> str:
    return f"{VOYANT_NS}valuetype/{value_type_id}"


def link_iri(link_id: str) -> str:
    return f"{VOYANT_NS}link/{link_id}"


def link_inverse_iri(link_id: str) -> str:
    return f"{VOYANT_NS}inverse/{link_id}"


def prop_iri(owner_id: str, prop_id: str) -> str:
    """Property/field IRI; *owner* is the declaring object/struct type id.

    The ``/`` separator cannot appear in ODL slugs, so the slot is
    collision-free by construction.
    """
    return f"{VOYANT_NS}prop/{owner_id}/{prop_id}"


def action_iri(action_id: str) -> str:
    return f"{VOYANT_NS}action/{action_id}"


# ---------------------------------------------------------------------------
# Deterministic literal helpers
# ---------------------------------------------------------------------------


def canonical_json(value: Any) -> str:
    """Render a JSON value as canonical text (sorted keys, compact).

    Used everywhere a JSON bag (validation rules, metadata, rule lists) is
    exported as a single literal, so equal values always produce
    byte-identical text.
    """
    return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def jsonld_context() -> dict[str, Any]:
    """The JSON-LD 1.1 ``@context`` mapping the Voyant + standard vocabulary.

    Graph nodes use compact IRIs (``owl:Class``, ``rdfs:subClassOf``,
    ``voyant:cardinality``, …) which this context expands; ``@id`` values are
    full IRIs so node identity is explicit.
    """
    context: dict[str, Any] = {
        "rdf": RDF_NS,
        "rdfs": RDFS_NS,
        "owl": OWL_NS,
        "xsd": XSD_NS,
        "voyant": VOYANT_NS,
        "Class": OWL_NS + "Class",
        "Datatype": OWL_NS + "Datatype",
        "DatatypeProperty": OWL_NS + "DatatypeProperty",
        "NamedIndividual": OWL_NS + "NamedIndividual",
        "ObjectProperty": OWL_NS + "ObjectProperty",
        "Ontology": OWL_NS + "Ontology",
        "AnnotationProperty": OWL_NS + "AnnotationProperty",
    }
    return dict(sorted(context.items()))


# ---------------------------------------------------------------------------
# Element -> annotation/term mapping (shared by the OWL and JSON-LD renderers)
# ---------------------------------------------------------------------------


def resolve_range(package: OntologyPackage, owner: str, type_str: str) -> tuple[str, str, str]:
    """Resolve a property/field type to ``(kind, ref, range_iri)``.

    Raises :class:`~apps.ontology.odl.errors.OdlExportError` when the type
    resolves to nothing in the package or its base type has no documented
    OWL range (fail-closed — such documents are rejected by the validator
    first; this guards hand-built packages).
    """
    resolved = package.resolve_type(type_str)
    if resolved is None:
        raise OdlExportError(
            f"property type {type_str!r} of {owner!r} does not resolve to a "
            "primitive or a value/struct type in the document",
            pointer=f"/{owner}",
            remediation="Declare the referenced value/struct type before exporting.",
        )
    kind, base_type, ref = resolved
    range_iri = ODL_TYPE_RANGES.get(base_type)
    if range_iri is None:
        raise OdlExportError(
            f"resolved base type {base_type!r} has no documented OWL range",
            pointer=f"/{owner}",
            remediation="Extend ODL_TYPE_RANGES in portable_schema.py when the "
            "ODL vocabulary gains a new primitive.",
        )
    return kind, ref, range_iri


def enum_values_for(
    package: OntologyPackage, prop: PropertyDef, kind: str, ref: str
) -> list[str] | None:
    """The allowed values of an enum-typed property, or ``None``."""
    values = prop.validation.get("enum_values")
    if values is None and kind == "value_type":
        for value_type in package.value_types:
            if value_type.id == ref:
                values = value_type.constraints.get("enum_values")
                break
    return list(values) if values else None


def property_annotations(
    package: OntologyPackage, prop: PropertyDef, kind: str, ref: str
) -> dict[str, Any]:
    """``voyant:`` annotations for one object-type property."""
    ann: dict[str, Any] = {"odlType": prop.type}
    if kind != "primitive":
        ann["typeRef"] = ref
    if prop.required:
        ann["required"] = True
    enum_values = enum_values_for(package, prop, kind, ref)
    if enum_values is not None:
        ann["enumValues"] = canonical_json(enum_values)
    if prop.default is not None:
        ann["defaultValue"] = canonical_json(prop.default)
    if prop.validation:
        ann["validation"] = canonical_json(prop.validation)
    if prop.metadata:
        ann["metadata"] = canonical_json(prop.metadata)
    return ann


def field_annotations(field: StructFieldDef, kind: str, ref: str) -> dict[str, Any]:
    """``voyant:`` annotations for one struct field."""
    ann: dict[str, Any] = {"odlType": field.type}
    if kind != "primitive":
        ann["typeRef"] = ref
    if field.required:
        ann["required"] = True
    return ann


def interface_annotations(interface: InterfaceDef) -> dict[str, Any]:
    """``voyant:`` annotations for one interface (its property contract)."""
    ann: dict[str, Any] = {
        "requiredProperties": canonical_json([p.to_doc() for p in interface.required_properties])
    }
    if interface.optional_properties:
        ann["optionalProperties"] = canonical_json(
            [p.to_doc() for p in interface.optional_properties]
        )
    return ann


def link_annotations(link: LinkTypeDef) -> dict[str, Any]:
    """``voyant:`` annotations for one link type."""
    ann: dict[str, Any] = {"cardinality": CARDINALITY_RENDER[link.cardinality]}
    if link.properties_schema is not None:
        ann["propertiesSchema"] = canonical_json(link.properties_schema)
    return ann


def action_annotations(action: ActionTypeDef) -> dict[str, Any]:
    """``voyant:`` annotations for one action type (registry entry)."""
    ann: dict[str, Any] = {"status": action.status}
    if action.parameters:
        ann["parameters"] = canonical_json([p.to_doc() for p in action.parameters])
    if action.submission_criteria:
        ann["submissionCriteria"] = canonical_json([dict(r) for r in action.submission_criteria])
    if action.side_effects:
        ann["sideEffects"] = canonical_json([dict(r) for r in action.side_effects])
    if action.undoable:
        ann["undoable"] = True
    if action.undo_rules:
        ann["undoRules"] = canonical_json([dict(r) for r in action.undo_rules])
    if action.requires_approval:
        ann["requiresApproval"] = True
    if action.required_permission:
        ann["requiredPermission"] = action.required_permission
    return ann


def link_characteristics(cardinality: str) -> tuple[str, ...]:
    """OWL property characteristics implied by an ODL cardinality.

    ``one-to-one`` -> functional + inverse-functional, ``one-to-many`` ->
    inverse-functional (each target has at most one source), ``many-to-many``
    -> neither.
    """
    if cardinality == "one_to_one":
        return ("FunctionalProperty", "InverseFunctionalProperty")
    if cardinality == "one_to_many":
        return ("InverseFunctionalProperty",)
    return ()


def interface_parents(package: OntologyPackage) -> dict[str, list[str]]:
    """member object type id -> sorted interface class IRIs (the ODL "parent")."""
    parents: dict[str, list[str]] = {}
    for interface in package.interfaces:
        for member in interface.members:
            parents.setdefault(member, []).append(interface_iri(interface.id))
    for member in parents:
        parents[member].sort()
    return parents


# ---------------------------------------------------------------------------
# JSON-LD 1.1 graph construction (serialised by export_portable.export_jsonld)
# ---------------------------------------------------------------------------


def jsonld_node(iri: str, types: str | list[str], payload: dict[str, Any]) -> dict[str, Any]:
    """One ``@graph`` node: ``@id``, ``@type``, then sorted CURIE keys."""
    node: dict[str, Any] = {"@id": iri, "@type": types}
    for key in sorted(payload):
        node[key] = payload[key]
    return node


def _voyant(ann: dict[str, Any]) -> dict[str, Any]:
    return {f"voyant:{name}": value for name, value in ann.items()}


def jsonld_graph(package: OntologyPackage) -> list[dict[str, Any]]:
    """Build the ``@graph`` node list for *package* (deterministic order).

    Order matches the OWL export: ontology, value types, struct types (+ their
    field properties), interfaces, object types (+ their properties), link
    types (+ inverse properties), action types.
    """
    graph: list[dict[str, Any]] = []
    header = package.header
    ontology_payload: dict[str, Any] = {
        "owl:versionInfo": header.version,
        "voyant:odlVersion": ODL_LANGUAGE_VERSION,
    }
    if header.description:
        ontology_payload["rdfs:comment"] = header.description
    if header.markings:
        ontology_payload["voyant:marking"] = list(header.markings)
    graph.append(jsonld_node(ontology_iri(header.id), "owl:Ontology", ontology_payload))

    for value_type in package.value_types:
        payload = _voyant({"baseType": value_type.base_type})
        if value_type.constraints:
            payload["voyant:constraints"] = canonical_json(value_type.constraints)
        payload["owl:versionInfo"] = str(value_type.version)
        if value_type.description:
            payload["rdfs:comment"] = value_type.description
        graph.append(jsonld_node(value_type_iri(value_type.id), "owl:Datatype", payload))

    for struct_type in package.struct_types:
        payload = {"owl:versionInfo": str(struct_type.version)}
        if struct_type.description:
            payload["rdfs:comment"] = struct_type.description
        graph.append(jsonld_node(struct_iri(struct_type.id), "owl:Class", payload))
        for field in struct_type.fields:
            kind, ref, range_iri = resolve_range(
                package, f"{struct_type.id}.{field.id}", field.type
            )
            field_payload = _voyant(field_annotations(field, kind, ref))
            field_payload["rdfs:domain"] = {"@id": struct_iri(struct_type.id)}
            field_payload["rdfs:range"] = {"@id": range_iri}
            if field.description:
                field_payload["rdfs:comment"] = field.description
            graph.append(
                jsonld_node(
                    prop_iri(struct_type.id, field.id), "owl:DatatypeProperty", field_payload
                )
            )

    for interface in package.interfaces:
        payload = _voyant(interface_annotations(interface))
        payload["owl:versionInfo"] = str(interface.version)
        if interface.description:
            payload["rdfs:comment"] = interface.description
        graph.append(jsonld_node(interface_iri(interface.id), "owl:Class", payload))

    parents_by_member = interface_parents(package)
    for object_type in package.object_types:
        payload = _voyant(
            {
                "backingDataset": object_type.backing_dataset,
                "identityProperty": object_type.identity[0],
            }
        )
        payload["owl:versionInfo"] = str(object_type.version)
        if object_type.description:
            payload["rdfs:comment"] = object_type.description
        parents = parents_by_member.get(object_type.id, [])
        if parents:
            payload["rdfs:subClassOf"] = [{"@id": iri} for iri in parents]
        graph.append(jsonld_node(class_iri(object_type.id), "owl:Class", payload))
        for prop in object_type.properties:
            kind, ref, range_iri = resolve_range(
                package, f"{object_type.id}.{prop.id}", prop.type
            )
            identity = prop.id == object_type.identity[0]
            ann = property_annotations(package, prop, kind, ref)
            if identity:
                ann["identityKey"] = True
            prop_payload = _voyant(ann)
            prop_payload["rdfs:domain"] = {"@id": class_iri(object_type.id)}
            prop_payload["rdfs:range"] = {"@id": range_iri}
            if prop.description:
                prop_payload["rdfs:comment"] = prop.description
            types: str | list[str] = "owl:DatatypeProperty"
            if identity:
                types = ["owl:DatatypeProperty", "owl:FunctionalProperty"]
            graph.append(jsonld_node(prop_iri(object_type.id, prop.id), types, prop_payload))

    for link in package.link_types:
        payload = _voyant(link_annotations(link))
        payload["rdfs:domain"] = {"@id": class_iri(link.from_type)}
        payload["rdfs:range"] = {"@id": class_iri(link.to_type)}
        if link.description:
            payload["rdfs:comment"] = link.description
        types = ["owl:ObjectProperty"]
        types.extend(f"owl:{c}" for c in link_characteristics(link.cardinality))
        if link.inverse_name:
            payload["owl:inverseOf"] = {"@id": link_inverse_iri(link.id)}
        graph.append(jsonld_node(link_iri(link.id), types, payload))
        if link.inverse_name:
            inverse_payload = _voyant({"inverseName": link.inverse_name})
            inverse_payload["rdfs:comment"] = (
                f"Inverse of link type {link.id} ({link.inverse_name})."
            )
            inverse_payload["rdfs:domain"] = {"@id": class_iri(link.to_type)}
            inverse_payload["rdfs:range"] = {"@id": class_iri(link.from_type)}
            inverse_payload["owl:inverseOf"] = {"@id": link_iri(link.id)}
            graph.append(
                jsonld_node(link_inverse_iri(link.id), "owl:ObjectProperty", inverse_payload)
            )

    for action in package.action_types:
        payload = _voyant(action_annotations(action))
        payload["owl:versionInfo"] = str(action.version)
        payload["voyant:actionTarget"] = {"@id": class_iri(action.target)}
        if action.description:
            payload["rdfs:comment"] = action.description
        graph.append(
            jsonld_node(
                action_iri(action.id),
                ["owl:NamedIndividual", "voyant:ActionType"],
                payload,
            )
        )
    return graph


__all__ = [
    "ACTION_TYPE_CLASS",
    "JSON_LITERAL",
    "ODL_LANGUAGE_VERSION",
    "ODL_TYPE_RANGES",
    "OPAQUE_JSON_TYPES",
    "OWL",
    "OWL_NS",
    "RDF",
    "RDF_NS",
    "RDFS",
    "RDFS_NS",
    "VOYANT_NS",
    "VOCABULARY_PROPERTIES",
    "XSD_BOOLEAN",
    "XSD_DATE",
    "XSD_DATETIME",
    "XSD_DOUBLE",
    "XSD_INTEGER",
    "XSD_NS",
    "XSD_STRING",
    "action_annotations",
    "action_iri",
    "canonical_json",
    "class_iri",
    "enum_values_for",
    "field_annotations",
    "interface_annotations",
    "interface_iri",
    "interface_parents",
    "jsonld_context",
    "jsonld_graph",
    "jsonld_node",
    "link_annotations",
    "link_characteristics",
    "link_inverse_iri",
    "link_iri",
    "ontology_iri",
    "property_annotations",
    "prop_iri",
    "resolve_range",
    "struct_iri",
    "value_type_iri",
]
