"""Fail-closed contract tests for the ingestion API response mapping.

The API must report only real Airbyte identifiers: when the client result
carries no id the request fails loudly (HTTP 500) — it must never fabricate
an empty ``airbyte_source_id``/``destination_id`` or a "connected" status.

Pure unit tests: the Airbyte client and all request collaborators are
monkeypatched. No database.
"""

from __future__ import annotations

import pytest
from ninja.errors import HttpError

from apps.ingestion import api as ingestion_api
from apps.ingestion.api import (
    ConnectSourceRequest,
    ProvisionDestinationRequest,
    connect_source,
    provision_destination,
)


class _SourceStub:
    def __init__(self, tenant_id: str = "t-1", name: str = "Sensor Feed"):
        self.tenant_id = tenant_id
        self.name = name
        self.status = "active"
        self.saved_with = []

    def save(self, update_fields=None):
        self.saved_with.append(update_fields)


class _FakeQuery:
    def __init__(self, source):
        self._source = source

    def filter(self, **kwargs):
        return self

    def first(self):
        return self._source


class _ClientStub:
    """Test double returning canned Airbyte client results."""

    def __init__(self, source_result=None, destination_result=None):
        self._source_result = source_result
        self._destination_result = destination_result

    def connect_source(self, **kwargs):
        return self._source_result

    def provision_destination(self, **kwargs):
        return self._destination_result


@pytest.fixture
def api_env(monkeypatch):
    """Wire request collaborators; return the registered source stub."""
    source = _SourceStub()

    class _FakeSourceModel:
        objects = _FakeQuery(source)

    monkeypatch.setattr(ingestion_api, "get_tenant_id", lambda request: "t-1")
    monkeypatch.setattr(ingestion_api, "apply_policy", lambda *args, **kwargs: None)
    monkeypatch.setattr(ingestion_api, "run_async", lambda fn, **kwargs: fn(**kwargs))
    monkeypatch.setattr(ingestion_api, "Source", _FakeSourceModel)
    return source


def _use_client(monkeypatch, client):
    monkeypatch.setattr(
        "apps.ingestion.lib.airbyte_client.get_airbyte_client",
        lambda config=None: client,
    )


def _connect_payload(**overrides) -> ConnectSourceRequest:
    fields = {
        "source_id": "s-1",
        "source_definition_id": "def-pg",
        "connection_config": {},
    }
    fields.update(overrides)
    return ConnectSourceRequest(**fields)


class TestConnectSourceFailsClosed:
    def test_reports_real_airbyte_source_id(self, api_env, monkeypatch):
        _use_client(monkeypatch, _ClientStub(source_result={"source_id": "air-src-1"}))

        response = connect_source(None, _connect_payload())

        assert response.airbyte_source_id == "air-src-1"
        assert response.status == "connected"
        assert api_env.status == "connected"

    def test_result_without_source_id_fails_the_request(self, api_env, monkeypatch):
        """No id must raise — never 'connected' with an empty airbyte_source_id."""
        _use_client(monkeypatch, _ClientStub(source_result={}))

        with pytest.raises(HttpError) as excinfo:
            connect_source(None, _connect_payload())

        assert excinfo.value.status_code == 500
        assert api_env.status == "error"

    def test_destination_without_id_fails_the_request(self, api_env, monkeypatch):
        _use_client(
            monkeypatch,
            _ClientStub(
                source_result={"source_id": "air-src-1"},
                destination_result={},
            ),
        )
        payload = _connect_payload(
            destination_definition_id="def-duckdb",
            destination_config={},
        )

        with pytest.raises(HttpError) as excinfo:
            connect_source(None, payload)

        assert excinfo.value.status_code == 500
        assert api_env.status == "error"


class TestProvisionDestinationFailsClosed:
    def test_reports_real_destination_fields(self, api_env, monkeypatch):
        _use_client(
            monkeypatch,
            _ClientStub(
                destination_result={
                    "destination_id": "air-dst-1",
                    "name": "Warehouse",
                    "workspace_id": "ws-1",
                    "destination_definition_id": "def-duckdb",
                    "status": "provisioned",
                }
            ),
        )
        payload = ProvisionDestinationRequest(
            workspace_id="ws-1",
            destination_definition_id="def-duckdb",
            name="Warehouse",
            connection_config={},
        )

        response = provision_destination(None, payload)

        assert response.destination_id == "air-dst-1"
        assert response.name == "Warehouse"
        assert response.status == "provisioned"

    def test_incomplete_result_fails_the_request(self, api_env, monkeypatch):
        """Missing keys must raise — never fall back to fabricated defaults."""
        _use_client(monkeypatch, _ClientStub(destination_result={"name": "Warehouse"}))
        payload = ProvisionDestinationRequest(
            workspace_id="ws-1",
            destination_definition_id="def-duckdb",
            name="Warehouse",
            connection_config={},
        )

        with pytest.raises(HttpError) as excinfo:
            provision_destination(None, payload)

        assert excinfo.value.status_code == 500
