"""Phase 1.3 markings — lattice algebra, 3-hop propagation, declassification, gates."""

from __future__ import annotations

import json
import uuid

import pytest
from django.conf import settings as _django_settings
from django.db import connections as _django_connections
from django.test import Client

from apps.governance.marking_lattice import Marking, MarkingError, MarkingLattice
from apps.governance.markings_service import (
    GATES,
    MarkingDenied,
    MarkingWidening,
    apply_gate,
    attach_marking,
    clearance_from_roles,
    declassify,
    effective_marking,
    gate_decision,
    join_derivation,
)
from apps.governance.models_markings import DeclassificationAudit, DeclassificationRule
from apps.governance.models_receipts import Receipt
from tests.auth_support import TokenSession, jwks_patched

_TEST_DB_NAME = "test_voyant_governance_markings"
_default_database = _django_settings.DATABASES.get("default", {})
_default_database.setdefault("TEST", {})["NAME"] = _TEST_DB_NAME
for _conn in _django_connections.all():
    _test_cfg = {**_conn.settings_dict.get("TEST", {}), **_default_database["TEST"]}
    _conn.settings_dict.update({**_default_database, "TEST": _test_cfg})

pytestmark = pytest.mark.django_db

_TOKENS = TokenSession()


@pytest.fixture(autouse=True)
def _identity():
    with jwks_patched():
        yield
        _TOKENS.unbind()


def _tenant() -> str:
    return f"tenant-mark-{uuid.uuid4().hex[:8]}"


# ── Lattice algebra (table-driven) ─────────────────────────────────────────


def test_lattice_join_is_most_restrictive_and_associative():
    lat = MarkingLattice()
    u = lat.parse("UNCLASSIFIED")
    c = lat.parse("CONFIDENTIAL")
    s = lat.parse("SECRET")
    eu = lat.parse("CONFIDENTIAL", ["EU-PERSONAL"])
    assert lat.join(u, c) == c
    assert lat.join(c, s) == s
    assert lat.join(u, eu) == eu
    assert lat.join(eu, s) == lat.parse("SECRET", ["EU-PERSONAL"])
    assert lat.join(lat.join(u, c), eu) == lat.join(u, lat.join(c, eu))
    assert lat.join_all([u, c, eu, s]) == lat.parse("SECRET", ["EU-PERSONAL"])


def test_lattice_allows_requires_level_and_compartments():
    lat = MarkingLattice()
    marking = lat.parse("CONFIDENTIAL", ["EU-PERSONAL"])
    assert lat.allows(lat.parse("CONFIDENTIAL", ["EU-PERSONAL"]), marking) is True
    assert lat.allows(lat.parse("SECRET", ["EU-PERSONAL"]), marking) is True
    assert lat.allows(lat.parse("CONFIDENTIAL"), marking) is False
    assert lat.allows(lat.parse("UNCLASSIFIED", ["EU-PERSONAL"]), marking) is False
    with pytest.raises(MarkingError):
        lat.parse("TOPSECRET")
    with pytest.raises(MarkingError):
        lat.parse("SECRET", ["MARS-EYES"])


def test_clearance_from_roles_fails_closed_for_unknown_roles():
    lat = MarkingLattice()
    assert clearance_from_roles([]) == lat.least()
    assert clearance_from_roles(["nonsense-role"]) == lat.least()
    assert clearance_from_roles(["secret-eu-reader"]) == lat.parse("SECRET", ["EU-PERSONAL"])


# ── 3-hop propagation + undeclared fail-closed ─────────────────────────────


def test_three_hop_derivation_ends_with_join_of_roots():
    tenant = _tenant()
    lat = MarkingLattice()
    root_a = lat.parse("CONFIDENTIAL", ["EU-PERSONAL"])
    root_b = lat.parse("SECRET")
    hop1 = join_derivation(tenant, inputs=[root_a, root_b], correlation_id="run-1")
    assert hop1 == lat.parse("SECRET", ["EU-PERSONAL"])
    hop2 = join_derivation(tenant, inputs=[hop1, lat.parse("UNCLASSIFIED")], correlation_id="run-2")
    assert hop2 == hop1
    hop3 = join_derivation(tenant, inputs=[hop2, hop1], correlation_id="run-3")
    assert hop3 == lat.parse("SECRET", ["EU-PERSONAL"])


