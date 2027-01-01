# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""A Three.js game changed in place, and shared by link: its world, its scripts, its props, and the public route.

The world is held to `game.json`'s tables by their field types alone, which a
small table of these tests' own exercises type by type, and the real tables
once through the tools. The tools write the manifest and ask the person's
page what it made of it (`game.settled`), which a stand-in tab answers; a
change made with no page open is still saved. A prop is built as a
character is, on the scripted fal's prop service, which answers and bills as
the real one did. Sharing makes a link only the owner can make or stop, and
`GET /v1/play/{id}` serves exactly the game, signed, to anyone, refusing
what it must. Run with `pytest moody/control`.
"""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
import contextlib
import copy
import json
import secrets
import threading
from typing import Any

import pytest

import agent as agent_module
import agent_games
import game
import service as service_module
from agent import TOOLS
from agent_tools import artifact_description
from genui import catalog as ui_catalog
from scripted_fal import PROP
from service import BUILD_STOPPED, GAME_UNSHARED, Refused
from test_api import (
    unmerged,
    SITE,
    Tab,
    auth,
    ended,
    events,
    fal_catalog,
    log_of,
    message,
    new_project,
    picture_entry,
    reply,
    said,
    say,
    studio,
    tool_results,
    use,
)

# The backends a test runs on, which pytest finds by name in this module
__all__ = ["fal_catalog", "studio"]

THREE = {"discipline": "games", "format": "Three.js game"}

# A table of these tests' own, one field of each type of the vocabulary, so the checks need none of the real names
TABLE: dict[str, Any] = {
    "tuning": {},
    "character": {},
    "prop": {"place": "spot", "picture_field": "mesh", "model_field": "mesh", "build_fields": {"started": "started", "finished": "finished", "failed": "failed"}},
    "scripts": {"limits": {"count": 2, "bytes": 64}},
    "world": {
        "look": {
            "tint": {"type": "color", "default": "#112233", "note": "The tint."},
            "haze": {"type": "number", "default": 5, "min": 0, "max": 10, "unit": "m", "note": "The haze."},
            "night": {"type": "flag", "default": False, "note": "Night."},
        },
        "thing": {
            "id": {"type": "text", "max": 40, "note": "Its id."},
            "shape": {"type": "choice", "choices": ["cube", "ball", "statue"], "note": "Its shape."},
            "spot": {"type": "vector", "size": 3, "min": -10, "max": 10, "unit": "m", "note": "Where it stands."},
            "paint": {"type": "color", "note": "Its paint."},
            "weight": {"type": "number", "min": 0, "max": 5, "note": "How heavy."},
            "style": {"type": "choice", "choices": ["matte", "shiny"], "note": "Its finish."},
            "hollow": {"type": "flag", "note": "Whether it is hollow.", "shapes": ["cube"]},
            "label": {"type": "text", "max": 8, "note": "Its label."},
            "mesh": {"type": "file", "kinds": ["glb"], "note": "Its model.", "shapes": ["statue"]},
        },
        "shapes": {"cube": {"note": "A cube."}, "ball": {"note": "A ball."}, "statue": {"note": "A statue."}},
        "base": [{"id": "floor-cube", "shape": "cube", "spot": [0, 0, 0]}, {"id": "ball", "shape": "ball"}],
        "limits": {"things": 4},
    },
}


@pytest.fixture
def tables(monkeypatch: pytest.MonkeyPatch) -> dict[str, Any]:
    """`game.json` replaced by this module's own table for one test."""
    table = copy.deepcopy(TABLE)
    monkeypatch.setattr(game, "definition", lambda: table)
    return table


def refusal(call: Any) -> Refused:
    """The refusal a call raises, which it must."""
    with pytest.raises(Refused) as raised:
        call()
    return raised.value


def test_each_type_of_the_vocabulary_takes_its_values_and_refuses_others_in_the_tables_words(tables):
    things = tables["world"]["thing"]
    files = ["cat.glb", "cat.png"]
    assert game.held("paint", things["paint"], "#AABBCC", files) == "#aabbcc", "a color compares in one case"
    assert game.held("spot", things["spot"], [1, -2.5, 10], files) == [1, -2.5, 10]
    assert game.held("mesh", things["mesh"], "cat.glb", files) == "cat.glb"
    for name, wrong in [
        ("paint", "red"), ("paint", "#abc"), ("weight", 6), ("weight", True), ("weight", float("nan")),
        ("spot", [1, 2]), ("spot", [1, 2, 11]), ("spot", "1,2,3"), ("style", "glossy"), ("hollow", 1),
        ("label", "much too long"), ("mesh", "cat.png"),
    ]:
        refused = refusal(lambda name=name, wrong=wrong: game.held(name, things[name], wrong, files))
        assert refused.status == 400 and refused.message.startswith(f"{name} is ") and things[name]["note"] in refused.message, (name, wrong)
    assert refusal(lambda: game.held("weight", things["weight"], 6, files)).message == "weight is a number from 0 to 5: How heavy."
    missing = refusal(lambda: game.held("mesh", things["mesh"], "dog.glb", files))
    assert "no file dog.glb" in missing.message and "cat.glb" in missing.message
    odd = refusal(lambda: game.held("x", {"type": "colour", "note": ""}, "#000000", files))
    assert odd.status == 500, "a type outside the vocabulary is the table's mistake, not the agent's"


def test_a_game_dresses_its_people_and_writes_its_words_and_takes_an_amount_of_blood_by_name():
    world, _ = game.world_changed(
        None, [], add=[{"id": "guard", "shape": "animal", "species": "person", "outfit": "soldier", "label": "Guardia"}],
        play={"action": "rifle", "gore": "much", "outfit": "robot", "downText": "{name} cayó"},
    )
    assert world["play"]["gore"] == "much" and world["play"]["downText"] == "{name} cayó"
    assert refusal(lambda: game.world_changed(world, [], play={"gore": 3})).status == 400
    assert refusal(lambda: game.world_changed(world, [], play={"outfit": "pirate"})).status == 400


def test_a_game_speaks_a_language_holds_a_board_both_ways_and_is_played_as_an_animal():
    world, _ = game.world_changed(
        None, [], add=[{"id": "menu", "shape": "sign", "text": "TACOS"}, {"id": "perro", "shape": "animal", "species": "dog"}],
        play={"language": "es", "span": [9, 14], "ride": "cat"},
    )
    assert world["play"]["language"] == "es" and world["play"]["span"] == [9, 14] and world["play"]["ride"] == "cat"
    assert game.world_changed(world, [], play={"span": 12})[0]["play"]["span"] == 12, "one number still holds"
    for wrong in ({"language": "xx"}, {"span": [9]}, {"span": [9, 14, 2]}, {"span": [9, "14"]}):
        assert refusal(lambda wrong=wrong: game.world_changed(world, [], play=wrong)).status == 400, wrong


def test_a_thing_tips_and_poses_a_player_carries_a_torch_and_an_empty_hint_is_kept():
    kid = {"id": "kid", "shape": "animal", "species": "person", "tilt": 30, "lean": -10, "pose": "dive"}
    world, _ = game.world_changed(None, [], add=[kid], play={"torch": True, "hintText": "", "ambience": "room"})
    assert world["things"][-1] == {**world["things"][-1], "tilt": 30, "lean": -10, "pose": "dive"}
    assert world["play"] == {"torch": True, "hintText": "", "ambience": "room"}
    assert refusal(lambda: game.world_changed(world, [], change=[{"id": "kid", "pose": "fly"}])).status == 400


def test_the_look_keeps_only_what_differs_and_refuses_a_setting_the_table_lacks(tables):
    assert game.looked({}, {"tint": "#FF0000", "haze": 5}) == {"tint": "#ff0000"}, "a default is not kept"
    assert game.looked({"tint": "#ff0000", "night": True}, {"tint": None}) == {"night": True}
    assert game.looked({}, {"tint": "#112233"}) == {}, "the default color, in either case, is not kept"
    unknown = refusal(lambda: game.looked({}, {"sky": "#000000"}))
    assert unknown.message == "The world's look has no setting sky. Its settings: tint, haze, night."


