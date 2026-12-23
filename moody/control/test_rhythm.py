# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""The visit rhythm, held as properties over many seeded draws rather than exact times.

[`absences`] and [`four_weeks`] simulate the caller: a time is asked for when
the person leaves and again after each delivery.
"""

from __future__ import annotations

import random
import statistics
from collections import Counter
from datetime import datetime, timedelta, timezone
from functools import lru_cache
from zoneinfo import ZoneInfo

import rhythm

UTC = timezone.utc
ZONE = "America/New_York"
LEVELS = (1, 5, 20, 100)
UNKNOWN = [0] * 24
USUAL = [0] * 24
USUAL[9], USUAL[10], USUAL[14], USUAL[21] = 4, 3, 1, 3
START = datetime(2026, 6, 1, tzinfo=UTC)
HOUR = timedelta(hours=1)


def draw(seed, now=START, left_at=START, hours=UNKNOWN, level=5, unanswered=0, visits=(), zone=ZONE):
    """One call with everything defaulted to a person who just left."""
    return rhythm.next_visit(now, left_at, zone, hours, level, unanswered, list(visits), random.Random(seed))


def waits(count=2000, **case):
    """Hours from leaving to the visit, over many seeds."""
    start = case.get("left_at", START)
    return [(draw(seed, **case) - start) / HOUR for seed in range(count)]


@lru_cache(maxsize=None)
def absences(level, count=2000):
    """Delivery times of `count` absences from which nobody returns."""
    rng = random.Random(level)
    runs = []
    for _ in range(count):
        left_at = START + timedelta(hours=rng.uniform(0, 24 * 7))
        now, visits = left_at, []
        while True:
            when = rhythm.next_visit(now, left_at, ZONE, UNKNOWN, level, len(visits), visits[-50:], rng)
            if when is None:
                break
            assert when >= now and when - left_at >= HOUR
            visits.append(when)
            now = when
        runs.append((left_at, visits))
    return runs


def sessions(rng, days=28):
    """When an invented person is in the product: (arrival, departure) pairs, in order."""
    zone = ZoneInfo(ZONE)
    for day in range(days):
        midnight = datetime(2026, 6, 1, tzinfo=zone) + timedelta(days=day)
        for hour, chance in ((9, 0.85), (14, 0.35), (21, 0.6)):
            if rng.random() < chance:
                arrival = (midnight + timedelta(hours=hour + rng.uniform(0, 1.5))).astimezone(UTC)
                yield arrival, arrival + timedelta(minutes=rng.uniform(5, 60))


@lru_cache(maxsize=None)
def four_weeks(level, count=500):
    """Delivery times of `count` four-week stretches with a person who answers half the pieces.

    500 at each of the four levels makes 2,000. A person back after the patience ran
    out starts the count afresh, as the caller does: None means not until they return.
    """
    rng = random.Random(1000 + level)
    runs = []
    for _ in range(count):
        visits, unanswered, pending = [], 0, 0
        arrivals = list(sessions(rng))
        for (_, left_at), (back, _) in zip(arrivals, arrivals[1:]):
            now = left_at
            while True:
                recent = [v for v in visits[-60:] if now - v < timedelta(days=7)]
                when = rhythm.next_visit(now, left_at, ZONE, USUAL, level, unanswered, recent, rng)
                if when is None or when >= back:
                    break
                visits.append(when)
                unanswered += 1
                pending += 1
                now = when
            if unanswered >= rhythm.PACES[level].patience:
                unanswered = 0
            for newer in range(pending):
                if rng.random() < 0.5:
                    unanswered = newer
                    break
            pending = 0
        runs.append(visits)
    return runs


def per_week(level):
    """Average visits a week for the returning person."""
    return statistics.mean(len(visits) for visits in four_weeks(level)) / 4


def empty_day_share(level):
    """Share of the returning person's local days with no visit."""
    zone = ZoneInfo(ZONE)
    visited = [len({v.astimezone(zone).date() for v in visits}) for visits in four_weeks(level)]
    return 1 - statistics.mean(visited) / 28


def clock_shares(visit_lists):
    """Share of all visits falling in each local clock hour."""
    zone = ZoneInfo(ZONE)
    hours = Counter(v.astimezone(zone).hour for visits in visit_lists for v in visits)
    return {hour: count / sum(hours.values()) for hour, count in hours.items()}


def test_the_first_visit_often_comes_within_a_few_hours_and_sometimes_not_that_day():
    hours = waits()
    assert sum(1 <= h <= 4 for h in hours) > 0.4 * len(hours)
    assert 0.1 * len(hours) < sum(h > 9 for h in hours) < 0.5 * len(hours)


def test_a_visit_is_never_before_now_nor_close_on_the_departure():
    for seed in range(500):
        left_at = START + timedelta(hours=seed)
        for now in (left_at, left_at + 30 * HOUR):
            when = draw(seed, now=now, left_at=left_at, level=100)
            assert when >= now and when - left_at >= HOUR and when.tzinfo == UTC


def test_a_higher_limit_comes_by_sooner_after_a_visit():
    last = START + 3 * HOUR
    medians = [statistics.median(waits(now=last, level=level, visits=[last])) for level in LEVELS]
    assert medians == sorted(medians, reverse=True)


