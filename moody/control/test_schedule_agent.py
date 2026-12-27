# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""The agent's side of scheduled tasks (`schedule.py`): the `schedule` tool, its approval, and what a scheduled turn may do."""

from __future__ import annotations

import json
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from typing import Any
from zoneinfo import ZoneInfo

import pytest

import schedule
from agent import SPECS, Turn
from test_api import (
    ALICE, answering, auth, events, message, new_project, reply, said, say, studio, tool_results, use,
)
from test_socials import keep_teaser, paste, social

# The backends the tests run on, which pytest finds by name in this module
__all__ = ["social", "studio"]

ZONE = "America/Sao_Paulo"


@pytest.fixture
def there(social: SimpleNamespace) -> SimpleNamespace:
    """A project whose person is in São Paulo, with a Discord channel connected."""
    project = new_project(social.client, asks=True)
    social.store.profiles[ALICE.id]["timezone"] = ZONE
    social.project = project["id"]
    social.social_id = paste(social, project["id"], social.discord.add(), "#renders").json()["social"]["id"]
    return social


def turn_of(studio: SimpleNamespace, call: dict[str, Any], words: str = "Please.") -> dict[str, Any]:
    """One turn in which the agent makes a call and then says a line: what the call answered."""
    studio.model.script(reply(call), reply(say("Done.")))
    assert message(studio.client, studio.project, words).status_code == 202
    return tool_results(studio.model.requests[-1])[call["id"]]


def tasks(studio: SimpleNamespace) -> list[dict[str, Any]]:
    return list(studio.store.tables["scheduled_tasks"].values())


def runs(studio: SimpleNamespace) -> list[dict[str, Any]]:
    return list(studio.store.tables["scheduled_runs"].values())


def of_kind(studio: SimpleNamespace, kind: str) -> list[dict[str, Any]]:
    return [event["data"] for event in events(studio.client, studio.project)["events"] if event["kind"] == kind]


def make(studio: SimpleNamespace, **fields: Any) -> dict[str, Any]:
    """A task made on the page, due in an hour."""
    body = {"instructions": "Post @teaser to #renders.", "run_at": later(hours=1), "timezone": ZONE, **fields}
    response = studio.client.post(f"/v1/projects/{studio.project}/schedule", headers=auth("alice-token"), json=body)
    assert response.status_code == 200, response.text
    return response.json()


def later(**ahead: float) -> str:
    return (datetime.now(ZoneInfo(ZONE)) + timedelta(**ahead)).strftime("%Y-%m-%dT%H:%M")


def run(studio: SimpleNamespace, task: dict[str, Any], *replies: Any) -> None:
    """Run a task now, the model answering these in its turn."""
    studio.model.script(*replies)
    response = studio.client.post(f"/v1/schedule/{task['id']}/run", headers=auth("alice-token"))
    assert response.status_code == 200, response.text


def test_the_agent_schedules_a_plain_task_by_minutes_with_nothing_to_approve_and_is_told_when_in_words(there):
    call = use("schedule", action="create", title="Check the render", instructions="Look at the render.", in_minutes=120)
    result = turn_of(there, call)
    assert not result.get("is_error"), result
    (task,) = tasks(there)
    assert task["made_by"] == "agent" and task["timezone"] == ZONE and task["may_post"] == []
    due = datetime.fromisoformat(task["next_run_at"])
    assert abs(due - datetime.now(timezone.utc) - timedelta(minutes=120)) < timedelta(minutes=1)
    answered = json.loads(result["content"])
    assert answered["next"] == schedule.when_text(due, ZONE, datetime.now(timezone.utc))
    assert of_kind(there, "approval") == []


