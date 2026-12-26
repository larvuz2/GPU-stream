# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Scheduled tasks on the fake store: their times, their bounds, what a round starts, and what a run comes to.

The turns are recorded and not run (`jobs.agent` is unset), so a test writes a turn's events itself and ends it, and
it moves a task's stored times into the past rather than the clock.
"""

from __future__ import annotations

import dataclasses
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from typing import Any
from zoneinfo import ZoneInfo

import pytest

import away
import mail
import schedule
from test_api import ALICE, BOB, auth, new_project, studio  # noqa: F401
from test_mail import RESEND_KEY, ScriptedResend

NEW_YORK = "America/New_York"
LISBON = "Europe/Lisbon"
HOURLY = {"every": "hour", "interval": 3}


def utc(text: str) -> datetime:
    """A time written without its offset, in UTC."""
    return datetime.fromisoformat(text).replace(tzinfo=timezone.utc)


def now() -> datetime:
    return datetime.now(timezone.utc)


def ahead(**given: float) -> str:
    return (now() + timedelta(**given)).isoformat()


@pytest.fixture
def plain(studio: SimpleNamespace) -> SimpleNamespace:  # noqa: F811
    """The Studio with turns recorded and never run, Alice's project in it."""
    studio.jobs.agent = None
    studio.project = new_project(studio.client)["id"]
    return studio


def post(there: SimpleNamespace, token: str = "alice-token", project: str | None = None, **fields: Any) -> Any:
    body = {"instructions": "Post the teaser", "timezone": LISBON, **fields}
    if "run_at" not in body and "repeats" not in body:
        body["run_at"] = ahead(hours=2)
    return there.client.post(f"/v1/projects/{project or there.project}/schedule", headers=auth(token), json=body)


def task(there: SimpleNamespace, **fields: Any) -> dict[str, Any]:
    response = post(there, **fields)
    assert response.status_code == 200, response.text
    return response.json()


def row(there: SimpleNamespace, task_id: str) -> dict[str, Any]:
    return there.store.tables["scheduled_tasks"][task_id]


def due(there: SimpleNamespace, task_id: str, **ago: float) -> None:
    """Move a task's next slot into the past."""
    stored = row(there, task_id)
    slot = (now() - timedelta(**(ago or {"minutes": 1}))).isoformat()
    stored["next_run_at"] = slot
    if stored["repeats"]:
        stored["run_at"] = slot


def runs(there: SimpleNamespace) -> list[dict[str, Any]]:
    return list(there.store.tables["scheduled_runs"].values())


def logged(there: SimpleNamespace, kind: str, project: str | None = None) -> list[dict[str, Any]]:
    events = sorted(there.store.tables["project_events"].values(), key=lambda e: e["id"])
    return [e for e in events if e["kind"] == kind and e["project_id"] == (project or there.project)]


def actions(there: SimpleNamespace) -> list[str]:
    return [e["data"]["action"] for e in logged(there, "schedule")]


def end(there: SimpleNamespace, run: dict[str, Any], *events: tuple[str, dict[str, Any]]) -> dict[str, Any]:
    """Write a run's turn these events, end it, and finish the run; returns the run as it then is."""
    for kind, data in events:
        there.sessions.add_event(run["project_id"], run["turn_id"], kind, data)
    there.sessions.store.rpc("moody_end_turn", p_project=run["project_id"], p_turn=run["turn_id"])
    schedule.finish(there.sessions, run["id"])
    return there.store.tables["scheduled_runs"][run["id"]]


def started(there: SimpleNamespace, **fields: Any) -> tuple[dict[str, Any], dict[str, Any]]:
    """A task with its slot just claimed: the task and its run."""
    made = task(there, **fields)
    due(there, made["id"])
    assert schedule.claim(there.sessions) == 1
    return row(there, made["id"]), runs(there)[-1]


DONE = ("text", {"text": "Posted it."})


# Times


