"""VOY-ARCH-LAW-00 identity law — Temporal activity params (worker).

Activity params carry the STATED tenant of the workflow source (the API that
started it): a missing or blank tenant is REFUSED with a named reason
(Temporal ApplicationError, message intact) — a tenant is never invented. A
stated tenant proceeds VERBATIM into the activity's handles and namespaces.
"""

from __future__ import annotations

from types import SimpleNamespace

import pytest
from temporalio.exceptions import ApplicationError

from apps.worker.activities.sandbox_activities import SandboxActivities

TENANT_REFUSAL = "identity required: state the caller's tenant claim; tenant_id is never invented"


class TestSandboxActivityIdentity:
    """apps/worker/activities/sandbox_activities.py — run_python_sandbox."""

    @pytest.mark.asyncio
    async def test_missing_tenant_is_refused_with_named_reason(self):
        """Former silent ``"default"`` substitution is gone — this now FAILS."""
        with pytest.raises(ApplicationError, match=TENANT_REFUSAL) as excinfo:
            await SandboxActivities().run_python_sandbox({"script": "x = 1"})
        assert excinfo.value.non_retryable is True

    @pytest.mark.asyncio
    async def test_blank_tenant_is_refused_with_named_reason(self):
        with pytest.raises(ApplicationError, match=TENANT_REFUSAL):
            await SandboxActivities().run_python_sandbox({"script": "x = 1", "tenant_id": "  "})

    @pytest.mark.asyncio
    async def test_stated_tenant_proceeds_verbatim_into_the_sandbox(self, monkeypatch):
        captured: dict = {}

        class _RecordingSandbox:
            @classmethod
            async def execute_script(cls, **kwargs):
                captured.update(kwargs)
                return {"status": "completed"}

        monkeypatch.setattr("apps.core.lib.python_sandbox.PythonSandboxNode", _RecordingSandbox)
        result = await SandboxActivities().run_python_sandbox(
            {"script": "x = 1", "tenant_id": "tenant-stated-7", "dependencies": ["numpy"]}
        )
        assert captured["tenant_id"] == "tenant-stated-7"  # VERBATIM
        assert result == {"status": "completed"}


class TestSyncAirbyteIdentity:
    """apps/worker/activities/ingest_activities.py — sync_airbyte."""

    @pytest.mark.asyncio
    async def test_missing_tenant_is_refused_with_named_reason(self, activities, env):
        """Former silent ``"default"`` substitution is gone — this now FAILS."""
        with pytest.raises(ApplicationError, match=TENANT_REFUSAL) as excinfo:
            await env.run(activities.sync_airbyte, {"connection_id": "conn-1"})
        assert excinfo.value.non_retryable is True

    @pytest.mark.asyncio
    async def test_stated_tenant_proceeds_verbatim_into_workspace_and_namespace(
        self, activities, env, monkeypatch
    ):
        captured: dict = {}

        async def fake_create_dynamic_connection(**kwargs):
            captured.update(kwargs)
            return "conn-9"

        async def fake_trigger_sync(connection_id):
            return {"job_id": "airjob-1", "status": "triggered", "records_synced": 5}

        monkeypatch.setattr(
            "apps.ingestion.lib.airbyte_client.get_airbyte_client",
            lambda: SimpleNamespace(
                create_dynamic_connection=fake_create_dynamic_connection,
                trigger_sync=fake_trigger_sync,
            ),
        )
        monkeypatch.setattr(
            "apps.uptp_core.parser.URIParser",
            SimpleNamespace(parse_uri=lambda uri: {"connector_id": "src-1", "config": {}}),
        )
        result = await env.run(
            activities.sync_airbyte,
            {
                "generic_uri": "uptp://demo/source",
                "tenant_id": "tenant-stated-7",
                "job_id": "job-1",
            },
        )
        assert captured["workspace_id"] == "tenant-stated-7"  # VERBATIM
        assert captured["target_namespace"] == "tenant_tenant-stated-7_iceberg"
        assert result["airbyte_job_id"] == "airjob-1"
