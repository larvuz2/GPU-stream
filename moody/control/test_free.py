# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""What an account nothing was paid or granted for gets: the free model, one glimpse of its idea moving, a while in Blender, and no throwaway grant."""

from __future__ import annotations

import json
from dataclasses import replace
from datetime import timedelta
from types import SimpleNamespace
from typing import Any

import pytest

import board
import free
from agent import CLIP_OPENS
from agent_base import TAKE_FIRST
from definitions import read_skills, skills_directory
from service import PLAN_NEEDED_CALL, Refused, User
from scripted_fal import H3_FRAME, KLING
from test_api import (
    ALICE, CATALOG, auth, ended, fal_catalog, message, moment, new_project, picture_entry, reply, say, studio, tool_results,
    turn_state, use,
)
from test_model_takes import asking, rain, run
from test_plans import signed_up, without_plan
from test_takes import card_of, film_with_cast, generate, lock
from turn import CREDITS_STOPPED, VIDEO_KEPT, BaseTurn

# The backends the tests run on, which pytest finds by name in this module
__all__ = ["fal_catalog", "studio"]

FREE = CATALOG.data["agent"]["free_model"]


def free_account(studio: SimpleNamespace) -> dict[str, Any]:
    """A new sign-up with its free credits; returns a project of it, with a picture of the idea in its library."""
    project = without_plan(studio)
    picture_entry(studio, project["id"], "@idea", "A coast at dusk")
    signed_up(studio)
    studio.store.profiles[ALICE.id]["credits"] = CATALOG.signup_credits
    return project


def paid(studio: SimpleNamespace) -> None:
    studio.store.profiles[ALICE.id].update(plan="lite", plan_status="active")


def clip_rows(studio: SimpleNamespace) -> list[dict[str, Any]]:
    return list(studio.store.tables[free.TABLE].values())


def video(**changed: Any) -> dict[str, Any]:
    return use("generate_video", **{"prompt": "The waves roll in; gulls cry.", "references": ["@idea"], **changed})


def drafting(monkeypatch: pytest.MonkeyPatch) -> None:
    """The catalog with a Kling draft as the free clip, ten seconds long, as an operator may set it."""
    monkeypatch.setattr(CATALOG, "free", replace(CATALOG.free, clip_model="kling-draft", clip_seconds=10))


def calls(studio: SimpleNamespace, project: dict[str, Any], *made: dict[str, Any]) -> list[dict[str, Any]]:
    """A turn of these calls, and the result the agent was told for each."""
    before = len(studio.model.requests)
    studio.model.script(reply(*made), reply(say("Done.")))
    assert message(studio.client, project["id"], "Go on").status_code == 202
    results = tool_results(studio.model.requests[before + 1])
    return [results[call["id"]] for call in made]


@pytest.mark.parametrize("loop", ["claude_sdk", "moody"])
def test_an_account_that_is_not_paid_for_runs_on_the_free_model_whatever_it_picked(studio, loop):
    free_account(studio)
    dear = CATALOG.data["agent"]["default_model"]
    settings = {"agent_loop": loop, "agent_model": dear}
    assert studio.sessions.agent_choice(settings, ALICE.id)[1].id == FREE
    paid(studio)
    assert studio.sessions.agent_choice(settings, ALICE.id)[1].id == dear


def test_the_picker_locks_every_model_above_the_free_one_and_says_what_opens_them(studio):
    free_account(studio)
    listed = studio.client.get("/v1/me/agent/models", headers=auth("alice-token"))
    listed = listed.json() if listed.status_code == 200 else studio.sessions.agent_models(ALICE)
    assert listed["default_model"] == FREE and listed["locked_note"] == "Opens with a plan or added credits."
    assert {row["id"] for row in listed["models"] if not row["locked"]} == {FREE}
    paid(studio)
    assert not any(row["locked"] for row in studio.sessions.agent_models(ALICE)["models"])


def test_an_api_key_runs_no_agent_on_free_credits(studio):
    free_account(studio)
    by_key = User(id=ALICE.id, email="", by_key=True)
    with pytest.raises(Refused) as refused:
        studio.sessions.key_refused(by_key)
    assert refused.value.status == 402
    studio.sessions.key_refused(ALICE)
    paid(studio)
    studio.sessions.key_refused(by_key)


