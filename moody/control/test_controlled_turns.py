# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Whole turns under the operator's settings: each rule holds as shipped and lets go where it is switched off, and the rest reach the loops."""

from __future__ import annotations

import re
import json
from types import SimpleNamespace
from typing import Any

import pytest

from agent import SPECS
from controls import CORE_TOOLS, RULES
from generation import IMAGE_MODELS
from history import text_part
from proving import PLUGIN_NOTE
from test_api import (
    ALICE, answering, auth, ended, events, fal_catalog, kinds, message, new_project, reply, say, start_engine, studio, tool_results, use,
)
from test_own_loop import AGENT_PROMPT, RESEARCH, moody
from test_soundtrack import scene
from test_takes import film_with_cast, video_runs
from test_video_look import blank, harbor
from turn import ANSWER_FIRST
import toolbox

# The backends the tests run on, which pytest finds by name in this module
__all__ = ["fal_catalog", "moody", "studio"]
STORY_FILM = {"style": "mf-photoreal"}


def set_to(backend: SimpleNamespace, **controls: Any) -> None:
    """Put the operator's settings in use, as a save does."""
    backend.store.insert("agent_controls", {"controls": controls})
    backend.sessions.forget_controls()


def off(backend: SimpleNamespace, rule: str) -> None:
    """Switch one rule off."""
    set_to(backend, rules={rule: False})


def refused(backend: SimpleNamespace, project: str, words: str, call: dict[str, Any], *before: dict[str, Any]) -> bool:
    """Whether the call a message's turn makes, after any `before` it, was sent back to the agent."""
    since = len(ended(backend.client, project))
    backend.model.script(*(reply(one) for one in before), reply(call), reply(say("Done.")))
    message(backend.client, project, words)
    end = ended(backend.client, project)[since:][-1]
    backend.model.steps.clear()
    return not end["ok"]


def unapproved_video(studio: SimpleNamespace) -> bool:
    """`take_first`: a video asked for with no take approved."""
    film = film_with_cast(studio)["id"]
    studio.agent.takes_first = True
    was = refused(studio, film, "Animate Mara", use("generate_video", prompt="Mara at the door", references=["@mara"], duration_seconds=10, model="standard"))
    assert bool(video_runs(studio)) is not was
    return was


def open_look(studio: SimpleNamespace) -> bool:
    """`look_first`: a take shown while nobody chose the look."""
    return refused(studio, blank(studio), "A video of the harbor waking up", use("show_take", title="The harbor", takes=[harbor(())]))


def unshown_story(studio: SimpleNamespace) -> bool:
    """`story_first`: a story film's picture before its story."""
    film = new_project(studio.client, **STORY_FILM)["id"]
    return refused(studio, film, "A short drama about a lighthouse keeper",
                   use("generate_image", prompt="Mara at the lamp, night", aspect_ratio="9:16", model="best"))


def unread_line(studio: SimpleNamespace) -> bool:
    """`words_first`: a narration voiced before its words were shown."""
    film = new_project(studio.client, style="mo-map")["id"]
    return refused(studio, film, "Narrate a map of the coast", use("generate_audio", kind="speech", prompt="Keep the light burning.", voice="Kore"))


def silent_video(studio: SimpleNamespace) -> bool:
    """`sound_always`: a scene with its sound off for no reason."""
    film = new_project(studio.client, style="mf-hyperreal")["id"]
    studio.store.profiles[ALICE.id]["credits"] = 100_000
    studio.agent.takes_first = True
    return refused(studio, film, "A scene of two friends on a pier", use("show_take", title="The letter", takes=[scene(audio=False)]))


def card_for_an_answer(studio: SimpleNamespace) -> bool:
    """`answer_first`: a question card where the person asked something."""
    film = new_project(studio.client)["id"]
    return refused(studio, film, "How are we getting the pictures now", use("ask_user", question="Which way do you want?", options=["A", "B"]))


def question_about_nothing(studio: SimpleNamespace) -> bool:
    """`show_before_asking`: a question about texts that are not on screen."""
    film = new_project(studio.client)["id"]
    return refused(studio, film, "Post the first one",
                   use("ask_user", question="Should I post it with these texts to Discord and X?", options=["Both", "Discord only"], public=True))


def next_steps_after_a_file(studio: SimpleNamespace) -> bool:
    """`short_endings`: a next-steps question after a file was handed over."""
    film = new_project(studio.client)["id"]
    eid = start_engine(studio, film)["id"]
    studio.launcher.answers += [("stat -c %s ./exports/boards.zip", (0, "9\n"))]
    archive = use("library_keep", engine_id=eid, path="exports/boards.zip", asked=True,
                  save_to={"section": "Exports", "name": "Boards", "tag": "@boards"})
    return refused(studio, film, "Zip the boards for me", use("ask_user", question="What next?", options=["Another export", "The cut"]), archive)


