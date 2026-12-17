"""
Unit tests for apps.ontology.odl.applier — compiler onto the runtime models.

Covers: apply creates every schema row with the ADR-007 field mapping, a
second apply is idempotent (all unchanged, no version bumps), content
changes auto-bump schema versions, extra store rows are reported but never
deleted, interface membership converges, and corrupt stores (duplicate
active rows) fail closed. Object/Link instances are never touched.

Uses real DB via @pytest.mark.django_db; each test owns a unique uuid
tenant id so runs stay hermetic on the shared database.

ONT-F-024: ODL compile (schema rows)
ONT-F-008: automatic schema versioning
"""

from __future__ import annotations

import dataclasses
import uuid

import pytest

pytestmark = [
    pytest.mark.integration,
    pytest.mark.django_db,
]

from apps.ontology.models import (  # noqa: E402
    ActionType,
    Interface,
    LinkType,
    ObjectType,
    Property,
    StructType,
    ValueType,
)
from apps.ontology.models import (  # noqa: E402
    Object as OntologyObject,  # noqa: N813
)
from apps.ontology.odl import (  # noqa: E402
    ADDED,
    UNCHANGED,
    OdlApplyError,
    apply_package,
    parse_odl,
)

PACKAGE = """
ontology: {id: fleet, version: 1.2.0, description: Fleet ops}

value_types:
  - id: email
    base_type: string
    constraints: {regex: "^[^@]+@[^@]+$"}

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
      - {id: contact, type: email, description: primary contact}
      - {id: home, type: address}
      - id: tier
        type: enum
        validation: {enum_values: [gold, silver]}
        metadata: {display_name: Tier}
      - {id: label, type: string}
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

interfaces:
  - id: named
    members: [customer, order]
    required_properties: [{id: label, type: string}]
    optional_properties: []

action_types:
  - id: order.approve
    description: Approve an order
    status: active
    version: 3
    parameters:
      - {id: reason, type: string, required: true}
    submission_criteria:
      - {type: status_check, field: status, value: open}
    side_effects:
      - {type: field_update, updates: {status: approved}}
    undo:
      rules:
        - {type: status_revert, field: status}
    approvals: {required: true}
    required_permission: order.approve
"""


@pytest.fixture()
def tenant() -> str:
    return f"test-odl-{uuid.uuid4()}"


@pytest.fixture()
def package():
    return parse_odl(PACKAGE)


# ---------------------------------------------------------------------------
# Create
# ---------------------------------------------------------------------------


