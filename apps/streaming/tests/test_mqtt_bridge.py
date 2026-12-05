"""
Tests for the MQTT -> HTTP ingest bridge (docker/mqtt_bridge/bridge.py).

The bridge is a standalone service; its module is loaded directly from the
docker/ tree. HTTP transport is exercised through a test-only stub client —
no network, no broker required. Sample devices/tokens are test-only values.
"""

from __future__ import annotations

import importlib.util
import json
import sys
import time
from pathlib import Path

_BRIDGE_PATH = (
    Path(__file__).resolve().parents[3] / "docker" / "mqtt_bridge" / "bridge.py"
)
_spec = importlib.util.spec_from_file_location("voyant_mqtt_bridge", _BRIDGE_PATH)
bridge = importlib.util.module_from_spec(_spec)
# Register before exec so @dataclass can resolve cls.__module__ during exec.
sys.modules["voyant_mqtt_bridge"] = bridge
_spec.loader.exec_module(bridge)


# =============================================================================
# validate_payload
# =============================================================================


class TestValidatePayload:
    def test_valid_envelope(self):
        raw = json.dumps(
            {"ts": 1764931200.5, "values": {"a": 1.0}, "quality": "ok"}
        ).encode()
        payload, reason = bridge.validate_payload(raw)
        assert reason is None
        assert payload["values"] == {"a": 1.0}

    def test_iso_ts_accepted(self):
        raw = json.dumps(
            {"ts": "2026-12-05T10:00:00Z", "values": {"a": 1}}).encode()
        payload, reason = bridge.validate_payload(raw)
        assert reason is None

    def test_invalid_json(self):
        payload, reason = bridge.validate_payload(b"{nope")
        assert payload is None
        assert reason == "invalid_json"

    def test_non_object(self):
        payload, reason = bridge.validate_payload(b"[1,2]")
        assert payload is None
        assert reason == "payload_not_object"

    def test_missing_ts(self):
        payload, reason = bridge.validate_payload(
            json.dumps({"values": {"a": 1}}).encode()
        )
        assert reason == "missing_or_invalid_ts"

    def test_bool_ts_rejected(self):
        payload, reason = bridge.validate_payload(
            json.dumps({"ts": True, "values": {"a": 1}}).encode()
        )
        assert reason == "missing_or_invalid_ts"

    def test_empty_values_rejected(self):
        payload, reason = bridge.validate_payload(
            json.dumps({"ts": 1.0, "values": {}}).encode()
        )
        assert reason == "missing_or_empty_values"

    def test_non_numeric_metric_rejected(self):
        payload, reason = bridge.validate_payload(
            json.dumps({"ts": 1.0, "values": {"a": "warm"}}).encode()
        )
        assert reason == "non_numeric_metric_value"

    def test_bool_metric_rejected(self):
        payload, reason = bridge.validate_payload(
            json.dumps({"ts": 1.0, "values": {"a": True}}).encode()
        )
        assert reason == "non_numeric_metric_value"

    def test_invalid_quality_rejected(self):
        payload, reason = bridge.validate_payload(
            json.dumps({"ts": 1.0, "values": {"a": 1}, "quality": 3}).encode()
        )
        assert reason == "invalid_quality"

    def test_quality_optional(self):
        payload, reason = bridge.validate_payload(
            json.dumps({"ts": 1.0, "values": {"a": 1}}).encode()
        )
        assert reason is None


# =============================================================================
# parse_topic
# =============================================================================


class TestParseTopic:
    def test_default_contract_topic(self):
        external_id, reason = bridge.parse_topic(
            bridge.BridgeConfig.mqtt_topic_regex,
            "voyant/sensors/greenhouse-01/telemetry",
        )
        assert reason is None
        assert external_id == "greenhouse-01"

    def test_unmatched_topic(self):
        external_id, reason = bridge.parse_topic(
            bridge.BridgeConfig.mqtt_topic_regex, "other/topic"
        )
        assert external_id is None
        assert reason == "topic_not_matched"

    def test_missing_capture_group(self):
        external_id, reason = bridge.parse_topic("^voyant/(?P<other>x)$", "voyant/x")
        assert external_id is None
        assert reason == "topic_missing_external_id"


# =============================================================================
# Token resolution (fail closed)
# =============================================================================


