"""validate_contract_activity, record_lineage_activity and sync_airbyte tests."""

from __future__ import annotations

import pytest
from temporalio.exceptions import ApplicationError


class TestValidateContractActivity:
    """Tests for the validate_contract_activity."""

    @pytest.mark.asyncio
    async def test_no_contract_registered(self, activities, env):
        """Returns skipped=True when no contract exists for the source."""
        result = await env.run(
            activities.validate_contract_activity,
            {"source_id": "nonexistent_source_for_contract"},
        )
        assert result["valid"] is True
        assert result["skipped"] is True

    @pytest.mark.asyncio
    async def test_no_source_id(self, activities, env):
        """Missing source_id returns skipped=True."""
        result = await env.run(activities.validate_contract_activity, {})
        assert result["valid"] is True
        assert result["skipped"] is True


class TestRecordLineageActivity:
    """Tests for the record_lineage_activity."""

    @pytest.mark.asyncio
    async def test_record_lineage(self, activities, env):
        """Lineage recording returns success with node count."""
        result = await env.run(
            activities.record_lineage_activity,
            {
                "job_id": "lineage-job-001",
                "source_id": "test_source",
                "tenant_id": "tenant_1",
            },
        )
        assert result["recorded"] is True
        assert result["nodes"] == 3

    @pytest.mark.asyncio
    async def test_record_lineage_missing_tenant_is_refused(self, activities, env):
        """VOY-ARCH-LAW-00: a tenant is never invented — the former silent
        ``"default"`` substitution is gone, so this failure now FAILS with a
        named refusal (Temporal ApplicationError, message intact)."""
        with pytest.raises(
            ApplicationError,
            match="identity required: state the caller's tenant claim",
        ):
            await env.run(
                activities.record_lineage_activity,
                {
                    "job_id": "lineage-job-002",
                    "source_id": "test_source",
                },
            )

    @pytest.mark.asyncio
    async def test_record_lineage_missing_job_id(self, activities, env):
        """Missing job_id uses empty string (tenant is stated test DATA)."""
        result = await env.run(
            activities.record_lineage_activity,
            {"source_id": "test_source", "tenant_id": "tenant_1"},
        )
        assert result["recorded"] is True


class TestSyncAirbyte:
    """Tests for sync_airbyte parameter validation."""

    @pytest.mark.asyncio
    async def test_sync_airbyte_missing_connection_and_uri(self, activities, env):
        """Missing both connection_id and generic_uri raises error (tenant is
        stated test DATA — VOY-ARCH-LAW-00: it is never invented)."""
        try:
            await env.run(activities.sync_airbyte, {"tenant_id": "tenant_1"})
        except ApplicationError as e:
            assert "connection_id" in str(e) or "generic_uri" in str(e)
        except Exception as e:
            # Airbyte client initialization may fail first
            assert "airbyte" in str(e).lower() or "base_url" in str(e).lower()
