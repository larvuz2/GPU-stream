# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""A Three.js game: its kinds, the frame it runs in, its manifest, and the tools that change and look at it.

The game plays in the person's page, so what the control plane holds is what
the page reads and what the agent writes: the catalog's kinds, the frame's
document and policy, the manifest the newest `game` event carries and the
route that reads it back signed, `game_character` run as `fal_run` runs (asked
first, priced, charged, stopped with the turn) with the manifest following it,
`game_set` held to `game.json`'s table, and the tab-app tools reaching the page
as `browser:threejs`. Everything runs over the fakes of `test_api.py` and the
scripted fal of `scripted_fal.py`. Run with `pytest moody/control`.
"""

from __future__ import annotations

import json
from types import SimpleNamespace
from typing import Any

import game
from agent import system_prompt
from agent_tools import OFFERED_NAMES
from definitions import opening_card, read_skills, skills_directory
from generation import GenerationStopped
from genui import GAME_FRAME, GAME_FRAME_POLICY
from scripted_fal import FILES, IDOL, idol_answer
from service import BUILD_STOPPED
from test_api import (
    CATALOG,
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
    tool_charges,
    tool_results,
    use,
    world,
)

# The backends a test runs on, which pytest finds by name in this module
__all__ = ["fal_catalog", "studio", "world"]

THREE = {"discipline": "games", "format": "Three.js game"}


def played(studio: SimpleNamespace, project_id: str, token: str = "alice-token") -> Any:
    """The game route's answer, as the page reads it when it opens a project."""
    return studio.client.get(f"/v1/projects/{project_id}/game", headers=auth(token))


def test_the_game_frame_is_one_short_cached_document_that_runs_its_parents_first_boot_with_no_network(
    world,
):
    client = world[0]
    frame = client.get("/v1/game-frame")
    assert (
        frame.status_code == 200
        and frame.text == GAME_FRAME
        and frame.headers["content-type"].startswith("text/html")
    )
    assert frame.headers["cache-control"] == "public, max-age=300", (
        "kept no longer than the card's, so a deployment that changes it reaches every page within minutes"
    )
    assert (
        frame.headers["x-content-type-options"] == "nosniff"
        and frame.headers["referrer-policy"] == "no-referrer"
    )
    policy = dict(
        part.split(" ", 1)
        for part in frame.headers["content-security-policy"].split("; ")
    )
    assert policy == {
        "default-src": "'none'",
        "script-src": "'unsafe-inline'",
        "style-src": "'unsafe-inline'",
        "img-src": "data: blob:",
        "media-src": "data: blob:",
        "connect-src": "data: blob:",
        "frame-src": "'none'",
        "form-action": "'none'",
        "base-uri": "'none'",
        "frame-ancestors": SITE,
    }, "nothing reaches the network: a model's textures are blob URLs it made"
    assert frame.headers["content-security-policy"].startswith(GAME_FRAME_POLICY)
    for held in (
        "viewport-fit=cover",
        "touch-action:none",
        "event.source!==parent",
        "moodyGame!=='boot'",
        "{moodyGame:'shell'}",
        "booted=true",
    ):
        assert held in GAME_FRAME, held


