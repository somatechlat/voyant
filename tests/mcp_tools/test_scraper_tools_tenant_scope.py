"""Tenant-sweep exit checks for the MCP scraper-tool family (ACs as tests).

Proves the three defects of the tenant sweep round are gone, end to end
against real DB rows (no code under test mocked):

1.  **Cross-tenant reads** — every scraper tool lookup (template / run / job /
    skill / workflow / preset) is scoped to the caller's stated tenant: a
    foreign id is the honest not-found shape (never the foreign row, never a
    hint that it exists elsewhere), and list surfaces show only the caller's
    own rows.
2.  **`_tenant` is fail-closed** — a missing/blank tenant raises
    ``TenantRequiredError`` out of every tool body (uniformly, never swallowed
    into an ``{"error": ...}`` dict by the bodies' broad exception handlers),
    and no call path may fall back to ``settings.default_tenant_id``.
3.  **Malformed ids are 4xx, never 500** — the ``template_api`` id lookups
    raise the family refusal shapes: malformed id ⇒ 400 bad-id, valid-but
    -absent or foreign id ⇒ 404 not-found (no existence leakage).

Create flows stamp the caller's tenant on every row they create (never the
model's implicit ``default="system"``).

Cross-tenant REFUSAL at the gateway (arguments naming another tenant) is
already locked by ``test_gateway.py::
test_cross_tenant_arguments_denied_before_execution`` — cited, not duplicated.

Run through the isolated test DB (tests/conftest.py) like the rest of
``tests/mcp_tools``: real DB rows, serially with the other suites.
"""

from __future__ import annotations

import json
from uuid import uuid4

import pytest
from django.test import Client
from ninja.errors import HttpError

from apps.scraper.models import (
    AgentSkill,
    ScrapeJob,
    ScrapeRun,
    ScrapeTemplate,
    ScrapeWorkflow,
)
from apps.scraper.template_api import execute_template
from apps.workflows.models import PresetJob
from tests.auth_support import TokenSession, jwks_patched
from tests.mcp_tools.test_gateway_common import unique_tenant

pytestmark = pytest.mark.django_db

TENANT_A = unique_tenant()
TENANT_B = unique_tenant()
BASE = "/v1/scraper"

#: Real RS256 identity (VOY-ARCH-LAW-00, P0-E test sweep): the bare
#: X-Tenant-ID header-trust convention is gone — the HTTP surface requests
#: authenticate with a genuinely signed, genuinely validated token whose
#: tenant claim matches their header.
_TOKENS = TokenSession()


@pytest.fixture(autouse=True)
def _real_identity_boundary():
    with jwks_patched():
        yield
    _TOKENS.unbind()


def _identity(tenant: str) -> dict[str, str]:
    return _TOKENS.headers(tenant=tenant, uid=f"u-{tenant}", bind_context=False)


# ---------------------------------------------------------------------------
# Row factories (real rows — the only fixture kind under the family law)
# ---------------------------------------------------------------------------


def _make_template(tenant: str, name: str = "Listing harvest") -> ScrapeTemplate:
    return ScrapeTemplate.objects.create(
        tenant_id=tenant,
        name=name,
        site_pattern="example.com",
        category="news",
        status="active",
        workflow=[{"action": "navigate", "url": "https://example.com/{{path}}"}],
        selectors={"title": "h1"},
        options={},
    )


def _make_job(tenant: str) -> ScrapeJob:
    return ScrapeJob.objects.create(tenant_id=tenant, urls=["https://example.com/"])


def _make_run(tenant: str) -> ScrapeRun:
    return ScrapeRun.objects.create(task=_make_job(tenant), tenant_id=tenant)


def _make_skill(tenant: str) -> AgentSkill:
    # AgentSkill.name is globally unique — a per-row unique name keeps the
    # cross-tenant fixtures from colliding with each other.
    return AgentSkill.objects.create(
        tenant_id=tenant, name=f"skill-{uuid4().hex}", steps=[], tools=[]
    )


def _make_preset(tenant: str) -> PresetJob:
    return PresetJob.objects.create(
        tenant_id=tenant, preset_name=f"preset-{uuid4().hex}", source_id="src-1"
    )


# ===========================================================================
# AC1 — cross-tenant reads: honest not-found, never the foreign row
# ===========================================================================


