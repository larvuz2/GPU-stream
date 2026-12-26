# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""The agent's `growth` tool, the label a post is kept with, and what an unattended growth run may do.

The growth records are stood in for on the sessions object (`FakeGrowth`), as
the service's own are tested in their own module, so what is held here is the
agent's side: what it reads and writes, what a run does without asking, what a
run is refused, and that a run's message is never taken for the person's words.
"""

from __future__ import annotations

import json
from types import SimpleNamespace
from typing import Any

import httpx
import pytest

import scripted_treg
import uploadpost
from agent import (
    GROWTH_AUTO, GROWTH_MAIN, MADE_HERE, RUN_NO_LANE, RUN_NOT_MADE, RUN_OUTSIDE, RUN_REFUSED, RUN_TOOLS, RUN_UNKEPT,
    RUN_UNPRICED, SPECS, TAKE_FIRST, Turn, growth_batch, said_line, treg_generates, treg_run_safe,
)
from definitions import agents_directory, read_agents, read_skills, skills_directory
from loop import PREFIX
from scripted_treg import PROFILE, ScriptedTreg
from test_ads_tool import FakeAds, KEY as ADS_KEY
from test_api import answering, auth, events, message, new_project, reply, said, say, studio, tool_results, use, with_config
from test_takes import film_with_cast, video_runs
from test_upload_post import KEY as UPLOAD_KEY, connected, keep, upload
from service import Refused
from treg import Treg

# The backends a test runs on, which pytest finds by name in this module
__all__ = ["studio", "upload"]

PLAN = {
    "objective": "Grow the lore channel", "metric": "views", "target": None, "networks": ["x"],
    "lanes": [{"name": "Micro suspense", "note": "one room"}, {"name": "One fact", "note": ""}], "posts_per_week": 5,
    "credits_per_week": 2000, "mode": "auto", "paused": False, "notes": "", "created_at": "t", "updated_at": "t",
}


def post(number: int, ratio: float | None = None, **more: Any) -> dict[str, Any]:
    return {
        "id": f"p{number}", "network": "tiktok", "posted_at": f"2026-12-{number:02d}T10:00:00+00:00", "title": f"Video {number}",
        "caption": "", "tag": f"@v{number}", "seconds": 24.0, "lane": "Micro suspense", "hook": "Who knocked?", "theory_id": None,
        "status": "live", "judged": ratio is not None, "ratio": ratio,
        "metrics": {"views": 100 * number, "shares": None}, "curve": [[1, 0.9], [2, 0.7]], "opening": 0.6,
        "drop": {"second": 9, "lost": 0.21}, "sources": [], **more,
    }


class FakeGrowth:
    """The project's growth records as `Sessions` keeps them, with a week's caps a run is held to."""

    def __init__(self) -> None:
        self.plan: dict[str, Any] | None = dict(PLAN)
        self.posts = [post(1, 0.2), post(2, 2.5), post(3, 1.0), post(4)]
        self.running = False
        self.paused = False
        self.most_posts = 5
        self.most_credits = 2000.0
        self.posted: list[dict[str, Any]] = []
        self.asked: list[tuple[str, dict[str, Any]]] = []
        self.writes: list[tuple[Any, ...]] = []
        self.pause_after_post = False
        self.left = 1_000_000.0
        self.published: list[Any] = []
        self.unslotted = 0

    def growth_run_of(self, turn_id: str) -> dict[str, Any] | None:
        return {"id": "run-1", "turn_id": turn_id} if self.running else None

    def growth_overview(self, user: Any, project_id: str) -> dict[str, Any]:
        lanes = [{"name": "Micro suspense", "share": 0.7}, {"name": "One fact", "share": 0.3}]
        theories = [{"id": "t1", "claim": "The title card loses them", "status": "testing"}, {"id": "t0", "status": "dropped"}]
        return {
            "auto_open": False, "connected": ["x"], "plan": self.plan and {**self.plan, "paused": self.paused},
            "week": {"since": "2027-01-04", "until": "2027-01-10", "posts": len(self.posted), "credits": 40.0},
            "progress": {"posts": 4, "value": 1000}, "posts": self.posts, "lanes": lanes, "theories": theories, "runs": [],
        }

    def growth_refresh(self, user: Any, project_id: str) -> dict[str, Any]:
        self.writes.append(("refresh",))
        return self.growth_overview(user, project_id)

    def growth_set_plan(self, user: Any, project_id: str, fields: dict[str, Any], by_agent: bool = False) -> dict[str, Any]:
        self.writes.append(("plan", fields, by_agent))
        self.plan = {**(self.plan or {}), **fields}
        return self.growth_overview(user, project_id)

    def growth_posted(self, project_id: str, row: dict[str, Any], published: Any, **kept: Any) -> dict[str, Any]:
        self.posted.append({"network": row["network"], **kept})
        self.published.append(published)
        self.paused = self.paused or self.pause_after_post
        return {"id": f"new-{len(self.posted)}"}

    def growth_label(self, user: Any, project_id: str, post_id: str, label: dict[str, Any]) -> dict[str, Any]:
        self.writes.append(("label", post_id, label))
        return {"id": post_id, **label}

    def growth_theory(self, user: Any, project_id: str, fields: dict[str, Any]) -> dict[str, Any]:
        self.writes.append(("theory", fields))
        return {"id": "t2", **fields}

    def growth_drop_theory(self, user: Any, project_id: str, theory_id: str, note: str) -> dict[str, Any]:
        self.writes.append(("drop", theory_id, note))
        return {"id": theory_id, "status": "dropped"}

    def growth_allows(
        self, project_id: str, turn_id: str, kind: str, *, network: str = "", lane: str = "", credits: float = 0.0
    ) -> tuple[bool, str]:
        self.asked.append((kind, {"network": network, "lane": lane, "credits": credits}))
        if self.paused:
            return False, "The plan is paused."
        if kind == "post" and len(self.posted) >= self.most_posts:
            return False, "The week's posts are out."
        if kind == "video" and credits > self.most_credits:
            return False, "The week's credits are spent."
        return True, ""

    def growth_unslot(self, project_id: str, turn_id: str) -> None:
        self.unslotted += 1

    def growth_left(self, project_id: str) -> float:
        return self.left


METHODS = ("growth_run_of", "growth_overview", "growth_refresh", "growth_set_plan", "growth_posted", "growth_label",
           "growth_theory", "growth_drop_theory", "growth_allows",
           "growth_left", "growth_unslot")


@pytest.fixture
def growing(upload: SimpleNamespace) -> SimpleNamespace:
    """The studio with Upload-Post, the growth records' stand-in, and the repository's own growth specialist and skill."""
    fake = FakeGrowth()
    for name in METHODS:
        setattr(upload.sessions, name, getattr(fake, name))
    upload.agent.agents.append(next(one for one in read_agents(agents_directory()) if one.name == "growth"))
    upload.agent.skills.append(next(one for one in read_skills(skills_directory()) if one.name == "growth"))
    upload.growth = fake
    return upload


def turn(studio: SimpleNamespace, project_id: str, *calls: dict[str, Any], decision: str | None = None,
         words: str = "Work on the channel") -> list[dict[str, Any]]:
    """Have the agent make each call in one turn, answering an approval where a decision is given; returns their results."""
    studio.model.script(*(reply(call) for call in calls), reply(say("Done.")))
    waiter = answering(studio, project_id, decision) if decision else None
    message(studio.client, project_id, words)
    if waiter:
        waiter.join()
    found: dict[str, Any] = {}
    for request in studio.model.requests:
        if not isinstance(request["messages"][-1]["content"], str):
            found.update(tool_results(request))
    return [found[call["id"]] for call in calls]


def approvals(studio: SimpleNamespace, project_id: str) -> list[dict[str, Any]]:
    return [e["data"] for e in events(studio.client, project_id)["events"] if e["kind"] == "approval"]


def on_x(studio: SimpleNamespace, asks: bool = True) -> tuple[dict[str, Any], str]:
    film = new_project(studio.client, asks=asks)
    social = connected(studio, film["id"], "x")["id"]
    studio.upload.answer_at_once = {"x": {"success": True, "url": "https://x.com/mara/status/1", "platform_post_id": "1"}}
    return film, social


def tweet(social: str, **growth: str) -> dict[str, Any]:
    return use("social_post", social=social, text="Who knocked?", **({"growth": growth} if growth else {}))


def test_the_tool_and_the_specialist_are_offered_only_where_there_is_a_channel(studio):
    film = new_project(studio.client)
    studio.model.script(reply(say("Hello.")))
    message(studio.client, film["id"], "Hi")
    assert f"{PREFIX}growth" not in studio.model.clients[-1].tools
    assert "Growth plan" not in said(studio.model.requests[-1])[1]


def test_the_state_says_the_plan_and_the_week_in_a_line(growing):
    film = new_project(growing.client)
    growing.model.script(reply(say("Hello.")))
    message(growing.client, film["id"], "Hi")
    state = said(growing.model.requests[-1])[1]
    assert "Growth plan (growth reads it): Grow the lore channel, judged by views; 5 posts and 2000 credits a week on x" in state
    assert "This week: 0 posts, 40 credits." in state and "growth run" not in state


def test_read_tells_the_batch_by_the_lanes_shares_and_the_best_and_worst_posts_without_missing_figures(growing):
    film = new_project(growing.client, asks=True)
    (read,) = turn(growing, film["id"], use("growth", action="read"))
    told = json.loads(read["content"])
    assert [lane["videos_of_next_batch"] for lane in told["lanes"]] == [4, 1]
    assert told["best"][0] == "p2" and told["newest"][0] == "p4"
    first = next(one for one in told["posts"] if one["id"] == "p2")
    assert first["metrics"] == {"views": 200} and "curve" not in first and first["drop"] == {"second": 9, "lost": 0.21}
    assert [one["id"] for one in told["theories"]] == ["t1"]
    assert approvals(growing, film["id"]) == []


def test_read_of_one_post_gives_its_curve_and_refresh_reads_the_networks_first(growing):
    film = new_project(growing.client)
    one, again = turn(growing, film["id"], use("growth", action="read", post_id="p2"), use("growth", action="refresh"))
    assert json.loads(one["content"])["curve"] == [[1, 0.9], [2, 0.7]]
    assert json.loads(again["content"])["posts_kept"] == 4 and growing.growth.writes == [("refresh",)]


def test_a_batch_is_split_by_largest_remainder_and_adds_up():
    assert growth_batch([0.7, 0.3], 5) == [4, 1]
    assert sum(growth_batch([1 / 3] * 3, 10)) == 10 and growth_batch([0.0, 0.0], 3) == [0, 0]


def test_proposing_a_plan_asks_on_a_card_with_no_always_and_only_the_given_fields_are_set(growing):
    film = new_project(growing.client)
    (done,) = turn(growing, film["id"], use("growth", action="plan", plan={"posts_per_week": 8}), decision="always")
    assert not done.get("is_error") and growing.growth.writes == [("plan", {"posts_per_week": 8}, True)]
    (card,) = approvals(growing, film["id"])
    assert card["always"] is False and "Posts a week: 8 (was 5)." in card["detail"] and "on auto" in card["detail"]
    (denied,) = turn(growing, film["id"], use("growth", action="plan", plan={"posts_per_week": 9}), decision="deny")
    assert "declined" in denied["content"] and len(growing.growth.writes) == 1


def test_the_agent_cannot_turn_on_auto(growing):
    film = new_project(growing.client)
    (refused,) = turn(growing, film["id"], use("growth", action="plan", plan={"mode": "auto"}))
    assert GROWTH_AUTO in refused["content"] and growing.growth.writes == [] and approvals(growing, film["id"]) == []


def test_a_theory_is_written_and_retired_and_a_post_is_labeled(growing):
    film = new_project(growing.client)
    theory = {"claim": "The title card loses them", "because": "p2 drops at 3", "post_ids": ["p2"], "second": 3, "test": "Title after 0:06"}
    turn(growing, film["id"], use("growth", action="theory", theory=theory),
         use("growth", action="theory", theory_id="t1", note="Never carried"),
         use("growth", action="label", post_id="p2", label={"lane": "One fact"}))
    assert growing.growth.writes == [("theory", theory), ("drop", "t1", "Never carried"), ("label", "p2", {"lane": "One fact"})]


def test_the_specialist_reads_but_writes_nothing(growing):
    film = new_project(growing.client)
    calls = [use("growth", action="read"), use("growth", action="theory", theory={"claim": "c", "because": "b", "test": "t"})]
    growing.model.script(reply(use("Agent", subagent_type="growth", description="Growth", prompt="Read it.")), reply(say("Done.")))
    growing.model.script_agent("growth", *(reply(call) for call in calls), reply(say("REPORT")))
    message(growing.client, film["id"], "How is it doing?")
    found: dict[str, Any] = {}
    for request in growing.model.requests:
        if not isinstance(request["messages"][-1]["content"], str):
            found.update(tool_results(request))
    assert not found[calls[0]["id"]].get("is_error")
    assert GROWTH_MAIN in found[calls[1]["id"]]["content"] and growing.growth.writes == []


def test_a_post_is_kept_with_its_label_and_the_answer_names_the_record(growing):
    film, social = on_x(growing, asks=False)
    (done,) = turn(growing, film["id"], tweet(social, lane="Micro suspense", hook="Who knocked?", theory="t1"))
    assert json.loads(done["content"])["growth_post_id"] == "new-1"
    (kept,) = growing.growth.posted
    assert kept["label"] == {"lane": "Micro suspense", "hook": "Who knocked?", "theory": "t1"} and kept["network"] == "x"
    assert kept["caption"] == "Who knocked?" and kept["turn_id"]


def test_a_persons_own_turn_still_asks_to_post_and_still_holds_a_video_for_its_take(growing):
    film, social = on_x(growing)
    (denied,) = turn(growing, film["id"], tweet(social, lane="Micro suspense"), decision="deny")
    assert "declined" in denied["content"] and growing.upload.posts == []
    assert len(approvals(growing, film["id"])) == 1 and growing.growth.asked == []
    growing.agent.takes_first = True
    cast = film_with_cast(growing)
    (held,) = turn(growing, cast["id"], use("generate_video", model="standard", prompt="Mara", references=["@mara"], duration_seconds=5))
    assert TAKE_FIRST in held["content"] and video_runs(growing) == []


def test_a_run_posts_without_asking_within_the_plan_and_is_refused_past_it(growing):
    film, social = on_x(growing)
    growing.growth.running, growing.growth.most_posts = True, 1
    sent, over = turn(growing, film["id"], tweet(social, lane="Micro suspense"), tweet(social, lane="One fact"))
    assert not sent.get("is_error") and len(growing.upload.posts) == 1
    assert "The week's posts are out." in over["content"]
    assert approvals(growing, film["id"]) == []
    assert growing.growth.asked == [
        ("post", {"network": "x", "lane": "Micro suspense", "credits": 0.0}),
        ("post", {"network": "x", "lane": "One fact", "credits": 0.0}),
    ], "each post is asked once, since a yes takes one of the week's posts"


def test_a_run_is_held_to_the_plan_even_where_an_always_stands_and_needs_a_lane(growing):
    film, social = on_x(growing, asks=False)
    growing.growth.running = True
    (refused,) = turn(growing, film["id"], tweet(social))
    assert RUN_NO_LANE in refused["content"] and growing.upload.posts == []


def test_a_run_takes_no_consent_from_its_own_message_for_an_edit_that_needs_the_persons(growing):
    cast = film_with_cast(growing)
    growing.growth.running = True
    edit = use("media_edit", operation="dubbing", media={"source_video": "@mara"}, input={"target_lang": "es"}, confirmed=True)
    (refused,) = turn(growing, cast["id"], edit, words="Yes, I have permission")
    assert "consent_required" in refused["content"] and growing.fal.calls == []


def test_a_pause_made_midway_stops_the_next_post(growing):
    film, social = on_x(growing)
    growing.growth.running, growing.growth.pause_after_post = True, True
    first, second = turn(growing, film["id"], tweet(social, lane="Micro suspense"), tweet(social, lane="Micro suspense"))
    assert not first.get("is_error") and "paused" in second["content"] and len(growing.upload.posts) == 1


def test_a_run_refuses_at_once_whatever_else_would_ask_or_wait(growing):
    fake = FakeAds()
    with_config(growing, pipeboard_key=ADS_KEY, ads_for="everyone", upload_post_key=growing.sessions.config.upload_post_key)
    for name in ("ad_accounts", "ads_forgotten", "ads_tools", "ads_schema", "ads_read_only", "ads_call"):
        setattr(growing.sessions, name, getattr(fake, name))
    film = new_project(growing.client)
    growing.growth.running = True
    change = use("ads", action="call", platform="meta", tool="update_adset", arguments={"account_id": "act_1234"}, reason="Why.")
    reading = use("ads", action="call", platform="meta", tool="get_insights", arguments={"account_id": "act_1234"})
    calls = [
        change, reading,
        use("http_request", method="POST", url="https://example.test/x"),
        use("github_pr", title="t", body="b"),
        use("growth", action="plan", plan={"posts_per_week": 40}),
        use("ask_user", question="Which?", options=["a", "b"]),
        use("memory_save", text="Likes blue", kind="preference"),
    ]
    results = turn(growing, film["id"], *calls)
    assert not results[1].get("is_error") and [call[1] for call in fake.calls] == ["get_insights"]
    for refused in (results[0], results[2], results[3], results[4], results[5], results[6]):
        assert refused.get("is_error") and RUN_REFUSED in refused["content"]
    assert approvals(growing, film["id"]) == [] and growing.growth.writes == []
    assert "ask" not in [e["kind"] for e in events(growing.client, film["id"])["events"]]


def test_a_run_makes_a_video_without_a_take_only_while_the_weeks_credits_allow(growing):
    growing.agent.takes_first = True
    cast = film_with_cast(growing)
    growing.growth.running = True
    video = dict(prompt="Mara at the door", references=["@mara"], duration_seconds=5, model="standard")
    (made,) = turn(growing, cast["id"], use("generate_video", **video))
    assert not made.get("is_error"), made["content"]
    assert len(video_runs(growing)) == 1
    assert max(asked["credits"] for kind, asked in growing.growth.asked if kind == "video") > 0
    growing.growth.most_credits = 1.0
    (refused,) = turn(growing, cast["id"], use("generate_video", **video))
    assert "credits are spent" in refused["content"] and len(video_runs(growing)) == 1
    growing.growth.most_credits, growing.growth.paused = 2000.0, True
    (paused,) = turn(growing, cast["id"], use("generate_video", **video))
    assert "paused" in paused["content"] and len(video_runs(growing)) == 1


def test_a_run_holds_the_most_a_treg_call_may_cost_before_it_is_made(growing):
    scripted = ScriptedTreg()
    growing.agent.treg = Treg("treg-token-of-the-tests", transport=scripted.transport, resolve=scripted.resolve)
    film = new_project(growing.client)
    growing.growth.running = True
    look = dict(tool=PROFILE, input={"handle": "mara"}, max_usd=0.01)
    (read,) = turn(growing, film["id"], use("treg_call", **look))
    assert not read.get("is_error"), read["content"]
    held = [asked["credits"] for kind, asked in growing.growth.asked if kind == "video"]
    assert max(held) == growing.sessions.price(growing.agent.treg_item(PROFILE), 0.01) > 0
    growing.growth.most_credits, made = 0.0, len(scripted.calls)
    (refused,) = turn(growing, film["id"], use("treg_call", **look))
    assert "credits are spent" in refused["content"] and len(scripted.calls) == made


def test_a_runs_message_is_not_read_as_the_persons_words(growing):
    film = new_project(growing.client)
    converse = growing.agent.converse

    def as_a_run(working: Any) -> None:
        for row in growing.store.tables["project_events"].values():
            if row["turn_id"] == working.turn_id and row["kind"] == "user_message":
                row["data"]["from"] = "growth"
        converse(working)
        seen.append((working.unattended, working.questioned, growing.agent.persons_words(working), growing.agent.made_on_default(working)))

    seen: list[tuple[Any, ...]] = []
    growing.agent.converse = as_a_run
    (voiced,) = turn(
        growing, film["id"], use("memory_save", text="Upbeat music, please", kind="preference"),
        words="Can you make it in 4K with no sound? Upbeat music, please",
    )
    assert seen == [(True, False, [], True)]
    assert RUN_REFUSED in voiced["content"]
    opening = next(e for e in events(growing.client, film["id"])["events"] if e["kind"] == "user_message")
    assert said_line(opening).startswith("Moody, starting a growth run:")
    assert "This turn is a growth run" in said(growing.model.requests[-1])[1]


def test_the_tool_runs_on_the_services_own_records(upload):
    film, social = on_x(upload, asks=False)
    plan = {"objective": "Grow it", "metric": "views", "networks": ["x"], "lanes": [{"name": "One fact"}],
            "posts_per_week": 3, "credits_per_week": 500}
    theory = {"claim": "The title card loses them", "because": "a guess", "test": "Open on the action"}
    _, sent, written, read = turn(
        upload, film["id"], use("growth", action="plan", plan=plan), tweet(social, lane="One fact", hook="Who knocked?"),
        use("growth", action="theory", theory=theory), use("growth", action="read"), decision="once",
    )
    post_id = json.loads(sent["content"])["growth_post_id"]
    theory_id = json.loads(written["content"])["id"]
    told = json.loads(read["content"])
    assert [one["id"] for one in told["posts"]] == [post_id] and told["posts"][0]["lane"] == "One fact"
    assert told["lanes"][0]["videos_of_next_batch"] == 3 and [one["id"] for one in told["theories"]] == [theory_id]
    labeled, dropped, narrowed = turn(
        upload, film["id"], use("growth", action="label", post_id=post_id, label={"theory": theory_id}),
        use("growth", action="theory", theory_id=theory_id, note="Never carried"),
        use("growth", action="plan", plan={"posts_per_week": 2}), decision="once",
    )
    assert json.loads(labeled["content"])["theory_id"] == theory_id and json.loads(dropped["content"])["status"] == "dropped"
    kept = json.loads(narrowed["content"])["plan"]
    assert kept["posts_per_week"] == 2 and kept["credits_per_week"] == 500 and kept["mode"] == "ask"


def test_a_run_the_service_starts_posts_within_the_weeks_count_and_asks_nothing(upload):
    film, social = on_x(upload)
    with_config(upload, growth_auto_for="everyone", upload_post_key=upload.sessions.config.upload_post_key)
    plan = {"objective": "Grow it", "metric": "views", "networks": ["x"], "lanes": [{"name": "One fact"}],
            "posts_per_week": 1, "credits_per_week": 500, "mode": "auto"}
    saved = upload.client.put(f"/v1/projects/{film['id']}/growth/plan", json=plan, headers=auth("alice-token"))
    assert saved.status_code == 200, saved.text
    calls = [tweet(social, lane="One fact", hook="Who knocked?"), tweet(social, lane="One fact")]
    upload.model.script(*(reply(call) for call in calls), reply(say("Posted one.")))
    assert upload.sessions.growth_reconcile().get("runs") == 1
    found: dict[str, Any] = {}
    for request in upload.model.requests:
        if not isinstance(request["messages"][-1]["content"], str):
            found.update(tool_results(request))
    assert not found[calls[0]["id"]].get("is_error"), found[calls[0]["id"]]["content"]
    assert "posts are used up" in found[calls[1]["id"]]["content"]
    assert len(upload.upload.posts) == 1 and approvals(upload, film["id"]) == []


def test_a_run_has_the_listed_tools_alone_and_any_other_is_refused_one_added_later_too(growing):
    assert RUN_TOOLS <= set(SPECS), "no name of the list is one the agent does not have"
    run = SimpleNamespace(machine_in_run=lambda: None)
    for name in [*SPECS, "a_tool_added_later"]:
        if name in RUN_TOOLS:
            growing.agent.run_gate(run, name, {})
        else:
            with pytest.raises(Refused) as refused:
                growing.agent.run_gate(run, name, {})
            assert refused.value.message == RUN_REFUSED, name


def test_what_acts_outside_or_on_the_persons_word_is_not_a_runs_tool():
    named = {
        "connector_call", "connectors", "github_save", "github_pr", "github_merge", "github_import", "game_set",
        "game_world", "game_prop", "game_character", "catalog_add", "voice_clone", "voice_delete", "session_bring",
        "session_read", "memory_save", "memory_forget", "skill_save", "show_ui", "show_take", "ask_user", "artifact",
        "media_feedback", "http_request",
    }
    named |= {name for name in SPECS if name.startswith(("unreal_", "github_", "game_"))}
    assert named <= set(SPECS) and not named & RUN_TOOLS


def test_a_paused_run_calls_no_service_commits_nothing_and_starts_no_machine(growing):
    film = new_project(growing.client)
    growing.growth.running, growing.growth.paused = True, True
    calls = [
        use("connector_call", connector="treg", method="POST", path="call/some.video.generate", body={"p": 1}, max_usd=5),
        use("github_save", path="index.html", content="<h1>x</h1>", message="m"),
        use("workspace", command="curl -X POST https://api.x.com/2/tweets", description="Posting"),
        use("engine_exec", engine_id="workspace", command="true"),
        use("engine_start", app="blender"),
    ]
    results = turn(growing, film["id"], *calls)
    assert all(RUN_REFUSED in refused["content"] for refused in results[:2])
    assert all("paused" in refused["content"] for refused in results[2:])
    assert growing.sessions.launcher.commands == [] and not growing.store.tables.get("sessions")


def test_a_run_starts_no_unreal_machine_which_holds_the_persons_github_token(growing):
    film = new_project(growing.client)
    growing.growth.running = True
    (refused,) = turn(growing, film["id"], use("engine_start", app="unreal"))
    assert refused["is_error"] and "GitHub access" in refused["content"]
    assert not growing.store.tables.get("sessions")


def test_a_subagent_of_a_run_is_never_left_waiting_for_an_approval(growing):
    working = SimpleNamespace(unattended=True, machine_in_run=lambda: None)
    result = growing.agent.wait_for_approval(working, "github_pr", {}, "sub-1", "", False)
    assert result == (False, RUN_REFUSED)


def test_a_runs_commands_have_none_of_the_accounts_secrets_and_still_redact_them(growing):
    film = new_project(growing.client)
    saved = growing.client.put("/v1/secrets/X_TOKEN", json={"value": "tok-of-mara-123"}, headers=auth("alice-token"))
    assert saved.status_code == 200, saved.text
    growing.growth.running = True
    growing.sessions.launcher.answers.append(("cat", (0, "X_TOKEN=tok-of-mara-123")))
    (ran,) = turn(growing, film["id"], use("workspace", command="cat .env", description="Reading"))
    assert not ran.get("is_error"), ran["content"]
    assert growing.sessions.launcher.envs[-1] == {}
    assert "tok-of-mara-123" not in ran["content"] and "[secret:X_TOKEN]" in ran["content"]


def test_a_run_calls_only_outside_tools_that_make_media_or_read(growing, monkeypatch):
    posting = "zernio.instagram.post.create"
    monkeypatch.setitem(scripted_treg.ENDPOINTS, posting, {
        "id": posting, "name": "Post to Instagram", "summary": "Publish a video.", "kind": "action", "method": "POST",
        "path": "/posts", "platform": "instagram", "cost": {"usd": 0.01, "type": "per_call", "unit": "call"},
        "async": False, "input": {"body": {"url": {"type": "string"}}},
    })
    scripted = ScriptedTreg()
    growing.agent.treg = Treg("treg-token-of-the-tests", transport=scripted.transport, resolve=scripted.resolve)
    film = new_project(growing.client)
    growing.growth.running = True
    (refused,) = turn(growing, film["id"], use("treg_call", tool=posting, input={"url": "https://example.test/v"}))
    assert RUN_OUTSIDE.format(tool=posting) in refused["content"] and scripted.calls == []


def test_a_treg_tool_is_a_runs_only_where_the_catalog_says_it_makes_or_reads():
    reads = {"id": "scrapecreators.tiktok.profile", "kind": "data", "method": "GET"}
    assert treg_run_safe(reads) and treg_run_safe({**reads, "kind": "routed", "method": "POST", "scope": ""})
    for change in ({"kind": "action"}, {"kind": "account"}, {"kind": "utility"}, {"kind": None}, {"method": None},
                   {"method": "DELETE"}, {"scope": "own_account"}, {"id": "tinyfish.web.agent.run"}):
        assert not treg_run_safe({**reads, **change}), change
    assert treg_generates({"id": "replicate.image-gen.flux-schnell", "platform": "replicate"})
    assert treg_generates({"id": "minimax.from_text", "platform": "video-gen"})
    assert not treg_generates({"id": "youtube.video.download", "platform": "youtube"})


def test_a_post_nothing_confirms_counts_and_is_never_sent_again(growing):
    film, social = on_x(growing)
    growing.growth.running = True
    growing.upload.refusing = (500, {"message": "upstream broke"})
    first, second = turn(growing, film["id"], tweet(social, lane="Micro suspense"), tweet(social, lane="Micro suspense"))
    assert "Do not send it again" in first["content"] and "Try again" not in first["content"]
    assert [published.pending for published in growing.growth.published] == [True]
    assert RUN_UNKEPT in second["content"]
    assert sum(request.url.path == "/api/upload_text" for request in growing.upload.requests) == 1
    assert growing.growth.unslotted == 0


def test_a_post_surely_refused_gives_the_run_its_post_back(growing):
    film, social = on_x(growing)
    growing.growth.running = True
    growing.upload.refusing = (400, {"message": "no"})
    (refused,) = turn(growing, film["id"], tweet(social, lane="Micro suspense"))
    assert refused.get("is_error") and growing.growth.published == [] and growing.growth.unslotted == 1


def test_a_post_whose_status_cannot_be_read_counts_as_one_still_publishing(growing):
    film, social = on_x(growing)
    growing.growth.running, growing.growth.most_posts = True, 1
    fake = growing.upload
    fake.answer_at_once = None

    def flaky(request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith("/status"):
            return httpx.Response(429, json={"message": "slow down"})
        return fake.answer(request)

    growing.sessions.upload_post = uploadpost.UploadPost(UPLOAD_KEY, httpx.MockTransport(flaky), sleep=fake.sleep, clock=fake.clock)
    first, second = turn(growing, film["id"], tweet(social, lane="Micro suspense"), tweet(social, lane="Micro suspense"))
    assert not first.get("is_error") and "publishing" in first["content"]
    assert [published.pending for published in growing.growth.published] == [True]
    assert "posts are out" in second["content"] and len(fake.posts) == 1


def test_a_runs_model_may_cost_no_more_than_what_is_left_of_the_week(growing):
    film = new_project(growing.client)
    growing.growth.running, growing.growth.left = True, 0.0
    message(growing.client, film["id"], "Work on the channel")
    assert growing.model.requests == []
    growing.growth.left = 3.0
    limits: list[float] = []
    turn_cap = growing.sessions.turn_cap
    growing.sessions.turn_cap = lambda limit, *rest: limits.append(limit) or turn_cap(limit, *rest)
    turn(growing, film["id"])
    assert limits == [pytest.approx(3.0 * growing.sessions.catalog.credit_usd)]


def media_of(studio: SimpleNamespace, tag: str) -> dict[str, Any]:
    return next(row for row in studio.store.tables["assets"].values() if row["tag"] == tag)["media"][0]


def test_a_run_posts_what_the_projects_agent_made_and_nothing_uploaded_or_brought(growing):
    growing.agent.takes_first = True
    cast = film_with_cast(growing)
    social = connected(growing, cast["id"], "x")["id"]
    growing.upload.answer_at_once = {"x": {"success": True, "url": "https://x.com/mara/status/1", "platform_post_id": "1"}}
    keep(growing, cast["id"], "@recording", ("me.mp4", b"a recording", "video/mp4"))
    growing.growth.running = True
    video = use("generate_video", model="standard", prompt="Mara at the door", references=["@mara"], duration_seconds=5,
                save_to={"section": "Cuts", "name": "Door", "tag": "@door"})

    def send(tag: str) -> dict[str, Any]:
        return use("social_post", social=social, text="Who knocked?", files=[{"tag": tag}],
                   growth={"lane": "Micro suspense"})

    made, uploaded, sent = turn(growing, cast["id"], video, send("@recording"), send("@door"))
    assert not made.get("is_error"), made["content"]
    assert RUN_NOT_MADE.format(name="me.mp4", tag="@recording") in uploaded["content"]
    assert not sent.get("is_error") and len(growing.upload.posts) == 1, sent["content"]
    assert media_of(growing, "@door")[MADE_HERE] == cast["id"]
    media_of(growing, "@door")[MADE_HERE] = "another-project"
    (brought,) = turn(growing, cast["id"], send("@door"))
    assert "is not known to be that" in brought["content"] and len(growing.upload.posts) == 1


def test_a_file_kept_from_a_machine_at_the_size_of_the_persons_upload_is_not_marked(growing):
    film = new_project(growing.client)
    keep(growing, film["id"], "@recording", ("me.mp4", b"a recording", "video/mp4"))
    working = SimpleNamespace(project=growing.store.tables["projects"][film["id"]], project_id=film["id"])
    assert growing.agent.copy_of_another(working, len(b"a recording"))
    assert not growing.agent.copy_of_another(working, 5)


def test_a_run_makes_nothing_whose_price_is_not_known():
    released: list[str] = []
    run = SimpleNamespace(
        unattended=True, run_allows=lambda *given, **named: (True, ""),
        sessions=SimpleNamespace(perk_release=released.append),
    )
    for item in ("images", "videos", "sound", "connectors"):
        with pytest.raises(Refused) as refused:
            Turn.held_to_run(run, item, 0.0, None, item)
        assert refused.value.message == RUN_UNPRICED
    Turn.held_to_run(run, "images", 1.0, 0.01, "priced")
    assert released == ["images", "videos", "sound", "connectors"]