def test_a_games_project_is_made_with_each_kind_and_locking_the_kind_card_on_three_js_sets_it(
    studio,
):
    client, model, store = studio.client, studio.model, studio.store
    for kind in CATALOG.disciplines["games"]["formats"]:
        made = client.post(
            "/v1/projects",
            headers=auth("alice-token"),
            json={"name": "Quest", "discipline": "games", "format": kind},
        )
        assert made.status_code == 200 and made.json()["project"]["format"] == kind, (
            kind
        )
    asked = client.post(
        "/v1/projects",
        headers=auth("alice-token"),
        json={"name": "Quest", "discipline": "games"},
    ).json()["project"]
    card = events(client, asked["id"])["events"][0]["data"]
    assert (
        card["title"] == "What kind of game are we making?" and card["sets"] == "format"
    )
    assert [option["value"] for option in card["spec"]["options"]] == [
        "Three.js game",
        "Unreal Engine game",
        "World",
        "Game assets",
    ]
    assert played(studio, asked["id"]).json()["game"] is None, "no kind yet, so no game"

    model.script(reply(say("Who do you want to play as?")))
    locked = client.post(
        f"/v1/projects/{asked['id']}/messages",
        headers=auth("alice-token"),
        json={
            "text": "",
            "ui": {"ui_id": card["ui_id"], "value": {"format": "Three.js game"}},
        },
    )
    assert (
        locked.status_code == 202
        and store.tables["projects"][asked["id"]]["format"] == "Three.js game"
    )
    assert CATALOG.game_app(store.tables["projects"][asked["id"]]) == "threejs"
    words, state = said(model.requests[-1])
    assert (
        "Kind: Three.js game" in state
        and "Game: the Three.js game on the person's Screen, playing in their page now as `browser:threejs`. It is the game"
        in state
    )
    assert (
        "Character: none yet" in state
        and "Tuning that differs from the defaults: none" in state
    )


def test_a_project_whose_stored_kind_the_catalog_no_longer_lists_still_runs_its_turns_and_has_no_game(
    studio,
):
    client, model, store = studio.client, studio.model, studio.store
    old = new_project(client, discipline="games", format="Unreal Engine game")
    store.tables["projects"][old["id"]]["format"] = "Game"
    assert CATALOG.game_app(store.tables["projects"][old["id"]]) is None
    assert (
        client.get(f"/v1/projects/{old['id']}", headers=auth("alice-token")).json()[
            "project"
        ]["format"]
        == "Game"
    )
    assert played(studio, old["id"]).json()["game"] is None
    model.script(reply(use("game_set", tuning={"runSpeed": 7})), reply(say("Hello.")))
    assert message(client, old["id"], "Hi").status_code == 202
    assert "Kind: Game" in said(model.requests[0])[1] and "Game:" not in said(
        model.requests[0]
    )[1].replace("Kind: Game", "")
    (refused,) = ended(client, old["id"])
    assert not refused["ok"] and refused["summary"].startswith(
        "This project is not a Three.js game"
    )
    assert log_of(studio, old["id"], "game") == [] and "error" not in [
        e["kind"] for e in events(client, old["id"])["events"]
    ]


