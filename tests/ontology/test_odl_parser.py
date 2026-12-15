"""
Unit tests for apps.ontology.odl — parser, canonicalisation, render round-trip.

Covers the strict YAML loader (fail-closed on every ambiguous construct),
valid ODL v1 parsing semantics, canonicalisation rules (sorted ids, default
materialisation, cardinality spelling) and the document-level render/parse
round-trip. Pure logic — no DB required.

Rejection/error-precision cases live in test_odl_validation.py.
"""

from __future__ import annotations

import pytest

from apps.ontology.odl import (
    OdlParseError,
    OntologyHeader,
    OntologyPackage,
    parse_odl,
    parse_odl_file,
    render_odl,
)
from apps.ontology.odl.loader import MAX_SOURCE_BYTES, load_yaml_document

VALID = """
ontology:
  id: fleet
  version: 1.2.0
  description: Fleet ops ontology
  markings: [restricted, pii]

value_types:
  - id: email
    base_type: string
    constraints: {regex: "^[^@]+@[^@]+$"}
  - id: pct
    base_type: float
    constraints: {min: 0, max: 100}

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
      - id: customer_id
        type: string
        required: true
      - id: contact
        type: email
        description: primary contact
      - id: home
        type: address
      - id: tier
        type: enum
        validation: {enum_values: [gold, silver]}
      - id: score
        type: pct
        default: 0
      - id: label
        type: string
  - id: order
    identity: [order_id]
    properties:
      - {id: order_id, type: string, required: true}
      - {id: status, type: string, default: open}
      - {id: label, type: string}

link_types:
  - id: customer_orders
    from: customer
    to: order
    cardinality: one-to-many
    inverse_name: owner
    properties_schema: {type: object}

interfaces:
  - id: named
    members: [order, customer]
    required_properties: [{id: label, type: string}]
    optional_properties: []

action_types:
  - id: order.approve
    description: Approve an order
    status: active
    version: 3
    parameters:
      - {id: reason, type: string, required: true}
      - {id: amount, type: float, default: 1.5}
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


# ---------------------------------------------------------------------------
# Loader strictness
# ---------------------------------------------------------------------------


class TestLoaderStrictness:
    def test_duplicate_mapping_key_rejected(self):
        source = "ontology: {id: a, version: 1.0.0}\nontology: {id: b, version: 1.0.0}\n"
        with pytest.raises(OdlParseError) as excinfo:
            load_yaml_document(source)
        message = str(excinfo.value)
        assert "duplicate mapping key 'ontology'" in message
        assert "line 2" in message

    def test_anchor_rejected(self):
        source = "ontology: &a {id: x, version: 1.0.0}\n"
        with pytest.raises(OdlParseError) as excinfo:
            load_yaml_document(source)
        assert "anchors/aliases are not supported" in str(excinfo.value)

    def test_alias_rejected(self):
        source = (
            "ontology: {id: x, version: 1.0.0}\n"
            "value_types: &v []\n"
            "struct_types: *v\n"
        )
        with pytest.raises(OdlParseError) as excinfo:
            load_yaml_document(source)
        assert "anchors/aliases are not supported" in str(excinfo.value)

    def test_unquoted_date_is_not_json_scalar(self):
        source = "ontology: {id: x, version: 1.0.0}\nvalue_types: [{id: d, base_type: date, description: 2026-01-01}]\n"
        with pytest.raises(OdlParseError) as excinfo:
            load_yaml_document(source)
        message = str(excinfo.value)
        assert "non-JSON type" in message
        assert "Quote the value" in message

    def test_empty_document_rejected(self):
        with pytest.raises(OdlParseError) as excinfo:
            load_yaml_document("# just a comment\n")
        assert "document is empty" in str(excinfo.value)

    def test_non_mapping_root_rejected(self):
        with pytest.raises(OdlParseError) as excinfo:
            load_yaml_document("- a\n- b\n")
        assert "root of an ODL document must be a mapping" in str(excinfo.value)

    def test_syntax_error_carries_line_and_context(self):
        source = "ontology: {id: x, version: 1.0.0\nbad indent\n"
        with pytest.raises(OdlParseError) as excinfo:
            load_yaml_document(source)
        error = excinfo.value
        assert error.line is not None
        assert error.column is not None
        assert "context:" in str(error)

    def test_non_string_mapping_key_rejected(self):
        source = "ontology: {id: x, version: 1.0.0}\nobject_types:\n  1: {}\n"
        with pytest.raises(OdlParseError) as excinfo:
            load_yaml_document(source)
        assert "mapping keys must be strings" in str(excinfo.value)

    def test_source_size_cap(self):
        source = "x" * (MAX_SOURCE_BYTES + 1)
        with pytest.raises(OdlParseError) as excinfo:
            load_yaml_document(source)
        assert "exceeds" in str(excinfo.value)

    def test_multi_document_rejected(self):
        source = "ontology: {id: x, version: 1.0.0}\n---\nontology: {id: y, version: 1.0.0}\n"
        with pytest.raises(OdlParseError):
            load_yaml_document(source)


# ---------------------------------------------------------------------------
# Valid parsing semantics
# ---------------------------------------------------------------------------


class TestParseValid:
    @pytest.fixture(scope="class")
    def package(self) -> OntologyPackage:
        return parse_odl(VALID)

    def test_header(self, package):
        assert package.header == OntologyHeader(
            id="fleet",
            version="1.2.0",
            description="Fleet ops ontology",
            markings=("pii", "restricted"),
        )

    def test_elements_sorted_by_id(self, package):
        assert [t.id for t in package.value_types] == ["email", "pct"]
        assert [t.id for t in package.struct_types] == ["address"]
        assert [t.id for t in package.object_types] == ["customer", "order"]
        assert [p.id for p in package.object_types[0].properties] == [
            "contact", "customer_id", "home", "label", "score", "tier",
        ]

    def test_property_defaults_materialised(self, package):
        customer = package.object_type_by_id("customer")
        by_id = {p.id: p for p in customer.properties}
        assert by_id["customer_id"].required is True
        assert by_id["score"].default == 0
        assert by_id["contact"].description == "primary contact"
        assert by_id["tier"].validation == {"enum_values": ["gold", "silver"]}
        assert customer.backing_dataset == "lake.customer"
        assert customer.identity == ("customer_id",)
        assert customer.version == 1

    def test_type_resolution(self, package):
        assert package.resolve_type("email") == ("value_type", "string", "email")
        assert package.resolve_type("address") == ("struct_type", "struct", "address")
        assert package.resolve_type("string") == ("primitive", "string", "")
        assert package.resolve_type("nope") is None

    def test_struct_fields_preserve_declaration_order(self, package):
        fields = package.struct_types[0].fields
        assert [f.id for f in fields] == ["street", "city"]
        assert fields[0].required is True

    def test_link_type(self, package):
        link = package.link_types[0]
        assert (link.from_type, link.to_type) == ("customer", "order")
        assert link.cardinality == "one_to_many"
        assert link.inverse_name == "owner"
        assert link.properties_schema == {"type": "object"}

    def test_interface_members_sorted(self, package):
        interface = package.interfaces[0]
        assert interface.members == ("customer", "order")
        assert [p.id for p in interface.required_properties] == ["label"]

    def test_action_semantics(self, package):
        action = package.action_types[0]
        assert action.id == "order.approve"
        assert action.target == "order"
        assert action.verb == "approve"
        assert action.status == "active"
        assert action.version == 3
        assert [p.id for p in action.parameters] == ["reason", "amount"]
        assert action.parameters[1].default == 1.5
        assert action.submission_criteria == (
            {"type": "status_check", "field": "status", "value": "open"},
            {"type": "field_exists", "field": "order_id"},
        )
        assert action.undoable is True
        assert action.undo_rules == ({"type": "status_revert", "field": "status"},)
        assert action.requires_approval is True
        assert action.required_permission == "order.approve"


# ---------------------------------------------------------------------------
# Canonicalisation
# ---------------------------------------------------------------------------


class TestCanonicalisation:
    def test_version_one_equals_absent(self):
        doc_a = (
            "ontology: {id: x, version: 1.0.0}\n"
            "value_types: [{id: v, base_type: string}]\n"
        )
        doc_b = (
            "ontology: {id: x, version: 1.0.0}\n"
            "value_types: [{id: v, base_type: string, version: 1}]\n"
        )
        assert parse_odl(doc_a) == parse_odl(doc_b)
        assert parse_odl(doc_a).value_types[0].version == 1

    def test_cardinality_spellings_equivalent(self):
        template = (
            "ontology: {id: x, version: 1.0.0}\n"
            "object_types:\n"
            "  - id: a\n    identity: [i]\n    properties: [{id: i, type: string}]\n"
            "link_types:\n"
            "  - {id: l, from: a, to: a, cardinality: CARDINALITY}\n"
        )
        hyphen = parse_odl(template.replace("CARDINALITY", "one-to-one"))
        underscore = parse_odl(template.replace("CARDINALITY", "one_to_one"))
        assert hyphen == underscore
        assert hyphen.link_types[0].cardinality == "one_to_one"

    def test_markings_sorted_and_deduplicated(self):
        source = (
            "ontology: {id: x, version: 1.0.0, markings: [b, a, b]}\n"
        )
        assert parse_odl(source).header.markings == ("a", "b")

    def test_minimal_document(self):
        package = parse_odl("ontology: {id: x, version: 0.0.1}\n")
        assert package.object_types == ()
        assert package.header.version == "0.0.1"


# ---------------------------------------------------------------------------
# Render round-trip (document level; DB level lives in test_odl_roundtrip.py)
# ---------------------------------------------------------------------------


class TestRenderRoundTrip:
    def test_parse_render_parse_is_identity(self):
        package = parse_odl(VALID)
        assert parse_odl(render_odl(package)) == package

    def test_render_is_idempotent(self):
        package = parse_odl(VALID)
        once = render_odl(package)
        assert render_odl(parse_odl(once)) == once

    def test_render_uses_canonical_spelling(self):
        package = parse_odl(VALID)
        text = render_odl(package)
        assert "cardinality: one-to-many" in text
        assert "one_to_many" not in text

    def test_empty_package_renders_and_reloads(self):
        package = OntologyPackage(header=OntologyHeader(id="x", version="1.0.0"))
        reloaded = parse_odl(render_odl(package))
        assert reloaded == package


# ---------------------------------------------------------------------------
# File entry point
# ---------------------------------------------------------------------------


def test_parse_odl_file(tmp_path):
    path = tmp_path / "fleet.odl.yml"
    path.write_text(VALID, encoding="utf-8")
    assert parse_odl_file(str(path)) == parse_odl(VALID)


def test_parse_odl_file_missing_raises(tmp_path):
    with pytest.raises(OSError):
        parse_odl_file(str(tmp_path / "absent.odl.yml"))