def test_an_address_at_a_disposable_domain_or_under_one_is_known_and_the_operator_can_add_more(studio):
    sessions = studio.sessions
    assert free.throwaway(sessions, "a@0-mail.com") and free.throwaway(sessions, "a@inbox.0-Mail.com")
    assert not free.throwaway(sessions, "a@example.org") and not free.throwaway(sessions, "")
    studio.store.insert(free.BLOCKED, {"domain": "example.org"})
    assert free.throwaway(sessions, "a@mail.example.org")


@pytest.mark.parametrize(("email", "granted"), [("new@0-mail.com", 0), ("new@example.org", CATALOG.signup_credits)])
def test_a_throwaway_address_is_granted_no_sign_up_credits(studio, email, granted):
    studio.store.plan_free = False
    profile = studio.sessions.profile(User(id="00000000-0000-0000-0000-0000000000cc", email=email))
    assert profile["credits"] == granted


def test_a_free_account_makes_one_glimpse_from_its_picture_paid_for_with_its_credits_and_then_needs_a_plan(studio, fal_catalog):
    project = free_account(studio)
    (made,) = calls(studio, project, video(aspect_ratio="9:16"))
    assert not made.get("is_error"), made["content"]
    ((endpoint, sent),) = fal_catalog.runs
    assert endpoint == H3_FRAME and (sent["resolution"], sent["duration"]) == ("480P", 5)
    assert "idea" in sent["image_url"] and "aspect_ratio" not in sent and sent.get("generate_audio", True) is True
    assert free.GLIMPSE_MADE in made["content"]
    (claim,) = clip_rows(studio)
    assert claim["made_at"] and studio.sessions.me(ALICE)["free"]["clips_left"] == 0
    assert -studio.sessions.price("videos", 0.25) in [pytest.approx(row["delta"]) for row in studio.store.tables["credit_ledger"].values()]
    (second,) = calls(studio, project, video(duration_seconds=5))
    assert second["content"] == PLAN_NEEDED_CALL and len(fal_catalog.runs) == 1


@pytest.mark.parametrize(
    ("asked", "said"),
    [({"duration_seconds": 14}, "at most 5 seconds"), ({"duration_seconds": 6}, "one moment that fits"),
     ({"references": []}, "Give the picture it moves")],
)
def test_a_video_that_is_not_the_free_clip_is_refused_with_what_fits_and_without_money_words(studio, fal_catalog, asked, said):
    project = free_account(studio)
    (refused,) = calls(studio, project, video(**asked))
    assert refused.get("is_error") and said in refused["content"], refused["content"]
    assert not any(word in refused["content"].lower() for word in ("credit", "plan", "price", "$"))
    assert fal_catalog.runs == [] and clip_rows(studio) == []


def test_the_free_clip_waits_for_no_choice_of_look(studio, fal_catalog):
    project = free_account(studio)
    studio.store.rows("projects", id=f"eq.{project['id']}")
    turn = SimpleNamespace(look_settled=False, project=project, project_id=project["id"], user=ALICE, arrived=None, began=None)
    assert not studio.agent.look_unsettled(turn)
    paid(studio)
    assert studio.agent.look_unsettled(turn)


def test_a_first_message_opens_on_the_picture_where_the_free_clip_waits_and_with_the_film_cards_picker_where_it_is_paid_for(studio, fal_catalog):
    # The real skills, whose `video` holds the opening card a Film & TV project's first turn is handed
    studio.agent.skills = read_skills(skills_directory())
    free_account(studio)
    opened = []
    for pay in (False, True):
        if pay:
            paid(studio)
        film = new_project(studio.client, discipline="media", format="Film & TV", asks=False)
        studio.model.script(reply(say("Drawing it.")))
        assert message(studio.client, film["id"], "A knight crosses a frozen lake at dusk").status_code == 202
        opened.append(json.dumps(studio.model.requests[-1]["messages"]))
    assert CLIP_OPENS in opened[0] and "The look picker of a generated video" not in opened[0]
    assert CLIP_OPENS not in opened[1] and "The look picker of a generated video" in opened[1]