def test_undeclared_input_gets_scope_max_and_is_audited():
    tenant = _tenant()
    lat = MarkingLattice()
    derived = join_derivation(
        tenant,
        inputs=[lat.parse("UNCLASSIFIED"), None],
        actor="system:builder",
        correlation_id="run-x",
        derivation_id="derivation-1",
    )
    assert derived == lat.greatest()
    receipt = Receipt.objects.get(
        tenant_id=tenant, action="marking.undeclared_input", resource_id="derivation-1"
    )
    assert receipt.details["undeclared_inputs"] == 1
    assert receipt.details["derived_marking"] == lat.greatest().as_dict()


# ── Attach + narrowing override ────────────────────────────────────────────


def test_property_override_may_narrow_never_widen():
    tenant = _tenant()
    row = attach_marking(
        tenant, resource_type="property", resource_id="Order.total", level="SECRET", actor="u1"
    )
    assert row.level == "SECRET"
    # Narrowing (from CONFIDENTIAL to SECRET) is allowed.
    attach_marking(
        tenant,
        resource_type="property",
        resource_id="Order.total",
        level="SECRET",
        compartments=["EU-PERSONAL"],
        actor="u1",
        parent={"level": "CONFIDENTIAL", "compartments": []},
    )
    with pytest.raises(MarkingWidening):
        attach_marking(
            tenant,
            resource_type="property",
            resource_id="Order.total",
            level="CONFIDENTIAL",
            actor="u1",
            parent={"level": "SECRET", "compartments": ["EU-PERSONAL"]},
        )
    assert (
        Receipt.objects.filter(tenant_id=tenant, action="marking.override_widen_denied").count()
        == 1
    )


# ── Declassification: role + reason + immutable audit ─────────────────────


def _rule(tenant: str) -> DeclassificationRule:
    return DeclassificationRule.objects.create(
        tenant_id=tenant,
        name="steward lowers confidential",
        from_level="CONFIDENTIAL",
        from_compartments=[],
        to_level="UNCLASSIFIED",
        to_compartments=[],
        roles=["data-steward"],
        reason_required=True,
        audit_required=True,
        active=True,
    )


def test_declassification_requires_role_reason_and_audits_every_attempt():
    tenant = _tenant()
    attach_marking(
        tenant, resource_type="table", resource_id="t1", level="CONFIDENTIAL", actor="u1"
    )
    rule = _rule(tenant)

    with pytest.raises(MarkingDenied) as no_role:
        declassify(
            tenant,
            rule_id=str(rule.id),
            resource_type="table",
            resource_id="t1",
            actor="u2",
            roles=["reader"],
            reason="GDPR request",
        )
    assert no_role.value.code == "role_required"
    assert DeclassificationAudit.objects.filter(tenant_id=tenant, decision="denied").count() == 1

    with pytest.raises(MarkingDenied) as no_reason:
        declassify(
            tenant,
            rule_id=str(rule.id),
            resource_type="table",
            resource_id="t1",
            actor="u3",
            roles=["data-steward"],
            reason="   ",
        )
    assert no_reason.value.code == "reason_required"

    row = declassify(
        tenant,
        rule_id=str(rule.id),
        resource_type="table",
        resource_id="t1",
        actor="u3",
        roles=["data-steward"],
        reason="GDPR request",
        correlation_id="run-9",
    )
    assert row.level == "UNCLASSIFIED"
    assert effective_marking(tenant, "table", "t1") == Marking("UNCLASSIFIED", frozenset())
    granted = DeclassificationAudit.objects.get(
        tenant_id=tenant, decision="granted", resource_id="t1"
    )
    assert granted.actor == "u3"
    assert granted.reason == "GDPR request"
    assert granted.correlation_id == "run-9"
    assert granted.before["level"] == "CONFIDENTIAL"
    assert granted.after["level"] == "UNCLASSIFIED"
    with pytest.raises(ValueError):
        granted.save()
    assert (
        Receipt.objects.filter(
            tenant_id=tenant, action="marking.declassified", resource_id="t1"
        ).count()
        == 1
    )
    assert (
        Receipt.objects.filter(
            tenant_id=tenant, action="marking.declassification_denied", resource_id="t1"
        ).count()
        == 2
    )