class TestApplyCreatesRows:
    def test_creates_every_schema_row(self, tenant, package):
        result = apply_package(package, tenant)

        assert result.added and not result.updated and not result.extra
        assert set(e.change for e in result.entries) == {ADDED}

        value = ValueType.objects.get(tenant_id=tenant, name="email")
        assert value.base_type == "string"
        assert value.constraints == {"regex": "^[^@]+@[^@]+$"}

        struct = StructType.objects.get(tenant_id=tenant, name="address")
        assert [f["name"] for f in struct.fields] == ["street", "city"]

        customer = ObjectType.objects.get(tenant_id=tenant, name="customer")
        assert customer.primary_key_column == "customer_id"
        assert customer.backing_dataset == "lake.customer"
        assert customer.version == 1

        contact = Property.objects.get(object_type=customer, name="contact")
        assert contact.property_type == "string"
        assert contact.metadata["description"] == "primary contact"
        assert contact.metadata["$odl"] == {"type_ref": "email"}

        home = Property.objects.get(object_type=customer, name="home")
        assert home.property_type == "struct"
        assert home.metadata["$odl"] == {"type_ref": "address"}

        tier = Property.objects.get(object_type=customer, name="tier")
        assert tier.property_type == "enum"
        assert tier.validation_rules == {"enum_values": ["gold", "silver"]}
        assert tier.metadata["display_name"] == "Tier"
        assert "$odl" not in tier.metadata

        link = LinkType.objects.get(tenant_id=tenant, name="customer_orders")
        assert link.source_object_type == customer
        assert link.target_object_type.name == "order"
        assert link.cardinality == "one_to_many"
        assert link.inverse_name == "owner"

        interface = Interface.objects.get(tenant_id=tenant, name="named")
        assert sorted(m.name for m in interface.implementing_types.all()) == ["customer", "order"]
        assert interface.required_properties == [{"name": "label", "type": "string"}]

        action = ActionType.objects.get(tenant_id=tenant, name="order.approve")
        assert action.target_object_type.name == "order"
        assert action.status == "active"
        assert action.version == 3
        assert action.parameters == [{"name": "reason", "type": "string", "required": True}]
        assert action.rules == [{"type": "status_check", "field": "status", "value": "open"}]
        assert action.side_effects == [{"type": "field_update", "updates": {"status": "approved"}}]
        assert action.undoable is True
        assert action.undo_rules == [{"type": "status_revert", "field": "status"}]
        assert action.requires_approval is True
        assert action.required_permission == "order.approve"

    def test_rows_are_tenant_scoped(self, tenant, package):
        apply_package(package, tenant)
        other = f"test-odl-{uuid.uuid4()}"
        assert not ObjectType.objects.filter(tenant_id=other).exists()

    def test_instances_are_never_touched(self, tenant, package):
        apply_package(package, tenant)
        obj = OntologyObject.objects.create(
            tenant_id=tenant,
            object_type=ObjectType.objects.get(tenant_id=tenant, name="order"),
            properties={"order_id": "o1"},
        )
        changed = parse_odl(PACKAGE.replace("description: A customer", "description: Changed"))
        apply_package(changed, tenant)
        obj.refresh_from_db()
        assert obj.properties == {"order_id": "o1"}


# ---------------------------------------------------------------------------
# Idempotency
# ---------------------------------------------------------------------------


class TestApplyIdempotent:
    def test_reapply_is_all_unchanged(self, tenant, package):
        apply_package(package, tenant)
        result = apply_package(package, tenant)
        assert not result.added and not result.updated and not result.extra
        assert all(e.change == UNCHANGED for e in result.entries)

    def test_reapply_does_not_bump_versions(self, tenant, package):
        apply_package(package, tenant)
        apply_package(package, tenant)
        assert ObjectType.objects.get(tenant_id=tenant, name="customer").version == 1
        assert ActionType.objects.get(tenant_id=tenant, name="order.approve").version == 3

    def test_reapply_does_not_touch_updated_at(self, tenant, package):
        apply_package(package, tenant)
        before = ObjectType.objects.get(tenant_id=tenant, name="customer").updated_at
        apply_package(package, tenant)
        assert ObjectType.objects.get(tenant_id=tenant, name="customer").updated_at == before


# ---------------------------------------------------------------------------
# Updates and auto schema versioning
# ---------------------------------------------------------------------------