def test_a_free_video_asked_for_in_full_quality_is_made_at_the_free_resolution(studio, fal_catalog):
    project = free_account(studio)
    (made,) = calls(studio, project, video(duration_seconds=4, resolution="1080p"))
    assert not made.get("is_error"), made["content"]
    ((_, sent),) = fal_catalog.runs
    assert sent["resolution"] == "480P"


def test_a_glimpse_waits_for_a_picture_the_person_has_seen_and_their_word_after_it(studio, fal_catalog):
    asking(studio, True)
    project = free_account(studio)
    studio.store.tables["assets"].clear()
    drawn = use("generate_image", prompt="A coast at dusk", save_to={"section": "References", "name": "Idea", "tag": "@idea"})
    studio.model.script(reply(drawn), reply(video()), reply(say("Want to see it move?")))
    assert message(studio.client, project["id"], "A coast at dusk").status_code == 202
    (asked,) = tool_results(studio.model.requests[2]).values()
    assert asked["content"] == free.ASK_FIRST and clip_rows(studio) == []
    studio.model.script(reply(video()), reply(say("Here it is.")))
    assert message(studio.client, project["id"], "Yes!").status_code == 202
    assert H3_FRAME in [endpoint for endpoint, _ in fal_catalog.runs] and clip_rows(studio)[0]["made_at"]


@pytest.mark.parametrize("scheduled", [None, {"id": "task"}])
def test_a_sketch_they_wrote_after_is_a_picture_to_say_yes_to_and_a_turn_nobody_wrote_is_no_yes(studio, scheduled):
    project = free_account(studio)
    studio.store.tables["assets"].clear()
    turn = SimpleNamespace(project=project, project_id=project["id"], scheduled=scheduled, began=moment())
    studio.sessions.add_event(project["id"], None, "user_message", {"text": "A fox"})
    studio.sessions.add_event(project["id"], None, "sketch", {"id": "s", "state": "ready"})
    assert not studio.agent.picture_answered(turn)
    studio.sessions.add_event(project["id"], None, "user_message", {"text": "Yes"})
    assert studio.agent.picture_answered(turn) is (scheduled is None)


def test_an_account_that_is_paid_for_still_approves_its_video_on_a_card(studio, fal_catalog):
    asking(studio, True)
    project = free_account(studio)
    paid(studio)
    (refused,) = calls(studio, project, video())
    assert refused["content"] == TAKE_FIRST and fal_catalog.runs == []


def test_a_video_that_fails_gives_the_free_clip_back(studio, fal_catalog, monkeypatch):
    project = free_account(studio)

    def broken(*_: Any, **__: Any) -> Any:
        raise Refused(502, "The model failed.")

    monkeypatch.setattr(studio.agent, "video_made", broken)
    (failed,) = calls(studio, project, video())
    assert failed.get("is_error") and clip_rows(studio) == []
    assert studio.sessions.me(ALICE)["free"]["clips_left"] == 1


def test_two_claims_at_once_cannot_both_take_the_free_clip(studio, monkeypatch):
    free_account(studio)
    assert free.claim(studio.sessions, ALICE.id, "p", "one") == 1
    # The second read the table before the first wrote, so only the key stands between them
    monkeypatch.setattr(free, "claims", lambda *_: [])
    assert free.claim(studio.sessions, ALICE.id, "p", "two") is None


def test_a_claim_nothing_came_of_is_taken_over_once_no_turn_can_still_be_making_it(studio):
    free_account(studio)
    assert free.claim(studio.sessions, ALICE.id, "p", "lost") == 1
    assert free.clips_left(studio.sessions, ALICE.id) == 0
    clip_rows(studio)[0]["claimed_at"] = (moment() - timedelta(seconds=free.STALE_SECONDS + 1)).isoformat()
    assert free.claim(studio.sessions, ALICE.id, "p", "again") == 1


