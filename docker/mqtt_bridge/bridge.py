#!/usr/bin/env python3
"""
Voyant MQTT → HTTP sensor ingest bridge.

Subscribes to sensor telemetry topics on an MQTT broker and forwards each
message to the Voyant HTTP sensor ingest API. This service TRANSPORTS data
only — storage is owned by the ingest API.

Topic + payload contract (devices must publish exactly this):

    Topic:   voyant/sensors/<external_id>/telemetry
             (configurable via VOYANT_MQTT_TOPIC_REGEX)
    Payload: {"ts": 1764931200.5,          # epoch SECONDS or ISO-8601 string
              "values": {"soil_moisture": 41.2},   # metric -> number
              "quality": "ok"}             # optional string

Forwarding contract:

    POST {VOYANT_INGEST_BASE_URL}/v1/sensors/{external_id}/readings
    Authorization: Bearer <device token>
    Content-Type: application/json

Device tokens are resolved from a JSON mapping (external_id -> token) loaded
from ``VOYANT_DEVICE_TOKENS_FILE`` (or the inline ``VOYANT_DEVICE_TOKENS``),
with an optional ``VOYANT_DEFAULT_DEVICE_TOKEN`` fallback. Unknown devices are
REJECTED (fail closed) with a structured log entry — never forwarded without
credentials.

Delivery semantics: MQTT QoS 1 with a persistent session, and HTTP forwarding
retries with exponential backoff for transport errors / 429 / 5xx. Messages
that exhaust retries are logged as structured dead-letter events with the full
payload. Non-retryable 4xx responses are logged and dropped immediately.

Optionally, every accepted reading is also mirrored to a Kafka topic
(``VOYANT_BRIDGE_KAFKA_BOOTSTRAP_SERVERS``) as
``{"external_id": ..., "ts": ..., "values": {...}, "quality": ...}`` to feed
streaming aggregation. The HTTP ingest API remains the system of record.

Health: a heartbeat file (``VOYANT_BRIDGE_HEALTH_FILE``) is refreshed while the
bridge is connected and working; ``bridge.py --healthcheck`` exits 0 when the
heartbeat is fresh. Docker HEALTHCHECK uses it.

Environment reference: see docker/mqtt_bridge/README.md.
"""

from __future__ import annotations

import json
import logging
import os
import queue
import re
import signal
import sys
import threading
import time
from dataclasses import dataclass, field
from typing import Any
from urllib.parse import quote

logger = logging.getLogger("voyant.mqtt_bridge")

# Structured log fields are emitted as a JSON "details" attribute so operators
# can grep/filter without parsing free text.
def _log(level: int, event: str, **details: Any) -> None:
    logger.log(level, "%s %s", event, json.dumps(details, default=str))


# =============================================================================
# Payload validation (pure)
# =============================================================================


def validate_payload(raw: bytes) -> tuple[dict[str, Any] | None, str | None]:
    """
    Validate one MQTT message body against the documented reading contract.

    Returns:
        ``(payload, None)`` on success or ``(None, reason)`` on rejection.
    """
    try:
        decoded = json.loads(raw)
    except (ValueError, UnicodeDecodeError):
        return None, "invalid_json"
    if not isinstance(decoded, dict):
        return None, "payload_not_object"

    ts = decoded.get("ts")
    ts_ok = isinstance(ts, (int, float)) and not isinstance(ts, bool)
    if not ts_ok and isinstance(ts, str):
        ts_ok = bool(ts.strip())
    if not ts_ok:
        return None, "missing_or_invalid_ts"

    values = decoded.get("values")
    if not isinstance(values, dict) or not values:
        return None, "missing_or_empty_values"
    for name, value in values.items():
        if not isinstance(name, str):
            return None, "non_string_metric_name"
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            return None, "non_numeric_metric_value"

    quality = decoded.get("quality")
    if quality is not None and not isinstance(quality, str):
        return None, "invalid_quality"

    return decoded, None