@pytest.mark.parametrize("repeats, zone, after, expected", [
    ({"every": "day", "at": "09:00"}, NEW_YORK, "2027-03-13T15:00", "2027-03-14T13:00"),
    # The clocks skip 02:30, so it runs at the next time there is, then as usual
    ({"every": "day", "at": "02:30"}, NEW_YORK, "2027-03-14T00:00", "2027-03-14T07:00"),
    ({"every": "day", "at": "02:30"}, NEW_YORK, "2027-03-14T07:00", "2027-03-15T06:30"),
    # They read 01:30 twice, and it runs once, the first time
    ({"every": "day", "at": "01:30"}, NEW_YORK, "2027-11-07T00:00", "2027-11-07T05:30"),
    ({"every": "day", "at": "01:30"}, NEW_YORK, "2027-11-07T05:30", "2027-11-08T06:30"),
    ({"every": "day", "at": "01:30"}, LISBON, "2027-03-28T00:00", "2027-03-28T01:00"),
    ({"every": "day", "at": "01:30"}, LISBON, "2027-10-31T00:30", "2027-11-01T01:30"),
    ({"every": "week", "days": ["mon", "thu"], "at": "09:00"}, LISBON, "2027-01-04T09:00", "2027-01-07T09:00"),
    ({"every": "month", "day": 31, "at": "09:00"}, LISBON, "2027-01-31T09:00", "2027-02-28T09:00"),
    ({"every": "month", "day": 31, "at": "09:00"}, LISBON, "2027-02-28T09:00", "2027-03-31T08:00"),
    ({"every": "month", "day": 30, "at": "09:00"}, LISBON, "2028-01-30T09:00", "2028-02-29T09:00"),
])
def test_the_next_time_keeps_the_zones_clock(repeats, zone, after, expected):
    assert schedule.next_time(repeats, zone, utc(after)) == utc(expected)


def test_an_hourly_task_keeps_its_minute_however_late_it_is_read():
    anchor = utc("2027-01-01T10:17")
    assert schedule.upcoming(HOURLY, LISBON, anchor, utc("2027-01-01T16:20")) == utc("2027-01-01T19:17")
    assert schedule.upcoming(HOURLY, LISBON, anchor, utc("2027-01-01T16:17")) == utc("2027-01-01T19:17")
    assert schedule.latest_slot(HOURLY, LISBON, anchor, utc("2027-01-01T17:00")) == utc("2027-01-01T16:17")


@pytest.mark.parametrize("value, words", [
    ({"every": "hour"}, "Every hour"),
    ({"every": "hour", "interval": 6}, "Every 6 hours"),
    ({"every": "day", "at": "9:00"}, "Every day at 09:00"),
    ({"every": "week", "days": ["thu", "mon", "mon"], "at": "09:00"}, "Mondays and Thursdays at 09:00"),
    ({"every": "week", "days": ["mon", "wed", "fri"], "at": "18:30"}, "Mondays, Wednesdays, and Fridays at 18:30"),
    ({"every": "month", "day": 22, "at": "09:00"}, "The 22nd of every month at 09:00"),
])
def test_repeats_are_read_into_one_shape_and_said_in_words(value, words):
    assert schedule.repeats_text(schedule.read_repeats(value)) == words


@pytest.mark.parametrize("value", [
    None, {"every": "minute"}, {"every": "hour", "interval": 0}, {"every": "hour", "interval": 25},
    {"every": "day"}, {"every": "day", "at": "25:00"}, {"every": "week", "days": [], "at": "09:00"},
    {"every": "week", "days": ["monday"], "at": "09:00"}, {"every": "month", "day": 32, "at": "09:00"},
])
def test_repeats_that_cannot_be_are_refused_with_a_sentence(value):
    with pytest.raises(ValueError, match=r"\.$"):
        schedule.read_repeats(value)


def test_a_time_is_said_by_the_day_in_the_persons_zone():
    moment = utc("2027-01-04T09:00")
    assert schedule.when_text(moment, LISBON, utc("2027-01-04T01:00")) == "today at 09:00"
    assert schedule.when_text(moment, LISBON, utc("2027-01-03T23:00")) == "tomorrow at 09:00"
    assert schedule.when_text(moment, LISBON, utc("2026-12-30T12:00")) == "Monday 4 January 2027 at 09:00"
    assert schedule.when_text(moment, LISBON, utc("2027-01-01T12:00")) == "Monday 4 January at 09:00"


# Setting tasks up


