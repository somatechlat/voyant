"""Portable export REST tests (Django Ninja) — real DB, isolated tenants.

DB-backed companion to ``test_odl_portable_export.py`` /
``test_odl_portable_export_osi.py``: exercises ``portable_export_router`` the
way ``apps.lineage.api`` is exercised — real route handlers, real runtime
schema rows, ``ninja.testing.TestClient``. Each test owns a unique uuid
tenant and applies the representative ODL document with the real applier.

Covers: store-truth exports of the three formats (content types,
``Content-Disposition`` filenames, payloads equal to the existing exporter
path, stored schema elements present), the documented ``?version=`` contract,
fail-closed tenant scoping (400 without ``X-Tenant-ID``, 404 across tenants,
exports never contain tenant ids), the stateless ``POST /document`` round-trip
in every accepted input content type and output format, and every 4xx bad-input
path (unknown format, unsupported Content-Type, empty/non-UTF-8/invalid body,
malformed identity).

NOT covered here (covered DB-free): OWL/JSON-LD structure and determinism, the
type-mapping table, and OSI tamper detection — the API tests assert the served
bytes verify and match the exporter, those modules assert what the bytes mean.

These tests are marked ``integration``/``django_db`` and run under pytest
against the shared test DB; the repo-external runner executes them against a
throwaway sqlite database instead (pytest is never invoked from shared-state
sessions).
"""

from __future__ import annotations

import json
import uuid
from xml.etree import ElementTree as ET

import pytest

pytestmark = [
    pytest.mark.integration,
    pytest.mark.django_db,
]

from ninja.testing import TestClient  # noqa: E402

from apps.ontology.odl import apply_package, parse_odl  # noqa: E402
from apps.ontology.odl.api_portable import (  # noqa: E402
    UNSTAMPED_VERSION,
    portable_export_router,
)
from apps.ontology.odl.document import OntologyHeader  # noqa: E402
from apps.ontology.odl.export_portable import (  # noqa: E402
    export_jsonld,
    export_owl,
    verify_osi_bundle,
)
from apps.ontology.odl.exporter import export_package, render_odl  # noqa: E402
from tests.auth_support import TokenSession, jwks_patched  # noqa: E402
from tests.ontology.test_odl_portable_export import PACKAGE  # noqa: E402

RDF_ABOUT = "{http://www.w3.org/1999/02/22-rdf-syntax-ns#}about"
OWL_VERSION_INFO = "{http://www.w3.org/2002/07/owl#}versionInfo"
VOYANT_NS = "https://voyant.example/ontology#"

#: Principals mint real RS256 tokens through the real validation gate
#: (VOY-ARCH-LAW-00 — the bare X-Tenant-ID header-trust convention is gone).
_TOKENS = TokenSession()


@pytest.fixture(autouse=True)
def _real_identity_boundary():
    """The IdP key-document stand-in is active for every test here; minted
    principals are unbound at teardown (tests/auth_support.py)."""
    with jwks_patched():
        yield
        _TOKENS.unbind()


def new_tenant() -> str:
    return f"test-portable-{uuid.uuid4()}"


def client() -> TestClient:
    return TestClient(portable_export_router)


def install(tenant: str) -> None:
    """Apply the representative document to *tenant*'s runtime schema rows."""
    apply_package(parse_odl(PACKAGE), tenant)


def headers(tenant: str) -> dict[str, str]:
    """Genuinely authenticated identity for *tenant*, minted at call time.

    Each request is its own principal — like production's per-request
    ``RBACMiddleware`` — and the binding layer checks the tenant claim against
    the header for real.
    """
    return _TOKENS.headers(tenant=tenant, uid=f"u-{tenant}")


def body() -> bytes:
    return PACKAGE.encode("utf-8")