def test_a_first_change_starts_from_the_base_and_every_later_one_edits_one_list_by_id(tables):
    world, said_ = game.world_changed(None, [], add=[{"id": "box", "shape": "cube", "paint": "#FF00AA"}])
    assert [thing["id"] for thing in world["things"]] == ["floor-cube", "ball", "box"] and world["look"] == {}
    assert world["things"][2] == {"id": "box", "shape": "cube", "paint": "#ff00aa"} and said_ == ["added box"]
    world, said_ = game.world_changed(world, [], change=[{"id": "all", "hollow": True, "style": "shiny"}])
    assert [thing.get("hollow") for thing in world["things"]] == [True, None, True], "only cubes take hollow"
    assert all(thing["style"] == "shiny" for thing in world["things"])
    world, _ = game.world_changed(world, [], change=[{"id": ["box", "ball"], "style": None, "weight": 2}])
    assert "style" not in world["things"][2] and world["things"][1]["weight"] == 2 and world["things"][0]["style"] == "shiny"
    world, said_ = game.world_changed(world, [], remove=["ball"], look={"night": True})
    assert [thing["id"] for thing in world["things"]] == ["floor-cube", "box"] and world["look"] == {"night": True}
    assert said_ == ["removed ball", "look: night"]
    assert game.world_changed(world, [], reset=True) == (None, ["back to the base world and its default look"])
    again, _ = game.world_changed(world, [], reset=True, add=[{"shape": "ball"}])
    assert [thing["id"] for thing in again["things"]] == ["floor-cube", "ball", "ball-1"], "a thing given no id is named after its shape"


def test_a_change_the_tables_do_not_allow_is_refused_whole_and_changes_nothing(tables):
    world = game.base_world()
    before = copy.deepcopy(world)
    cases = [
        ({"add": [{"id": "Bad Id", "shape": "cube"}]}, 400, "slug"),
        ({"add": [{"id": "x", "shape": "pyramid"}]}, 400, "shape is one of cube, ball, statue"),
        ({"add": [{"id": "x", "shape": "ball", "hollow": True}]}, 400, "hollow is for cube only"),
        ({"add": [{"id": "x", "shape": "ball", "wings": 2}]}, 400, "a thing has no field wings"),
        ({"add": [{"id": "ball", "shape": "ball"}]}, 409, "already has ball"),
        ({"add": [{"id": "x", "shape": "ball", "started": 1}]}, 400, "A build writes its own fields"),
        ({"change": [{"id": "ghost", "paint": "#000000"}]}, 404, "no thing ghost"),
        ({"change": [{"id": "all", "mesh": "a.glb"}]}, 400, ""),
        ({"change": [{"id": "ball", "finished": 3}]}, 400, "build writes its own fields"),
        ({"remove": ["ghost"]}, 404, "no thing ghost"),
        ({"add": [{"shape": "ball"}, {"shape": "ball"}, {"shape": "ball"}]}, 413, "at most 4 things"),
        ({"look": {"haze": 11}}, 400, "haze is a number from 0 to 10 m"),
    ]
    for asked, status, words in cases:
        refused = refusal(lambda asked=asked: game.world_changed(world, [], **asked))
        assert refused.status == status and words in refused.message, (asked, refused.message)
    assert world == before


def test_every_problem_of_a_call_is_named_at_once_a_line_each(tables):
    world = game.base_world()
    refused = refusal(lambda: game.world_changed(
        world, [], look={"haze": 11, "fog": 1}, add=[{"id": "x", "shape": "ball", "hollow": True, "weight": 9}, {"id": "ball", "shape": "ball"}],
        change=[{"id": "ghost", "paint": "#000000"}, {"id": "all", "weight": 9}], remove=["spook"],
    ))
    lines = refused.message.split("\n")
    for words in ("no thing spook", "no thing ghost", "weight is a number", "hollow is for cube only, and x is a ball",
                  "x's weight is a number", "already has ball", "no setting fog", "haze is a number"):
        assert sum(words in line for line in lines) >= 1, (words, lines)
    assert len(lines) == 8, "one line each, and a change of every thing says its fault once"
    assert refused.status == 400 and world == game.base_world()


def test_the_plain_forms_a_call_is_written_in_are_taken():
    world, said = game.world_changed(
        None, [], play={"action": "rifle", "gore": True, "blood": True, "zoom": True},
        add=[{"shape": "animal", "kind": "boar", "count": 5, "spread": 20, "at": [0, 0, 4]},
             {"shape": "scenery", "species": "pine", "count": 9, "spread": 40}],
    )
    assert world["play"] == {"action": "rifle", "gore": "much"}, "the default red, and the weapon's own zoom, are not kept"
    boars = [thing for thing in world["things"] if thing["shape"] == "animal"]
    assert [thing["id"] for thing in boars] == [f"boar-{n}" for n in range(1, 6)] and "added boar-1…boar-5 (5)" in "; ".join(said)
    assert all(thing["species"] == "boar" and "count" not in thing and "spread" not in thing for thing in boars)
    assert len({tuple(thing["at"]) for thing in boars}) == 5
    assert all(abs(thing["at"][0]) <= 20 and (thing["at"][0] ** 2 + thing["at"][2] ** 2) ** 0.5 >= game.HERD_CLEAR - 0.02 for thing in boars)
    (pines,) = [thing for thing in world["things"] if thing["shape"] == "scenery"]
    assert (pines["kind"], pines["count"], pines["spread"]) == ("pine", 9, [40, 40])
    bloodless, _ = game.world_changed(world, [], play={"blood": False})
    assert bloodless["play"]["gore"] == "none"
    again, _ = game.world_changed(bloodless, [], play={"blood": True}, add=[{"shape": "animal", "count": 2}])
    assert "gore" not in again["play"] and [thing["id"] for thing in again["things"][-2:]] == ["deer-1", "deer-2"]
    crowd = refusal(lambda: game.world_changed(world, [], add=[{"shape": "animal", "count": 300}]))
    assert crowd.status == 413 and "at most 250 things" in crowd.message


def test_a_playground_given_an_action_or_its_own_ground_loses_its_blocks_unless_the_call_changes_them():
    block = game.world_tables()["base"][0]["id"]

    def ids(**asked: Any) -> list[str]:
        world, _ = game.world_changed(None, [], **asked)
        return [thing["id"] for thing in world["things"]]

    hunt, said = game.world_changed(None, [], play={"action": "rifle"}, add=[{"shape": "animal"}])
    assert [thing["id"] for thing in hunt["things"]] == ["animal-1"] and any("blocks out" in line for line in said)
    assert block not in ids(look={"ground": "grass"})
    assert block in ids(look={"sky": "#000000"}, add=[{"shape": "box"}]), "a jumping game keeps its blocks"
    assert block in ids(play={"action": "rifle"}, change=[{"id": "all", "color": "#808080"}])
    kept, _ = game.world_changed(None, [], play={"action": "rifle"}, change=[{"id": "all", "color": "#808080"}])
    later, _ = game.world_changed(kept, [], look={"ground": "snow"})
    assert [thing["id"] for thing in later["things"]] == [thing["id"] for thing in kept["things"]], "blocks a game kept stay"


def test_a_manifest_keeps_the_files_its_things_and_scripts_name_each_under_one_unique_name(tables):
    files, first = game.file_added([], "cat.glb", "u/p/a/1-cat.glb")
    files, same = game.file_added(files, "other.glb", "u/p/a/1-cat.glb")
    files, second = game.file_added(files, "cat.glb", "u/p/b/2-cat.glb")
    assert (first, same, second) == ("cat.glb", "cat.glb", "cat-2.glb")
    files, script = game.file_added(files, "coins.js", "u/p/game/3-coins.js")
    world, _ = game.world_changed(None, [file["name"] for file in files], add=[{"id": "cat", "shape": "statue", "mesh": "cat-2.glb"}])
    manifest = {"world": world, "scripts": [{"name": "coins", "file": script}], "files": files}
    assert [file["name"] for file in game.kept_files(manifest)] == ["cat-2.glb", "coins.js"], "a file nothing names goes"
    assert game.changed(None, tuning={})["world"] is None and game.changed({"rev": 3, "character": None, "tuning": {}})["scripts"] == [], (
        "a manifest from before worlds reads with an empty world, scripts, and files"
    )