def parse_topic(topic_regex: str, topic: str) -> tuple[str | None, str | None]:
    """
    Extract ``external_id`` from an MQTT topic.

    Args:
        topic_regex: Regex whose named group ``external_id`` captures the id.
        topic: The actual topic string.

    Returns:
        ``(external_id, None)`` or ``(None, reason)``.
    """
    match = re.match(topic_regex, topic)
    if not match:
        return None, "topic_not_matched"
    external_id = match.groupdict().get("external_id")
    if not external_id:
        return None, "topic_missing_external_id"
    return external_id, None


# =============================================================================
# Configuration
# =============================================================================


def _read_secret(env_file: str, env_inline: str) -> str:
    """Read a secret from a file path env var, falling back to an inline var."""
    path = os.environ.get(env_file, "").strip()
    if path:
        try:
            with open(path, encoding="utf-8") as handle:
                return handle.read().strip()
        except OSError as exc:
            raise SystemExit(f"Cannot read secret file {path!r}: {exc}")
    return os.environ.get(env_inline, "").strip()


@dataclass
class BridgeConfig:
    """Runtime configuration, loaded from environment variables."""

    mqtt_host: str = "voyant_mqtt"
    mqtt_port: int = 1883
    mqtt_username: str = "voyant-device"
    mqtt_password: str = ""
    mqtt_client_id: str = "voyant-mqtt-bridge"
    mqtt_topic_regex: str = r"^voyant/sensors/(?P<external_id>[^/]+)/telemetry$"
    mqtt_subscribe_topics: tuple[str, ...] = ("voyant/sensors/+/telemetry",)
    mqtt_qos: int = 1
    ingest_base_url: str = "http://voyant_api:8000"
    ingest_endpoint_template: str = "/v1/sensors/{external_id}/readings"
    ingest_timeout_seconds: float = 10.0
    ingest_max_attempts: int = 5
    ingest_backoff_base_seconds: float = 0.5
    ingest_backoff_max_seconds: float = 30.0
    device_tokens: dict[str, str] = field(default_factory=dict)
    default_device_token: str = ""
    max_payload_bytes: int = 65_536
    forward_queue_size: int = 1_000
    health_file: str = "/tmp/voyant_mqtt_bridge_health"
    health_max_age_seconds: float = 30.0
    kafka_bootstrap_servers: str = ""
    kafka_topic: str = "voyant.sensor.readings"
    # Kafka transport security. The deployed broker runs every listener as
    # SSL with REQUIRED client certificates (mTLS) — see
    # apps/core/lib/transport.py for the same fail-closed contract.
    kafka_security_protocol: str = "SSL"
    kafka_ssl_ca_cert: str = ""
    kafka_ssl_client_cert: str = ""
    kafka_ssl_client_key: str = ""

    @classmethod
    def from_env(cls) -> BridgeConfig:
        """Build configuration from the documented environment variables."""
        tokens_raw = (
            _read_secret("VOYANT_DEVICE_TOKENS_FILE", "VOYANT_DEVICE_TOKENS")
            or "{}"
        )
        try:
            tokens = json.loads(tokens_raw)
        except ValueError as exc:
            raise SystemExit(f"Device token mapping is not valid JSON: {exc}")
        if not isinstance(tokens, dict) or not all(
            isinstance(k, str) and isinstance(v, str) for k, v in tokens.items()
        ):
            raise SystemExit(
                "Device token mapping must be a JSON object of "
                "{external_id: token} strings."
            )

        topics = tuple(
            t.strip()
            for t in os.environ.get(
                "VOYANT_MQTT_SUBSCRIBE_TOPICS", "voyant/sensors/+/telemetry"
            ).split(",")
            if t.strip()
        )
        return cls(
            mqtt_host=os.environ.get("VOYANT_MQTT_HOST", "voyant_mqtt"),
            mqtt_port=int(os.environ.get("VOYANT_MQTT_PORT", "1883")),
            mqtt_username=os.environ.get("VOYANT_MQTT_USERNAME", "voyant-device"),
            mqtt_password=_read_secret(
                "VOYANT_MQTT_PASSWORD_FILE", "VOYANT_MQTT_PASSWORD"
            ),
            mqtt_client_id=os.environ.get(
                "VOYANT_MQTT_CLIENT_ID", "voyant-mqtt-bridge"
            ),
            mqtt_topic_regex=os.environ.get(
                "VOYANT_MQTT_TOPIC_REGEX", cls.mqtt_topic_regex
            ),
            mqtt_subscribe_topics=topics or ("voyant/sensors/+/telemetry",),
            mqtt_qos=int(os.environ.get("VOYANT_MQTT_QOS", "1")),
            ingest_base_url=os.environ.get(
                "VOYANT_INGEST_BASE_URL", "http://voyant_api:8000"
            ).rstrip("/"),
            ingest_endpoint_template=os.environ.get(
                "VOYANT_INGEST_ENDPOINT_TEMPLATE",
                "/v1/sensors/{external_id}/readings",
            ),
            ingest_timeout_seconds=float(
                os.environ.get("VOYANT_INGEST_TIMEOUT_SECONDS", "10")
            ),
            ingest_max_attempts=int(
                os.environ.get("VOYANT_INGEST_MAX_ATTEMPTS", "5")
            ),
            ingest_backoff_base_seconds=float(
                os.environ.get("VOYANT_INGEST_BACKOFF_BASE_SECONDS", "0.5")
            ),
            ingest_backoff_max_seconds=float(
                os.environ.get("VOYANT_INGEST_BACKOFF_MAX_SECONDS", "30")
            ),
            device_tokens=tokens,
            default_device_token=os.environ.get(
                "VOYANT_DEFAULT_DEVICE_TOKEN", ""
            ),
            max_payload_bytes=int(
                os.environ.get("VOYANT_BRIDGE_MAX_PAYLOAD_BYTES", "65536")
            ),
            forward_queue_size=int(
                os.environ.get("VOYANT_BRIDGE_QUEUE_SIZE", "1000")
            ),
            health_file=os.environ.get(
                "VOYANT_BRIDGE_HEALTH_FILE", "/tmp/voyant_mqtt_bridge_health"
            ),
            health_max_age_seconds=float(
                os.environ.get("VOYANT_BRIDGE_HEALTH_MAX_AGE_SECONDS", "30")
            ),
            kafka_bootstrap_servers=os.environ.get(
                "VOYANT_BRIDGE_KAFKA_BOOTSTRAP_SERVERS", ""
            ).strip(),
            kafka_topic=os.environ.get(
                "VOYANT_BRIDGE_KAFKA_TOPIC", "voyant.sensor.readings"
            ),
            kafka_security_protocol=os.environ.get(
                "VOYANT_BRIDGE_KAFKA_SECURITY_PROTOCOL", "SSL"
            ).strip()
            or "SSL",
            kafka_ssl_ca_cert=os.environ.get(
                "VOYANT_BRIDGE_KAFKA_SSL_CA_CERT", ""
            ).strip(),
            kafka_ssl_client_cert=os.environ.get(
                "VOYANT_BRIDGE_KAFKA_SSL_CLIENT_CERT", ""
            ).strip(),
            kafka_ssl_client_key=os.environ.get(
                "VOYANT_BRIDGE_KAFKA_SSL_CLIENT_KEY", ""
            ).strip(),
        )

    def resolve_token(self, external_id: str) -> str | None:
        """Resolve a device bearer token (None = unknown device, fail closed)."""
        return self.device_tokens.get(external_id) or (
            self.default_device_token or None
        )