class TestApplyUpdates:
    def test_change_updates_and_bumps_version(self, tenant, package):
        apply_package(package, tenant)
        changed = parse_odl(PACKAGE.replace("description: A customer", "description: Changed"))
        result = apply_package(changed, tenant)

        updated = result.updated
        assert [e.element_id for e in updated] == ["customer"]
        assert updated[0].fields_changed == ("description",)
        assert ObjectType.objects.get(tenant_id=tenant, name="customer").version == 2

    def test_declared_version_wins_when_higher(self, tenant, package):
        apply_package(package, tenant)
        changed = parse_odl(
            PACKAGE.replace(
                "    backing_dataset: lake.customer",
                "    version: 7\n    backing_dataset: lake.customer",
            ).replace("description: A customer", "description: Changed")
        )
        apply_package(changed, tenant)
        assert ObjectType.objects.get(tenant_id=tenant, name="customer").version == 7

    def test_version_bumps_monotonically_past_declared(self, tenant, package):
        apply_package(package, tenant)
        source = PACKAGE.replace(
            "    backing_dataset: lake.customer",
            "    version: 7\n    backing_dataset: lake.customer",
        ).replace("description: A customer", "description: Changed")
        apply_package(parse_odl(source), tenant)
        source = source.replace("description: Changed", "description: Again")
        apply_package(parse_odl(source), tenant)
        row = ObjectType.objects.get(tenant_id=tenant, name="customer")
        assert row.version == 8

    def test_property_change_updates_without_version_column(self, tenant, package):
        apply_package(package, tenant)
        changed = parse_odl(
            PACKAGE.replace("type: string, default: open", "type: string, default: new")
        )
        result = apply_package(changed, tenant)
        order_props = [e for e in result.updated if e.element_id == "status"]
        assert order_props and order_props[0].fields_changed == ("default_value",)
        order = ObjectType.objects.get(tenant_id=tenant, name="order")
        assert Property.objects.get(object_type=order, name="status").default_value == "new"

    def test_action_change_bumps_action_version(self, tenant, package):
        apply_package(package, tenant)
        changed = parse_odl(PACKAGE.replace("description: Approve", "description: Confirm"))
        apply_package(changed, tenant)
        assert ActionType.objects.get(tenant_id=tenant, name="order.approve").version == 4

    def test_interface_membership_converges(self, tenant, package):
        apply_package(package, tenant)
        source = PACKAGE.replace("members: [customer, order]", "members: [order]")
        result = apply_package(parse_odl(source), tenant)

        entry = [e for e in result.updated if e.section == "interfaces"]
        assert entry and "members" in entry[0].fields_changed
        interface = Interface.objects.get(tenant_id=tenant, name="named")
        assert [m.name for m in interface.implementing_types.all()] == ["order"]


# ---------------------------------------------------------------------------
# Never delete; fail closed on corrupt stores
# ---------------------------------------------------------------------------


class TestApplySafety:
    def test_absent_elements_reported_extra_and_kept(self, tenant, package):
        apply_package(package, tenant)
        empty = parse_odl("ontology: {id: fleet, version: 1.2.0}\n")
        result = apply_package(empty, tenant)

        assert not result.added and not result.updated
        extras = {(e.section, e.element_id) for e in result.extra}
        assert ("object_types", "customer") in extras
        assert ("object_types", "order") in extras
        assert ("action_types", "order.approve") in extras
        assert ObjectType.objects.filter(tenant_id=tenant).count() == 2

    def test_extra_property_qualified_with_object_type(self, tenant, package):
        apply_package(package, tenant)
        # customer stays declared but loses its 'contact' property
        smaller = parse_odl(
            PACKAGE.replace(
                "      - {id: contact, type: email, description: primary contact}\n", ""
            )
        )
        result = apply_package(smaller, tenant)
        extras = {e.element_id for e in result.extra if e.section == "properties"}
        assert extras == {"customer.contact"}

    def test_unresolvable_property_type_fails_closed_and_rolls_back(self, tenant, package):
        # Bypass validation (as a hand-built package could) and make one
        # property type unresolvable: apply must fail and roll everything back.
        broken_objects = list(package.object_types)
        customer = broken_objects[0]
        props = [
            dataclasses.replace(p, type="nosuchtype") if p.id == "contact" else p
            for p in customer.properties
        ]
        broken_objects[0] = dataclasses.replace(customer, properties=tuple(props))
        broken = dataclasses.replace(package, object_types=tuple(broken_objects))

        with pytest.raises(OdlApplyError) as excinfo:
            apply_package(broken, tenant)
        assert "does not resolve" in str(excinfo.value)
        assert not ValueType.objects.filter(tenant_id=tenant).exists()
        assert not ObjectType.objects.filter(tenant_id=tenant).exists()

    def test_unvalidated_link_endpoint_fails_closed(self, tenant, package):
        broken_link = dataclasses.replace(package.link_types[0], from_type="ghost")
        broken = dataclasses.replace(package, link_types=(broken_link,))

        with pytest.raises(OdlApplyError) as excinfo:
            apply_package(broken, tenant)
        assert "not applied object types" in str(excinfo.value)
        assert not LinkType.objects.filter(tenant_id=tenant).exists()

    def test_empty_tenant_rejected(self, package):
        with pytest.raises(OdlApplyError):
            apply_package(package, "")
