# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Unreal Engine on a machine without a GPU, the Unreal Editor's picture on one with a GPU, and the switch between them.

The machines' commands (`selkies-modal-unreal-tool handover`, `keep`,
`selkies-modal-unreal-preview`, `selkies-modal-unreal-mcp status`) are faked as
every other engine command is (`FakeLauncher.answers`), and the switch's job
runs inline in the request that asks for it (`InlineJobs.handover`), so these
hold what the control plane does around them: which tier Unreal starts on and
with which picture, that a project has one Unreal engine, the steps of a switch
and what each refusal and failure leaves running, what the agent's tools take
and send to a machine, what a turn is told, and the play site's health check.
"""

from __future__ import annotations

import json
import os
import re
import shlex
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pytest

from agent import SPECS
from agent_unreal import NO_PICTURE_NOTE
from service import GAME_VIEW, UNREAL_VIEW
from playsite import create_site
from service import (
    HANDOVER_PUBLISH,
    HANDOVER_UNDER_WAY,
    HANDOVER_UNSAVED,
    PICTURE_BOARD,
    PICTURE_STREAM,
)
import service as service_module
from test_api import (
    ALICE,
    CATALOG,
    PNG,
    auth,
    connect_alice,
    connect_epic,
    events,
    message,
    new_project,
    previews,
    probe,
    reply,
    say,
    screens,
    studio,
    tool_results,
    turn_state,
    unreal_for_everyone,
    use,
    with_config,
)
from test_web import asked

__all__ = ["studio", "unreal_for_everyone"]

WITH_BUILDER = frozenset({"cpu", "builder", "t4"})


def unreal_game(studio: Any, tier: str | None = "builder", sessions: int = 1) -> tuple[dict[str, Any], dict[str, Any] | None]:
    """A Games project on a deployment that switched the builder tier on, and its Unreal engine on `tier`, or none."""
    with_config(studio, tiers=WITH_BUILDER)
    studio.store.moody_ensure_profile(ALICE.id, ALICE.email, 60)["max_sessions"] = sessions
    connect_alice(studio)
    connect_epic(studio)
    game = new_project(studio.client, name="Ember Ridge", discipline="games", format="Unreal Engine game")
    if tier is None:
        return game, None
    started = studio.client.post(f"/v1/projects/{game['id']}/engines", headers=auth("alice-token"), json={"app": "unreal", "tier": tier})
    assert started.status_code == 200, started.text
    return game, started.json()["engine"]


def handovers(client: Any, project_id: str) -> list[str]:
    """The states a project's switches of machines went through, as its log told the page."""
    return [event["data"]["state"] for event in events(client, project_id)["events"] if event["kind"] == "unreal_handover"]


def editor(client: Any, project_id: str, method: str = "post", token: str = "alice-token", **body: Any) -> Any:
    """Open (`post`) or close (`delete`) the Unreal Editor of a project through its route."""
    if method == "post":
        return client.post(f"/v1/projects/{project_id}/unreal/editor", headers=auth(token), json=body or None)
    return client.delete(f"/v1/projects/{project_id}/unreal/editor", headers=auth(token))


def machine_commands(launcher: Any, text: str) -> list[tuple[str, str]]:
    """The commands sent to machines that contain `text`, with the Sandbox each went to."""
    return [(sandbox, command) for sandbox, command in launcher.commands if text in command]


# The catalog


def test_the_builder_tier_has_no_gpu_and_the_memory_unreal_needs_and_unreal_starts_there_by_default():
    builder = CATALOG.tiers["builder"]
    assert (builder["gpu"], builder["cpu"], builder["memory_gb"], builder["cost_usd_hour"]) == (None, 4, 16, 0.85)
    assert [tier["id"] for tier in CATALOG.data["tiers"]][:3] == ["cpu", "builder", "t4"], "listed from the cheapest"
    unreal = CATALOG.apps["unreal"]
    assert "requires_gpu" not in unreal and (unreal["min_memory_gb"], unreal["default_tier"]) == (16, "builder")
    assert CATALOG.unreal_tiers({"cpu", "builder", "t4", "l4"}) == ["builder", "t4", "l4"], "the default first, then by cost"
    assert CATALOG.editor_tiers({"cpu", "builder", "t4", "l4"}) == ["t4", "l4"]
    assert (CATALOG.unreal_picture("builder"), CATALOG.unreal_picture("t4")) == (PICTURE_BOARD, PICTURE_STREAM)