# =============================================================================
# HTTP ingest forwarding
# =============================================================================


class IngestForwarder:
    """Forwards readings to the HTTP sensor ingest API with retries."""

    def __init__(self, config: BridgeConfig, client: Any | None = None) -> None:
        self.config = config
        self._client = client
        self.forwarded = 0
        self.failed = 0

    def _get_client(self) -> Any:
        if self._client is None:
            import httpx

            self._client = httpx.Client(
                timeout=self.config.ingest_timeout_seconds
            )
        return self._client

    def _build_request(self, external_id: str, payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
        url = (
            f"{self.config.ingest_base_url}"
            f"{self.config.ingest_endpoint_template.format(external_id=quote(external_id, safe=''))}"
        )
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.config.resolve_token(external_id)}",
        }
        return url, headers

    @staticmethod
    def _is_retryable(status_code: int) -> bool:
        return status_code in (408, 429) or status_code >= 500

    def forward(self, external_id: str, payload: dict[str, Any]) -> bool:
        """
        Forward one reading. Returns True on 2xx, False on permanent failure.

        Transport errors, 429 and 5xx are retried with exponential backoff up
        to ``ingest_max_attempts``; other 4xx responses fail immediately.
        """
        import httpx

        url, headers = self._build_request(external_id, payload)
        attempts = max(1, self.config.ingest_max_attempts)
        for attempt in range(1, attempts + 1):
            try:
                response = self._get_client().post(url, json=payload, headers=headers)
            except (httpx.TransportError, httpx.HTTPError) as exc:
                _log(
                    logging.WARNING,
                    "forward_retry",
                    external_id=external_id,
                    attempt=attempt,
                    error=str(exc),
                )
                if attempt < attempts:
                    self._backoff(attempt)
                continue

            if 200 <= response.status_code < 300:
                self.forwarded += 1
                return True

            if not self._is_retryable(response.status_code):
                self.failed += 1
                _log(
                    logging.ERROR,
                    "forward_rejected",
                    external_id=external_id,
                    status=response.status_code,
                    body=response.text[:500],
                )
                return False

            _log(
                logging.WARNING,
                "forward_retry",
                external_id=external_id,
                attempt=attempt,
                status=response.status_code,
            )
            if attempt < attempts:
                self._backoff(attempt)

        self.failed += 1
        _log(
            logging.ERROR,
            "dead_letter",
            external_id=external_id,
            attempts=attempts,
            payload=payload,
        )
        return False

    def _backoff(self, attempt: int) -> None:
        delay = min(
            self.config.ingest_backoff_base_seconds * (2 ** (attempt - 1)),
            self.config.ingest_backoff_max_seconds,
        )
        time.sleep(delay)

    def close(self) -> None:
        if self._client is not None:
            self._client.close()


