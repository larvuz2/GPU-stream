# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""The schedule tool and what a turn says about tasks.

The agent sets work up to run by itself (`tool_schedule`, `schedule.py`), for
the project it works in; only the agent itself may. A task that repeats, posts,
or makes video is set up, or changed in what it does, only on an approval the
person gives each time, except that a post at a set time needs none where their
permissions say `always` for posting (`schedule_approved`). A flow is agreed
once: a rhythm has one card, a series of runs is made by one call on one card
(`schedule_second_card`), and after a card of any tool goes unanswered, that
tool's next one is refused until the person writes (`wait_for_approval`). A turn
a task began (`Turn.scheduled`) has nobody to answer it: its instructions are framed as a task set up earlier
(`scheduled_words`), they are never counted as words the person typed, a post
goes once to each social (`scheduled_claim`), video waits for no take where the
task may make it, and any other step that would wait for the person is refused
at once and noted on the run, unless they have written in the turn. The run is
closed once the turn has ended (`finish_run`). Every turn's state names the time
now and the project's tasks (`schedule_state`).
"""

from __future__ import annotations

import json
import re
from datetime import datetime, timedelta, timezone
from typing import TYPE_CHECKING

import httpx
import schedule
from service import Refused
from agent_base import Result, call_key
from gates import ALWAYS

if TYPE_CHECKING:
    from typing import Any, Mapping
    from zoneinfo import ZoneInfo
    from agent_base import Turn

# A local date and time, as `schedule`'s `at` takes it
LOCAL_TIME = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}")
# The most active and paused tasks a turn's state names
TASKS_LISTED = 20
NO_ZONE = (
    "No time zone is known for the person. Give `timezone` as an IANA name such as Europe/Lisbon: infer it from what "
    "they told you (a city, a country), or ask."
)
SUMMARY_NEEDED = (
    "Say in `summary` what you will do each time, to the person and in their language, as you would tell a friend: 'I "
    "check for new videos and add them to your posting queue. I never post them myself.' Then call this again with the "
    "rest unchanged."
)
ONE_CARD = (
    "The person is asked once for a flow, never once a run, so this was not shown to them. Give every run in one "
    "`create` with `tasks`, each with its `instructions` and time, or make one repeating task whose run takes the next "
    "one not yet done."
)
SERIES_ALONE = (
    "`tasks` gives each run its own `instructions` and `at` or `in_minutes`, in a `create`: leave `repeats`, `at`, "
    "`in_minutes`, and `instructions` out beside it."
)
SCHEDULED_ONLY = (
    "A scheduled run makes no task and changes none: it may list them, and pause or remove its own. Say in your last "
    "line what you would change."
)
SCHEDULED_POSTED = (
    "This run has already used its one post to that social, so it may be up even where an answer was lost. Do not "
    "post it again; say what happened."
)
# What a subagent is told of a tool kept from it (`Agent.held`)
HELD_CALL = "Only the agent itself can use {name}. Put what you need from the person in your report."


def schedule_asks(task: dict[str, Any] | None, fields: dict[str, Any], after: dict[str, Any]) -> bool:
    """Whether setting up or changing a task asks the person: it then posts, makes video, or repeats, and what it does or when changes.

    What it does is its instructions and what it may do unasked. When counts
    as much, since a tighter rhythm is more posts, and more spent, than the
    person agreed to. A plain task that runs once asks nothing. What the
    person's standing permission to post already covers is taken off this
    (`Agent.schedule_covered`).
    """
    if not (after["may_post"] or after["may_make_video"] or after["repeats"]):
        return False
    if task is None or fields.keys() & {"run_at", "repeats", "timezone"}:
        return True
    return (
        ("instructions" in fields and str(fields["instructions"]).strip() != task["instructions"])
        or set(after["may_post"]) != set(task["may_post"])
        or after["may_make_video"] != task["may_make_video"]
    )


def schedule_summary(turn: Turn, arguments: dict[str, Any]) -> str:
    """What an approval card says a task does, as the agent wrote it for the person.

    Words made for a machine (`schedule.MACHINE_WORDS`), in it or in the
    title, are sent back once a turn to be said plainly. The second time they
    stand, since a person whose work is with such things may be told of them
    by name.

    Raises:
        Refused: 400 without a summary, for one that is too long, and once for one that is not plain.
    """
    summary = " ".join(str(arguments.get("summary") or "").split())
    if not summary:
        raise Refused(400, SUMMARY_NEEDED)
    if len(summary) > schedule.SUMMARY_CHARACTERS:
        raise Refused(400, f"`summary` is at most {schedule.SUMMARY_CHARACTERS} characters. {SUMMARY_NEEDED}")
    technical = list(dict.fromkeys(schedule.MACHINE_WORDS.findall(f"{arguments.get('title') or ''} {summary}")))
    if technical and not turn.asked_plain:
        turn.asked_plain = True
        raise Refused(400, f"Leave out {', '.join(technical[:5])} from `title` and `summary`. {SUMMARY_NEEDED}")
    return summary


def schedule_single(arguments: Mapping[str, Any]) -> bool:
    """Whether a `create` makes one run alone, by itself or as the only one of its `tasks`."""
    series = arguments.get("tasks")
    return not arguments.get("repeats") and not (isinstance(series, list) and len(series) > 1)


class ScheduleTools:
    """Tasks that run by themselves, and their approvals."""

    def person_zone(self, turn: Turn) -> ZoneInfo | None:
        """The time zone the person's page last reported (`Sessions.note_presence`), or none where none is known."""
        try:
            return schedule.zone_of(self.sessions.profile_row(turn.user.id).get("timezone"))
        except ValueError:
            return None

    def schedule_state(self, turn: Turn) -> list[str]:
        """The state's lines on time: the date and time now in the person's zone, and the project's scheduled tasks.

        The tasks are the active and paused ones, soonest first, each with its
        id, next run, and status. Nothing is said of them where there are none,
        where the deployment runs none, or where they cannot be read, as on a
        database without their tables.
        """
        now = self.sessions.clock()
        zone = self.person_zone(turn)
        there = now.astimezone(zone or timezone.utc)
        named = zone.key if zone else "UTC; the person's time zone is not known"
        lines = [f"Now: {schedule.DAY_NAMES[there.weekday()]} {there:%Y-%m-%d %H:%M} ({named})"]
        if not turn.config.schedule:
            return lines
        try:
            with schedule.stored(self.sessions):
                rows = self.store.rows(
                    "scheduled_tasks", user_id=f"eq.{turn.user.id}", project_id=f"eq.{turn.project_id}",
                    status="in.(active,paused)", order="next_run_at.asc", limit=str(TASKS_LISTED),
                )
        except (Refused, httpx.HTTPError):
            return lines
        if not rows:
            return lines
        tasks = []
        for row in rows:
            due = row["next_run_at"]
            upcoming = f"next {schedule.when_text(datetime.fromisoformat(due), zone or row['timezone'], now)}" if due else "no next run"
            rhythm = f"; {schedule.repeats_text(row['repeats'])} ({row['timezone']})" if row["repeats"] else ""
            tasks.append(f"- {row['id']}: {json.dumps(row['title'])}, {row['status']}, {upcoming}{rhythm}")
        return [*lines, "Scheduled tasks (`schedule`):", *tasks]

    def schedule_covered(self, turn: Turn, task: Mapping[str, Any], once: bool) -> bool:
        """Whether the person's standing "always" for posting already covers this, so that no card is shown.

        It covers what runs `once` (a task at a set time, or one run now) that
        posts and makes no video, read from the project's permissions as they
        are now.
        """
        if not once or not task["may_post"] or task["may_make_video"]:
            return False
        project = self.store.rows("projects", id=f"eq.{turn.project_id}")
        return bool(project) and project[0]["permissions"].get("social_post") == ALWAYS

    def schedule_would_ask(self, turn: Turn, arguments: Mapping[str, Any]) -> bool:
        """Whether a `create` would show a card, as far as its input alone says."""
        once = arguments.get("tasks") is not None or not arguments.get("repeats")
        task = {"may_post": arguments.get("may_post") or [], "may_make_video": bool(arguments.get("may_make_video"))}
        asks = bool(task["may_post"] or task["may_make_video"] or not once)
        return asks and not self.schedule_covered(turn, task, once)

    def schedule_second_card(self, turn: Turn, arguments: dict[str, Any]) -> bool:
        """Whether a `create` of one run that would show a card must not, since a series of them is asked about once.

        It must not where the reply that makes it holds another that would show
        one, or where such a card was shown in this turn and the person has
        written nothing since. One run given as `tasks` is held back for the
        first reason alone, so the model always has a way on. A series is never
        held back, and neither is a task that `repeats`, which is a flow of its
        own.
        """
        if not schedule_single(arguments):
            return False
        key = call_key(arguments)
        step = next(
            (creates for creates in reversed(turn.step_creates.values()) if any(call_key(one) == key for one in creates)), []
        )
        if sum(schedule_single(one) and self.schedule_would_ask(turn, one) for one in step) > 1:
            return True
        if arguments.get("tasks") is not None:
            return False
        return turn.create_carded is not None and len(turn.queued(turn.opening_id)) <= turn.create_carded

    def schedule_approved(self, turn: Turn, arguments: dict[str, Any], agent_id: str | None) -> tuple[bool, str]:
        """Whether a `schedule` call may run, asking the person where it sets up or changes what runs unasked.

        `create` and `update` ask as `schedule_asks` says, and `run_now` and
        `resume` where the task posts or makes video, since it then acts
        again. None asks where the person's standing permission to post covers
        it (`schedule_covered`): a task at a set time that only posts, or a
        post run now. A `create` with `tasks` is asked about once for all of
        them, and a card for each run in its place is refused
        (`schedule_second_card`). Everything is checked before the person is
        asked, and the checked fields, times resolved, are kept for the call,
        so what they approve is what is saved.
        The card says what the task does in the agent's `summary`
        (`schedule_summary`), beside what the task itself says of when it runs
        and what it may do. A scheduled run may only list, and pause or remove
        its own task.
        """
        if self.held(turn, "schedule", agent_id):
            return False, HELD_CALL.format(name="schedule")
        action = arguments.get("action")
        if turn.scheduled is not None:
            own = arguments.get("task") == turn.scheduled["task_id"]
            if action == "list" or (action in ("pause", "remove") and own):
                return True, ""
            return False, SCHEDULED_ONLY
        if action not in ("create", "update", "run_now", "resume"):
            return True, ""
        fields: dict[str, Any] = {}
        series: list[dict[str, Any]] | None = None
        try:
            if action in ("run_now", "resume"):
                task = after = self.schedule_task(turn, str(arguments.get("task") or ""))
                asks = bool(task["may_post"] or task["may_make_video"])
                once = action == "run_now" or not task["repeats"]
            elif action == "create" and arguments.get("tasks") is not None:
                series, after = self.schedule_series(turn, arguments)
                task = None
                asks = bool(after["may_post"] or after["may_make_video"])
                once = True
            else:
                fields, task, after = self.schedule_checked(turn, arguments)
                asks = schedule_asks(task, fields, after)
                once = not after["repeats"]
            asks = asks and not self.schedule_covered(turn, after, once)
            if asks and action == "create" and self.schedule_second_card(turn, arguments):
                return False, ONE_CARD
            summary = schedule_summary(turn, arguments) if asks else ""
        except Refused as refused:
            return False, refused.message
        if fields or series:
            turn.checked_schedules[call_key(arguments)] = series or fields
        if not asks:
            return True, ""
        after = {**after, "user_id": turn.user.id, "project_id": turn.project_id}
        runs = None
        if series is not None:
            following = datetime.fromisoformat(series[0]["run_at"])
            runs = [{"title": one["title"], "next_run_at": one["run_at"], "instructions": one["instructions"]} for one in series]
        else:
            following = None if action == "run_now" else self.schedule_next(task, fields, after, action == "resume")
        shown = schedule.asked(self.sessions, str(action), summary, after, following, runs)
        detail = self.schedule_detail(turn, shown, following)
        return self.wait_for_approval(turn, "schedule", arguments, agent_id, detail, False, shown)

    def schedule_task(self, turn: Turn, task_id: str) -> dict[str, Any]:
        """The task of this id in the turn's project.

        Raises:
            Refused: 400 without an id, 404 where the project has none of that id, 503 without the migration.
        """
        if not task_id:
            raise Refused(400, "Name the task by its id, which the state and `list` give.")
        with schedule.stored(self.sessions):
            task = schedule.owned_task(self.sessions, turn.user, task_id)
        if task["project_id"] != turn.project_id:
            raise Refused(404, "No such task in this project.")
        return task

    def schedule_checked(
        self, turn: Turn, arguments: dict[str, Any]
    ) -> tuple[dict[str, Any], dict[str, Any] | None, dict[str, Any]]:
        """A `create` or `update` call checked whole: the fields `schedule` takes, the task it changes, and the task as it would be.

        `at` and `in_minutes` are resolved here to the `run_at` that is saved.

        Raises:
            Refused: 400 with what is wrong, 404 for a task that is none of the project's, 409 at the cap, 503 where
                tasks are off or not migrated.
        """
        schedule.switched_on(self.sessions)
        creating = arguments.get("action") == "create"
        if arguments.get("tasks") is not None:
            raise Refused(400, SERIES_ALONE)
        task = None if creating else self.schedule_task(turn, str(arguments.get("task") or ""))
        whens = [key for key in ("at", "in_minutes", "repeats") if arguments.get(key) not in (None, "")]
        if len(whens) > 1:
            raise Refused(400, "Say when by one of `at`, `in_minutes`, or `repeats`.")
        fields = {
            key: arguments[key] for key in ("title", "instructions", "repeats", "may_post", "may_make_video")
            if arguments.get(key) is not None
        }
        if creating and not str(fields.get("instructions") or "").strip():
            raise Refused(400, "Say what the task should do, in `instructions`.")
        if creating and not whens:
            raise Refused(400, "Say when it runs, by `at`, `in_minutes`, or `repeats`.")
        zone = self.schedule_zone(turn, arguments, task)
        now = self.sessions.clock()
        self.schedule_timed(fields, arguments, now)
        if creating or arguments.get("timezone"):
            fields["timezone"] = zone.key
        with schedule.stored(self.sessions):
            written = schedule.read_fields(self.sessions, turn.user, turn.project_id, fields, zone, now)
            if written.get("run_at"):
                fields["run_at"] = written["run_at"]
            if not creating and not written and zone.key == task["timezone"]:
                raise Refused(400, "Say what to change.")
            revived = task is not None and task["status"] == "done" and ("run_at" in written or "repeats" in written)
            if creating or revived:
                schedule.room_for(self.sessions, turn.user.id)
        before = task or {"may_post": [], "may_make_video": False, "repeats": None}
        return fields, task, {**before, **written, "timezone": zone.key}

    def schedule_zone(self, turn: Turn, arguments: Mapping[str, Any], task: dict[str, Any] | None) -> ZoneInfo:
        """The time zone a call's times are read in: the one it names, else the task's, else the person's.

        Raises:
            Refused: 400 where none is known, or the name is no zone.
        """
        named = arguments.get("timezone") or (task and task["timezone"]) or getattr(self.person_zone(turn), "key", None)
        if not named:
            raise Refused(400, NO_ZONE)
        try:
            return schedule.zone_of(named)
        except ValueError as wrong:
            raise Refused(400, str(wrong)) from None

    @staticmethod
    def schedule_timed(fields: dict[str, Any], given: Mapping[str, Any], now: datetime) -> None:
        """Put the `run_at` that a call's `in_minutes` or `at` says into `fields`, where it gives one.

        Raises:
            Refused: 400 for an `at` that is not a local date and time.
        """
        if given.get("in_minutes") not in (None, ""):
            fields["run_at"] = (now + timedelta(minutes=given["in_minutes"])).isoformat(timespec="seconds")
        elif given.get("at") not in (None, ""):
            if not LOCAL_TIME.fullmatch(str(given["at"])):
                raise Refused(400, "Give `at` as a local date and time, YYYY-MM-DDTHH:MM.")
            fields["run_at"] = given["at"]

    def schedule_series(self, turn: Turn, arguments: Mapping[str, Any]) -> tuple[list[dict[str, Any]], dict[str, Any]]:
        """A `create` with `tasks` checked whole: the fields of each task in order of time, and what the card says they share.

        The shared part is the series' name, time zone, and what every run may
        do; its `repeats` is none.

        Raises:
            Refused: 400 with what is wrong, naming the item by its place in the call, 409 where they do not fit under
                the cap, 503 where tasks are off or not migrated.
        """
        schedule.switched_on(self.sessions)
        if any(arguments.get(key) not in (None, "") for key in ("repeats", "at", "in_minutes", "instructions")):
            raise Refused(400, SERIES_ALONE)
        items = arguments["tasks"]
        if not isinstance(items, list) or not 1 <= len(items) <= schedule.ACTIVE_MOST:
            raise Refused(400, f"`tasks` takes 1 to {schedule.ACTIVE_MOST} runs.")
        zone = self.schedule_zone(turn, arguments, None)
        now = self.sessions.clock()
        shared = {key: arguments[key] for key in ("may_post", "may_make_video") if arguments.get(key) is not None}
        with schedule.stored(self.sessions):
            common = schedule.read_fields(
                self.sessions, turn.user, turn.project_id, {"title": arguments.get("title"), **shared}, zone, now
            )
        series: list[dict[str, Any]] = []
        seen: set[tuple[str, str]] = set()
        for number, item in enumerate(items, 1):
            try:
                fields = self.schedule_item(turn, item, shared, zone, now)
                key = (fields["title"], fields["run_at"])
                if key in seen:
                    raise Refused(400, "It has the same title and time as one before it.")
            except Refused as refused:
                raise Refused(refused.status, f"Task {number}: {refused.message}") from None
            seen.add(key)
            series.append(fields)
        with schedule.stored(self.sessions):
            schedule.room_for(self.sessions, turn.user.id, len(series))
        series.sort(key=lambda fields: datetime.fromisoformat(fields["run_at"]))
        return series, {
            "title": common.get("title", ""), "instructions": "", "repeats": None, "timezone": zone.key,
            "may_post": common.get("may_post", []), "may_make_video": common.get("may_make_video", False),
        }

    def schedule_item(
        self, turn: Turn, item: Any, shared: dict[str, Any], zone: ZoneInfo, now: datetime
    ) -> dict[str, Any]:
        """One run of a `tasks` list as `schedule.create` takes it, with its title and its `run_at` resolved.

        Raises:
            Refused: 400 with what is wrong.
        """
        if not isinstance(item, dict) or not str(item.get("instructions") or "").strip():
            raise Refused(400, "Say what it should do, in `instructions`.")
        if len([key for key in ("at", "in_minutes") if item.get(key) not in (None, "")]) != 1:
            raise Refused(400, "Say when it runs, by one of `at` and `in_minutes`.")
        fields = {"instructions": item["instructions"], "title": item.get("title"), "timezone": zone.key, **shared}
        self.schedule_timed(fields, item, now)
        with schedule.stored(self.sessions):
            written = schedule.read_fields(self.sessions, turn.user, turn.project_id, fields, zone, now)
        fields["run_at"] = written["run_at"]
        fields["title"] = written.get("title") or schedule.first_line(written["instructions"])
        return fields

    def schedule_next(
        self, task: dict[str, Any] | None, fields: dict[str, Any], after: dict[str, Any], resuming: bool
    ) -> datetime | None:
        """When a checked task runs next once it is saved, or none for a change of one that stays paused."""
        if task is not None and task["status"] == "paused" and not resuming:
            return None
        if not after["repeats"]:
            return datetime.fromisoformat(after["run_at"])
        now = self.sessions.clock()
        if task is None or "repeats" in fields:
            return schedule.next_time(after["repeats"], after["timezone"], now)
        if task["next_run_at"] and "timezone" not in fields:
            return datetime.fromisoformat(task["next_run_at"])
        return schedule.upcoming(after["repeats"], after["timezone"], datetime.fromisoformat(after["run_at"]), now)

    def schedule_detail(self, turn: Turn, shown: dict[str, Any], following: datetime | None) -> str:
        """An approval's `detail` for a task (`schedule.asked`): what it does, when it runs, and what it may do with nobody asked."""
        rhythm = shown["repeats_text"] or "Once"
        if shown["action"] == "run_now":
            when = "Runs now, once more than its schedule."
        elif following is None:
            when = f"{rhythm}, when it is resumed."
        elif runs := shown.get("runs"):
            now = self.sessions.clock()
            first, last = (
                schedule.when_text(datetime.fromisoformat(run["next_run_at"]), shown["timezone"], now)
                for run in (runs[0], runs[-1])
            )
            when = (
                f"Once, {first} ({shown['timezone']})." if len(runs) == 1
                else f"{len(runs)} runs, each once: first {first}, last {last} ({shown['timezone']})."
            )
        elif shown.get("varies"):
            when = f"{rhythm} ({shown['timezone']})."
        else:
            named = schedule.when_text(following, shown["timezone"], self.sessions.clock())
            when = f"{rhythm}, {'next ' if shown['repeats_text'] else ''}{named} ({shown['timezone']})."
        return f"{shown['summary']} {when} {self.schedule_grants(turn, shown)}".strip()

    def schedule_grants(self, turn: Turn, task: dict[str, Any]) -> str:
        """What a task (`schedule.asked`) may do with nobody asked, in sentences for the person."""
        said = []
        if task["may_post"]:
            posted = ", ".join(self.social_title(turn, one["id"]) for one in task["may_post"])
            said.append(f"Posts to {posted} without asking, at most once a run.")
        if task["may_make_video"]:
            said.append("Makes video without showing you a take first.")
        return " ".join(said)

    def tool_schedule(
        self,
        turn: Turn,
        action: str,
        task: str = "",
        **given: Any,
    ) -> Result:
        """Set up, change, run, remove, or list the project's scheduled tasks (`schedule.py`).

        `create` and `update` save the fields `schedule_approved` checked,
        where it did; the rest of the call's input is read by `schedule_checked`,
        or `schedule_series` for a `create` with `tasks`.

        Raises:
            Refused: as `schedule_checked`, `schedule_series`, `schedule_task`, `schedule_saved`, and `schedule`'s own
                functions do.
        """
        sessions, user = self.sessions, turn.user
        if action == "list":
            return self.schedule_listed(turn)
        if action in ("create", "update"):
            arguments = {"action": action, **({"task": task} if task else {}), **given}
            fields = turn.checked_schedules.pop(call_key(arguments), None)
            if action == "create" and arguments.get("tasks") is not None:
                return self.schedule_saved(
                    turn, fields if isinstance(fields, list) else self.schedule_series(turn, arguments)[0]
                )
            if fields is None:
                fields = self.schedule_checked(turn, arguments)[0]
            elif "run_at" in fields:
                # A time that went by while the person read the card is now: they said yes to it
                fields["run_at"] = max(fields["run_at"], sessions.clock().isoformat(), key=datetime.fromisoformat)
            if action == "create":
                view = schedule.create(sessions, user, turn.project_id, fields, "agent")
            else:
                view = schedule.change(sessions, user, self.schedule_task(turn, task)["id"], fields, "agent")
        else:
            current = self.schedule_task(turn, task)
            if action == "remove":
                schedule.remove(sessions, user, current["id"])
                return Result(f"Removed the task {json.dumps(current['title'])} and its history.", "Removed the task")
            if action == "run_now":
                view = schedule.run_now(sessions, user, current["id"])
                when = "It is running now." if view["running"] else "It is due now, and starts once this turn ends."
                return Result(json.dumps({"task": view["id"], "title": view["title"], "note": when}), "Set to run now")
            status = "paused" if action == "pause" else "active"
            view = schedule.change(sessions, user, current["id"], {"status": status}, "agent")
        answer = self.schedule_said(view)
        summary = f"Scheduled: {answer['next']}" if view["status"] == "active" and view["next_run_at"] else f"Task {view['status']}"
        return Result(json.dumps(answer), summary)

    def schedule_saved(self, turn: Turn, series: list[dict[str, Any]]) -> Result:
        """Save a series' tasks in order of time, and say when each runs.

        Raises:
            Refused: with which were made and which were not, where one could not be saved.
        """
        made: list[dict[str, Any]] = []
        for number, fields in enumerate(series):
            # A time that went by while the person read the card is now: they said yes to it
            run_at = max(fields["run_at"], self.sessions.clock().isoformat(), key=datetime.fromisoformat)
            try:
                made.append(
                    schedule.create(self.sessions, turn.user, turn.project_id, {**fields, "run_at": run_at}, "agent")
                )
            except (Refused, httpx.HTTPError) as error:
                why = error.message if isinstance(error, Refused) else "The database did not answer."
                now = self.sessions.clock()
                saved, lost = (
                    "; ".join(
                        f"{json.dumps(one['title'])} "
                        f"({schedule.when_text(datetime.fromisoformat(one[key]), one['timezone'], now)})"
                        for one in some
                    ) or "none"
                    for some, key in ((made, "next_run_at"), (series[number:], "run_at"))
                )
                status = error.status if isinstance(error, Refused) else 502
                raise Refused(status, f"{why} Made: {saved}. Not made: {lost}.") from None
        said = [self.schedule_said(view) for view in made]
        answer = {
            "tasks": [{key: one[key] for key in ("task", "title", "next")} for one in said],
            "timezone": said[0]["timezone"], "may_post": said[0]["may_post"], "may_make_video": said[0]["may_make_video"],
        }
        return Result(json.dumps(answer), f"Scheduled {len(made)} {'task' if len(made) == 1 else 'tasks'}")

    def schedule_said(self, view: dict[str, Any]) -> dict[str, Any]:
        """A task as the model is told it, its next run in words."""
        now = self.sessions.clock()
        due = view["next_run_at"]
        said = {
            "task": view["id"], "title": view["title"], "status": view["status"],
            "repeats": view["repeats_text"], "timezone": view["timezone"],
            "next": schedule.when_text(datetime.fromisoformat(due), view["timezone"], now) if due else None,
            "may_post": [one["id"] for one in view["may_post"]], "may_make_video": view["may_make_video"],
        }
        run = view["last_run"]
        if run:
            said["last_run"] = {key: run[key] for key in ("status", "due_at", "said", "reason")}
        return said

    def schedule_listed(self, turn: Turn) -> Result:
        """The project's tasks, each with its last run."""
        listed = schedule.listing(self.sessions, turn.user, turn.project_id)
        answer = {
            "tasks": [{**self.schedule_said(view), "instructions": view["instructions"]} for view in listed["tasks"]],
            "active_in_account": listed["active"], "most": listed["most"],
        }
        return Result(json.dumps(answer), f"{len(answer['tasks'])} scheduled tasks")

    def scheduled_claim(self, turn: Turn, social_id: str) -> None:
        """Take a scheduled run's one post to a social just before it is sent, so no second worker repeats it.

        Raises:
            Refused: 409 where the run has used it.
        """
        if turn.scheduled is None:
            return
        if not self.store.rpc("moody_scheduled_post", p_run=turn.scheduled["run_id"], p_social=social_id):
            raise Refused(409, SCHEDULED_POSTED)