def test_the_field_reference_the_agent_reads_is_drawn_from_the_tables_alone(tables):
    reference = game.world_reference()
    for line in ("- cube: A cube.", game.FIELDS_READ, "- tint: color (#112233). The tint.",
                 "- hollow (cube only): true or false. Whether it is hollow.", "- mesh (statue only): the name of one of the game's files (.glb)",
                 "A world holds at most 4 things."):
        assert line in reference, line
    assert "- id:" not in reference and "- shape:" not in reference


def test_the_real_tables_hold_the_base_world_and_the_tool_text_carries_them():
    tables = game.world_tables()
    world = game.base_world()
    for thing in world["things"]:
        assert game.thing_held(thing, []) == thing, "every base piece passes the tables as it is"
    assert game.prop()["place"] in tables["thing"] and game.prop()["shape"] in tables["shapes"]
    prop = game.prop()
    assert {*game.build_fields().values(), prop["picture_field"], prop["model_field"]} <= set(tables["thing"]), (
        "the program's table names every field a build fills"
    )
    described = next(tool for tool in TOOLS if tool["name"] == "game_world")["description"]
    assert game.world_reference() in described and "the character is never touched" in described
    for name in ("game_world", "game_prop", "game_script"):
        assert name in {tool["name"] for tool in TOOLS}
    assert "never" in artifact_description(ui_catalog()).split("Three.js")[-1], "the artifact tool says a game's changes never go there"


def settled_tab(studio: Any, project_id: str, position: list[float] | None = None, problems: list[dict[str, str]] | None = None) -> Tab:
    """A tab with the game open that answers `game.settled` as the studio does: the revision it applied, and what it made of it."""
    tab = Tab(studio, project_id, app="threejs")
    tab.say("ready")
    tab.replies["game.settled"] = lambda params: {
        "rev": params["rev"], "tier": "stand-in", "problems": problems or [], "position": position or [1.0, 0.0, -2.0],
    }
    return tab


def with_character(studio: Any, project_id: str) -> dict[str, Any]:
    """A game whose character is in, as a build left it, written as its log keeps it."""
    hero = picture_entry(studio, project_id, "@hero", "Pip")
    media = hero["media"][0]
    manifest = game.changed(None, character={
        "name": "Pip", "stage": "model", "image": {"name": media["name"], "path": media["path"]},
        "model": {"name": media["name"], "path": media["path"]}, "facing": -90, "started": 1.0, "finished": 2.0, "failed": None,
    }, tuning={"runSpeed": 7})
    studio.sessions.add_event(project_id, None, "game", manifest)
    return manifest


def test_one_game_world_call_restyles_the_world_in_place_and_answers_with_the_pages_report_and_a_picture(studio):
    client, model = studio.client, studio.model
    quest = new_project(client, **THREE)
    before = with_character(studio, quest["id"])
    tab = settled_tab(studio, quest["id"], problems=[{"where": "neon-sign", "message": "The glow is off on this device."}])
    restyle = use(
        "game_world",
        look={"sky": "#0b0720", "sunStrength": 0.3, "glow": True},
        add=[{"id": "disco-ball", "shape": "sphere", "at": [0, 5, 6], "size": [1.6, 1.6, 1.6], "metal": 1, "facets": True, "spin": 40},
             {"id": "neon-sign", "shape": "box", "at": [-13.3, 1, 2], "size": [0.2, 1, 4], "color": "#ff2bd6", "glow": 2}],
        change=[{"id": ["wall", "wall-corner"], "color": "#1a1030"}],
    )
    model.script(reply(restyle), reply(say("Neon night, with a disco ball.")))
    message(client, quest["id"], "make it cyberpunk and add a disco ball")

    *_, written = log_of(studio, quest["id"], "game")
    assert written["rev"] == before["rev"] + 1
    assert written["character"] == before["character"] and written["tuning"] == before["tuning"], "a world change never touches the character"
    assert written["world"]["look"] == {"sky": "#0b0720", "sunStrength": 0.3, "glow": True}
    ids = [thing["id"] for thing in written["world"]["things"]]
    assert ids[: len(game.base_world()["things"])] == [thing["id"] for thing in game.base_world()["things"]] and ids[-2:] == ["disco-ball", "neon-sign"]
    assert next(thing for thing in written["world"]["things"] if thing["id"] == "wall")["color"] == "#1a1030"
    assert written["scripts"] == [] and written["files"] == []
    assert [one["op"] for one in tab.requests] == ["call", "screenshot"] and tab.calls == [("game.settled", {"rev": written["rev"]})]
    result = tool_results(model.requests[1])[restyle["id"]]["content"]
    assert result[0]["type"] == "text" and result[1]["type"] == "image", "one call answers with the picture too"
    assert "The person's game shows it now." in result[0]["text"] and "neon-sign: The glow is off on this device." in result[0]["text"]
    facts = json.loads(result[0]["text"].splitlines()[-1])
    assert facts["seen"] is True and facts["rev"] == written["rev"] and facts["problems"][0]["where"] == "neon-sign"
    end = ended(client, quest["id"])[-1]
    assert end["ok"] and end["summary"].startswith("Changed the game's world: ")

    # The next turn is told the world thing by thing, and that the game is changed in place
    model.script(reply(say("Done.")))
    message(client, quest["id"], "thanks")
    state = said(model.requests[-1])[1]
    assert "It is the game: change it in place, never as an artifact, a page, or a file." in state
    assert '- disco-ball (sphere) at [0,5,6] size [1.6,1.6,1.6] metal 1 facets true spin 40' in state
    assert 'World: changed, ' in state and 'sky "#0b0720", sunStrength 0.3, glow true' in state and "Scripts: none" in state


def test_a_change_with_no_page_open_is_saved_and_said_unseen_and_a_thing_with_no_place_lands_ahead_of_the_player(studio):
    client, model = studio.client, studio.model
    quest = new_project(client, **THREE)
    add = use("game_world", add=[{"id": "crate", "shape": "box"}])
    model.script(reply(add), reply(say("Added.")))
    message(client, quest["id"], "add a crate")
    (written,) = log_of(studio, quest["id"], "game")
    crate = written["world"]["things"][-1]
    assert crate["at"] == [0.0, 0.0, game.PLACE_AHEAD], "no page: ahead of the world's middle"
    text = tool_results(model.requests[1])[add["id"]]["content"]
    assert agent_games.GAME_UNSEEN in text and json.loads(text.splitlines()[-1])["seen"] is False

    tab = settled_tab(studio, quest["id"], position=[3.0, 1.25, -2.0])
    two = use("game_world", add=[{"id": "a", "shape": "sphere"}, {"id": "b", "shape": "sphere"}])
    model.script(reply(two), reply(say("Added.")))
    message(client, quest["id"], "two balls")
    *_, after = log_of(studio, quest["id"], "game")
    placed = {thing["id"]: thing["at"] for thing in after["world"]["things"] if thing["id"] in ("a", "b")}
    ahead = round(-2.0 + game.PLACE_AHEAD, 2)
    assert placed == {"a": [2.0, 1.25, ahead], "b": [4.0, 1.25, ahead]}, "side by side, ahead of where the page says the player stands"
    assert tab.calls[0] == ("game.settled", {"rev": 1}), "the page is asked where the player is before the change"


