# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""The table of routes a first turn is handed where no kind's opening is: what it names, what it loads, and who gets it."""

from __future__ import annotations

import re
from typing import Any

import pytest

import toolbox
from agent import SPECS
from definitions import (
    ROUTES_REFERENCE, ROUTES_SKILL, deployed_skills, opening_card, routes_card, skills_directory,
)
import test_api as api
from test_api import unmerged, CATALOG
from test_loop import AGENT, PREFIX, message, new_project, reply, say, studio
from test_own_loop import moody

# The backends the tests run on, which pytest finds by name in this module
__all__ = ["moody", "studio"]

SKILLS = {skill.name: skill for skill in deployed_skills()}
CARD = routes_card(SKILLS[ROUTES_SKILL])
REFERENCE = SKILLS[ROUTES_SKILL].directory / ROUTES_REFERENCE
# The most the card may come to, since a first turn carries it in its state
CARD_CHARACTERS = 3500
# The rows of the card's table: the family and the cell of its first call
ROWS = [line.split("|")[1:3] for line in CARD.splitlines() if line.startswith("| ") and not line.startswith("| They want")]
PROJECTS = [("", ""), *((d["id"], chosen) for d in CATALOG.data["disciplines"] for chosen in ("", *d["formats"]))]
ROUTED = [project for project in PROJECTS if toolbox.routed(*project)]


def first_call(cell: str) -> str:
    """The tool a row's first thing is made with: the first one it names, or nothing where the reply itself is it."""
    return next((name for name in re.findall(r"`([a-z_]+)`", cell) if name in SPECS), "")


def test_the_card_is_short_enough_to_ride_a_first_turn_and_has_a_row_for_every_family():
    assert 0 < len(CARD) <= CARD_CHARACTERS
    assert len(ROWS) >= 11
    families = " ".join(family for family, _ in ROWS).lower()
    for family in ("game", "app", "3d object", "script", "logo", "plan", "song", "film", "background", "spreadsheet", "money"):
        assert family in families, family


def test_every_tool_skill_reference_command_and_model_the_card_names_is_in_the_tree():
    endpoints = (skills_directory() / "studio" / "references" / "generation.md").read_text()
    tool_kit = (skills_directory().parents[1] / "addons" / "modal" / "blender" / "blender_tool.py").read_text()
    sound = skills_directory().parents[1] / "addons" / "modal" / "sound" / "moody_sound" / "commands"
    for name in re.findall(r"`([^`]+)`", CARD):
        if name.startswith("fal-ai/"):
            assert f"`{name}`" in endpoints, name
        elif name.startswith("selkies-modal-blender-tool "):
            assert f'"{name.split()[1]}"' in tool_kit and "--glimpse" in tool_kit, name
        elif name.startswith("moody-sound "):
            assert (sound / f"{name.split()[1]}.py").is_file(), name
        elif name.startswith("."):
            continue
        else:
            assert unmerged(name) in SPECS or name in SKILLS, name
    whole = REFERENCE.read_text()
    for link in re.findall(r"\]\(([^)#]+)(?:#[^)]*)?\)", whole):
        assert (REFERENCE.parent / link).is_file(), link
    assert "[the routes](references/routes.md)" in SKILLS[ROUTES_SKILL].body
    assert "references/routes.md" in SKILLS[ROUTES_SKILL].description


def test_the_card_names_no_price_and_no_skill_of_another_track_by_its_files():
    assert not re.search(r"\b(cheap|cheaper|cheapest|expensive|price|credits|budget)\b", CARD.replace("cheapest route", ""), re.I)
    assert "skills/games/" not in REFERENCE.read_text() and "games/references" not in REFERENCE.read_text()


def test_the_disciplines_that_open_on_a_card_are_the_catalogs_and_only_a_project_without_one_is_routed():
    assert toolbox.OPENINGS == {d["id"] for d in CATALOG.data["disciplines"] if d.get("opening_skill")}
    for discipline, chosen in PROJECTS:
        opened = CATALOG.disciplines.get(discipline, {}).get("opening_skill")
        card = opening_card(SKILLS[opened], chosen) if opened and chosen else ""
        assert bool(card) != toolbox.routed(discipline, chosen), (discipline, chosen)
    games = CATALOG.disciplines["games"]["kinds"]
    assert any(kind.get("app") in CATALOG.game_apps for kind in games.values())


@pytest.mark.parametrize("discipline,chosen", ROUTED)
def test_every_routes_first_call_is_loaded_in_every_project_that_is_handed_the_card(discipline: str, chosen: str):
    start = toolbox.start(discipline, chosen)
    for family, cell in ROWS:
        call = first_call(cell)
        if call == "game_world" and not toolbox.plays(discipline, chosen):
            call = "artifact"
        assert not call or call in start, (discipline, chosen, family, call)
    # What a route needs beside its call: the person's file brought in, the machine's picture shown, a model run by name
    assert {"engine_import", "preview", "fal_run", "generate_image", "workspace", "generate_audio"} <= start


def test_a_game_can_only_be_started_where_one_can_be_played():
    assert "game_world" in toolbox.start("") and "game_world" in toolbox.start("games", "")
    for discipline, chosen in ROUTED:
        assert ("game_world" in toolbox.start(discipline, chosen)) == toolbox.plays(discipline, chosen)


