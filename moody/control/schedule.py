# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Scheduled tasks: what a person asked to have done at a time, run as a turn of its project whether or not they are there.

A **task** (`scheduled_tasks`) is instructions, a time zone, and either one time
or `repeats` (every few hours, daily, weekly, monthly). A **run**
(`scheduled_runs`) is one slot it was due, and there is never a second run of a
slot. The API and the agent's `schedule` tool both come in through `create`,
`change`, `run_now`, and `remove`, which hold every bound and write the
`schedule` event an open page reads its list again by. Tasks and runs are found
only for their owner.

**When.** `claim`, called by each minute's upkeep, takes what is due. A claim
is one transaction in the database (`moody_claim_scheduled`): it holds the
project's row and the task's, checks the time it was read at, moves
`next_run_at` on, and begins the turn, so a slot never runs twice. A project
runs one turn at a time, so a task due while one runs waits for it. A slot more
than `LATE_HOURS` late is recorded as `missed` rather than run, and a repeating
task that slept through several runs once. A wall clock time a change of clocks
skips runs at the next one there is, and one it repeats runs once; a day a month
lacks is its last. An hourly task counts whole hours from its first run, so it
keeps its minute. No task repeats more often than hourly, an account has at most
`ACTIVE_MOST` active, and one round starts at most `CLAIMS_A_ROUND`. An account
with nothing to spend whose turns would run on Moody's key has its slot recorded
as failed.

**A varying minute.** A rhythm with `vary_minutes` keeps its slots on the same
grid (an hourly one counted from `run_at`, a daily, weekly, or monthly one at its
`at`) and starts each run at a minute drawn within that many after its slot
(`drawn`). `next_run_at` holds the drawn moment, `slot_of` gives back its slot,
and since the draw is shorter than the time between two slots there is one run a
slot and the drift never adds up. The draw is made once, when `next_run_at` is
written, and a claim moves on from the slot it ran to the first one after it
whose minutes are not over (`following_slot`), so a slot claimed late in its
hour does not cost the next one.

**The turn.** Its opening `user_message` holds the instructions and `scheduled`,
which marks them as words the person did not type: whatever learns from, counts,
or waits on the person's messages leaves them out. Claiming never counts as the
person being present.

**What it came to.** `finish` reads the turn's events: a stop or an error is
`failed`, something left for the person (a question, a card that waits, a
refused step, a noted need) is `needs_you`, and otherwise the run is `done`.
`sweep`, part of each round, finishes a run whose turn is no longer the
project's, or has not been heard from for `DEAD_SECONDS`. `FAILURES_MOST` runs
in a row that failed or were missed pause a repeating task, as do `UNSEEN_DAYS`
without the person, and one mail says a task paused itself or a one-off did not
go out. `Config.schedule` off starts nothing and still finishes what runs.

