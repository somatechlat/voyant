"""Cross-tenant isolation tests for the scraper v2 CRUD surface.

These tests prove the data-leak fix: every scraper v2 read and write is
scoped to the caller's tenant (``X-Tenant-ID``), so a caller from another

-   tenant cannot read rows (404 on detail, empty on list),
-   tenant cannot modify or delete rows (404 and the row is unchanged),
-   tenant cannot attach writes (runs/schedules/exports) to foreign tasks,

and requests without a tenant identity are rejected fail-closed (400)
instead of being silently assigned to a shared default tenant.
"""

from __future__ import annotations

import json

import pytest
from django.test import Client

from apps.scraper.models import (
    AgentSkill,
    ScrapeExport,
    ScrapeFingerprint,
    ScrapeJob,
    ScrapeProxy,
    ScrapeRun,
    ScrapeSchedule,
    ScrapeStep,
    ScrapeWorkflow,
)
from tests.auth_support import TokenSession, jwks_patched

pytestmark = pytest.mark.django_db

BASE = "/v1/scraper/v2"
TENANT_A = "tenant-a-scraper"
TENANT_B = "tenant-b-scraper"

#: Real RS256 identities (VOY-ARCH-LAW-00): the bare X-Tenant-ID header-trust
#: convention is gone — every request authenticates with a genuinely signed,
#: genuinely validated token whose tenant claim matches its header.
_TOKENS = TokenSession()


@pytest.fixture(autouse=True)
def _real_identity_boundary():
    """The IdP key-document stand-in is active for every test here; minted
    principals are unbound at teardown (tests/auth_support.py)."""
    with jwks_patched():
        yield
        _TOKENS.unbind()


def _identity(tenant: str) -> dict[str, str]:
    return _TOKENS.headers(tenant=tenant, uid=f"u-{tenant}", bind_context=False)


def _request(client, method, path, tenant, payload=None):
    """Issue an API request as ``tenant`` (real identity + matching claim)."""
    headers = _identity(tenant)
    if method in ("get", "delete"):
        return getattr(client, method)(path, headers=headers)
    return getattr(client, method)(
        path,
        data=json.dumps(payload if payload is not None else {}),
        content_type="application/json",
        headers=headers,
    )


class TestMissingTenantHeaderFailClosed:
    """A request that does not state its tenant must be rejected (400)."""

    @pytest.mark.parametrize(
        ("method", "path", "payload"),
        [
            ("get", f"{BASE}/fingerprints", None),
            ("post", f"{BASE}/fingerprints", {"user_agent": "ua"}),
            ("post", f"{BASE}/fingerprints/generate", None),
            ("get", f"{BASE}/proxies", None),
            ("post", f"{BASE}/proxies", {"provider": "p"}),
            ("get", f"{BASE}/runs", None),
            ("post", f"{BASE}/runs", {"task_id": "00000000-0000-0000-0000-000000000000"}),
            ("get", f"{BASE}/schedules", None),
            (
                "post",
                f"{BASE}/schedules",
                {"task_id": "00000000-0000-0000-0000-000000000000", "cron_expr": "* * * * *"},
            ),
            ("get", f"{BASE}/exports", None),
            (
                "post",
                f"{BASE}/exports",
                {"task_id": "00000000-0000-0000-0000-000000000000", "destination": "s3://b/x"},
            ),
            ("get", f"{BASE}/agent-skills", None),
            ("post", f"{BASE}/agent-skills", {"name": "s"}),
            ("get", f"{BASE}/workflows", None),
            ("post", f"{BASE}/workflows", {"name": "w"}),
            (
                "post",
                f"{BASE}/steps",
                {
                    "workflow_id": "00000000-0000-0000-0000-000000000000",
                    "step_type": "navigate",
                },
            ),
        ],
    )
    def test_request_without_tenant_header_is_rejected(self, method, path, payload):
        # A REAL identity with no tenant claim: the scraper's fail-closed 400
        # (it scopes by the explicit X-Tenant-ID header). Without any identity
        # the named refusal comes first — asserted below (VOY-ARCH-LAW-00).
        client = Client()
        headers = {"Authorization": _identity(TENANT_A)["Authorization"]}
        if method in ("get", "delete"):
            resp = getattr(client, method)(path, headers=headers)
        else:
            resp = getattr(client, method)(
                path,
                data=json.dumps(payload if payload is not None else {}),
                content_type="application/json",
                headers=headers,
            )
        assert resp.status_code == 400, resp.content

    def test_blank_tenant_header_is_rejected(self):
        client = Client()
        resp = client.get(
            f"{BASE}/fingerprints",
            headers={**_identity(TENANT_A), "X-Tenant-ID": "   "},
        )
        assert resp.status_code == 400, resp.content

    def test_request_without_identity_is_named_refusal(self):
        # No identity at all: the named refusal "Tenant identity required"
        # (apps/core/middleware.py get_tenant_id) comes first — never a
        # fabricated dev principal (VOY-ARCH-LAW-00). The refusal is a 400 JSON
        # body with the named reason (same seam as tests/unit/test_analyze_failure.py).
        client = Client()
        resp = client.get(f"{BASE}/fingerprints")
        assert resp.status_code == 400, resp.content
        assert "Tenant identity required" in resp.json().get("detail", "")


