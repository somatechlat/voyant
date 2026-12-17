"""
Unit tests for apps.ontology.odl — schema validation errors.

Every invalid document is rejected with precise, actionable diagnostics:
JSON-pointer location, source line, message and remediation text. Nothing
is silently accepted or silently dropped (fail-closed, PD-2). Pure logic —
no DB required.

Parsing/canonicalisation of *valid* documents lives in test_odl_parser.py.
"""

from __future__ import annotations

import pytest

from apps.ontology.odl import OdlValidationError, parse_odl

BASE = "ontology: {id: x, version: 1.0.0}\n"


def errors_of(source: str) -> list:
    """Parse *source* and return the aggregated validation errors."""
    with pytest.raises(OdlValidationError) as excinfo:
        parse_odl(source)
    return list(excinfo.value.errors)


def only_error(source: str):
    errors = errors_of(source)
    assert len(errors) == 1, [e.format() for e in errors]
    return errors[0]


def error_at(source: str, pointer: str):
    """Return the error located at *pointer* (aggregation is allowed)."""
    errors = errors_of(source)
    matching = [e for e in errors if e.pointer == pointer]
    assert len(matching) == 1, [e.format() for e in errors]
    return matching[0]


def assert_at(error, pointer, *, line=True):
    assert error.pointer == pointer, error.format()
    if line:
        assert error.line is not None, error.format()
    assert error.remediation, error.format()


class TestDocumentLevel:
    def test_missing_header(self):
        error = only_error("value_types: []\n")
        assert_at(error, "/ontology")
        assert "missing required 'ontology' header" in error.message

    def test_unknown_top_level_key(self):
        error = only_error(BASE + "widgets: []\n")
        assert_at(error, "/widgets")
        assert "unknown top-level key 'widgets'" in error.message

    def test_functions_section_rejected_with_adr_remediation(self):
        error = only_error(BASE + "functions: []\n")
        assert "not loadable in ODL v1" in error.remediation

    def test_policies_section_rejected(self):
        error = only_error(BASE + "policies: []\n")
        assert "not loadable in ODL v1" in error.remediation

    def test_bad_semver(self):
        error = only_error("ontology: {id: x, version: '1.0'}\n")
        assert_at(error, "/ontology/version")
        assert "semver" in error.message

    def test_bad_package_id(self):
        error = only_error("ontology: {id: 'has space', version: 1.0.0}\n")
        assert_at(error, "/ontology/id")

    def test_bad_marking(self):
        error = only_error(BASE.replace("1.0.0", "1.0.0, markings: ['not a slug']"))
        assert_at(error, "/ontology/markings/0")

    def test_multiple_errors_aggregated_with_lines(self):
        source = "ontology: {id: x, version: nope}\nvalue_types: [{id: v, base_type: nosuchbase}]\n"
        errors = errors_of(source)
        assert len(errors) == 2
        assert {e.pointer for e in errors} == {"/ontology/version", "/value_types/0/base_type"}
        assert all(e.line is not None for e in errors)
        assert all(e.remediation for e in errors)


class TestValueTypes:
    def test_unknown_key(self):
        error = only_error(BASE + "value_types: [{id: v, base_type: string, colour: red}]\n")
        assert_at(error, "/value_types/0/colour")

    def test_bad_base_type(self):
        error = only_error(BASE + "value_types: [{id: v, base_type: nosuch}]\n")
        assert_at(error, "/value_types/0/base_type")
        assert "not a primitive" in error.message

    def test_unknown_constraint_key(self):
        error = only_error(
            BASE + "value_types: [{id: v, base_type: string, constraints: {frobnicate: 1}}]\n"
        )
        assert_at(error, "/value_types/0/constraints/frobnicate")

    def test_regex_must_compile(self):
        error = only_error(
            BASE + 'value_types: [{id: v, base_type: string, constraints: {regex: "["}}]\n'
        )
        assert_at(error, "/value_types/0/constraints/regex")
        assert "does not compile" in error.message

    def test_enum_base_needs_values(self):
        error = only_error(BASE + "value_types: [{id: v, base_type: enum}]\n")
        assert_at(error, "/value_types/0/constraints")
        assert "enum_values" in error.message

    def test_ids_may_not_shadow_primitives(self):
        error = only_error(BASE + "value_types: [{id: string, base_type: string}]\n")
        assert_at(error, "/value_types/0/id")
        assert "shadows a primitive" in error.message

    def test_duplicate_id_across_sections(self):
        source = (
            BASE
            + "value_types: [{id: v, base_type: string}]\n"
            + "struct_types: [{id: v, fields: [{id: f, type: string}]}]\n"
        )
        errors = errors_of(source)
        assert any("already declared" in e.message for e in errors)


