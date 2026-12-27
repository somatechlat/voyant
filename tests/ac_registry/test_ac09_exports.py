"""AC-09-028/029/030 — export access control (Phase 1.6 · VOY-F-086).

Real-stack nodes: Django ORM policies (RowSecurityPolicy, ColumnMaskPolicy),
MarkingAttachment, the single export service (``apps.governance.export_service``),
receipt ledger and the REST API through the Django test client. Each test
quotes its AC verbatim.
"""

from __future__ import annotations

import hashlib
import json
import uuid

import pytest
from django.test import Client

from apps.governance.export_service import (
    ExportDenied,
    authorize_download,
    parse_content,
)
from apps.governance.markings_service import attach_marking
from apps.governance.masking import MASK_REDACTED
from apps.governance.models import ColumnMaskPolicy, RowSecurityPolicy
from apps.governance.models_receipts import Receipt
from tests.auth_support import TokenSession, jwks_patched

pytestmark = pytest.mark.django_db

_TOKENS = TokenSession()


@pytest.fixture(autouse=True)
def _identity():
    with jwks_patched():
        yield
        _TOKENS.unbind()


def _tenant() -> str:
    return f"tenant-ac09-export-{uuid.uuid4().hex[:8]}"


def _headers(tenant: str, roles=("voyant-admin",), uid: str = "u-ac09") -> dict[str, str]:
    return _TOKENS.headers(tenant=tenant, uid=uid, roles=roles)


def _post(tenant: str, path: str, payload=None, roles=("voyant-admin",), uid="u-ac09"):
    return Client().post(
        path,
        data=json.dumps(payload or {}),
        content_type="application/json",
        headers=_headers(tenant, roles=roles, uid=uid),
    )


def _get(tenant: str, path: str, roles=("voyant-admin",), uid="u-ac09"):
    return Client().get(path, headers=_headers(tenant, roles=roles, uid=uid))


_ROWS = [
    {"id": 1, "email": "ana@example.com", "region": "Sierra", "ssn": "171-11-0001"},
    {"id": 2, "email": "luis@example.com", "region": "Sierra", "ssn": "171-11-0002"},
    {"id": 3, "email": "maria@example.com", "region": "Andes", "ssn": "171-11-0003"},
]
_COLUMNS = ["id", "email", "region", "ssn"]


# AC-09-028 — "One export service path applies active row filters, column masks
# and markings at export time, stamps the export with policy metadata (tenant,
# actor, policies applied, markings, timestamp, hash) and writes an export
# receipt; exporting a masked column yields masked values in the file."


def test_ac_09_028_export_applies_filters_masks_markings_and_stamps_file():
    tenant = _tenant()
    RowSecurityPolicy.objects.create(
        tenant_id=tenant,
        name="region-sierra",
        table_name="orders",
        filter_type="role_based",
        filter_config={"column": "region", "role_map": {"confidential-reader": ["Sierra"]}},
    )
    ColumnMaskPolicy.objects.create(
        tenant_id=tenant,
        name="email-hash",
        table_name="orders",
        column_name="email",
        mask_type="hash",
    )
    attach_marking(
        tenant,
        resource_type="column",
        resource_id="orders.ssn",
        level="SECRET",
        actor="u-setup",
    )
    roles = ("voyant-admin", "confidential-reader")
    masked_email = hashlib.sha256(b"ana@example.com").hexdigest()[:16]

    response = _post(
        tenant,
        "/v1/governance/exports",
        {
            "table_name": "orders",
            "columns": _COLUMNS,
            "rows": _ROWS,
            "format": "json",
            "source_resource_type": "table",
            "source_resource_id": "orders",
        },
        roles=roles,
        uid="u-exporter",
    )
    assert response.status_code == 200, response.content
    body = response.json()
    assert body["row_count"] == 2
    stamp = body["policy_stamp"]
    assert stamp["tenant_id"] == tenant
    assert stamp["actor"] == "u-exporter"
    assert stamp["timestamp"]
    assert stamp["content_hash"] == body["content_hash"]
    applied_types = {item["type"] for item in stamp["policies_applied"]}
    assert {"row_filter", "column_mask", "column_marking"} <= applied_types
    assert stamp["markings"]["derived"]["level"] == "SECRET"
    assert body["marking"] == {"level": "SECRET", "compartments": []}

    parsed_stamp, rows, _columns = parse_content(body["content"], "json")
    assert parsed_stamp == stamp
    assert [row["region"] for row in rows] == ["Sierra", "Sierra"]
    assert rows[0]["email"] == masked_email and "ana@example.com" not in body["content"]
    for column in ("ssn",):
        assert {row[column] for row in rows} == {MASK_REDACTED}

    receipt = Receipt.objects.get(tenant_id=tenant, action="export.created")
    assert receipt.resource_id == body["id"]
    assert receipt.after["content_hash"] == body["content_hash"]
    assert Receipt.objects.filter(
        tenant_id=tenant,
        action="marking.access_denied",
        details__gate="export",
        resource_type="column",
        resource_id="orders.ssn",
    ).exists()

    csv_response = _post(
        tenant,
        "/v1/governance/exports",
        {"table_name": "orders", "columns": _COLUMNS, "rows": _ROWS, "format": "csv"},
        roles=roles,
    )
    assert csv_response.status_code == 200, csv_response.content
    csv_body = csv_response.json()
    _stamp, csv_rows, csv_columns = parse_content(csv_body["content"], "csv")
    assert csv_columns == _COLUMNS
    assert len(csv_rows) == 2
    assert csv_rows[0]["email"] == masked_email
    assert csv_rows[0]["ssn"] == MASK_REDACTED
    assert "ana@example.com" not in csv_body["content"]

    cleared = _get(
        tenant, f"/v1/governance/exports/{body['id']}", roles=("voyant-admin", "secret-reader")
    )
    assert cleared.status_code == 200
    denied = _get(
        tenant,
        f"/v1/governance/exports/{body['id']}",
        roles=("voyant-admin", "confidential-reader"),
    )
    assert denied.status_code == 403