SCENARIOS = {
    "take_first": unapproved_video, "look_first": open_look, "story_first": unshown_story, "words_first": unread_line,
    "sound_always": silent_video, "answer_first": card_for_an_answer, "show_before_asking": question_about_nothing,
    "short_endings": next_steps_after_a_file,
}


@pytest.mark.parametrize("rule", SCENARIOS)
def test_a_rule_sends_the_call_back_as_shipped(studio, rule):
    assert SCENARIOS[rule](studio)


@pytest.mark.parametrize("rule", SCENARIOS)
def test_a_rule_switched_off_lets_the_same_call_through(studio, rule):
    off(studio, rule)
    assert not SCENARIOS[rule](studio)


def test_the_two_rules_that_refuse_no_call_have_tests_of_their_own_here():
    assert {rule.key for rule in RULES} - set(SCENARIOS) == {"draft_pictures", "never_hand_back"}


@pytest.mark.parametrize("held", [True, False])
def test_a_first_picture_at_1k_is_drawn_small_on_the_persons_model_unless_that_is_off(studio, held):
    if not held:
        off(studio, "draft_pictures")
    film = new_project(studio.client)["id"]
    picture = use("generate_image", prompt="Mara", resolution="1K")
    studio.model.script(reply(use("media_route", intent="film", seconds=90)), reply(say("The story:\n1. She lights it.\n2. A boat.\n3. It turns.")))
    message(studio.client, film, "A film about a lighthouse keeper")
    assert not refused(studio, film, "Go on", picture)
    ((endpoint, sent),) = studio.fal.calls
    assert (endpoint, sent["resolution"]) == (IMAGE_MODELS["nano-banana-2"][0], "1K" if held else "2K")


@pytest.mark.parametrize("held", [True, False])
def test_a_first_picture_at_1k_waits_for_the_story_where_quick_pictures_are_off(studio, held):
    if not held:
        off(studio, "draft_pictures")
    film = new_project(studio.client, **STORY_FILM)["id"]
    picture = use("generate_image", prompt="Mara at the lamp", resolution="1K")
    assert refused(studio, film, "A short drama about a lighthouse keeper", picture) is not held


@pytest.mark.parametrize("held", [True, False])
def test_an_agent_that_asks_for_a_plug_in_is_set_right_unless_that_is_off(moody, held):
    if not held:
        off(moody, "never_hand_back")
    film = new_project(moody.client)["id"]
    asked = "The Sound plugin isn't connected. Add the Sound plugin for that part."
    moody.provider.script(reply(say(asked), use("library_list")), reply(say("Done.")))
    message(moody.client, film, "Score the scene")
    assert (PLUGIN_NOTE in json.dumps(moody.provider.requests[1].messages[-1], ensure_ascii=False)) is held
    assert ANSWER_FIRST not in str(moody.provider.requests[1].messages)


def test_a_question_goes_on_with_its_recommendation_after_the_time_the_operator_set_or_never(studio):
    film = new_project(studio.client)["id"]
    question = use("ask_user", question="Which hour?", options=["Dawn", "Dusk"], recommended="Dawn")
    for seconds in (15, 0):
        set_to(studio, dials={"decide_seconds": seconds})
        studio.model.script(reply(question))
        message(studio.client, film, "Set the scene at a good hour")
    asked = [event["data"] for event in events(studio.client, film)["events"] if event["kind"] == "ask"]
    assert asked[0]["decide_seconds"] == 15 and "decide_seconds" not in asked[1] and asked[1]["recommended"] == "Dawn"


def test_a_tool_the_operator_has_approved_waits_for_the_person_and_runs_once_they_say_so(studio):
    set_to(studio, tools={"library_upsert": {"ask": True}})
    film = new_project(studio.client)["id"]
    call = use("library_upsert", section="Characters", name="Mara")
    studio.model.script(reply(call), reply(say("Saved.")))
    waiter = answering(studio, film, "once")
    message(studio.client, film, "Save Mara")
    waiter.join()
    asked = next(event["data"] for event in events(studio.client, film)["events"] if event["kind"] == "approval")
    assert asked["tool"] == "library_upsert" and asked["detail"] == "This studio asks you before this step."
    assert not tool_results(studio.model.requests[-1])[call["id"]].get("is_error")


def test_a_turn_keeps_the_settings_it_began_with_and_the_next_one_reads_the_new_ones(moody):
    film = new_project(moody.client)["id"]

    def changed(request: Any) -> Any:
        set_to(moody, house_rules="Always say hello.", dials={"effort": "low"})
        return reply(say("Working."), use("library_list"))

    moody.provider.script(changed, reply(say("Done.")))
    message(moody.client, film, "Tidy up")
    assert all("hello" not in request.system and request.effort != "low" for request in moody.provider.requests)
    moody.provider.script(reply(say("Hello.")))
    message(moody.client, film, "Again")
    assert moody.provider.requests[-1].system.endswith("Always say hello.") and moody.provider.requests[-1].effort == "low"