class TestCrossTenantReadsAreHonestNotFound:
    def test_template_get_foreign_id_is_not_found_own_id_resolves(self):
        from apps.mcp.tools_scraper_templates import tool_templates_get

        template = _make_template(TENANT_A)

        foreign = tool_templates_get(str(template.id), tenant_id=TENANT_B)
        assert foreign == {"error": "Template not found"}

        own = tool_templates_get(str(template.id), tenant_id=TENANT_A)
        assert own["id"] == str(template.id)
        assert own["name"] == template.name

    def test_template_run_foreign_id_is_not_found_without_side_effects(self):
        from apps.mcp.tools_scraper_ops_jobs import tool_scraper_template_run

        template = _make_template(TENANT_A)

        result = tool_scraper_template_run(str(template.id), tenant_id=TENANT_B)
        assert result == {"error": "Template not found", "template_id": str(template.id)}
        # Honest refusal runs nothing: no job row for either tenant.
        assert not ScrapeJob.objects.exists()

    def test_job_status_foreign_id_is_not_found(self):
        from apps.mcp.tools_scraper_ops_jobs import tool_scraper_task_status

        job = _make_job(TENANT_A)

        foreign = tool_scraper_task_status(job_id=str(job.job_id), tenant_id=TENANT_B)
        assert foreign == {"error": "Job not found", "job_id": str(job.job_id)}

        own = tool_scraper_task_status(job_id=str(job.job_id), tenant_id=TENANT_A)
        assert own["job_id"] == str(job.job_id)

    def test_task_run_foreign_id_is_not_found_without_side_effects(self):
        from apps.mcp.tools_scraper_ops_jobs import tool_scraper_task_run

        job = _make_job(TENANT_A)

        result = tool_scraper_task_run(str(job.job_id), tenant_id=TENANT_B)
        assert result == {"error": "Job not found", "job_id": str(job.job_id)}

        job.refresh_from_db()
        assert job.status == ScrapeJob.Status.QUEUED  # never dispatched

    def test_run_status_foreign_id_is_not_found(self):
        from apps.mcp.tools_scraper_ops_jobs import tool_scraper_task_status

        run = _make_run(TENANT_A)

        foreign = tool_scraper_task_status(run_id=str(run.id), tenant_id=TENANT_B)
        assert foreign == {"error": "Run not found", "run_id": str(run.id)}

        own = tool_scraper_task_status(run_id=str(run.id), tenant_id=TENANT_A)
        assert own["run_id"] == str(run.id)

    def test_skill_execute_foreign_id_is_not_found(self):
        from apps.mcp.tools_scraper_ops_skills import tool_scraper_skill_execute

        skill = _make_skill(TENANT_A)

        foreign = tool_scraper_skill_execute(str(skill.id), tenant_id=TENANT_B)
        assert foreign == {"error": "Skill not found", "skill_id": str(skill.id)}

    def test_workflow_run_foreign_id_is_not_found_without_side_effects(self):
        from apps.mcp.tools_scraper_ops_jobs import tool_scraper_workflow_run

        wf = ScrapeWorkflow.objects.create(
            name="wf", steps=[], input_schema={}, output_schema={}, tenant_id=TENANT_A
        )

        result = tool_scraper_workflow_run(str(wf.id), tenant_id=TENANT_B)
        assert result == {"error": "Workflow not found", "workflow_id": str(wf.id)}
        assert not ScrapeJob.objects.exists()

    def test_template_list_surfaces_never_leak_foreign_rows(self):
        from apps.mcp.tools_scraper_ops_jobs import tool_scraper_template_list
        from apps.mcp.tools_scraper_templates import (
            tool_templates_list,
            tool_templates_search,
        )

        template = _make_template(TENANT_A)

        assert tool_scraper_template_list(tenant_id=TENANT_B) == []
        assert tool_templates_list(tenant_id=TENANT_B) == []
        assert tool_templates_search(template.name, tenant_id=TENANT_B) == []

        listed = tool_scraper_template_list(tenant_id=TENANT_A)
        assert [row["id"] for row in listed] == [str(template.id)]
        found = tool_templates_search(template.name, tenant_id=TENANT_A)
        assert [row["id"] for row in found] == [str(template.id)]

    def test_skill_list_never_leaks_foreign_rows(self):
        from apps.mcp.tools_scraper_ops_skills import tool_scraper_skill_list

        skill = _make_skill(TENANT_A)

        assert tool_scraper_skill_list(tenant_id=TENANT_B) == []
        own = tool_scraper_skill_list(tenant_id=TENANT_A)
        assert [row["id"] for row in own] == [str(skill.id)]

    def test_preset_reads_are_tenant_scoped(self):
        from apps.mcp.tools_catalog import tool_presets_get, tool_presets_list

        preset = _make_preset(TENANT_A)

        assert tool_presets_list(tenant_id=TENANT_B) == []
        with pytest.raises(ValueError, match="Preset job not found"):
            tool_presets_get(str(preset.id), tenant_id=TENANT_B)

        assert [row["preset_name"] for row in tool_presets_list(tenant_id=TENANT_A)] == [
            preset.preset_name
        ]
        assert tool_presets_get(str(preset.id), tenant_id=TENANT_A)