def test_a_page_that_takes_the_change_and_does_not_answer_in_time_leaves_it_saved(studio, monkeypatch):
    monkeypatch.setattr(agent_games, "SETTLE_SECONDS", 0.2)
    client, model = studio.client, studio.model
    quest = new_project(client, **THREE)
    tab = settled_tab(studio, quest["id"])
    tab.answers = False
    night = use("game_world", look={"sunStrength": 0})
    model.script(reply(night), reply(say("Night.")))
    message(client, quest["id"], "make it night")
    (written,) = log_of(studio, quest["id"], "game")
    assert written["world"]["look"] == {"sunStrength": 0}
    text = tool_results(model.requests[1])[night["id"]]["content"]
    assert "The change is saved, and the page did not say what it made of it" in text
    assert ended(client, quest["id"])[-1]["ok"]


def test_game_world_refusals_write_nothing_and_a_change_to_what_already_is_writes_nothing(studio):
    client, model = studio.client, studio.model
    quest = new_project(client, **THREE)
    calls = [
        use("game_world"),
        use("game_world", add=[{"id": "x", "shape": "teapot"}]),
        use("game_world", look={"sky": "blue"}),
        use("game_world", change=[{"id": "nope", "color": "#000000"}]),
        use("game_world", look={"sky": game.world_tables()["look"]["sky"]["default"]}),
    ]
    model.script(*(reply(call) for call in calls), reply(say("No.")))
    message(client, quest["id"], "change things")
    ends = ended(client, quest["id"])
    assert [end["ok"] for end in ends] == [False, False, False, False, True]
    assert "sky is a color as \"#rrggbb\": Color of the sky overhead." in ends[2]["summary"]
    assert ends[4]["summary"] == "The world already is so"
    assert log_of(studio, quest["id"], "game") == []
    film = new_project(client)
    model.script(reply(use("game_world", look={"sunStrength": 0})), reply(say("No game.")))
    message(client, film["id"], "night")
    assert not ended(client, film["id"])[-1]["ok"] and log_of(studio, film["id"], "game") == []


def test_the_tool_answers_every_problem_of_a_call_and_writes_nothing(studio):
    client, model = studio.client, studio.model
    quest = new_project(client, **THREE)
    wrong = use("game_world", add=[{"id": "x", "shape": "teapot"}, {"id": "p", "shape": "picture", "image": "@nope"}],
                play={"action": "laser"}, remove=["ghost"])
    model.script(reply(wrong), reply(say("No.")))
    message(client, quest["id"], "change things")
    (end,) = ended(client, quest["id"])
    lines = end["summary"].split("\n")
    assert not end["ok"] and all(any(words in line for line in lines) for words in ("@nope", "action is one of", "no thing ghost", "x: shape is one of"))
    assert log_of(studio, quest["id"], "game") == []


def test_a_library_picture_comes_into_the_game_by_its_tag_and_goes_with_the_thing_that_named_it(studio):
    client, model = studio.client, studio.model
    quest = new_project(client, **THREE)
    poster = picture_entry(studio, quest["id"], "@poster", "Poster")
    put = use("game_world", add=[{"id": "poster", "shape": "picture", "at": [2, 0, 3], "image": "@poster"}])
    model.script(reply(put), reply(say("Up.")))
    message(client, quest["id"], "hang the poster")
    (written,) = log_of(studio, quest["id"], "game")
    media = poster["media"][0]
    assert written["files"] == [{"name": media["name"], "path": media["path"]}]
    assert written["world"]["things"][-1]["image"] == media["name"]
    model.script(reply(use("game_world", remove=["poster"])), reply(say("Down.")))
    message(client, quest["id"], "take it down")
    assert log_of(studio, quest["id"], "game")[-1]["files"] == [], "a file nothing names any more goes"


def test_a_script_is_kept_as_a_file_named_in_the_manifest_replaced_by_name_removed_and_held_to_the_limits(studio):
    client, model = studio.client, studio.model
    quest = new_project(client, **THREE)
    settled_tab(studio, quest["id"], problems=[{"where": "coins", "message": "line 3: score is not defined"},
                                               {"where": "disco-ball", "message": "Not this script's."}])
    song = picture_entry(studio, quest["id"], "@theme", "Theme")
    code = "game.onFrame(() => {});\n"
    write = use("game_script", name="coins", code=code, files=["@theme"])
    model.script(reply(write), reply(say("Coins.")))
    message(client, quest["id"], "add coins")
    (written,) = log_of(studio, quest["id"], "game")
    (script,) = written["scripts"]
    held = {file["name"]: file["path"] for file in written["files"]}
    assert script == {"name": "coins", "file": "coins.js", "files": [song["media"][0]["name"]]}
    assert studio.store.files[held["coins.js"]] == (code.encode(), "text/javascript")
    assert held["coins.js"].startswith(f"alice/{quest['id']}/game/") or f"/{quest['id']}/game/" in held["coins.js"]
    assert code not in json.dumps(written), "the code lives in the bucket, never in the event"
    text = tool_results(model.requests[1])[write["id"]]["content"]
    assert "coins: line 3: score is not defined" in text and "Not this script's" not in text, "only this script's problems"

    model.script(reply(use("game_script", name="coins", code="game.onFrame(() => 1);\n")), reply(say("Again.")))
    message(client, quest["id"], "fix it")
    replaced = log_of(studio, quest["id"], "game")[-1]
    assert [one["name"] for one in replaced["scripts"]] == ["coins"] and [file["name"] for file in replaced["files"]] == ["coins.js"]
    assert replaced["files"][0]["path"] != held["coins.js"], "each version is a file of its own, so an older manifest keeps its code"
    model.script(reply(use("game_script", name="coins", code="game.onFrame(() => 1);\n")), reply(say("Same.")))
    message(client, quest["id"], "write it again")
    assert log_of(studio, quest["id"], "game")[-1]["files"] == replaced["files"], "the same code keeps its path, so the page does not re-run it"

    too_big = "x" * (game.script_limits()["bytes"] + 1)
    model.script(reply(use("game_script", name="big", code=too_big), use("game_script", name="Bad Name", code="1"),
                       use("game_script", name="ghost", remove=True), use("game_script", name="coins", remove=True)),
                 reply(say("Done.")))
    message(client, quest["id"], "more")
    ends = ended(client, quest["id"])[-4:]
    assert [end["ok"] for end in ends] == [False, False, False, True]
    assert log_of(studio, quest["id"], "game")[-1]["scripts"] == [] and log_of(studio, quest["id"], "game")[-1]["files"] == []


def test_game_prop_builds_the_thing_picture_first_then_model_without_asking(studio, fal_catalog):
    client, model = studio.client, studio.model
    quest = new_project(client, asks=True, **THREE)
    before = with_character(studio, quest["id"])
    statue = picture_entry(studio, quest["id"], "@cat-statue", "Cat statue")
    settled_tab(studio, quest["id"])
    build = use("game_prop", image="@cat-statue", thing={"at": [-8.5, 0, 5], "size": [1, 1.4, 1]})
    model.script(reply(build), reply(say("A cat by the stairs.")))
    message(client, quest["id"], "put a statue of a cat next to the stairs")
    assert not any(e["kind"] == "approval" for e in events(client, quest["id"])["events"]), "spending is never asked about"
    ((endpoint, sent),) = fal_catalog.runs
    assert endpoint == PROP and statue["media"][0]["path"] in sent["image_url"] and sent["should_texture"] is True
    building, built = log_of(studio, quest["id"], "game")[-2:]
    thing = building["world"]["things"][-1]
    assert thing["id"] == "cat-statue" and thing["shape"] == "model" and thing["at"] == [-8.5, 0, 5] and thing["started"] > 0
    assert "model" not in thing and thing["image"] == statue["media"][0]["name"]
    done = built["world"]["things"][-1]
    assert done["model"].endswith(".glb") and done["finished"] >= done["started"] and done["image"] == thing["image"]
    assert {file["name"] for file in built["files"]} == {done["image"], done["model"]}
    assert built["character"] == before["character"]
    end = ended(client, quest["id"])[-1]
    assert end["ok"] and end["summary"].startswith("cat-statue in 3D in ")
    assert end["credits"] > 0, "charged as fal bills a build"
    kept = next(a for a in client.get(f"/v1/projects/{quest['id']}/library", headers=auth("alice-token")).json()["assets"] if a["tag"] == "@cat-statue")
    assert {media["kind"] for media in kept["media"]} == {"image", "file"}


