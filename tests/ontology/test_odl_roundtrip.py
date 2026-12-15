"""
Unit tests for apps.ontology.odl — ODL -> models -> ODL round-trip fidelity.

Covers: export of applied packages reproduces the source document exactly
(canonical text level), re-apply of an exported package is a no-op, export
fails closed on store rows that cannot be represented as valid ODL, and
foreign tenants' rows never leak into an export. Uses real DB via
@pytest.mark.django_db; each test owns a unique uuid tenant id.

ONT-F-025: ODL export (round-trip)
"""

from __future__ import annotations

import uuid

import pytest

pytestmark = [
    pytest.mark.integration,
    pytest.mark.django_db,
]

from django.utils import timezone  # noqa: E402

from apps.ontology.models import ActionType, ObjectType, Property  # noqa: E402
from apps.ontology.odl import (  # noqa: E402
    UNCHANGED,
    OdlExportError,
    apply_package,
    export_package,
    parse_odl,
    render_odl,
)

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
    properties_schema: {type: object}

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


@pytest.fixture()
def tenant() -> str:
    return f"test-odl-{uuid.uuid4()}"


@pytest.fixture()
def package():
    return parse_odl(PACKAGE)


def exported_text(tenant: str, package) -> str:
    return render_odl(export_package(tenant, header=package.header))


# ---------------------------------------------------------------------------
# Round-trip fidelity
# ---------------------------------------------------------------------------


class TestRoundTrip:
    def test_export_reproduces_source_canonically(self, tenant, package):
        apply_package(package, tenant)
        source_canonical = render_odl(package)
        assert exported_text(tenant, package) == source_canonical

    def test_reparsed_export_package_equals_parsed_source(self, tenant, package):
        apply_package(package, tenant)
        reexported = export_package(tenant, header=package.header)
        assert parse_odl(render_odl(reexported)) == package

    def test_reapply_of_exported_package_is_noop(self, tenant, package):
        apply_package(package, tenant)
        reexported = export_package(tenant, header=package.header)
        result = apply_package(reexported, tenant)
        assert all(e.change == UNCHANGED for e in result.entries)

    def test_round_trip_after_content_change(self, tenant, package):
        apply_package(package, tenant)
        changed = parse_odl(PACKAGE.replace("description: A customer", "description: Changed"))
        apply_package(changed, tenant)
        # The store is authoritative: the content change auto-bumped the
        # customer version to 2, and export reports that (store truth).
        expected = parse_odl(
            PACKAGE.replace("description: A customer", "description: Changed").replace(
                "    backing_dataset: lake.customer",
                "    version: 2\n    backing_dataset: lake.customer",
            )
        )
        assert exported_text(tenant, changed) == render_odl(expected)

    def test_export_is_deterministic(self, tenant, package):
        apply_package(package, tenant)
        assert exported_text(tenant, package) == exported_text(tenant, package)

    def test_empty_tenant_exports_empty_package(self, tenant, package):
        text = exported_text(tenant, package)
        assert parse_odl(text) == parse_odl("ontology: {id: fleet, version: 1.2.0, "
                                            "description: Fleet ops ontology, "
                                            "markings: [pii, restricted]}\n")


# ---------------------------------------------------------------------------
# Fail-closed export of unrepresentable store state
# ---------------------------------------------------------------------------


class TestExportFailsClosed:
    def test_malformed_odl_provenance(self, tenant, package):
        apply_package(package, tenant)
        prop = Property.objects.get(tenant_id=tenant, name="contact", object_type__name="customer")
        prop.metadata = {"$odl": "garbage"}
        prop.save(update_fields=["metadata", "updated_at"])
        with pytest.raises(OdlExportError) as excinfo:
            export_package(tenant, header=package.header)
        assert "$odl" in str(excinfo.value)

    def test_dangling_type_reference(self, tenant, package):
        apply_package(package, tenant)
        prop = Property.objects.get(tenant_id=tenant, name="contact", object_type__name="customer")
        prop.metadata = {"$odl": {"type_ref": "vanished"}}
        prop.save(update_fields=["metadata", "updated_at"])
        with pytest.raises(OdlExportError) as excinfo:
            export_package(tenant, header=package.header)
        assert "does not resolve" in str(excinfo.value)

    def test_primary_key_without_matching_property(self, tenant, package):
        apply_package(package, tenant)
        row = ObjectType.objects.get(tenant_id=tenant, name="order")
        row.primary_key_column = "ghost"
        row.save(update_fields=["primary_key_column", "updated_at"])
        with pytest.raises(OdlExportError) as excinfo:
            export_package(tenant, header=package.header)
        assert "has no matching property" in str(excinfo.value)

    def test_undo_rules_on_non_undoable_action(self, tenant, package):
        apply_package(package, tenant)
        row = ActionType.objects.get(tenant_id=tenant, name="order.approve")
        row.undoable = False
        row.save(update_fields=["undoable", "updated_at"])
        with pytest.raises(OdlExportError) as excinfo:
            export_package(tenant, header=package.header)
        assert "not representable" in str(excinfo.value)

    def test_rule_referencing_undeclared_property(self, tenant, package):
        apply_package(package, tenant)
        row = ActionType.objects.get(tenant_id=tenant, name="order.approve")
        row.rules = [{"type": "field_exists", "field": "ghost"}]
        row.save(update_fields=["rules", "updated_at"])
        with pytest.raises(OdlExportError) as excinfo:
            export_package(tenant, header=package.header)
        assert "undeclared property 'ghost'" in str(excinfo.value)

    def test_foreign_rule_vocabulary(self, tenant, package):
        apply_package(package, tenant)
        row = ActionType.objects.get(tenant_id=tenant, name="order.approve")
        row.side_effects = [{"type": "divination"}]
        row.save(update_fields=["side_effects", "updated_at"])
        with pytest.raises(OdlExportError) as excinfo:
            export_package(tenant, header=package.header)
        assert "not valid ODL" in str(excinfo.value)


# ---------------------------------------------------------------------------
# Tenant isolation
# ---------------------------------------------------------------------------


class TestExportScope:
    UNREFERENCED = """
ontology: {id: fleet, version: 1.2.0, description: Fleet ops ontology,
           markings: [pii, restricted]}
object_types:
  - id: orphan
    identity: [i]
    properties: [{id: i, type: string}]
"""

    def test_other_tenants_never_leak(self, tenant, package):
        apply_package(package, tenant)
        other = f"test-odl-{uuid.uuid4()}"
        apply_package(parse_odl(PACKAGE), other)
        text = exported_text(tenant, package)
        assert text == render_odl(package)

    def test_soft_deleted_rows_excluded(self, tenant):
        package = parse_odl(self.UNREFERENCED)
        apply_package(package, tenant)
        row = ObjectType.objects.get(tenant_id=tenant, name="orphan")
        row.deleted_at = timezone.now()
        row.save(update_fields=["deleted_at", "updated_at"])
        parsed = parse_odl(exported_text(tenant, package))
        assert parsed.object_types == ()
        assert "orphan" not in exported_text(tenant, package)

    def test_link_to_soft_deleted_endpoint_fails_closed(self, tenant, package):
        apply_package(package, tenant)
        row = ObjectType.objects.get(tenant_id=tenant, name="customer")
        row.deleted_at = timezone.now()
        row.save(update_fields=["deleted_at", "updated_at"])
        with pytest.raises(OdlExportError) as excinfo:
            export_package(tenant, header=package.header)
        assert "not an active exported object type" in str(excinfo.value)
