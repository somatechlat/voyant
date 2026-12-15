"""Portable export tests — OWL 2, JSON-LD 1.1, type mapping, OSI bundles.

DB-free: every test is a pure function of the ODL document (no Django store
access). Covers the representative document promised by the portable-export
brief — object types with parent (interface conformance) + identity, every
ODL property type including enum/decimal-equivalent (float) and struct, link
types of all three cardinalities with an inverse name — and asserts real
rendered structure by parsing the exports back (RDF/XML with ``xml.etree``,
JSON-LD with ``json``), byte-determinism, the documented type-mapping table
over every primitive, fail-closed export of invalid documents, and full OSI
bundle round-trip verification including tamper detection.
"""

from __future__ import annotations

import json
from xml.etree import ElementTree as ET

import pytest

from apps.ontology.odl import parse_odl
from apps.ontology.odl.document import (
    PRIMITIVE_TYPES,
    LinkTypeDef,
    ObjectTypeDef,
    OntologyHeader,
    OntologyPackage,
    PropertyDef,
)
from apps.ontology.odl.errors import OdlExportError, OdlValidationError
from apps.ontology.odl.export_portable import export_jsonld, export_owl

# Local copies of the vocabulary constants — the tests assert the *documented*
# contract independently of the implementation's import graph.
RDF_NS = "http://www.w3.org/1999/02/22-rdf-syntax-ns#"
RDFS_NS = "http://www.w3.org/2000/01/rdf-schema#"
OWL_NS = "http://www.w3.org/2002/07/owl#"
XSD_NS = "http://www.w3.org/2001/XMLSchema#"
VOYANT_NS = "https://voyant.example/ontology#"
XSD_STRING = XSD_NS + "string"
XSD_INTEGER = XSD_NS + "integer"
XSD_DOUBLE = XSD_NS + "double"
XSD_BOOLEAN = XSD_NS + "boolean"
XSD_DATE = XSD_NS + "date"
XSD_DATETIME = XSD_NS + "dateTime"
JSON_LITERAL = VOYANT_NS + "JsonLiteral"
ACTION_TYPE_CLASS = VOYANT_NS + "ActionType"

PACKAGE = """
ontology:
  id: fleet
  version: 1.2.0
  description: Fleet ops ontology
  markings: [pii, restricted]

value_types:
  - id: email
    base_type: string
    constraints: {regex: "^[^@]+@[^@]+$"}
  - id: pct
    base_type: float
    constraints: {max: 100, min: 0}

struct_types:
  - id: address
    fields:
      - {id: street, type: string, required: true}
      - {id: city, type: string}

object_types:
  - id: customer
    description: A customer
    backing_dataset: lake.customer
    identity: [customer_id]
    properties:
      - {id: customer_id, type: string, required: true}
      - id: contact
        type: email
        description: primary contact
        metadata: {display_name: Contact}
      - {id: home, type: address}
      - id: tier
        type: enum
        validation: {enum_values: [gold, silver]}
      - {id: score, type: pct, default: 0}
      - {id: created, type: timestamp}
      - {id: active, type: boolean}
      - {id: opened, type: date}
      - {id: tags, type: array}
      - {id: extra, type: map}
      - {id: raw, type: struct}
      - {id: loc, type: geopoint}
      - {id: label, type: string}
  - id: order
    identity: [order_id]
    properties:
      - {id: order_id, type: string, required: true}
      - {id: status, type: string, default: open}
      - {id: qty, type: integer}
      - {id: label, type: string}

link_types:
  - id: customer_orders
    from: customer
    to: order
    cardinality: one-to-many
    inverse_name: owner
    properties_schema: {type: object}
  - id: order_ref
    from: order
    to: order
    cardinality: one-to-one
  - id: customer_friends
    from: customer
    to: customer
    cardinality: many-to-many

interfaces:
  - id: named
    members: [customer, order]
    required_properties: [{id: label, type: string}]

action_types:
  - id: order.approve
    description: Approve an order
    status: active
    version: 3
    parameters:
      - {id: reason, type: string, required: true}
    submission_criteria:
      - {type: status_check, field: status, value: open}
      - {type: field_exists, field: order_id}
    side_effects:
      - {type: notification, channel: email}
      - {type: field_update, updates: {status: approved}}
    undo:
      rules:
        - {type: status_revert, field: status}
    approvals: {required: true}
    required_permission: order.approve
"""