def test_game_character_builds_the_model_without_asking_and_the_manifest_follows_it_with_a_rising_rev(
    studio, fal_catalog
):
    client, model = studio.client, studio.model
    quest = new_project(client, asks=True, **THREE)
    hero = picture_entry(studio, quest["id"], "@hero", "Pip")
    model.script(
        reply(use("game_character", image="@hero", name="Pip the fox")),
        reply(say("Pip is in.")),
    )
    message(client, quest["id"], "Make Pip")
    assert not any(
        e["kind"] == "approval" for e in events(client, quest["id"])["events"]
    ), "a build spends, and spending is never asked about"
    (run,) = fal_catalog.runs
    endpoint, sent = run
    assert endpoint == IDOL and hero["media"][0]["path"] in sent["image_url"]
    assert {
        key: value for key, value in sent.items() if key != "image_url"
    } == game.character()["input"]

    building, built = log_of(studio, quest["id"], "game")
    assert (building["rev"], built["rev"]) == (1, 2) and building["tuning"] == built[
        "tuning"
    ] == {}
    assert (
        building["character"]["stage"] == "image"
        and building["character"]["model"] is None
    )
    assert building["character"]["image"] == {
        "name": hero["media"][0]["name"],
        "path": hero["media"][0]["path"],
    }
    assert (
        building["character"]["name"] == "Pip the fox"
        and building["character"]["facing"] == game.character()["facing"]
    )
    character = built["character"]
    assert (
        character["stage"] == "model"
        and character["failed"] is None
        and character["finished"] >= character["started"]
    )
    assert character["image"] == building["character"]["image"], (
        "the picture stays beside the model"
    )
    kept = next(
        a
        for a in client.get(
            f"/v1/projects/{quest['id']}/library", headers=auth("alice-token")
        ).json()["assets"]
        if a["tag"] == "@hero"
    )
    assert kept["media"][0]["name"] == character["model"]["name"] and character[
        "model"
    ]["name"].endswith(".glb"), "kept under the picture's tag"
    assert {m["kind"] for m in kept["media"]} == {"image", "file"}

    end = ended(client, quest["id"])[-1]
    assert end["ok"] and end["summary"].startswith("Pip the fox in 3D in ")
    assert end["credits"] > 0, "charged as fal bills it"
    call = next(
        e["data"]["call_id"]
        for e in events(client, quest["id"])["events"]
        if e["kind"] == "tool_start"
    )
    text = tool_results(model.requests[1])[call]["content"]
    facts = json.loads(text.splitlines()[-1])
    assert (
        facts["rigged"] is True
        and facts["model"] == IDOL
        and facts["saved_to"] == "@hero"
        and facts["seconds"] >= 0
    )
    assert "with its skeleton" in text and "browser:threejs" in text
    title = next(
        e["data"]["title"]
        for e in events(client, quest["id"])["events"]
        if e["kind"] == "tool_start"
    )
    assert title == "Building Pip the fox in 3D"

    # Charged as fal_run charges the same endpoint
    model.script(
        reply(
            use(
                "fal_run",
                endpoint=IDOL,
                input=game.character()["input"],
                references={"image_url": ["@hero"]},
            )
        ),
        reply(say("Again.")),
    )
    message(client, quest["id"], "Run it by hand")
    character_charge, by_hand = tool_charges(studio)
    assert (character_charge["reason"], character_charge["cost_usd"]) == (
        by_hand["reason"],
        by_hand["cost_usd"],
    )
    assert (
        character_charge["cost_usd"] > 0
        and end["credits"] == ended(client, quest["id"])[-1]["credits"]
    )

    # The route gives the newest manifest with its files signed at this reading, to its owner alone
    shown = played(studio, quest["id"]).json()
    assert shown["now"] >= character["finished"] and shown["game"]["rev"] == 2
    image, model_file = (
        shown["game"]["character"]["image"],
        shown["game"]["character"]["model"],
    )
    assert (
        set(image) == set(model_file) == {"name", "url"}
        and image["url"].startswith("http")
        and model_file["url"] != image["url"]
    )
    assert "path" not in json.dumps(shown["game"])
    assert played(studio, quest["id"], "bob-token").status_code == 404
    in_log = next(
        e["data"]
        for e in reversed(events(client, quest["id"])["events"])
        if e["kind"] == "game"
    )
    assert set(in_log["character"]["model"]) == {"name", "url"}, (
        "the log's own reading signs the same files"
    )


def test_the_game_route_shows_the_picture_stage_while_the_model_is_built(
    studio, fal_catalog, monkeypatch
):
    client, model = studio.client, studio.model
    quest = new_project(client, **THREE)
    picture_entry(studio, quest["id"], "@hero", "Pip")
    seen: list[dict[str, Any]] = []
    submit = studio.agent.generator.submit

    def watching(*arguments: Any, **named: Any) -> Any:
        seen.append(played(studio, quest["id"]).json()["game"])
        return submit(*arguments, **named)

    monkeypatch.setattr(studio.agent.generator, "submit", watching)
    model.script(reply(use("game_character", image="@hero")), reply(say("Done.")))
    message(client, quest["id"], "Make Pip")
    (building,) = seen
    assert (
        building["rev"] == 1
        and building["character"]["stage"] == "image"
        and building["character"]["model"] is None
    )
    assert (
        building["character"]["image"]["url"]
        and building["character"]["finished"] is None
        and building["character"]["name"] == "Pip"
    )