def test_a_task_is_made_listed_and_said_in_the_conversation(plain):
    made = task(plain, repeats={"every": "week", "days": ["mon"], "at": "09:00"}, instructions="Cut last week's clips\nThen post")
    assert made["title"] == "Cut last week's clips" and made["status"] == "active" and made["made_by"] == "person"
    assert made["repeats_text"] == "Mondays at 09:00" and made["running"] is False and made["last_run"] is None
    assert datetime.fromisoformat(made["next_run_at"]).astimezone(ZoneInfo(LISBON)).strftime("%a %H:%M") == "Mon 09:00"
    listed = plain.client.get("/v1/schedule", headers=auth("alice-token")).json()
    assert [t["id"] for t in listed["tasks"]] == [made["id"]] and listed["active"] == 1 and listed["most"] == 20
    assert actions(plain) == ["created"] and logged(plain, "schedule")[0]["turn_id"] is None
    assert plain.client.get("/v1/health").json()["schedule"] is True


def test_a_wall_clock_time_is_read_in_the_tasks_zone(plain):
    day = (now() + timedelta(days=30)).date().isoformat()
    made = task(plain, run_at=f"{day}T09:00", timezone=NEW_YORK)
    assert datetime.fromisoformat(made["next_run_at"]).astimezone(ZoneInfo(NEW_YORK)).strftime("%H:%M") == "09:00"
    assert made["repeats"] is None and made["repeats_text"] is None


@pytest.mark.parametrize("fields", [
    {"instructions": " "}, {"instructions": "x" * 4001}, {"title": "x" * 81}, {"timezone": "Mars/Olympus"},
    {"run_at": "2020-01-01T09:00"}, {"run_at": "soon"}, {"run_at": "2040-01-01T09:00"},
    {"run_at": "2027-01-01T09:00", "repeats": {"every": "hour"}}, {"repeats": {"every": "minute"}},
    {"may_post": ["00000000-0000-0000-0000-000000000009"]},
])
def test_what_is_wrong_is_named_with_a_400(plain, fields):
    response = post(plain, **fields)
    assert response.status_code == 400, response.text
    assert not plain.store.tables["scheduled_tasks"]


def test_an_account_has_at_most_twenty_active_tasks(plain):
    first = task(plain)
    for _ in range(19):
        task(plain)
    assert post(plain).status_code == 409
    paused = plain.client.patch(f"/v1/schedule/{first['id']}", headers=auth("alice-token"), json={"status": "paused"})
    assert paused.status_code == 200 and post(plain).status_code == 200
    resumed = plain.client.patch(f"/v1/schedule/{first['id']}", headers=auth("alice-token"), json={"status": "active"})
    assert resumed.status_code == 409


def test_another_persons_task_and_project_are_not_there(plain):
    made = task(plain)
    bob = auth("bob-token")
    assert plain.client.get("/v1/schedule", headers=bob).json()["tasks"] == []
    assert plain.client.get(f"/v1/schedule?project={plain.project}", headers=bob).status_code == 404
    assert post(plain, "bob-token").status_code == 404
    assert plain.client.patch(f"/v1/schedule/{made['id']}", headers=bob, json={"title": "Mine"}).status_code == 404
    assert plain.client.post(f"/v1/schedule/{made['id']}/run", headers=bob).status_code == 404
    assert plain.client.get(f"/v1/schedule/{made['id']}/runs", headers=bob).status_code == 404
    assert plain.client.delete(f"/v1/schedule/{made['id']}", headers=bob).status_code == 404
    assert plain.client.delete("/v1/schedule/not-an-id", headers=bob).status_code == 404
    assert made["id"] in plain.store.tables["scheduled_tasks"]
    assert BOB.id != ALICE.id


def test_a_task_is_changed_paused_resumed_and_removed(plain):
    made = task(plain, repeats={"every": "day", "at": "09:00"})
    path, alice = f"/v1/schedule/{made['id']}", auth("alice-token")
    changed = plain.client.patch(path, headers=alice, json={"title": "Morning", "repeats": {"every": "hour", "interval": 2}}).json()
    assert changed["title"] == "Morning" and changed["repeats_text"] == "Every 2 hours"
    paused = plain.client.patch(path, headers=alice, json={"status": "paused"}).json()
    assert (paused["status"], paused["paused_reason"], paused["next_run_at"]) == ("paused", "person", None)
    resumed = plain.client.patch(path, headers=alice, json={"status": "active"}).json()
    assert resumed["status"] == "active" and resumed["paused_reason"] is None and resumed["next_run_at"]
    assert plain.client.delete(path, headers=alice).json() == {"deleted": True}
    assert not plain.store.tables["scheduled_tasks"]
    assert actions(plain) == ["created", "changed", "paused", "resumed", "removed"]