class TestFingerprintIsolation:
    @pytest.fixture(autouse=True)
    def setup(self):
        self.client = Client()
        resp = _request(
            self.client,
            "post",
            f"{BASE}/fingerprints",
            TENANT_A,
            {"user_agent": "ua-a", "viewport_width": 1280, "viewport_height": 720},
        )
        assert resp.status_code == 201, resp.content
        self.fp_id = resp.json()["id"]

    def test_cross_tenant_read_denied(self):
        assert (
            _request(self.client, "get", f"{BASE}/fingerprints/{self.fp_id}", TENANT_B).status_code
            == 404
        )
        assert (
            _request(self.client, "get", f"{BASE}/fingerprints/{self.fp_id}", TENANT_A).status_code
            == 200
        )

    def test_cross_tenant_update_denied_and_row_unchanged(self):
        resp = _request(
            self.client,
            "put",
            f"{BASE}/fingerprints/{self.fp_id}",
            TENANT_B,
            {"user_agent": "hijacked"},
        )
        assert resp.status_code == 404, resp.content
        fp = ScrapeFingerprint.objects.get(id=self.fp_id)
        assert fp.user_agent == "ua-a"
        assert fp.tenant_id == TENANT_A

    def test_cross_tenant_delete_denied_and_row_still_exists(self):
        resp = _request(self.client, "delete", f"{BASE}/fingerprints/{self.fp_id}", TENANT_B)
        assert resp.status_code == 404, resp.content
        assert ScrapeFingerprint.objects.filter(id=self.fp_id).exists()

    def test_lists_are_tenant_scoped(self):
        resp = _request(
            self.client,
            "post",
            f"{BASE}/fingerprints",
            TENANT_B,
            {"user_agent": "ua-b"},
        )
        assert resp.status_code == 201, resp.content
        fp_b_id = resp.json()["id"]
        assert ScrapeFingerprint.objects.get(id=fp_b_id).tenant_id == TENANT_B

        ids_a = {
            row["id"]
            for row in _request(self.client, "get", f"{BASE}/fingerprints", TENANT_A).json()
        }
        ids_b = {
            row["id"]
            for row in _request(self.client, "get", f"{BASE}/fingerprints", TENANT_B).json()
        }
        assert self.fp_id in ids_a
        assert fp_b_id not in ids_a
        assert fp_b_id in ids_b
        assert self.fp_id not in ids_b

    def test_generated_fingerprints_are_tenant_scoped(self):
        resp = _request(self.client, "post", f"{BASE}/fingerprints/generate", TENANT_B)
        assert resp.status_code == 201, resp.content
        gen_id = resp.json()["id"]
        assert ScrapeFingerprint.objects.get(id=gen_id).tenant_id == TENANT_B

        ids_a = {
            row["id"]
            for row in _request(self.client, "get", f"{BASE}/fingerprints", TENANT_A).json()
        }
        assert gen_id not in ids_a
        assert (
            _request(self.client, "get", f"{BASE}/fingerprints/{gen_id}", TENANT_A).status_code
            == 404
        )


