"""Fail-closed contract tests for the Airbyte client.

Pins the no-fabrication rules for ``apps.ingestion.lib.airbyte_client``:

- ``check_health`` reports the real error in a typed :class:`AirbyteHealth`
  instead of silently returning ``False``;
- provisioning/trigger responses must carry real identifiers — never empty
  defaults or fabricated ``"provisioned"`` success;
- job status and connection listings are never defaulted: no invented
  ``"unknown"`` statuses and no fabricated ``0`` metrics.

Pure unit tests: HTTP is mocked at ``AirbyteClient._request``, plus one
full-stack test through ``httpx.MockTransport``. No database, no network.
"""

from __future__ import annotations

from unittest.mock import AsyncMock, patch

import httpx
import pytest

from apps.core.lib.circuit_breaker import CircuitBreakerOpenError, reset_all
from apps.core.lib.errors import ExternalServiceError
from apps.ingestion.lib.airbyte_client import AirbyteClient
from apps.ingestion.lib.airbyte_types import AirbyteClientConfig, AirbyteHealth


@pytest.fixture(autouse=True)
def _isolated_circuit_breaker():
    """Keep the process-global 'airbyte' circuit breaker clean between tests."""
    reset_all()
    yield
    reset_all()


@pytest.fixture
def client():
    """AirbyteClient with test configuration (never contacts a real server)."""
    return AirbyteClient(AirbyteClientConfig(base_url="http://test-airbyte:8001/api/v1"))


class TestCheckHealth:
    """check_health must report the real error, never a bare False."""

    async def test_healthy_result_when_health_endpoint_ok(self, client):
        with patch.object(client, "_request", new_callable=AsyncMock, return_value={}):
            health = await client.check_health()
        assert isinstance(health, AirbyteHealth)
        assert health.healthy is True
        assert health.error is None
        assert health.error_type is None
        assert health.to_dict()["healthy"] is True

    async def test_unhealthy_result_reports_the_real_error(self, client):
        failure = ExternalServiceError(
            code="VYNT-6001",
            message="Airbyte connection error",
            details={"error": "connection refused"},
        )
        with patch.object(
            client, "_request", new_callable=AsyncMock, side_effect=failure
        ):
            health = await client.check_health()
        assert health.healthy is False
        assert health.error == "Airbyte connection error"
        assert health.error_type == "ExternalServiceError"
        assert health.details == {"error": "connection refused"}
        assert health.to_dict()["error"] == "Airbyte connection error"

    async def test_unhealthy_result_reports_open_circuit(self, client):
        with patch.object(
            client,
            "_request",
            new_callable=AsyncMock,
            side_effect=CircuitBreakerOpenError("airbyte circuit is open"),
        ):
            health = await client.check_health()
        assert health.healthy is False
        assert health.error_type == "CircuitBreakerOpenError"
        assert health.error == "airbyte circuit is open"

    async def test_unexpected_exceptions_propagate(self, client):
        """Bugs are not degraded to 'unhealthy' — they must surface."""
        with patch.object(
            client, "_request", new_callable=AsyncMock, side_effect=RuntimeError("bug")
        ):
            with pytest.raises(RuntimeError, match="bug"):
                await client.check_health()

    async def test_full_stack_reports_connection_error(self):
        """End-to-end: a refused connection is reported with its real error."""

        def refuse(request):
            raise httpx.ConnectError("connection refused", request=request)

        client = AirbyteClient(
            AirbyteClientConfig(base_url="http://test-airbyte:8001/api/v1")
        )
        client._client = httpx.AsyncClient(
            base_url=client.config.base_url,
            transport=httpx.MockTransport(refuse),
        )
        try:
            health = await client.check_health()
        finally:
            await client.close()
        assert health.healthy is False
        assert health.error_type == "ExternalServiceError"
        assert "connection refused" in health.details.get("error", "")


