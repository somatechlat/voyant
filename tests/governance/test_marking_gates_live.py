"""Phase 1.3 marking gates on the live read paths (ADR-006 decision 6).

GraphQL, MCP, search and LLM-context every record against the shared marking
decision: a record whose stored marking the caller clearance does not dominate
is dropped (or denied for a single-object get) and the denial writes a receipt.
The derivation lineage edge carries the ``run.facets.markings`` facet and a
3-hop chain ends with the join of its roots.
"""

from __future__ import annotations

import json
import uuid
from types import SimpleNamespace

import pytest
from django.conf import settings as _django_settings
from django.db import connections as _django_connections
from django.test import Client

from apps.governance.marking_lattice import Marking, MarkingLattice
from apps.governance.markings_service import MarkingWidening, attach_marking
from apps.governance.models_receipts import Receipt
from apps.llm_providers.context_gate import filter_llm_context
from apps.mcp.gateway import Caller, invoke_tool
from apps.ontology.models import Object, ObjectType, Property
from tests.auth_support import TokenSession, jwks_patched

_TEST_DB_NAME = "test_voyant_governance_markings_gates"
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
    return f"tenant-gate-{uuid.uuid4().hex[:8]}"


def _seed_ontology(tenant: str):
    ot = ObjectType.objects.create(tenant_id=tenant, name=f"Order-{uuid.uuid4().hex[:6]}")
    Property.objects.create(tenant_id=tenant, object_type=ot, name="note", property_type="string")
    Property.objects.create(
        tenant_id=tenant, object_type=ot, name="public_note", property_type="string"
    )
    obj_open = Object.objects.create(
        tenant_id=tenant,
        object_type=ot,
        properties={"note": "private", "public_note": "open"},
    )
    obj_secret = Object.objects.create(
        tenant_id=tenant,
        object_type=ot,
        properties={"public_note": "secret"},
    )
    attach_marking(
        tenant,
        resource_type="object_instance",
        resource_id=str(obj_open.id),
        level="CONFIDENTIAL",
        actor="u-setup",
    )
    attach_marking(
        tenant,
        resource_type="property",
        resource_id=f"{ot.name}.note",
        level="SECRET",
        actor="u-setup",
    )
    attach_marking(
        tenant,
        resource_type="object_instance",
        resource_id=str(obj_secret.id),
        level="SECRET",
        actor="u-setup",
    )
    return ot, obj_open, obj_secret


def _props(raw):
    return json.loads(raw) if isinstance(raw, str) else raw


# ── GraphQL gate ───────────────────────────────────────────────────────────


def test_graphql_gate_filters_marked_objects_and_properties():
    tenant = _tenant()
    ot, obj_open, obj_secret = _seed_ontology(tenant)
    client = Client()
    query = {"query": "{ ontologyObjects { id properties } }"}

    low = _TOKENS.headers(tenant=tenant, roles=("voyant-admin", "confidential-reader"), uid="u-low")
    resp = client.post(
        "/graphql", data=json.dumps(query), content_type="application/json", headers=low
    )
    assert resp.status_code == 200, resp.content
    rows = resp.json()["data"]["ontologyObjects"]
    ids = {str(row["id"]) for row in rows}
    assert str(obj_open.id) in ids
    assert str(obj_secret.id) not in ids
    open_row = next(row for row in rows if str(row["id"]) == str(obj_open.id))
    assert _props(open_row["properties"]) == {"public_note": "open"}
    assert (
        Receipt.objects.filter(
            tenant_id=tenant,
            action="marking.access_denied",
            details__gate="graphql",
            details__code="missing_clearance",
        ).count()
        >= 2
    )

    high = _TOKENS.headers(tenant=tenant, roles=("voyant-admin", "secret-reader"), uid="u-hi")
    resp = client.post(
        "/graphql", data=json.dumps(query), content_type="application/json", headers=high
    )
    rows = resp.json()["data"]["ontologyObjects"]
    assert {str(row["id"]) for row in rows} == {str(obj_open.id), str(obj_secret.id)}
    open_row = next(row for row in rows if str(row["id"]) == str(obj_open.id))
    assert _props(open_row["properties"]) == {"note": "private", "public_note": "open"}
    assert ot.name


# ── MCP gate ───────────────────────────────────────────────────────────────