def test_pictures_cannot_spend_what_is_held_for_the_video(studio, fal_catalog):
    project = free_account(studio)
    held_for = free.hold(studio.sessions, studio.agent.generator, ALICE.id, project)
    assert held_for == pytest.approx(studio.sessions.price("videos", 0.25)) and held_for < 35
    studio.store.profiles[ALICE.id]["credits"] = held_for + 0.5
    (picture,) = calls(studio, project, use("generate_image", prompt="A lighthouse at dusk"))
    assert picture["content"] == free.HELD_FOR_VIDEO and fal_catalog.runs == []
    state = turn_state(studio.model.requests[0])
    assert "a glimpse of their idea moving, 3 to 5 seconds at 480p with sound" in state
    assert "ask in a line whether they want to see it move" in state and "only on their yes" in state
    (made,) = calls(studio, project, video())
    assert not made.get("is_error"), made["content"]


@pytest.mark.parametrize(("discipline", "format", "left"), [("design", "Logo", 80), ("design", "Logo", 95), ("media", "Film & TV", 60)])
def test_credits_are_the_persons_for_what_they_asked_where_no_video_can_be_held(studio, fal_catalog, discipline, format, left):
    free_account(studio)
    project = new_project(studio.client, discipline=discipline, format=format, asks=False)
    studio.store.profiles[ALICE.id]["credits"] = left
    (picture,) = calls(studio, project, use("generate_image", prompt="A lighthouse at dusk"))
    assert not picture.get("is_error"), picture["content"]


def came_back(studio: SimpleNamespace, left: float, took: float = 164.0) -> dict[str, Any]:
    """A free account's film whose first piece took so many credits, its machine's minutes after the turn among them, with so many left."""
    free_account(studio)
    project = new_project(studio.client, discipline="animation", format="Short", asks=False)
    begun = moment() - timedelta(hours=2)
    events = studio.store.tables["project_events"]
    for minutes, data in ((0, {"text": "Cats and pools, in Blender"}), (5, {"text": "With sound", "queued": True})):
        row = studio.sessions.add_event(project["id"], None, "user_message", data)
        events[row["id"]]["created_at"] = (begun + timedelta(minutes=minutes)).isoformat()
    for minutes, delta, reason in ((20, took - 36, "agent"), (30, 36, "compute")):
        studio.store.insert("credit_ledger", {
            "user_id": ALICE.id, "project_id": project["id"], "delta": -delta, "reason": reason, "reference": f"past:{minutes}",
            "created_at": (begun + timedelta(minutes=minutes)).isoformat(),
        })
    studio.store.profiles[ALICE.id]["credits"] = left
    return project


def made_in_it(studio: SimpleNamespace, project: dict[str, Any], section: str = "Clips") -> None:
    row, _ = studio.sessions.upsert_asset(studio.store.tables["projects"][project["id"]], section, "Cats", "@cats", "", None)
    studio.sessions.store_media(studio.store.tables["projects"][project["id"]], row, b"clip", "video/mp4", "cats.mp4")


def test_nothing_is_held_once_the_project_moves_already_and_no_glimpse_is_offered_in_place_of_their_piece(studio, fal_catalog):
    project = came_back(studio, left=136)
    kept = free.hold(studio.sessions, studio.agent.generator, ALICE.id, project)
    made_in_it(studio, project, section=free.GIVEN)
    assert kept > 0 and free.hold(studio.sessions, studio.agent.generator, ALICE.id, project) == kept, "a video they gave is not one made"
    studio.store.tables["assets"].clear()
    made_in_it(studio, project)
    assert free.hold(studio.sessions, studio.agent.generator, ALICE.id, project) == 0
    studio.model.script(reply(say("Yes.")))
    assert message(studio.client, project["id"], "Again, longer").status_code == 202
    state = turn_state(studio.model.requests[-1])
    assert free.IN_MOTION in state and "a glimpse of their idea moving" not in state


def test_a_project_made_in_blender_holds_nothing_for_a_generated_clip(studio, fal_catalog):
    project = came_back(studio, left=136)
    assert not free.in_motion(studio.sessions, project)
    studio.store.sessions["workspace"] = {"id": "workspace", "user_id": ALICE.id, "project_id": project["id"], "app": "workspace"}
    assert not free.in_motion(studio.sessions, project), "the agent's own workspace is no engine they asked for"
    studio.store.sessions["blender"] = {"id": "blender", "user_id": ALICE.id, "project_id": project["id"], "app": "blender"}
    assert free.hold(studio.sessions, studio.agent.generator, ALICE.id, project) == 0


