# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""What a conversation starts with, what waits on the shelf, and how it is loaded on both loops (`toolbox`)."""

from __future__ import annotations

import re
import json
from typing import Any

import pytest

import genui
import merged
import toolbox
from agent import SPECS, offered_tools
from agent_prompt import CLIP_STANDARD, TAKE_STANDARD
from agent_tools import OFFERED_NAMES
from agent_video import FILM_HOW
import test_api as api
from test_api import CATALOG
from definitions import deployed_skills
from models import ANTHROPIC, Model, Price
from provider_anthropic import AnthropicProvider
from history import text_part
from providers import Request, ToolDefinition
from test_own_loop import moody
from test_loop import AGENT, PREFIX, RESEARCH, events, message, new_project, reply, say, studio, use

# The backends the tests run on, which pytest finds by name in this module
__all__ = ["moody", "studio"]
# The most a start's tool definitions and shelf list may come to, in characters, whatever a project's kind
MOST_START = 45_000
KINDS = [("", ""), *((discipline["id"], chosen) for discipline in CATALOG.data["disciplines"] for chosen in ("", *discipline["formats"]))]


DEFINED = {name: definition for name, (definition, _) in offered_tools(SPECS).items()}


def carried_names(operations) -> list[str]:
    """The tools that offer some operations, each once."""
    return list(dict.fromkeys(merged.offered(name) for name in operations))


def size(name: str) -> int:
    """A tool's definition in a request, in characters."""
    spec = DEFINED[name]
    return len(json.dumps({"name": PREFIX + name, "description": spec["description"], "input_schema": spec["input_schema"]}, ensure_ascii=False))


def test_every_tool_the_table_names_exists_and_every_tool_has_its_few_words():
    assert set(toolbox.LINES) == set(OFFERED_NAMES)
    named = set(toolbox.CORE).union(*toolbox.KINDS.values(), *toolbox.FORMATS.values(), *toolbox.SKILLS.values(), *toolbox.APPS.values())
    assert named <= set(SPECS)
    assert set(toolbox.SKILLS) <= {skill.name for skill in deployed_skills()}
    assert set(toolbox.KINDS) <= {discipline["id"] for discipline in CATALOG.data["disciplines"]}
    assert set(toolbox.FORMATS) <= {chosen for discipline in CATALOG.data["disciplines"] for chosen in discipline["formats"]}


@pytest.mark.parametrize("discipline,chosen", KINDS)
def test_every_kind_starts_light_and_is_told_it_can_make_sound_video_3d_and_publish(discipline: str, chosen: str):
    start = toolbox.start(discipline, chosen)
    carried = carried_names(start)
    listed = toolbox.listing(set(OFFERED_NAMES) - set(carried))
    assert sum(map(size, carried)) + len(listed) <= MOST_START
    start = carried
    for name in ("generate_audio", "voice", "generate_video", "game_world", "engine_start", "social_post", "artifact", "unreal_publish"):
        assert name in start or re.search(rf"(\n|, ){name}\b", listed), name
    assert "Never say you lack one or ask for a plugin" in listed


def test_a_new_project_starts_with_the_routes_tools_and_no_shaders_or_unreal_and_each_kind_has_its_own():
    assert toolbox.start("") == (toolbox.CORE | toolbox.ROUTES | toolbox.PLAY) - toolbox.PLAY_WITHHELD
    assert not {name for name in toolbox.start("") if name.startswith(("shader", "unreal", "engine_start"))}
    assert toolbox.FILM <= toolbox.start("media", "Film & TV")
    assert toolbox.SOUND <= toolbox.start("music", "Song")
    assert "game_script" in toolbox.start("games", "Three.js game") and "unreal_open" not in toolbox.start("games", "Three.js game")
    assert "unreal_open" in toolbox.start("games", "Unreal Engine game")
    assert {"workspace", "engine_start"} <= toolbox.start("art", "3D object")


def test_planning_a_film_loads_what_its_opening_reads_with_and_planning_a_clip_loads_nothing():
    assert toolbox.brings("media_route", {"intent": "film"}) == ("treg_tools", "show_ui")
    assert toolbox.brings("media_route", {"intent": "clip"}) == ()