def test_a_deployment_that_has_not_switched_the_builder_tier_on_starts_unreal_on_its_cheapest_gpu():
    assert CATALOG.unreal_tiers({"cpu", "t4", "a10"}) == ["t4", "a10"], "cpu lacks the memory; builder is not on"
    assert CATALOG.unreal_tiers({"cpu"}) == [] and CATALOG.editor_tiers({"cpu", "builder"}) == []


def test_with_no_default_tier_switched_on_unreal_starts_on_the_cheapest_tier_with_its_memory(monkeypatch):
    monkeypatch.setitem(CATALOG.apps["unreal"], "default_tier", "nowhere")
    assert CATALOG.unreal_tiers({"cpu", "builder", "t4"}) == ["builder", "t4"]
    monkeypatch.setitem(CATALOG.apps["unreal"], "min_memory_gb", 20)
    assert CATALOG.unreal_tiers({"cpu", "builder", "t4", "a10"}) == ["a10"], "a tier short of the memory is never offered"


# Starting Unreal Engine


def test_unreal_starts_without_a_picture_on_the_builder_tier_and_streams_its_desktop_alone(studio, unreal_for_everyone):
    client, launcher = studio.client, studio.launcher
    game, engine = unreal_game(studio)
    assert engine["picture"] == PICTURE_BOARD and "streams" not in engine
    ((_, tier, _),) = launcher.started
    assert tier["id"] == "builder"
    listed = client.get(f"/v1/projects/{game['id']}/engines", headers=auth("alice-token")).json()["engines"]
    assert [(one["picture"], "streams" in one) for one in listed] == [(PICTURE_BOARD, False)]
    link = lambda stream: client.post(f"/v1/sessions/{engine['id']}/link", headers=auth("alice-token"), json={"stream": stream})
    assert link("Desktop").status_code == 200 and link("Unreal").status_code == 404, "no editor picture to link"


def test_unreal_refuses_a_tier_without_its_memory_whatever_its_gpu(studio, unreal_for_everyone):
    game, _ = unreal_game(studio, tier=None)
    refused = studio.client.post(f"/v1/projects/{game['id']}/engines", headers=auth("alice-token"), json={"app": "unreal", "tier": "cpu"})
    assert (refused.status_code, refused.json()["detail"]) == (400, "Unreal Engine needs a machine with 16 GB of memory or more.")


def test_a_project_has_one_unreal_engine_and_a_second_is_refused_with_how_to_watch_the_first(studio, unreal_for_everyone):
    client, launcher = studio.client, studio.launcher
    game, engine = unreal_game(studio, sessions=3)
    for tier in ("builder", "t4"):
        second = client.post(f"/v1/projects/{game['id']}/engines", headers=auth("alice-token"), json={"app": "unreal", "tier": tier})
        assert second.status_code == 409
        assert second.json()["detail"] == (
            "This project's Unreal Engine is open already: use that one, or stop it first. "
            "To watch it work, choose Open Unreal Editor."
        )
    assert len(launcher.started) == 1
    blender = client.post(f"/v1/projects/{game['id']}/engines", headers=auth("alice-token"), json={"app": "blender", "tier": "cpu"})
    assert blender.status_code == 200, "other apps run beside it"
    other = new_project(client, name="Second Game", discipline="games", format="Unreal Engine game")
    elsewhere = client.post(f"/v1/projects/{other['id']}/engines", headers=auth("alice-token"), json={"app": "unreal", "tier": "builder"})
    assert elsewhere.status_code == 200, "one per project, not per account"
    client.delete(f"/v1/sessions/{engine['id']}", headers=auth("alice-token"))
    again = client.post(f"/v1/projects/{game['id']}/engines", headers=auth("alice-token"), json={"app": "unreal", "tier": "t4"})
    assert again.status_code == 200 and again.json()["engine"]["picture"] == PICTURE_STREAM


# Switching machines