def test_a_prop_whose_build_fails_keeps_its_picture_and_one_whose_turn_went_away_reads_as_stopped(studio, fal_catalog):
    client, model = studio.client, studio.model
    quest = new_project(client, **THREE)
    picture_entry(studio, quest["id"], "@cat-statue", "Cat statue")
    fal_catalog.answers[PROP] = {"model_glb": None, "thumbnail": None}
    model.script(reply(use("game_prop", image="@cat-statue", thing={"at": [0, 0, 3]})), reply(say("It failed.")))
    message(client, quest["id"], "a cat statue")
    failed = log_of(studio, quest["id"], "game")[-1]["world"]["things"][-1]
    assert failed["failed"] == game.NO_MODEL and failed["finished"] is not None and "model" not in failed and failed["image"]
    assert not ended(client, quest["id"])[-1]["ok"]

    # A build some earlier turn left unfinished reads as stopped, to the route and to the next turn
    current = log_of(studio, quest["id"], "game")[-1]
    left = copy.deepcopy(current)
    left["rev"] += 1
    left["world"]["things"][-1] = {key: value for key, value in failed.items() if key not in ("failed", "finished")}
    studio.sessions.add_event(quest["id"], "an-old-turn", "game", left)
    shown = client.get(f"/v1/projects/{quest['id']}/game", headers=auth("alice-token")).json()["game"]
    stopped = shown["world"]["things"][-1]
    assert stopped["failed"] == BUILD_STOPPED and stopped["finished"] == stopped["started"]


def test_the_log_serves_the_newest_game_whole_with_its_files_signed_and_older_ones_without_world_scripts_or_files(studio):
    client, model = studio.client, studio.model
    quest = new_project(client, **THREE)
    picture_entry(studio, quest["id"], "@poster", "Poster")
    model.script(reply(use("game_world", add=[{"id": "poster", "shape": "picture", "image": "@poster", "at": [1, 0, 1]}])), reply(say("One.")))
    message(client, quest["id"], "a poster")
    model.script(reply(use("game_world", look={"sunStrength": 0})), reply(say("Two.")))
    message(client, quest["id"], "night")
    games = [e["data"] for e in events(client, quest["id"])["events"] if e["kind"] == "game"]
    older, newest = games
    assert not set(game.EMPTY) - {"world", "scripts", "files"} - set(older) and not {"world", "scripts", "files"} & set(older)
    assert newest["world"]["look"] == {"sunStrength": 0}
    (file,) = newest["files"]
    assert set(file) == {"name", "url"} and file["url"].startswith("http") and "path" not in json.dumps(newest)
    route = client.get(f"/v1/projects/{quest['id']}/game", headers=auth("alice-token")).json()
    assert route["game"]["rev"] == newest["rev"] and route["game"]["files"][0]["url"].startswith("http") and route["share"] is None


def shared_game(studio: Any) -> tuple[dict[str, Any], str]:
    """A Three.js game with a world and a picture in it, shared by link: its project and its link's id."""
    client = studio.client
    quest = new_project(client, **THREE)
    poster = picture_entry(studio, quest["id"], "@poster", "Poster")
    files = [{"name": poster["media"][0]["name"], "path": poster["media"][0]["path"]}]
    world, _ = game.world_changed(None, [files[0]["name"]], add=[{"id": "poster", "shape": "picture", "image": files[0]["name"], "at": [1, 0, 1]}])
    studio.sessions.add_event(quest["id"], None, "game", game.changed(None, world=world, files=files))
    shared = client.post(f"/v1/projects/{quest['id']}/game/share", headers=auth("alice-token"))
    assert shared.status_code == 200, shared.text
    return quest, shared.json()["share"]


def test_sharing_makes_one_unguessable_link_for_its_owner_alone_and_stopping_it_ends_the_link(studio):
    client = studio.client
    quest, share = shared_game(studio)
    assert game.re.fullmatch(r"[A-Za-z0-9_-]{22}", share), "16 random bytes: 128 bits no one guesses"
    again = client.post(f"/v1/projects/{quest['id']}/game/share", headers=auth("alice-token")).json()
    assert again == {"share": share, "url": f"{SITE}/play/{share}"}, "sharing again gives the same link"
    assert client.get(f"/v1/projects/{quest['id']}/game", headers=auth("alice-token")).json()["share"] == share
    assert client.post(f"/v1/projects/{quest['id']}/game/share", headers=auth("bob-token")).status_code == 404
    assert client.delete(f"/v1/projects/{quest['id']}/game/share", headers=auth("bob-token")).status_code == 404
    assert client.post(f"/v1/projects/{quest['id']}/game/share").status_code in (401, 403)
    film = new_project(client)
    assert client.post(f"/v1/projects/{film['id']}/game/share", headers=auth("alice-token")).status_code == 409

    played = client.get(f"/v1/play/{share}")
    assert played.status_code == 200 and played.headers["cache-control"] == "no-store" and played.headers["x-robots-tag"] == "noindex"
    assert client.delete(f"/v1/projects/{quest['id']}/game/share", headers=auth("alice-token")).status_code == 204
    gone = client.get(f"/v1/play/{share}")
    assert gone.status_code == 404 and gone.json()["detail"] == GAME_UNSHARED == "This game is no longer shared."
    renewed = client.post(f"/v1/projects/{quest['id']}/game/share", headers=auth("alice-token")).json()["share"]
    assert renewed != share and client.get(f"/v1/play/{renewed}").status_code == 200 and client.get(f"/v1/play/{share}").status_code == 404


def test_the_play_route_serves_exactly_the_name_and_the_signed_game_to_anyone_and_writes_nothing(studio):
    client, store = studio.client, studio.store
    quest, share = shared_game(studio)
    logged = len(store.tables["project_events"])
    played = client.get(f"/v1/play/{share}").json()
    assert set(played) == {"name", "game", "web", "unreal", "now"} and played["unreal"] is False and played["name"] == quest["name"] and played["web"] is None
    (file,) = played["game"]["files"]
    assert set(file) == {"name", "url"} and file["url"].startswith("http")
    assert played["game"]["world"]["things"][-1]["image"] == file["name"]
    shown = json.dumps(played)
    for private in ("user_id", "turn_id", "permissions", "github", "path", "share", "alice"):
        assert private not in shown, private
    assert len(store.tables["project_events"]) == logged, "a reading writes nothing"


def test_the_play_route_refuses_unknown_stopped_and_malformed_links_and_a_project_that_plays_no_game(studio, monkeypatch):
    client, store = studio.client, studio.store
    quest, share = shared_game(studio)
    for asked in ("A" * 22, "short", "x" * 300, "%2e%2e", share[:-1] + "!"):
        answered = client.get(f"/v1/play/{asked}")
        assert answered.status_code == 404 and answered.json()["detail"] == GAME_UNSHARED, asked
    reads: list[dict[str, str]] = []
    real_rows = store.rows

    def counted(table: str, **query: str) -> list[dict[str, Any]]:
        if table == "projects" and "game_share" in query:
            reads.append(query)
        return real_rows(table, **query)

    monkeypatch.setattr(store, "rows", counted)
    client.get("/v1/play/bad shape")
    assert reads == [], "an id not shaped as one is never looked up"
    for _ in range(5):
        client.get(f"/v1/play/{'B' * 22}")
        client.get(f"/v1/play/{share}")
    assert len(reads) == 6, "a shared link is read once in its cache's time; an unknown one each time, and never kept"
    assert set(studio.sessions._played.kept) == {share}

    store.tables["projects"][quest["id"]].update(discipline="media", format="Film & TV")
    studio.sessions._played.kept.clear()
    assert client.get(f"/v1/play/{share}").status_code == 404, "a project whose kind plays no game is never served"