def test_a_one_off_paused_past_its_time_needs_a_new_one(plain):
    made = task(plain)
    path, alice = f"/v1/schedule/{made['id']}", auth("alice-token")
    plain.client.patch(path, headers=alice, json={"status": "paused"})
    row(plain, made["id"])["run_at"] = ahead(hours=-1)
    assert plain.client.patch(path, headers=alice, json={"status": "active"}).status_code == 400
    again = plain.client.patch(path, headers=alice, json={"status": "active", "run_at": ahead(hours=1)})
    assert again.status_code == 200 and again.json()["status"] == "active"


# A round


def test_a_due_task_starts_one_turn_that_holds_its_instructions(plain):
    made, run = started(plain, may_make_video=True)
    assert plain.jobs.turns == [(plain.project, run["turn_id"])] and made["status"] == "done" and made["next_run_at"] is None
    (opening,) = logged(plain, "user_message")
    assert opening["turn_id"] == run["turn_id"] and opening["data"]["text"] == "Post the teaser"
    assert opening["data"]["scheduled"] == {
        "task_id": made["id"], "run_id": run["id"], "title": "Post the teaser", "due_at": run["due_at"], "timezone": made["timezone"], "may_post": [],
        "may_make_video": True,
    }
    assert actions(plain) == ["created", "started"] and schedule.claim(plain.sessions) == 0
    listed = plain.client.get("/v1/schedule", headers=auth("alice-token")).json()
    assert listed["tasks"][0]["running"] is True and listed["runs"][0]["status"] == "running"


def test_a_scheduled_message_is_not_the_persons_words(plain):
    started(plain)
    assert away.said_by(plain.sessions, ALICE.id, 10) == []
    assert not plain.sessions.person_said(plain.project, "Post the teaser")
    plain.sessions.add_event(plain.project, None, "user_message", {"text": "Post the teaser"})
    assert plain.sessions.person_said(plain.project, "Post the teaser")


def test_a_busy_project_waits_for_its_turn_to_end(plain):
    _, first = started(plain)
    second = task(plain, repeats={"every": "day", "at": "09:00"})
    due(plain, second["id"])
    assert schedule.claim(plain.sessions) == 0 and len(runs(plain)) == 1
    end(plain, first, DONE)
    assert schedule.claim(plain.sessions) == 1 and len(runs(plain)) == 2


def test_a_repeating_task_that_slept_through_slots_runs_once(plain):
    made = task(plain, repeats={"every": "hour", "interval": 1})
    due(plain, made["id"], hours=30, minutes=5)
    assert schedule.claim(plain.sessions) == 0
    (missed,) = runs(plain)
    assert missed["status"] == "missed" and "6 hours" in missed["reason"]
    assert schedule.claim(plain.sessions) == 1 and len(runs(plain)) == 2
    assert datetime.fromisoformat(row(plain, made["id"])["next_run_at"]) > now()
    assert schedule.claim(plain.sessions) == 0


def test_a_one_off_too_late_is_missed_and_mailed_once(plain):
    resend = mailed(plain)
    made = task(plain)
    due(plain, made["id"], hours=7)
    schedule.claim(plain.sessions)
    schedule.claim(plain.sessions)
    assert [r["status"] for r in runs(plain)] == ["missed"] and row(plain, made["id"])["status"] == "done"
    assert [m["subject"] for m in resend.sent] == ["A scheduled task did not go out"]
    assert plain.store.tables["projects"][plain.project]["attention"] == "done"


def test_run_now_starts_at_once_and_waits_for_a_busy_project(plain):
    first, second = task(plain), task(plain, repeats={"every": "day", "at": "09:00"})
    slot = second["next_run_at"]
    alice = auth("alice-token")
    ran = plain.client.post(f"/v1/schedule/{first['id']}/run", headers=alice).json()
    assert ran["running"] is True and len(plain.jobs.turns) == 1
    assert plain.client.post(f"/v1/schedule/{first['id']}/run", headers=alice).status_code == 409
    waits = plain.client.post(f"/v1/schedule/{second['id']}/run", headers=alice).json()
    assert waits["running"] is False and row(plain, second["id"])["asked_at"]
    end(plain, runs(plain)[0], DONE)
    assert schedule.claim(plain.sessions) == 1 and row(plain, second["id"])["asked_at"] is None
    assert datetime.fromisoformat(row(plain, second["id"])["next_run_at"]) == datetime.fromisoformat(slot)