def post_document(cli: TestClient, query: str, data: bytes, content_type: str):
    # The route is stateless — it needs a genuine identity (router-wide
    # require_permission) but no tenant. The former unauthenticated call rode
    # the bypass (VOY-ARCH-LAW-00).
    auth = _TOKENS.headers(tenant="test-portable-caller", uid="u-caller", bind_context=False)[
        "Authorization"
    ]
    return cli.post(
        f"/document{query}",
        data=data,
        headers={"Content-Type": content_type, "Authorization": auth},
    )


def about_iris(xml_bytes: bytes) -> set[str]:
    """Every ``rdf:about`` IRI in an RDF/XML document."""
    return {
        element.get(RDF_ABOUT)
        for element in ET.fromstring(xml_bytes).iter()
        if element.get(RDF_ABOUT)
    }


def ontology_version(xml_bytes: bytes) -> str:
    for element in ET.fromstring(xml_bytes).iter():
        if element.get(RDF_ABOUT) == f"{VOYANT_NS}ontology/fleet":
            for child in element:
                if child.tag == OWL_VERSION_INFO:
                    return child.text or ""
    raise AssertionError("no owl:Ontology node for fleet in export")


def stored_package(tenant: str, version: str = "1.2.0"):
    return export_package(tenant, header=OntologyHeader(id="fleet", version=version))


# ---------------------------------------------------------------------------
# GET /{ontology_id}/{owl|jsonld|osi} — store-truth export of the tenant's rows
# ---------------------------------------------------------------------------


class TestStoredExport:
    def test_owl_export_contract_and_payload(self):
        tenant = new_tenant()
        install(tenant)
        resp = client().get("/fleet/owl?version=1.2.0", headers=headers(tenant))
        assert resp.status_code == 200
        assert resp["Content-Type"] == "application/rdf+xml"
        assert resp["Content-Disposition"] == 'attachment; filename="fleet.owl.rdf"'
        # Store-truth: the served bytes are the existing exporter path's bytes.
        assert resp.content == export_owl(stored_package(tenant))

    def test_stored_export_carries_the_stored_schema_elements(self):
        tenant = new_tenant()
        install(tenant)
        resp = client().get("/fleet/owl?version=1.2.0", headers=headers(tenant))
        direct = export_owl(parse_odl(PACKAGE))
        # Same document -> same IRIs (classes, properties, links, actions,
        # value/struct types): the stored export is not a summary.
        assert about_iris(resp.content) == about_iris(direct)
        assert f"{VOYANT_NS}type/customer" in about_iris(resp.content)
        assert f"{VOYANT_NS}prop/customer/tier" in about_iris(resp.content)
        assert f"{VOYANT_NS}link/customer_orders" in about_iris(resp.content)
        assert f"{VOYANT_NS}action/order.approve" in about_iris(resp.content)

    def test_jsonld_export_contract_and_payload(self):
        tenant = new_tenant()
        install(tenant)
        resp = client().get("/fleet/jsonld?version=1.2.0", headers=headers(tenant))
        assert resp.status_code == 200
        assert resp["Content-Type"] == "application/ld+json"
        assert resp["Content-Disposition"] == 'attachment; filename="fleet.jsonld"'
        assert resp.content == export_jsonld(stored_package(tenant))
        document = json.loads(resp.content)
        assert document["@context"]["voyant"] == VOYANT_NS
        ids = {node["@id"] for node in document["@graph"]}
        assert f"{VOYANT_NS}type/customer" in ids

    def test_osi_export_contract_and_payload(self):
        tenant = new_tenant()
        install(tenant)
        resp = client().get("/fleet/osi?version=1.2.0", headers=headers(tenant))
        assert resp.status_code == 200
        assert resp["Content-Type"] == "application/zip"
        assert resp["Content-Disposition"] == 'attachment; filename="fleet.osi.zip"'
        manifest = verify_osi_bundle(resp.content)
        assert manifest["package"] == {"id": "fleet", "version": "1.2.0"}

    def test_version_defaults_to_the_unstamped_documented_value(self):
        tenant = new_tenant()
        install(tenant)
        resp = client().get("/fleet/owl", headers=headers(tenant))
        assert resp.status_code == 200
        assert ontology_version(resp.content) == UNSTAMPED_VERSION
        assert resp.content == export_owl(stored_package(tenant, UNSTAMPED_VERSION))

    def test_requested_version_stamps_the_exported_header(self):
        tenant = new_tenant()
        install(tenant)
        resp = client().get("/fleet/owl?version=9.9.9", headers=headers(tenant))
        assert resp.status_code == 200
        assert ontology_version(resp.content) == "9.9.9"


