"""Tests for apps.ml_platform.serving.ModelServingEngine.batch_predict.

Runs the real serving path against a deterministic in-process model
(no artifact store, no Temporal) and verifies synchronous chunked batch
scoring and per-item error collection.
"""

from __future__ import annotations

import pytest

pytestmark = pytest.mark.django_db

from apps.ml_platform.models import (  # noqa: E402
    ModelEndpoint,
    ModelVersion,
    RegisteredModel,
)
from apps.ml_platform.serving import (  # noqa: E402
    _BATCH_CHUNK_SIZE,
    ModelServingEngine,
    _model_cache,
)

TENANT = "test-tenant-ml-serving"


class _SumModel:
    """Deterministic stand-in with a sklearn-style ``predict``."""

    def predict(self, x):
        if isinstance(x, dict) and x.get("boom"):
            raise ValueError("bad input")
        return float(sum(x.get("features", [])))


@pytest.fixture
def endpoint(db):
    reg = RegisteredModel.objects.create(tenant_id=TENANT, name="stub-reg")
    mv = ModelVersion.objects.create(
        tenant_id=TENANT,
        registered_model=reg,
        version=1,
        storage_path="memory://stub",
    )
    ep = ModelEndpoint.objects.create(
        tenant_id=TENANT,
        name="stub-endpoint",
        model_version=mv,
        status=ModelEndpoint.STATUS_ACTIVE,
    )
    _model_cache.put(str(mv.id), _SumModel(), {"format": "pickle"})
    yield ep
    _model_cache.clear()


class TestBatchPredict:
    def test_scores_every_item_across_chunks(self, endpoint):
        """Dataset larger than one chunk is fully scored through predict()."""
        engine = ModelServingEngine()
        dataset = [{"features": [i, i + 1]} for i in range(_BATCH_CHUNK_SIZE + 8)]

        result = engine.batch_predict(str(endpoint.id), dataset)

        assert result["endpoint_id"] == str(endpoint.id)
        assert result["status"] == "completed"
        assert result["dataset_size"] == len(dataset)
        assert result["predictions"] == [2 * i + 1 for i in range(len(dataset))]
        assert result["errors"] == []
        assert result["latency_ms"] >= 0

        endpoint.refresh_from_db()
        assert endpoint.invocation_count == len(dataset)

    def test_collects_per_item_errors(self, endpoint):
        """A failing item is recorded in errors without aborting the batch."""
        engine = ModelServingEngine()
        dataset = [
            {"features": [1, 2]},
            {"boom": True},
            {"features": [5, 6]},
        ]

        result = engine.batch_predict(str(endpoint.id), dataset)

        assert result["status"] == "completed_with_errors"
        assert result["predictions"] == [3, 11]
        assert len(result["errors"]) == 1
        assert result["errors"][0]["index"] == 1
        assert "bad input" in result["errors"][0]["error"]

    def test_unknown_endpoint_raises(self):
        engine = ModelServingEngine()
        with pytest.raises(ValueError, match="not found"):
            engine.batch_predict("00000000-0000-0000-0000-000000000000", [{"features": [1]}])