def test_a_build_that_fails_or_brings_no_model_leaves_the_picture_and_says_why(
    studio, fal_catalog
):
    client, model = studio.client, studio.model
    quest = new_project(client, **THREE)
    picture_entry(studio, quest["id"], "@hero", "Pip")
    fal_catalog.refusing.add(IDOL)
    model.script(reply(use("game_character", image="@hero")), reply(say("It failed.")))
    message(client, quest["id"], "Make Pip")
    building, failed = log_of(studio, quest["id"], "game")
    assert (
        failed["rev"] == building["rev"] + 1 and failed["character"]["stage"] == "image"
    )
    assert (
        failed["character"]["failed"] == game.BUILD_FAILED
        and failed["character"]["finished"] is not None
    )
    assert (
        failed["character"]["image"] == building["character"]["image"]
        and failed["character"]["model"] is None
    )
    assert not ended(client, quest["id"])[-1]["ok"] and not tool_charges(studio)

    fal_catalog.refusing.clear()
    fal_catalog.answers[IDOL] = {
        "game_glb": None,
        "rigged_character_glb": None,
        "preview": {"url": f"{FILES}/cutout.png", "content_type": "image/png"},
    }
    model.script(reply(use("game_character", image="@hero")), reply(say("No model.")))
    message(client, quest["id"], "Again")
    *_, empty = log_of(studio, quest["id"], "game")
    assert (
        empty["rev"] == failed["rev"] + 2
        and empty["character"]["failed"] == game.NO_MODEL
        and empty["character"]["stage"] == "image"
    )
    end = ended(client, quest["id"])[-1]
    assert not end["ok"] and "The picture stays in the game." in end["summary"]
    assert tool_charges(studio) and "The call was charged" in end["summary"], (
        "fal billed the call, so the person paid for it, and the agent is told so"
    )
    model.script(reply(say("Noted.")))
    message(client, quest["id"], "What now?")
    assert (
        f"Character: Pip, as its picture; its last build failed: {game.NO_MODEL}"
        in said(model.requests[-1])[1]
    )


def test_a_build_stopped_with_its_turn_is_marked_stopped_and_keeps_the_picture(
    studio, fal_catalog, monkeypatch
):
    client, model = studio.client, studio.model
    quest = new_project(client, **THREE)
    picture_entry(studio, quest["id"], "@hero", "Pip")

    def stopped(*arguments: Any, **named: Any) -> Any:
        raise GenerationStopped("the turn was stopped")

    monkeypatch.setattr(studio.agent.generator, "resume", stopped)
    model.script(reply(use("game_character", image="@hero")), reply(say("Stopped.")))
    model.may_run_dry = True
    message(client, quest["id"], "Make Pip")
    building, halted = log_of(studio, quest["id"], "game")
    assert (
        halted["rev"] == building["rev"] + 1
        and halted["character"]["failed"] == BUILD_STOPPED
    )
    assert (
        halted["character"]["stage"] == "image"
        and halted["character"]["image"] == building["character"]["image"]
    )
    assert not tool_charges(studio), "nothing fal did not bill is charged"


def test_game_character_is_refused_before_anything_runs_outside_a_game_without_a_picture_or_without_a_price(
    studio, fal_catalog
):
    client, model = studio.client, studio.model
    unreal = new_project(client, discipline="games", format="Unreal Engine game")
    picture_entry(studio, unreal["id"], "@hero", "Pip")
    model.script(reply(use("game_character", image="@hero")), reply(say("Not here.")))
    message(client, unreal["id"], "Make Pip")
    assert ended(client, unreal["id"])[-1]["summary"].startswith(
        "This project is not a Three.js game"
    )

    quest = new_project(client, **THREE)
    client.post(
        f"/v1/projects/{quest['id']}/library",
        headers=auth("alice-token"),
        json={"section": "Characters", "name": "Pip", "tag": "@pip"},
    )
    picture_entry(studio, quest["id"], "@hero", "Pip")
    fal_catalog.prices_down = True
    model.script(
        reply(use("game_character", image="@pip")),
        reply(use("game_character", image="@hero")),
        reply(say("Later.")),
    )
    message(client, quest["id"], "Make Pip")
    no_picture, unpriced = ended(client, quest["id"])
    assert not no_picture["ok"] and no_picture["summary"].startswith(
        "@pip has no picture yet"
    )
    assert not unpriced["ok"] and unpriced["summary"].startswith(
        "The model service gave no price for "
    )
    assert fal_catalog.runs == [] and not tool_charges(studio)
    assert (
        log_of(studio, unreal["id"], "game")
        == log_of(studio, quest["id"], "game")
        == []
    ), "the game is untouched"