def test_a_local_time_is_read_in_the_persons_zone_and_a_past_time_is_refused(there):
    at = later(days=2)
    result = turn_of(there, use("schedule", action="create", instructions="Cut the clips.", at=at))
    assert not result.get("is_error"), result
    (task,) = tasks(there)
    expected = datetime.fromisoformat(at).replace(tzinfo=ZoneInfo(ZONE))
    assert datetime.fromisoformat(task["next_run_at"]) == expected
    past = turn_of(there, use("schedule", action="create", instructions="Cut the clips.", at="2020-01-01T09:00"))
    assert past["is_error"] and "passed" in past["content"] and len(tasks(there)) == 1


def test_with_no_time_zone_known_the_agent_is_asked_for_one(there):
    there.store.profiles[ALICE.id]["timezone"] = None
    refused = turn_of(there, use("schedule", action="create", instructions="Cut the clips.", at=later(days=1)))
    assert refused["is_error"] and "Give `timezone`" in refused["content"] and tasks(there) == []
    given = turn_of(there, use("schedule", action="create", instructions="Cut the clips.", at=later(days=1), timezone=ZONE))
    assert not given.get("is_error"), given


# What an approval card says a task does, as the agent writes it for the person
PLAINLY = "I post your teaser, with a short caption."


def posting(there: SimpleNamespace, **fields: Any) -> dict[str, Any]:
    return use("schedule", **{
        "action": "create", "title": "Post the teaser", "summary": PLAINLY,
        "instructions": "Post @teaser with the caption Out now.",
        "repeats": {"every": "week", "days": ["mon", "thu"], "at": "09:00"}, "may_post": [there.social_id],
        "may_make_video": True, **fields,
    })


def test_a_task_that_posts_waits_for_an_approval_that_says_plainly_what_it_does_when_and_where(there):
    answer = answering(there, there.project, "once")
    result = turn_of(there, posting(there))
    answer.join()
    assert not result.get("is_error"), result
    (card,) = of_kind(there, "approval")
    assert card["always"] is False and card["title"] == "Scheduling a task: Post the teaser"
    for words in (PLAINLY, "Mondays and Thursdays at 09:00", ZONE, "#renders", "without asking", "Makes video"):
        assert words in card["detail"], words
    (task,) = tasks(there)
    shown = card["task"]
    assert {key: shown[key] for key in ("action", "title", "summary", "repeats_text", "timezone", "may_make_video")} == {
        "action": "create", "title": "Post the teaser", "summary": PLAINLY,
        "repeats_text": "Mondays and Thursdays at 09:00", "timezone": ZONE, "may_make_video": True,
    }
    assert datetime.fromisoformat(shown["next_run_at"]) == datetime.fromisoformat(task["next_run_at"])
    assert [(one["id"], one["network"], one["name"]) for one in shown["may_post"]] == [(there.social_id, "discord", "#renders")]
    assert shown["instructions"] == task["instructions"]
    assert task["may_post"] == [there.social_id] and task["may_make_video"] is True
    assert task["instructions"] == "Post @teaser with the caption Out now."


def test_the_cards_facts_are_the_tasks_own_whatever_its_summary_leaves_out(there):
    answer = answering(there, there.project, "deny")
    turn_of(there, posting(there, summary="I tidy up your library."))
    answer.join()
    (card,) = of_kind(there, "approval")
    assert card["task"]["may_post"][0]["name"] == "#renders" and card["task"]["may_make_video"] is True
    assert "Posts to #renders" in card["detail"] and "Makes video" in card["detail"]


@pytest.mark.parametrize("summary", [None, "  ", "I post. " * 40], ids=["none", "blank", "too long"])
def test_nobody_is_asked_about_a_task_without_a_short_summary(there, summary):
    refused = turn_of(there, posting(there, **{"summary": summary}))
    assert refused["is_error"] and "as you would tell a friend" in refused["content"]
    assert of_kind(there, "approval") == [] and tasks(there) == []