A database without the migration answers every route with 503, and `claim` does
nothing there.
"""

from __future__ import annotations

import calendar
import logging
import math
import random
import re
from contextlib import contextmanager
from datetime import date, datetime, timedelta, timezone
from typing import TYPE_CHECKING, Any, Callable, Iterator
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

import httpx

import mail
from turn import CREDITS_NEEDED, PLAN_STOPPED, STOPPED

if TYPE_CHECKING:
    from service import Refused, Sessions, User

log = logging.getLogger(__name__)

# The kind of the event every change of a task or a run writes
EVENT = "schedule"
# How late a slot may be and still run, in hours
LATE_HOURS = 6
# The most active tasks an account has
ACTIVE_MOST = 20
# How many runs in a row that failed or were missed pause a repeating task
FAILURES_MOST = 3
# How long a person may be away before their repeating tasks pause, in days
UNSEEN_DAYS = 30
# The most turns one round of upkeep starts, and the most rows it reads to find them, past those a busy project holds
CLAIMS_A_ROUND = 20
ROWS_A_ROUND = 200
# How long a running run's turn may go unheard from before it is taken for dead, past any worker taking it up again
DEAD_SECONDS = 600
# The most a task's title, its instructions, a run's quoted words, and a noted need hold, in characters
TITLE_CHARACTERS = 80
INSTRUCTIONS_CHARACTERS = 4000
SAID_CHARACTERS = 200
REASON_CHARACTERS = 500
# The most an approval card's words for what a task does hold (`asked`), in characters
SUMMARY_CHARACTERS = 240
# The most minutes after its slot a run of a varying rhythm starts
VARY_MOST = 59
# The furthest ahead a time may be set, in days
AHEAD_DAYS = 366
# The most links a run keeps, the runs a listing and a page of a task's history carry, and the days a done task is listed
LINKS_MOST = 12
RUNS_SHOWN = 30
DONE_DAYS = 30
DAYS = ("mon", "tue", "wed", "thu", "fri", "sat", "sun")
DAY_NAMES = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")
MONTH_NAMES = (
    "January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November",
    "December",
)
# What the page is given of a social a task posts to
SOCIAL_SHOWN = ("id", "network", "name", "handle", "url", "needs_reconnect")
# What gives words away as written for whoever runs a task, not for the person who allows it: a link, a library tag, code,
# a file's name, an identifier, and the parts a machine is made of
MACHINE_WORDS = re.compile(
    r"https?://\S+|(?<!\w)@[\w-]+|`[^`]*`|\b[\w/-]+\.(?:json|csv|txt|md|py|js|ts|sh|sql|html|xml|ya?ml)\b"
    r"|\b[a-z0-9]+(?:_[a-z0-9]+)+\b|\b(?:supabase|github|json|api|url|sha-?\d+|hash(?:es)?|cron|webhook|metadata|database|endpoint|uuid)\b",
    re.IGNORECASE,
)
CLOCK = re.compile(r"([01]?\d|2[0-3]):([0-5]\d)")
NOT_SET_UP = "Scheduled tasks are not set up on this deployment yet."
# Draws a whole number of minutes between two, both included; a test puts its own here
pick_minute: Callable[[int, int], int] = random.randint


def refusal(status: int, message: str) -> Refused:
    """A `service.Refused`, imported where it is made since the service imports this module."""
    from service import Refused

    return Refused(status, message)


@contextmanager
def stored(sessions: Sessions) -> Iterator[None]:
    """Turn a read or a write the database cannot take for lack of the migration into a 503."""
    try:
        yield
    except httpx.HTTPStatusError as error:
        if not sessions.unmigrated(error):
            raise
        raise refusal(503, NOT_SET_UP) from error


def parsed(value: str) -> datetime:
    """A time as the database writes it."""
    return datetime.fromisoformat(value)


# Times


def zone_of(value: Any) -> ZoneInfo:
    """The IANA time zone of a name.

    Raises:
        ValueError: The name is no time zone this host knows.
    """
    if isinstance(value, ZoneInfo):
        return value
    if isinstance(value, str) and 0 < len(value) <= 64:
        try:
            return ZoneInfo(value)
        except (ZoneInfoNotFoundError, ValueError, OSError):
            pass
    raise ValueError("Give the time zone by its IANA name, such as Europe/Lisbon.")


def clock_of(value: Any) -> tuple[int, int]:
    """The hour and minute of `HH:MM`.

    Raises:
        ValueError: It is not a time of day.
    """
    found = CLOCK.fullmatch(value.strip()) if isinstance(value, str) else None
    if found is None:
        raise ValueError("Give the time of day as HH:MM, such as 09:00.")
    return int(found[1]), int(found[2])


def read_repeats(value: Any) -> dict[str, Any]:
    """A task's `repeats`, validated and in one shape.

    `{"every": "hour", "interval": 1..24}`, `{"every": "day", "at"}`,
    `{"every": "week", "days", "at"}`, or `{"every": "month", "day", "at"}`, each
    with an optional `vary_minutes` of 1 to `VARY_MOST`.

    Raises:
        ValueError: With a sentence for the person.
    """
    if not isinstance(value, dict):
        raise ValueError("Say how often it repeats: every hour, day, week, or month.")
    rule = read_rhythm(value)
    vary = value.get("vary_minutes")
    if vary is None:
        return rule
    if type(vary) is not int or not 1 <= vary <= VARY_MOST:
        raise ValueError(f"The minute varies by 1 to {VARY_MOST} minutes after the time.")
    return {**rule, "vary_minutes": vary}


def read_rhythm(value: dict[str, Any]) -> dict[str, Any]:
    """The rhythm of `repeats` (`read_repeats`), without its varying minute.

    Raises:
        ValueError: With a sentence for the person.
    """
    every = value.get("every")
    if every == "hour":
        interval = value.get("interval")
        interval = 1 if interval is None else interval
        if type(interval) is not int or not 1 <= interval <= 24:
            raise ValueError("A task repeats every 1 to 24 hours, never more often than hourly.")
        return {"every": "hour", "interval": interval}
    if every not in ("day", "week", "month"):
        raise ValueError("A task repeats every hour, day, week, or month.")
    hour, minute = clock_of(value.get("at"))
    at = f"{hour:02d}:{minute:02d}"
    if every == "day":
        return {"every": "day", "at": at}
    if every == "week":
        days = value.get("days")
        if not isinstance(days, list) or not days or any(day not in DAYS for day in days):
            raise ValueError("Give the days of the week it runs on, as mon, tue, wed, thu, fri, sat, or sun.")
        return {"every": "week", "days": [day for day in DAYS if day in days], "at": at}
    day = value.get("day")
    if type(day) is not int or not 1 <= day <= 31:
        raise ValueError("Give the day of the month it runs on, 1 to 31.")
    return {"every": "month", "day": day, "at": at}


def ordinal(number: int) -> str:
    """`1st`, `2nd`, `23rd`, for a positive number under 101."""
    tens, ones = divmod(number, 10)
    ending = {1: "1st", 2: "2nd", 3: "3rd"}.get(ones, f"{ones}th") if tens != 1 else f"{ones}th"
    return f"{tens or ''}{ending}"


def repeats_text(repeats: dict[str, Any]) -> str:
    """A task's `repeats` in words, such as `Mondays and Thursdays at 09:00`."""
    text = rhythm_text(repeats)
    vary = repeats.get("vary_minutes")
    if not vary:
        return text
    if repeats["every"] == "hour":
        return f"{text}, at a different minute each time"
    return f"{text}, up to {vary} {'minute' if vary == 1 else 'minutes'} later"


def rhythm_text(repeats: dict[str, Any]) -> str:
    """The words of the rhythm alone (`repeats_text`)."""
    if repeats["every"] == "hour":
        return "Every hour" if repeats["interval"] == 1 else f"Every {repeats['interval']} hours"
    if repeats["every"] == "day":
        return f"Every day at {repeats['at']}"
    if repeats["every"] == "month":
        return f"The {ordinal(repeats['day'])} of every month at {repeats['at']}"
    named = [f"{DAY_NAMES[DAYS.index(day)]}s" for day in repeats["days"]]
    if len(named) == len(DAYS):
        return f"Every day at {repeats['at']}"
    listed = named[0] if len(named) == 1 else " and ".join(named) if len(named) == 2 else (
        f"{', '.join(named[:-1])}, and {named[-1]}"
    )
    return f"{listed} at {repeats['at']}"


def wall(day: date, hour: int, minute: int, zone: ZoneInfo) -> datetime:
    """The moment, in UTC, that a zone's clocks first read this time of this day.

    A time the clocks skip is the first one after the gap, and a time they read
    twice is its first reading.
    """
    naive = datetime(day.year, day.month, day.day, hour, minute)
    while True:
        moment = naive.replace(tzinfo=zone).astimezone(timezone.utc)
        if moment.astimezone(zone).replace(tzinfo=None) == naive:
            return moment
        naive += timedelta(minutes=1)


