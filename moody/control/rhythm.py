# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""When Moody next does a small piece of work for a person who is away.

The visits should read as those of a colleague with a life of their own: one in
the evening, the next in the morning, then a day with nothing. So there is no
schedule and no interval. `next_visit` draws one time from the caller's
random generator each time it is asked (when the person leaves, and after each
delivery), and keeps nothing between calls: what it knows of the past is the
delivery times and the count of unanswered pieces it is handed.

A time is found in five steps.

1. The wait. The first visit of an absence comes a few hours after the person
   left, or waits for another day. A visit also keeps the level's typical
   spacing from the last delivery, whether or not the person was back in
   between, so a higher daily limit comes by more often and someone who drops
   in many times a day is not followed by a visit each time.
2. Rest. A day that would be a new day of visits is sometimes left empty, more
   often after two days running.
3. The lean. Often the time moves, within its own local day, to a moment that
   suits people: early morning, evening, or shortly before an hour at which
   the person usually writes, where finished work is waiting for them.
4. The night. A time in the small hours waits for that morning, unless the
   person is known to write at night: a colleague sleeps.
5. The bounds. Never before now, never close on the person's departure or on
   the last delivery, and not at all once the pieces go unanswered or the
   person has been away too long.

Waits are drawn from skewed (log-normal) distributions: mostly near the
typical value, sometimes much longer, never negative. Durations are added in
UTC and only days and clock times are read in the person's zone, so a
daylight-saving change neither stretches a wait nor moves a moment.
"""

from __future__ import annotations

import math
import random
from datetime import date, datetime, time, timedelta, timezone as fixed_zone, tzinfo
from typing import NamedTuple, Sequence
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError


class Pace(NamedTuple):
    """How one daily limit paces the visits."""

    gap_hours: float  # the typical (median) spacing between two deliveries
    patience: int  # this many pieces in a row without a reply ends the visits
    rest_after_streak: float  # chance of an empty day after two days with visits
    quiet_day: float  # chance of an empty day for no reason


# A larger daily limit buys closer visits, more patience, and fewer empty days
PACES = {
    1: Pace(gap_hours=20, patience=2, rest_after_streak=0.6, quiet_day=0.15),
    5: Pace(gap_hours=12, patience=3, rest_after_streak=0.5, quiet_day=0.12),
    20: Pace(gap_hours=6, patience=4, rest_after_streak=0.3, quiet_day=0.07),
    100: Pace(gap_hours=3, patience=6, rest_after_streak=0.1, quiet_day=0.02),
}

# Of 108 measured breaks over 30 minutes, the median was 2.7 hours and 58 passed
# 2 hours, so a first visit around here still finds most longer absences open
FIRST_WAIT_HOURS = 2.5
# Spread of the first wait, which puts about four draws in five within 1 to 4 hours
FIRST_WAIT_SPREAD = 0.5
# A first visit that always came the same day would be a reflex, not a choice
NOT_TODAY_CHANCE = 0.2
# Spread of the later gaps: wide enough that two in a row rarely match
GAP_SPREAD = 0.45
# A visit on the heels of the person leaving, or of the last one, reads as a burst
MIN_GAP = timedelta(minutes=60)
# Each unanswered piece stretches the wait by this factor: silence asks for space
PATIENCE_STRETCH = 1.5
# Someone gone this long has left the work, and more of it would be money spent on nothing
GONE_AFTER = timedelta(days=14)
# The local hours a visit is placed in on a day chosen after resting: awake hours
DAY_HOURS = (7.0, 23.0)
# Often, not always: a visit that leaned every time would be a timetable
LEAN_CHANCE = 0.65
# The farthest a moment pulls a drawn time, so the pace of the level survives the lean
LEAN_REACH = timedelta(hours=6)
# The local hours of the two moments that suit most people
MORNING_HOURS = (6.0, 9.0)
EVENING_HOURS = (18.0, 22.5)
# The small hours a visit waits out until the morning, where the person's zone is known and they do not write then
NIGHT_HOURS = (1.0, 6.0)
# How long before a usual hour the work should be waiting
LEAD_HOURS = (1.0, 2.0)
# The moment before a usual hour is the useful one, so it is picked most
USUAL_WEIGHT, MORNING_WEIGHT, EVENING_WEIGHT = 3, 1, 1
# A lean onto nearly the clock time of a recent visit is dropped, within this margin
SAME_CLOCK = timedelta(minutes=45)
# How far back a visit counts as recent for that: today and the day before
RECENT = timedelta(hours=48)


def next_visit(
    now: datetime,
    left_at: datetime,
    timezone: str | None,
    usual_hours: Sequence[float],
    level: int,
    unanswered: int,
    visits: Sequence[datetime],
    rng: random.Random,
) -> datetime | None:
    """The next time to work for an absent person, or None for not until they return.

    All datetimes are aware. `timezone` is an IANA name, and None or a name the
    host does not know reads as UTC. `usual_hours` holds 24 weights by local
    hour, all zero when unknown. `level` is the daily limit in dollars, a key
    of `PACES` (any other raises `KeyError`). `unanswered` counts delivered
    pieces in a row with no reply, and `visits` holds the last week's
    deliveries, oldest first. The result is in UTC.
    """
    pace = PACES[level]
    now = now.astimezone(fixed_zone.utc)
    left_at = left_at.astimezone(fixed_zone.utc)
    if unanswered >= pace.patience or now - left_at >= GONE_AFTER:
        return None
    zone = _zone(timezone)
    past = [visit.astimezone(fixed_zone.utc) for visit in visits]
    last = past[-1] if past else None

    when = _after_wait(now, left_at, zone, pace, PATIENCE_STRETCH**unanswered, last, rng)
    visited_days = {visit.astimezone(zone).date() for visit in past}
    when = _after_rest(when, zone, pace, visited_days, rng)

    floor = max(now, left_at + MIN_GAP, last + MIN_GAP if last else now)
    when = max(when, floor)
    if rng.random() < LEAN_CHANCE:
        anchor = max(left_at, last) if last else left_at
        reach = min(LEAN_REACH, (when - anchor) / 2)
        when = _lean(when, floor, reach, zone, usual_hours, past, rng)
    if timezone:
        when = _after_night(when, zone, usual_hours, rng)
    return when if when - left_at <= GONE_AFTER else None


def _zone(name: str | None) -> tzinfo:
    """The person's zone, UTC where the name is missing or unknown to the host."""
    if not name:
        return fixed_zone.utc
    try:
        return ZoneInfo(name)
    except (ZoneInfoNotFoundError, ValueError):
        return fixed_zone.utc


