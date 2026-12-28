"""Real-stack smoke test for the Models vertical (V3) registry lifecycle.

Exercises the model registry end to end through the Django test client:
register a model, add a version, list, fetch detail, and clean up. This
is the first slice of the V3 vertical's spec-only -> live flip.
"""

from __future__ import annotations

import json
import uuid

import pytest
from django.test import Client

from apps.ml_platform.models import ModelVersion, RegisteredModel
from tests.auth_support import TokenSession, jwks_patched

pytestmark = pytest.mark.django_db

_TOKENS = TokenSession()


@pytest.fixture(autouse=True)
def _identity():
    with jwks_patched():
        yield
        _TOKENS.unbind()


def _tenant() -> str:
    return f"tenant-models-{uuid.uuid4().hex[:8]}"


def _headers(tenant: str) -> dict[str, str]:
    return _TOKENS.headers(tenant=tenant, uid="u-admin", roles=("voyant-admin",))


def _post(tenant, path, payload=None):
    return Client().post(
        path,
        data=json.dumps(payload or {}),
        content_type="application/json",
        headers=_headers(tenant),
    )


def _get(tenant, path):
    return Client().get(path, headers=_headers(tenant))


def test_register_list_get_model():
    tenant = _tenant()
    # register
    r = _post(tenant, "/v1/ml/models", {"name": "smoke-model", "description": "lifecycle smoke"})
    assert r.status_code == 200, r.content
    body = r.json()
    model_id = body["id"]
    assert body["name"] == "smoke-model"

    # list
    r = _get(tenant, "/v1/ml/models")
    assert r.status_code == 200
    assert any(m["id"] == model_id for m in r.json())

    # get detail
    r = _get(tenant, f"/v1/ml/models/{model_id}")
    assert r.status_code == 200
    detail = r.json()
    assert detail["name"] == "smoke-model"
    assert detail["versions"] == []

    # add a version
    r = _post(tenant, f"/v1/ml/models/{model_id}/versions", {"version": 1, "stage": "staging"})
    assert r.status_code in (200, 201), r.content

    # detail now has the version
    r = _get(tenant, f"/v1/ml/models/{model_id}")
    assert r.status_code == 200
    assert len(r.json()["versions"]) == 1

    # cleanup
    RegisteredModel.objects.filter(id=model_id, tenant_id=tenant).delete()
    ModelVersion.objects.filter(tenant_id=tenant).delete()