def test_the_play_route_signs_only_files_the_manifest_names_in_the_projects_own_folder(studio):
    client = studio.client
    quest, share = shared_game(studio)
    other = new_project(client, **THREE)
    secret = picture_entry(studio, other["id"], "@secret", "Secret")["media"][0]
    current = log_of(studio, quest["id"], "game")[-1]
    forged = {**current, "rev": current["rev"] + 1, "files": [*current["files"], {"name": "theirs.png", "path": secret["path"]},
                                                              {"name": "up.png", "path": f"x/{quest['id']}/../{other['id']}/a.png"}]}
    forged["character"] = {"name": "X", "stage": "image", "image": {"name": "theirs.png", "path": secret["path"]}, "model": None,
                           "facing": 0, "started": 1.0, "finished": 2.0, "failed": None}
    studio.sessions.add_event(quest["id"], None, "game", forged)
    studio.sessions._played.kept.clear()
    played = client.get(f"/v1/play/{share}").json()["game"]
    urls = {file["name"]: file["url"] for file in played["files"]}
    assert urls["theirs.png"] is None and urls["up.png"] is None and urls[current["files"][0]["name"]].startswith("http")
    assert played["character"]["image"] is None, "not even the character's picture is signed from another project"
    assert secret["path"] not in json.dumps(played)


def test_the_skill_and_every_text_the_agent_reads_say_the_game_on_the_screen_is_the_game():
    skill = unmerged((game.HERE.parent / "skills" / "games" / "SKILL.md").read_text())
    for held in ("game_world", "game_prop", "game_script", "references/game-scripts.md", "Share"):
        assert held in skill, held
    assert "can't change" not in skill and "has one character and one world" not in skill
    lines = game.state_lines(None, "browser:threejs")
    assert "never as an artifact, a page, or a file" in lines[0] and "World: the base world, unchanged" in "\n".join(lines)


def test_a_game_shared_before_its_first_change_plays_as_a_new_game(studio):
    client = studio.client
    quest = new_project(client, **THREE)
    share = client.post(f"/v1/projects/{quest['id']}/game/share", headers=auth("alice-token")).json()["share"]
    played = client.get(f"/v1/play/{share}").json()
    assert played["game"] == game.EMPTY, "the stand-in in the base world, which the play page can play"
    assert client.get(f"/v1/projects/{quest['id']}/game", headers=auth("alice-token")).json()["game"] is None


def test_a_flood_of_made_up_links_is_bounded_per_client_and_never_pushes_a_shared_link_out(studio, monkeypatch):
    client, store = studio.client, studio.store
    quest, share = shared_game(studio)
    assert client.get(f"/v1/play/{share}").status_code == 200
    reads: list[str] = []
    real_rows = store.rows

    def counted(table: str, **query: str) -> list[dict[str, Any]]:
        if table == "projects" and "game_share" in query:
            reads.append(query["game_share"])
        return real_rows(table, **query)

    monkeypatch.setattr(store, "rows", counted)
    answers = [client.get(f"/v1/play/{secrets.token_urlsafe(16)}").status_code for _ in range(100)]
    most = service_module.PLAY_LOOKUPS_PER_MINUTE
    assert len(reads) <= most and answers.count(429) >= 100 - most, "one client's reads of the database are bounded"
    assert set(studio.sessions._played.kept) == {share}, "no refusal is kept, so none evicts the shared link"
    assert client.get(f"/v1/play/{share}").status_code == 200, "the shared link still plays from its kept answer"


def test_the_route_serves_the_newest_game_whole_even_when_a_newer_one_lands_while_it_reads(studio):
    client, sessions = studio.client, studio.sessions
    quest, share = shared_game(studio)
    real = sessions.newest_game

    def racing(project: dict[str, Any], earlier: bool = False) -> list[dict[str, Any]]:
        found = real(project)
        current = log_of(studio, quest["id"], "game")[-1]
        sessions.add_event(quest["id"], None, "game", game.changed(current, tuning={"runSpeed": 7}))
        return found

    sessions.newest_game = racing
    played = client.get(f"/v1/play/{share}").json()["game"]
    assert {"world", "scripts", "files"} <= set(played) and played["files"][0]["url"]


def test_a_prop_named_after_a_tag_another_thing_holds_never_replaces_that_thing(studio, fal_catalog):
    client, model = studio.client, studio.model
    quest = new_project(client, **THREE)
    picture_entry(studio, quest["id"], "@pillar", "Marble pillar")
    base_pillar = next(thing for thing in game.base_world()["things"] if thing["id"] == "pillar")
    build = use("game_prop", image="@pillar")
    model.script(reply(build), reply(say("Built.")))
    message(client, quest["id"], "a marble pillar model")
    things = {thing["id"]: thing for thing in log_of(studio, quest["id"], "game")[-1]["world"]["things"]}
    assert things["pillar"] == base_pillar and things["pillar-1"]["shape"] == "model"
    assert "It is pillar-1, since the world's pillar is another thing" in tool_results(model.requests[1])[build["id"]]["content"]

    model.script(reply(use("game_prop", image="@pillar", thing={"id": "wall"})), reply(say("No.")))
    runs = len(fal_catalog.runs)
    message(client, quest["id"], "as the wall")
    refused = ended(client, quest["id"])[-1]
    assert not refused["ok"] and "The world already has wall" in refused["summary"] and len(fal_catalog.runs) == runs, "refused before anything is spent"


def test_a_prop_built_again_from_its_picture_replaces_its_earlier_model_where_it_stood(studio, fal_catalog):
    client, model = studio.client, studio.model
    quest = new_project(client, **THREE)
    picture_entry(studio, quest["id"], "@cat-statue", "Cat statue")
    model.script(reply(use("game_prop", image="@cat-statue", thing={"at": [-8.5, 0, 5], "turn": 90})), reply(say("One.")))
    message(client, quest["id"], "a cat statue")
    again = use("game_prop", image="@cat-statue")
    model.script(reply(again), reply(say("Again.")))
    message(client, quest["id"], "build it again")
    things = [thing for thing in log_of(studio, quest["id"], "game")[-1]["world"]["things"] if thing["shape"] == "model"]
    assert len(things) == 1 and things[0]["id"] == "cat-statue" and things[0]["at"] == [-8.5, 0, 5] and things[0]["turn"] == 90
    assert "It replaces the earlier model of @cat-statue" in tool_results(model.requests[-1])[again["id"]]["content"]


def test_a_props_thing_takes_library_tags_as_game_world_does(studio, fal_catalog):
    client, model = studio.client, studio.model
    quest = new_project(client, **THREE)
    picture_entry(studio, quest["id"], "@cat", "Cat")
    model.script(reply(use("game_prop", image="@cat", thing={"image": "@nothing-here"})), reply(say("No.")))
    message(client, quest["id"], "cat")
    assert not ended(client, quest["id"])[-1]["ok"] and not fal_catalog.runs, "a tag no entry has is refused before the build"


def test_a_page_that_answers_without_the_revision_leaves_the_change_saved_and_unseen(studio):
    client, model = studio.client, studio.model
    quest = new_project(client, **THREE)
    tab = settled_tab(studio, quest["id"])
    tab.replies["game.settled"] = lambda params: {"rev": None, "tier": None, "problems": [], "position": None}
    night = use("game_world", look={"sunStrength": 0})
    model.script(reply(night), reply(say("Saved.")))
    message(client, quest["id"], "night")
    text = tool_results(model.requests[1])[night["id"]]["content"]
    assert isinstance(text, str), "no picture of a game that did not take the change"
    assert "the person does not see it yet" in text and json.loads(text.splitlines()[-1])["seen"] is False
    assert [one["op"] for one in tab.requests] == ["call"]
    assert agent_games.SETTLE_SECONDS > 30, "longer than the page's own 30 s bound"