def test_opening_the_editor_saves_stops_and_starts_the_gpu_machine_and_puts_its_picture_on_the_screen(studio, unreal_for_everyone):
    client, launcher = studio.client, studio.launcher
    game, engine = unreal_game(studio)
    opened = editor(client, game["id"])
    assert opened.status_code == 202, opened.text
    answer = opened.json()
    assert answer["engine"]["id"] == engine["id"], "the engine that was open"
    handover = answer["handover"]
    assert (handover["state"], handover["to"], handover["tier"], handover["from_engine_id"]) == ("done", PICTURE_STREAM, "t4", engine["id"])
    assert handovers(client, game["id"]) == ["saving", "stopping", "starting", "opening", "done"]

    ((sandbox, saved),) = machine_commands(launcher, "selkies-modal-unreal-tool")
    folder = f"/home/ubuntu/workspace/projects/{game['id']}"
    assert sandbox == "sb-1" and saved.startswith(f"cd {shlex.quote(folder)} && selkies-modal-unreal-tool handover --nonce ")
    assert len(saved.rsplit(" ", 1)[-1]) == 32, "a nonce of the control plane's own"
    assert launcher.stopped == ["sb-1"]
    assert [tier["id"] for _, tier, _ in launcher.started] == ["builder", "t4"]
    assert machine_commands(launcher, "selkies-modal-unreal-mcp status --wait") == [("sb-2", "selkies-modal-unreal-mcp status --wait 180")]
    new = handover["engine_id"]
    assert new != engine["id"] and screens(client, game["id"])[-1] == {"engine_id": new, "stream": UNREAL_VIEW}
    listed = client.get(f"/v1/projects/{game['id']}/engines", headers=auth("alice-token")).json()["engines"]
    running = [one for one in listed if one["status"] == "running"]
    assert [(one["id"], one["picture"]) for one in running] == [(new, PICTURE_STREAM)]
    assert [stream["name"] for stream in running[0]["streams"]] == ["Desktop", "Unreal"]
    project = client.get(f"/v1/projects/{game['id']}", headers=auth("alice-token")).json()["project"]
    assert project["unreal_handover"]["state"] == "done" and project["unreal_handover"]["ended"]

    closed = editor(client, game["id"], "delete")
    assert closed.status_code == 202, closed.text
    back = closed.json()["handover"]
    assert (back["state"], back["to"], back["tier"]) == ("done", PICTURE_BOARD, "builder")
    assert screens(client, game["id"])[-1] == {"engine_id": back["engine_id"], "stream": GAME_VIEW}
    assert launcher.stopped == ["sb-1", "sb-2"] and [tier["id"] for _, tier, _ in launcher.started] == ["builder", "t4", "builder"]


def test_the_switch_starts_its_next_machine_only_once_the_saves_nonce_reached_the_volume(studio, unreal_for_everyone, monkeypatch):
    client, launcher = studio.client, studio.launcher
    game, _ = unreal_game(studio)
    read: list[str] = []

    def volume(path: str) -> bytes | None:
        read.append(path)
        (_, saved), = machine_commands(launcher, "handover --nonce")
        return json.dumps({"nonce": saved.rsplit(" ", 1)[-1]}).encode() if len(read) > 1 else None

    monkeypatch.setattr(service_module, "HANDOVER_LOOK_SECONDS", 0.0)
    studio.sessions.reads_volume = volume
    assert editor(client, game["id"]).json()["handover"]["state"] == "done"
    assert read == [f"users/{ALICE.id}/projects/{game['id']}/.moody/handover.json"] * 2, "looked at again until it showed"


def test_a_save_that_never_reaches_the_volume_starts_no_machine_and_says_the_work_is_saved(studio, unreal_for_everyone, monkeypatch):
    client, launcher = studio.client, studio.launcher
    game, _ = unreal_game(studio)
    monkeypatch.setattr(service_module, "HANDOVER_ARRIVAL_SECONDS", 0.0)
    studio.sessions.reads_volume = lambda path: b'{"nonce": "an-older-one"}'
    handover = editor(client, game["id"]).json()["handover"]
    assert (handover["state"], handover["error"]) == ("failed", "Your work is saved; open the editor again in a minute.")
    assert len(launcher.started) == 1 and launcher.stopped == ["sb-1"]
    again = editor(client, game["id"])
    assert again.status_code == 202, "a failed switch holds nothing: with no engine open, the editor's machine is started"
    assert again.json()["handover"] is None and again.json()["engine"]["picture"] == PICTURE_STREAM