@pytest.mark.parametrize(("left", "told"), [(136, True), (164, False), (300, False)])
def test_a_turn_begun_with_less_than_the_dearest_piece_took_is_told_so_before_it_works(studio, left, told):
    project = came_back(studio, left=left)
    studio.model.script(reply(say("Which would you like?")))
    assert message(studio.client, project["id"], "Make a new one, ten seconds").status_code == 202
    state = turn_state(studio.model.requests[-1])
    assert ("About 136 credits are left, and the largest piece made here took about 164." in state) is told


def test_a_turn_nobody_wrote_and_an_account_that_is_paid_for_are_told_no_balance(studio):
    project = came_back(studio, left=136)
    lines = free.state_lines(studio.sessions, studio.agent.generator, ALICE.id, project, attended=False)
    assert not any("credits are left" in line for line in lines)
    paid(studio)
    studio.model.script(reply(say("Yes.")))
    assert message(studio.client, project["id"], "Make a new one").status_code == 202
    assert "credits are left" not in turn_state(studio.model.requests[-1])


def test_a_cost_that_cannot_be_read_stops_no_turn(studio, monkeypatch):
    project = came_back(studio, left=136)
    monkeypatch.setattr(free, "dearest", lambda *_: 1 / 0)
    assert free.short_line(studio.sessions, ALICE.id, project["id"]) is None


def test_a_free_clip_is_as_long_as_what_is_left_pays_for(studio, fal_catalog, monkeypatch):
    drafting(monkeypatch)
    project = free_account(studio)
    lengths = []
    for left in (300, 90, 40, 1):
        studio.store.profiles[ALICE.id]["credits"] = left
        taste = free.opened(studio.sessions, studio.agent.generator, ALICE.id)
        lengths.append(taste.clip_seconds if taste.clips else 0)
    whole = CATALOG.free.clip_seconds
    assert lengths[0] == lengths[1] == whole > lengths[2] > lengths[3], lengths
    studio.store.profiles[ALICE.id]["credits"] = 40
    (refused,) = calls(studio, project, video(duration_seconds=10))
    (made,) = calls(studio, project, video(duration_seconds=lengths[2]))
    assert f"at most {lengths[2]} seconds" in refused["content"] and not made.get("is_error"), made["content"]


def test_a_turn_that_reaches_what_is_held_for_the_video_says_so_and_not_that_the_credits_ran_out(studio, fal_catalog):
    turn = SimpleNamespace(keeps_video=True)
    assert BaseTurn.budget_reached(SimpleNamespace(by_credits=True, turn=turn)) == VIDEO_KEPT
    turn.keeps_video = False
    assert BaseTurn.budget_reached(SimpleNamespace(by_credits=True, turn=turn)) == CREDITS_STOPPED


def test_a_video_the_provider_may_still_finish_is_collected_by_the_next_call(studio, fal_catalog, monkeypatch):
    project = free_account(studio)
    make = studio.agent.video_made

    def unsettled(turn: Any, *_: Any, **__: Any) -> Any:
        turn.actor.fal_pending = True
        raise Refused(504, "It is still being made.")

    monkeypatch.setattr(studio.agent, "video_made", unsettled)
    (waiting,) = calls(studio, project, video())
    (claimed,) = clip_rows(studio)
    assert waiting.get("is_error") and claimed["pending"] and claimed["made_at"] is None
    assert free.clips_left(studio.sessions, ALICE.id) == 1
    monkeypatch.setattr(studio.agent, "video_made", make)
    (made,) = calls(studio, project, video())
    (kept,) = clip_rows(studio)
    assert not made.get("is_error") and kept["made_at"] and not kept["pending"]
    assert free.clips_left(studio.sessions, ALICE.id) == 0