def test_an_account_with_nothing_to_spend_has_its_slot_fail_unless_its_turns_run_on_its_own_key(plain, monkeypatch):
    made = task(plain, repeats={"every": "day", "at": "09:00"})
    plain.store.profiles[ALICE.id]["credits"] = 0
    monkeypatch.setattr(plain.sessions, "spendable", lambda usage: 0)
    due(plain, made["id"])
    assert schedule.claim(plain.sessions) == 0
    assert [(r["status"], r["reason"]) for r in runs(plain)] == [("failed", "You were out of credits, so it did not run.")]
    assert plain.client.post(f"/v1/schedule/{made['id']}/run", headers=auth("alice-token")).status_code == 402
    monkeypatch.setattr(plain.sessions, "runs_on_own_key", lambda profile: True)
    due(plain, made["id"])
    assert schedule.claim(plain.sessions) == 1


def test_three_failures_in_a_row_pause_a_repeating_task_and_mail_once(plain):
    resend = mailed(plain)
    made = task(plain, repeats={"every": "day", "at": "09:00"})
    for _ in range(3):
        due(plain, made["id"])
        assert schedule.claim(plain.sessions) == 1
        end(plain, runs(plain)[-1], ("error", {"message": "The model did not answer."}))
    assert (row(plain, made["id"])["status"], row(plain, made["id"])["paused_reason"]) == ("paused", "failing")
    assert [m["subject"] for m in resend.sent] == ["A scheduled task paused itself"]
    assert actions(plain)[-2:] == ["finished", "paused"]


def test_a_person_not_seen_for_thirty_days_has_repeating_tasks_paused(plain):
    repeating, once = task(plain, repeats={"every": "day", "at": "09:00"}), task(plain)
    long_ago = ahead(days=-31)
    plain.store.profiles[ALICE.id]["last_seen_at"] = long_ago
    for one in (repeating, once):
        row(plain, one["id"])["kept_at"] = long_ago
    schedule.claim(plain.sessions)
    assert (row(plain, repeating["id"])["status"], row(plain, repeating["id"])["paused_reason"]) == ("paused", "unseen")
    assert row(plain, once["id"])["status"] == "active"


def test_one_task_that_cannot_be_taken_does_not_stop_the_others(plain):
    broken = task(plain, repeats={"every": "day", "at": "09:00"})
    other = new_project(plain.client)["id"]
    fine = task(plain, project=other)
    due(plain, broken["id"], minutes=2)
    due(plain, fine["id"])
    row(plain, broken["id"])["timezone"] = "Nowhere/At_All"
    assert schedule.claim(plain.sessions) == 1 and plain.jobs.turns[0][0] == other


def test_a_job_that_cannot_start_is_a_failed_run(plain, monkeypatch):
    made = task(plain)

    def no_job(project_id: str, turn_id: str) -> None:
        raise RuntimeError("no workers")

    monkeypatch.setattr(plain.jobs, "turn", no_job)
    due(plain, made["id"])
    assert schedule.claim(plain.sessions) == 0
    assert [r["status"] for r in runs(plain)] == ["failed"]
    assert plain.store.tables["projects"][plain.project]["turn_id"] is None


def test_a_run_whose_worker_is_gone_is_finished_by_the_round_even_with_tasks_off(plain):
    _, run = started(plain)
    plain.store.tables["projects"][plain.project]["turn_seen_at"] = ahead(seconds=-schedule.DEAD_SECONDS - 5)
    plain.sessions.config = dataclasses.replace(plain.sessions.config, schedule=False)
    assert schedule.claim(plain.sessions) == 0
    assert plain.store.tables["scheduled_runs"][run["id"]]["status"] == "failed"
    assert plain.store.tables["projects"][plain.project]["turn_id"] is None


def test_the_upkeep_claims_what_is_due(plain):
    made = task(plain)
    due(plain, made["id"])
    assert plain.sessions.reconcile()["scheduled"] == 1


def test_a_database_without_the_migration_answers_503_and_runs_nothing(plain):
    plain.store.absent.update({"scheduled_tasks", "scheduled_runs"})
    alice = auth("alice-token")
    assert plain.client.get("/v1/schedule", headers=alice).status_code == 503
    assert post(plain).status_code == 503
    assert schedule.claim(plain.sessions) == 0
    assert "scheduled" not in plain.sessions.reconcile()


# What a run comes to