def _mcp_caller(tenant: str, roles: tuple[str, ...]) -> Caller:
    return Caller(
        tenant_id=tenant,
        subject="agent-1",
        realm="test-realm",
        roles=roles,
        permissions=(
            "execute:tool:voyant.ontology.objects.get",
            "execute:tool:voyant.ontology.objects.list",
        ),
    )


def test_mcp_gate_denies_marked_object_and_filters_properties():
    tenant = _tenant()
    ot, obj_open, obj_secret = _seed_ontology(tenant)
    low = _mcp_caller(tenant, ("confidential-reader",))

    denied = invoke_tool(low, "voyant.ontology.objects.get", {"object_id": str(obj_secret.id)})
    assert denied.status == "denied"
    assert denied.result is None
    assert Receipt.objects.filter(
        tenant_id=tenant,
        action="marking.access_denied",
        details__gate="mcp",
        resource_id=str(obj_secret.id),
    ).exists()

    listed = invoke_tool(low, "voyant.ontology.objects.list", {"type_id": str(ot.id)})
    assert listed.status == "allowed"
    by_id = {row["id"]: row for row in listed.result}
    assert set(by_id) == {str(obj_open.id)}
    assert by_id[str(obj_open.id)]["properties"] == {"public_note": "open"}

    high = _mcp_caller(tenant, ("secret-reader",))
    allowed = invoke_tool(high, "voyant.ontology.objects.get", {"object_id": str(obj_secret.id)})
    assert allowed.status == "allowed"
    assert allowed.result["id"] == str(obj_secret.id)


# ── Search gate ────────────────────────────────────────────────────────────


def test_search_gate_filters_marked_results(monkeypatch):
    from apps.search import api as search_api

    tenant = _tenant()
    attach_marking(
        tenant,
        resource_type="dataset",
        resource_id="doc-secret",
        level="SECRET",
        actor="u1",
    )
    open_item = SimpleNamespace(
        id="doc-open", metadata={"tenant_id": tenant, "resource_type": "dataset"}
    )
    secret_item = SimpleNamespace(
        id="doc-secret", metadata={"tenant_id": tenant, "resource_type": "dataset"}
    )

    class _Store:
        def search(self, **kwargs):
            return [(open_item, 0.9), (secret_item, 0.8)]

    class _Dense:
        def embed(self, texts):
            return SimpleNamespace(embeddings=[[0.1, 0.2]])

    class _Sparse:
        def embed(self, texts):
            return [[0.1]]

    monkeypatch.setattr(search_api, "get_tenant_id", lambda request: tenant)
    monkeypatch.setattr(search_api, "get_vector_store", lambda: _Store())
    monkeypatch.setattr(search_api, "get_embedding_extractor", lambda **kw: _Dense())
    monkeypatch.setattr(search_api, "get_sparse_embedder", lambda: _Sparse())

    request = SimpleNamespace(auth=SimpleNamespace(roles=["confidential-reader"], user_id="u1"))
    results = search_api.search(request, search_api.SearchQuery(query="anything", limit=5))
    assert [row.id for row in results] == ["doc-open"]
    assert Receipt.objects.filter(
        tenant_id=tenant,
        action="marking.access_denied",
        details__gate="search",
        resource_id="doc-secret",
    ).exists()


# ── LLM-context gate ───────────────────────────────────────────────────────