def test_nothing_is_held_or_refused_for_an_account_that_is_paid_for(studio, fal_catalog):
    project = free_account(studio)
    paid(studio)
    assert free.hold(studio.sessions, studio.agent.generator, ALICE.id, project) == 0
    (made,) = calls(studio, project, video(duration_seconds=12))
    assert not made.get("is_error") and clip_rows(studio) == []


def test_a_glimpse_is_never_shorter_than_an_idea_needs_to_move(studio, fal_catalog, monkeypatch):
    free_account(studio)
    monkeypatch.setattr(CATALOG, "free", replace(CATALOG.free, talk_credits=0.0))
    second = studio.sessions.price("videos", 0.05)
    lengths = []
    for seconds in (5, 4, 3, 2):
        studio.store.profiles[ALICE.id]["credits"] = second * seconds + 0.5
        taste = free.opened(studio.sessions, studio.agent.generator, ALICE.id)
        lengths.append(taste.clip_seconds if taste.clips else 0)
    assert lengths == [5, 4, 3, 0]


def free_film(studio: SimpleNamespace, seconds: int) -> dict[str, Any]:
    """A free account's film shown as a take, approved, and drafted; its project."""
    asking(studio, True)
    project = film_with_cast(studio)
    studio.store.plan_free = False
    studio.store.profiles[ALICE.id].update(plan_free=False, credits=CATALOG.signup_credits)
    without_plan(studio)
    signed_up(studio)
    take = rain(duration_seconds=seconds, beats=[{**rain()["beats"][0], "end": seconds}])
    studio.model.script(reply(use("show_take", title="Rain", takes=[take])))
    message(studio.client, project["id"], "The kitchen in the rain")
    card = card_of(studio, project)
    (shown,) = card["takes"]
    assert (shown["model"], shown["resolution"]) == ("kling-draft", "480p")
    studio.model.script(reply(use("generate_video", take="rain")), reply(say("Made.")))
    assert lock(studio, project, card, generate(card["takes"][0])).status_code == 202
    assert ended(studio.client, project["id"])[-1]["ok"] is True
    return project


@pytest.mark.parametrize(("seconds", "fits"), [(5, True), (10, False)])
def test_the_free_drafts_full_quality_is_made_where_the_free_credits_cover_it(
    studio, fal_catalog, monkeypatch, seconds, fits
):
    monkeypatch.setattr(board, "trimmed", lambda data, pictures: (data, 0.0))
    drafting(monkeypatch)
    project = free_film(studio, seconds)
    assert fal_catalog.runs[0][0] == KLING
    (finished,) = run(studio, project, use("finish_draft", draft="@rain"))
    assert finished["ok"] is fits, finished
    assert len(fal_catalog.runs) == (2 if fits else 1)


def engine(studio: SimpleNamespace, token: str = "alice-token", tier: str = "t4") -> Any:
    return studio.client.post("/v1/sessions", headers=auth(token), json={"app": "blender", "tier": tier})


def test_a_free_account_opens_one_blender_machine_on_the_free_tier_until_its_minutes_are_used(studio):
    free_account(studio)
    assert engine(studio, tier="cpu").status_code == 402
    started = engine(studio)
    assert started.status_code == 200, started.text
    (machine,) = [row for row in studio.store.sessions.values() if row["app"] == "blender"]
    # The fake database stamps its own fixed time; a machine just started has run for no time
    machine["started_at"] = moment().isoformat()
    again = engine(studio)
    assert again.status_code == 409, again.text
    machine.update(status="running", started_at=(moment() - timedelta(minutes=16)).isoformat(), charged_until=moment().isoformat())
    assert studio.sessions.reconcile()["free_time_over"] == 1 and machine["sandbox_id"] in studio.launcher.stopped
    machine["ended_at"] = moment().isoformat()
    assert free.engine_left(studio.sessions, ALICE.id, "blender") == 0
    assert engine(studio).status_code == 402


def test_a_free_accounts_blender_is_not_opened_with_an_api_key(studio):
    free_account(studio)
    with pytest.raises(Refused) as refused:
        studio.sessions.startable(User(id=ALICE.id, email="", by_key=True), "blender", "t4", "auto")
    assert refused.value.status == 402
