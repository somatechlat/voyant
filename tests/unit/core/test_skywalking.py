"""
Unit tests for apps.core.lib.skywalking — the REAL OpenTelemetry tracer is the
only tracer path (VOY-ARCH-LAW-00 §7: the _NoOpTracer/_NoOpSpan fallback pair is
deleted; a broken opentelemetry install fails at import/boot) — plus the
shutdown_tracing lifecycle.
"""

from __future__ import annotations

import ast
from pathlib import Path

from opentelemetry import trace as otel_trace

import apps.core.lib.skywalking as sw_module
from apps.core.lib.skywalking import get_tracer, init_tracing, shutdown_tracing

_MODULE_SOURCE = Path(sw_module.__file__)


class TestNoFallbackTracer:
    def test_noop_fallback_classes_are_deleted(self):
        """There is no second tracer path — the fallback classes do not exist."""
        assert not hasattr(sw_module, "_NoOpTracer")
        assert not hasattr(sw_module, "_NoOpSpan")

    def test_module_never_guards_opentelemetry_behind_import_error(self):
        tree = ast.parse(_MODULE_SOURCE.read_text(encoding="utf-8"))
        guarded = [
            handler.lineno
            for node in ast.walk(tree)
            if isinstance(node, ast.Try)
            for handler in node.handlers
            if isinstance(handler.type, ast.Name) and handler.type.id == "ImportError"
        ]
        assert guarded == []

    def test_opentelemetry_is_bound_at_module_level(self):
        """A broken install fails at import of this module — not at first use."""
        for name in (
            "trace",
            "Resource",
            "TracerProvider",
            "BatchSpanProcessor",
            "OTLPSpanExporter",
        ):
            assert name in vars(sw_module)

    def test_get_tracer_returns_real_otel_tracer_before_init(self):
        original = sw_module._tracer
        try:
            sw_module._tracer = None
            tracer = get_tracer()
            assert type(tracer).__module__.startswith("opentelemetry")
            span = tracer.start_span("test-span")
            assert type(span).__module__.startswith("opentelemetry")
            span.end()
        finally:
            sw_module._tracer = original

    def test_get_tracer_returns_initialized_tracer(self):
        original = sw_module._tracer
        real = otel_trace.get_tracer("test-tracer")
        try:
            sw_module._tracer = real
            assert get_tracer() is real
        finally:
            sw_module._tracer = original

    def test_init_tracing_without_endpoint_is_honest_disabled_state(self):
        """No endpoint = tracing disabled, loud and explicit — never a fake tracer."""
        original_provider, original_tracer = sw_module._tracer_provider, sw_module._tracer
        try:
            sw_module._tracer_provider = None
            sw_module._tracer = None
            init_tracing(None)
            assert sw_module._tracer is None
            # get_tracer stays on the real OpenTelemetry path regardless.
            tracer = get_tracer()
            assert type(tracer).__module__.startswith("opentelemetry")
        finally:
            sw_module._tracer_provider = original_provider
            sw_module._tracer = original_tracer


class TestShutdownTracing:
    def test_shutdown_when_not_initialized(self):
        """Shutdown should be safe when _tracer_provider is None."""
        original = sw_module._tracer_provider
        try:
            sw_module._tracer_provider = None
            # Should not raise
            shutdown_tracing()
            assert sw_module._tracer_provider is None
        finally:
            sw_module._tracer_provider = original

    def test_shutdown_clears_provider(self):
        """After shutdown, _tracer_provider should be None."""
        original_provider = sw_module._tracer_provider
        original_tracer = sw_module._tracer
        try:
            # Set a mock provider that has a shutdown method
            class FakeProvider:
                def __init__(self):
                    self.shutdown_called = False

                def shutdown(self):
                    self.shutdown_called = True

            fake = FakeProvider()
            sw_module._tracer_provider = fake
            shutdown_tracing()
            assert fake.shutdown_called is True
            assert sw_module._tracer_provider is None
        finally:
            sw_module._tracer_provider = original_provider
            sw_module._tracer = original_tracer

    def test_shutdown_handles_exception(self):
        """Shutdown should not raise even if provider.shutdown() fails."""
        original_provider = sw_module._tracer_provider
        try:

            class BadProvider:
                def shutdown(self):
                    raise RuntimeError("shutdown failed")

            sw_module._tracer_provider = BadProvider()
            # Should not raise
            shutdown_tracing()
            assert sw_module._tracer_provider is None
        finally:
            sw_module._tracer_provider = original_provider
