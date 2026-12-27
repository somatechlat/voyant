"""[R3] AC registry — screen 09 markings propagation, AC-09-024…027.

Bind the annex AC register (``docs/design/screens/09-governance-lineage.md``
§5.14) to the working tree and the live stack. Each test quotes its acceptance
criterion verbatim in the docstring.
"""

from __future__ import annotations

import json
import uuid
from types import SimpleNamespace

import pytest
from django.test import Client

from apps.governance.marking_lattice import Marking, MarkingLattice
from apps.governance.markings_service import (
    GATES,
    MarkingDenied,
    MarkingWidening,
    attach_marking,
    declassify,
    effective_marking,
    gate_decision,
)
from apps.governance.models_markings import DeclassificationAudit, DeclassificationRule
from apps.governance.models_receipts import Receipt
from apps.llm_providers.context_gate import filter_llm_context
from apps.mcp.gateway import Caller, invoke_tool
from apps.ontology.models import Object, ObjectType, Property
from tests.auth_support import TokenSession, jwks_patched

pytestmark = pytest.mark.django_db

_TOKENS = TokenSession()


@pytest.fixture(autouse=True)
def _identity():
    with jwks_patched():
        yield
        _TOKENS.unbind()


def _tenant() -> str:
    return f"tenant-ac09-{uuid.uuid4().hex[:8]}"


# AC-09-024 — "A derived artifact's marking is the most-restrictive join of
# every declared input (max level, union of compartments) and an undeclared
# input gives the scope-max marking with a receipt; every derivation lineage
# edge records `run.facets.markings` with its inputs and result, and a 3-hop
# derivation chain ends with the join of its roots."


def test_ac_09_024_derivation_join_lineage_facet_and_three_hop_chain():
    from apps.lineage.markings_facet import MARKINGS_FACET, emit_marked_build
    from apps.lineage.models import LineageEdge

    tenant = _tenant()
    lat = MarkingLattice()
    root_a = lat.parse("CONFIDENTIAL", ["EU-PERSONAL"])
    root_b = lat.parse("SECRET")
    joined = lat.parse("SECRET", ["EU-PERSONAL"])

    hop1 = emit_marked_build(
        tenant_id=tenant,
        realm="ac-realm",
        inputs="dataset:a",
        outputs="dataset:b",
        process="action:h1",
        input_markings=[root_a, root_b],
        actor="u1",
        correlation_id="c1",
    )
    hop2 = emit_marked_build(
        tenant_id=tenant,
        realm="ac-realm",
        inputs="dataset:b",
        outputs="dataset:c",
        process="action:h2",
        input_markings=[hop1, lat.parse("UNCLASSIFIED")],
        actor="u1",
        correlation_id="c2",
    )
    hop3 = emit_marked_build(
        tenant_id=tenant,
        realm="ac-realm",
        inputs="dataset:c",
        outputs="dataset:d",
        process="action:h3",
        input_markings=[hop2],
        actor="u1",
        correlation_id="c3",
    )
    assert hop3 == joined
    edges = LineageEdge.objects.filter(tenant_id=tenant, metadata__has_key=MARKINGS_FACET)
    assert edges.exists()
    for edge in edges:
        assert edge.metadata[MARKINGS_FACET]["result"] == joined.as_dict()

    undeclared = emit_marked_build(
        tenant_id=tenant,
        realm="ac-realm",
        inputs="dataset:a",
        outputs="dataset:z",
        input_markings=[lat.parse("UNCLASSIFIED"), None],
        actor="u1",
        correlation_id="c4",
        derivation_id="undeclared-1",
    )
    assert undeclared == lat.greatest()
    assert Receipt.objects.filter(
        tenant_id=tenant, action="marking.undeclared_input", resource_id="undeclared-1"
    ).exists()


# AC-09-025 — "One shared marking decision answers identically at the SQL, REST,
# GraphQL, MCP, search, LLM-context and export gates; GraphQL, MCP, search and
# LLM-context drop or deny every object, property or record whose stored marking
# the caller clearance does not dominate, write a denial receipt, and no read
# path bypasses the gate."