def test_game_set_merges_knobs_puts_one_back_with_null_and_refuses_what_the_table_does_not_allow(
    studio,
):
    client, model = studio.client, studio.model
    quest = new_project(client, **THREE)
    calls = [
        use("game_set", tuning={"runSpeed": 7, "jumpHeight": 2.5}),
        use("game_set", tuning={"gravity": 12, "jumpHeight": None}),
        use("game_set", tuning={"runSpeed": 7}),
        use("game_set", tuning={"swimSpeed": 3}),
        use("game_set", tuning={"runSpeed": 99}),
        use("game_set", tuning={"airControl": 1.5}),
        use("game_set", tuning={"gravity": game.knobs()["gravity"]["default"]}),
    ]
    model.script(*(reply(call) for call in calls), reply(say("Tuned.")))
    message(client, quest["id"], "Faster and floatier")
    first, second, third = log_of(studio, quest["id"], "game")
    assert (first["rev"], first["tuning"]) == (
        1,
        {"runSpeed": 7, "jumpHeight": 2.5},
    ) and first["character"] is None
    assert (second["rev"], second["tuning"]) == (2, {"runSpeed": 7, "gravity": 12}), (
        "merged, and null puts a knob back"
    )
    assert (third["rev"], third["tuning"]) == (3, {"runSpeed": 7}), (
        "a knob set to its default is left out"
    )
    ends = ended(client, quest["id"])
    assert [end["ok"] for end in ends] == [True, True, True, False, False, False, True]
    assert ends[2]["summary"] == "The game already plays so", (
        "nothing changed, so nothing is written"
    )
    assert ends[3]["summary"].startswith(
        "The game has no knob swimSpeed. Its knobs: walkSpeed, runSpeed"
    )
    knob = game.knobs()["runSpeed"]
    assert ends[4][
        "summary"
    ] == f"runSpeed is a number from 1 to 16 m/s: {knob['note']}" and ends[5][
        "summary"
    ].startswith("airControl is a number from 0 to 1:")
    model.script(reply(say("Running at 7.")))
    message(client, quest["id"], "How does it play?")
    assert (
        "Tuning that differs from the defaults: runSpeed 7 m/s (default 5)"
        in said(model.requests[-1])[1]
    )


def test_the_page_answers_the_tab_app_tools_for_three_js_and_keeps_its_screenshots(
    studio,
):
    client, model = studio.client, studio.model
    quest = new_project(client, **THREE)
    tab = Tab(studio, quest["id"], app="threejs")
    tab.say("ready")
    state = {
        "tier": "rigged",
        "clips": ["idle", "walk", "run", "jump"],
        "position": [0, 0, 0],
        "speed": 0,
        "grounded": True,
        "fps": 60,
        "paused": False,
    }
    tab.replies["game.state"] = state
    look, ask = (
        use("engine_screenshot", engine_id="browser:threejs"),
        use("engine_call", engine_id="browser:threejs", method="game.state"),
    )
    model.script(
        reply(use("engine_list")), reply(look), reply(ask), reply(say("It plays."))
    )
    message(client, quest["id"], "Show me")
    assert (
        "browser:threejs"
        in tool_results(model.requests[1])[next(iter(tool_results(model.requests[1])))][
            "content"
        ]
    )
    assert [one["op"] for one in tab.requests] == [
        "screenshot",
        "call",
    ] and tab.calls == [("game.state", {})]
    assert all(end["ok"] for end in ended(client, quest["id"])), [
        end["summary"] for end in ended(client, quest["id"])
    ]
    assert json.dumps(state) in tool_results(model.requests[3])[ask["id"]]["content"]
    looked = tool_results(model.requests[2])[look["id"]]["content"]
    assert looked[0]["type"] == "image", (
        "the page's upload of its picture was taken (`Tab.upload`) and handed to the model"
    )
    assert "Game: the Three.js game on the person's Screen" in said(model.requests[0])[1]