def test_a_machine_from_before_the_switch_quits_its_editor_with_keep_and_its_files_are_given_time(studio, unreal_for_everyone, monkeypatch):
    client, launcher = studio.client, studio.launcher
    game, _ = unreal_game(studio)
    waits: list[float] = []
    monkeypatch.setattr(service_module, "HANDOVER_COMMIT_SECONDS", 7.0)
    monkeypatch.setattr(service_module.time, "sleep", waits.append)
    launcher.answers.append(("handover --nonce", (2, "usage: selkies-modal-unreal-tool {keep,new,publish} ...\n")))
    read: list[str] = []
    studio.sessions.reads_volume = lambda path: read.append(path)
    assert editor(client, game["id"]).json()["handover"]["state"] == "done"
    tools = [command.split(" && ", 1)[1] for _, command in machine_commands(launcher, "selkies-modal-unreal-tool")]
    assert tools[0].startswith("selkies-modal-unreal-tool handover --nonce ") and tools[1:] == ["selkies-modal-unreal-tool keep --quit"]
    assert 7.0 in waits and read == [], "no nonce to wait for: the fixed wait in its place"


def test_a_save_that_fails_leaves_the_machine_running_as_it_was(studio, unreal_for_everyone):
    client, launcher = studio.client, studio.launcher
    game, engine = unreal_game(studio)
    launcher.answers.append(("handover --nonce", (1, json.dumps({"ok": False, "error": "The level could not be written."}) + "\n")))
    handover = editor(client, game["id"]).json()["handover"]
    assert (handover["state"], handover["error"]) == ("failed", f"{HANDOVER_UNSAVED} The level could not be written.")
    assert handovers(client, game["id"]) == ["saving", "failed"]
    assert launcher.stopped == [] and len(launcher.started) == 1
    listed = client.get(f"/v1/projects/{game['id']}/engines", headers=auth("alice-token")).json()["engines"]
    assert [(one["id"], one["status"]) for one in listed] == [(engine["id"], "running")]


def test_a_next_machine_the_account_cannot_start_ends_the_switch_with_why(studio, unreal_for_everyone):
    client, launcher = studio.client, studio.launcher
    game, _ = unreal_game(studio)
    original = launcher.start

    def refuse_gpu(session, tier, region, **rest):
        if tier["id"] == "t4":
            raise RuntimeError("Please add a payment method to use T4 GPU sandboxes.")
        return original(session, tier, region, **rest)

    launcher.start = refuse_gpu
    handover = editor(client, game["id"]).json()["handover"]
    assert handover["state"] == "failed" and handover["error"].startswith("Unreal Engine did not start")
    assert handovers(client, game["id"])[-1] == "failed" and "opening" not in handovers(client, game["id"])


def test_the_editors_routes_refuse_what_they_cannot_do_before_any_machine_is_touched(studio, unreal_for_everyone):
    client, launcher, store = studio.client, studio.launcher, studio.store
    film = new_project(client)
    assert editor(client, film["id"]).json()["detail"] == "Only an Unreal project opens in the Unreal Editor."
    game, engine = unreal_game(studio, tier=None)
    closed = editor(client, game["id"], "delete")
    assert (closed.status_code, closed.json()["detail"]) == (409, "Unreal Engine is not open in this project, so there is no editor to close.")
    wrong = editor(client, game["id"], tier="builder")
    assert wrong.status_code == 400 and wrong.json()["detail"].startswith("The Unreal Editor's picture needs a machine with a GPU: pick t4")
    assert editor(client, game["id"], tier="h900").status_code == 400
    assert editor(client, game["id"], token="bob-token").status_code == 404, "another person's project does not exist for Bob"
    assert launcher.started == [] and launcher.commands == []

    opened = editor(client, game["id"])
    assert opened.status_code == 202 and opened.json()["handover"] is None, "with nothing open, the editor's machine just starts"
    assert opened.json()["engine"]["picture"] == PICTURE_STREAM and [t["id"] for _, t, _ in launcher.started] == ["t4"]
    again = editor(client, game["id"])
    assert (again.status_code, again.json()["detail"]) == (409, "The Unreal Editor is open already.")

    with_config(studio, tiers=frozenset({"cpu", "t4"}))
    no_board = editor(client, game["id"], "delete")
    assert (no_board.status_code, no_board.json()["detail"]) == (409, "No machine without a GPU runs Unreal Engine here, so the editor stays open.")
    with_config(studio, tiers=frozenset({"cpu", "builder"}))
    store.tables["projects"][game["id"]]["unreal_handover"] = None
    launcher.commands.clear()
    client.delete(f"/v1/sessions/{opened.json()['engine']['id']}", headers=auth("alice-token"))
    no_gpu = editor(client, game["id"])
    assert (no_gpu.status_code, no_gpu.json()["detail"]) == (409, "No machine with a GPU is switched on here, so the Unreal Editor cannot open.")