def test_ac_09_025_shared_gate_blocks_graphql_mcp_search_and_llm_paths():
    tenant = _tenant()
    secret = Marking("SECRET", frozenset({"EU-PERSONAL"}))
    for gate in GATES:
        assert gate_decision(tenant, gate=gate, marking=secret, roles=["secret-eu-reader"]) is True
        assert (
            gate_decision(tenant, gate=gate, marking=secret, roles=["confidential-reader"]) is False
        )

    ot = ObjectType.objects.create(tenant_id=tenant, name=f"Case-{uuid.uuid4().hex[:6]}")
    Property.objects.create(tenant_id=tenant, object_type=ot, name="ssn", property_type="string")
    obj = Object.objects.create(
        tenant_id=tenant, object_type=ot, properties={"ssn": "1234", "ok": "yes"}
    )
    attach_marking(
        tenant,
        resource_type="property",
        resource_id=f"{ot.name}.ssn",
        level="SECRET",
        actor="u1",
    )

    # GraphQL drops the secret property key for a confidential reader.
    headers = _TOKENS.headers(
        tenant=tenant, roles=("voyant-admin", "confidential-reader"), uid="u-gql"
    )
    resp = Client().post(
        "/graphql",
        data=json.dumps({"query": "{ ontologyObjects { id properties } }"}),
        content_type="application/json",
        headers=headers,
    )
    assert resp.status_code == 200
    props = resp.json()["data"]["ontologyObjects"][0]["properties"]
    props = json.loads(props) if isinstance(props, str) else props
    assert props == {"ok": "yes"}

    # MCP denies a single marked object for the same clearance.
    attach_marking(
        tenant,
        resource_type="object_instance",
        resource_id=str(obj.id),
        level="SECRET",
        actor="u1",
    )
    caller = Caller(
        tenant_id=tenant,
        subject="agent-1",
        realm="ac-realm",
        roles=("confidential-reader",),
        permissions=("execute:tool:voyant.ontology.objects.get",),
    )
    denied = invoke_tool(caller, "voyant.ontology.objects.get", {"object_id": str(obj.id)})
    assert denied.status == "denied" and denied.result is None

    # LLM context allowlist drops the marked record.
    attach_marking(
        tenant, resource_type="dataset", resource_id="secret-doc", level="SECRET", actor="u1"
    )
    kept = filter_llm_context(
        tenant,
        records=[{"id": "secret-doc", "resource_type": "dataset", "resource_id": "secret-doc"}],
        roles=["confidential-reader"],
        actor="u-llm",
    )
    assert kept == []

    # Search gate helper refuses the same record.
    from apps.search.api import _search_record_allowed

    request = SimpleNamespace(auth=SimpleNamespace(roles=["confidential-reader"], user_id="u-s"))
    item = SimpleNamespace(
        id="secret-doc", metadata={"tenant_id": tenant, "resource_type": "dataset"}
    )
    assert _search_record_allowed(tenant, request, item) is False

    gates_seen = set(
        Receipt.objects.filter(tenant_id=tenant, action="marking.access_denied").values_list(
            "details__gate", flat=True
        )
    )
    assert {"graphql", "mcp", "llm", "search"} <= gates_seen


# AC-09-026 — "Declassification requires an active rule matching the source
# marking, a role held at call time and (when required) a non-empty reason;
# every granted or denied attempt writes an immutable `DeclassificationAudit`
# row plus a receipt, and property or object-instance overrides only narrow
# with widening refused and receipted."