def test_three_js_is_no_engine_to_start_and_both_loops_are_given_the_game_tools(studio):
    client = studio.client
    quest = new_project(client, **THREE)
    started = client.post(
        f"/v1/projects/{quest['id']}/engines",
        headers=auth("alice-token"),
        json={"app": "threejs", "tier": "cpu"},
    )
    assert (
        started.status_code == 400
        and started.json()["detail"]
        == "Three.js plays in the project's page, not on a machine."
    )
    assert (
        "threejs" in CATALOG.game_apps
        and "threejs" not in CATALOG.browser_apps
        and "threejs" in CATALOG.tab_apps
    )
    assert {"game_model", "game_set"} <= set(OFFERED_NAMES), (
        "the loop serves TOOL_NAMES alone, as test_own_loop holds for the other"
    )


def test_a_build_whose_turn_went_away_reads_as_stopped_on_the_route_and_in_the_next_turn_and_the_next_change_keeps_it(
    studio,
):
    client, model = studio.client, studio.model
    quest = new_project(client, **THREE)
    hero = picture_entry(studio, quest["id"], "@hero", "Pip")
    picture = {"name": hero["media"][0]["name"], "path": hero["media"][0]["path"]}
    building = game.changed(
        None,
        character={
            "name": "Pip",
            "stage": "image",
            "image": picture,
            "model": None,
            "facing": -90,
            "started": 1796501800.2,
            "finished": None,
            "failed": None,
        },
    )
    studio.sessions.add_event(
        quest["id"], "a-turn-whose-worker-went-away", "game", building
    )
    shown = played(studio, quest["id"]).json()["game"]["character"]
    assert (shown["failed"], shown["finished"], shown["stage"]) == (
        BUILD_STOPPED,
        1796501800.2,
        "image",
    )
    assert shown["image"]["url"], "the picture stays"

    model.script(reply(use("game_set", tuning={"runSpeed": 7})), reply(say("Faster.")))
    message(client, quest["id"], "Faster")
    assert f"its last build failed: {BUILD_STOPPED}" in said(model.requests[0])[1]
    *_, tuned = log_of(studio, quest["id"], "game")
    assert tuned["rev"] == 2 and tuned["character"]["failed"] == BUILD_STOPPED, (
        "the change is written on top of the stopped reading"
    )


def test_a_model_that_came_without_its_skeleton_is_put_in_as_a_toy(studio, fal_catalog):
    client, model = studio.client, studio.model
    quest = new_project(client, **THREE)
    picture_entry(studio, quest["id"], "@hero", "Pip")
    fal_catalog.answers[IDOL] = idol_answer({"rig": False}, 7)
    model.script(reply(use("game_character", image="@hero")), reply(say("In.")))
    message(client, quest["id"], "Make Pip")
    *_, built = log_of(studio, quest["id"], "game")
    assert built["character"]["stage"] == "model" and built["character"]["model"]
    call = next(
        e["data"]["call_id"]
        for e in events(client, quest["id"])["events"]
        if e["kind"] == "tool_start"
    )
    text = tool_results(model.requests[1])[call]["content"]
    assert (
        json.loads(text.splitlines()[-1])["rigged"] is False
        and "moves it as a whole" in text
    )


