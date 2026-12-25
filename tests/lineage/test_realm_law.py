"""VOY-ARCH-LAW-00 §7 — no invented realms on lineage emission (gate class
``[tenant-fallback]``).

``upsert_node`` / ``emit_edge`` / ``emit_build`` key their facts on
``(tenant_id, realm, urn...)`` — the realm is part of the lineage identity
(``get_or_create`` keys, graph queries filter on it, endpoints validate
same-realm endpoints). A blank realm cannot key an access-scoped fact and is
REFUSED with a named reason (``InvalidLineageRequest``, matching the existing
tenant refusal); a stated realm proceeds verbatim onto the persisted rows.
"""

from __future__ import annotations

import pytest

from apps.lineage.emitter import emit_build, emit_edge, upsert_node
from apps.lineage.errors import InvalidLineageRequest
from apps.lineage.models import LineageEdge, LineageNode

pytestmark = pytest.mark.django_db


def test_upsert_node_refuses_blank_realm_with_a_named_reason():
    with pytest.raises(InvalidLineageRequest, match="realm identity required"):
        upsert_node("dataset:law.orders", tenant_id="tenant-law")
    assert LineageNode.objects.count() == 0


def test_emit_edge_refuses_blank_realm_with_a_named_reason():
    with pytest.raises(InvalidLineageRequest, match="realm identity required"):
        emit_edge(
            tenant_id="tenant-law",
            source="dataset:law.orders",
            target="app:bi",
        )
    assert LineageEdge.objects.count() == 0
    assert LineageNode.objects.count() == 0


def test_emit_build_refuses_blank_realm_with_a_named_reason():
    with pytest.raises(InvalidLineageRequest, match="realm identity required"):
        emit_build(
            tenant_id="tenant-law",
            inputs=["dataset:law.raw"],
            outputs=["dataset:law.clean"],
        )
    assert LineageEdge.objects.count() == 0
    assert LineageNode.objects.count() == 0


def test_upsert_node_stated_realm_proceeds_verbatim():
    node, created = upsert_node("dataset:law.orders", tenant_id="tenant-law", realm="realm-stated")
    assert created
    assert node.realm == "realm-stated"
    assert LineageNode.objects.get(pk=node.pk).realm == "realm-stated"


def test_emit_edge_stated_realm_proceeds_verbatim():
    emitted = emit_edge(
        tenant_id="tenant-law",
        source="dataset:law.orders",
        target="app:bi",
        realm="realm-stated",
    )
    assert emitted.edge.realm == "realm-stated"
    assert LineageEdge.objects.get(pk=emitted.edge.pk).realm == "realm-stated"
    assert {n.realm for n in LineageNode.objects.all()} == {"realm-stated"}


def test_emit_build_stated_realm_proceeds_verbatim():
    result = emit_build(
        tenant_id="tenant-law",
        inputs=["dataset:law.raw"],
        outputs=["dataset:law.clean"],
        realm="realm-stated",
    )
    assert result.created_count > 0
    assert {e.edge.realm for e in result.edges} == {"realm-stated"}
    assert {n.realm for n in result.nodes} == {"realm-stated"}
