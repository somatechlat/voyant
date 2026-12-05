"""
Tests for the streaming endpoints (apps/streaming/api.py).

Kafka and database transports are replaced with clearly-marked test doubles;
the window math and CDC event construction are the REAL engines. Requests are
sent through the endpoint functions with a minimal test-only request stub.
"""

from __future__ import annotations

import json
from types import SimpleNamespace

import pytest
from ninja.errors import HttpError

from apps.streaming.api import (
    CDCStreamRequest,
    WindowedAggregationRequest,
    create_cdc_processing,
    create_windowed_aggregation,
)
from apps.streaming.cdc import ChangeEvent
from apps.streaming.kafka_io import StreamingIOError


@pytest.fixture()
def request_stub():
    return SimpleNamespace(headers={"X-Tenant-ID": "test-tenant"})


# =============================================================================
# Windowed aggregation
# =============================================================================


class _FakeConsumer:
    def close(self):
        pass


class _FakeProducer:
    pass


class _FakeDbConn:
    """Test-only double standing in for the source database connection."""

    def rollback(self):
        pass

    def close(self):
        pass


class TestWindowedAggregationEndpoint:
    def _payload(self, **overrides):
        values = {
            "source_topic": "readings",
            "sink_topic": "aggregates",
            "window_size_seconds": 60,
            "aggregation_type": "avg",
            "field_name": "a",
            "group_by": ["external_id"],
        }
        values.update(overrides)
        return WindowedAggregationRequest(**values)

    def test_rejects_invalid_aggregation(self, request_stub):
        with pytest.raises(HttpError) as exc:
            create_windowed_aggregation(
                request_stub, self._payload(aggregation_type="median")
            )
        assert exc.value.status_code == 400

    def test_rejects_invalid_window_size(self, request_stub):
        with pytest.raises(HttpError) as exc:
            create_windowed_aggregation(
                request_stub, self._payload(window_size_seconds=0)
            )
        assert exc.value.status_code == 400

    def test_source_unavailable_is_503(self, request_stub, monkeypatch):
        from apps.streaming import kafka_io

        def _boom(**_kwargs):
            raise StreamingIOError("no brokers")

        monkeypatch.setattr(kafka_io, "create_consumer", _boom)
        with pytest.raises(HttpError) as exc:
            create_windowed_aggregation(request_stub, self._payload())
        assert exc.value.status_code == 503

    def test_returns_computed_windows(self, request_stub, monkeypatch):
        from apps.streaming import kafka_io

        raw = [
            json.dumps(
                {"external_id": "g1", "ts": 10.0, "values": {"a": 2.0}}
            ).encode(),
            json.dumps(
                {"external_id": "g1", "ts": 20.0, "values": {"a": 4.0}}
            ).encode(),
            json.dumps({"external_id": "g1", "ts": 70.0, "values": {"a": 6.0}}).encode(),
            b"{not json",  # test-only invalid sample
        ]
        produced_events = []

        monkeypatch.setattr(
            kafka_io, "create_consumer", lambda **_kw: _FakeConsumer()
        )
        monkeypatch.setattr(
            kafka_io, "create_producer", lambda **_kw: _FakeProducer()
        )
        monkeypatch.setattr(
            kafka_io,
            "consume_messages",
            lambda *_a, **_kw: raw,
        )
        monkeypatch.setattr(
            kafka_io,
            "produce_events",
            lambda _producer, _topic, events: produced_events.extend(events)
            or len(events),
        )

        response = create_windowed_aggregation(request_stub, self._payload())

        assert response.status == "completed"
        assert response.job_id
        assert response.messages_consumed == 4
        assert response.messages_skipped == 1
        assert response.windows_produced == 2
        assert [(w.window_start, w.value) for w in response.windows] == [
            (0.0, 3.0),   # avg(2, 4) in [0, 60)
            (60.0, 6.0),  # avg(6) in [60, 120)
        ]
        assert all(w.metric == "a" for w in response.windows)
        # Window events produced to the sink carry the same run id.
        assert produced_events[0]["job_id"] == response.job_id
        assert produced_events[0]["schema"] == "voyant.windowed_aggregation.v1"

    def test_empty_topic_returns_zero_windows(self, request_stub, monkeypatch):
        from apps.streaming import kafka_io

        monkeypatch.setattr(
            kafka_io, "create_consumer", lambda **_kw: _FakeConsumer()
        )
        monkeypatch.setattr(
            kafka_io, "create_producer", lambda **_kw: _FakeProducer()
        )
        monkeypatch.setattr(kafka_io, "consume_messages", lambda *_a, **_kw: [])
        monkeypatch.setattr(
            kafka_io, "produce_events", lambda *_a, **_kw: 0
        )
        response = create_windowed_aggregation(request_stub, self._payload())
        assert response.status == "completed"
        assert response.messages_consumed == 0
        assert response.windows == []