def _skewed(median: float, spread: float, rng: random.Random) -> float:
    """A log-normal draw with the given median."""
    return rng.lognormvariate(math.log(median), spread)


def _after_wait(
    now: datetime,
    left_at: datetime,
    zone: tzinfo,
    pace: Pace,
    stretch: float,
    last: datetime | None,
    rng: random.Random,
) -> datetime:
    """The time the waits alone give: the first wait of the absence and the level's spacing.

    A time already past (the caller asking late, or for the first time about
    someone long gone) is drawn again from now, so that many people asked about
    at once are not all visited at once.
    """
    first_wait = timedelta(hours=_skewed(FIRST_WAIT_HOURS, FIRST_WAIT_SPREAD, rng) * stretch)
    when = left_at + first_wait
    if (last is None or last <= left_at) and rng.random() < NOT_TODAY_CHANCE:
        when = _next_day(when, zone, rng)
    if last is not None:
        gap = timedelta(hours=_skewed(pace.gap_hours, GAP_SPREAD, rng) * stretch)
        when = max(when, last + max(gap, MIN_GAP))
    if when < now:
        when = now + first_wait
    return when


def _next_day(when: datetime, zone: tzinfo, rng: random.Random) -> datetime:
    """A time in the waking hours of the local day after `when`."""
    day = when.astimezone(zone).date() + timedelta(days=1)
    return _on_day(day, rng.uniform(*DAY_HOURS), zone)


def _on_day(day: date, hour: float, zone: tzinfo) -> datetime:
    """The UTC time at which the local clock on `day` reads `hour`."""
    local = datetime.combine(day, time(), tzinfo=zone) + timedelta(hours=hour)
    return local.astimezone(fixed_zone.utc)


def _after_rest(
    when: datetime, zone: tzinfo, pace: Pace, visited_days: set[date], rng: random.Random
) -> datetime:
    """`when`, or a time the following day where `when`'s day is left empty.

    Only a day without a delivery yet can rest.
    """
    day = when.astimezone(zone).date()
    if day in visited_days:
        return when
    streak = all(day - timedelta(days=back) in visited_days for back in (1, 2))
    chance = pace.rest_after_streak if streak else pace.quiet_day
    return _next_day(when, zone, rng) if rng.random() < chance else when


def _lean(
    when: datetime,
    floor: datetime,
    reach: timedelta,
    zone: tzinfo,
    usual_hours: Sequence[float],
    past: Sequence[datetime],
    rng: random.Random,
) -> datetime:
    """`when` moved to a suitable moment of its local day, where one is in reach.

    Each moment is drawn from a span of hours rather than fixed, and one that
    would repeat the clock time of a recent visit is left out. Staying on the
    local day keeps a rested day empty.
    """
    day = when.astimezone(zone).date()
    moments = [
        (rng.uniform(*MORNING_HOURS), MORNING_WEIGHT),
        (rng.uniform(*EVENING_HOURS), EVENING_WEIGHT),
    ]
    if any(usual_hours):
        usual = rng.choices(range(24), weights=usual_hours)[0]
        moments.append(((usual - rng.uniform(*LEAD_HOURS)) % 24, USUAL_WEIGHT))
    times, weights = [], []
    for hour, weight in moments:
        moment = _on_day(day, hour, zone)
        if moment < floor or abs(moment - when) > reach:
            continue
        if any(moment - visit < RECENT and _same_clock(moment, visit, zone) for visit in past):
            continue
        times.append(moment)
        weights.append(weight)
    return rng.choices(times, weights=weights)[0] if times else when


def _after_night(when: datetime, zone: tzinfo, usual_hours: Sequence[float], rng: random.Random) -> datetime:
    """`when`, or a time that same morning where it falls in the night (`NIGHT_HOURS`) of someone who sleeps then.

    A person who usually writes in those hours, or in the ones a visit would
    be waiting for (`LEAD_HOURS`), keeps the time as drawn.
    """
    local = when.astimezone(zone)
    begins, ends = NIGHT_HOURS
    if not begins <= local.hour < ends or any(usual_hours[(local.hour + ahead) % 24] for ahead in range(3)):
        return when
    return _on_day(local.date(), rng.uniform(*MORNING_HOURS), zone)


def _same_clock(first: datetime, second: datetime, zone: tzinfo) -> bool:
    """Whether two times read within `SAME_CLOCK` of each other on the local clock."""
    a, b = first.astimezone(zone), second.astimezone(zone)
    apart = abs((a.hour - b.hour) * 60 + a.minute - b.minute)
    return timedelta(minutes=min(apart, 24 * 60 - apart)) < SAME_CLOCK
