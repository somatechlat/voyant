"""VOY-ARCH-LAW-00 identity law — Temporal workflow params (scraper + benchmark).

A workflow runs for the STATED tenant of the source that started it: a missing
or blank tenant is REFUSED with a named reason (Temporal ApplicationError,
message intact) — a tenant is never invented. A stated tenant proceeds
VERBATIM into the activity parameters.
"""

from __future__ import annotations

from datetime import UTC, datetime
from types import SimpleNamespace

import pytest
import temporalio.workflow
from temporalio.exceptions import ApplicationError

from apps.scraper.workflow import ScrapeWorkflow
from apps.worker.workflows.benchmark_workflow import BenchmarkBrandWorkflow

TENANT_REFUSAL = "identity required: state the caller's tenant claim; tenant_id is never invented"


class _ActivityRecorder:
    """Stands in for the workflow-side activity API and records every payload."""

    def __init__(self) -> None:
        self.calls: list[tuple[str, dict]] = []

    async def execute_activity(self, name, payload, **kwargs):
        self.calls.append((name, payload))
        return {}


@pytest.fixture()
def activity_recorder(monkeypatch):
    recorder = _ActivityRecorder()
    monkeypatch.setattr(temporalio.workflow, "execute_activity", recorder.execute_activity)
    monkeypatch.setattr(temporalio.workflow, "logger", SimpleNamespace(info=lambda *a, **k: None))
    monkeypatch.setattr(temporalio.workflow, "now", lambda: datetime.now(UTC))
    return recorder


class TestScrapeWorkflowIdentity:
    """apps/scraper/workflow.py — the workflow param carries the stated tenant."""

    @pytest.mark.asyncio
    async def test_missing_tenant_is_refused_with_named_reason(self):
        """Former silent ``"default"`` substitution is gone — this now FAILS."""
        with pytest.raises(ApplicationError, match=TENANT_REFUSAL) as excinfo:
            await ScrapeWorkflow().run(
                {"job_id": "j-1", "run_id": "r-1", "urls": ["https://a.example"]}
            )
        assert excinfo.value.non_retryable is True

    @pytest.mark.asyncio
    async def test_blank_tenant_is_refused_with_named_reason(self):
        with pytest.raises(ApplicationError, match=TENANT_REFUSAL):
            await ScrapeWorkflow().run(
                {
                    "job_id": "j-1",
                    "run_id": "r-1",
                    "urls": ["https://a.example"],
                    "tenant_id": "   ",
                }
            )

    @pytest.mark.asyncio
    async def test_stated_tenant_proceeds_verbatim_into_store_payload(self, activity_recorder):
        result = await ScrapeWorkflow().run(
            {
                "job_id": "j-7",
                "run_id": "r-7",
                "urls": ["https://a.example/page"],
                "tenant_id": "tenant-stated-7",
            }
        )
        store_payloads = [p for name, p in activity_recorder.calls if name == "store_artifact"]
        assert store_payloads, "the per-URL artifact write must run"
        assert store_payloads[0]["tenant_id"] == "tenant-stated-7"  # VERBATIM
        assert result["job_id"] == "j-7"


class TestBenchmarkWorkflowIdentity:
    """apps/worker/workflows/benchmark_workflow.py — same law at the workflow param."""

    @pytest.mark.asyncio
    async def test_missing_tenant_is_refused_with_named_reason(self):
        """Former silent ``"default"`` substitution is gone — this now FAILS."""
        with pytest.raises(ApplicationError, match=TENANT_REFUSAL) as excinfo:
            await BenchmarkBrandWorkflow().run(
                {"brand_source_id": "src-1", "competitor_source_ids": [], "ingest": {}}
            )
        assert excinfo.value.non_retryable is True

    @pytest.mark.asyncio
    async def test_blank_tenant_is_refused_with_named_reason(self):
        with pytest.raises(ApplicationError, match=TENANT_REFUSAL):
            await BenchmarkBrandWorkflow().run(
                {
                    "brand_source_id": "src-1",
                    "competitor_source_ids": [],
                    "ingest": {},
                    "tenant_id": "",
                }
            )

    @pytest.mark.asyncio
    async def test_stated_tenant_proceeds_verbatim_into_activity_params(self, activity_recorder):
        result = await BenchmarkBrandWorkflow().run(
            {
                "brand_source_id": "src-1",
                "competitor_source_ids": ["src-2"],
                "metric": "revenue",
                "ingest": {},
                "tenant_id": "tenant-stated-7",
            }
        )
        tenant_payloads = [p for _, p in activity_recorder.calls if "tenant_id" in p]
        assert tenant_payloads, "the sample/generator activity params must run"
        assert all(p["tenant_id"] == "tenant-stated-7" for p in tenant_payloads)  # VERBATIM
        assert result["status"] == "completed"
