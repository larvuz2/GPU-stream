# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""A person's request for a game turned into a playable Unreal game in one call, and the card that offers the templates.

The machine's `selkies-modal-unreal-tool new` is faked as every other engine
command is (`FakeLauncher.answers`), so these hold what the control plane does
around it: which templates and names reach the machine, the start of Unreal
where none runs, what the agent and the page are told, and the time to play the
project's log keeps.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from agent import SPECS, UNREAL_TEMPLATES_KIND
from agent_tools import default_unreal_template, unreal_templates
from agent_unreal import reported_unreal
from service import UNREAL_VIEW
from test_api import (
    ALICE,
    auth,
    connect_alice,
    connect_epic,
    events,
    message,
    new_project,
    reply,
    running_unreal,
    said,
    say,
    screens,
    studio,
    tool_results,
    unreal_for_everyone,
    use,
)

__all__ = ["studio", "unreal_for_everyone"]

REGISTRY = json.loads((Path(__file__).resolve().parents[2] / "addons" / "modal" / "unreal" / "templates.json").read_text())


def made(project_id: str, name: str, template: str, playing: bool = True, **fields: Any) -> str:
    """What the machine prints for `selkies-modal-unreal-tool new`, as one line of JSON."""
    answer = {
        "ok": True, "project_path": f"/home/ubuntu/workspace/projects/{project_id}/{name}/{name}.uproject",
        "template": template, "prebuilt": True, "playing": playing, "seconds": {"copy": 2.1, "open": 41.5, "play": 3.2},
        "error": None, **fields,
    }
    return "Copying the template\n" + json.dumps(answer) + "\n"


def new_commands(launcher: Any) -> list[str]:
    """The commands that asked a machine for a new project."""
    return [command for _, command in launcher.commands if "selkies-modal-unreal-tool new" in command]


def test_the_tool_offers_exactly_the_registrys_templates_with_each_line_and_the_default():
    ids = [entry["id"] for entry in REGISTRY]
    schema = SPECS["unreal_new"]["input_schema"]
    assert schema["properties"]["template"]["enum"] == ids == [entry["id"] for entry in unreal_templates()]
    assert schema["required"] == ["template", "name"]
    assert all(entry["line"] in SPECS["unreal_new"]["description"] for entry in REGISTRY)
    assert default_unreal_template() == next(entry["id"] for entry in REGISTRY if entry["default"])


def test_a_running_unreal_makes_the_game_and_plays_it_in_one_call_and_the_log_keeps_the_time_to_play(studio, unreal_for_everyone):
    client, model, launcher = studio.client, studio.model, studio.launcher
    game, engine, sandbox = running_unreal(studio)
    launcher.answers.append(("selkies-modal-unreal-tool new", (0, made(game["id"], "DriftKing", "racing"))))
    making = use("unreal_new", template="racing", name="DriftKing")
    model.script(reply(making), reply(say("You are driving now.")))
    message(client, game["id"], "make me a racing game")

    answer = json.loads(tool_results(model.requests[-1])[making["id"]]["content"])
    assert new_commands(launcher) == [
        f"cd /home/ubuntu/workspace/projects/{game['id']} && selkies-modal-unreal-tool new racing DriftKing --play"
    ], "the picked template and the name reach the machine as they are, with play"
    assert answer["playing"] is True and answer["template"] == "racing" and answer["engine_id"] == engine["id"]
    assert answer["project_path"].endswith("/DriftKing/DriftKing.uproject")
    assert set(answer["seconds"]) >= {"engine_start", "copy", "open", "play", "from_message"}
    assert answer["seconds"]["from_message"] >= 0
    assert screens(client, game["id"]) == [{"engine_id": engine["id"], "stream": UNREAL_VIEW}], "the person watches it open"
    started = [e for e in events(client, game["id"])["events"] if e["kind"] == "engine"]
    assert started == [], "the Unreal already running is used, not a second"
    ended = next(e["data"] for e in events(client, game["id"])["events"] if e["kind"] == "tool_end" and "played" in e["data"])
    assert ended["summary"] == "DriftKing is playing"
    assert ended["played"]["template"] == "racing" and ended["played"]["seconds"]["open"] == 41.5
    assert ended["played"]["seconds"]["from_message"] >= ended["played"]["seconds"]["engine_start"]
    assert reported_unreal(model.requests[-1]["messages"]) == {answer["project_path"]}, (
        "the next turn does not send the agent to report the game it just made")


def test_unreal_is_started_on_the_cheapest_machine_that_runs_it_when_none_runs_and_then_the_game_plays(studio, unreal_for_everyone):
    """Where the deployment has not switched the builder tier on yet, the cheapest machine with the memory is one with a GPU."""
    client, model, launcher, store = studio.client, studio.model, studio.launcher, studio.store
    store.moody_ensure_profile(ALICE.id, ALICE.email, 60)["max_sessions"] = 1
    connect_alice(studio)
    connect_epic(studio)
    game = new_project(client, name="Hollow Path", discipline="games", format="Unreal Engine game")
    launcher.answers.append(("selkies-modal-unreal-tool new", (0, made(game["id"], "HollowPath", "third-person"))))
    making = use("unreal_new", template="third-person", name="HollowPath")
    model.script(reply(making), reply(say("Your hero is in the world.")))
    message(client, game["id"], "I want an adventure with this character")

    answer = json.loads(tool_results(model.requests[-1])[making["id"]]["content"])
    assert answer["playing"] is True
    ((session, tier, _),) = launcher.started
    assert session["app"] == "unreal" and tier["id"] == "t4", "the cheapest switched-on tier with the memory Unreal needs"
    assert [e["data"]["engine"]["app"] for e in events(client, game["id"])["events"] if e["kind"] == "engine"][:1] == ["unreal"]
    assert new_commands(launcher) == [
        f"cd /home/ubuntu/workspace/projects/{game['id']} && selkies-modal-unreal-tool new third-person HollowPath --play"
    ]