# ===========================================================================
# AC2 — create flows stamp the caller's tenant (never a model default)
# ===========================================================================


class TestCreatesStampCallerTenant:
    def test_task_create_stamps_caller_tenant(self, monkeypatch):
        # SSRF is not what this round proves; the family suite exercises the
        # real validator separately (tests/scraper/test_template_security.py)
        # and uses the same boundary stub for tenant-row tests.
        monkeypatch.setattr("apps.scraper.security.validate_urls", lambda urls: list(urls))
        from apps.mcp.tools_scraper_ops_jobs import tool_scraper_task_create

        result = tool_scraper_task_create(urls=["https://example.com/data"], tenant_id=TENANT_A)
        assert "error" not in result

        job = ScrapeJob.objects.get(job_id=result["job_id"])
        assert job.tenant_id == TENANT_A

        # And the stamped row is invisible to any other tenant.
        from apps.mcp.tools_scraper_ops_jobs import tool_scraper_task_status

        assert tool_scraper_task_status(job_id=result["job_id"], tenant_id=TENANT_B) == {
            "error": "Job not found",
            "job_id": result["job_id"],
        }

    def test_workflow_create_stamps_caller_tenant(self):
        from apps.mcp.tools_scraper_ops_jobs import tool_scraper_workflow_create

        result = tool_scraper_workflow_create(
            name="wf-stamp",
            steps=[{"action": "navigate", "url": "https://example.com/"}],
            tenant_id=TENANT_A,
        )
        assert result.get("status") == "created"

        wf = ScrapeWorkflow.objects.get(id=result["workflow_id"])
        assert wf.tenant_id == TENANT_A

    def test_template_create_stamps_caller_tenant_not_model_default(self):
        from apps.mcp.tools_scraper_templates import tool_templates_create

        result = tool_templates_create(
            name=f"tmpl-{uuid4().hex}",
            category="news",
            site_pattern="example.com",
            workflow=[{"action": "navigate", "url": "https://example.com/"}],
            tenant_id=TENANT_A,
        )
        assert result.get("status") == "created"

        template = ScrapeTemplate.objects.get(id=result["id"])
        # The create path states the tenant explicitly: it is never the model
        # field's implicit ``default="system"`` (apps/scraper/models.py).
        assert template.tenant_id == TENANT_A
        assert template.tenant_id != "system"

        from apps.mcp.tools_scraper_templates import tool_templates_get

        assert tool_templates_get(result["id"], tenant_id=TENANT_B) == {
            "error": "Template not found"
        }


# ===========================================================================
# AC3 — _tenant is fail-closed out of every tool body (defect 2)
# ===========================================================================