def test_what_a_skill_or_an_app_brings_is_written_out_whole_in_pieces_the_program_passes_on():
    for names in (*toolbox.SKILLS.values(), *toolbox.APPS.values()):
        names = carried_names(names)
        pieces = toolbox.written((PREFIX + name, DEFINED[name]["description"], DEFINED[name]["input_schema"]) for name in names)
        assert len(pieces) <= toolbox.PIECES and all(len(piece) <= toolbox.PIECE_CHARACTERS for piece in pieces)
        written = "".join(pieces)
        assert all(f"## {PREFIX}{name}\n" in written or f"## {PREFIX}{name} (part 1 of " in written for name in names), "none is left to be searched for"
    long = toolbox.written([("a", "x" * toolbox.PIECE_CHARACTERS, {}), ("b", "Short.", {})])
    assert "## a (part 1 of 2)" in long[0] and "## a (part 2 of 2)" in long[1] and "## b\n" in long[-1]
    assert sum(piece.count("x") for piece in long) == toolbox.PIECE_CHARACTERS
    assert all(len(piece) <= toolbox.PIECE_CHARACTERS for piece in long)
    huge = toolbox.written([("a", "x" * toolbox.PIECE_CHARACTERS * toolbox.PIECES, {}), ("b", "Short.", {})])
    assert "`select:a`" in huge[-1] and "## b\n" in huge[0]


def test_the_cards_reference_holds_the_whole_catalog_the_tool_says_briefly():
    reference = next(skill for skill in deployed_skills() if skill.name == "cards").directory / "references" / "components.md"
    assert genui.catalog().reference() in reference.read_text()
    assert len(genui.catalog().reference(brief=True)) < len(genui.catalog().reference())


def test_the_anthropic_api_is_sent_every_tool_with_the_shelf_deferred_and_a_search_answered_with_references():
    provider = AnthropicProvider("sk-ant-test")
    model = Model(id="claude-opus-5-6", provider=ANTHROPIC, label="Opus", context=1_000_000, max_output=128_000,
                  price=Price(input=4, output=20, cache_read=0.2, cache_write=8), can=frozenset(), efforts=None, loops=frozenset())
    tools = [ToolDefinition("zoo", "Loaded.", {"type": "object"}), ToolDefinition("ant", "Shelved.", {"type": "object"}, deferred=True)]
    found = {"type": "tool_result", "id": "c1", "content": [text_part("Within reach.")], "is_error": False, "references": ["ant"]}
    request = Request(model=model, system="s", messages=[{"role": "user", "parts": [found]}], tools=tools)
    body, _ = provider.body(request)
    assert [(tool["name"], tool.get("defer_loading", False)) for tool in body["tools"]] == [("ant", True), ("zoo", False)]
    assert body["messages"][0]["content"][0]["content"] == [{"type": "tool_reference", "tool_name": "ant"}]
    request.tools = tools[:1]
    body, _ = provider.body(request)
    assert body["messages"][0]["content"][0]["content"] == [{"type": "text", "text": "Within reach."}], (
        "no reference to a tool the request does not name, which the API refuses")


def loaded(body: dict[str, Any]) -> list[str]:
    """The names of the tools a request of the program's carries in front of the model."""
    return [tool["name"].removeprefix(PREFIX) for tool in body["tools"] if not tool.get("defer_loading")]


