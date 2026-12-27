"""Shared real-stack builders for model-to-ontology binding tests (VOY-F-069)."""

from __future__ import annotations

import pickle
import uuid
from datetime import UTC, datetime
from pathlib import Path

from apps.features.models import Feature, FeatureGroup, FeatureValue
from apps.ml_platform.models import ModelEndpoint, ModelVersion, RegisteredModel
from apps.ontology.services import ObjectService, ObjectTypeService


#: Deterministic pickled model classes (module level so pickle can re-import).
class ChurnScoreModel:
    def predict(self, input_data):
        tenure = float(input_data["tenure"])
        balance = float(input_data["balance"])
        return round(balance / 1000.0 - tenure * 0.05, 4)


class RiskScoreModel:
    def predict(self, input_data):
        tenure = float(input_data["tenure"])
        balance = float(input_data["balance"])
        return round(balance / 500.0 - tenure * 0.1, 4)


DEFAULT_ROWS = (("c1", 24, 5000.0), ("c2", 6, 2000.0))
DEFAULT_MAPPING = {"tenure": "tenure_months", "balance": "balance_eur"}


def expected_v1(tenure: float, balance: float) -> float:
    return round(balance / 1000.0 - tenure * 0.05, 4)


def expected_v2(tenure: float, balance: float) -> float:
    return round(balance / 500.0 - tenure * 0.1, 4)


def make_model(
    tenant_id: str,
    tmp_path,
    *,
    model_name: str = "churn-model",
    version: int = 1,
    model_cls=None,
    realm: str = "ac-realm",
):
    """RegisteredModel + ModelVersion (pickled artifact) + active ModelEndpoint."""
    model_cls = model_cls or ChurnScoreModel
    suffix = uuid.uuid4().hex[:8]
    artifact = Path(tmp_path) / f"{model_name}-v{version}-{suffix}.pkl"
    artifact.write_bytes(pickle.dumps(model_cls()))
    model = RegisteredModel.objects.create(
        tenant_id=tenant_id, realm=realm, name=f"{model_name}-{suffix}"
    )
    mv = ModelVersion.objects.create(
        tenant_id=tenant_id,
        realm=realm,
        registered_model=model,
        version=version,
        storage_path=str(artifact),
    )
    endpoint = ModelEndpoint.objects.create(
        tenant_id=tenant_id,
        realm=realm,
        name=f"{model_name}-ep-v{version}-{suffix}",
        model_version=mv,
        status=ModelEndpoint.STATUS_ACTIVE,
    )
    return model, mv, endpoint


def make_ontology(
    tenant_id: str,
    *,
    type_name: str = "Customer",
    rows=DEFAULT_ROWS,
    realm: str = "ac-realm",
):
    suffix = uuid.uuid4().hex[:8]
    ot = ObjectTypeService.create(
        tenant_id,
        name=f"{type_name}-{suffix}",
        description="",
        properties=[
            {"name": "customer_id", "property_type": "string", "required": True},
            {"name": "churn_risk", "property_type": "float", "required": False},
        ],
        created_by="u-test",
    )
    objects = {}
    for key, _tenure, _balance in rows:
        objects[key] = ObjectService.create(
            tenant_id, str(ot.id), {"customer_id": key}, created_by="u-test"
        )
    return ot, objects


def make_features(
    tenant_id: str,
    *,
    group_name: str = "customer_features",
    rows=DEFAULT_ROWS,
    realm: str = "ac-realm",
):
    suffix = uuid.uuid4().hex[:8]
    group = FeatureGroup.objects.create(
        tenant_id=tenant_id,
        realm=realm,
        name=f"{group_name}-{suffix}",
        entity_key="customer_id",
    )
    tenure = Feature.objects.create(
        tenant_id=tenant_id,
        realm=realm,
        feature_group=group,
        name="tenure_months",
        data_type=Feature.DataType.FLOAT,
    )
    balance = Feature.objects.create(
        tenant_id=tenant_id,
        realm=realm,
        feature_group=group,
        name="balance_eur",
        data_type=Feature.DataType.FLOAT,
    )
    now = datetime.now(UTC)
    for key, t, b in rows:
        FeatureValue.objects.create(
            tenant_id=tenant_id,
            realm=realm,
            feature=tenure,
            entity_key_value=key,
            value=t,
            computed_at=now,
        )
        FeatureValue.objects.create(
            tenant_id=tenant_id,
            realm=realm,
            feature=balance,
            entity_key_value=key,
            value=b,
            computed_at=now,
        )
    return group, {"tenure_months": tenure, "balance_eur": balance}