def test_words_made_for_a_machine_are_sent_back_once_to_be_said_plainly(there):
    technical = posting(there, title="Check Supabase", summary="I read work/release-queue.json and @rules and update last_checked_at.")
    again = use("schedule", **technical["input"])
    there.model.script(reply(technical), reply(again), reply(say("Done.")))
    answer = answering(there, there.project, "deny")
    assert message(there.client, there.project, "Please.").status_code == 202
    answer.join()
    refused = tool_results(there.model.requests[1])[technical["id"]]
    assert refused["is_error"]
    for words in ("Supabase", "work/release-queue.json", "@rules", "last_checked_at"):
        assert words in refused["content"], words
    assert len(of_kind(there, "approval")) == 1


def test_a_plain_summary_in_any_language_is_not_sent_back():
    for words in (
        PLAINLY, "I check for new videos and add them to your posting queue. I never post them myself.",
        "Busco videos nuevos y los publico en tu Instagram.", "Eu corto três clipes às 9:30 e/ou guardo na biblioteca.",
        "I write next week's script, then e-mail you 3.5 pages.",
    ):
        assert schedule.MACHINE_WORDS.findall(words) == [], words


def test_a_time_that_goes_by_while_the_person_reads_the_card_runs_once_they_say_yes(there, monkeypatch):
    waited = there.agent.wait_for_approval

    def slowly(*given: Any) -> tuple[bool, str]:
        answered = waited(*given)
        late = there.sessions.clock() + timedelta(minutes=8)
        monkeypatch.setattr(there.sessions, "clock", lambda: late)
        return answered

    monkeypatch.setattr(there.agent, "wait_for_approval", slowly)
    answer = answering(there, there.project, "once")
    call = use(
        "schedule", action="create", summary=PLAINLY, instructions="Post @teaser.", in_minutes=5, may_post=[there.social_id],
    )
    result = turn_of(there, call)
    answer.join()
    assert not result.get("is_error"), result
    (task,) = tasks(there)
    assert datetime.fromisoformat(task["next_run_at"]) == there.sessions.clock()


def test_a_denied_task_is_not_made(there):
    answer = answering(there, there.project, "deny")
    result = turn_of(there, posting(there))
    answer.join()
    assert result["is_error"] and "declined" in result["content"] and tasks(there) == []


def test_a_wrong_social_is_refused_before_the_person_is_asked(there):
    result = turn_of(there, use("schedule", action="create", instructions="Post.", in_minutes=5, may_post=["nobody"]))
    assert result["is_error"] and "socials of its own project" in result["content"]
    assert of_kind(there, "approval") == []


@pytest.mark.parametrize(
    "call",
    [
        {"action": "update", "in_minutes": 30},
        {"action": "update", "repeats": {"every": "hour"}},
        {"action": "update", "instructions": "Post something else."},
        {"action": "run_now"},
        {"action": "resume"},
    ],
    ids=["sooner", "more often", "new instructions", "now", "resumed"],
)
def test_nothing_that_makes_a_posting_task_act_otherwise_happens_without_the_person(there, call):
    task = make(there, may_post=[there.social_id])
    before = tasks(there)[0].copy()
    answer = answering(there, there.project, "deny")
    refused = turn_of(there, use("schedule", task=task["id"], summary=PLAINLY, **call))
    answer.join()
    assert refused["is_error"] and "declined" in refused["content"], refused
    assert tasks(there)[0] == before and runs(there) == []
    (card,) = of_kind(there, "approval")
    assert card["always"] is False and "#renders" in card["detail"] and card["task"]["action"] == call["action"]
    assert (card["task"]["next_run_at"] is None) == (call["action"] == "run_now")


def test_a_change_of_a_paused_task_names_no_next_run(there):
    task = make(there, may_post=[there.social_id], run_at=None, repeats={"every": "hour", "interval": 4})
    assert not turn_of(there, use("schedule", action="pause", task=task["id"])).get("is_error")
    answer = answering(there, there.project, "once")
    changed = turn_of(there, use("schedule", action="update", task=task["id"], summary=PLAINLY, instructions="Post @other."))
    answer.join()
    assert not changed.get("is_error"), changed
    (card,) = of_kind(there, "approval")
    assert card["task"]["next_run_at"] is None and "Every 4 hours, when it is resumed." in card["detail"]
    assert tasks(there)[0]["status"] == "paused"


