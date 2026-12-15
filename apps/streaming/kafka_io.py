"""
Kafka I/O helpers for streaming jobs.

Wraps the ``confluent-kafka`` client (the Kafka library declared in
``requirements.txt``) with the same lazy-import pattern used by
``apps.core.lib.events`` so the application can start when the library is not
installed and report a clear error when streaming I/O is actually attempted.

All helpers raise :class:`StreamingIOError` with actionable messages; nothing
here silently swallows failures.
"""

from __future__ import annotations

import json
import logging
import time
import uuid
from collections.abc import Callable, Iterable
from typing import Any

from apps.core.config import get_settings
from apps.core.lib.transport import kafka_security_config

logger = logging.getLogger(__name__)


class StreamingIOError(Exception):
    """Raised when Kafka streaming I/O fails or is not configured."""


def resolve_bootstrap_servers(explicit: str | None = None) -> str:
    """
    Resolve Kafka bootstrap servers from the argument or application settings.

    Raises:
        StreamingIOError: If no bootstrap servers are configured.
    """
    servers = (explicit or "").strip() or (get_settings().kafka_bootstrap_servers or "").strip()
    if not servers:
        raise StreamingIOError(
            "Kafka bootstrap servers are not configured "
            "(set KAFKA_BOOTSTRAP_SERVERS or pass bootstrap_servers)."
        )
    return servers


def create_consumer(
    topic: str,
    bootstrap_servers: str | None = None,
    group_id: str | None = None,
    auto_offset_reset: str = "earliest",
    enable_auto_commit: bool = False,
) -> Any:
    """
    Create a confluent-kafka Consumer subscribed to ``topic``.

    Args:
        topic: Topic to subscribe to.
        bootstrap_servers: Broker list (falls back to settings).
        group_id: Consumer group; an ephemeral UUID group is used when omitted.
        auto_offset_reset: "earliest" or "latest".
        enable_auto_commit: Commit offsets only when a stable group_id is used.

    Returns:
        A subscribed ``confluent_kafka.Consumer``.
    """
    try:
        from confluent_kafka import Consumer
    except ImportError as exc:
        raise StreamingIOError(
            "confluent-kafka is not installed; streaming I/O is unavailable."
        ) from exc

    servers = resolve_bootstrap_servers(bootstrap_servers)
    resolved_group = group_id or f"voyant-streaming-{uuid.uuid4()}"
    consumer = Consumer(
        {
            "bootstrap.servers": servers,
            "group.id": resolved_group,
            "auto.offset.reset": auto_offset_reset,
            "enable.auto.commit": enable_auto_commit,
            "client.id": f"voyant-{resolved_group}",
            # Transport security (mTLS against the internal CA; fail-closed).
            **kafka_security_config(),
        }
    )
    consumer.subscribe([topic])
    logger.info(
        "Kafka consumer subscribed: topic=%s group=%s offset_reset=%s",
        topic,
        resolved_group,
        auto_offset_reset,
    )
    return consumer


def create_producer(
    bootstrap_servers: str | None = None,
    client_id: str = "voyant-streaming",
) -> Any:
    """Create a confluent-kafka Producer with all-acks delivery semantics."""
    try:
        from confluent_kafka import Producer
    except ImportError as exc:
        raise StreamingIOError(
            "confluent-kafka is not installed; streaming I/O is unavailable."
        ) from exc

    return Producer(
        {
            "bootstrap.servers": resolve_bootstrap_servers(bootstrap_servers),
            "client.id": client_id,
            "acks": "all",
            "retries": 3,
            "enable.idempotence": True,
            # Transport security (mTLS against the internal CA; fail-closed).
            **kafka_security_config(),
        }
    )


def consume_messages(
    consumer: Any,
    max_messages: int,
    idle_timeout_seconds: float,
    deadline_seconds: float | None = None,
) -> list[bytes]:
    """
    Consume up to ``max_messages`` raw payloads, stopping when the topic stays
    idle for ``idle_timeout_seconds`` or when the optional hard deadline hits.

    Args:
        consumer: A subscribed confluent-kafka Consumer.
        max_messages: Upper bound on messages collected (>= 1).
        idle_timeout_seconds: Stop after this long with no new message. The
            first poll always waits at least this long, so an empty topic
            yields an empty result rather than an error.
        deadline_seconds: Optional hard cap on total wall-clock time.

    Returns:
        Raw message payloads in consumption order.

    Raises:
        StreamingIOError: On consumer errors.
    """
    from confluent_kafka import KafkaException

    if max_messages < 1:
        raise StreamingIOError("max_messages must be >= 1")

    payloads: list[bytes] = []
    started = time.monotonic()
    last_message_at = started
    try:
        while len(payloads) < max_messages:
            now = time.monotonic()
            if deadline_seconds is not None and now - started >= deadline_seconds:
                break
            if payloads and now - last_message_at >= idle_timeout_seconds:
                break
            msg = consumer.poll(timeout=1.0)
            if msg is None:
                if time.monotonic() - last_message_at >= idle_timeout_seconds:
                    break
                continue
            if msg.error():
                raise StreamingIOError(f"Kafka consume error: {msg.error()}")
            payloads.append(msg.value())
            last_message_at = time.monotonic()
    except KafkaException as exc:
        raise StreamingIOError(f"Kafka consume failed: {exc}") from exc
    return payloads


def produce_events(
    producer: Any,
    topic: str,
    events: Iterable[dict[str, Any]],
    key_fn: Callable[[dict[str, Any]], str] | None = None,
) -> int:
    """
    Produce JSON events to ``topic`` and flush, verifying delivery.

    Args:
        producer: A confluent-kafka Producer.
        topic: Destination topic.
        events: JSON-serializable event mappings.
        key_fn: Optional partition-key extractor per event.

    Returns:
        Number of events acknowledged by the broker.

    Raises:
        StreamingIOError: If any delivery fails after retries.
    """
    from confluent_kafka import KafkaException

    delivered = 0
    delivery_errors: list[str] = []

    def _on_delivery(err: Any, _msg: Any) -> None:
        nonlocal delivered
        if err is not None:
            delivery_errors.append(str(err))
        else:
            delivered += 1

    try:
        for event in events:
            payload = json.dumps(event, default=str).encode("utf-8")
            key = key_fn(event) if key_fn else None
            producer.produce(
                topic,
                key=key.encode("utf-8") if key else None,
                value=payload,
                on_delivery=_on_delivery,
            )
            # Serve the delivery queue to keep memory bounded on large runs.
            producer.poll(0)
        producer.flush(30.0)
    except KafkaException as exc:
        raise StreamingIOError(f"Kafka produce failed: {exc}") from exc

    if delivery_errors:
        raise StreamingIOError(
            f"{len(delivery_errors)} event(s) failed delivery to '{topic}': "
            f"{delivery_errors[0]}"
        )
    logger.info("Produced %d event(s) to Kafka topic '%s'", delivered, topic)
    return delivered
