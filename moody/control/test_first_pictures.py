# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""The pictures a film's story is shown with: made on the person's image model, and never held for the story they show."""

from __future__ import annotations

import json
from types import SimpleNamespace
from typing import Any

import agent as agent_module
from generation import IMAGE_MODELS
from test_api import auth, message, new_project, reply, say, studio, tool_results, tools_shown, use

__all__ = ["studio"]

OWN, BEST, QUICK = IMAGE_MODELS["nano-banana-2"], IMAGE_MODELS["best"], IMAGE_MODELS["quick"]
STORY = "The story:\n1. Mara lights the lamp.\n2. A boat drifts close.\n3. The boat turns to the light."


def drawn(studio: SimpleNamespace, film: str, *calls: dict[str, Any]) -> list[tuple[str, str]]:
    """The endpoint each picture ran on and what the model was told of it, for calls made one step each."""
    before = len(studio.fal.calls)
    studio.model.script(*(reply(call) for call in calls), reply(say("Here.")))
    message(studio.client, film, "Go on")
    told = [tool_results(request) for request in studio.model.requests[-len(calls):]]
    ran = studio.fal.calls[before:]
    assert len(ran) == len(calls), told
    return [(endpoint, told[index][call["id"]]["content"]) for index, ((endpoint, _), call) in enumerate(zip(ran, calls))]


def test_a_picture_that_names_no_model_is_made_on_the_persons_own_in_the_opening_and_after_it(studio):
    film = new_project(studio.client)["id"]
    plan = use("media_route", intent="film", seconds=90)
    studio.model.script(reply(plan), reply(say(STORY)))
    message(studio.client, film, "A film about a lighthouse keeper")
    assert json.loads(tool_results(studio.model.requests[-1])[plan["id"]]["content"])["route"] == "development"

    ((key, _), (large, _), (named, _)) = drawn(
        studio, film, use("generate_image", prompt="Mara at the lamp", aspect_ratio="21:9", resolution="1K"),
        use("generate_image", prompt="Mara at the lamp"), use("generate_image", prompt="Mara at the lamp", model="quick"),
    )
    assert (key, large, named) == (OWN[0], OWN[0], QUICK[0]), "a model named in the call is kept"
    assert [sent.get("resolution") for _, sent in studio.fal.calls[:2]] == ["1K", "2K"], "at the resolution the call asks for"

    chosen = studio.client.patch("/v1/me", headers=auth("alice-token"), json={"settings": {"image_model": "best"}})
    assert chosen.status_code == 200
    assert [endpoint for endpoint, _ in drawn(studio, film, use("generate_image", prompt="Mara", resolution="1K"))] == [BEST[0]]
    studio.model.script(reply(use("media_route", intent="film", seconds=90, direct=True)), reply(say("Making it.")))
    message(studio.client, film, "Just make it")
    assert [endpoint for endpoint, _ in drawn(studio, film, use("generate_image", prompt="Mara"))] == [BEST[0]]


def test_a_picture_of_a_story_film_being_developed_is_part_of_showing_the_story_and_is_never_held(studio):
    film = new_project(studio.client, style="mf-photoreal")["id"]
    plan = use("media_route", intent="film", seconds=90)
    pictures = [use("generate_image", prompt="Mara at the lamp", **named) for named in ({}, {"model": "quick"}, {"model": "best"})]
    video = use("generate_video", prompt="Mara climbs the stairs")
    studio.model.script(reply(plan), reply(*pictures, video), reply(say("The first pictures.")))
    message(studio.client, film, "A short drama about a lighthouse keeper")
    told = tool_results(studio.model.requests[-1])
    assert [bool(told[call["id"]].get("is_error")) for call in (*pictures, video)] == [False] * 3 + [True]
    assert agent_module.STORY_UNSHOWN in told[video["id"]]["content"]
    assert sorted(endpoint for endpoint, _ in studio.fal.calls) == sorted([OWN[0], QUICK[0], BEST[0]])


def test_past_development_only_a_quick_or_1k_picture_goes_ahead_of_the_story(studio):
    film = new_project(studio.client, style="mf-photoreal")["id"]
    plan = use("media_route", intent="film", seconds=90, direct=True)
    quick = [use("generate_image", prompt="Mara at the lamp", model=model) for model in ("quick", QUICK[0])]
    own = use("generate_image", prompt="Mara at the lamp, for good")
    studio.model.script(reply(plan), reply(*quick, own), reply(say("The first pictures.")))
    message(studio.client, film, "A short drama about a lighthouse keeper, just make it")
    told = tool_results(studio.model.requests[-1])
    assert agent_module.STORY_UNSHOWN not in "".join(str(told[call["id"]]["content"]) for call in quick)
    assert agent_module.STORY_UNSHOWN in told[own["id"]]["content"]
    assert [endpoint for endpoint, _ in studio.fal.calls] == [QUICK[0]], "named by its endpoint it is not held, and it reads the catalog"


def test_a_first_picture_at_1k_is_never_held_where_no_route_was_asked_for(studio):
    film = new_project(studio.client, style="mf-photoreal")["id"]
    small = [use("generate_image", prompt=prompt, resolution="1K") for prompt in ("Mara at the lamp", "Mara's face")]
    unsized = use("generate_image", prompt="The lamp room")
    large = use("generate_image", prompt="The lamp room, large", resolution="2K")
    video = use("generate_video", prompt="Mara climbs the stairs")
    studio.model.script(reply(*small, unsized, large, video), reply(say("The first pictures.")))
    message(studio.client, film, "A short drama about a lighthouse keeper")
    told = tool_results(studio.model.requests[-1])
    assert [bool(told[call["id"]].get("is_error")) for call in small] == [False, False], told
    assert all(agent_module.STORY_UNSHOWN in told[call["id"]]["content"] for call in (unsized, large, video))
    assert [endpoint for endpoint, _ in studio.fal.calls] == [OWN[0], OWN[0]], "on the person's own model"


def test_a_workspace_command_with_no_words_of_its_own_runs_and_is_titled_by_the_file_it_works_on(studio):
    film = new_project(studio.client)["id"]
    commands = {
        "ffmpeg -i takes/c02.mp4 -vf \"scale=720:-2\" exports/cut-v2.mp4 2>&1": "Working on cut-v2.mp4",
        "ffmpeg -i cut.mp4 previews/frame-%03d.png": "Working on cut.mp4",
        "ls -la; python3 build.py": "Working on the project's files",
    }
    studio.model.script(reply(*(use("workspace", command=command) for command in commands)), reply(say("Done.")))
    message(studio.client, film, "Cut it")
    shown = tools_shown(studio.client, film)
    assert [title for title, _, _ in shown] == list(commands.values()) and all(ok for _, _, ok in shown)