class TestStructTypes:
    def test_empty_fields(self):
        error = only_error(BASE + "struct_types: [{id: s, fields: []}]\n")
        assert_at(error, "/struct_types/0/fields")

    def test_bare_enum_rejected(self):
        error = only_error(BASE + "struct_types: [{id: s, fields: [{id: f, type: enum}]}]\n")
        assert_at(error, "/struct_types/0/fields/0/type")
        assert "bare 'enum'" in error.message

    def test_duplicate_field_id(self):
        source = (
            BASE + "struct_types: [{id: s, fields: "
            "[{id: f, type: string}, {id: f, type: string}]}]\n"
        )
        errors = errors_of(source)
        assert len(errors) == 1
        assert "declared twice" in errors[0].message

    def test_reference_cycle(self):
        source = (
            BASE
            + "struct_types:\n"
            + "  - id: a\n    fields: [{id: f, type: b}]\n"
            + "  - id: b\n    fields: [{id: g, type: a}]\n"
        )
        error = only_error(source)
        assert "struct reference cycle" in error.message
        assert "a -> b -> a" in error.message

    def test_self_reference(self):
        source = BASE + "struct_types: [{id: a, fields: [{id: f, type: a}]}]\n"
        error = only_error(source)
        assert "struct reference cycle" in error.message


class TestObjectTypes:
    def test_empty_properties(self):
        # empty properties also invalidates the identity reference (both real)
        error = error_at(
            BASE + "object_types: [{id: t, identity: [i], properties: []}]\n",
            "/object_types/0/properties",
        )
        assert "must not be empty" in error.message
        assert error.remediation

    def test_duplicate_property_id(self):
        source = (
            BASE
            + "object_types:\n  - id: t\n    identity: [i]\n    properties:\n"
            + "      - {id: i, type: string}\n      - {id: i, type: string}\n"
        )
        error = only_error(source)
        assert "declared twice" in error.message

    def test_identity_required(self):
        error = only_error(BASE + "object_types: [{id: t, properties: [{id: i, type: string}]}]\n")
        assert_at(error, "/object_types/0")
        assert "missing required key 'identity'" in error.message

    def test_composite_identity_rejected(self):
        source = (
            BASE
            + "object_types:\n  - id: t\n    identity: [a, b]\n    properties:\n"
            + "      - {id: a, type: string}\n      - {id: b, type: string}\n"
        )
        error = only_error(source)
        assert_at(error, "/object_types/0/identity")
        assert "exactly one property" in error.message

    def test_identity_must_name_declared_property(self):
        source = (
            BASE
            + "object_types: [{id: t, identity: [ghost], properties: [{id: i, type: string}]}]\n"
        )
        error = only_error(source)
        assert_at(error, "/object_types/0/identity")
        assert "not declared" in error.message

    def test_enum_property_needs_enum_values(self):
        source = (
            BASE + "object_types: [{id: t, identity: [i], properties: [{id: i, type: enum}]}]\n"
        )
        error = only_error(source)
        assert "enum_values" in error.message

    def test_default_outside_enum_values(self):
        source = (
            BASE + "object_types: [{id: t, identity: [i], properties: "
            "[{id: i, type: enum, default: z, validation: {enum_values: [a]}}]}]\n"
        )
        error = only_error(source)
        assert_at(error, "/object_types/0/properties/0/default")

    def test_reserved_metadata_keys(self):
        source = (
            BASE + "object_types: [{id: t, identity: [i], properties: "
            "[{id: i, type: string, metadata: {$odl: hack, description: dup, ok: 1}}]}]\n"
        )
        errors = errors_of(source)
        pointers = {e.pointer for e in errors}
        assert "/object_types/0/properties/0/metadata/$odl" in pointers
        assert "/object_types/0/properties/0/metadata/description" in pointers

    def test_unknown_property_key(self):
        source = (
            BASE + "object_types: [{id: t, identity: [i], properties: "
            "[{id: i, type: string, computed: f}]}]\n"
        )
        error = only_error(source)
        assert_at(error, "/object_types/0/properties/0/computed")
        assert "unknown key" in error.message

    def test_unknown_type_reference(self):
        source = (
            BASE + "object_types: [{id: t, identity: [i], properties: [{id: i, type: nosuch}]}]\n"
        )
        error = only_error(source)
        assert_at(error, "/object_types/0/properties/0/type")
        assert "does not resolve" in error.message