def test_later_gaps_are_spread_rather_than_regular():
    last = START + 3 * HOUR
    hours = waits(now=last, visits=[last])
    assert statistics.pstdev(hours) > 0.25 * statistics.mean(hours)


def test_known_usual_hours_draw_visits_to_shortly_before_them():
    zone = ZoneInfo(ZONE)
    last = START + 3 * HOUR

    def before_usual(hours):
        times = [draw(s, now=last, visits=[last], hours=hours).astimezone(zone) for s in range(2000)]
        return sum(19 <= t.hour < 20 for t in times)

    evening = [0] * 24
    evening[21] = 1
    assert before_usual(evening) > 1.5 * before_usual(UNKNOWN)


def test_a_lean_does_not_repeat_the_clock_time_of_the_day_before():
    zone = ZoneInfo("UTC")
    yesterday = START + timedelta(hours=19)
    when = START + timedelta(hours=44)
    for seed in range(1000):
        leaned = rhythm._lean(when, START, rhythm.LEAN_REACH, zone, UNKNOWN, [yesterday], random.Random(seed))
        assert leaned == when or not rhythm._same_clock(leaned, yesterday, zone)


def test_two_days_running_are_often_followed_by_an_empty_day():
    day = START + timedelta(days=3)
    left_at = day + 8 * HOUR

    def on_that_day(visits):
        times = [draw(s, now=left_at, left_at=left_at, level=1, visits=visits, zone=None) for s in range(2000)]
        return sum(t.date() == day.date() for t in times)

    streak = [day - timedelta(days=2) + 9 * HOUR, day - timedelta(days=1) + 9 * HOUR]
    assert on_that_day(streak) < 0.7 * on_that_day(streak[1:])


def test_every_unanswered_piece_lengthens_the_wait():
    medians = [statistics.median(waits(level=100, unanswered=n)) for n in range(6)]
    assert medians == sorted(medians) and medians[-1] > 3 * medians[0]


def test_the_visits_stop_once_patience_runs_out():
    for level, patience in ((1, 2), (5, 3), (20, 4), (100, 6)):
        assert draw(1, level=level, unanswered=patience - 1) is not None
        assert draw(1, level=level, unanswered=patience) is None


def test_nothing_happens_once_the_person_is_long_gone():
    assert draw(1, now=START + timedelta(days=14)) is None
    late = START + rhythm.GONE_AFTER - HOUR / 2
    drawn = [draw(seed, now=late) for seed in range(200)]
    assert None in drawn
    assert all(when is None or when <= START + rhythm.GONE_AFTER for when in drawn)


def test_asking_late_does_not_visit_at_once():
    now = START + timedelta(days=3)
    assert all(draw(seed, now=now) > now for seed in range(500))


def test_an_unknown_zone_reads_as_utc():
    assert draw(7, zone="Mars/Olympus") == draw(7, zone=None)


def test_daylight_saving_changes_keep_the_bounds_and_the_local_moments():
    zone = ZoneInfo(ZONE)
    for change in (datetime(2026, 3, 8, 6, 30, tzinfo=UTC), datetime(2026, 11, 1, 5, 30, tzinfo=UTC)):
        for seed in range(500):
            when = draw(seed, now=change, left_at=change)
            assert when - change >= HOUR
        day = change.astimezone(zone).date()
        assert rhythm._on_day(day, 19.0, zone).astimezone(zone).hour == 19


def test_absences_end_and_keep_their_visits_apart():
    for level in LEVELS:
        for left_at, visits in absences(level):
            assert len(visits) <= rhythm.PACES[level].patience
            assert all(v - left_at <= rhythm.GONE_AFTER for v in visits)
            assert all(b - a >= HOUR for a, b in zip(visits, visits[1:]))


def test_no_clock_hour_dominates_for_a_person_with_no_known_hours():
    for level in LEVELS:
        assert max(clock_shares(visits for _, visits in absences(level)).values()) < 0.2


def test_a_returning_person_is_visited_more_at_higher_levels_with_empty_days_below_the_top():
    weekly = [per_week(level) for level in LEVELS]
    assert weekly == sorted(weekly) and weekly[-1] > 1.5 * weekly[0]
    for level in LEVELS[:-1]:
        assert empty_day_share(level) > 0.02
    for level in LEVELS:
        assert all(b - a >= HOUR for visits in four_weeks(level) for a, b in zip(visits, visits[1:]))


def test_a_visit_waits_out_the_night_unless_the_person_writes_then():
    zone = ZoneInfo(ZONE)
    late = datetime(2026, 3, 3, 23, 30, tzinfo=zone)
    owl = [1.0 if hour in (2, 3, 4) else 0.0 for hour in range(24)]
    asleep = [draw(seed, now=late, left_at=late).astimezone(zone).hour for seed in range(500)]
    awake = [draw(seed, now=late, left_at=late, hours=owl).astimezone(zone).hour for seed in range(500)]
    assert not any(1 <= hour < 6 for hour in asleep)
    assert any(1 <= hour < 6 for hour in awake)
