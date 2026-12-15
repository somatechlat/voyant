"""
Kafka event producer.

Reference: docs/CANONICAL_ROADMAP.md
"""

from __future__ import annotations

import json
import logging
import uuid
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from typing import Any

from apps.core.config import get_settings
from apps.core.lib.event_schema import validate_event

logger = logging.getLogger(__name__)


def _get_settings():
    # Lazy settings access to avoid import-time side effects (e.g., during Temporal
    # workflow sandbox validation).
    return get_settings()


@dataclass
class VoyantEvent:
    """Standard event structure for all Voyant messages."""

    event_type: str
    event_id: str
    timestamp: str
    tenant_id: str
    payload: dict[str, Any]

    def to_json(self) -> str:
        """Serialize the event to a JSON string."""
        return json.dumps(asdict(self))


class KafkaProducer:
    """
    A singleton wrapper around the confluent_kafka Producer.

    This class handles the lazy initialization of the Kafka producer, ensuring that
    the application can start even if Kafka is unavailable. It also provides a
    standardized `emit` method that includes schema validation.

    Security Note: The default configuration is suitable for local development.
    In a production environment, additional security parameters (e.g., for SASL
    authentication) should be added to the producer configuration dictionary.
    """

    TOPICS = {
        "jobs": "voyant.jobs",
        "quality": "voyant.quality.alerts",
        "lineage": "voyant.lineage",
        "audit": "voyant.audit",
    }

    def __init__(self):
        """Initialize the KafkaProducer wrapper."""
        self.bootstrap_servers = _get_settings().kafka_bootstrap_servers
        self._producer = None

    def _get_producer(self):
        """
        Lazy-load and initialize the underlying `confluent_kafka` Producer.

        This method will only attempt to create a producer on the first call to `emit`.
        If the `confluent-kafka` library is not installed, it will log a warning and
        subsequent `emit` calls will fail gracefully.
        """
        if self._producer is None:
            try:
                from confluent_kafka import Producer

                from apps.core.lib.transport import kafka_security_config

                config = {
                    "bootstrap.servers": self.bootstrap_servers,
                    "client.id": "voyant-api",
                    "acks": "all",  # Wait for all in-sync replicas to acknowledge.
                    "retries": 3,  # Retry failed produce requests.
                    # Transport security (mTLS against the internal CA).
                    **kafka_security_config(),
                }
                self._producer = Producer(config)
                logger.info(f"Kafka producer connected to {self.bootstrap_servers}")
            except ImportError:
                logger.warning(
                    "Cannot emit Kafka event: 'confluent-kafka' library is not installed."
                )
            except Exception as e:
                logger.error(f"Failed to initialize Kafka producer: {e}")
        return self._producer

    def _delivery_callback(self, err, msg):
        """Asynchronous callback for Kafka message delivery reports."""
        if err:
            logger.error(f"Kafka message delivery failed: {err}")
        else:
            logger.debug(f"Message delivered to {msg.topic()} [{msg.partition()}]")

    def emit(
        self, topic_key: str, event: VoyantEvent, skip_validation: bool = False
    ) -> bool:
        """
        Validate and emit an event to a specified Kafka topic.

        Args:
            topic_key: A key referencing a topic in `self.TOPICS` (e.g., "jobs").
            event: The VoyantEvent object to send.
            skip_validation: If True, schema validation will be skipped. For tests only.

        Returns:
            True if the event was successfully produced, False otherwise. If the
            Kafka producer is not available or not configured, this will return False.
        """
        if not skip_validation:
            validation = validate_event(event.event_type, event.payload)
            if not validation.valid:
                logger.error(
                    f"Schema validation failed for {event.event_type}: {validation.errors}"
                )
                return False

        producer = self._get_producer()
        if not producer:
            logger.warning(
                f"Event not sent: Kafka producer is not available. Event: {event.event_type}"
            )
            return False

        topic = self.TOPICS.get(topic_key, topic_key)

        try:
            producer.produce(
                topic=topic,
                key=event.tenant_id.encode("utf-8"),
                value=event.to_json().encode("utf-8"),
                callback=self._delivery_callback,
            )
            # poll() serves delivery reports from previous produce() calls.
            producer.poll(0)
            return True
        except Exception as e:
            logger.error(f"Failed to produce Kafka event to topic '{topic}': {e}")
            return False

    def flush(self, timeout: float = 10.0):
        """
        Wait for all messages in the producer queue to be delivered.

        Args:
            timeout: The maximum time to wait in seconds.
        """
        producer = self._get_producer()
        if producer:
            producer.flush(timeout)

    def close(self):
        """Flush messages and close the producer connection."""
        if self._producer:
            self._producer.flush()
            self._producer = None


# Singleton producer instance to be shared across the application.
_producer: KafkaProducer | None = None