# AC-09-029 — "Re-importing or downstream registration reads the stamp and
# re-applies the current source policies; a caller without source clearance is
# denied with a denial receipt, a tampered export hash is refused, and a
# cross-tenant import is refused."


def test_ac_09_029_reimport_reads_stamp_reapplies_policies_and_refuses_bad_imports():
    tenant = _tenant()
    other = _tenant()
    attach_marking(
        tenant,
        resource_type="table",
        resource_id="customers",
        level="CONFIDENTIAL",
        actor="u-setup",
    )
    ColumnMaskPolicy.objects.create(
        tenant_id=tenant,
        name="email-redact",
        table_name="customers",
        column_name="email",
        mask_type="redact",
    )
    rows = [
        {"id": 1, "email": "ana@example.com", "region": "Sierra"},
        {"id": 2, "email": "luis@example.com", "region": "Sierra"},
    ]
    created = _post(
        tenant,
        "/v1/governance/exports",
        {
            "table_name": "customers",
            "columns": ["id", "email", "region"],
            "rows": rows,
            "format": "json",
            "source_resource_type": "table",
            "source_resource_id": "customers",
        },
        roles=("voyant-admin", "confidential-reader"),
    )
    assert created.status_code == 200, created.content
    exported = created.json()

    imported = _post(
        tenant,
        "/v1/governance/exports/reimport",
        {"content": exported["content"], "format": "json"},
        roles=("voyant-admin", "confidential-reader"),
    )
    assert imported.status_code == 200, imported.content
    imported_body = imported.json()
    assert imported_body["policy_stamp"] == exported["policy_stamp"]
    assert imported_body["marking"] == {"level": "CONFIDENTIAL", "compartments": []}
    assert [row["email"] for row in imported_body["rows"]] == [MASK_REDACTED, MASK_REDACTED]
    assert Receipt.objects.filter(tenant_id=tenant, action="export.reimported").exists()

    refused = _post(
        tenant,
        "/v1/governance/exports/reimport",
        {"content": exported["content"], "format": "json"},
        roles=("voyant-admin",),
    )
    assert refused.status_code == 403
    assert Receipt.objects.filter(
        tenant_id=tenant,
        action="marking.access_denied",
        details__gate="export",
        resource_type="table",
        resource_id="customers",
    ).exists()

    cross = _post(
        other,
        "/v1/governance/exports/reimport",
        {"content": exported["content"], "format": "json"},
        roles=("voyant-admin", "secret-reader"),
    )
    assert cross.status_code == 403
    assert "cross_tenant" in cross.content.decode()
    assert Receipt.objects.filter(tenant_id=other, action="export.reimport_denied").exists()

    tampered = exported["content"].replace(MASK_REDACTED, "ana@example.com")
    bad = _post(
        tenant,
        "/v1/governance/exports/reimport",
        {"content": tampered, "format": "json"},
        roles=("voyant-admin", "confidential-reader"),
    )
    assert bad.status_code == 400
    assert "stamp_hash_mismatch" in bad.content.decode()


# AC-09-030 — "Derived artifacts (caches, embeddings, report files) inherit the
# join of their source markings and a read without source clearance is denied
# with a denial receipt; file download paths pass the same export gate."