def test_ac_09_026_declassification_role_reason_audit_and_narrowing_overrides():
    tenant = _tenant()
    attach_marking(
        tenant, resource_type="table", resource_id="t1", level="CONFIDENTIAL", actor="u1"
    )
    rule = DeclassificationRule.objects.create(
        tenant_id=tenant,
        name="steward rule",
        from_level="CONFIDENTIAL",
        from_compartments=[],
        to_level="UNCLASSIFIED",
        to_compartments=[],
        roles=["data-steward"],
        reason_required=True,
        audit_required=True,
        active=True,
    )
    with pytest.raises(MarkingDenied) as no_role:
        declassify(
            tenant,
            rule_id=str(rule.id),
            resource_type="table",
            resource_id="t1",
            actor="u2",
            roles=["reader"],
            reason="GDPR",
        )
    assert no_role.value.code == "role_required"
    with pytest.raises(MarkingDenied) as no_reason:
        declassify(
            tenant,
            rule_id=str(rule.id),
            resource_type="table",
            resource_id="t1",
            actor="u3",
            roles=["data-steward"],
            reason="  ",
        )
    assert no_reason.value.code == "reason_required"
    row = declassify(
        tenant,
        rule_id=str(rule.id),
        resource_type="table",
        resource_id="t1",
        actor="u3",
        roles=["data-steward"],
        reason="approved request",
        correlation_id="run-1",
    )
    assert row.level == "UNCLASSIFIED"
    assert effective_marking(tenant, "table", "t1") == Marking("UNCLASSIFIED", frozenset())
    granted = DeclassificationAudit.objects.get(tenant_id=tenant, decision="granted")
    with pytest.raises(ValueError):
        granted.save()
    assert DeclassificationAudit.objects.filter(tenant_id=tenant, decision="denied").count() == 2
    assert (
        Receipt.objects.filter(tenant_id=tenant, action="marking.declassification_denied").count()
        == 2
    )
    assert Receipt.objects.filter(tenant_id=tenant, action="marking.declassified").count() == 1

    with pytest.raises(MarkingWidening):
        attach_marking(
            tenant,
            resource_type="property",
            resource_id="Order.total",
            level="CONFIDENTIAL",
            actor="u1",
            parent={"level": "SECRET", "compartments": []},
        )
    assert Receipt.objects.filter(tenant_id=tenant, action="marking.override_widen_denied").exists()


# AC-09-027 — "The marking API under `/v1/governance/markings` serves the
# lattice, attachment list/attach/detach, declassification rules, declassify,
# gate-check, filter and join; unknown levels or compartments are refused with
# 400 and an unapproved declassification with 403."


def test_ac_09_027_marking_api_serves_lattice_attachments_rules_and_gate():
    tenant = _tenant()
    headers = _TOKENS.headers(tenant=tenant, roles=("voyant-admin",), uid=f"u-{tenant}")
    client = Client()

    lattice = client.get("/v1/governance/markings/lattice", headers=headers)
    assert lattice.status_code == 200
    assert "SECRET" in lattice.json()["levels"]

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
    assert attached.status_code == 200
    bad = client.post(
        "/v1/governance/markings/attachments",
        data=json.dumps({"resource_type": "dataset", "resource_id": "ds-2", "level": "TOPSECRET"}),
        content_type="application/json",
        headers=headers,
    )
    assert bad.status_code == 400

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
    assert rule.status_code == 200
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
    assert granted.status_code == 200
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
    filtered = client.post(
        "/v1/governance/markings/filter",
        data=json.dumps(
            {
                "gate": "search",
                "records": [
                    {"resource_id": "open", "marking": {"level": "UNCLASSIFIED"}, "v": 1},
                    {"resource_id": "secret", "marking": {"level": "SECRET"}, "v": 2},
                ],
                "roles": ["confidential-reader"],
            }
        ),
        content_type="application/json",
        headers=headers,
    )
    assert filtered.status_code == 200
    assert [row["v"] for row in filtered.json()["rows"]] == [1]

    joined = client.post(
        "/v1/governance/markings/join",
        data=json.dumps(
            {
                "inputs": [
                    {"level": "CONFIDENTIAL", "compartments": ["EU-PERSONAL"]},
                    {"level": "SECRET", "compartments": []},
                ]
            }
        ),
        content_type="application/json",
        headers=headers,
    )
    assert joined.status_code == 200
    assert joined.json() == {"level": "SECRET", "compartments": ["EU-PERSONAL"]}

    detached = client.delete(
        "/v1/governance/markings/attachments?resource_type=dataset&resource_id=ds-1",
        headers=headers,
    )
    assert detached.status_code == 200
    assert detached.json()["deleted"] is True