def test_one_switch_at_a_time_and_no_publish_while_one_is_under_way(studio, unreal_for_everyone):
    client, launcher, store, sessions = studio.client, studio.launcher, studio.store, studio.sessions
    game, engine = unreal_game(studio)
    store.tables["projects"][game["id"]]["unreal_handover"] = {
        "state": "starting", "to": PICTURE_STREAM, "from_engine_id": engine["id"], "engine_id": None, "tier": "t4",
        "started": datetime.now(timezone.utc).isoformat(), "ended": None, "error": None,
    }
    for method in ("post", "delete"):
        refused = editor(client, game["id"], method)
        assert (refused.status_code, refused.json()["detail"]) == (409, HANDOVER_UNDER_WAY)
    published = client.post(f"/v1/projects/{game['id']}/web/publish", headers=auth("alice-token"))
    assert (published.status_code, published.json()["detail"]) == (409, HANDOVER_PUBLISH)
    store.tables["projects"][game["id"]].update(web_build={"state": "live", "id": "20261211-120000"}, game_share="Zz9_-x9QzRt7LmN2pK8wY1")
    assert sessions.sync_web(game["id"]) is False, "a turn's end publishes nothing while machines switch"
    assert launcher.stopped == [] and len(launcher.started) == 1

    store.tables["projects"][game["id"]]["unreal_handover"]["started"] = "2026-01-01T00:00:00+00:00"
    assert editor(client, game["id"]).json()["handover"]["state"] == "done", "a switch whose job is long gone holds nothing"


def test_a_switch_handed_to_its_job_twice_runs_once(studio, unreal_for_everyone):
    client, launcher, sessions = studio.client, studio.launcher, studio.sessions
    game, _ = unreal_game(studio)
    handover = editor(client, game["id"]).json()["handover"]
    assert sessions.run_handover(game["id"], handover["started"])["state"] == "done"
    assert len(launcher.started) == 2 and len(machine_commands(launcher, "handover --nonce")) == 1


# The agent


def test_the_agents_new_game_on_a_machine_without_a_picture_opens_without_play_on_the_game_view(studio, unreal_for_everyone):
    client, model, launcher = studio.client, studio.model, studio.launcher
    game, engine = unreal_game(studio)
    made = {"ok": True, "project_path": f"/home/ubuntu/workspace/projects/{game['id']}/DriftKing/DriftKing.uproject",
            "template": "racing", "prebuilt": True, "playing": False, "seconds": {"copy": 2.0, "open": 40.0}, "error": None}
    launcher.answers.append(("selkies-modal-unreal-tool new", (0, json.dumps(made) + "\n")))
    making = use("unreal_new", template="racing", name="DriftKing")
    model.script(reply(making), reply(say("It is made.")))
    message(client, game["id"], "make me a racing game")
    answer = json.loads(tool_results(model.requests[-1])[making["id"]]["content"])
    assert [command for _, command in machine_commands(launcher, "selkies-modal-unreal-tool new")] == [
        f"cd /home/ubuntu/workspace/projects/{game['id']} && selkies-modal-unreal-tool new racing DriftKing"
    ], "no play where there is no picture to play it in"
    assert answer["picture"] == PICTURE_BOARD and "no picture on this machine" in answer["note"] and "unreal_publish" in answer["note"]
    assert screens(client, game["id"]) == [{"engine_id": engine["id"], "stream": GAME_VIEW}]