def test_llm_context_gate_drops_marked_type_and_property_and_keeps_clean_ones():
    from apps.intent.engine import IntentEngine

    tenant = _tenant()
    ot_public = ObjectType.objects.create(tenant_id=tenant, name="Invoice")
    ot_secret = ObjectType.objects.create(tenant_id=tenant, name="Salary")
    Property.objects.create(
        tenant_id=tenant, object_type=ot_public, name="amount", property_type="float"
    )
    Property.objects.create(
        tenant_id=tenant, object_type=ot_public, name="ssn", property_type="string"
    )
    attach_marking(
        tenant,
        resource_type="property",
        resource_id="Invoice.ssn",
        level="SECRET",
        actor="u1",
    )
    attach_marking(
        tenant,
        resource_type="object_type",
        resource_id=str(ot_secret.id),
        level="SECRET",
        actor="u1",
    )

    engine = IntentEngine()
    low = engine.resolve_schema(tenant, roles=["confidential-reader"], actor="u-analyst")
    assert [t["name"] for t in low["object_types"]] == ["Invoice"]
    assert [p["name"] for p in low["object_types"][0]["properties"]] == ["amount"]
    assert Receipt.objects.filter(
        tenant_id=tenant,
        action="marking.access_denied",
        details__gate="llm",
    ).exists()

    high = engine.resolve_schema(tenant, roles=["secret-reader"], actor="u-admin")
    assert {t["name"] for t in high["object_types"]} == {"Invoice", "Salary"}
    invoice = next(t for t in high["object_types"] if t["name"] == "Invoice")
    assert {p["name"] for p in invoice["properties"]} == {"amount", "ssn"}

    # The llm_providers allowlist helper applies the same decision to records.
    records = [
        {"id": "r1", "resource_type": "dataset", "resource_id": "open"},
        {"id": "r2", "resource_type": "dataset", "resource_id": "closed"},
    ]
    attach_marking(
        tenant, resource_type="dataset", resource_id="closed", level="SECRET", actor="u1"
    )
    kept = filter_llm_context(
        tenant, records=records, roles=["confidential-reader"], actor="u-analyst"
    )
    assert [row["id"] for row in kept] == ["r1"]


# ── Lineage markings facet + 3-hop propagation ────────────────────────────


def test_three_hop_derivation_carries_markings_facet_and_joins_roots():
    from apps.lineage.markings_facet import MARKINGS_FACET, emit_marked_build
    from apps.lineage.models import LineageEdge

    tenant = _tenant()
    lat = MarkingLattice()
    root_a = lat.parse("CONFIDENTIAL", ["EU-PERSONAL"])
    root_b = lat.parse("SECRET")
    expected = lat.parse("SECRET", ["EU-PERSONAL"])

    hop1 = emit_marked_build(
        tenant_id=tenant,
        realm="test-realm",
        inputs="dataset:raw.orders",
        outputs="dataset:clean.orders",
        process="action:hop1",
        input_markings=[root_a, root_b],
        origin="tests.marking_gates",
        actor="u1",
        correlation_id="run-1",
        derivation_id="hop1",
    )
    assert hop1 == expected
    hop2 = emit_marked_build(
        tenant_id=tenant,
        realm="test-realm",
        inputs="dataset:clean.orders",
        outputs="dataset:joined.orders",
        process="action:hop2",
        input_markings=[hop1, lat.parse("UNCLASSIFIED")],
        origin="tests.marking_gates",
        actor="u1",
        correlation_id="run-2",
        derivation_id="hop2",
    )
    hop3 = emit_marked_build(
        tenant_id=tenant,
        realm="test-realm",
        inputs="dataset:joined.orders",
        outputs="dataset:report.orders",
        process="action:hop3",
        input_markings=[hop2],
        origin="tests.marking_gates",
        actor="u1",
        correlation_id="run-3",
        derivation_id="hop3",
    )
    assert hop3 == expected

    edges = LineageEdge.objects.filter(tenant_id=tenant, metadata__has_key=MARKINGS_FACET)
    assert edges.count() == 6  # 3 hops x 2 edges (input->process, process->output)
    for edge in edges:
        facet = edge.metadata[MARKINGS_FACET]
        assert facet["result"] == {"level": "SECRET", "compartments": ["EU-PERSONAL"]}
        assert facet["inputs"]
    final_edge = edges.get(target__urn="dataset:report.orders")
    assert final_edge.metadata[MARKINGS_FACET]["inputs"] == [
        {"level": "SECRET", "compartments": ["EU-PERSONAL"]}
    ]


def test_property_override_widening_is_refused_with_receipt():
    tenant = _tenant()
    with pytest.raises(MarkingWidening):
        attach_marking(
            tenant,
            resource_type="property",
            resource_id="Order.total",
            level="UNCLASSIFIED",
            actor="u1",
            parent={"level": "SECRET", "compartments": ["EU-PERSONAL"]},
        )
    assert (
        Receipt.objects.filter(tenant_id=tenant, action="marking.override_widen_denied").count()
        == 1
    )
    assert Marking("SECRET", frozenset({"EU-PERSONAL"})).level == "SECRET"
