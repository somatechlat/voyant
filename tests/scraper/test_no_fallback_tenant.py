"""VOY-ARCH-LAW-00 (tenant-fallback purge, wave P0 lane P0-A) — scraper tests.

Every removal ships a test asserting the failure now FAILS:

-   ``store_artifact`` without a stated tenant raises ``TenantRequiredError``
    (the activity FAILS — it is never stored under a default tenant);
-   ``ScrapeTemplate`` create without a tenant is rejected (the model's implicit
    ``default="system"`` is gone);
-   an ``AgentSkill.name`` collision surfaces as an explicit 409 with a named
    reason — never an auto-suffix/rename, never a masked IntegrityError.
"""

from __future__ import annotations

import json
from uuid import uuid4

import pytest
from django.test import Client

from apps.scraper.activities.storage_activities import (
    StorageActivities,
)
from apps.scraper.activities.storage_activities import (
    TenantRequiredError as StorageTenantRequiredError,
)
from apps.scraper.models import AgentSkill, ScrapeTemplate
from apps.scraper.models import TenantRequiredError as TemplateTenantRequiredError
from tests.auth_support import TokenSession, jwks_patched

pytestmark = pytest.mark.django_db

TENANT_A = "tenant-nofallback-a"
TENANT_B = "tenant-nofallback-b"

#: Real RS256 identities (VOY-ARCH-LAW-00, P0-E test sweep): the bare
#: X-Tenant-ID header-trust convention is gone — requests authenticate with
#: genuinely signed, genuinely validated tokens.
_TOKENS = TokenSession()


@pytest.fixture(autouse=True)
def _real_identity_boundary():
    with jwks_patched():
        yield
        _TOKENS.unbind()


def _identity(tenant: str) -> dict[str, str]:
    return _TOKENS.headers(tenant=tenant, uid=f"u-{tenant}", bind_context=False)


class TestStoreArtifactTenantRequired:
    @pytest.mark.parametrize("params", [{}, {"tenant_id": ""}, {"tenant_id": "   "}])
    def test_store_artifact_without_tenant_fails_loudly(self, params):
        with pytest.raises(StorageTenantRequiredError) as exc:
            StorageActivities().store_artifact(
                {"job_id": "job-1", "url": "https://example.com", "data": {}, **params}
            )
        message = str(exc.value)
        assert "tenant_id" in message
        assert "tenant" in message.lower()


class TestScrapeTemplateTenantRequired:
    def test_template_create_without_tenant_is_rejected(self):
        # The model no longer carries `default="system"` and refuses an
        # unscoped create outright (Django would otherwise insert an empty
        # tenant): the create FAILS loudly with a named reason.
        with pytest.raises(TemplateTenantRequiredError) as exc:
            ScrapeTemplate.objects.create(
                name="No-tenant listing",
                site_pattern="example.com",
                category="news",
                status="active",
                workflow=[{"action": "navigate", "url": "https://example.com/"}],
                selectors={"title": "h1"},
                options={},
            )
        assert "tenant" in str(exc.value).lower()

    def test_template_create_with_tenant_still_works(self):
        tpl = ScrapeTemplate.objects.create(
            tenant_id=TENANT_A,
            name="With-tenant listing",
            site_pattern="example.com",
            category="news",
            status="active",
            workflow=[{"action": "navigate", "url": "https://example.com/"}],
            selectors={"title": "h1"},
            options={},
        )
        assert tpl.tenant_id == TENANT_A
        assert tpl.tenant_id != "system"


class TestAgentSkillNameCollision:
    """AgentSkill.name is globally unique (models.py — constraint unchanged;
    the global-vs-per-tenant question is flagged for lead adjudication). A
    collision must surface as an explicit 409 with a named reason."""

    _payload = {
        "name": "collision-skill",
        "description": "d",
        "steps": [],
        "tools": [],
        "parameters": {},
    }

    def _create(self, client: Client, tenant: str, name: str):
        return client.post(
            "/v1/scraper/v2/agent-skills",
            data=json.dumps({**self._payload, "name": name}),
            content_type="application/json",
            headers=_identity(tenant),
        )

    def test_collision_is_explicit_409_not_a_rename(self):
        # Run-unique name: the shared test DB persists rows across runs.
        name = f"collision-skill-{uuid4().hex[:12]}"
        client = Client()
        first = self._create(client, TENANT_A, name)
        assert first.status_code == 201

        second = self._create(client, TENANT_A, name)
        assert second.status_code == 409
        body = second.json()
        detail = body.get("detail", "")
        assert name in detail
        assert "unique" in detail.lower()
        # No auto-suffix/rename ever happened: exactly one row, original name.
        assert AgentSkill.objects.filter(name=name).count() == 1
        assert not AgentSkill.objects.filter(name=f"{name}-2").exists()
        assert not AgentSkill.objects.filter(name=f"{name}-1").exists()

    def test_cross_tenant_collision_is_still_explicit_409(self):
        # Names are globally unique today: even a foreign tenant's collision
        # is refused explicitly (FLAGGED for lead: per-tenant uniqueness would
        # need adjudication + migration — the constraint is NOT changed here).
        name = f"cross-tenant-skill-{uuid4().hex[:12]}"
        client = Client()
        assert self._create(client, TENANT_A, name).status_code == 201
        second = self._create(client, TENANT_B, name)
        assert second.status_code == 409
        assert "unique" in second.json().get("detail", "").lower()

    def test_rename_onto_taken_name_is_explicit_409(self):
        name_a = f"rename-a-{uuid4().hex[:12]}"
        name_b = f"rename-b-{uuid4().hex[:12]}"
        client = Client()
        assert self._create(client, TENANT_A, name_a).status_code == 201
        assert self._create(client, TENANT_A, name_b).status_code == 201

        skill_id = AgentSkill.objects.get(name=name_a).id
        resp = client.put(
            f"/v1/scraper/v2/agent-skills/{skill_id}",
            data=json.dumps({"name": name_b}),
            content_type="application/json",
            headers=_identity(TENANT_A),
        )
        assert resp.status_code == 409
        assert "unique" in resp.json().get("detail", "").lower()
        # The rename is refused — no auto-suffix, both rows keep their names.
        assert AgentSkill.objects.filter(name=name_a).exists()
        assert AgentSkill.objects.filter(name=name_b).count() == 1