# =============================================================================
# Optional Kafka mirror
# =============================================================================


class KafkaMirror:
    """Optional secondary sink: mirrors accepted readings to a Kafka topic."""

    def __init__(self, config: BridgeConfig) -> None:
        self.config = config
        self._producer: Any | None = None
        self.mirrored = 0

    def _kafka_security_config(self) -> dict[str, str]:
        """librdkafka security settings — fail-closed (mTLS against the CA).

        PLAINTEXT is an explicit opt-out; a configured certificate that is
        missing or unreadable raises instead of silently downgrading.
        """
        protocol = self.config.kafka_security_protocol.strip().upper()
        if protocol == "PLAINTEXT":
            return {"security.protocol": "PLAINTEXT"}
        if protocol != "SSL":
            raise RuntimeError(
                f"Unsupported VOYANT_BRIDGE_KAFKA_SECURITY_PROTOCOL {protocol!r}"
            )
        cfg: dict[str, str] = {"security.protocol": "SSL"}
        for key, path in (
            ("ssl.ca.location", self.config.kafka_ssl_ca_cert),
            ("ssl.certificate.location", self.config.kafka_ssl_client_cert),
            ("ssl.key.location", self.config.kafka_ssl_client_key),
        ):
            if not path or not os.path.isfile(path) or os.path.getsize(path) == 0:
                raise RuntimeError(
                    f"Kafka mTLS material missing or unreadable: {path!r}"
                )
            cfg[key] = path
        cfg["ssl.endpoint.identification.algorithm"] = "https"
        return cfg

    def _get_producer(self) -> Any | None:
        if self._producer is None and self.config.kafka_bootstrap_servers:
            try:
                from confluent_kafka import Producer
            except ImportError:
                _log(
                    logging.WARNING,
                    "kafka_mirror_unavailable",
                    reason="confluent-kafka not installed",
                )
                return None
            self._producer = Producer(
                {
                    "bootstrap.servers": self.config.kafka_bootstrap_servers,
                    "client.id": "voyant-mqtt-bridge",
                    "acks": "all",
                    **self._kafka_security_config(),
                }
            )
        return self._producer

    def mirror(self, external_id: str, payload: dict[str, Any]) -> None:
        producer = self._get_producer()
        if producer is None:
            return
        event = {"external_id": external_id, **payload}
        producer.produce(
            self.config.kafka_topic,
            key=external_id.encode("utf-8"),
            value=json.dumps(event, default=str).encode("utf-8"),
        )
        producer.poll(0)
        self.mirrored += 1

    def flush(self) -> None:
        if self._producer is not None:
            self._producer.flush(10.0)