def get_kafka_producer() -> KafkaProducer:
    """
    Get the singleton instance of the KafkaProducer.

    This factory function ensures that only one KafkaProducer is instantiated
    per application process, for performance.
    """
    global _producer
    if _producer is None:
        _producer = KafkaProducer()
    return _producer


# --- High-Level Event Emitter Functions ---


def emit_job_event(
    event_type: str,
    job_id: str,
    tenant_id: str,
    job_type: str,
    status: str,
    **extra,
) -> bool:
    """
    A convenience function to emit a job lifecycle event.

    Args:
        event_type: The specific event type (e.g., "job.started", "job.failed").
        job_id: The ID of the job.
        tenant_id: The tenant associated with the job.
        job_type: The type of job (e.g., "analyze").
        status: The status being reported.
        **extra: Additional key-value pairs to include in the event payload.

    Returns:
        True if the event was successfully produced, False otherwise.
    """
    event = VoyantEvent(
        event_type=event_type,
        event_id=str(uuid.uuid4()),
        timestamp=datetime.now(UTC).isoformat(),
        tenant_id=tenant_id,
        payload={
            "job_id": job_id,
            "job_type": job_type,
            "status": status,
            **extra,
        },
    )
    return get_kafka_producer().emit("jobs", event)


def emit_quality_alert(
    source_id: str,
    tenant_id: str,
    score: float,
    failed_checks: list,
) -> bool:
    """
    A convenience function to emit a data quality alert.

    Args:
        source_id: The ID of the data source being checked.
        tenant_id: The tenant associated with the source.
        score: A numeric score representing the quality.
        failed_checks: A list of checks that failed.

    Returns:
        True if the event was successfully produced, False otherwise.
    """
    event = VoyantEvent(
        event_type="quality.alert",
        event_id=str(uuid.uuid4()),
        timestamp=datetime.now(UTC).isoformat(),
        tenant_id=tenant_id,
        payload={
            "source_id": source_id,
            "score": score,
            "failed_checks": failed_checks,
            "severity": "critical" if score < 0.5 else "warning",
        },
    )
    return get_kafka_producer().emit("quality", event)


def emit_ontology_event(
    event_type: str,
    tenant_id: str,
    object_type: str,
    object_id: str = "",
    **extra,
) -> bool:
    """Emit an ontology lifecycle event."""
    event = VoyantEvent(
        event_type=event_type,
        event_id=str(uuid.uuid4()),
        timestamp=datetime.now(UTC).isoformat(),
        tenant_id=tenant_id,
        payload={
            "object_type": object_type,
            "object_id": object_id,
            **extra,
        },
    )
    return get_kafka_producer().emit("ontology", event)


def emit_ml_event(
    event_type: str,
    tenant_id: str,
    entity_type: str,
    entity_id: str = "",
    **extra,
) -> bool:
    """Emit an ML platform event (experiment, model, endpoint)."""
    event = VoyantEvent(
        event_type=event_type,
        event_id=str(uuid.uuid4()),
        timestamp=datetime.now(UTC).isoformat(),
        tenant_id=tenant_id,
        payload={
            "entity_type": entity_type,
            "entity_id": entity_id,
            **extra,
        },
    )
    return get_kafka_producer().emit("ml", event)


def emit_intent_event(
    event_type: str,
    tenant_id: str,
    intent: str,
    intent_type: str,
    confidence: float = 0.0,
    **extra,
) -> bool:
    """Emit an intent engine event (plan generated, executed)."""
    event = VoyantEvent(
        event_type=event_type,
        event_id=str(uuid.uuid4()),
        timestamp=datetime.now(UTC).isoformat(),
        tenant_id=tenant_id,
        payload={
            "intent": intent,
            "intent_type": intent_type,
            "confidence": confidence,
            **extra,
        },
    )
    return get_kafka_producer().emit("intent", event)


def emit_governance_event(
    event_type: str,
    tenant_id: str,
    policy_type: str,
    policy_id: str = "",
    decision: str = "",
    **extra,
) -> bool:
    """Emit a governance event (policy evaluated, RLS applied)."""
    event = VoyantEvent(
        event_type=event_type,
        event_id=str(uuid.uuid4()),
        timestamp=datetime.now(UTC).isoformat(),
        tenant_id=tenant_id,
        payload={
            "policy_type": policy_type,
            "policy_id": policy_id,
            "decision": decision,
            **extra,
        },
    )
    return get_kafka_producer().emit("governance", event)


def emit_scraper_event(
    event_type: str,
    tenant_id: str,
    template_id: str = "",
    template_name: str = "",
    **extra,
) -> bool:
    """Emit a scraper event (template executed, scrape completed)."""
    event = VoyantEvent(
        event_type=event_type,
        event_id=str(uuid.uuid4()),
        timestamp=datetime.now(UTC).isoformat(),
        tenant_id=tenant_id,
        payload={
            "template_id": template_id,
            "template_name": template_name,
            **extra,
        },
    )
    return get_kafka_producer().emit("scraper", event)