@pytest.mark.parametrize("events, status, reason", [
    ([DONE], "done", None),
    ([("ask", {"question": "Which cut?", "options": []})], "needs_you", "Which cut?"),
    ([DONE, ("ui", {"waits": True})], "needs_you", "It left a card waiting for your answer."),
    ([DONE, ("approval", {"approval_id": "a", "title": "Open a pull request"}),
      ("approval_result", {"approval_id": "a", "decision": "deny"})], "needs_you",
     "It needed your approval for Open a pull request."),
    ([DONE, ("approval", {"approval_id": "a", "title": "x"}), ("approval_result", {"approval_id": "a", "decision": "once"})],
     "done", None),
    ([DONE, ("error", {"message": "This step needs more credits.", "limit": "credits"})], "needs_you",
     "This step needs more credits."),
    ([DONE, ("error", {"message": "You ran out of credits, so this turn stopped.", "limit": "credits"})], "failed",
     "You ran out of credits, so this turn stopped."),
    ([DONE, ("tool_end", {"ok": False, "summary": "Stopped"})], "failed", "It was stopped."),
    ([], "failed", "It ended before anything was done."),
])
def test_a_runs_status_follows_its_turns_events(plain, events, status, reason):
    _, run = started(plain)
    closed = end(plain, run, *events)
    assert (closed["status"], closed["reason"]) == (status, reason)


def test_a_noted_need_and_a_stop_are_kept(plain):
    _, run = started(plain)
    schedule.note_need(plain.sessions, run["id"], "Connect Instagram again.")
    schedule.note_need(plain.sessions, run["id"], "Something later.")
    closed = end(plain, run, DONE)
    assert (closed["status"], closed["reason"]) == ("needs_you", "Connect Instagram again.")

    made = task(plain)
    due(plain, made["id"])
    schedule.claim(plain.sessions)
    stopped = runs(plain)[-1]
    assert plain.client.post(f"/v1/projects/{plain.project}/stop", headers=auth("alice-token")).status_code == 200
    closed = end(plain, stopped, DONE)
    assert (closed["status"], closed["reason"]) == ("failed", "It was stopped.")


def test_a_run_keeps_its_words_links_and_credits_and_is_closed_once(plain):
    made, run = started(plain)
    schedule.note_link(plain.sessions, plain.project, {"kind": "post", "label": "Teasers", "url": "https://x.test/1", "network": "x"})
    asset = {"id": "11111111-1111-1111-1111-111111111111", "name": "Teaser", "tag": "@teaser", "created_at": ahead(seconds=1)}
    old = {**asset, "id": "22222222-2222-2222-2222-222222222222", "created_at": ahead(days=-1)}
    closed = end(
        plain, run, ("text", {"text": "a helper's words", "agent_id": "h"}), ("tool_end", {"ok": True, "credits": 2.5}),
        ("library", {"asset": asset}), ("library", {"asset": old}), ("library", {"asset": asset}),
        ("text", {"text": "Posted\n  the teaser. " + "x" * 300}), ("usage", {"credits": 0.5}),
    )
    assert closed["status"] == "done" and closed["credits"] == 3.0
    assert closed["said"].startswith("Posted the teaser. x") and len(closed["said"]) == 200
    assert [link["kind"] for link in closed["links"]] == ["post", "asset"] and closed["links"][1]["tag"] == "@teaser"
    before = dict(closed)
    schedule.finish(plain.sessions, run["id"])
    assert plain.store.tables["scheduled_runs"][run["id"]] == before and actions(plain).count("finished") == 1
    shown = plain.client.get(f"/v1/schedule/{made['id']}/runs", headers=auth("alice-token")).json()
    assert shown["more"] is False and shown["runs"][0]["task_title"] == "Post the teaser" and shown["runs"][0]["links"] == closed["links"]
    earlier = plain.client.get(f"/v1/schedule/{made['id']}/runs?before={closed['started_at']}", headers=auth("alice-token"))
    assert earlier.status_code == 200 and earlier.json()["runs"] == []


def mailed(there: SimpleNamespace) -> ScriptedResend:
    """Turn a deployment's mail on, sent to a scripted Resend and run in place."""
    resend = ScriptedResend()
    there.sessions.config = dataclasses.replace(there.sessions.config, resend_key=RESEND_KEY, mail_from="Moody <moody@example.test>")
    there.sessions.resend = mail.Resend(RESEND_KEY, transport=resend.transport)
    return resend