def test_the_agent_shows_the_game_view_of_an_engine_without_a_picture_and_is_told_to_offer_the_editor_for_unreal(studio, unreal_for_everyone):
    client, model = studio.client, studio.model
    game, engine = unreal_game(studio)
    game_view = use("engine_show", engine_id=engine["id"], stream="Game")
    editor_view = use("engine_show", engine_id=engine["id"], stream="Unreal")
    model.script(reply(game_view, editor_view), reply(say("On the Game view.")))
    message(client, game["id"], "show me")
    results = tool_results(model.requests[-1])
    assert not results[game_view["id"]].get("is_error")
    assert results[editor_view["id"]].get("is_error") and "unreal_editor.open" in str(results[editor_view["id"]]["content"])
    assert screens(client, game["id"]) == [{"engine_id": engine["id"], "stream": GAME_VIEW}]


def test_a_turn_is_told_what_an_engine_without_a_picture_shows_its_editor_and_the_play_link(studio, unreal_for_everyone):
    client, model, launcher = studio.client, studio.model, studio.launcher
    game, engine = unreal_game(studio)
    launcher.answers.append(("selkies-modal-unreal-mcp status", (0, json.dumps({"editor": "open", "project": "DriftKing", "mcp": True}) + "\n")))
    model.script(reply(say("Hello.")))
    message(client, game["id"], "Hi")
    state = turn_state(model.requests[-1])
    assert f"Engine {engine['id']}: Unreal Engine on Builder; no editor picture" in state
    assert "Editor: open on DriftKing, its tools answer." in state
    assert "If the person wants to watch, offer unreal_editor.open." in state
    assert "Play link: not published yet; last build none yet." in state
    for word in ("headless", "light", "lite", r"\bmode\b"):
        assert not re.search(word, state.lower()), word


def test_the_agents_unreal_editor_switches_the_machine_and_answers_once_it_is_done(studio, unreal_for_everyone):
    client, model, launcher = studio.client, studio.model, studio.launcher
    game, engine = unreal_game(studio)
    opening = use("unreal_editor", action="open")
    closing = use("unreal_editor", action="close", tier="t4")
    model.script(reply(opening), reply(closing), reply(say("Open.")))
    message(client, game["id"], "I want to watch it")
    told = json.loads(tool_results(model.requests[-2])[opening["id"]]["content"])
    assert told["state"] == "done" and told["picture"] == PICTURE_STREAM and told["engine_id"] != engine["id"]
    assert "unreal_editor.close" in told["note"]
    assert tool_results(model.requests[-1])[closing["id"]].get("is_error"), "a tier is for opening only"
    assert screens(client, game["id"])[-1] == {"engine_id": told["engine_id"], "stream": UNREAL_VIEW}
    assert [tier["id"] for _, tier, _ in launcher.started] == ["builder", "t4"]

    closing = use("unreal_editor", action="close")
    model.script(reply(closing), reply(say("Closed.")))
    message(client, game["id"], "Done watching")
    told = json.loads(tool_results(model.requests[-1])[closing["id"]]["content"])
    assert told["state"] == "done" and told["picture"] == PICTURE_BOARD and told["note"] == NO_PICTURE_NOTE


def test_unreal_preview_takes_only_values_of_their_shape_and_never_sends_another_to_a_machine(studio, unreal_for_everyone):
    client, model, launcher = studio.client, studio.model, studio.launcher
    game, engine = unreal_game(studio)
    eid = engine["id"]
    bad = [
        use("unreal_preview", engine_id=eid, what="asset", caption="The hero", asset="/Game/Hero; rm -rf /"),
        use("unreal_preview", engine_id=eid, what="asset", caption="The hero", asset="/Game/../Engine/Secret"),
        use("unreal_preview", engine_id=eid, what="asset", caption="The hero", file="../../other/hero.fbx"),
        use("unreal_preview", engine_id=eid, what="asset", caption="The hero", file="/etc/passwd"),
        use("unreal_preview", engine_id=eid, what="asset", caption="The hero", file="hero.fbx", asset="/Game/Hero"),
        use("unreal_preview", engine_id=eid, what="asset", caption="The hero", file="hero.fbx", name="Red Dragon$(id)"),
        use("unreal_preview", engine_id=eid, what="overview", caption="The level", asset="/Game/Hero"),
        use("unreal_preview", engine_id=eid, what="asset", caption="   ", file="hero.fbx"),
    ]
    model.script(reply(*bad), reply(say("None of those.")))
    message(client, game["id"], "show me the hero")
    results = tool_results(model.requests[-1])
    assert all(results[call["id"]].get("is_error") for call in bad)
    assert machine_commands(launcher, "selkies-modal-unreal-preview") == []