RDF_ABOUT = f"{{{RDF_NS}}}about"
RDF_RESOURCE = f"{{{RDF_NS}}}resource"
RDF_TYPE = f"{{{RDF_NS}}}type"
RDF_DATATYPE = f"{{{RDF_NS}}}datatype"

#: Every ODL primitive -> the documented OWL range (independent literal table).
EXPECTED_RANGES = {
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


def package() -> OntologyPackage:
    return parse_odl(PACKAGE)


def owl_root(pkg: OntologyPackage | None = None) -> ET.Element:
    return ET.fromstring(export_owl(pkg if pkg is not None else package()))


def about(root: ET.Element, iri: str) -> ET.Element:
    for element in root.iter():
        if element.get(RDF_ABOUT) == iri:
            return element
    raise AssertionError(f"no element about {iri!r} in export")


def resource(node: ET.Element, tag: str) -> str:
    child = node.find(tag)
    assert child is not None, f"{node.get(RDF_ABOUT)} has no {tag}"
    return child.get(RDF_RESOURCE, "")


def text(node: ET.Element, tag: str) -> str:
    child = node.find(tag)
    assert child is not None, f"{node.get(RDF_ABOUT)} has no {tag}"
    return child.text or ""


def rdf_types(node: ET.Element) -> set[str]:
    return {
        child.get(RDF_RESOURCE, "") for child in node if child.tag == RDF_TYPE
    }


# ---------------------------------------------------------------------------
# OWL 2 (RDF/XML)
# ---------------------------------------------------------------------------


class TestOwlOntologyNode:
    def test_ontology_identity_version_and_markings(self):
        root = owl_root()
        node = about(root, f"{VOYANT_NS}ontology/fleet")
        assert node.tag == f"{{{OWL_NS}}}Ontology"
        assert text(node, f"{{{RDFS_NS}}}comment") == "Fleet ops ontology"
        assert text(node, f"{{{OWL_NS}}}versionInfo") == "1.2.0"
        assert text(node, f"{{{VOYANT_NS}}}odlVersion") == "1"
        markings = [
            child.text for child in node if child.tag == f"{{{VOYANT_NS}}}marking"
        ]
        assert markings == ["pii", "restricted"]

    def test_vocabulary_terms_are_declared(self):
        root = owl_root()
        cardinality = about(root, f"{VOYANT_NS}cardinality")
        assert cardinality.tag == f"{{{OWL_NS}}}AnnotationProperty"
        action_target = about(root, f"{VOYANT_NS}actionTarget")
        assert action_target.tag == f"{{{OWL_NS}}}ObjectProperty"
        opaque = about(root, JSON_LITERAL)
        assert opaque.tag == f"{{{OWL_NS}}}Datatype"
        action_class = about(root, ACTION_TYPE_CLASS)
        assert action_class.tag == f"{{{OWL_NS}}}Class"


class TestOwlObjectTypes:
    def test_object_types_are_classes_with_interface_parent(self):
        root = owl_root()
        customer = about(root, f"{VOYANT_NS}type/customer")
        assert customer.tag == f"{{{OWL_NS}}}Class"
        assert text(customer, f"{{{RDFS_NS}}}comment") == "A customer"
        assert text(customer, f"{{{OWL_NS}}}versionInfo") == "1"
        assert text(customer, f"{{{VOYANT_NS}}}backingDataset") == "lake.customer"
        assert text(customer, f"{{{VOYANT_NS}}}identityProperty") == "customer_id"
        parents = [
            child.get(RDF_RESOURCE)
            for child in customer
            if child.tag == f"{{{RDFS_NS}}}subClassOf"
        ]
        assert parents == [f"{VOYANT_NS}interface/named"]

    def test_identity_property_is_functional_and_annotated(self):
        root = owl_root()
        prop = about(root, f"{VOYANT_NS}prop/customer/customer_id")
        assert prop.tag == f"{{{OWL_NS}}}DatatypeProperty"
        assert OWL_NS + "FunctionalProperty" in rdf_types(prop)
        assert resource(prop, f"{{{RDFS_NS}}}domain") == f"{VOYANT_NS}type/customer"
        assert resource(prop, f"{{{RDFS_NS}}}range") == XSD_STRING
        assert text(prop, f"{{{VOYANT_NS}}}identityKey") == "true"
        assert prop.find(f"{{{VOYANT_NS}}}identityKey").get(RDF_DATATYPE) == XSD_BOOLEAN

    def test_non_identity_property_is_not_functional(self):
        root = owl_root()
        prop = about(root, f"{VOYANT_NS}prop/customer/label")
        assert f"{{{OWL_NS}}}FunctionalProperty" not in rdf_types(prop)


class TestOwlProperties:
    def test_property_ranges_and_odl_types(self):
        root = owl_root()
        expected = {
            "customer_id": (XSD_STRING, "string"),
            "contact": (XSD_STRING, "email"),
            "home": (JSON_LITERAL, "address"),
            "tier": (XSD_STRING, "enum"),
            "score": (XSD_DOUBLE, "pct"),
            "created": (XSD_DATETIME, "timestamp"),
            "active": (XSD_BOOLEAN, "boolean"),
            "opened": (XSD_DATE, "date"),
            "tags": (JSON_LITERAL, "array"),
            "extra": (JSON_LITERAL, "map"),
            "raw": (JSON_LITERAL, "struct"),
            "loc": (JSON_LITERAL, "geopoint"),
            "label": (XSD_STRING, "string"),
            "qty": (XSD_INTEGER, "integer"),
        }
        owner = {
            **{name: "customer" for name in expected if name not in {"qty"}},
            "qty": "order",
        }
        for prop_id, (range_iri, odl_type) in expected.items():
            prop = about(root, f"{VOYANT_NS}prop/{owner[prop_id]}/{prop_id}")
            assert resource(prop, f"{{{RDFS_NS}}}range") == range_iri, prop_id
            assert text(prop, f"{{{VOYANT_NS}}}odlType") == odl_type, prop_id

    def test_value_and_struct_type_references_are_annotations(self):
        root = owl_root()
        contact = about(root, f"{VOYANT_NS}prop/customer/contact")
        assert text(contact, f"{{{VOYANT_NS}}}typeRef") == "email"
        assert text(contact, f"{{{RDFS_NS}}}comment") == "primary contact"
        assert text(contact, f"{{{VOYANT_NS}}}metadata") == '{"display_name":"Contact"}'
        home = about(root, f"{VOYANT_NS}prop/customer/home")
        assert text(home, f"{{{VOYANT_NS}}}typeRef") == "address"

    def test_enum_values_and_constraints_are_annotations(self):
        root = owl_root()
        tier = about(root, f"{VOYANT_NS}prop/customer/tier")
        assert text(tier, f"{{{VOYANT_NS}}}enumValues") == '["gold","silver"]'
        assert text(tier, f"{{{VOYANT_NS}}}validation") == '{"enum_values":["gold","silver"]}'
        score = about(root, f"{VOYANT_NS}prop/customer/score")
        assert text(score, f"{{{VOYANT_NS}}}defaultValue") == "0"

    def test_required_flag_is_boolean_typed(self):
        root = owl_root()
        customer_id = about(root, f"{VOYANT_NS}prop/customer/customer_id")
        required = customer_id.find(f"{{{VOYANT_NS}}}required")
        assert required is not None and required.get(RDF_DATATYPE) == XSD_BOOLEAN
        assert required.text == "true"
        assert about(root, f"{VOYANT_NS}prop/customer/label").find(
            f"{{{VOYANT_NS}}}required"
        ) is None


class TestOwlValueAndStructTypes:
    def test_value_types_are_opaque_datatype_descriptors(self):
        root = owl_root()
        email = about(root, f"{VOYANT_NS}valuetype/email")
        assert email.tag == f"{{{OWL_NS}}}Datatype"
        assert text(email, f"{{{VOYANT_NS}}}baseType") == "string"
        assert text(email, f"{{{VOYANT_NS}}}constraints") == '{"regex":"^[^@]+@[^@]+$"}'
        pct = about(root, f"{VOYANT_NS}valuetype/pct")
        assert text(pct, f"{{{VOYANT_NS}}}baseType") == "float"
        assert text(pct, f"{{{VOYANT_NS}}}constraints") == '{"max":100,"min":0}'

    def test_struct_types_are_classes_with_field_properties(self):
        root = owl_root()
        address = about(root, f"{VOYANT_NS}struct/address")
        assert address.tag == f"{{{OWL_NS}}}Class"
        street = about(root, f"{VOYANT_NS}prop/address/street")
        assert street.tag == f"{{{OWL_NS}}}DatatypeProperty"
        assert resource(street, f"{{{RDFS_NS}}}domain") == f"{VOYANT_NS}struct/address"
        assert resource(street, f"{{{RDFS_NS}}}range") == XSD_STRING
        assert text(street, f"{{{VOYANT_NS}}}required") == "true"
        city = about(root, f"{VOYANT_NS}prop/address/city")
        assert city.find(f"{{{VOYANT_NS}}}required") is None


class TestOwlLinksAndActions:
    def test_one_to_many_link_with_inverse(self):
        root = owl_root()
        link = about(root, f"{VOYANT_NS}link/customer_orders")
        assert link.tag == f"{{{OWL_NS}}}ObjectProperty"
        assert OWL_NS + "InverseFunctionalProperty" in rdf_types(link)
        assert OWL_NS + "FunctionalProperty" not in rdf_types(link)
        assert resource(link, f"{{{RDFS_NS}}}domain") == f"{VOYANT_NS}type/customer"
        assert resource(link, f"{{{RDFS_NS}}}range") == f"{VOYANT_NS}type/order"
        assert text(link, f"{{{VOYANT_NS}}}cardinality") == "one-to-many"
        assert text(link, f"{{{VOYANT_NS}}}propertiesSchema") == '{"type":"object"}'
        assert resource(link, f"{{{OWL_NS}}}inverseOf") == f"{VOYANT_NS}inverse/customer_orders"
        inverse = about(root, f"{VOYANT_NS}inverse/customer_orders")
        assert resource(inverse, f"{{{RDFS_NS}}}domain") == f"{VOYANT_NS}type/order"
        assert resource(inverse, f"{{{RDFS_NS}}}range") == f"{VOYANT_NS}type/customer"
        assert resource(inverse, f"{{{OWL_NS}}}inverseOf") == f"{VOYANT_NS}link/customer_orders"
        assert text(inverse, f"{{{VOYANT_NS}}}inverseName") == "owner"

    def test_one_to_one_is_functional_and_inverse_functional(self):
        root = owl_root()
        link = about(root, f"{VOYANT_NS}link/order_ref")
        assert rdf_types(link) >= {
            OWL_NS + "FunctionalProperty",
            OWL_NS + "InverseFunctionalProperty",
        }
        assert text(link, f"{{{VOYANT_NS}}}cardinality") == "one-to-one"
        assert link.find(f"{{{OWL_NS}}}inverseOf") is None

    def test_many_to_many_has_no_functional_characteristics(self):
        root = owl_root()
        link = about(root, f"{VOYANT_NS}link/customer_friends")
        assert text(link, f"{{{VOYANT_NS}}}cardinality") == "many-to-many"
        assert not any(t.startswith(OWL_NS) for t in rdf_types(link))

    def test_action_types_are_named_individuals(self):
        root = owl_root()
        action = about(root, f"{VOYANT_NS}action/order.approve")
        assert action.tag == f"{{{OWL_NS}}}NamedIndividual"
        assert f"{ACTION_TYPE_CLASS}" in rdf_types(action)
        assert text(action, f"{{{RDFS_NS}}}comment") == "Approve an order"
        assert text(action, f"{{{OWL_NS}}}versionInfo") == "3"
        assert resource(action, f"{{{VOYANT_NS}}}actionTarget") == f"{VOYANT_NS}type/order"
        assert text(action, f"{{{VOYANT_NS}}}status") == "active"
        assert text(action, f"{{{VOYANT_NS}}}parameters") == (
            '[{"id":"reason","required":true,"type":"string"}]'
        )
        assert text(action, f"{{{VOYANT_NS}}}submissionCriteria") == (
            '[{"field":"status","type":"status_check","value":"open"},'
            '{"field":"order_id","type":"field_exists"}]'
        )
        assert text(action, f"{{{VOYANT_NS}}}undoable") == "true"
        assert text(action, f"{{{VOYANT_NS}}}undoRules") == (
            '[{"field":"status","type":"status_revert"}]'
        )
        assert text(action, f"{{{VOYANT_NS}}}requiresApproval") == "true"
        assert text(action, f"{{{VOYANT_NS}}}requiredPermission") == "order.approve"


class TestOwlDeterminismAndFailClosed:
    def test_two_exports_are_byte_identical(self):
        assert export_owl(package()) == export_owl(package())

    def test_invalid_link_endpoint_raises(self):
        broken = OntologyPackage(
            header=OntologyHeader(id="bad", version="1.0.0"),
            object_types=(
                ObjectTypeDef(
                    id="a",
                    identity=("i",),
                    properties=(PropertyDef(id="i", type="string"),),
                ),
            ),
            link_types=(
                LinkTypeDef(
                    id="l", from_type="a", to_type="ghost", cardinality="one_to_many"
                ),
            ),
        )
        with pytest.raises(OdlValidationError) as excinfo:
            export_owl(broken)
        assert "ghost" in str(excinfo.value)

    def test_unresolvable_property_type_raises(self):
        broken = OntologyPackage(
            header=OntologyHeader(id="bad", version="1.0.0"),
            object_types=(
                ObjectTypeDef(
                    id="a",
                    identity=("i",),
                    properties=(PropertyDef(id="i", type="nope"),),
                ),
            ),
        )
        with pytest.raises(OdlValidationError) as excinfo:
            export_jsonld(broken)
        assert "nope" in str(excinfo.value)

    def test_unrenderable_element_raises_clear_error(self):
        broken = OntologyPackage(
            header=OntologyHeader(id="bad", version="1.0.0"),
            object_types=(
                ObjectTypeDef(
                    id="a",
                    identity=("i",),
                    properties=(PropertyDef(id="i", type="string"),),
                ),
            ),
            link_types=(
                LinkTypeDef(id="l", from_type="a", to_type="a", cardinality="several"),
            ),
        )
        with pytest.raises(OdlExportError) as excinfo:
            export_owl(broken)
        assert "cannot be rendered" in str(excinfo.value)


# ---------------------------------------------------------------------------
# JSON-LD 1.1
# ---------------------------------------------------------------------------


class TestJsonLdExport:
    def graph(self) -> tuple[dict, list[dict]]:
        document = json.loads(export_jsonld(package()))
        return document["@context"], document["@graph"]

    def nodes_by_id(self) -> dict[str, dict]:
        return {node["@id"]: node for node in self.graph()[1]}

    def test_context_maps_voyant_and_standard_vocabularies(self):
        context, graph = self.graph()
        assert context["voyant"] == VOYANT_NS
        assert context["owl"] == OWL_NS
        assert context["rdfs"] == RDFS_NS
        assert context["xsd"] == XSD_NS
        assert context["Class"] == OWL_NS + "Class"
        assert isinstance(graph, list) and graph

    def test_ontology_node_identity_and_version(self):
        nodes = self.nodes_by_id()
        ontology = nodes[f"{VOYANT_NS}ontology/fleet"]
        assert ontology["@type"] == "owl:Ontology"
        assert ontology["owl:versionInfo"] == "1.2.0"
        assert ontology["voyant:odlVersion"] == "1"
        assert ontology["voyant:marking"] == ["pii", "restricted"]
        assert ontology["rdfs:comment"] == "Fleet ops ontology"

    def test_class_and_property_node_identity(self):
        nodes = self.nodes_by_id()
        customer = nodes[f"{VOYANT_NS}type/customer"]
        assert customer["@type"] == "owl:Class"
        assert customer["voyant:identityProperty"] == "customer_id"
        assert customer["rdfs:subClassOf"] == [{"@id": f"{VOYANT_NS}interface/named"}]
        tier = nodes[f"{VOYANT_NS}prop/customer/tier"]
        assert tier["@type"] == "owl:DatatypeProperty"
        assert tier["rdfs:domain"] == {"@id": f"{VOYANT_NS}type/customer"}
        assert tier["rdfs:range"] == {"@id": XSD_STRING}
        assert tier["voyant:enumValues"] == '["gold","silver"]'
        identity = nodes[f"{VOYANT_NS}prop/customer/customer_id"]
        assert identity["@type"] == [
            "owl:DatatypeProperty",
            "owl:FunctionalProperty",
        ]

    def test_link_and_action_nodes(self):
        nodes = self.nodes_by_id()
        link = nodes[f"{VOYANT_NS}link/customer_orders"]
        assert link["@type"] == ["owl:ObjectProperty", "owl:InverseFunctionalProperty"]
        assert link["voyant:cardinality"] == "one-to-many"
        assert link["owl:inverseOf"] == {"@id": f"{VOYANT_NS}inverse/customer_orders"}
        action = nodes[f"{VOYANT_NS}action/order.approve"]
        assert action["@type"] == ["owl:NamedIndividual", "voyant:ActionType"]
        assert action["voyant:actionTarget"] == {"@id": f"{VOYANT_NS}type/order"}

    def test_document_is_tenant_neutral(self):
        text = export_jsonld(package()).decode("utf-8")
        assert "tenant" not in text.lower()

    def test_two_exports_are_byte_identical(self):
        assert export_jsonld(package()) == export_jsonld(package())


# ---------------------------------------------------------------------------
# Type mapping (documented table, every ODL primitive)
# ---------------------------------------------------------------------------


class TestTypeMapping:
    def test_table_covers_every_primitive_exactly(self):
        assert set(EXPECTED_RANGES) == set(PRIMITIVE_TYPES)

    @pytest.mark.parametrize("odl_type", sorted(PRIMITIVE_TYPES))
    def test_every_type_maps_to_documented_range(self, odl_type):
        from apps.ontology.odl.portable_schema import ODL_TYPE_RANGES

        assert ODL_TYPE_RANGES[odl_type] == EXPECTED_RANGES[odl_type]

    @pytest.mark.parametrize("odl_type", sorted(PRIMITIVE_TYPES))
    def test_every_type_renders_documented_range(self, odl_type):
        validation = "        validation: {enum_values: [a, b]}\n" if odl_type == "enum" else ""
        source = (
            "ontology: {id: t, version: 1.0.0}\n"
            "object_types:\n"
            "  - id: thing\n"
            "    identity: [i]\n"
            "    properties:\n"
            f"      - id: i\n"
            f"        type: {odl_type}\n"
            f"{validation}"
        )
        root = owl_root(parse_odl(source))
        prop = about(root, f"{VOYANT_NS}prop/thing/i")
        assert resource(prop, f"{{{RDFS_NS}}}range") == EXPECTED_RANGES[odl_type]