# ---------------------------------------------------------------------------
# Fail-closed tenant scoping
# ---------------------------------------------------------------------------


class TestTenantIsolation:
    def test_missing_tenant_header_is_400(self):
        # Authenticated (real token) but no tenant claim: fail-closed 400
        # naming the header. (Unauthenticated requests never reach the view —
        # the router auth refuses them 401 first, VOY-ARCH-LAW-00.)
        identity = headers(new_tenant())
        resp = client().get("/fleet/owl", headers={"Authorization": identity["Authorization"]})
        assert resp.status_code == 400
        assert "X-Tenant-ID" in resp.json()["detail"]

    def test_blank_tenant_header_is_400(self):
        identity = headers(new_tenant())
        resp = client().get(
            "/fleet/owl",
            headers={"Authorization": identity["Authorization"], "X-Tenant-ID": "   "},
        )
        assert resp.status_code == 400

    def test_foreign_tenant_gets_404_for_every_format(self):
        tenant_a = new_tenant()
        tenant_b = new_tenant()
        install(tenant_a)
        for suffix in ("owl", "jsonld", "osi"):
            resp = client().get(f"/fleet/{suffix}", headers=headers(tenant_b))
            assert resp.status_code == 404, suffix
            assert "not found" in resp.json()["detail"]

    def test_own_tenant_still_sees_its_document_after_a_foreign_404(self):
        tenant_a = new_tenant()
        install(tenant_a)
        assert client().get("/fleet/owl", headers=headers(new_tenant())).status_code == 404
        assert client().get("/fleet/owl", headers=headers(tenant_a)).status_code == 200

    def test_exports_never_contain_tenant_ids(self):
        tenant = new_tenant()
        install(tenant)
        for suffix in ("owl", "jsonld", "osi"):
            resp = client().get(f"/fleet/{suffix}", headers=headers(tenant))
            assert tenant.encode("utf-8") not in resp.content, suffix


# ---------------------------------------------------------------------------
# POST /document — stateless export of an uploaded document
# ---------------------------------------------------------------------------