class TestTenantResolutionFailsClosed:
    @staticmethod
    def _blank_tenant_calls():
        """(tool, kwargs) pairs — one representative tool per module family."""
        from apps.mcp.tools_catalog import tool_presets_list
        from apps.mcp.tools_scraper_ops_jobs import (
            tool_scraper_task_status,
            tool_scraper_template_list,
        )
        from apps.mcp.tools_scraper_ops_skills import tool_scraper_skill_list
        from apps.mcp.tools_scraper_templates import tool_templates_list

        return [
            ("templates.list", tool_templates_list, {}),
            ("template.list", tool_scraper_template_list, {}),
            (
                "task.status",
                tool_scraper_task_status,
                {"job_id": "00000000-0000-0000-0000-000000000000"},
            ),
            ("skill.list", tool_scraper_skill_list, {}),
            ("presets.list", tool_presets_list, {}),
        ]

    @pytest.mark.parametrize("blank", [None, "", "   ", "\t"])
    def test_missing_tenant_raises_out_of_every_tool_body(self, blank):
        """A tool call without a stated tenant is refused — and the refusal
        raises (``TenantRequiredError``) uniformly out of every tool body,
        never swallowed into an ``{"error": ...}`` dict by the bodies' broad
        ``except Exception`` handlers."""
        from apps.mcp.tools_core import TenantRequiredError

        for name, tool, kwargs in self._blank_tenant_calls():
            with pytest.raises(TenantRequiredError, match="X-Tenant-ID"):
                tool(tenant_id=blank, **kwargs)

    def test_task_status_blank_tenant_is_not_swallowed_by_except(self):
        """The broad ``except Exception`` in tool bodies must not convert the
        tenant refusal into a generic error payload."""
        from apps.mcp.tools_core import TenantRequiredError
        from apps.mcp.tools_scraper_ops_jobs import tool_scraper_task_status

        with pytest.raises(TenantRequiredError):
            tool_scraper_task_status(job_id=str(uuid4()), tenant_id="   ")

    def test_no_tool_resolves_a_default_tenant_ever(self):
        from apps.mcp.tools_core import TenantRequiredError, _tenant

        for blank in (None, "", "   "):
            with pytest.raises(TenantRequiredError):
                _tenant(blank)


# ===========================================================================
# AC4 — malformed ids are 4xx, never 500 (defect 3)
# ===========================================================================


class TestMalformedIdsAreRefusedNotFiveHundred:
    def test_execute_template_malformed_id_is_400(self):
        with pytest.raises(HttpError) as exc_info:
            execute_template("not-a-uuid", {}, TENANT_A)
        assert exc_info.value.status_code == 400
        assert "not a valid UUID" in exc_info.value.message

    def test_execute_template_absent_id_is_404(self):
        with pytest.raises(HttpError) as exc_info:
            execute_template(str(uuid4()), {}, TENANT_A)
        assert exc_info.value.status_code == 404
        assert exc_info.value.message == "Template not found"

    def test_execute_template_foreign_id_is_404_without_side_effects(self):
        template = _make_template(TENANT_B)

        with pytest.raises(HttpError) as exc_info:
            execute_template(str(template.id), {}, TENANT_A)
        assert exc_info.value.status_code == 404
        assert not ScrapeJob.objects.exists()  # the foreign template never ran

    def test_execute_template_blank_tenant_is_400(self):
        template = _make_template(TENANT_A)

        for blank in ("", "   "):
            with pytest.raises(HttpError) as exc_info:
                execute_template(str(template.id), {}, blank)
            assert exc_info.value.status_code == 400
            assert exc_info.value.message == "tenant_id is required"

    @pytest.mark.parametrize(
        ("method", "path"),
        [
            ("get", f"{BASE}/templates/not-a-uuid"),
            ("post", f"{BASE}/templates/not-a-uuid/run"),
            ("get", f"{BASE}/templates/not-a-uuid/preview"),
            ("get", f"{BASE}/jobs/not-a-uuid/audit"),
            ("get", f"{BASE}/jobs/not-a-uuid/audit/live"),
            ("get", f"{BASE}/jobs/not-a-uuid/results"),
        ],
    )
    def test_http_surface_malformed_id_is_400_not_500(self, method, path):
        client = Client()
        headers = _identity(TENANT_A)
        if method == "get":
            response = client.get(path, headers=headers)
        else:
            response = client.post(
                path,
                data=json.dumps({}),
                content_type="application/json",
                headers=headers,
            )
        assert response.status_code == 400  # family bad-id refusal, never a 500

    @pytest.mark.parametrize(
        "path_fn",
        [
            lambda uid: f"{BASE}/templates/{uid}",
            lambda uid: f"{BASE}/jobs/{uid}/results",
        ],
    )
    def test_http_surface_absent_id_is_404(self, path_fn):
        client = Client()
        response = client.get(path_fn(str(uuid4())), headers=_identity(TENANT_A))
        assert response.status_code == 404