class TestLinkTypes:
    def test_unknown_endpoint(self):
        source = BASE + "link_types: [{id: l, from: a, to: b, cardinality: one-to-one}]\n"
        errors = errors_of(source)
        assert {e.pointer for e in errors} == {"/link_types/0/from", "/link_types/0/to"}

    def test_many_to_one_rejected_with_remediation(self):
        source = (
            BASE
            + "object_types: [{id: a, identity: [i], properties: [{id: i, type: string}]}]\n"
            + "link_types: [{id: l, from: a, to: a, cardinality: many-to-one}]\n"
        )
        error = only_error(source)
        assert_at(error, "/link_types/0/cardinality")
        assert "many-to-one" in error.message
        assert "inverse_name" in error.remediation

    def test_invalid_cardinality(self):
        source = (
            BASE
            + "object_types: [{id: a, identity: [i], properties: [{id: i, type: string}]}]\n"
            + "link_types: [{id: l, from: a, to: a, cardinality: sometimes}]\n"
        )
        error = only_error(source)
        assert_at(error, "/link_types/0/cardinality")

    def test_properties_schema_must_be_mapping(self):
        source = (
            BASE
            + "object_types: [{id: a, identity: [i], properties: [{id: i, type: string}]}]\n"
            + "link_types: [{id: l, from: a, to: a, cardinality: one-to-one, properties_schema: [1]}]\n"
        )
        error = only_error(source)
        assert_at(error, "/link_types/0/properties_schema")


class TestInterfaces:
    OBJECTS = (
        BASE
        + "object_types:\n"
        + "  - id: a\n    identity: [i]\n    properties: [{id: i, type: string}]\n"
        + "  - id: b\n    identity: [j]\n    properties: [{id: j, type: integer}]\n"
    )

    def test_unknown_member(self):
        error = only_error(
            self.OBJECTS + "interfaces: [{id: if, members: [a, z], required_properties: []}]\n"
        )
        assert_at(error, "/interfaces/0/members/1")

    def test_missing_required_property_on_member(self):
        source = (
            self.OBJECTS
            + "interfaces: [{id: if, members: [a], required_properties: [{id: ghost, type: string}]}]\n"
        )
        error = only_error(source)
        assert "does not declare required property 'ghost'" in error.message

    def test_incompatible_type(self):
        source = (
            self.OBJECTS
            + "interfaces: [{id: if, members: [b], required_properties: [{id: j, type: string}]}]\n"
        )
        error = only_error(source)
        assert "incompatible" in error.message

    def test_compatible_via_value_type_base(self):
        source = (
            "ontology: {id: x, version: 1.0.0}\n"
            "value_types: [{id: email, base_type: string}]\n"
            "object_types:\n"
            "  - id: a\n    identity: [i]\n    properties: [{id: i, type: email}]\n"
            "interfaces: [{id: if, members: [a], required_properties: [{id: i, type: string}]}]\n"
        )
        assert parse_odl(source).interfaces[0].required_properties[0].type == "string"

    def test_property_id_unique_across_required_and_optional(self):
        source = (
            self.OBJECTS
            + "interfaces: [{id: if, members: [a], required_properties: [{id: i, type: string}], "
            "optional_properties: [{id: i, type: string}]}]\n"
        )
        error = only_error(source)
        assert "declared twice" in error.message

    def test_empty_members(self):
        error = only_error(
            self.OBJECTS + "interfaces: [{id: if, members: [], required_properties: []}]\n"
        )
        assert_at(error, "/interfaces/0/members")