def test_on_claudes_loop_a_skill_hands_over_its_tools_a_cold_call_runs_and_the_start_holds_across_turns_and_projects(studio):
    client, model = studio.client, studio.model
    film = new_project(client)["id"]
    model.script(AGENT, reply(use("Skill", skill="filmcraft")), reply(use(f"{PREFIX}catalog", action="search", query="deer")),
                 reply(say("Done.")))
    message(client, film, "What do we have?")
    first, opened, ran = model.asked(AGENT)
    assert "generate_video" in loaded(first) and not {"shader_check", "unreal_open", "engine_exec"} & set(loaded(first))
    assert f"## {PREFIX}engine_exec\n" in json.dumps(opened["messages"]).replace("\\n", "\n")
    assert any(e["kind"] == "tool_end" and e["data"]["ok"] for e in events(client, film)["events"][-4:])
    log = events(client, film)["events"]
    assert [e["data"]["tool"] for e in log if e["kind"] == "tool_start"] == ["skill", "catalog_search"], "loading is no step"

    model.script(AGENT, reply(say("Still here.")))
    message(client, film, "And now?")
    resumed = model.asked(AGENT)[-1]
    assert f"## {PREFIX}engine_exec" in json.dumps(resumed["messages"]), "a resumed conversation keeps what it loaded"
    other = new_project(client)["id"]
    model.script(AGENT, reply(say("Hello.")))
    message(client, other, "Hi")
    hello = model.asked(AGENT)[-1]
    for body in (opened, ran, resumed, hello):
        # The program's own first block names its build and a digest of the first message, which no cache holds to
        assert json.dumps(body["tools"]) == json.dumps(first["tools"]) and body["system"][1:] == first["system"][1:]


def test_on_claudes_loop_a_subagent_is_given_every_tool_of_its_role_and_no_search(studio):
    client, model = studio.client, studio.model
    film = new_project(client)["id"]
    model.script(AGENT, reply(use("Agent", subagent_type="research", description="look", prompt="look")), reply(say("Done.")))
    model.script(RESEARCH, reply(say("Found.")))
    message(client, film, "Look it up")
    asked = model.asked(RESEARCH)[0]
    assert {"library_list", "library_upsert"} <= set(loaded(asked)) and "ToolSearch" not in loaded(asked)


def carried(request: Any) -> list[str]:
    """The names of the tools a request of Moody's loop puts in front of the model."""
    return [tool.name for tool in request.tools if not tool.deferred]


@pytest.mark.parametrize("defers", [False, True])
def test_on_moodys_loop_a_skill_a_search_and_a_cold_call_load_tools_without_changing_what_came_before(moody, defers: bool):
    moody.provider.defers = defers
    film = api.new_project(moody.client)["id"]
    moody.provider.script(
        api.reply(api.use("Skill", skill="filmcraft")),
        api.reply(api.use("video_frame", tag="@none")),
        api.reply(api.use("ToolSearch", query="select:media_edit")),
        api.reply(api.say("Done.")),
    )
    api.message(moody.client, film, "What do we have?")
    first, opened, ran, found = moody.provider.requests[-4:]
    assert "generate_video" in carried(first) and not {"engine_exec", "video_frame", "media_edit"} & set(carried(first))
    opening = json.dumps(opened.messages[-1])
    ran_words = json.dumps(ran.messages[-1])
    assert "There is no tool" not in ran_words, "a tool called before it is loaded runs"
    if defers:
        assert "## engine_exec" in opening.replace("\\n", "\n")
        assert found.messages[-1]["parts"][0]["references"] == ["media_edit"]
        assert all(request.tools == first.tools for request in (opened, ran, found)), "nothing loaded moves the start"
    else:
        assert "engine_exec" in carried(opened) and "video_frame" in carried(ran) and "media_edit" in carried(found)
        for before, after in ((first, opened), (opened, ran), (ran, found)):
            assert sorted(after.tools, key=lambda tool: (tool.late, tool.name))[: len(before.tools)] == (
                sorted(before.tools, key=lambda tool: (tool.late, tool.name))), "what is loaded goes after"
    assert all(request.system == first.system for request in (opened, ran, found))
    shown = [event["data"]["tool"] for event in api.events(moody.client, film)["events"] if event["kind"] == "tool_start"]
    assert "tool_search" not in shown, "loading is no step"

    moody.provider.script(api.reply(api.say("Still here.")))
    api.message(moody.client, film, "And now?")
    resumed = moody.provider.requests[-1]
    assert sorted(resumed.tools, key=lambda tool: (tool.late, tool.name)) == sorted(found.tools, key=lambda tool: (tool.late, tool.name)), (
        "a resumed conversation has what it loaded, in the order it loaded it")


# The numbers a take is held to, which the model has read before it writes one
STANDARD = ("18,000 to 22,000 characters", "10 to 15 shots", "five full parts", "1,000 to 1,300 words", "140 to 220 words")