class TestProxyIsolation:
    @pytest.fixture(autouse=True)
    def setup(self):
        self.client = Client()
        resp = _request(
            self.client,
            "post",
            f"{BASE}/proxies",
            TENANT_A,
            {"provider": "prov-a", "endpoints": ["http://proxy-a:8080"]},
        )
        assert resp.status_code == 201, resp.content
        self.proxy_id = resp.json()["id"]

    def test_cross_tenant_read_denied(self):
        assert (
            _request(self.client, "get", f"{BASE}/proxies/{self.proxy_id}", TENANT_B).status_code
            == 404
        )
        assert (
            _request(self.client, "get", f"{BASE}/proxies/{self.proxy_id}", TENANT_A).status_code
            == 200
        )

    def test_cross_tenant_update_denied_and_row_unchanged(self):
        resp = _request(
            self.client,
            "put",
            f"{BASE}/proxies/{self.proxy_id}",
            TENANT_B,
            {"provider": "hijacked"},
        )
        assert resp.status_code == 404, resp.content
        proxy = ScrapeProxy.objects.get(id=self.proxy_id)
        assert proxy.provider == "prov-a"
        assert proxy.tenant_id == TENANT_A

    def test_cross_tenant_delete_denied_and_row_still_exists(self):
        resp = _request(self.client, "delete", f"{BASE}/proxies/{self.proxy_id}", TENANT_B)
        assert resp.status_code == 404, resp.content
        assert ScrapeProxy.objects.filter(id=self.proxy_id).exists()

    def test_lists_are_tenant_scoped(self):
        ids_a = {
            row["id"] for row in _request(self.client, "get", f"{BASE}/proxies", TENANT_A).json()
        }
        ids_b = {
            row["id"] for row in _request(self.client, "get", f"{BASE}/proxies", TENANT_B).json()
        }
        assert self.proxy_id in ids_a
        assert self.proxy_id not in ids_b


class TestRunIsolation:
    @pytest.fixture(autouse=True)
    def setup(self):
        self.client = Client()
        self.job_a = ScrapeJob.objects.create(tenant_id=TENANT_A, urls=["https://example.com/a"])
        resp = _request(
            self.client,
            "post",
            f"{BASE}/runs",
            TENANT_A,
            {"task_id": str(self.job_a.job_id), "trace_id": "trace-a"},
        )
        assert resp.status_code == 201, resp.content
        self.run_id = resp.json()["id"]

    def test_create_attached_to_foreign_task_denied(self):
        resp = _request(
            self.client,
            "post",
            f"{BASE}/runs",
            TENANT_B,
            {"task_id": str(self.job_a.job_id), "trace_id": "trace-b"},
        )
        assert resp.status_code == 404, resp.content
        assert ScrapeRun.objects.count() == 1
        assert ScrapeRun.objects.get(id=self.run_id).tenant_id == TENANT_A

    def test_cross_tenant_read_denied(self):
        assert (
            _request(self.client, "get", f"{BASE}/runs/{self.run_id}", TENANT_B).status_code == 404
        )
        assert (
            _request(self.client, "get", f"{BASE}/runs/{self.run_id}", TENANT_A).status_code == 200
        )

    def test_same_tenant_update_via_json_body_works(self):
        """PATCH sends a JSON body (not query params) and updates the run."""
        resp = _request(
            self.client,
            "patch",
            f"{BASE}/runs/{self.run_id}",
            TENANT_A,
            {"status": "running"},
        )
        assert resp.status_code == 200, resp.content
        run = ScrapeRun.objects.get(id=self.run_id)
        assert run.status == ScrapeRun.Status.RUNNING
        assert run.started_at is not None

    def test_cross_tenant_update_denied_and_row_unchanged(self):
        resp = _request(
            self.client,
            "patch",
            f"{BASE}/runs/{self.run_id}",
            TENANT_B,
            {"status": "failed"},
        )
        assert resp.status_code == 404, resp.content
        assert ScrapeRun.objects.get(id=self.run_id).status == ScrapeRun.Status.QUEUED

    def test_cross_tenant_delete_denied_and_row_still_exists(self):
        resp = _request(self.client, "delete", f"{BASE}/runs/{self.run_id}", TENANT_B)
        assert resp.status_code == 404, resp.content
        assert ScrapeRun.objects.filter(id=self.run_id).exists()

    def test_lists_are_tenant_scoped(self):
        ids_b = _request(self.client, "get", f"{BASE}/runs", TENANT_B).json()
        assert ids_b == []
        ids_a = {row["id"] for row in _request(self.client, "get", f"{BASE}/runs", TENANT_A).json()}
        assert self.run_id in ids_a