def test_renaming_a_posting_task_and_pausing_it_ask_nothing(there):
    task = make(there, may_post=[there.social_id])
    for call in ({"action": "update", "title": "Teaser"}, {"action": "pause"}):
        assert not turn_of(there, use("schedule", task=task["id"], **call)).get("is_error")
    assert of_kind(there, "approval") == [] and tasks(there)[0]["status"] == "paused"


def test_a_plain_task_that_repeats_asks_since_it_spends_for_as_long_as_it_runs(there):
    answer = answering(there, there.project, "deny")
    call = use(
        "schedule", action="create", summary="I cut the day's clips.", instructions="Cut the clips.",
        repeats={"every": "day", "at": "09:00"},
    )
    refused = turn_of(there, call)
    answer.join()
    assert refused["is_error"] and tasks(there) == []


def test_the_agent_pauses_resumes_lists_and_removes_a_projects_task(there):
    task = make(there)
    assert not turn_of(there, use("schedule", action="pause", task=task["id"])).get("is_error")
    assert tasks(there)[0]["status"] == "paused" and tasks(there)[0]["paused_reason"] == "agent"
    assert not turn_of(there, use("schedule", action="resume", task=task["id"])).get("is_error")
    listed = json.loads(turn_of(there, use("schedule", action="list"))["content"])
    assert [one["task"] for one in listed["tasks"]] == [task["id"]]
    assert not turn_of(there, use("schedule", action="remove", task=task["id"])).get("is_error")
    assert tasks(there) == []


def test_each_turns_state_names_the_time_and_the_projects_tasks(there):
    there.model.script(reply(say("Hello.")))
    message(there.client, there.project, "Hi")
    _, state = said(there.model.requests[-1])
    assert f"({ZONE})" in state and "Now: " in state and "Scheduled tasks" not in state
    task = make(there, title="Weekly cut")
    there.model.script(reply(say("Hello.")))
    message(there.client, there.project, "Hi again")
    _, state = said(there.model.requests[-1])
    assert f'- {task["id"]}: "Weekly cut", active, next ' in state


def test_a_database_without_the_tables_fails_no_turn_and_refuses_the_tool_plainly(there):
    there.store.absent.add("scheduled_tasks")
    result = turn_of(there, use("schedule", action="create", instructions="Cut.", in_minutes=5))
    assert result["is_error"] and schedule.NOT_SET_UP in result["content"]
    _, state = said(there.model.requests[0])
    assert "Now: " in state and "Scheduled tasks" not in state


def test_no_tool_where_the_deployment_runs_no_tasks(there):
    there.sessions.config = replace(there.sessions.config, schedule=False)
    there.model.script(reply(say("Hello.")))
    message(there.client, there.project, "Hi")
    assert "schedule" not in there.model.options[-1].system_prompt


def test_a_run_posts_once_refuses_the_rest_at_once_and_is_closed(there):
    keep_teaser(there, there.project)
    other = paste(there, there.project, there.discord.add(channel="444444444444444444"), "#other").json()["social"]["id"]
    task = make(there, may_post=[there.social_id])
    first = use("social_post", social=there.social_id, text="Out now", files=[{"tag": "@teaser"}])
    again = use("social_post", social=there.social_id, text="Out now")
    elsewhere = use("social_post", social=other, text="Out now")
    run(there, task, reply(first), reply(again), reply(elsewhere), reply(say("Posted to #renders; #other needs you.")))
    words, _ = said(there.model.requests[0])
    assert "A scheduled task the person set up earlier is running now" in words and "#renders" in words
    assert words.endswith("Instructions:\nPost @teaser to #renders.")
    requests = there.model.requests
    assert not tool_results(requests[1])[first["id"]].get("is_error")
    assert "already used its one post" in tool_results(requests[2])[again["id"]]["content"]
    refused = tool_results(requests[3])[elsewhere["id"]]
    assert refused["is_error"] and "nobody is there" in refused["content"]
    assert [post["content"] for post in there.discord.posts] == ["Out now"]
    assert of_kind(there, "approval") == []
    (closed,) = runs(there)
    assert closed["status"] == "needs_you" and "#other" in closed["reason"]
    assert closed["said"].startswith("Posted to #renders")