def strings(value: Any) -> str:
    """Every string a request holds, joined."""
    if isinstance(value, str):
        return value
    if isinstance(value, dict):
        value = list(value.values())
    return "\n".join(map(strings, value)) if isinstance(value, list) else ""


def test_the_takes_standard_is_in_the_tool_its_refusal_and_what_a_film_skill_hands_over():
    assert all(number in TAKE_STANDARD for number in STANDARD)
    described = SPECS["show_take"]["description"]
    assert TAKE_STANDARD in described and CLIP_STANDARD in described and "shot-writing.md" in FILM_HOW
    for skill in ("video", "cinematic", "movie", "previs-film"):
        assert "show_take" in toolbox.SKILLS[skill]
        handed = toolbox.written(
            (PREFIX + name, DEFINED[name]["description"], DEFINED[name]["input_schema"]) for name in carried_names(toolbox.SKILLS[skill])
        )
        assert TAKE_STANDARD in "".join(handed), skill


def test_every_component_of_a_card_but_a_retired_one_is_listed_in_the_tool_that_writes_one_which_every_project_starts_with():
    listed = SPECS["show_ui"]["input_schema"]["properties"]["components"]["description"]
    assert "show_ui" in toolbox.CORE
    for name, entry in genui.catalog().components.items():
        assert (f"- {name}({genui.catalog().signature(entry['props'])}):" in listed) != bool(entry.get("retired")), name


def thin_take() -> dict[str, Any]:
    beats = [{"start": start, "end": start + 5, "action": "She waits.", "camera": "Medium, 50mm, locked off", "sound": "A clock."}
             for start in (0, 5, 10)]
    return {"take_id": "door", "title": "The knock", "model": "cinematic", "duration_seconds": 15, "aspect_ratio": "9:16",
            "references": [], "beats": beats}


def test_on_claudes_loop_the_standard_is_read_before_the_first_take_on_every_road(studio):
    client, model = studio.client, studio.model
    studio.agent.takes_first = studio.agent.takes_in_full = True
    film = new_project(client)["id"]
    model.script(AGENT, reply(say("Hi.")))
    message(client, film, "hola")
    (first,) = [tool for tool in model.asked(AGENT)[-1]["tools"] if tool["name"] == f"{PREFIX}show_take"]
    assert TAKE_STANDARD in first["description"] and not first.get("defer_loading")

    other = new_project(client, discipline="art", format="")["id"]
    model.script(AGENT, reply(use("show_take", title="The knock", look="as an anime", takes=[thin_take()])), reply(say("Rewriting.")))
    message(client, other, "Make it as an anime")
    assert TAKE_STANDARD in strings(model.asked(AGENT)[-1]["messages"]), "a cold call is sent back with the full numbers"

    third = new_project(client, discipline="art", format="")["id"]
    model.script(AGENT, reply(use("Skill", skill="filmcraft")), reply(say("Hm.")))
    message(client, third, "Open the editor")
    assert TAKE_STANDARD not in strings(model.asked(AGENT)[-1]["messages"])


@pytest.mark.parametrize("defers", [False, True])
def test_on_moodys_loop_the_standard_is_read_before_the_first_take_on_every_road(moody, defers: bool):
    moody.provider.defers = defers
    moody.agent.takes_first = moody.agent.takes_in_full = True
    film = api.new_project(moody.client)["id"]
    moody.provider.script(api.reply(api.say("Hi.")))
    api.message(moody.client, film, "hola")
    (first,) = [tool for tool in moody.provider.requests[-1].tools if tool.name == "show_take"]
    assert TAKE_STANDARD in first.description and not first.deferred

    other = api.new_project(moody.client, discipline="art", format="")["id"]
    moody.provider.script(api.reply(api.use("show_take", title="The knock", look="as an anime", takes=[thin_take()])),
                          api.reply(api.say("Rewriting.")))
    api.message(moody.client, other, "Make it as an anime")
    assert TAKE_STANDARD in strings([message["parts"] for message in moody.provider.requests[-1].messages])