class TestScheduleAndExportIsolation:
    """ScrapeSchedule and ScrapeExport share the task-scoped CRUD shape."""

    @pytest.fixture(autouse=True)
    def setup(self):
        self.client = Client()
        self.job_a = ScrapeJob.objects.create(tenant_id=TENANT_A, urls=["https://example.com/a"])

    def _create(self, resource, payload, tenant):
        return _request(self.client, "post", f"{BASE}/{resource}", tenant, payload)

    @pytest.mark.parametrize(
        ("resource", "payload", "update_payload"),
        [
            (
                "schedules",
                {"task_id": None, "cron_expr": "0 * * * *"},
                {"enabled": False},
            ),
            (
                "exports",
                {"task_id": None, "destination": "s3://bucket/x"},
                {"format": "csv"},
            ),
        ],
    )
    def test_cross_tenant_write_and_read_denied(self, resource, payload, update_payload):
        create_payload = dict(payload, task_id=str(self.job_a.job_id))
        resp = self._create(resource, create_payload, TENANT_A)
        assert resp.status_code == 201, resp.content
        row_id = resp.json()["id"]

        # Cross-tenant create against a foreign task is denied.
        resp = self._create(resource, create_payload, TENANT_B)
        assert resp.status_code == 404, resp.content

        # Cross-tenant read / update / delete are denied.
        assert (
            _request(self.client, "get", f"{BASE}/{resource}/{row_id}", TENANT_B).status_code == 404
        )
        assert (
            _request(
                self.client, "put", f"{BASE}/{resource}/{row_id}", TENANT_B, update_payload
            ).status_code
            == 404
        )
        assert (
            _request(self.client, "delete", f"{BASE}/{resource}/{row_id}", TENANT_B).status_code
            == 404
        )
        assert (
            _request(self.client, "get", f"{BASE}/{resource}/{row_id}", TENANT_A).status_code == 200
        )

        # Lists are tenant-scoped.
        ids_b = _request(self.client, "get", f"{BASE}/{resource}", TENANT_B).json()
        assert ids_b == []
        ids_a = {
            row["id"] for row in _request(self.client, "get", f"{BASE}/{resource}", TENANT_A).json()
        }
        assert row_id in ids_a

        # Model-level truth: exactly one row, owned by tenant A.
        model = ScrapeSchedule if resource == "schedules" else ScrapeExport
        rows = model.objects.all()
        assert rows.count() == 1
        assert rows.get(id=row_id).tenant_id == TENANT_A