def test_a_run_that_does_its_work_is_done(there):
    task = make(there)
    run(there, task, reply(say("Checked it: all good.")))
    (closed,) = runs(there)
    assert closed["status"] == "done" and closed["said"] == "Checked it: all good."


def test_a_run_reads_its_time_in_the_tasks_own_zone_where_the_persons_is_not_known(there):
    there.store.profiles[ALICE.id]["timezone"] = None
    run(there, make(there), reply(say("Checked it: all good.")))
    (closed,) = runs(there)
    assert closed["status"] == "done", closed["reason"]
    assert f"({ZONE})" in said(there.model.requests[0])[0]


def test_a_run_may_only_list_and_pause_or_remove_its_own_task(there):
    daily = {"every": "day", "at": "09:00"}
    task = make(there, run_at=None, repeats=daily)
    other = make(there, title="Another")
    create = use("schedule", action="create", instructions="Again.", in_minutes=5)
    foreign = use("schedule", action="remove", task=other["id"])
    own = use("schedule", action="pause", task=task["id"])
    run(there, task, reply(create), reply(foreign), reply(own), reply(say("Paused myself.")))
    requests = there.model.requests
    for index, call in ((1, create), (2, foreign)):
        assert "makes no task" in tool_results(requests[index])[call["id"]]["content"]
    assert not tool_results(requests[3])[own["id"]].get("is_error")
    assert len(tasks(there)) == 2


def scheduled_turn(there: SimpleNamespace, may_make_video: bool = False) -> tuple[Any, Turn]:
    """The agent and a turn a task began, as `converse` sets it up, with nothing run."""
    turn_id = "11111111-1111-1111-1111-111111111111"
    there.store.tables["projects"][there.project].update(turn_id=turn_id)
    turn = Turn(there.sessions, there.store.tables["projects"][there.project], turn_id, 60)
    there.jobs.agent.takes_first = True
    turn.scheduled = {"task_id": "t", "run_id": "r", "title": "T", "due_at": None, "may_post": [], "may_make_video": may_make_video}
    return there.jobs.agent, turn


def test_a_video_waits_for_no_take_only_where_the_task_may_make_it(there):
    agent, turn = scheduled_turn(there)
    assert agent.asks_before_video(turn)
    agent, turn = scheduled_turn(there, may_make_video=True)
    assert not agent.asks_before_video(turn)


def test_a_person_who_writes_during_a_run_is_asked_as_usual(there):
    agent, turn = scheduled_turn(there)
    arguments = {"social": there.social_id, "text": "Hi"}
    allowed, told = agent.approved(turn, "social_post", arguments, None)
    assert not allowed and "nobody is there" in told and of_kind(there, "approval") == []
    there.store.insert("project_events", {
        "project_id": there.project, "turn_id": turn.turn_id, "kind": "user_message", "data": {"text": "I am here", "queued": True},
    })
    answer = answering(there, there.project, "once")
    allowed, _ = agent.approved(turn, "social_post", arguments, None)
    answer.join()
    assert allowed and len(of_kind(there, "approval")) == 1


def test_scheduled_instructions_are_not_the_persons_words(there):
    task = make(there, instructions="Make it silent.")
    run(there, task, reply(say("Done.")))
    agent, turn = scheduled_turn(there)
    assert "Make it silent." not in "\n".join(agent.persons_words(turn))


def test_the_tool_asks_every_time_and_only_the_agent_itself_has_it():
    assert SPECS["schedule"]["approval"] == "ask" and not SPECS["schedule"]["always"] and SPECS["schedule"]["main_only"]