class TestDocumentExport:
    def test_yaml_body_exports_owl_matching_the_document(self):
        resp = post_document(client(), "?format=owl", body(), "application/yaml")
        assert resp.status_code == 200
        assert resp["Content-Type"] == "application/rdf+xml"
        assert resp["Content-Disposition"] == 'attachment; filename="fleet.owl.rdf"'
        assert resp.content == export_owl(parse_odl(PACKAGE))

    def test_json_body_exports_identically_to_yaml_body(self):
        from apps.ontology.odl.loader import load_yaml_document

        data, _ = load_yaml_document(PACKAGE, filename="<uploaded>")
        json_body = json.dumps(data).encode("utf-8")
        yaml_resp = post_document(client(), "?format=owl", body(), "application/yaml")
        json_resp = post_document(client(), "?format=owl", json_body, "application/json")
        assert json_resp.status_code == 200
        assert json_resp.content == yaml_resp.content

    def test_jsonld_format(self):
        resp = post_document(client(), "?format=jsonld", body(), "text/yaml")
        assert resp.status_code == 200
        assert resp["Content-Type"] == "application/ld+json"
        assert resp["Content-Disposition"] == 'attachment; filename="fleet.jsonld"'
        assert resp.content == export_jsonld(parse_odl(PACKAGE))

    def test_osi_format_round_trips(self):
        resp = post_document(client(), "?format=osi", body(), "application/x-yaml")
        assert resp.status_code == 200
        assert resp["Content-Type"] == "application/zip"
        assert resp["Content-Disposition"] == 'attachment; filename="fleet.osi.zip"'
        manifest = verify_osi_bundle(resp.content)
        assert manifest["package"] == {"id": "fleet", "version": "1.2.0"}

    def test_odl_format_re_exports_canonical_yaml(self):
        resp = post_document(client(), "?format=odl", body(), "application/yaml")
        assert resp.status_code == 200
        assert resp["Content-Type"] == "application/yaml"
        assert resp["Content-Disposition"] == 'attachment; filename="fleet.odl.yaml"'
        assert resp.content == render_odl(parse_odl(PACKAGE)).encode("utf-8")
        assert parse_odl(resp.content.decode("utf-8")) == parse_odl(PACKAGE)

    def test_every_accepted_content_type(self):
        for content_type in (
            "application/yaml",
            "application/x-yaml",
            "text/yaml",
            "application/json",
        ):
            resp = post_document(client(), "?format=owl", body(), content_type)
            assert resp.status_code == 200, content_type

    def test_post_is_stateless_and_needs_no_tenant(self):
        # Identity yes (VOY-ARCH-LAW-00: every guarded route authenticates),
        # tenant claim no: post_document sends only the real Authorization
        # header — proving the transform needs no X-Tenant-ID.
        resp = post_document(client(), "?format=owl", body(), "application/yaml")
        assert resp.status_code == 200
        assert resp.content == export_owl(parse_odl(PACKAGE))


# ---------------------------------------------------------------------------
# Bad input is rejected fail-closed with actionable 4xx errors
# ---------------------------------------------------------------------------


class TestBadInput:
    def test_unknown_format_is_400_and_lists_formats(self):
        resp = post_document(client(), "?format=pdf", body(), "application/yaml")
        assert resp.status_code == 400
        detail = resp.json()["detail"]
        assert "unknown format" in detail
        for name in ("jsonld", "odl", "osi", "owl"):
            assert name in detail

    def test_unsupported_content_type_is_415(self):
        resp = post_document(client(), "?format=owl", body(), "text/plain")
        assert resp.status_code == 415
        detail = resp.json()["detail"]
        assert "application/yaml" in detail and "application/json" in detail

    def test_empty_body_is_400(self):
        resp = post_document(client(), "?format=owl", b"", "application/yaml")
        assert resp.status_code == 400
        assert "body" in resp.json()["detail"]

    def test_non_utf8_body_is_400(self):
        resp = post_document(client(), "?format=owl", b"\xff\xfe", "application/yaml")
        assert resp.status_code == 400
        assert "UTF-8" in resp.json()["detail"]

    def test_invalid_yaml_is_400_with_parse_diagnostics(self):
        resp = post_document(client(), "?format=owl", b":\n: bad", "application/yaml")
        assert resp.status_code == 400
        detail = resp.json()["detail"]
        assert "ODL parse error" in detail
        assert "remediation" in detail

    def test_schema_violation_is_400_with_validation_diagnostics(self):
        bad = b"ontology: {id: fleet}\nobject_types: []\n"
        resp = post_document(client(), "?format=owl", bad, "application/yaml")
        assert resp.status_code == 400
        assert "version" in resp.json()["detail"]

    def test_malformed_ontology_id_is_400(self):
        tenant = new_tenant()
        install(tenant)
        resp = client().get("/bad-id/owl", headers=headers(tenant))
        assert resp.status_code == 400
        assert "slug" in resp.json()["detail"]

    def test_malformed_version_is_400(self):
        tenant = new_tenant()
        install(tenant)
        resp = client().get("/fleet/owl?version=1.2", headers=headers(tenant))
        assert resp.status_code == 400
        assert "semver" in resp.json()["detail"]