def offered(request: Any) -> list[str]:
    """The names of the tools a request carries."""
    return [tool.name for tool in request.tools]


def test_with_tools_on_demand_the_agent_starts_with_the_core_ones_and_a_found_one_stays_for_the_project(moody):
    set_to(moody, dials={"tool_loading": "on_demand"}, tools={"ads": {"on": False}, "engine_list": {"loading": "always"}})
    film = new_project(moody.client)["id"]
    moody.provider.script(
        reply(say("Looking for it."), use("ToolSearch", query="match a clip to a recorded line with lip sync")),
        reply(use("ToolSearch", query="zebra quantum")),
        reply(say("Found it.")),
    )
    message(moody.client, film, "Make Mara say this line")
    first, second, third = moody.provider.requests[-3:]
    assert set(offered(first)) == CORE_TOOLS | toolbox.FILM | {"engines", "Skill", "Read", "Agent", "ToolSearch"}
    listing = first.system.split("# Finding a tool")[1]
    loadable = re.findall(r"(?:^|, )(\w+)", listing.split("\n")[-1])
    assert "media_edit" in loadable and "generate_video" not in loadable and "ads" not in loadable
    assert offered(second)[: len(first.tools)] == offered(first), "what is found goes after, so a request begins as the last did"
    assert "media_edit" in offered(second)
    answered = [part for request in (second, third) for part in request.messages[-1]["parts"] if part["type"] == "tool_result"]
    assert [part["is_error"] for part in answered] == [False, False]
    assert "media_edit" in str(answered[0]["content"]) and answered[1]["content"] == [
        text_part("No tool of yours is near that. Search in other words, or by name.")
    ]
    shown = [event["data"]["title"] for event in events(moody.client, film)["events"] if event["kind"] == "tool_start"]
    assert shown == [], "loading a tool shows the person nothing"

    moody.provider.script(reply(say("Here."), use("workspace", command="ls")), reply(use("video_frame", tag="@none")), reply(say("Done.")))
    message(moody.client, film, "Go on")
    begun, _, last = moody.provider.requests[-3:]
    assert "video_frame" not in offered(begun) and "video_frame" in offered(last), "one called by its right name needs no search"
    moody.provider.script(reply(say("Hi.")))
    message(moody.client, film, "And now?")
    assert "video_frame" in offered(moody.provider.requests[-1]), "what the conversation used is there from the next turn's start"


def test_a_subagent_has_all_of_its_own_tools_and_its_own_effort_with_tools_on_demand(moody):
    set_to(moody, dials={"tool_loading": "on_demand", "helper_effort": "low", "effort": "high"})
    film = new_project(moody.client)["id"]
    moody.provider.script(
        reply(say("Asking."), use("Agent", subagent_type="research", description="Survey", prompt="What does the library hold?")),
        reply(say("Nothing yet.")),
    )
    moody.provider.script_agent(RESEARCH, reply(use("library_list")), reply(say("REPORT: nothing.")))
    message(moody.client, film, "What do we have?")
    asked = moody.provider.asked(RESEARCH)
    assert len(asked) == 2 and "ToolSearch" not in offered(asked[0]) and "library_list" in offered(asked[0])
    assert {request.effort for request in asked} == {"low"}
    assert {request.effort for request in moody.provider.asked(AGENT_PROMPT)} == {"high"}


def test_a_tool_a_skill_and_a_subagent_switched_off_are_in_no_request_and_a_call_of_one_does_not_run(moody):
    film = new_project(moody.client)["id"]
    set_to(moody, tools={"library_list": {"on": False}}, skills={"filmcraft": {"on": False}}, agents={"research": {"on": False}})
    call = use("library_list")
    moody.provider.script(reply(say("Looking."), call), reply(say("Here it is.")))
    message(moody.client, film, "List the library")
    first, second = moody.provider.requests[-2:]
    assert "library_list" not in offered(first) and "research" not in json.dumps([tool.input_schema for tool in first.tools])
    skills = [tool.input_schema["properties"]["skill"]["enum"] for tool in first.tools if tool.name == "Skill"]
    assert skills and "filmcraft" not in skills[0]
    result = next(part for part in second.messages[-1]["parts"] if part["type"] == "tool_result")
    assert result["is_error"] and result["content"] == [text_part("There is no tool library_list.")]
    about = moody.client.get(f"/v1/projects/{film}/environment", headers=auth("alice-token")).json()
    assert "research" not in [one["name"] for one in about["agents"]] and "filmcraft" not in [one["name"] for one in about["skills"]]
    assert "library_list" in SPECS and "user_message" in kinds(moody.client, film)