def test_ac_09_030_derived_artifacts_inherit_marking_and_download_gate():
    tenant = _tenant()
    other = _tenant()
    attach_marking(
        tenant,
        resource_type="dataset",
        resource_id="ds-restricted",
        level="SECRET",
        compartments=["EU-PERSONAL"],
        actor="u-setup",
    )
    low = ("voyant-admin", "confidential-reader")
    high = ("voyant-admin", "secret-eu-reader")

    denied_register = _post(
        tenant,
        "/v1/governance/derived-artifacts",
        {
            "artifact_kind": "embedding",
            "name": "orders-embedding",
            "source_resource_type": "dataset",
            "source_resource_id": "ds-restricted",
            "content": "vec:1",
        },
        roles=low,
    )
    assert denied_register.status_code == 403

    registered = _post(
        tenant,
        "/v1/governance/derived-artifacts",
        {
            "artifact_kind": "embedding",
            "name": "orders-embedding",
            "source_resource_type": "dataset",
            "source_resource_id": "ds-restricted",
            "content": "vec:1",
        },
        roles=high,
    )
    assert registered.status_code == 200, registered.content
    artifact = registered.json()
    assert artifact["marking"] == {"level": "SECRET", "compartments": ["EU-PERSONAL"]}
    assert artifact["policy_stamp"]["markings"]["derived"] == {
        "level": "SECRET",
        "compartments": ["EU-PERSONAL"],
    }
    assert Receipt.objects.filter(tenant_id=tenant, action="derived_artifact.registered").exists()

    denied_read = _get(tenant, f"/v1/governance/derived-artifacts/{artifact['id']}", roles=low)
    assert denied_read.status_code == 403
    assert "vec:1" not in denied_read.content.decode()
    assert Receipt.objects.filter(
        tenant_id=tenant,
        action="marking.access_denied",
        details__gate="rest",
        resource_type="ExportArtifact",
        resource_id=artifact["id"],
    ).exists()

    allowed_read = _get(tenant, f"/v1/governance/derived-artifacts/{artifact['id']}", roles=high)
    assert allowed_read.status_code == 200
    assert allowed_read.json()["content"] == "vec:1"

    assert (
        _get(other, f"/v1/governance/derived-artifacts/{artifact['id']}", roles=high).status_code
        == 404
    )

    # File download path (workflow artifacts) passes the same export gate.
    attach_marking(
        tenant,
        resource_type="workflow_artifact",
        resource_id="job-9:report:json",
        level="SECRET",
        actor="u-setup",
    )
    with pytest.raises(ExportDenied):
        authorize_download(
            tenant,
            resource_type="workflow_artifact",
            resource_id="job-9:report:json",
            actor="u-low",
            roles=["voyant-admin", "confidential-reader"],
        )
    authorize_download(
        tenant,
        resource_type="workflow_artifact",
        resource_id="job-9:report:json",
        actor="u-high",
        roles=["voyant-admin", "secret-reader"],
    )
    assert Receipt.objects.filter(
        tenant_id=tenant,
        action="export.downloaded",
        resource_id="job-9:report:json",
    ).exists()


# AC-09-030 — "file download paths pass the same export gate": the capsule
# export endpoint is routed through the export gate too.


def test_capsule_export_routes_through_the_export_gate():
    from apps.capsules.models import Capsule

    tenant = _tenant()
    principal = _TOKENS.principal(tenant=tenant, roles=("voyant-engineer",))
    capsule = Capsule.objects.create(
        name="gate-export-capsule",
        version="1.0.0",
        tenant_id=tenant,
        realm=principal.realm,
        status=Capsule.STATUS_DRAFT,
        execution_graph=[],
        parameters_schema={},
    )
    attach_marking(
        tenant,
        resource_type="capsule",
        resource_id=str(capsule.id),
        level="SECRET",
        actor="u-setup",
    )
    low = ("voyant-engineer", "voyant-admin", "confidential-reader")
    high = ("voyant-engineer", "voyant-admin", "secret-reader")

    denied = _post(tenant, f"/v1/capsules/export/{capsule.id}", roles=low)
    assert denied.status_code == 403
    assert "missing_clearance" in denied.content.decode()
    assert "export_checksum" not in denied.content.decode()
    assert Receipt.objects.filter(
        tenant_id=tenant,
        action="marking.access_denied",
        details__gate="export",
        resource_type="capsule",
        resource_id=str(capsule.id),
    ).exists()

    allowed = _post(tenant, f"/v1/capsules/export/{capsule.id}", roles=high)
    assert allowed.status_code == 200, allowed.content
    assert allowed.json()["capsule"]["name"] == "gate-export-capsule"
    assert Receipt.objects.filter(
        tenant_id=tenant,
        action="export.downloaded",
        resource_type="capsule",
        resource_id=str(capsule.id),
    ).exists()