def test_a_world_holds_no_more_lights_than_the_table_allows(tables):
    tables["world"]["thing"]["light"] = {"type": "number", "min": 0, "max": 50, "note": "Its light."}
    tables["world"]["limits"] = {"things": 10, "lights": 2}
    dark = [{"id": f"lamp-{n}", "shape": "ball", "light": 0} for n in range(3)]
    world, _ = game.world_changed(None, [], add=dark)
    assert len(world["things"]) == 5, "a light of 0 gives none, so it does not count"
    lit = [{"id": f"lit-{n}", "shape": "ball", "light": 5} for n in range(3)]
    refused = refusal(lambda: game.world_changed(world, [], add=lit))
    assert refused.status == 413 and "at most 2 lights" in refused.message
    assert refusal(lambda: game.world_changed(world, [], change=[{"id": "all", "light": 1}])).status == 413


def test_the_same_script_written_again_changes_nothing(studio):
    client, model = studio.client, studio.model
    quest = new_project(client, **THREE)
    for _ in range(2):
        model.script(reply(use("game_script", name="coins", code="game.onFrame(() => {});\n")), reply(say("ok")))
        message(client, quest["id"], "coins")
    assert [manifest["rev"] for manifest in log_of(studio, quest["id"], "game")] == [1]
    assert ended(client, quest["id"])[-1]["summary"] == "The script already is so"


def test_a_turn_names_only_what_differs_from_the_base_world_which_the_tool_description_lists(tables):
    unchanged = "\n".join(game.state_lines(None, "browser:threejs"))
    assert "World: the base world, unchanged" in unchanged and "floor-cube" not in unchanged
    world, _ = game.world_changed(None, [], remove=["ball"], add=[{"id": "box", "shape": "cube"}])
    told = "\n".join(game.state_lines(game.changed(None, world=world), "browser:threejs"))
    assert "- box (cube)" in told and "- floor-cube" not in told and "Base things removed: ball" in told
    assert "- floor-cube (cube) spot [0,0,0]" in game.world_reference()
    assert game.id_from("@a-" + "b" * 37 + "-c", []) == "a-" + "b" * 37 and game.SLUG.fullmatch(game.id_from("@" + "x-" * 30, []))


def test_things_with_no_place_stand_ahead_along_the_way_the_player_faces_and_spread_across_it(studio):
    client, model = studio.client, studio.model
    quest = new_project(client, **THREE)
    tab = settled_tab(studio, quest["id"], position=[2.0, 0.0, 2.0])
    tab.replies["game.settled"] = lambda params: {"rev": params["rev"], "tier": "stand-in", "problems": [],
                                                  "position": [2.0, 0.0, 2.0], "facing": [1.0, 0.0, 0.0]}
    two = use("game_world", add=[{"id": "a", "shape": "sphere"}, {"id": "b", "shape": "sphere"}])
    model.script(reply(two), reply(say("Added.")))
    message(client, quest["id"], "two balls in front of me")
    placed = {thing["id"]: thing["at"] for thing in log_of(studio, quest["id"], "game")[-1]["world"]["things"] if thing["id"] in "ab"}
    ahead = 2.0 + game.PLACE_AHEAD
    assert placed == {"a": [ahead, 0.0, 3.0], "b": [ahead, 0.0, 1.0]}, "ahead along +x, side by side across it"
    content = tool_results(model.requests[1])[two["id"]]["content"]
    facts = json.loads((content if isinstance(content, str) else content[0]["text"]).splitlines()[-1])
    assert facts["facing"] == [1.0, 0, 0.0] and facts["player_at"] == [2.0, 0.0, 2.0]
    assert agent_games.facing_of({"facing": [0, 0, float("nan")]}) is None and agent_games.facing_of({"facing": [0, 1, 0]}) is None
    assert agent_games.facing_of(None) is None


def test_a_scripts_files_are_named_as_it_reads_them_and_a_renamed_one_is_said(studio):
    client, model = studio.client, studio.model
    quest = new_project(client, **THREE)
    picture_entry(studio, quest["id"], "@poster", "Poster")
    clash = picture_entry(studio, quest["id"], "@poster-two", "Poster two")["media"][0]
    model.script(reply(use("game_world", add=[{"id": "poster", "shape": "picture", "image": "@poster", "at": [1, 0, 1]}])), reply(say("Up.")))
    message(client, quest["id"], "a poster")
    held = log_of(studio, quest["id"], "game")[-1]["files"][0]["name"]
    studio.store.files[clash["path"]] = studio.store.files.get(clash["path"], (b"x", "image/png"))
    renamed_media = {**clash, "name": held}
    studio.store.tables["assets"][next(a for a, row in studio.store.tables["assets"].items() if row["tag"] == "@poster-two")]["media"] = [renamed_media]
    write = use("game_script", name="show", code="game.file('x');\n", files=["@poster-two"])
    model.script(reply(write), reply(say("Done.")))
    message(client, quest["id"], "a script")
    stem, _, ending = held.rpartition(".")
    text = tool_results(model.requests[-1])[write["id"]]["content"]
    assert f"It reads with game.file: {stem}-2.{ending}." in text and f"{held} is stored as {stem}-2.{ending}" in text
    model.script(reply(say("ok")))
    message(client, quest["id"], "thanks")
    assert f"Scripts: show (files {stem}-2.{ending})" in said(model.requests[-1])[1]


def test_the_field_reference_says_what_the_camera_shows():
    assert game.IN_VIEW in game.world_reference() and "about 3 m high" in game.IN_VIEW


def test_scripts_two_builders_write_at_the_same_moment_are_both_in_the_game(studio, monkeypatch):
    quest = new_project(studio.client, **THREE)
    project = studio.store.rows("projects", id=f"eq.{quest['id']}")[0]
    agent, turn = studio.agent, agent_module.Turn(studio.sessions, project, "turn-build", 3600)
    reading, both = agent.game_manifest, threading.Barrier(2)

    def slow(asked: Any) -> Any:
        """A reading that lets the other builder read the same game too, where nothing keeps it waiting."""
        found = reading(asked)
        with contextlib.suppress(threading.BrokenBarrierError):
            both.wait(0.5)
        return found

    monkeypatch.setattr(agent, "game_manifest", slow)
    monkeypatch.setattr(agent, "game_report", lambda turn, manifest, said, look, only=None: said)
    with ThreadPoolExecutor(2) as pool:
        list(pool.map(lambda name: agent.tool_game_script(turn, name, "game.onFrame(() => 1);\n"), ("north-gate", "south-gate")))
    assert {script["name"] for script in reading(turn)["scripts"]} == {"north-gate", "south-gate"}


PNG = b"\x89PNG\r\n\x1a\n" + b"0" * 64


def playing_tab(studio: Any, project_id: str, facts: dict[str, Any]) -> Tab:
    """A tab with the game open that answers `game.play` with `facts` and a picture, as the studio does."""
    tab = settled_tab(studio, project_id)

    def answer(asked: dict[str, Any]) -> dict[str, Any]:
        if asked["method"] != "game.play":
            return Tab.do_call(tab, asked)
        tab.calls.append((asked["method"], asked["params"]))
        return {"result": {"result": facts}, "files": [tab.upload(f"result-{asked['request']}-play.png", PNG, "image/png")]}

    tab.do_call = answer
    return tab


def test_a_game_is_given_a_weapon_and_played_through_the_page_which_answers_with_what_happened_and_a_picture(studio):
    client, model = studio.client, studio.model
    quest = new_project(client, **THREE)
    facts = {"seconds": 7, "shots": 3, "hits": 2, "down": 2, "left": 0, "ammo": 3, "won": True, "problems": [], "frameMs": 9}
    tab = playing_tab(studio, quest["id"], facts)
    armed = use("game_world", add=[{"id": "deer-1", "shape": "animal", "species": "deer", "at": [0, 0, 8]}], play={"action": "rifle", "goal": "clear"})
    check = use("game_play")
    model.script(reply(armed), reply(check), reply(say("Two deer down.")))
    message(client, quest["id"], "build a hunting game")

    (written,) = log_of(studio, quest["id"], "game")
    assert written["world"]["play"] == {"action": "rifle", "goal": "clear"}
    assert tab.calls[-1] == ("game.play", {"steps": [{"seconds": game.PLAY_SECONDS, "aim": "nearest", "fire": True}]})
    result = tool_results(model.requests[2])[check["id"]]["content"]
    assert json.loads(result[0]["text"].splitlines()[-1]) == facts and result[1]["type"] == "image"
    end = ended(client, quest["id"])[-1]
    assert end["ok"] and end["summary"] == "Played it: 2 hits from 3 shots, 2 down, won"


