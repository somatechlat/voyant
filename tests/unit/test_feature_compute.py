"""Unit tests for FeatureComputeService (apps/features/services.py).

Pure logic — no DB and no live Trino. The Trino client and the FeatureValue
persistence manager are replaced with fakes so the tests prove that compute
builds real SQL, executes it through the Trino client, and maps the returned
rows onto FeatureValue points.
"""

from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest

from apps.core.lib.trino import QueryResult
from apps.features.models import Feature, FeatureGroup
from apps.features.services import FeatureComputeService

TENANT = "test-tenant-features"
SQL = "SELECT customer_id, total_spend FROM analytics.customer_features"


@pytest.fixture
def feature():
    group = FeatureGroup(
        tenant_id=TENANT,
        name="customers",
        entity_key="customer_id",
    )
    return Feature(
        tenant_id=TENANT,
        feature_group=group,
        name="total_spend",
        data_type=Feature.DataType.FLOAT,
        source_expression=SQL,
    )


def _fake_trino(result: QueryResult) -> MagicMock:
    client = MagicMock()
    client.execute.return_value = result
    return client


def _patched_compute(feature, **kwargs):
    """Run compute_feature with faked Trino client and FeatureValue manager."""
    result = kwargs.pop("_result")
    client = _fake_trino(result)
    with (
        patch("apps.features.services.get_trino_client", return_value=client),
        patch("apps.features.services.FeatureValue") as fv_model,
    ):
        fv_model.objects.update_or_create.side_effect = lambda **kw: (
            SimpleNamespace(id=f"fv-{kw['entity_key_value']}"),
            True,
        )
        values = FeatureComputeService.compute_feature(feature, **kwargs)
    return values, client, fv_model


class TestComputeFeature:
    def test_compute_produces_values_from_trino_rows(self, feature):
        values, client, fv_model = _patched_compute(
            feature,
            _result=QueryResult(
                columns=["customer_id", "total_spend"],
                rows=[["c1", 120.5], ["c2", 80.0]],
                row_count=2,
                truncated=False,
                execution_time_ms=5,
            ),
        )

        # Real SQL was executed through the Trino client
        executed_sql = client.execute.call_args.args[0]
        assert SQL in executed_sql

        # Returned rows were mapped onto FeatureValue points
        assert values == [
            {"id": "fv-c1", "entity_key_value": "c1", "value": 120.5, "created": True},
            {"id": "fv-c2", "entity_key_value": "c2", "value": 80.0, "created": True},
        ]
        assert fv_model.objects.update_or_create.call_count == 2
        persist_kwargs = fv_model.objects.update_or_create.call_args.kwargs
        assert persist_kwargs["defaults"]["value"] in (120.5, 80.0)

    def test_compute_with_entity_filter_injects_escaped_literal(self, feature):
        values, client, _ = _patched_compute(
            feature,
            entity_key_value="c1' OR '1'='1",
            _result=QueryResult(
                columns=["customer_id", "total_spend"],
                rows=[["c1", 120.5]],
                row_count=1,
                truncated=False,
                execution_time_ms=5,
            ),
        )

        executed_sql = client.execute.call_args.args[0]
        assert "WHERE customer_id = 'c1'' OR ''1''=''1'" in executed_sql
        assert len(values) == 1

    def test_compute_without_expression_returns_empty(self, feature):
        feature.source_expression = ""
        assert FeatureComputeService.compute_feature(feature) == []

    def test_engine_errors_propagate_instead_of_empty_success(self, feature):
        client = MagicMock()
        client.execute.side_effect = RuntimeError("Trino down")
        with patch(
            "apps.features.services.get_trino_client", return_value=client
        ):
            with pytest.raises(RuntimeError):
                FeatureComputeService.compute_feature(feature)