def test_a_build_whose_model_cannot_be_kept_after_fal_billed_it_is_charged_and_marked_failed(
    studio, fal_catalog, monkeypatch
):
    client, model = studio.client, studio.model
    quest = new_project(client, **THREE)
    picture_entry(studio, quest["id"], "@hero", "Pip")

    def unkept(*arguments: Any, **named: Any) -> Any:
        raise RuntimeError("the bucket did not take it")

    monkeypatch.setattr(studio.sessions, "store_media", unkept)
    model.script(reply(use("game_character", image="@hero")), reply(say("It failed.")))
    message(client, quest["id"], "Make Pip")
    building, failed = log_of(studio, quest["id"], "game")
    assert (
        failed["character"]["failed"] == game.BUILD_FAILED
        and failed["character"]["image"] == building["character"]["image"]
    )
    assert not ended(client, quest["id"])[-1]["ok"] and tool_charges(studio), (
        "fal billed it before the keep failed"
    )


def test_the_game_takes_and_keeps_no_files_and_says_so_without_asking_its_page(studio):
    client, model = studio.client, studio.model
    quest = new_project(client, **THREE)
    picture_entry(studio, quest["id"], "@hero", "Pip")
    tab = Tab(studio, quest["id"], app="threejs")
    tab.say("ready")
    calls = [
        use("engine_send", from_engine_id="browser:threejs", to_engine_id="e-1"),
        use("engine_import", engine_id="browser:threejs", tags=["@hero"]),
        use(
            "library_keep",
            engine_id="browser:threejs",
            path="/x.png",
            save_to={"tag": "@hero"},
        ),
    ]
    model.script(*(reply(call) for call in calls), reply(say("No files.")))
    message(client, quest["id"], "Send it")
    ends = ended(client, quest["id"])
    assert len(ends) == 3 and all(
        not end["ok"]
        and end["summary"].startswith("Three.js in the person's page takes no files")
        for end in ends
    ), [end["summary"] for end in ends]
    assert tab.requests == [], "refused before the page is asked anything"


def test_only_a_project_whose_kind_plays_the_game_is_told_of_it():
    skills = [skill.name for skill in read_skills(skills_directory())]
    for kind in [*CATALOG.disciplines["games"]["formats"], "Game", ""]:
        prompt = system_prompt(
            CATALOG,
            {"id": "p", "discipline": "games", "format": kind},
            frozenset({"cpu"}),
            skills,
        )
        assert ("`threejs`" in prompt) == (kind == "Three.js game"), kind
        assert "game.state" not in prompt, (
            "how to look at the game is in its turn's state"
        )
    lines = game.state_lines(None, "browser:threejs")
    assert (
        "engine_screenshot" in lines[0] and "engine_call method game.state" in lines[0]
    )


def test_a_three_js_games_opening_builds_a_playable_version_before_it_asks_anything():
    games = next(skill for skill in read_skills(skills_directory()) if skill.name == "games")
    card = opening_card(games, "Three.js game")
    assert card.index("build it now, ask nothing") < card.index('"waits": true'), "the card comes beside the game, not before it"
    first = json.loads(card.split("```json")[1].split("```")[0])
    made, _ = game.world_changed(None, [], look=first["look"], add=first["add"], remove=first["remove"], play=first["play"])
    assert made["play"]["action"] == "rifle" and any(thing["shape"] == "animal" for thing in made["things"]), "the call is one the tool takes"


def test_a_playtest_without_shots_is_summed_up_by_what_the_screen_said_and_how_it_ended():
    assert game.played_line({"seconds": 12.0, "shots": 0, "hud": ["Pairs: 8 / 8", "You win!: 14 moves"], "won": True}) == (
        "Played it: 12 seconds, Pairs: 8 / 8; You win!: 14 moves, won"
    )
    assert game.played_line({"seconds": 3.5, "lost": True}) == "Played it: 3.5 seconds, lost"