def test_unreal_preview_runs_the_machines_command_quoted_and_shows_its_picture_as_a_board_card(studio, unreal_for_everyone):
    client, model, launcher = studio.client, studio.model, studio.launcher
    game, engine = unreal_game(studio)
    folder = f"/home/ubuntu/workspace/projects/{game['id']}"
    made = {"ok": True, "picture": f"{folder}/previews/red-dragon.png", "kind": "mesh", "name": "Red Dragon",
            "triangles": 12000, "seconds": 41.2, "device": "CPU", "secret": "not passed on"}
    launcher.answers += [("selkies-modal-unreal-preview", (0, "Rendering\n" + json.dumps(made) + "\n")),
                         probe("previews/red-dragon.png", 240_000, PNG)]
    looking = use("unreal_preview", engine_id=engine["id"], what="asset", caption="The red dragon", file="Art/red dragon.fbx", name="red-dragon")
    model.script(reply(looking), reply(say("Here it is.")))
    message(client, game["id"], "show me the dragon")
    told = json.loads(tool_results(model.requests[-1])[looking["id"]]["content"])
    assert machine_commands(launcher, "selkies-modal-unreal-preview") == [(
        "sb-1", f"cd {folder} && selkies-modal-unreal-preview asset 'Art/red dragon.fbx' --name red-dragon",
    )]
    assert told["made"] == {"kind": "mesh", "name": "Red Dragon", "triangles": 12000, "seconds": 41.2, "device": "CPU"}
    (shown,) = previews(client, game["id"])
    assert shown["board"] == "asset" and shown["caption"] == "The red dragon" and shown["items"][0]["kind"] == "image"

    elsewhere = {"ok": True, "picture": "/home/ubuntu/workspace/projects/another/secret.png"}
    launcher.answers.insert(0, ("selkies-modal-unreal-preview overview", (0, json.dumps(elsewhere) + "\n")))
    mapping = use("unreal_preview", engine_id=engine["id"], what="overview", caption="The level from above")
    model.script(reply(mapping), reply(say("No map.")))
    message(client, game["id"], "show me the level")
    result = tool_results(model.requests[-1])[mapping["id"]]
    assert result.get("is_error") and len(previews(client, game["id"])) == 1, "a picture outside the project's folder is never read"


def test_the_new_tools_say_what_has_no_picture_and_when_to_offer_the_editor():
    assert SPECS["unreal_editor"]["input_schema"]["properties"]["action"]["enum"] == ["open", "close"]
    assert SPECS["unreal_preview"]["input_schema"]["required"] == ["engine_id", "what", "caption"]
    assert "Game" in SPECS["engine_show"]["input_schema"]["properties"]["stream"]["enum"]
    for name in ("unreal_editor", "unreal_preview", "unreal_new", "unreal_open", "engine_show", "unreal_mcp", "unreal_publish"):
        words = SPECS[name]["description"].lower().replace("headless_", "")
        for word in ("headless", " lite", "light mode", " mode "):
            assert word not in words, (name, word)


# The play site and its domain


def test_the_play_site_answers_its_health_check_without_looking_anything_up(tmp_path: Path):
    def lookup(share: str, client: str) -> str | None:
        raise AssertionError("a health check looks nothing up")

    status, headers, body = asked(create_site(tmp_path, lookup), "/healthz")
    assert (status, body, headers[b"cache-control"]) == (200, b"ok", b"no-store")


@pytest.mark.parametrize("domain", ["play.moody.tools", ""])
def test_the_play_site_answers_at_the_domain_the_deploy_names_and_at_modals_alone_without_one(domain: str):
    """The custom domain is read from the deploying shell; the play function carries it, or none, to Modal."""
    script = (
        "import app\n"
        "from modal._utils.async_utils import synchronizer\n"
        "config = synchronizer._translate_in(app.play)._webhook_config\n"
        "print([one.name for one in config.custom_domains])\n"
    )
    env = {**os.environ, "MOODY_PLAY_DOMAIN": domain}
    done = subprocess.run([sys.executable, "-c", script], cwd=Path(__file__).resolve().parent, env=env,
                          capture_output=True, text=True, timeout=120, check=True)
    assert done.stdout.strip().splitlines()[-1] == str([domain] if domain else [])
