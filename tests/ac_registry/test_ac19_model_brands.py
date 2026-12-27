"""AC-19-012 — D-02 zero model-brand strings + the model-brand sweep gate.

The gate (``scripts/verification/check_model_brands.py``) is the CI authority
for the string sweep across ``dashboard/src`` and the product API modules; it
runs green on the tree and red on a seeded hit. Bound nodes also sweep product
API responses on the real stack for model-brand strings.
"""

from __future__ import annotations

import importlib.util
import json
import uuid
from pathlib import Path

import pytest
from django.test import Client

from tests.auth_support import TokenSession, jwks_patched

pytestmark = pytest.mark.django_db

ROOT = Path(__file__).resolve().parents[2]
GATE_PATH = ROOT / "scripts" / "verification" / "check_model_brands.py"

_TOKENS = TokenSession()


@pytest.fixture(autouse=True)
def _identity():
    with jwks_patched():
        yield
        _TOKENS.unbind()


def _gate():
    spec = importlib.util.spec_from_file_location("check_model_brands_under_test", GATE_PATH)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_ac_19_012_model_brand_gate_is_green_on_the_tree():
    findings = _gate().all_findings()
    assert findings == [], "D-02 model-brand sweep must be green: " + "; ".join(findings)


def test_ac_19_012_model_brand_gate_fails_on_a_seeded_hit(tmp_path):
    gate = _gate()
    ui = tmp_path / "dashboard" / "src" / "seeded.ts"
    ui.parent.mkdir(parents=True)
    ui.write_text("export const label = 'gpt-4o powered';\n", encoding="utf-8")
    api = tmp_path / "apps" / "demo" / "api_demo.py"
    api.parent.mkdir(parents=True)
    api.write_text('DEFAULT_MODEL = "cfg-model-01"\nBRAND_EXAMPLE = "claude-3"\n', encoding="utf-8")

    findings = gate.all_findings(root=tmp_path)

    assert any("dashboard/src/seeded.ts:1" in f for f in findings)
    assert any("apps/demo/api_demo.py:2" in f for f in findings)


def test_ac_19_012_model_brand_gate_ignores_neutral_fixture_ids(tmp_path):
    gate = _gate()
    ui = tmp_path / "dashboard" / "src" / "neutral.ts"
    ui.parent.mkdir(parents=True)
    ui.write_text(
        "export const LABEL = 'LLM (configurable, System Settings)';\n"
        "const configId = 'cfg-governed-01';\n",
        encoding="utf-8",
    )
    api = tmp_path / "apps" / "demo" / "api_demo.py"
    api.parent.mkdir(parents=True)
    api.write_text('MODEL_ID = "cfg-governed-01"\n', encoding="utf-8")

    assert gate.all_findings(root=tmp_path) == []


def test_ac_19_012_product_api_responses_carry_zero_brand_strings():
    """Real stack: product GET responses on a fresh tenant carry no model brand."""
    gate = _gate()
    tenant = f"tenant-d02-brands-{uuid.uuid4().hex[:8]}"
    headers = _TOKENS.headers(tenant=tenant, uid="u-d02-brands", bind_context=False)
    client = Client()
    paths = [
        "/v1/llm/providers",
        "/v1/llm/models",
        "/v1/ml/agents",
        "/v1/ml/endpoints",
        "/v1/ml/models",
        "/v1/approvals",
    ]
    for path in paths:
        response = client.get(path, headers=headers)
        assert response.status_code == 200, f"{path}: {response.status_code} {response.content}"
        body = json.dumps(response.json())
        assert gate.BRAND_RE.search(body) is None, (
            f"{path} response carries a model-brand string: {gate.BRAND_RE.search(body).group(0)!r}"
        )