# =============================================================================
# Bridge service
# =============================================================================


@dataclass
class ForwardJob:
    """One queued MQTT message awaiting HTTP forwarding."""

    topic: str
    raw: bytes


class MqttBridge:
    """
    MQTT subscriber → HTTP ingest forwarder.

    The paho network loop only validates and enqueues messages; a worker
    thread performs HTTP forwarding (with retries) so broker I/O is never
    blocked by ingest latency. The queue is bounded: when full, ``on_message``
    blocks (backpressure) and the broker keeps the persistent-session backlog.
    """

    def __init__(
        self,
        config: BridgeConfig,
        forwarder: IngestForwarder | None = None,
        mirror: KafkaMirror | None = None,
    ) -> None:
        self.config = config
        self.forwarder = forwarder or IngestForwarder(config)
        self.mirror = mirror or KafkaMirror(config)
        self._queue: queue.Queue[ForwardJob | None] = queue.Queue(
            maxsize=config.forward_queue_size
        )
        self._connected = threading.Event()
        self._shutdown = threading.Event()
        self._worker: threading.Thread | None = None
        self._client: Any | None = None
        self.rejected = 0

    # -- MQTT callbacks ------------------------------------------------------

    def _on_connect(self, client: Any, _userdata: Any, _flags: Any,
                    reason_code: Any, _properties: Any = None) -> None:
        # paho v2 hands over a ReasonCode (has .value); tolerate plain ints too.
        code = int(getattr(reason_code, "value", reason_code))
        if code != 0:
            _log(logging.ERROR, "mqtt_connect_failed", reason=str(reason_code))
            return
        self._connected.set()
        for topic in self.config.mqtt_subscribe_topics:
            client.subscribe(topic, qos=self.config.mqtt_qos)
        _log(
            logging.INFO,
            "mqtt_connected",
            host=self.config.mqtt_host,
            topics=list(self.config.mqtt_subscribe_topics),
        )

    def _on_message(self, _client: Any, _userdata: Any, message: Any) -> None:
        self._queue.put(ForwardJob(topic=message.topic, raw=bytes(message.payload)))

    # -- worker ---------------------------------------------------------------

    def _process(self, job: ForwardJob) -> None:
        if len(job.raw) > self.config.max_payload_bytes:
            self.rejected += 1
            _log(
                logging.ERROR,
                "message_rejected",
                topic=job.topic,
                reason="payload_too_large",
                size=len(job.raw),
            )
            return

        external_id, topic_error = parse_topic(
            self.config.mqtt_topic_regex, job.topic
        )
        if external_id is None:
            self.rejected += 1
            _log(
                logging.ERROR,
                "message_rejected",
                topic=job.topic,
                reason=topic_error,
            )
            return

        payload, payload_error = validate_payload(job.raw)
        if payload is None:
            self.rejected += 1
            _log(
                logging.ERROR,
                "message_rejected",
                topic=job.topic,
                external_id=external_id,
                reason=payload_error,
            )
            return

        if self.config.resolve_token(external_id) is None:
            self.rejected += 1
            _log(
                logging.ERROR,
                "message_rejected",
                topic=job.topic,
                external_id=external_id,
                reason="no_device_token_configured",
            )
            return

        self.mirror.mirror(external_id, payload)
        self.forwarder.forward(external_id, payload)

    def _worker_loop(self) -> None:
        while True:
            job = self._queue.get()
            if job is None:
                return
            try:
                self._process(job)
            except Exception as exc:  # keep the worker alive on unexpected errors
                _log(logging.ERROR, "worker_error", error=str(exc))
            finally:
                self._queue.task_done()

    # -- lifecycle ------------------------------------------------------------

    def start(self) -> None:
        """Connect to MQTT and start the forwarding worker. Blocks until stop."""
        from paho.mqtt import client as mqtt_client

        self._worker = threading.Thread(
            target=self._worker_loop, name="voyant-mqtt-forwarder", daemon=True
        )
        self._worker.start()

        self._client = mqtt_client.Client(
            mqtt_client.CallbackAPIVersion.VERSION2,
            client_id=self.config.mqtt_client_id,
            protocol=mqtt_client.MQTTv311,
            clean_session=False,
        )
        if self.config.mqtt_username:
            self._client.username_pw_set(
                self.config.mqtt_username, self.config.mqtt_password
            )
        self._client.on_connect = self._on_connect
        self._client.on_message = self._on_message

        try:
            self._client.connect(
                self.config.mqtt_host, self.config.mqtt_port, keepalive=60
            )
        except Exception as exc:
            raise SystemExit(
                f"Cannot connect to MQTT broker "
                f"{self.config.mqtt_host}:{self.config.mqtt_port}: {exc}"
            )

        self._client.loop_start()
        self._write_health()
        try:
            while not self._shutdown.wait(timeout=5.0):
                self._write_health()
        finally:
            self.stop()

    def stop(self) -> None:
        """Drain the queue, flush mirrors and disconnect cleanly."""
        self._shutdown.set()
        try:
            self._queue.put(None, timeout=5.0)
        except queue.Full:
            pass
        if self._worker is not None:
            self._worker.join(timeout=30.0)
        self.mirror.flush()
        if self._client is not None:
            self._client.loop_stop()
            self._client.disconnect()
        self.forwarder.close()
        _log(
            logging.INFO,
            "bridge_stopped",
            forwarded=self.forwarder.forwarded,
            failed=self.forwarder.failed,
            rejected=self.rejected,
            mirrored=self.mirror.mirrored,
        )

    def request_shutdown(self, signum: int, _frame: Any) -> None:
        _log(logging.INFO, "shutdown_signal", signal=signum)
        self._shutdown.set()

    # -- health ----------------------------------------------------------------

    def _write_health(self) -> None:
        state = {
            "connected": self._connected.is_set(),
            "ts": time.time(),
            "forwarded": self.forwarder.forwarded,
            "failed": self.forwarder.failed,
            "rejected": self.rejected,
            "mirrored": self.mirror.mirrored,
            "queue_depth": self._queue.qsize(),
        }
        try:
            tmp = f"{self.config.health_file}.tmp"
            with open(tmp, "w", encoding="utf-8") as handle:
                json.dump(state, handle)
            os.replace(tmp, self.config.health_file)
        except OSError as exc:
            _log(logging.WARNING, "health_write_failed", error=str(exc))


def healthcheck(config: BridgeConfig) -> int:
    """Exit code 0 when the heartbeat file is fresh and reports connected."""
    try:
        with open(config.health_file, encoding="utf-8") as handle:
            state = json.load(handle)
        age = time.time() - float(state.get("ts", 0))
    except (OSError, ValueError, TypeError):
        return 1
    if age > config.health_max_age_seconds:
        return 1
    return 0 if state.get("connected") else 1


def main(argv: list[str] | None = None) -> int:
    logging.basicConfig(
        # LOG_LEVEL may be any case ("info"/"INFO"); logging needs upper-case.
        level=os.environ.get("LOG_LEVEL", "INFO").upper(),
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
    )
    config = BridgeConfig.from_env()
    if argv and "--healthcheck" in argv:
        return healthcheck(config)

    bridge = MqttBridge(config)
    signal.signal(signal.SIGTERM, bridge.request_shutdown)
    signal.signal(signal.SIGINT, bridge.request_shutdown)
    _log(
        logging.INFO,
        "bridge_starting",
        mqtt=f"{config.mqtt_host}:{config.mqtt_port}",
        ingest=config.ingest_base_url,
        kafka_mirror=config.kafka_bootstrap_servers or "disabled",
    )
    bridge.start()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
