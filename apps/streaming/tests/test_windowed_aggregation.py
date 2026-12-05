"""
Tests for the tumbling-window aggregation engine.

All data used here is clearly test-only sample data exercising the documented
message contract; no vendor-specific payloads are assumed.
"""

from __future__ import annotations

import pytest

from apps.streaming.windowed_aggregation import (
    TumblingWindowAggregator,
    WindowResult,
    aggregate_payloads,
    parse_reading,
    parse_timestamp,
)

# =============================================================================
# parse_timestamp
# =============================================================================


class TestParseTimestamp:
    def test_epoch_seconds(self):
        assert parse_timestamp(1764931200.5) == 1764931200.5

    def test_epoch_int(self):
        assert parse_timestamp(1764931200) == 1764931200.0

    def test_iso_with_z(self):
        # 2026-12-05T10:00:00Z
        assert parse_timestamp("2026-12-05T10:00:00Z") == pytest.approx(
            1796464800.0
        )

    def test_iso_naive_is_utc(self):
        assert parse_timestamp("2026-12-05T10:00:00") == pytest.approx(
            1796464800.0
        )

    def test_rejects_bool(self):
        assert parse_timestamp(True) is None

    def test_rejects_garbage(self):
        assert parse_timestamp("not-a-time") is None
        assert parse_timestamp(None) is None
        assert parse_timestamp(float("nan")) is None


# =============================================================================
# parse_reading
# =============================================================================


class TestParseReading:
    def test_envelope_layout(self):
        reading, reason = parse_reading(
            {
                "external_id": "g01",
                "ts": 100.0,
                "values": {"a": 1.5, "b": 2},
                "quality": "ok",
            },
            group_by=["external_id"],
        )
        assert reason is None
        assert reading is not None
        assert reading.ts == 100.0
        assert reading.labels == {"external_id": "g01"}
        assert reading.metrics == {"a": 1.5, "b": 2.0}

    def test_flat_layout(self):
        reading, reason = parse_reading(
            {"external_id": "g01", "ts": 100, "a": 3.5},
            group_by=["external_id"],
        )
        assert reason is None
        assert reading.metrics == {"a": 3.5}

    def test_missing_ts_rejected(self):
        reading, reason = parse_reading({"values": {"a": 1}}, group_by=[])
        assert reading is None
        assert reason == "missing_or_invalid_ts"

    def test_non_object_rejected(self):
        reading, reason = parse_reading([1, 2], group_by=[])
        assert reading is None
        assert reason == "payload_not_object"

    def test_no_numeric_metrics_rejected(self):
        reading, reason = parse_reading(
            {"ts": 1.0, "values": {"a": "warm"}}, group_by=[]
        )
        assert reading is None
        assert reason == "no_numeric_metrics"

    def test_group_field_from_values(self):
        reading, _ = parse_reading(
            {"ts": 1.0, "values": {"a": 1, "zone": "north"}},
            group_by=["zone"],
        )
        assert reading.labels == {"zone": "north"}

    def test_missing_group_field_is_none(self):
        reading, _ = parse_reading({"ts": 1.0, "values": {"a": 1}}, group_by=["zone"])
        assert reading.labels == {"zone": None}


# =============================================================================
# TumblingWindowAggregator
# =============================================================================