class TestProvisioningResponses:
    """Provisioned resources must carry real ids — never empty defaults."""

    async def test_connect_source_requires_a_real_source_id(self, client):
        with patch.object(client, "_request", new_callable=AsyncMock, return_value={}):
            with pytest.raises(ExternalServiceError, match="no source id"):
                await client.connect_source(
                    workspace_id="ws-1",
                    source_definition_id="def-pg",
                    name="src",
                    connection_config={},
                )

    async def test_connect_source_reports_real_id(self, client):
        response = {"sourceId": "air-src-1", "name": "src"}
        with patch.object(
            client, "_request", new_callable=AsyncMock, return_value=response
        ):
            result = await client.connect_source(
                workspace_id="ws-1",
                source_definition_id="def-pg",
                name="src",
                connection_config={},
            )
        assert result["source_id"] == "air-src-1"
        assert result["status"] == "provisioned"

    async def test_provision_destination_requires_a_real_destination_id(self, client):
        with patch.object(client, "_request", new_callable=AsyncMock, return_value={}):
            with pytest.raises(ExternalServiceError, match="no destination id"):
                await client.provision_destination(
                    workspace_id="ws-1",
                    destination_definition_id="def-duckdb",
                    name="dest",
                    connection_config={},
                )

    async def test_create_dynamic_connection_requires_a_real_connection_id(self, client):
        with patch.object(client, "_request", new_callable=AsyncMock, return_value={}):
            with pytest.raises(ExternalServiceError, match="no connection id"):
                await client.create_dynamic_connection(
                    workspace_id="ws-1",
                    connector_id="def-src",
                    credentials={},
                    target_namespace="ns",
                )

    async def test_create_dynamic_connection_accepts_nested_response_shape(self, client):
        response = {"connection": {"connectionId": "air-con-9"}}
        with patch.object(
            client, "_request", new_callable=AsyncMock, return_value=response
        ):
            connection_id = await client.create_dynamic_connection(
                workspace_id="ws-1",
                connector_id="def-src",
                credentials={},
                target_namespace="ns",
            )
        assert connection_id == "air-con-9"

    async def test_trigger_sync_requires_a_real_job_id(self, client):
        with patch.object(client, "_request", new_callable=AsyncMock, return_value={}):
            with pytest.raises(ExternalServiceError, match="no job id"):
                await client.trigger_sync("air-con-1")

    async def test_trigger_sync_reports_real_job_id(self, client):
        with patch.object(
            client, "_request", new_callable=AsyncMock, return_value={"job": {"id": 42}}
        ):
            result = await client.trigger_sync("air-con-1")
        assert result["job_id"] == "42"
        assert result["status"] == "pending"


class TestJobStatus:
    """Job status is required; absent metrics are None, never fabricated 0."""

    async def test_status_is_required(self, client):
        with patch.object(
            client, "_request", new_callable=AsyncMock, return_value={"job": {}}
        ):
            with pytest.raises(ExternalServiceError, match="has no status"):
                await client.get_job_status("air-job-1")

    async def test_absent_metrics_are_none_not_fabricated_zero(self, client):
        with patch.object(
            client,
            "_request",
            new_callable=AsyncMock,
            return_value={"job": {"status": "RUNNING"}},
        ):
            status = await client.get_job_status("air-job-1")
        assert status["status"] == "running"
        assert status["attempts"] is None
        assert status["bytes_synced"] is None
        assert status["records_synced"] is None

    async def test_real_metrics_pass_through(self, client):
        job = {
            "job": {
                "status": "succeeded",
                "attempts": 1,
                "bytesSynced": 10,
                "recordsSynced": 2,
                "createdAt": "2026-12-01T00:00:00Z",
                "updatedAt": "2026-12-01T00:05:00Z",
            }
        }
        with patch.object(
            client, "_request", new_callable=AsyncMock, return_value=job
        ):
            status = await client.get_job_status("air-job-1")
        assert status["status"] == "succeeded"
        assert status["attempts"] == 1
        assert status["bytes_synced"] == 10
        assert status["records_synced"] == 2

    async def test_wait_for_completion_returns_terminal_status(self, client):
        with patch.object(
            client,
            "get_job_status",
            new_callable=AsyncMock,
            return_value={"job_id": "air-job-1", "status": "succeeded"},
        ):
            result = await client.wait_for_completion(
                "air-job-1", poll_interval=0.01, timeout=1.0
            )
        assert result["status"] == "succeeded"


class TestListConnections:
    """A response without a connections list is a failure, not an empty list."""

    async def test_missing_connections_key_raises(self, client):
        with patch.object(client, "_request", new_callable=AsyncMock, return_value={}):
            with pytest.raises(ExternalServiceError, match="connections"):
                await client.list_connections()

    async def test_real_connections_pass_through(self, client):
        response = {"connections": [{"id": "air-con-1"}]}
        with patch.object(
            client, "_request", new_callable=AsyncMock, return_value=response
        ):
            assert await client.list_connections() == [{"id": "air-con-1"}]


class TestCircuitBreakerStatus:
    def test_reports_real_breaker_metrics_without_unknown_fallback(self, client):
        status = client.get_circuit_breaker_status()
        assert status["name"] == "airbyte"
        assert status["state"] == "closed"