# ── Shared gate conformance across every read gate ─────────────────────────


def test_all_gates_share_one_decision():
    tenant = _tenant()
    secret = Marking("SECRET", frozenset({"EU-PERSONAL"}))
    records = [
        {
            "resource_type": "table",
            "resource_id": "open",
            "marking": {"level": "UNCLASSIFIED"},
            "v": 1,
        },
        {
            "resource_type": "table",
            "resource_id": "secret",
            "marking": {"level": "SECRET", "compartments": ["EU-PERSONAL"]},
            "v": 2,
        },
    ]
    for gate in GATES:
        assert (
            gate_decision(tenant, gate=gate, marking=secret, roles=["secret-eu-reader"], actor="u1")
            is True
        )
        assert (
            gate_decision(
                tenant, gate=gate, marking=secret, roles=["confidential-reader"], actor="u1"
            )
            is False
        )
        allowed = apply_gate(
            tenant, gate=gate, records=records, roles=["confidential-reader"], actor="u1"
        )
        assert allowed == [{"resource_type": "table", "resource_id": "open", "v": 1}]
    denials = Receipt.objects.filter(tenant_id=tenant, action="marking.access_denied")
    assert denials.count() == len(GATES) * 2


# ── API surface ────────────────────────────────────────────────────────────


def _headers(tenant: str) -> dict[str, str]:
    return _TOKENS.headers(tenant=tenant, uid=f"u-{tenant}", bind_context=False)


def test_marking_api_attach_list_rules_declassify_and_gate():
    tenant = _tenant()
    client = Client()
    headers = _headers(tenant)

    lattice = client.get("/v1/governance/markings/lattice", headers=headers)
    assert lattice.status_code == 200, lattice.content
    assert "CONFIDENTIAL" in lattice.json()["levels"]

    attached = client.post(
        "/v1/governance/markings/attachments",
        data=json.dumps(
            {
                "resource_type": "dataset",
                "resource_id": "ds-1",
                "level": "CONFIDENTIAL",
                "compartments": [],
            }
        ),
        content_type="application/json",
        headers=headers,
    )
    assert attached.status_code == 200, attached.content

    listed = client.get("/v1/governance/markings/attachments", headers=headers)
    assert listed.status_code == 200
    assert listed.json()[0]["resource_id"] == "ds-1"

    rule = client.post(
        "/v1/governance/markings/rules",
        data=json.dumps(
            {
                "name": "steward",
                "from_level": "CONFIDENTIAL",
                "to_level": "UNCLASSIFIED",
                "roles": ["data-steward"],
            }
        ),
        content_type="application/json",
        headers=headers,
    )
    assert rule.status_code == 200, rule.content
    rule_id = rule.json()["id"]

    denied = client.post(
        "/v1/governance/markings/declassify",
        data=json.dumps(
            {
                "rule_id": rule_id,
                "resource_type": "dataset",
                "resource_id": "ds-1",
                "roles": ["reader"],
                "reason": "x",
            }
        ),
        content_type="application/json",
        headers=headers,
    )
    assert denied.status_code == 403

    granted = client.post(
        "/v1/governance/markings/declassify",
        data=json.dumps(
            {
                "rule_id": rule_id,
                "resource_type": "dataset",
                "resource_id": "ds-1",
                "roles": ["data-steward"],
                "reason": "approved request",
            }
        ),
        content_type="application/json",
        headers=headers,
    )
    assert granted.status_code == 200, granted.content
    assert granted.json()["level"] == "UNCLASSIFIED"

    gate = client.post(
        "/v1/governance/markings/gate-check",
        data=json.dumps(
            {"gate": "mcp", "marking": {"level": "SECRET"}, "roles": ["confidential-reader"]}
        ),
        content_type="application/json",
        headers=headers,
    )
    assert gate.status_code == 200
    assert gate.json()["allowed"] is False