def test_one_game_world_call_builds_a_whole_game_with_its_scripts_and_refuses_it_whole_for_a_bad_one(studio):
    client, model = studio.client, studio.model
    quest = new_project(client, **THREE)
    bad = use("game_world", play={"view": "top", "move": "none"}, scripts=[{"name": "rules", "code": " "}])
    good = use(
        "game_world",
        add=[{"id": "card-a1", "shape": "tile", "at": [0, 0, 0], "size": [1, 0.2, 1.4], "icon": "star", "down": True}],
        play={"view": "top", "move": "none"},
        scripts=[{"name": "rules", "code": "game.onTap((thing) => thing && thing.set({ down: false }))"}],
    )
    again = use("game_world", scripts=[{"name": "rules", "code": "game.onTap((thing) => thing && thing.set({ down: false }))"}])
    model.script(reply(bad), reply(good), reply(again), reply(say("Flip the cards.")))
    message(client, quest["id"], "a memory card game")

    assert "whole code" in tool_results(model.requests[1])[bad["id"]]["content"]
    (written,) = log_of(studio, quest["id"], "game")
    assert written["world"]["play"] == {"view": "top", "move": "none"}
    assert [script["name"] for script in written["scripts"]] == ["rules"]
    assert [file["name"] for file in written["files"]] == ["rules.js"]
    assert "The script rules is written" in tool_results(model.requests[2])[good["id"]]["content"]
    assert "Nothing changed" in tool_results(model.requests[3])[again["id"]]["content"]


def test_a_game_no_page_has_open_is_said_to_be_untried_and_bad_steps_reach_no_page(studio):
    client, model = studio.client, studio.model
    quest = new_project(client, **THREE)
    closed = use("game_play")
    model.script(reply(closed), reply(say("Saved, not tried.")))
    message(client, quest["id"], "test it")
    assert "cannot be played now" in tool_results(model.requests[1])[closed["id"]]["content"]

    tab = settled_tab(studio, quest["id"])
    bad = use("game_play", steps=[])
    model.script(reply(bad), reply(say("Fixed.")))
    message(client, quest["id"], "test it again")
    assert "steps is a list" in tool_results(model.requests[3])[bad["id"]]["content"] and tab.calls == []


def test_a_browser_game_becomes_an_unreal_one_in_place_and_keeps_what_it_holds_and_its_link(studio):
    client, model = studio.client, studio.model
    quest, share = shared_game(studio)
    held = client.get(f"/v1/projects/{quest['id']}/library", headers=auth("alice-token")).json()["assets"]
    switch = use("project_kind", kind="Unreal Engine game")
    model.script(reply(switch), reply(say("Now building it in Unreal.")))
    message(client, quest["id"], "like full 3d unreal engine")

    project = client.get(f"/v1/projects/{quest['id']}", headers=auth("alice-token")).json()["project"]
    assert project["format"] == "Unreal Engine game" and project["id"] == quest["id"]
    assert client.get(f"/v1/projects/{quest['id']}/library", headers=auth("alice-token")).json()["assets"] == held
    said_of = tool_results(model.requests[1])[switch["id"]]["content"]
    assert "unreal skill" in said_of and "kept" in said_of
    assert 'call unreal_project.new at once with template "third-person"' in said_of and "no card of templates" in said_of
    assert log_of(studio, quest["id"], "library")[-1]["format"] == "Unreal Engine game"
    held_game = client.get(f"/v1/projects/{quest['id']}/game", headers=auth("alice-token")).json()
    assert held_game["game"]["world"] is not None and held_game["share"] == share, "its page still has the browser game to play"
    played = client.get(f"/v1/play/{share}").json()
    assert played["unreal"] is False and played["game"]["world"] is not None, "the link plays the browser game until a build is published"

    back = use("project_kind", kind="Three.js game")
    model.script(reply(back), reply(say("Back in the browser.")))
    message(client, quest["id"], "go back to the browser one")
    assert client.get(f"/v1/projects/{quest['id']}", headers=auth("alice-token")).json()["project"]["format"] == "Three.js game"
    assert client.get(f"/v1/projects/{quest['id']}/game", headers=auth("alice-token")).json()["game"]["world"] is not None


def test_a_hunt_seen_through_the_eyes_goes_to_unreal_as_the_first_person_shooter(studio):
    client, model = studio.client, studio.model
    quest = new_project(client, **THREE)
    hunt = use("game_world", play={"action": "rifle", "view": "first"}, add=[{"shape": "animal"}])
    switch = use("project_kind", kind="Unreal Engine game")
    model.script(reply(hunt), reply(switch), reply(say("Now in Unreal.")))
    message(client, quest["id"], "a hunting game, like full unreal")
    assert 'call unreal_project.new at once with template "shooter"' in tool_results(model.requests[2])[switch["id"]]["content"]


def test_a_browser_game_stays_one_where_cloud_engines_are_closed_and_a_kind_the_discipline_lacks_is_refused(studio, monkeypatch):
    client, model = studio.client, studio.model
    quest = new_project(client, **THREE)
    monkeypatch.setattr(studio.sessions, "paid_for", lambda profile: False)
    unreal, unknown = use("project_kind", kind="Unreal Engine game"), use("project_kind", kind="Board game")
    model.script(reply(unreal), reply(unknown), reply(say("Making the browser game better first.")))
    message(client, quest["id"], "full unreal please")
    results = tool_results(model.requests[1])[unreal["id"]]["content"]
    assert "cloud engines and video like this need a plan" in results and "what you will do instead" in results
    assert "kinds are" in tool_results(model.requests[2])[unknown["id"]]["content"]
    assert client.get(f"/v1/projects/{quest['id']}", headers=auth("alice-token")).json()["project"]["format"] == "Three.js game"


def test_a_flat_view_or_a_way_of_moving_takes_the_base_worlds_blocks_out():
    for play in ({"view": "side"}, {"view": "top", "move": "none"}, {"move": "drive"}):
        world, said = game.world_changed(None, [], play=play)
        assert world["things"] == []
        assert any("base world's blocks" in line for line in said)
    world, _ = game.world_changed(None, [], play={"move": "walk"})
    assert world["things"] == game.base_world()["things"]


def test_a_path_takes_places_in_the_worlds_meters_and_a_wrong_one_is_refused_in_plain_words():
    road = {"id": "road", "shape": "path", "points": [[0, 0], [20, 0, 5]], "width": 6, "style": "road", "ink": "#ffffff"}
    world, _ = game.world_changed(None, [], add=[road], remove=[one["id"] for one in game.base_world()["things"]])
    (made,) = world["things"]
    assert made["points"] == [[0, 0], [20, 0, 5]] and "at" not in made, "a path is where its points are"
    assert game.placed([road], (0, 0, 0), (0, 1)) == [road], "and is given no place in front of the player"
    for points, wanted in [
        (None, "a path needs points"),
        ("north", "points is a list of 2 to 64 places"),
        ([[1, 2]], "points has 1; it takes 2 to 64 places."),
        ([[0, 0]] * 65, "points has 65"),
        ([[0, 0], [1]], "points: place 2 is [1], not [x, z] or [x, y, z] from -500 to 500 m."),
        ([[0, 0], [1, "2"]], "points: place 2"),
        ([[0, 0], [0, 900]], "points: place 2"),
    ]:
        asked = {name: value for name, value in {**road, "points": points}.items() if value is not None}
        refused = refusal(lambda asked=asked: game.world_changed(None, [], add=[asked]))
        assert refused.status == 400 and wanted in refused.message, (points, refused.message)
    assert "points (path only): 2 to 64 [x,z]." in game.field_line("points", game.world_tables()["thing"]["points"])
