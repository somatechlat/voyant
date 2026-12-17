"""Tests for apps.scraper.template_api.execute_template.

Verifies that template execution dispatches the real Temporal
``ScrapeWorkflow`` (``apps.scraper.workflow.ScrapeWorkflow.run``) under the
tenant law: the lookup is scoped to the caller's tenant (never a shared
``default`` fallback) and the created job rows carry that tenant.
"""

from __future__ import annotations

import uuid

import pytest
from ninja.errors import HttpError

pytestmark = pytest.mark.django_db

from apps.scraper.models import ScrapeJob, ScrapeTemplate  # noqa: E402
from apps.scraper.template_api import execute_template  # noqa: E402

TENANT = "tenant-template-api"


def _make_template() -> ScrapeTemplate:
    return ScrapeTemplate.objects.create(
        tenant_id=TENANT,
        name="Example Products",
        site_pattern="example.com",
        category="universal",
        status="active",
        workflow=[{"action": "navigate", "url": "https://example.com/{{path}}"}],
        selectors={"title": "h1"},
        options={},
    )


class TestExecuteTemplate:
    def test_unknown_template_raises_404(self):
        with pytest.raises(HttpError) as exc_info:
            execute_template(str(uuid.uuid4()), {}, TENANT)
        assert exc_info.value.status_code == 404

    def test_dispatches_real_scrape_workflow(self, monkeypatch):
        """The workflow callable must be the real ScrapeWorkflow.run."""
        captured: dict = {}

        def fake_start(workflow_run, args, workflow_id, task_queue):
            captured["workflow_run"] = workflow_run
            captured["args"] = args
            captured["workflow_id"] = workflow_id
            captured["task_queue"] = task_queue

        # Keep the test hermetic: skip SSRF DNS resolution.
        monkeypatch.setattr(
            "apps.scraper.security.validate_urls",
            lambda urls: list(urls),
        )
        monkeypatch.setattr("apps.scraper.template_api._start_workflow_sync", fake_start)

        template = _make_template()
        result = execute_template(str(template.id), {"path": "products/1"}, TENANT)

        from apps.scraper.workflow import ScrapeWorkflow

        assert captured["workflow_run"] is ScrapeWorkflow.run
        assert captured["args"]["urls"] == ["https://example.com/products/1"]
        assert captured["args"]["tenant_id"] == TENANT
        assert captured["args"]["job_id"] == result["job_id"]
        assert captured["workflow_id"] == f"scrape-{result['job_id']}"

        job = ScrapeJob.objects.get(job_id=result["job_id"])
        assert job.status == ScrapeJob.Status.RUNNING
        assert job.tenant_id == TENANT
        assert result["status"] == ScrapeJob.Status.RUNNING

        template.refresh_from_db()
        assert template.use_count == 1