# =============================================================================
# CDC
# =============================================================================


class TestCDCEndpoint:
    def _payload(self, **overrides):
        values = {
            "source_connection_string": "postgresql://u:p@host:5432/db",
            "tables": ["readings"],
            "sink_topic": "cdc",
            "mode": "snapshot",
        }
        values.update(overrides)
        return CDCStreamRequest(**values)

    def test_rejects_unknown_mode(self, request_stub):
        with pytest.raises(HttpError) as exc:
            create_cdc_processing(request_stub, self._payload(mode="wal"))
        assert exc.value.status_code == 400

    def test_rejects_empty_tables(self, request_stub):
        with pytest.raises(HttpError) as exc:
            create_cdc_processing(request_stub, self._payload(tables=[]))
        assert exc.value.status_code == 400

    def test_streaming_requires_cursor_column(self, request_stub):
        with pytest.raises(HttpError) as exc:
            create_cdc_processing(
                request_stub, self._payload(mode="streaming", cursor_column=None)
            )
        assert exc.value.status_code == 400

    def test_non_postgres_source_is_502(self, request_stub):
        with pytest.raises(HttpError) as exc:
            create_cdc_processing(
                request_stub,
                self._payload(source_connection_string="mysql://u:p@h/db"),
            )
        assert exc.value.status_code == 502

    def test_snapshot_emits_real_change_events(self, request_stub, monkeypatch):
        from apps.streaming import cdc, kafka_io

        events = [
            ChangeEvent(
                op="r",
                schema_name="public",
                table="readings",
                ts=1.0,
                cursor=None,
                after={"id": 1},
            ),
            ChangeEvent(
                op="r",
                schema_name="public",
                table="readings",
                ts=1.0,
                cursor=None,
                after={"id": 2},
            ),
        ]
        produced_events = []

        monkeypatch.setattr(
            cdc, "connect_source", lambda *_a, **_kw: _FakeDbConn()
        )
        monkeypatch.setattr(
            cdc, "validate_tables", lambda *_a, **_kw: {"readings": None}
        )
        monkeypatch.setattr(
            cdc, "snapshot_table", lambda *_a, **_kw: iter(events)
        )
        monkeypatch.setattr(
            kafka_io, "create_producer", lambda **_kw: _FakeProducer()
        )
        monkeypatch.setattr(
            kafka_io,
            "produce_events",
            lambda _producer, _topic, evts: produced_events.extend(evts)
            or len(evts),
        )

        response = create_cdc_processing(request_stub, self._payload())

        assert response.status == "completed"
        assert response.job_id
        assert response.rows_captured == 2
        assert response.events_produced == 2
        assert response.table_counts == {"readings": 2}
        assert produced_events[0]["schema"] == "voyant.cdc.v1"
        assert produced_events[0]["op"] == "r"

    def test_streaming_session_reports_cursor_state(self, request_stub, monkeypatch):
        from apps.streaming import cdc, kafka_io

        produced_events = []

        monkeypatch.setattr(
            cdc, "connect_source", lambda *_a, **_kw: _FakeDbConn()
        )
        monkeypatch.setattr(
            cdc, "validate_tables", lambda *_a, **_kw: {"readings": None}
        )

        def _fake_poll(_conn, _schema, table, _cursor_col, last_cursor, batch_size=1000):
            if last_cursor is None:
                return (
                    [
                        ChangeEvent(
                            op="c",
                            schema_name="public",
                            table=table,
                            ts=1.0,
                            cursor=7,
                            after={"id": 7},
                        )
                    ],
                    7,
                )
            return [], last_cursor

        monkeypatch.setattr(cdc, "poll_table_changes", _fake_poll)
        monkeypatch.setattr(
            kafka_io, "create_producer", lambda **_kw: _FakeProducer()
        )
        monkeypatch.setattr(
            kafka_io,
            "produce_events",
            lambda _producer, _topic, evts: produced_events.extend(evts)
            or len(evts),
        )

        response = create_cdc_processing(
            request_stub,
            self._payload(
                mode="streaming",
                cursor_column="id",
                duration_seconds=1,
                poll_interval_seconds=1,
            ),
        )

        assert response.status == "completed"
        assert response.rows_captured == 1
        assert response.cursor_state == {"public.readings": 7}
        assert produced_events[0]["op"] == "c"