class TestAgentSkillIsolation:
    @pytest.fixture(autouse=True)
    def setup(self):
        self.client = Client()
        resp = _request(self.client, "post", f"{BASE}/agent-skills", TENANT_A, {"name": "skill-a"})
        assert resp.status_code == 201, resp.content
        self.skill_id = resp.json()["id"]

    def test_cross_tenant_read_update_delete_denied(self):
        assert (
            _request(
                self.client, "get", f"{BASE}/agent-skills/{self.skill_id}", TENANT_B
            ).status_code
            == 404
        )
        resp = _request(
            self.client,
            "put",
            f"{BASE}/agent-skills/{self.skill_id}",
            TENANT_B,
            {"name": "hijacked"},
        )
        assert resp.status_code == 404, resp.content
        assert AgentSkill.objects.get(id=self.skill_id).name == "skill-a"

        resp = _request(self.client, "delete", f"{BASE}/agent-skills/{self.skill_id}", TENANT_B)
        assert resp.status_code == 404, resp.content
        assert AgentSkill.objects.filter(id=self.skill_id).exists()

    def test_lists_are_tenant_scoped(self):
        ids_b = _request(self.client, "get", f"{BASE}/agent-skills", TENANT_B).json()
        assert ids_b == []
        ids_a = {
            row["id"]
            for row in _request(self.client, "get", f"{BASE}/agent-skills", TENANT_A).json()
        }
        assert self.skill_id in ids_a


class TestWorkflowStepIsolation:
    """ScrapeStep has no tenant column of its own: it is scoped via its workflow."""

    @pytest.fixture(autouse=True)
    def setup(self):
        self.client = Client()
        resp = _request(self.client, "post", f"{BASE}/workflows", TENANT_A, {"name": "wf-a"})
        assert resp.status_code == 201, resp.content
        self.wf_id = resp.json()["id"]
        resp = _request(
            self.client,
            "post",
            f"{BASE}/steps",
            TENANT_A,
            {"workflow_id": self.wf_id, "step_type": "navigate"},
        )
        assert resp.status_code == 201, resp.content
        self.step_id = resp.json()["id"]

    def test_cross_tenant_create_step_on_foreign_workflow_denied(self):
        resp = _request(
            self.client,
            "post",
            f"{BASE}/steps",
            TENANT_B,
            {"workflow_id": self.wf_id, "step_type": "click"},
        )
        assert resp.status_code == 404, resp.content
        assert ScrapeStep.objects.count() == 1

    def test_cross_tenant_step_list_is_empty(self):
        assert (
            _request(self.client, "get", f"{BASE}/workflows/{self.wf_id}/steps", TENANT_B).json()
            == []
        )
        resp = _request(self.client, "get", f"{BASE}/workflows/{self.wf_id}/steps", TENANT_A)
        assert [row["id"] for row in resp.json()] == [self.step_id]

    def test_cross_tenant_step_update_delete_denied(self):
        resp = _request(
            self.client,
            "put",
            f"{BASE}/steps/{self.step_id}",
            TENANT_B,
            {"step_type": "click"},
        )
        assert resp.status_code == 404, resp.content
        assert ScrapeStep.objects.get(id=self.step_id).step_type == "navigate"

        resp = _request(self.client, "delete", f"{BASE}/steps/{self.step_id}", TENANT_B)
        assert resp.status_code == 404, resp.content
        assert ScrapeStep.objects.filter(id=self.step_id).exists()

    def test_cross_tenant_workflow_read_denied(self):
        assert (
            _request(self.client, "get", f"{BASE}/workflows/{self.wf_id}", TENANT_B).status_code
            == 404
        )
        wf_b = ScrapeWorkflow.objects.create(name="wf-b", tenant_id=TENANT_B)
        assert wf_b.tenant_id == TENANT_B
        ids_b = _request(self.client, "get", f"{BASE}/workflows", TENANT_B).json()
        assert [row["id"] for row in ids_b] == [str(wf_b.id)]
        ids_a = _request(self.client, "get", f"{BASE}/workflows", TENANT_A).json()
        assert [row["id"] for row in ids_a] == [self.wf_id]