class TestActionTypes:
    OBJECTS = (
        BASE + "object_types: [{id: order, identity: [i], "
        "properties: [{id: i, type: string}, {id: status, type: string}]}]\n"
    )

    def test_id_grammar(self):
        error = only_error(self.OBJECTS + "action_types: [{id: approve}]\n")
        assert_at(error, "/action_types/0/id")
        assert "<object_type_id>.<verb>" in error.message

    def test_unknown_target(self):
        error = only_error(self.OBJECTS + "action_types: [{id: ghost.approve}]\n")
        assert_at(error, "/action_types/0/id")
        assert "not a declared object type" in error.message

    def test_effects_block_rejected(self):
        error = only_error(self.OBJECTS + "action_types: [{id: order.approve, effects: []}]\n")
        assert_at(error, "/action_types/0/effects")
        assert "side_effects" in error.remediation

    def test_security_block_rejected(self):
        error = only_error(
            self.OBJECTS + "action_types: [{id: order.approve, security: {audited: true}}]\n"
        )
        assert_at(error, "/action_types/0/security")
        assert "ADR-006" in error.remediation

    def test_undo_strategy_rejected_with_adr_remediation(self):
        source = (
            self.OBJECTS + "action_types: [{id: order.approve, undo: {strategy: inverse_action}}]\n"
        )
        # 'strategy' is unknown and 'rules' is missing — both are reported
        error = error_at(source, "/action_types/0/undo/strategy")
        assert "undo.rules" in error.remediation or "undo_rules" in error.remediation

    def test_undo_requires_rules_key(self):
        error = only_error(self.OBJECTS + "action_types: [{id: order.approve, undo: {}}]\n")
        assert_at(error, "/action_types/0/undo")
        assert "rules" in error.message

    def test_parameter_type_must_be_executable(self):
        source = (
            self.OBJECTS
            + "action_types: [{id: order.approve, parameters: [{id: p, type: geopoint}]}]\n"
        )
        error = only_error(source)
        assert_at(error, "/action_types/0/parameters/0/type")
        assert "not executable" in error.message

    def test_unknown_criteria_rule_type(self):
        source = (
            self.OBJECTS
            + "action_types: [{id: order.approve, submission_criteria: [{type: divination}]}]\n"
        )
        error = only_error(source)
        assert_at(error, "/action_types/0/submission_criteria/0")
        assert "unknown submission_criteria type" in error.message

    def test_criteria_missing_required_key(self):
        source = (
            self.OBJECTS
            + "action_types: [{id: order.approve, submission_criteria: [{type: status_check}]}]\n"
        )
        errors = errors_of(source)
        # both required keys of the rule are reported
        assert len(errors) == 2
        assert all("missing required key" in e.message for e in errors)
        missing = {e.message.split("'")[-2] for e in errors}
        assert missing == {"field", "value"}

    def test_criteria_field_must_reference_declared_property(self):
        source = (
            self.OBJECTS + "action_types: [{id: order.approve, submission_criteria: "
            "[{type: field_exists, field: ghost}]}]\n"
        )
        error = only_error(source)
        assert "undeclared property 'ghost'" in error.message

    def test_permission_check_requires_required_permission(self):
        source = (
            self.OBJECTS
            + "action_types: [{id: order.approve, submission_criteria: [{type: permission_check}]}]\n"
        )
        error = only_error(source)
        assert_at(error, "/action_types/0/required_permission")
        assert "permission_check" in error.message

    def test_webhook_url_scheme(self):
        source = (
            self.OBJECTS
            + "action_types: [{id: order.approve, side_effects: [{type: webhook, url: 'ftp://x'}]}]\n"
        )
        error = only_error(source)
        assert "http(s) URL" in error.message

    def test_field_update_must_reference_declared_property(self):
        source = (
            self.OBJECTS
            + "action_types: [{id: order.approve, side_effects: [{type: field_update, updates: {ghost: 1}}]}]\n"
        )
        error = only_error(source)
        assert "undeclared property 'ghost'" in error.message

    def test_undo_field_must_reference_declared_property(self):
        source = (
            self.OBJECTS
            + "action_types: [{id: order.approve, undo: {rules: [{type: field_revert, fields: [ghost]}]}}]\n"
        )
        error = only_error(source)
        assert "undeclared property 'ghost'" in error.message

    def test_approvals_unknown_key(self):
        source = self.OBJECTS + "action_types: [{id: order.approve, approvals: {roles: [x]}}]\n"
        # unknown 'roles' and missing 'required' are both reported
        error = error_at(source, "/action_types/0/approvals/roles")
        assert "unknown key" in error.message

    def test_bad_status(self):
        source = self.OBJECTS + "action_types: [{id: order.approve, status: meh}]\n"
        error = only_error(source)
        assert_at(error, "/action_types/0/status")
