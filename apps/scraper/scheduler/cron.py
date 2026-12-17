"""Cron expressions for the PKG-W1 scheduler runner.

The verified corpus recorded "no cron parser exists to validate against"
(annex ``19`` §10 gap register · ``06e`` §5 parity) and pinned one at
implementation. This module is that parser, shipped with the runner
(PLAN-M5-02 — "the scheduler runner shall fire stored cron"): it is real
parsing and real fire-time arithmetic, never a shape-only validator.

Grammar — the standard five Vixie fields (no seconds, no macros):

    ┌───────── minute        0-59
    │ ┌─────── hour          0-23
    │ │ ┌───── day of month  1-31
    │ │ │ ┌─── month         1-12
    │ │ │ │ ┌─ day of week    0-7 (0 and 7 = Sunday)
    * * * * *

Each field is a comma list of parts: ``*``, a number, ``a-b`` range,
``*/n`` step, ``a-b/n`` stepped range or ``a/n`` (from ``a`` to the field
maximum, step ``n``). Parsing is case-insensitive: the month and day-of-week
fields accept three-letter English names (``jan``…``dec``, ``sun``…``sat``)
as well as numbers, including inside ranges and steps (``mon-fri``). Names
are SUPPORTED, not refused — anything outside the grammar is refused
fail-closed (``CronExpressionError``) rather than guessed.

Day semantics follow Vixie cron: when both day-of-month and day-of-week are
restricted (anything but ``*``), a day matches when EITHER matches; when only
one is restricted, that one decides.

Timezones: expressions are evaluated against wall-clock time in the
schedule's IANA zone (``zoneinfo``); every datetime accepted or returned here
is timezone-aware and results come back in UTC. Fire times are minute
precision — seconds and microseconds are truncated.

DST policy — ONE rule, honored identically by ``matches()`` and
``next_after()`` (never the two disagreeing): a slot is a wall-clock time of
the schedule's zone;

* a wall time SKIPPED by a DST jump does not exist — it never fires
  (``next_after`` continues the walk to the next valid slot; there is NO
  silent shift of the slot to a later hour);
* a wall time REPEATED by a DST fall-back fires ONCE, at its FIRST
  occurrence — the second occurrence of the repeated hour is not a slot.

Consequence, proven in tests across both 2026 America/New_York boundaries:
for every aware ``t``, ``matches(next_after(t))`` is true, and the set of
instants accepted by ``matches()`` is exactly the set of slots the walk
returns.
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

__all__ = [
    "CronExpression",
    "CronExpressionError",
    "InvalidTimezoneError",
    "parse_timezone",
]

#: Safety bound for the forward search — no sane schedule fires only beyond
#: five years out; a non-matching expression must fail loudly, not loop.
_SEARCH_HORIZON = timedelta(days=366 * 5)

_WEEKDAY_NAMES = {"sun": 0, "mon": 1, "tue": 2, "wed": 3, "thu": 4, "fri": 5, "sat": 6}
_MONTH_NAMES = {
    "jan": 1,
    "feb": 2,
    "mar": 3,
    "apr": 4,
    "may": 5,
    "jun": 6,
    "jul": 7,
    "aug": 8,
    "sep": 9,
    "oct": 10,
    "nov": 11,
    "dec": 12,
}


class CronExpressionError(ValueError):
    """A cron expression (or a fire-time search) that cannot be trusted."""


class InvalidTimezoneError(ValueError):
    """An unknown IANA timezone name — fail-closed, never a silent UTC fall."""


def parse_timezone(name: str) -> ZoneInfo:
    """Resolve an IANA timezone name fail-closed (``InvalidTimezoneError``)."""
    try:
        return ZoneInfo(name)
    except (ZoneInfoNotFoundError, ValueError, TypeError) as exc:
        raise InvalidTimezoneError(f"unknown timezone {name!r}") from exc


class CronExpression:
    """One parsed 5-field cron expression bound to one IANA timezone."""

    __slots__ = (
        "_dom",
        "_dom_star",
        "_dow",
        "_dow_star",
        "_hours",
        "_minutes",
        "_months",
        "_tz",
        "expression",
    )

    def __init__(self, expression: str, tz: ZoneInfo):
        fields = expression.split()
        if len(fields) != 5:
            raise CronExpressionError(
                f"cron expression must have exactly 5 fields, got {len(fields)}: {expression!r}"
            )
        self.expression = expression
        self._tz = tz
        minutes, _ = _parse_field(fields[0], 0, 59, "minute")
        hours, _ = _parse_field(fields[1], 0, 23, "hour")
        dom, dom_star = _parse_field(fields[2], 1, 31, "day-of-month")
        months, _ = _parse_field(fields[3], 1, 12, "month", names=_MONTH_NAMES)
        dow, dow_star = _parse_field(fields[4], 0, 7, "day-of-week", names=_WEEKDAY_NAMES)
        self._minutes = minutes
        self._hours = hours
        self._dom = dom
        self._months = months
        # 0 and 7 both mean Sunday; normalise to the 0-6 weekday domain.
        self._dow = {(d % 7) for d in dow}
        self._dom_star = dom_star
        self._dow_star = dow_star

    @classmethod
    def parse(cls, expression: str, timezone_name: str = "UTC") -> CronExpression:
        """Parse ``expression`` evaluated in ``timezone_name`` (fail-closed)."""
        return cls(expression, parse_timezone(timezone_name))

    # ── Fire-time arithmetic ────────────────────────────────────────────

    def matches(self, moment: datetime) -> bool:
        """True when ``moment`` (aware) is exactly a fire time of this expression.

        Agrees with :meth:`next_after` by construction — both resolve a slot
        through the same DST policy (see the module docstring): a DST-skipped
        wall time is never a match, and a DST-repeated wall time matches only
        at its FIRST occurrence.
        """
        moment = _aware(moment)
        local = moment.astimezone(self._tz)
        if not _is_zeroed(local):
            return False
        if not self._matches_local(local):
            return False
        return self._slot_instant(local) == moment

    def next_after(self, moment: datetime) -> datetime:
        """Return the first fire time strictly after ``moment``, as aware UTC.

        The search walks minute precision with field-skipping jumps (day, hour,
        minute), so a daily expression resolves in a handful of steps even across
        years. Every candidate wall time is resolved through
        :meth:`_slot_instant` — the SAME DST policy :meth:`matches` uses: a
        DST-skipped wall time is skipped by the walk (it never fires, and the
        slot is never silently shifted), and a DST-repeated wall time yields
        only its first occurrence. Raises :class:`CronExpressionError` when
        nothing fires within the five-year horizon (a broken expression must
        fail loudly — a scheduler that silently never fires is the storage-only
        gap all over again).
        """
        moment_utc = _aware(moment)
        local = moment_utc.astimezone(self._tz).replace(second=0, microsecond=0)
        local += timedelta(minutes=1)
        horizon = local + _SEARCH_HORIZON
        while local <= horizon:
            if local.month not in self._months:
                local = _first_of_next_month(local)
                continue
            if not self._day_matches(local):
                local = (local + timedelta(days=1)).replace(hour=0, minute=0)
                continue
            if local.hour not in self._hours:
                later = [h for h in sorted(self._hours) if h > local.hour]
                if later:
                    local = local.replace(hour=later[0], minute=0)
                else:
                    local = (local + timedelta(days=1)).replace(hour=0, minute=0)
                continue
            if local.minute not in self._minutes:
                later = [m for m in sorted(self._minutes) if m > local.minute]
                if later:
                    local = local.replace(minute=later[0])
                else:
                    local = (local + timedelta(hours=1)).replace(minute=0)
                continue
            slot = self._slot_instant(local)
            if slot is not None and slot > moment_utc:
                return slot
            # The wall time is either DST-skipped (never fires) or its first
            # occurrence is not strictly after ``moment`` (second occurrence of
            # a repeated hour — not a slot). Keep walking.
            local += timedelta(minutes=1)
        raise CronExpressionError(
            f"cron expression {self.expression!r} has no fire time within "
            f"{_SEARCH_HORIZON.days} days of {moment.isoformat()}"
        )

    # ── Internals ───────────────────────────────────────────────────────

    def _slot_instant(self, local: datetime) -> datetime | None:
        """Canonical UTC instant of a matching wall-clock time — or ``None``.

        The ONE DST policy shared by :meth:`matches` and :meth:`next_after`:

        * a wall time skipped by a DST jump does not exist — refused
          (``None``): it never fires, and the slot is never silently shifted;
        * a wall time repeated by a DST fall-back resolves to its FIRST
          occurrence (``fold=0``) — the second occurrence is not a slot.

        Gap detection is a round trip: a nonexistent wall time does not
        survive local → UTC → local (its instant lands on a different wall
        time), while every real wall time — including both halves of a
        repeated hour — round-trips exactly.
        """
        first = local.replace(fold=0, second=0, microsecond=0)
        instant = first.astimezone(UTC)
        back = instant.astimezone(self._tz)
        if (back.year, back.month, back.day, back.hour, back.minute) != (
            first.year,
            first.month,
            first.day,
            first.hour,
            first.minute,
        ):
            return None
        return instant

    def _matches_local(self, local: datetime) -> bool:
        if (
            local.month not in self._months
            or local.hour not in self._hours
            or local.minute not in self._minutes
        ):
            return False
        return self._day_matches(local)

    def _day_matches(self, local: datetime) -> bool:
        dom_ok = local.day in self._dom
        dow_ok = ((local.weekday() + 1) % 7) in self._dow
        if self._dom_star and self._dow_star:
            return True
        if self._dom_star:
            return dow_ok
        if self._dow_star:
            return dom_ok
        # Vixie rule: both restricted → either may match.
        return dom_ok or dow_ok


def _is_zeroed(local: datetime) -> bool:
    return local.second == 0 and local.microsecond == 0


def _aware(moment: datetime) -> datetime:
    if moment.tzinfo is None:
        raise CronExpressionError(
            "naive datetime refused — every moment must carry a timezone "
            "(fail-closed; nothing is assumed to be UTC)"
        )
    return moment.astimezone(UTC)


def _first_of_next_month(local: datetime) -> datetime:
    if local.month == 12:
        return local.replace(year=local.year + 1, month=1, day=1, hour=0, minute=0)
    return local.replace(month=local.month + 1, day=1, hour=0, minute=0)


def _parse_field(
    text: str,
    lo: int,
    hi: int,
    field_name: str,
    names: dict[str, int] | None = None,
) -> tuple[set[int], bool]:
    """Parse one field into (allowed values, is-wildcard). Raises on anything odd."""
    text = text.strip().lower()
    if text == "*":
        return set(range(lo, hi + 1)), True
    if not text:
        raise CronExpressionError(f"empty {field_name} field")
    values: set[int] = set()
    for raw_part in text.split(","):
        part = raw_part.strip()
        if not part:
            raise CronExpressionError(f"empty part in {field_name} field {text!r}")
        base, slash, step_text = part.partition("/")
        step = 1
        if slash:
            if not step_text.isdigit() or int(step_text) < 1:
                raise CronExpressionError(
                    f"invalid step {step_text!r} in {field_name} field {text!r}"
                )
            step = int(step_text)
        if base == "*":
            start, end = lo, hi
        elif "-" in base:
            start_text, end_text = base.split("-", 1)
            start = _parse_value(start_text, lo, hi, field_name, names)
            end = _parse_value(end_text, lo, hi, field_name, names)
            if start > end:
                raise CronExpressionError(f"inverted range {base!r} in {field_name} field {text!r}")
        else:
            start = _parse_value(base, lo, hi, field_name, names)
            end = hi if slash else start
        values.update(range(start, end + 1, step))
    return values, False


def _parse_value(
    text: str,
    lo: int,
    hi: int,
    field_name: str,
    names: dict[str, int] | None,
) -> int:
    text = text.strip()
    value: int | None = None
    if text.isdigit():
        value = int(text)
    elif names and text in names:
        value = names[text]
    if value is None or not lo <= value <= hi:
        raise CronExpressionError(f"invalid {field_name} value {text!r} (allowed: {lo}-{hi})")
    return value
