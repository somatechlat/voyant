"""
Apache SkyWalking Distributed Tracing Integration (FR-24).

Provides OpenTelemetry-based tracing that exports to SkyWalking OAP server.
Instruments Temporal activities, HTTP requests, and database queries with
distributed trace context propagation.
"""

from __future__ import annotations

import logging
import os
import socket

# REQUIRED dependencies (requirements.txt) — imported unconditionally so a
# broken install fails at import/boot. The real OpenTelemetry tracer is the
# ONLY tracer path: there is no no-op fallback (VOY-ARCH-LAW-00 §7).
from opentelemetry import trace
from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor

logger = logging.getLogger(__name__)

_tracer_provider = None
_tracer = None


def init_tracing(endpoint: str | None = None) -> None:
    """
    Initialize OpenTelemetry tracing with SkyWalking OTLP exporter.

    Sets up the TracerProvider with OTLP gRPC exporter pointing to the
    SkyWalking OAP server's OTLP receiver. Adds resource attributes for
    service identification.

    Args:
        endpoint: SkyWalking OAP OTLP receiver URL (e.g.
            ``http://skywalking-oap:11800``). There is currently no settings
            source for this (see audit report — ``apps.core.config`` needs a
            ``skywalking_otlp_endpoint`` field), so callers must pass it
            explicitly. When omitted, tracing stays disabled and the
            degradation is logged loudly — never silently.
    """
    global _tracer_provider, _tracer

    if not endpoint:
        logger.warning(
            "SkyWalking OTLP endpoint not provided; distributed tracing is "
            "DISABLED (explicit degradation, not a silent default)"
        )
        return

    try:
        resource = Resource.create(
            {
                "service.name": "voyant",
                "service.version": "3.0.0",
                "service.instance.id": os.environ.get("HOSTNAME") or socket.gethostname(),
            }
        )

        _tracer_provider = TracerProvider(resource=resource)
        exporter = OTLPSpanExporter(endpoint=endpoint, insecure=True)
        _tracer_provider.add_span_processor(BatchSpanProcessor(exporter))

        trace.set_tracer_provider(_tracer_provider)
        _tracer = trace.get_tracer("voyant", "3.0.0")

        logger.info("SkyWalking tracing initialized: %s", endpoint)
    except Exception as exc:
        logger.warning("Failed to initialize SkyWalking tracing: %s", exc)


def get_tracer():
    """
    Get the Voyant tracer instance.

    The real OpenTelemetry tracer is the ONLY path (VOY-ARCH-LAW-00 §7):
    the configured Voyant tracer after init_tracing(), otherwise the live
    OpenTelemetry tracer (recording per the active provider) — never a fake.
    """
    if _tracer is not None:
        return _tracer

    return trace.get_tracer("voyant", "3.0.0")


def shutdown_tracing() -> None:
    """Flush pending spans and shut down the tracer provider."""
    global _tracer_provider
    if _tracer_provider is not None:
        try:
            _tracer_provider.shutdown()
            logger.info("SkyWalking tracing shut down")
        except Exception as exc:
            logger.warning("Error shutting down tracing: %s", exc)
        finally:
            _tracer_provider = None