class TestTumblingWindowAggregator:
    def test_rejects_invalid_config(self):
        with pytest.raises(ValueError):
            TumblingWindowAggregator(0, "avg")
        with pytest.raises(ValueError):
            TumblingWindowAggregator(10, "median")

    def test_window_alignment(self):
        agg = TumblingWindowAggregator(60, "count", group_by=["g"])
        agg.add_sample(125.0, {"g": "x"}, "a", 1.0)
        (window,) = agg.close()
        assert window.window_start == 120.0
        assert window.window_end == 180.0

    def test_avg_math(self):
        agg = TumblingWindowAggregator(60, "avg", field_name="a", group_by=["g"])
        for value in (1.0, 2.0, 3.0):
            agg.add_sample(10.0, {"g": "x"}, "a", value)
        (window,) = agg.close()
        assert window.value == 2.0
        assert window.samples == 3

    def test_sum_min_max_count(self):
        for aggregation, expected in (
            ("sum", 6.0),
            ("min", 1.0),
            ("max", 3.0),
            ("count", 3.0),
        ):
            agg = TumblingWindowAggregator(
                60, aggregation, field_name="a", group_by=[]
            )
            for value in (1.0, 2.0, 3.0):
                agg.add_sample(10.0, {}, "a", value)
            (window,) = agg.close()
            assert window.value == expected, aggregation

    def test_groups_are_separate_series(self):
        agg = TumblingWindowAggregator(60, "max", field_name="a", group_by=["g"])
        agg.add_sample(10.0, {"g": "x"}, "a", 5.0)
        agg.add_sample(10.0, {"g": "y"}, "a", 9.0)
        windows = agg.close()
        by_group = {tuple(sorted(w.group.items())): w.value for w in windows}
        assert by_group == {(("g", "x"),): 5.0, (("g", "y"),): 9.0}

    def test_all_metric_mode(self):
        agg = TumblingWindowAggregator(60, "avg", field_name=None, group_by=["g"])
        reading, _ = parse_reading(
            {"ts": 10.0, "g": "x", "values": {"a": 2.0, "b": 4.0}},
            group_by=["g"],
        )
        assert agg.add_reading(reading) == 2
        windows = agg.close()
        by_metric = {w.metric: w.value for w in windows}
        assert by_metric == {"a": 2.0, "b": 4.0}

    def test_field_name_only_selects_that_field(self):
        agg = TumblingWindowAggregator(60, "sum", field_name="b", group_by=[])
        reading, _ = parse_reading(
            {"ts": 10.0, "values": {"a": 2.0, "b": 4.0}}, group_by=[]
        )
        assert agg.add_reading(reading) == 1
        (window,) = agg.close()
        assert window.metric == "b"
        assert window.value == 4.0

    def test_watermark_closes_only_due_windows(self):
        agg = TumblingWindowAggregator(60, "count", field_name="a", group_by=[])
        agg.add_sample(10.0, {}, "a", 1.0)   # window [0, 60)
        agg.add_sample(130.0, {}, "a", 1.0)  # window [120, 180)
        closed = agg.close(watermark_ts=60.0)
        assert [(w.window_start, w.window_end) for w in closed] == [(0.0, 60.0)]
        assert agg.open_windows == 1
        closed = agg.close(watermark_ts=None)
        assert [(w.window_start, w.window_end) for w in closed] == [
            (120.0, 180.0)
        ]

    def test_late_samples_dropped_and_counted(self):
        agg = TumblingWindowAggregator(60, "count", field_name="a", group_by=[])
        agg.add_sample(10.0, {}, "a", 1.0)
        agg.close(watermark_ts=60.0)  # closes [0, 60)
        assert agg.add_sample(30.0, {}, "a", 1.0) is False
        assert agg.late_dropped == 1

    def test_allowed_lateness_keeps_window_open(self):
        agg = TumblingWindowAggregator(60, "count", field_name="a", group_by=[])
        agg.add_sample(10.0, {}, "a", 1.0)
        assert agg.close(watermark_ts=60.0, allowed_lateness=30.0) == []
        assert agg.open_windows == 1
        assert agg.close(watermark_ts=90.0, allowed_lateness=30.0) != []

    def test_results_sorted_deterministically(self):
        agg = TumblingWindowAggregator(60, "sum", field_name="a", group_by=["g"])
        agg.add_sample(130.0, {"g": "b"}, "a", 1.0)
        agg.add_sample(10.0, {"g": "b"}, "a", 1.0)
        agg.add_sample(10.0, {"g": "a"}, "a", 1.0)
        windows = agg.close()
        keys = [(w.window_start, w.group["g"]) for w in windows]
        assert keys == sorted(keys)

    def test_to_event_schema(self):
        agg = TumblingWindowAggregator(60, "avg", field_name="a", group_by=["g"])
        agg.add_sample(10.0, {"g": "x"}, "a", 4.0)
        (window,) = agg.close()
        event = window.to_event("job-1")
        assert event["schema"] == "voyant.windowed_aggregation.v1"
        assert event["job_id"] == "job-1"
        assert event["group"] == {"g": "x"}
        assert event["metric"] == "a"
        assert event["aggregation"] == "avg"
        assert event["value"] == 4.0
        assert event["samples"] == 1
        assert event["window_start"] == 0.0
        assert event["window_end"] == 60.0


class TestAggregatePayloads:
    def test_batch_stats(self):
        payloads = [
            {"external_id": "g", "ts": 10.0, "values": {"a": 1.0}},
            {"external_id": "g", "ts": 70.0, "values": {"a": 3.0}},
            {"no_ts": True},  # test-only invalid sample
        ]
        windows, stats = aggregate_payloads(
            payloads, 60, "avg", field_name="a", group_by=["external_id"]
        )
        assert stats["consumed"] == 3
        assert stats["skipped"] == 1
        assert stats["samples"] == 2
        assert [(w.window_start, w.value) for w in windows] == [
            (0.0, 1.0),
            (60.0, 3.0),
        ]

    def test_empty_input(self):
        windows, stats = aggregate_payloads([], 60, "count")
        assert windows == []
        assert stats["consumed"] == 0


class TestWindowResult:
    def test_is_frozen_dataclass(self):
        result = WindowResult(0.0, 60.0, {}, "a", "count", 1.0, 1)
        with pytest.raises(Exception):
            result.value = 2.0  # type: ignore[misc]