def next_time(repeats: dict[str, Any], zone: str | ZoneInfo, after: datetime) -> datetime:
    """The first slot of `repeats` strictly after `after`, in UTC.

    An hourly task's next slot is its interval after `after`, so a caller that
    passes the slot before keeps the task's minute (`upcoming`).
    """
    after = after.astimezone(timezone.utc)
    if repeats["every"] == "hour":
        return after + timedelta(hours=repeats["interval"])
    zone = zone_of(zone)
    hour, minute = clock_of(repeats["at"])
    day = after.astimezone(zone).date()
    while True:
        wanted = {
            "day": True,
            "week": DAYS[day.weekday()] in repeats.get("days", ()),
            "month": day.day == min(repeats.get("day", 0), calendar.monthrange(day.year, day.month)[1]),
        }[repeats["every"]]
        if wanted and (moment := wall(day, hour, minute, zone)) > after:
            return moment
        day += timedelta(days=1)


def upcoming(repeats: dict[str, Any], zone: str | ZoneInfo, anchor: datetime, now: datetime) -> datetime:
    """The first slot after `now` of a task whose first run was, or is, `anchor`."""
    if repeats["every"] != "hour":
        return next_time(repeats, zone, now)
    step = timedelta(hours=repeats["interval"])
    return anchor if anchor > now else anchor + step * ((now - anchor) // step + 1)


def latest_slot(repeats: dict[str, Any], zone: str, slot: datetime, now: datetime) -> datetime:
    """The newest slot no later than `now`, counting on from `slot`, which is one."""
    if repeats["every"] == "hour":
        step = timedelta(hours=repeats["interval"])
        return slot + step * max((now - slot) // step, 0)
    while (following := next_time(repeats, zone, slot)) <= now:
        slot = following
    return slot


def slot_of(repeats: dict[str, Any], zone: str | ZoneInfo, anchor: datetime, moment: datetime) -> datetime:
    """The slot a run due at `moment` belongs to, counted for an hourly task from `anchor`, one of its slots.

    `moment` is the slot itself where the minute does not vary.
    """
    vary = repeats.get("vary_minutes", 0)
    if not vary:
        return moment
    if repeats["every"] == "hour":
        step = timedelta(hours=repeats["interval"])
        return anchor + step * ((moment - anchor) // step)
    return next_time(repeats, zone, moment - timedelta(minutes=vary + 1))


def following_slot(repeats: dict[str, Any], zone: str | ZoneInfo, slot: datetime, now: datetime) -> datetime:
    """The slot after `slot`, past those whose minutes are over by `now`, so a task that slept runs once."""
    return upcoming(repeats, zone, slot, max(slot, now - timedelta(minutes=repeats.get("vary_minutes", 0))))


def drawn(repeats: dict[str, Any], slot: datetime, now: datetime) -> datetime:
    """When the run of a slot starts: the slot, or where the minute varies one drawn from those still ahead of it."""
    vary = repeats.get("vary_minutes", 0)
    if not vary:
        return slot
    passed = max(math.ceil((now - slot) / timedelta(minutes=1)), 0)
    return slot + timedelta(minutes=pick_minute(min(passed, vary), vary))


def when_text(moment: datetime, zone: str | ZoneInfo, now: datetime) -> str:
    """A time as a person says it in their zone: `today at 14:30`, `tomorrow at 09:00`, `Monday 4 January at 09:00`."""
    zone = zone_of(zone)
    there, today = moment.astimezone(zone), now.astimezone(zone).date()
    at = f"{there:%H:%M}"
    named = {0: "today", 1: "tomorrow", -1: "yesterday"}.get((there.date() - today).days)
    if named:
        return f"{named} at {at}"
    year = "" if there.year == today.year else f" {there.year}"
    return f"{DAY_NAMES[there.weekday()]} {there.day} {MONTH_NAMES[there.month - 1]}{year} at {at}"


def read_time(value: Any, zone: ZoneInfo, now: datetime) -> datetime:
    """A `run_at`: ISO 8601, read as the zone's wall clock where it names no offset.

    Raises:
        ValueError: It is no time, has passed, or is more than `AHEAD_DAYS` ahead.
    """
    try:
        moment = datetime.fromisoformat(value.strip())
    except (AttributeError, ValueError):
        raise ValueError("Give the time it runs as a date and a time, such as 2027-01-04T09:00.") from None
    if moment.tzinfo is None:
        moment = wall(moment.date(), moment.hour, moment.minute, zone)
    moment = moment.astimezone(timezone.utc)
    if moment < now - timedelta(minutes=1):
        raise ValueError(f"That time has passed: it was {when_text(moment, zone, now)}.")
    if moment > now + timedelta(days=AHEAD_DAYS):
        raise ValueError("Set a time within a year.")
    return moment


# What the API and the agent see


def project_names(sessions: Sessions, user_id: str, ids: set[str]) -> dict[str, str]:
    """The names of these projects of a person's, by id."""
    if not ids:
        return {}
    rows = sessions.store.rows(
        "projects", id=f"in.({','.join(sorted(ids))})", user_id=f"eq.{user_id}", select="id,name"
    )
    return {row["id"]: row["name"] for row in rows}


def run_view(run: dict[str, Any], title: str, project_name: str) -> dict[str, Any]:
    """A run as the API shows it."""
    return {
        "id": run["id"], "task_id": run["task_id"], "task_title": title, "project_id": run["project_id"],
        "project_name": project_name, "due_at": run["due_at"], "status": run["status"],
        "started_at": run["started_at"], "finished_at": run["finished_at"], "turn_id": run["turn_id"],
        "said": run["said"], "reason": run["reason"], "links": run["links"] or [],
        "credits": None if run["credits"] is None else float(run["credits"]),
    }


def viewed(sessions: Sessions, user_id: str, rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Tasks of one account as the API shows them, with their projects, socials, and last runs read together."""
    if not rows:
        return []
    names = project_names(sessions, user_id, {row["project_id"] for row in rows})
    socials = {
        social["id"]: social
        for project_id in {row["project_id"] for row in rows if row["may_post"]}
        for social in map(sessions.social_view, sessions.social_rows(user_id, project_id))
    }
    recent = sessions.store.rows(
        "scheduled_runs", task_id=f"in.({','.join(row['id'] for row in rows)})", order="created_at.desc", limit="200"
    )
    last: dict[str, dict[str, Any]] = {}
    for run in recent:
        last.setdefault(run["task_id"], run)
    for row in rows:
        if row["id"] not in last and len(recent) == 200:
            found = sessions.store.rows("scheduled_runs", task_id=f"eq.{row['id']}", order="created_at.desc", limit="1")
            if found:
                last[row["id"]] = found[0]
    shown = []
    for row in rows:
        name = names.get(row["project_id"], "")
        run = last.get(row["id"])
        shown.append({
            "id": row["id"], "project_id": row["project_id"], "project_name": name, "title": row["title"],
            "instructions": row["instructions"], "status": row["status"], "paused_reason": row["paused_reason"],
            "repeats": row["repeats"], "repeats_text": repeats_text(row["repeats"]) if row["repeats"] else None,
            "timezone": row["timezone"], "next_run_at": row["next_run_at"],
            "may_post": [
                {key: socials[one][key] for key in SOCIAL_SHOWN} for one in row["may_post"] if one in socials
            ],
            "may_make_video": row["may_make_video"], "made_by": row["made_by"], "created_at": row["created_at"],
            "running": bool(run and run["status"] == "running"),
            "last_run": run_view(run, row["title"], name) if run else None,
        })
    return shown


def task_view(sessions: Sessions, row: dict[str, Any]) -> dict[str, Any]:
    """A task as the API shows it."""
    return viewed(sessions, row["user_id"], [row])[0]


def asked(
    sessions: Sessions, action: str, summary: str, task: dict[str, Any], following: datetime | None,
    runs: list[dict[str, str]] | None = None,
) -> dict[str, Any]:
    """What an approval card shows of the task it asks about: what it does in the person's words, when, and what it may do unasked.

    The agent writes `summary`; everything beside it is read from the task as
    it would be saved, so a summary that leaves a post or a video out does not
    leave it off the card. `following` is the next run, or none for one that
    runs as soon as the person says yes and for one that stays paused. `runs`
    are the `{title, next_run_at, instructions}` of a series made at once, in
    order of time, where `task` holds what they share. A rhythm whose minute
    varies says `varies`, and its `following` is the slot.
    """
    views = {row["id"]: sessions.social_view(row) for row in sessions.social_rows(task["user_id"], task["project_id"])}
    card = {
        "action": action, "title": task.get("title") or "", "summary": summary,
        "repeats_text": repeats_text(task["repeats"]) if task["repeats"] else None,
        "next_run_at": following.isoformat() if following else None, "timezone": task["timezone"],
        "may_post": [{key: views[one][key] for key in SOCIAL_SHOWN} for one in task["may_post"] if one in views],
        "may_make_video": task["may_make_video"], "instructions": task["instructions"],
    }
    if runs is not None:
        card["runs"] = runs
    if task["repeats"] and task["repeats"].get("vary_minutes"):
        card["varies"] = True
    return card


def owned_task(sessions: Sessions, user: User, task_id: str) -> dict[str, Any]:
    """The person's task of that id.

    Raises:
        Refused: 404 where there is none, which is what another account's task is to this one.
    """
    from service import is_id

    rows = sessions.store.rows("scheduled_tasks", id=f"eq.{task_id}", user_id=f"eq.{user.id}") if is_id(task_id) else []
    if not rows:
        raise refusal(404, "No such task.")
    return rows[0]


def listing(sessions: Sessions, user: User, project_id: str | None = None) -> dict[str, Any]:
    """The account's tasks and newest runs, or one project's: `{tasks, runs, active, most}`.

    Active tasks come first, by their next run, then paused ones, then those
    done in the last `DONE_DAYS`.

    Raises:
        Refused: 404 for a project that is not the person's; 503 without the migration.
    """
    scope = {"user_id": f"eq.{user.id}"}
    if project_id is not None:
        scope["project_id"] = f"eq.{sessions.owned_project(user, project_id)['id']}"
    with stored(sessions):
        rows = sessions.store.every("scheduled_tasks", **scope, order="created_at.asc")
        since = sessions.clock() - timedelta(days=DONE_DAYS)
        rows = [row for row in rows if row["status"] != "done" or parsed(row["updated_at"]) >= since]
        rank = {"active": 0, "paused": 1, "done": 2}
        rows.sort(key=lambda row: (rank[row["status"]], row["next_run_at"] is None, row["next_run_at"] or ""))
        runs_rows = sessions.store.rows("scheduled_runs", **scope, order="created_at.desc", limit=str(RUNS_SHOWN))
        tasks = viewed(sessions, user.id, rows)
        active = sessions.store.count("scheduled_tasks", user_id=f"eq.{user.id}", status="eq.active")
    return {"tasks": tasks, "runs": runs_shown(sessions, user.id, runs_rows), "active": active, "most": ACTIVE_MOST}


def runs_shown(sessions: Sessions, user_id: str, rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Runs of one account as the API shows them, with their tasks' titles and their projects' names."""
    if not rows:
        return []
    ids = ",".join(sorted({row["task_id"] for row in rows}))
    titles = {
        task["id"]: task["title"]
        for task in sessions.store.rows("scheduled_tasks", id=f"in.({ids})", user_id=f"eq.{user_id}", select="id,title")
    }
    names = project_names(sessions, user_id, {row["project_id"] for row in rows})
    return [run_view(row, titles.get(row["task_id"], ""), names.get(row["project_id"], "")) for row in rows]


def runs(sessions: Sessions, user: User, task_id: str, before: str | None = None) -> dict[str, Any]:
    """A task's runs, newest first, `RUNS_SHOWN` at a time: `{runs, more}`; `before` is the last one's `started_at`.

    Raises:
        Refused: 404 for a task that is not the person's, 400 for a `before` that is no time, 503 without the migration.
    """
    with stored(sessions):
        task = owned_task(sessions, user, task_id)
        query = {"task_id": f"eq.{task['id']}", "order": "started_at.desc", "limit": str(RUNS_SHOWN + 1)}
        if before:
            try:
                # A `+` sent unescaped in a query string arrives as a space
                query["started_at"] = f"lt.{parsed(before.replace(' ', '+')).isoformat()}"
            except ValueError:
                raise refusal(400, "`before` is the time a run started.") from None
        rows = sessions.store.rows("scheduled_runs", **query)
        return {"runs": runs_shown(sessions, user.id, rows[:RUNS_SHOWN]), "more": len(rows) > RUNS_SHOWN}


def note_event(
    sessions: Sessions, task: dict[str, Any], action: str, run: dict[str, Any] | None = None, turn_id: str | None = None
) -> None:
    """Write the `schedule` event of a change; `run` is `{"id", "status"}`."""
    sessions.add_event(task["project_id"], turn_id, EVENT, {
        "action": action,
        "task": {
            "id": task["id"], "title": task["title"], "status": task["status"], "next_run_at": task["next_run_at"],
            "repeats_text": repeats_text(task["repeats"]) if task["repeats"] else None, "timezone": task["timezone"],
        },
        "run": run,
    })


def turn_of(project: dict[str, Any], made_by: str) -> str | None:
    """The turn an agent's change belongs to in the conversation; a person's belongs to none."""
    return project.get("turn_id") if made_by == "agent" else None


# Setting tasks up


def read_fields(
    sessions: Sessions, user: User, project_id: str, fields: dict[str, Any], zone: ZoneInfo, now: datetime
) -> dict[str, Any]:
    """The columns that the given fields of the API's body set, each validated.

    A `run_at` sets `run_at` and clears `repeats`, and `repeats` sets `repeats`
    and clears `run_at`.

    Raises:
        Refused: 400 with what is wrong, for a social that is not the project's among them.
    """
    written: dict[str, Any] = {}
    if fields.get("instructions") is not None:
        instructions = str(fields["instructions"]).strip()
        if not instructions:
            raise refusal(400, "Say what the task should do.")
        if len(instructions) > INSTRUCTIONS_CHARACTERS:
            raise refusal(400, f"Instructions are at most {INSTRUCTIONS_CHARACTERS} characters.")
        written["instructions"] = instructions
    if fields.get("title") is not None and str(fields["title"]).strip():
        title = " ".join(str(fields["title"]).split())
        if len(title) > TITLE_CHARACTERS:
            raise refusal(400, f"A title is at most {TITLE_CHARACTERS} characters.")
        written["title"] = title
    run_at, repeats = fields.get("run_at"), fields.get("repeats")
    if run_at is not None and repeats is not None:
        raise refusal(400, "Give one time to run at, or how often it repeats, not both.")
    try:
        if run_at is not None:
            written.update(run_at=read_time(run_at, zone, now).isoformat(), repeats=None)
        if repeats is not None:
            written.update(repeats=read_repeats(repeats), run_at=None)
    except ValueError as wrong:
        raise refusal(400, str(wrong)) from None
    if fields.get("may_post") is not None:
        wanted = list(dict.fromkeys(fields["may_post"]))
        own = {row["id"] for row in sessions.social_rows(user.id, project_id)}
        if any(one not in own for one in wanted):
            raise refusal(400, "A task posts only to socials of its own project.")
        written["may_post"] = wanted
    if fields.get("may_make_video") is not None:
        written["may_make_video"] = bool(fields["may_make_video"])
    return written


def room_for(sessions: Sessions, user_id: str, more: int = 1) -> None:
    """Hold an account to `ACTIVE_MOST` active tasks, where `more` are about to be added.

    Raises:
        Refused: 409 past the cap.
    """
    active = sessions.store.count("scheduled_tasks", user_id=f"eq.{user_id}", status="eq.active")
    if active + more > ACTIVE_MOST:
        over = "" if more == 1 else f" It has {active}, so {more} more do not fit."
        raise refusal(409, f"An account has at most {ACTIVE_MOST} active tasks.{over} Pause or delete one first.")


def first_line(instructions: str) -> str:
    """The title a task left without one gets: the start of its instructions' first line."""
    return " ".join(instructions.splitlines()[0].split())[:TITLE_CHARACTERS].strip()


def switched_on(sessions: Sessions) -> None:
    """Refuse what would start a run where the deployment runs none.

    Raises:
        Refused: 503.
    """
    if not sessions.config.schedule or not sessions.config.agent:
        raise refusal(503, "Scheduled tasks are switched off here.")


def create(sessions: Sessions, user: User, project_id: str, fields: dict[str, Any], made_by: str) -> dict[str, Any]:
    """A new task of the person's project, from the API's body; `made_by` is `agent` or `person`.

    `instructions` and `timezone` are needed, with `run_at` or `repeats`; a
    title left out is the start of the instructions' first line.

    Raises:
        Refused: 400 with what is wrong, 404 for a project that is not the person's, 409 at the cap, 503 where
            tasks are off or not migrated.
    """
    switched_on(sessions)
    project = sessions.owned_project(user, project_id)
    now = sessions.clock()
    if not fields.get("instructions"):
        raise refusal(400, "Say what the task should do.")
    if fields.get("run_at") is None and fields.get("repeats") is None:
        raise refusal(400, "Say when it runs: one time, or how often.")
    try:
        zone = zone_of(fields.get("timezone"))
    except ValueError as wrong:
        raise refusal(400, str(wrong)) from None
    written = read_fields(sessions, user, project["id"], fields, zone, now)
    if "title" not in written:
        written["title"] = first_line(written["instructions"])
    if written["repeats"]:
        slot = next_time(written["repeats"], zone, now)
        written["run_at"] = slot.isoformat()
        first = drawn(written["repeats"], slot, now)
    else:
        first = parsed(written["run_at"])
    with stored(sessions):
        room_for(sessions, user.id)
        task = sessions.store.insert("scheduled_tasks", {
            "may_post": [], "may_make_video": False, **written, "user_id": user.id, "project_id": project["id"],
            "status": "active", "timezone": zone.key, "next_run_at": first.isoformat(), "made_by": made_by,
            "kept_at": now.isoformat(),
        })
        note_event(sessions, task, "created", turn_id=turn_of(project, made_by))
        return task_view(sessions, task)


def change(sessions: Sessions, user: User, task_id: str, fields: dict[str, Any], by: str) -> dict[str, Any]:
    """Change a task by any of the fields `create` takes, and `status` `active` or `paused`; `by` is who asked.

    A new time brings a done task back. Resuming counts its failures anew, and
    a one-off whose time has passed needs a new one.

    Raises:
        Refused: 400 with what is wrong, 404 for a task that is not the person's, 409 at the cap, 503 without the
            migration.
    """
    now = sessions.clock()
    with stored(sessions):
        task = owned_task(sessions, user, task_id)
        status = fields.get("status")
        if status not in (None, "active", "paused"):
            raise refusal(400, "A task's status is set to active or paused.")
        try:
            zone = zone_of(fields.get("timezone") or task["timezone"])
        except ValueError as wrong:
            raise refusal(400, str(wrong)) from None
        written = read_fields(sessions, user, task["project_id"], fields, zone, now)
        if zone.key != task["timezone"]:
            written["timezone"] = zone.key
        if not written and status is None:
            return task_view(sessions, task)
        retimed = any(key in written for key in ("run_at", "repeats", "timezone"))
        after = {**task, **written}
        if status is None:
            status = "active" if task["status"] == "done" and "run_at" in written else task["status"]
            if task["status"] == "done" and written.get("repeats"):
                status = "active"
        if task["status"] == "done" and status == "paused":
            raise refusal(400, "It has already run. Set a new time to run it again.")
        resumed = status == "active" and task["status"] != "active"
        if status == "active" and (retimed or resumed):
            if after["repeats"]:
                slot = (
                    next_time(after["repeats"], zone, now) if "repeats" in written
                    else upcoming(after["repeats"], zone, parsed(after["run_at"]), now)
                )
                if "repeats" in written:
                    written["run_at"] = slot.isoformat()
                following = drawn(after["repeats"], slot, now)
            else:
                following = parsed(after["run_at"])
                if following < now - timedelta(minutes=1):
                    raise refusal(400, "Its time has passed. Set a new time.")
            written["next_run_at"] = following.isoformat()
        if resumed:
            room_for(sessions, user.id)
            written.update(status="active", paused_reason=None, failures=0)
        elif status == "paused" and task["status"] != "paused":
            written.update(status="paused", paused_reason=by, next_run_at=None, asked_at=None)
        if status == "paused" and "repeats" in written and written["repeats"]:
            written["run_at"] = next_time(written["repeats"], zone, now).isoformat()
        written.update(kept_at=now.isoformat(), updated_at=now.isoformat())
        changed = sessions.store.update("scheduled_tasks", written, id=f"eq.{task['id']}", user_id=f"eq.{user.id}")
        if not changed:
            raise refusal(404, "No such task.")
        task = changed[0]
        action = "resumed" if resumed else "paused" if written.get("status") == "paused" else "changed"
        project = sessions.owned_project(user, task["project_id"])
        note_event(sessions, task, action, turn_id=turn_of(project, by))
        return task_view(sessions, task)


def run_now(sessions: Sessions, user: User, task_id: str) -> dict[str, Any]:
    """Make a task due now: it starts at once, or once its project's turn ends.

    Its schedule is kept, except that a one-off is used up by the run.

    Raises:
        Refused: 404 for a task that is not the person's, 409 while it runs, 503 where tasks are off or not migrated.
    """
    switched_on(sessions)
    now = sessions.clock()
    with stored(sessions):
        task = owned_task(sessions, user, task_id)
        if sessions.store.rows("scheduled_runs", task_id=f"eq.{task['id']}", status="eq.running", limit="1"):
            raise refusal(409, "It is running now.")
        profile = sessions.profile(user)
        if sessions.spendable(sessions.usage(profile)) <= 0 and not sessions.runs_on_own_key(profile):
            raise sessions.out_of_credits(profile, "run it")
        if task["asked_at"] is None:
            task = sessions.store.update(
                "scheduled_tasks", {"asked_at": now.isoformat(), "kept_at": now.isoformat()}, id=f"eq.{task['id']}"
            )[0]
        try:
            claim_task(sessions, task, now)
        except Exception:
            # It stays due, and the next round takes it
            log.warning("task %s could not be started at once", task["id"], exc_info=True)
        return task_view(sessions, owned_task(sessions, user, task_id))


def remove(sessions: Sessions, user: User, task_id: str) -> None:
    """Delete a task and its runs; a turn under way goes on.

    Raises:
        Refused: 404 for a task that is not the person's, 503 without the migration.
    """
    with stored(sessions):
        task = owned_task(sessions, user, task_id)
        project = sessions.owned_project(user, task["project_id"])
        sessions.store.delete("scheduled_tasks", id=f"eq.{task['id']}", user_id=f"eq.{user.id}")
        note_event(sessions, {**task, "next_run_at": None}, "removed", turn_id=project.get("turn_id"))


# What a run leaves


def note_need(sessions: Sessions, run_id: str, text: str) -> None:
    """Keep the first thing a run left for the person."""
    words = " ".join(str(text).split())[:REASON_CHARACTERS]
    if words:
        sessions.store.update("scheduled_runs", {"needs": words}, id=f"eq.{run_id}", status="eq.running", needs="is.null")


def note_link(sessions: Sessions, project_id: str, link: dict[str, Any]) -> None:
    """Keep a link with the run whose turn is the project's now, where one is; a failure is logged and costs the caller nothing."""
    try:
        sessions.store.rpc("moody_scheduled_link", p_project=project_id, p_link=link)
    except Exception:
        log.debug("a link could not be kept with a run", exc_info=True)


def outcome(run: dict[str, Any], events: list[dict[str, Any]]) -> tuple[str, str | None]:
    """A finished turn's status and, where it is not `done`, why, as a sentence for the person.

    One step refused for its cost or the plan leaves something for the person;
    credits that ended the turn are a failure.
    """
    failure: str | None = None
    needs: str | None = run.get("needs")
    stopped = bool(run.get("stopped"))
    asked: dict[str, str] = {}
    worked = False
    for event in events:
        kind, data = event["kind"], event["data"]
        if kind == "error":
            message = str(data.get("message") or "Something went wrong.")
            if message in (CREDITS_NEEDED["message"], PLAN_STOPPED["message"]) or data.get("limit") == "unreal_license":
                needs = needs or message
            else:
                failure = failure or message
        elif kind == "ask":
            needs = needs or str(data.get("question") or "It asked you a question.")
        elif kind == "ui" and data.get("waits") is True:
            needs = needs or "It left a card waiting for your answer."
        elif kind == "approval":
            asked[str(data.get("approval_id"))] = str(data.get("title") or data.get("tool") or "a step")
        elif kind == "approval_result" and data.get("decision") in ("once", "always"):
            asked.pop(str(data.get("approval_id")), None)
        elif kind == "tool_end":
            worked = True
            stopped = stopped or data.get("summary") == STOPPED
        elif kind == "text":
            worked = True
    if stopped:
        return "failed", "It was stopped."
    if failure:
        return "failed", failure[:REASON_CHARACTERS]
    if asked:
        needs = needs or f"It needed your approval for {next(iter(asked.values()))}."
    if needs:
        return "needs_you", needs[:REASON_CHARACTERS]
    if not worked:
        return "failed", "It ended before anything was done."
    return "done", None


def last_words(events: list[dict[str, Any]]) -> str | None:
    """The first words of the agent's last whole message of its own."""
    for event in reversed(events):
        data = event["data"]
        if event["kind"] == "text" and not data.get("agent_id") and not data.get("partial"):
            if words := " ".join(str(data.get("text") or "").split()):
                return words[:SAID_CHARACTERS]
    return None


def made_links(run: dict[str, Any], events: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """What a run posted (noted as each post went out) and the library entries its turn made."""
    links = list(run.get("links") or [])
    begun, seen = parsed(run["started_at"]), set()
    for event in events:
        asset = event["data"].get("asset") if event["kind"] == "library" else None
        if not isinstance(asset, dict) or asset.get("id") in seen or parsed(asset["created_at"]) < begun:
            continue
        seen.add(asset["id"])
        links.append({"kind": "asset", "label": asset.get("name") or asset.get("tag"), "asset_id": asset["id"],
                      "tag": asset.get("tag")})
    return links[:LINKS_MOST]


def spent(events: list[dict[str, Any]]) -> float | None:
    """The credits a turn's calls and its model were charged, or nothing where none was."""
    charged = [
        float(event["data"]["credits"]) for event in events
        if event["kind"] in ("tool_end", "usage") and isinstance(event["data"].get("credits"), (int, float))
    ]
    return round(sum(charged), 3) if charged else None


def finish(sessions: Sessions, run_id: str) -> None:
    """Work out what a running run's turn came to and close it; a run already closed is left as it is."""
    rows = sessions.store.rows("scheduled_runs", id=f"eq.{run_id}", status="eq.running")
    if not rows:
        return
    run = rows[0]
    events = sessions.store.every(
        "project_events", project_id=f"eq.{run['project_id']}", turn_id=f"eq.{run['turn_id']}",
        kind="in.(text,ask,ui,approval,approval_result,error,tool_end,usage,library)", select="kind,data,id",
        order="id.asc",
    )
    status, reason = outcome(run, events)
    closed = sessions.store.rpc(
        "moody_close_scheduled", p_run=run_id, p_status=status, p_reason=reason, p_said=last_words(events),
        p_links=made_links(run, events), p_credits=spent(events), p_failures_most=FAILURES_MOST,
    )
    if closed["closed"]:
        ended(sessions, run["task_id"], run_id, status, reason, closed["paused"], quiet=bool(run.get("stopped")))


def ended(
    sessions: Sessions, task_id: str, run_id: str, status: str, reason: str | None, paused: bool, quiet: bool = False
) -> None:
    """Say a run is over, and mail the person where its task paused itself or a one-off did not go out."""
    rows = sessions.store.rows("scheduled_tasks", id=f"eq.{task_id}")
    if not rows:
        return
    task = rows[0]
    note_event(sessions, task, "finished", {"id": run_id, "status": status})
    if paused:
        note_event(sessions, task, "paused", {"id": run_id, "status": status})
        notify(sessions, task, run_id, status, reason, paused=True)
    elif not task["repeats"] and status in ("needs_you", "failed", "missed") and not quiet:
        notify(sessions, task, run_id, status, reason, paused=False)


def notify(
    sessions: Sessions, task: dict[str, Any], key: str, status: str, reason: str | None, paused: bool
) -> None:
    """Mail a task's owner once for `key`; a failure of any kind is logged and goes no further."""
    try:
        profile = sessions.profile_row(task["user_id"])
        message = mail.scheduled_task(
            sessions.config.site_url, str(profile.get("name") or ""), task["title"], status, reason, paused
        )
        sessions.mail_once("scheduled_task", key, task["user_id"], str(profile.get("email") or ""), message)
    except Exception:
        log.warning("The mail of task %s was not sent", task["id"], exc_info=True)


# The round


def skip(
    sessions: Sessions, task: dict[str, Any], due: str, following: datetime | None, status: str, reason: str
) -> None:
    """Record a slot that begins no turn."""
    skipped = sessions.store.rpc(
        "moody_skip_scheduled", p_task=task["id"], p_due=due,
        p_next=None if following is None else following.isoformat(), p_status=status, p_reason=reason,
        p_failures_most=FAILURES_MOST,
    )
    if skipped:
        ended(sessions, task["id"], skipped["run_id"], status, reason, skipped["paused"])


def claim_task(sessions: Sessions, task: dict[str, Any], now: datetime) -> bool:
    """Take a task's due slot: start its turn, or record why it has none; whether a turn was handed to a job."""
    from service import TURN_STALE_SECONDS, Refused

    repeats, zone = task["repeats"], task["timezone"]
    slot = task["next_run_at"]
    if task["status"] != "active" or slot is None or parsed(slot) > now:
        slot = None
    due = task["asked_at"] or slot
    if due is None:
        return False
    following: datetime | None = None
    late = False
    if repeats and task["status"] == "active" and task["next_run_at"] is not None:
        following = parsed(task["next_run_at"])
        if following <= now:
            ran = slot_of(repeats, zone, parsed(task["run_at"]), following)
            following = drawn(repeats, following_slot(repeats, zone, ran, now), now)
    if not task["asked_at"] and now - parsed(due) > timedelta(hours=LATE_HOURS):
        late = True
        if repeats:
            missed = slot_of(repeats, zone, parsed(task["run_at"]), parsed(due))
            newest = latest_slot(repeats, zone, missed, now)
            if newest > missed and now - newest <= timedelta(hours=LATE_HOURS):
                following = drawn(repeats, newest, now)
    if late:
        skip(sessions, task, due, following, "missed", f"Moody could not run it within {LATE_HOURS} hours of its time.")
        return False
    projects = sessions.store.rows("projects", id=f"eq.{task['project_id']}")
    if not projects or sessions.turn_running(projects[0]):
        return False
    profile = sessions.profile_row(task["user_id"]) | {"id": task["user_id"]}
    if sessions.spendable(sessions.usage(profile)) <= 0 and not sessions.runs_on_own_key(profile):
        skip(sessions, task, due, following, "failed", "You were out of credits, so it did not run.")
        return False
    claimed = sessions.store.rpc(
        "moody_claim_scheduled", p_task=task["id"], p_due=due,
        p_next=None if following is None else following.isoformat(), p_stale_seconds=TURN_STALE_SECONDS,
    )
    if not claimed:
        return False
    fresh = sessions.store.rows("scheduled_tasks", id=f"eq.{task['id']}")
    note_event(sessions, fresh[0] if fresh else task, "started", {"id": claimed["run_id"], "status": "running"})
    try:
        sessions.run_turn(claimed["project_id"], claimed["turn_id"])
    except Refused:
        # The turn ended with its error, which the run takes as its own
        finish(sessions, claimed["run_id"])
        return False
    return True


def sweep(sessions: Sessions, now: datetime) -> None:
    """Finish the runs whose turn is over, ending first one whose worker was not heard from in `DEAD_SECONDS`."""
    for run in sessions.store.rows("scheduled_runs", status="eq.running", order="started_at.asc", limit=str(ROWS_A_ROUND)):
        try:
            projects = sessions.store.rows("projects", id=f"eq.{run['project_id']}")
            project = projects[0] if projects else {}
            if project.get("turn_id") == run["turn_id"]:
                heard = project.get("turn_seen_at")
                if heard and now - parsed(heard) < timedelta(seconds=DEAD_SECONDS):
                    continue
                sessions.add_event(run["project_id"], run["turn_id"], "error", {"message": "It stopped answering."})
                sessions.store.rpc("moody_end_turn", p_project=run["project_id"], p_turn=run["turn_id"])
            finish(sessions, run["id"])
        except Exception:
            log.warning("run %s could not be finished", run["id"], exc_info=True)


def pause_unseen(sessions: Sessions, now: datetime) -> None:
    """Pause the repeating tasks of people not seen, and not heard from about them, for `UNSEEN_DAYS`."""
    cutoff = now - timedelta(days=UNSEEN_DAYS)
    rows = sessions.store.rows(
        "scheduled_tasks", status="eq.active", kept_at=f"lt.{cutoff.isoformat()}", order="kept_at.asc",
        limit=str(ROWS_A_ROUND),
    )
    for task in rows:
        if not task["repeats"]:
            continue
        try:
            seen = sessions.profile_row(task["user_id"]).get("last_seen_at")
            if seen and parsed(seen) >= cutoff:
                continue
            paused = sessions.store.update(
                "scheduled_tasks",
                {"status": "paused", "paused_reason": "unseen", "next_run_at": None, "asked_at": None,
                 "updated_at": now.isoformat()},
                id=f"eq.{task['id']}", status="eq.active",
            )
            if paused:
                note_event(sessions, paused[0], "paused")
                reason = f"You have not been by in {UNSEEN_DAYS} days."
                notify(sessions, paused[0], f"{task['id']}:{task['kept_at']}", "paused", reason, paused=True)
        except Exception:
            log.warning("task %s could not be paused", task["id"], exc_info=True)


def claim(sessions: Sessions) -> int:
    """One round: finish what ended, pause what nobody sees, and start what is due; returns how many turns started."""
    now = sessions.clock()
    try:
        sweep(sessions, now)
        if not sessions.config.schedule or not sessions.config.agent:
            return 0
        pause_unseen(sessions, now)
        asked = sessions.store.rows(
            "scheduled_tasks", asked_at=f"lte.{now.isoformat()}", order="asked_at.asc", limit=str(ROWS_A_ROUND)
        )
        due = sessions.store.rows(
            "scheduled_tasks", status="eq.active", next_run_at=f"lte.{now.isoformat()}", order="next_run_at.asc",
            limit=str(ROWS_A_ROUND),
        )
    except httpx.HTTPStatusError as error:
        if not sessions.unmigrated(error):
            raise
        log.debug("scheduled tasks are not migrated")
        return 0
    started = 0
    for task in {task["id"]: task for task in [*asked, *due]}.values():
        if started >= CLAIMS_A_ROUND:
            break
        try:
            started += claim_task(sessions, task, now)
        except Exception:
            log.warning("task %s could not be run", task["id"], exc_info=True)
    return started
