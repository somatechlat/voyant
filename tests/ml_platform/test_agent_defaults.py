"""No seeded model defaults (D-02 · never-a-default law).

A created agent or evaluation is ``no configurado`` — ``model_provider``,
``model_name`` and ``judge_model`` default to EMPTY and hold only what the
caller explicitly supplied (a governed config id from screen 18's registry).
API payloads return the stored id or empty; a brand string is never a default,
fallback, sentinel or example.
"""

from __future__ import annotations

import pytest
from django.test import RequestFactory

from apps.ml_platform.api_agents import (
    create_agent,
    create_evaluation,
    get_agent,
    list_agents,
)
from apps.ml_platform.models import AgentDefinition, AgentEvaluation
from tests.auth_support import TokenSession, jwks_patched

pytestmark = pytest.mark.django_db

TENANT = "tenant-agent-defaults"

#: Real RS256 identity (VOY-ARCH-LAW-00, P0-E test sweep): the bare
#: X-Tenant-ID header-trust convention is gone — the request authenticates
#: with a genuinely signed, genuinely validated ``voyant-admin`` token (the
#: RBACManager's documented unfiltered path — the fixture rows here are
#: realm-less), bound exactly as ``RBACMiddleware`` binds it.
_TOKENS = TokenSession()


@pytest.fixture(autouse=True)
def _real_identity_boundary():
    with jwks_patched():
        _TOKENS.headers(tenant=TENANT, uid="u-agent-defaults", bind_context=True)
        yield
    _TOKENS.unbind()


def request_for():
    return RequestFactory().post(
        "/v1/ml/agents/",
        headers=_TOKENS.headers(tenant=TENANT, uid="u-agent-defaults", bind_context=False),
    )


class TestNoSeededDefaults:
    def test_model_fields_default_to_empty_at_the_model_layer(self):
        agent = AgentDefinition(tenant_id=TENANT, name="bare", system_prompt="p")
        evaluation = AgentEvaluation(tenant_id=TENANT, name="bare-eval")
        assert agent.model_provider == ""
        assert agent.model_name == ""
        assert evaluation.judge_model == ""

    def test_create_agent_never_seeds_a_model_default(self):
        result = create_agent(request_for(), {"name": "fresh", "system_prompt": "p"})

        agent = AgentDefinition.objects.get(id=result["id"], tenant_id=TENANT)
        assert agent.model_provider == ""
        assert agent.model_name == ""
        detail = get_agent(request_for(), str(agent.id))
        assert detail["model_provider"] == ""
        assert detail["model_name"] == ""
        (row,) = list(list_agents(request_for()))
        assert row["model"] == ""  # empty renders 'no configurado' client-side

    def test_create_evaluation_never_seeds_a_judge_default(self):
        agent = create_agent(request_for(), {"name": "eval-owner", "system_prompt": "p"})
        result = create_evaluation(request_for(), agent["id"], {"name": "fresh-eval"})

        evaluation = AgentEvaluation.objects.get(id=result["id"], tenant_id=TENANT)
        assert evaluation.judge_model == ""

    def test_explicit_governed_ids_are_stored_and_returned_verbatim(self):
        result = create_agent(
            request_for(),
            {
                "name": "configured",
                "system_prompt": "p",
                "model_provider": "prov-governed",
                "model_name": "cfg-model-01",
            },
        )
        agent = AgentDefinition.objects.get(id=result["id"], tenant_id=TENANT)
        assert agent.model_provider == "prov-governed"
        assert agent.model_name == "cfg-model-01"
        detail = get_agent(request_for(), str(agent.id))
        assert detail["model_provider"] == "prov-governed"
        assert detail["model_name"] == "cfg-model-01"

    def test_explicit_judge_model_is_stored_verbatim(self):
        agent = create_agent(request_for(), {"name": "judge-owner", "system_prompt": "p"})
        create_evaluation(
            request_for(), agent["id"], {"name": "judged", "judge_model": "cfg-judge-01"}
        )
        evaluation = AgentEvaluation.objects.get(tenant_id=TENANT, name="judged")
        assert evaluation.judge_model == "cfg-judge-01"
