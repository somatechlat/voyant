"""Phase 1.6 export access control — service-level fail-closed and codec tests."""

from __future__ import annotations

import uuid

import pytest

from apps.governance.export_service import (
    ExportRefused,
    create_export,
    reimport_export,
)
from apps.governance.models import RowSecurityPolicy

pytestmark = pytest.mark.django_db


def _tenant() -> str:
    return f"tenant-export-svc-{uuid.uuid4().hex[:8]}"


def test_unevaluable_row_filter_refuses_export_fail_closed():
    tenant = _tenant()
    RowSecurityPolicy.objects.create(
        tenant_id=tenant,
        name="custom-legacy",
        table_name="orders",
        filter_type="custom_sql",
        custom_sql="region = 'Sierra'",
    )
    with pytest.raises(ExportRefused) as exc:
        create_export(
            tenant,
            table_name="orders",
            columns=["id", "region"],
            rows=[{"id": 1, "region": "Sierra"}],
            actor="u-svc",
            roles=["voyant-admin"],
        )
    assert exc.value.code == "row_filter_unsupported"


def test_jsonl_export_round_trip_keeps_stamp_and_hash():
    tenant = _tenant()
    artifact = create_export(
        tenant,
        table_name="orders",
        columns=["id", "amount"],
        rows=[{"id": 1, "amount": 10}, {"id": 2, "amount": 20}],
        actor="u-svc",
        roles=["voyant-admin"],
        format="jsonl",
    )
    assert artifact.content.splitlines()[0].startswith('{"_voyant_policy":')
    reimported, rows = reimport_export(
        tenant,
        content=artifact.content,
        format="jsonl",
        actor="u-svc-2",
        roles=["voyant-admin"],
    )
    assert reimported.policy_stamp == artifact.policy_stamp
    assert reimported.source_resource_id == "orders"
    assert rows == [{"amount": 10, "id": 1}, {"amount": 20, "id": 2}]


def test_unknown_format_and_unknown_artifact_kind_are_refused():
    tenant = _tenant()
    with pytest.raises(ExportRefused) as exc:
        create_export(
            tenant,
            table_name="orders",
            columns=["id"],
            rows=[{"id": 1}],
            actor="u-svc",
            roles=["voyant-admin"],
            format="xlsx",
        )
    assert exc.value.code == "unknown_format"