def test_the_tools_a_routed_start_leaves_on_the_shelf_are_brought_by_the_skills_that_use_them():
    for skill in ("video", "cinematic", "movie", "cards", "games", "motion"):
        assert "show_ui" in toolbox.SKILLS[skill], skill
    for skill in ("video", "cinematic", "movie"):
        assert "show_take" in toolbox.SKILLS[skill], skill
    for skill in ("video", "cinematic"):
        assert "media_route" in toolbox.SKILLS[skill], skill
    assert "show_ui" in toolbox.brings("media_route", {"intent": "film"})
    assert toolbox.wanted_by("Skill", {"skill": "animated-short"}) == toolbox.wanted_by("Skill", {"skill": "video"}), "an old name brings what its page's guide does"


def carried(body: dict[str, Any]) -> list[str]:
    """The names of the tools a request of Claude's loop puts in front of the model."""
    return [tool["name"].removeprefix(PREFIX) for tool in body["tools"] if not tool.get("defer_loading")]


def strings(value: Any) -> str:
    """Every string a request holds, joined."""
    if isinstance(value, str):
        return value
    if isinstance(value, dict):
        value = list(value.values())
    return "\n".join(map(strings, value)) if isinstance(value, list) else ""


# What a person types, the project it is typed in, the tools its route needs, and words of the route's row
REQUESTS = [
    ("", "", "Make me a fishing game", ("game_world",), "A game"),
    ("design", "Logo", "A logo for my cafe", ("generate_image",), "Logo, poster"),
    ("", "", "Make me a sofa I can edit in Blender", ("workspace", "preview", "engine_import"), "A 3D object"),
]


@pytest.mark.parametrize("discipline,chosen,words,needed,row", REQUESTS)
def test_on_claudes_loop_a_first_request_carries_the_card_and_its_routes_tools(
    studio, discipline: str, chosen: str, words: str, needed: tuple[str, ...], row: str
):
    studio.agent.skills = deployed_skills()
    client, model = studio.client, studio.model
    made = new_project(client, discipline=discipline, format=chosen)["id"]
    model.script(AGENT, reply(say("On it.")))
    message(client, made, words)
    (first,) = model.asked(AGENT)
    told = strings(first["messages"])
    assert "## The routes" not in told and CARD in told and row in told
    assert set(needed) <= set(carried(first))


@pytest.mark.parametrize("discipline,chosen,words,needed,row", REQUESTS)
def test_on_moodys_loop_a_first_request_carries_the_card_and_its_routes_tools(
    moody, discipline: str, chosen: str, words: str, needed: tuple[str, ...], row: str
):
    moody.agent.skills = deployed_skills()
    made = api.new_project(moody.client, discipline=discipline, format=chosen)["id"]
    moody.provider.script(api.reply(api.say("On it.")))
    api.message(moody.client, made, words)
    first = moody.provider.requests[-1]
    told = strings([entry["parts"] for entry in first.messages])
    assert CARD in told and row in told
    assert set(needed) <= {tool.name for tool in first.tools if not tool.deferred}


def test_a_project_opened_by_its_kind_is_handed_the_kinds_card_and_no_routes_and_neither_is_a_second_turn(moody):
    moody.agent.skills = deployed_skills()
    building = api.new_project(moody.client, discipline="architecture", format="Building")["id"]
    moody.provider.script(api.reply(api.say("Hello.")), api.reply(api.say("Sure.")))
    api.message(moody.client, building, "A small cabin")
    told = strings([entry["parts"] for entry in moody.provider.requests[-1].messages])
    assert "The opening of this kind" in told and CARD not in told

    design = api.new_project(moody.client, discipline="design", format="Logo")["id"]
    moody.provider.script(api.reply(api.say("Hello.")), api.reply(api.say("Again.")))
    api.message(moody.client, design, "A logo")
    api.message(moody.client, design, "Now a poster")
    second = moody.provider.requests[-1]
    assert strings([entry["parts"] for entry in second.messages]).count(CARD) == 1, "once, with the first message"


def test_a_game_asked_for_in_a_project_with_no_kind_makes_it_a_game_project_and_plays(moody):
    moody.agent.skills = deployed_skills()
    made = api.new_project(moody.client, discipline="", format="")["id"]
    world = {"remove": ["all"], "look": {"ground": "grass"}, "add": [{"id": "pond", "shape": "box", "at": [0, 0, 6]}]}
    moody.provider.script(api.reply(api.use("game_world", **world)), api.reply(api.say("Cast your line.")))
    api.message(moody.client, made, "Make me a fishing game")
    log = api.events(moody.client, made)["events"]
    (ended,) = [event for event in log if event["kind"] == "tool_end"]
    assert ended["data"]["ok"], ended["data"]["summary"]
    assert [event["data"]["format"] for event in log if event["kind"] == "library" and "format" in event["data"]] == ["Three.js game"]
    assert any(event["kind"] == "game" for event in log)
    row = moody.store.rows("projects", id=f"eq.{made}")[0]
    assert (row["discipline"], row["format"]) == ("games", "Three.js game")


def test_a_game_is_refused_in_a_project_of_another_discipline_and_leaves_its_kind_alone(moody):
    moody.agent.skills = deployed_skills()
    made = api.new_project(moody.client, discipline="design", format="")["id"]
    moody.provider.script(api.reply(api.use("game_world", remove=["all"])), api.reply(api.say("A page instead.")))
    api.message(moody.client, made, "Make me a game")
    (ended,) = [event for event in api.events(moody.client, made)["events"] if event["kind"] == "tool_end"]
    assert not ended["data"]["ok"]
    assert moody.store.rows("projects", id=f"eq.{made}")[0]["discipline"] == "design"
