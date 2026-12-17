"""Unit tests for the PKG-W1 cron parser (``apps.scraper.scheduler.cron``).

Supporting nodes for the scheduler-runner AC tests: the parser is the pinned
replacement for the annex 19 §10 "no cron parser exists" gap row (and 06e §5
parity) — it validates AND computes real fire times. No DB.
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest

from apps.scraper.scheduler.cron import (
    CronExpression,
    CronExpressionError,
    InvalidTimezoneError,
    parse_timezone,
)

UTC = UTC


def _utc(year: int, month: int, day: int, hour: int = 0, minute: int = 0) -> datetime:
    return datetime(year, month, day, hour, minute, tzinfo=UTC)


def test_parses_standard_five_field_expressions():
    expr = CronExpression.parse("*/15 9-17 * * mon-fri", "UTC")
    assert expr.matches(_utc(2026, 12, 14, 9, 30))  # Monday
    assert not expr.matches(_utc(2026, 12, 13, 9, 30))  # Sunday
    assert not expr.matches(_utc(2026, 12, 14, 9, 31))


def test_refuses_malformed_expressions_fail_closed():
    for bad in (
        "",
        "* * * *",
        "* * * * * *",
        "60 * * * *",
        "* 24 * * *",
        "a * * * *",
        "* * 0 * *",
        "* * * 13 *",
        "* * * * 8",
        "1-0 * * * *",
        "*/0 * * * *",
    ):
        with pytest.raises(CronExpressionError):
            CronExpression.parse(bad, "UTC")


def test_refuses_naive_datetimes_and_unknown_timezones():
    expr = CronExpression.parse("0 6 * * *", "UTC")
    with pytest.raises(CronExpressionError):
        expr.next_after(datetime(2026, 12, 16, 6, 0))
    with pytest.raises(InvalidTimezoneError):
        parse_timezone("America/Nowhere")


def test_next_after_is_strictly_after_and_minute_precision():
    expr = CronExpression.parse("0 6 * * *", "UTC")
    at = _utc(2026, 12, 16, 6, 0)
    assert expr.matches(at)
    assert expr.next_after(at) == _utc(2026, 12, 17, 6, 0)
    assert expr.next_after(at - timedelta(seconds=1)) == at
    assert expr.next_after(at + timedelta(seconds=30)) == _utc(2026, 12, 17, 6, 0)


def test_next_after_evaluates_wall_clock_in_the_schedule_timezone():
    expr = CronExpression.parse("0 6 * * *", "America/Guayaquil")
    # America/Guayaquil is UTC-5: local 06:00 fires at 11:00 UTC every day.
    fired = expr.next_after(_utc(2026, 12, 16, 0, 0))
    assert fired == _utc(2026, 12, 16, 11, 0)
    assert expr.matches(fired)


def test_day_of_month_and_day_of_week_or_semantics():
    # Vixie rule: both restricted → a day matches when EITHER matches.
    expr = CronExpression.parse("0 0 13 * fri", "UTC")
    assert expr.next_after(_utc(2026, 12, 10, 0, 0)) == _utc(2026, 12, 11, 0, 0)  # Friday
    assert expr.next_after(_utc(2026, 12, 11, 0, 0)) == _utc(2026, 12, 13, 0, 0)  # the 13th
    # Only dow restricted → dom is ignored.
    expr = CronExpression.parse("0 0 * * sun", "UTC")
    assert expr.next_after(_utc(2026, 12, 13, 0, 0)) == _utc(2026, 12, 20, 0, 0)


def test_next_after_skips_months_and_leap_days():
    expr = CronExpression.parse("0 0 29 2 *", "UTC")
    assert expr.next_after(_utc(2026, 3, 1)) == _utc(2028, 2, 29)
    expr = CronExpression.parse("0 0 1 1 *", "UTC")
    assert expr.next_after(_utc(2026, 12, 16, 12, 0)) == _utc(2027, 1, 1)


def test_never_firing_expression_fails_loudly():
    # Feb 30 cannot exist — a silent "never fires" is the storage-only gap again.
    expr = CronExpression.parse("0 0 30 2 *", "UTC")
    with pytest.raises(CronExpressionError):
        expr.next_after(_utc(2026, 12, 16))


# ---------------------------------------------------------------------------
# DST policy — ONE rule shared by matches() and next_after()
# ---------------------------------------------------------------------------


def test_dst_gap_slot_never_fires_and_is_never_shifted():
    """A wall time skipped by spring-forward does not exist: it never fires —
    and it is never silently shifted to a later hour. (America/New_York
    2026-03-08: local 02:00 does not exist; the naive wall walk used to emit
    07:00Z = 03:00 EDT — a shifted ghost that matches() rejected.)"""
    expr = CronExpression.parse("0 2 * * *", "America/New_York")
    shifted_ghost = _utc(2026, 3, 8, 7, 0)  # 03:00 EDT — NOT a 02:00 slot
    assert not expr.matches(shifted_ghost)
    # The skipped day simply has no slot; the walk continues to the next
    # valid wall time (2026-03-09 02:00 EDT = 06:00Z).
    assert expr.next_after(_utc(2026, 3, 8, 0, 0)) == _utc(2026, 3, 9, 6, 0)
    assert expr.matches(_utc(2026, 3, 9, 6, 0))


def test_dst_fall_back_repeated_slot_fires_once_first_occurrence():
    """A wall time repeated by fall-back fires ONCE, at its first occurrence;
    the second occurrence of the repeated hour is not a slot."""
    expr = CronExpression.parse("30 1 * * *", "America/New_York")
    first = _utc(2026, 11, 1, 5, 30)  # 01:30 EDT — first occurrence
    second = _utc(2026, 11, 1, 6, 30)  # 01:30 EST — the repeated hour
    assert expr.matches(first)
    assert not expr.matches(second)
    assert expr.next_after(_utc(2026, 11, 1, 0, 0)) == first
    assert expr.next_after(first) == _utc(2026, 11, 2, 6, 30)


def test_matches_and_next_after_agree_across_dst_boundaries():
    """Property — the two functions define the SAME slot set (the module
    docstring's agreement claim, proven): for every minute instant in the
    windows below, ``matches`` is true exactly for the instants the
    ``next_after`` walk returns. Covers both 2026 America/New_York
    transitions (spring-forward gap and fall-back repeat)."""
    windows = (
        (_utc(2026, 3, 8, 4, 0), _utc(2026, 3, 8, 10, 0)),  # spring-forward gap
        (_utc(2026, 11, 1, 4, 0), _utc(2026, 11, 1, 10, 0)),  # fall-back repeat
    )
    for expr_text in ("* * * * *", "0 2 * * *", "30 1 * * *", "*/30 * * * *"):
        for start, end in windows:
            expr = CronExpression.parse(expr_text, "America/New_York")
            slots: set[datetime] = set()
            cursor = start - timedelta(minutes=1)
            while True:
                cursor = expr.next_after(cursor)
                if cursor > end:
                    break
                slots.add(cursor)
            minutes = [
                start + timedelta(minutes=k)
                for k in range(int((end - start).total_seconds() // 60) + 1)
            ]
            for m in minutes:
                assert expr.matches(m) == (m in slots), (expr_text, m)
            for s in slots:
                assert expr.matches(s), (expr_text, s)


# ---------------------------------------------------------------------------
# Names — code and prose agree: month/weekday names are SUPPORTED
# ---------------------------------------------------------------------------


def test_month_and_weekday_names_are_supported():
    """The module docstring says names are supported (not refused): the
    three-letter English month and weekday names parse case-insensitively,
    including inside ranges (``mon-fri`` is exercised above)."""
    assert CronExpression.parse("0 0 1 jan *", "UTC").matches(_utc(2026, 1, 1))
    assert CronExpression.parse("0 0 * * SUN", "UTC").matches(_utc(2026, 12, 20))
    # Names belong to the month/day-of-week fields only; unknown names and
    # names in numeric fields are refused fail-closed.
    with pytest.raises(CronExpressionError):
        CronExpression.parse("0 0 * * xyz", "UTC")
    with pytest.raises(CronExpressionError):
        CronExpression.parse("jan * * * *", "UTC")