class TestTokenResolution:
    def test_mapping_hit(self):
        config = bridge.BridgeConfig(device_tokens={"g01": "tok-1"})
        assert config.resolve_token("g01") == "tok-1"

    def test_default_fallback(self):
        config = bridge.BridgeConfig(
            device_tokens={}, default_device_token="tok-default"
        )
        assert config.resolve_token("unknown") == "tok-default"

    def test_unknown_device_fails_closed(self):
        config = bridge.BridgeConfig(device_tokens={})
        assert config.resolve_token("unknown") is None


# =============================================================================
# IngestForwarder (test-only stub client)
# =============================================================================


class _StubResponse:
    def __init__(self, status_code, text=""):
        self.status_code = status_code
        self.text = text


class _StubClient:
    """Test-only double: returns queued responses, records requests."""

    def __init__(self, responses):
        self.responses = list(responses)
        self.requests = []

    def post(self, url, json=None, headers=None):
        self.requests.append((url, json, headers))
        return self.responses.pop(0)

    def close(self):
        pass


def _fast_config(**overrides):
    values = dict(
        ingest_base_url="http://ingest.test",
        ingest_max_attempts=3,
        ingest_backoff_base_seconds=0.0,
        ingest_backoff_max_seconds=0.0,
        device_tokens={"g01": "tok-1"},
    )
    values.update(overrides)
    return bridge.BridgeConfig(**values)


class TestIngestForwarder:
    def test_retryable_classification(self):
        assert bridge.IngestForwarder._is_retryable(500) is True
        assert bridge.IngestForwarder._is_retryable(429) is True
        assert bridge.IngestForwarder._is_retryable(408) is True
        assert bridge.IngestForwarder._is_retryable(400) is False
        assert bridge.IngestForwarder._is_retryable(401) is False

    def test_forward_success(self):
        client = _StubClient([_StubResponse(201)])
        forwarder = bridge.IngestForwarder(_fast_config(), client=client)
        payload = {"ts": 1.0, "values": {"a": 1.0}}
        assert forwarder.forward("g01", payload) is True
        url, body, headers = client.requests[0]
        assert url == "http://ingest.test/v1/sensors/g01/readings"
        assert body == payload
        assert headers["Authorization"] == "Bearer tok-1"
        assert forwarder.forwarded == 1

    def test_external_id_is_url_escaped(self):
        client = _StubClient([_StubResponse(200)])
        forwarder = bridge.IngestForwarder(_fast_config(), client=client)
        forwarder.forward("a b/c", {"ts": 1.0, "values": {"x": 1}})
        url, _, _ = client.requests[0]
        assert url == "http://ingest.test/v1/sensors/a%20b%2Fc/readings"

    def test_permanent_4xx_fails_without_retry(self):
        client = _StubClient([_StubResponse(401, "denied")])
        forwarder = bridge.IngestForwarder(_fast_config(), client=client)
        assert forwarder.forward("g01", {"ts": 1.0, "values": {"a": 1}}) is False
        assert len(client.requests) == 1
        assert forwarder.failed == 1

    def test_5xx_retries_then_dead_letters(self):
        client = _StubClient(
            [_StubResponse(503), _StubResponse(503), _StubResponse(503)]
        )
        forwarder = bridge.IngestForwarder(_fast_config(), client=client)
        assert forwarder.forward("g01", {"ts": 1.0, "values": {"a": 1}}) is False
        assert len(client.requests) == 3
        assert forwarder.failed == 1

    def test_5xx_then_success(self):
        client = _StubClient([_StubResponse(503), _StubResponse(200)])
        forwarder = bridge.IngestForwarder(_fast_config(), client=client)
        assert forwarder.forward("g01", {"ts": 1.0, "values": {"a": 1}}) is True
        assert len(client.requests) == 2


# =============================================================================
# healthcheck
# =============================================================================


class TestHealthcheck:
    def test_fresh_connected_state_passes(self, tmp_path):
        health_file = tmp_path / "health.json"
        health_file.write_text(
            json.dumps({"connected": True, "ts": time.time()})
        )
        config = _fast_config(
            health_file=str(health_file), health_max_age_seconds=30.0
        )
        assert bridge.healthcheck(config) == 0

    def test_stale_state_fails(self, tmp_path):
        health_file = tmp_path / "health.json"
        health_file.write_text(
            json.dumps({"connected": True, "ts": time.time() - 120})
        )
        config = _fast_config(
            health_file=str(health_file), health_max_age_seconds=30.0
        )
        assert bridge.healthcheck(config) == 1

    def test_missing_file_fails(self, tmp_path):
        config = _fast_config(health_file=str(tmp_path / "absent.json"))
        assert bridge.healthcheck(config) == 1