def test_a_name_or_template_the_control_plane_refuses_never_reaches_a_machine(studio, unreal_for_everyone):
    client, model, launcher = studio.client, studio.model, studio.launcher
    game, _, _ = running_unreal(studio)
    calls = [
        use("unreal_new", template="racing", name="Drift King; rm -rf ~"),
        use("unreal_new", template="racing", name="9Lives"),
        use("unreal_new", template="racing", name="A" * 21),
        use("unreal_new", template="../racing", name="DriftKing"),
    ]
    model.script(reply(*calls), reply(say("Pick another name.")))
    message(client, game["id"], "make me a racing game")

    results = [tool_results(model.requests[-1])[call["id"]] for call in calls]
    assert all(result["is_error"] for result in results)
    assert all("like EmberRidge" in result["content"] for result in results[:3])
    assert "third-person" in results[3]["content"], "a template it lacks is answered with those it has"
    assert new_commands(launcher) == [] and screens(client, game["id"]) == []


def test_the_machines_sentence_of_why_it_could_not_is_passed_on(studio, unreal_for_everyone):
    client, model, launcher = studio.client, studio.model, studio.launcher
    game, _, _ = running_unreal(studio)
    refusal = {"ok": False, "error": "A project called DriftKing is already in this folder.", "playing": False}
    launcher.answers.append(("selkies-modal-unreal-tool new", (1, json.dumps(refusal) + "\n")))
    making = use("unreal_new", template="racing", name="DriftKing")
    model.script(reply(making), reply(say("That name is taken.")))
    message(client, game["id"], "make me a racing game")

    told = tool_results(model.requests[-1])[making["id"]]
    assert told["is_error"] and json.loads(told["content"])["error"] == refusal["error"]
    ended = [e["data"] for e in events(client, game["id"])["events"] if e["kind"] == "tool_end"]
    assert ended[-1]["summary"] == f"DriftKing could not be made: {refusal['error']}" and "played" not in ended[-1]


def test_a_machine_with_no_answer_in_time_says_how_far_the_editor_is(studio, unreal_for_everyone):
    client, model, launcher = studio.client, studio.model, studio.launcher
    game, _, _ = running_unreal(studio)
    report = {"ok": True, "editor": "opening", "project": "DriftKing", "project_path": None, "phase": "compiling shaders",
              "mcp": False, "remote_control": False, "seconds": 90, "ready_in_seconds": 60, "detail": ""}
    launcher.answers.append(("selkies-modal-unreal-tool new", (124, "Copying the template\n")))
    launcher.answers.append(("selkies-modal-unreal-mcp status", (0, json.dumps(report) + "\n")))
    making = use("unreal_new", template="racing", name="DriftKing")
    model.script(reply(making), reply(say("Still opening.")))
    message(client, game["id"], "make me a racing game")

    told = tool_results(model.requests[-1])[making["id"]]
    answer = json.loads(told["content"])
    assert not told.get("is_error") and answer["playing"] is False
    assert answer["editor"]["phase"] == "compiling shaders" and "compiling shaders" in answer["note"]


def test_the_templates_card_carries_the_registry_and_a_pick_comes_back_naming_the_template(studio, unreal_for_everyone):
    client, model = studio.client, studio.model
    game, _, _ = running_unreal(studio)
    showing = use("unreal_templates")
    model.script(reply(say("Here are the kinds of game."), showing))
    message(client, game["id"], "make me an Unreal game")

    (card,) = [e["data"] for e in events(client, game["id"])["events"] if e["kind"] == "ui"]
    assert card["kind"] == UNREAL_TEMPLATES_KIND == "unreal_templates"
    assert card["templates"] == [{key: entry[key] for key in ("id", "name", "line")} for entry in REGISTRY]
    assert card["recommended"] == "third-person" and card["sets"] == "template"
    assert (card["instant"], card["waits"], card["submit"], card["media"]) == (True, True, None, [])
    assert card["decide_seconds"] > 0 and "spec" not in card and "html" not in card
    assert len(model.requests) == 1, "the card ends the turn"

    model.script(reply(say("Starting your racing game.")))
    locked = client.post(f"/v1/projects/{game['id']}/messages", headers=auth("alice-token"),
                         json={"text": "Racing", "ui": {"ui_id": card["ui_id"], "value": {"template": "racing"}}})
    assert locked.status_code == 202, locked.text
    words, _ = said(model.requests[-1])
    assert 'picked the template "racing"' in words and "unreal_project.new" in words


def test_only_one_question_or_card_waits_in_a_turn(studio, unreal_for_everyone):
    client, model = studio.client, studio.model
    game, _, _ = running_unreal(studio)
    asking, showing = use("ask_user", question="Which engine?", options=["Unreal", "Three.js"]), use("unreal_templates")
    model.script(reply(asking, showing))
    message(client, game["id"], "make me a game")
    kinds = [e["kind"] for e in events(client, game["id"])["events"]]
    assert kinds.count("ask") == 1 and "ui" not in kinds
