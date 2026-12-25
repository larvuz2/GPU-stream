# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""The pictures a film's story is shown with: drawn on the quick model unasked, and never held for the story they show."""

from __future__ import annotations

import json
from types import SimpleNamespace
from typing import Any

import agent as agent_module
import looks
from generation import IMAGE_MODELS
from test_api import ended, message, new_project, picture_entry, reply, say, studio, tool_results, tools_shown, use

__all__ = ["studio"]

BEST, QUICK = IMAGE_MODELS["best"], IMAGE_MODELS["quick"]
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


def approved(studio: SimpleNamespace, film: str, tag: str, metadata: dict[str, Any] | None = None) -> None:
    row = picture_entry(studio, film, tag, tag.strip("@").title())
    studio.sessions.change_asset(studio.store.tables["projects"][film], row, {"metadata": metadata or {}, "status": "approved"})


def test_a_film_being_developed_draws_a_picture_that_names_no_model_on_quick_and_says_so(studio):
    film = new_project(studio.client)["id"]
    plan = use("media_route", intent="film", seconds=90)
    studio.model.script(reply(plan), reply(say(STORY)))
    message(studio.client, film, "A film about a lighthouse keeper")
    assert json.loads(tool_results(studio.model.requests[-1])[plan["id"]]["content"])["route"] == "development"

    (key, told), (named, silent), (large, _) = drawn(
        studio, film, use("generate_image", prompt="Mara at the lamp", aspect_ratio="21:9"),
        use("generate_image", prompt="Mara at the lamp", model="best"), use("generate_image", prompt="Mara at the lamp", resolution="4K"),
    )
    assert key == QUICK[0] and agent_module.DRAWN_QUICK in told
    assert studio.fal.calls[0][1]["aspect_ratio"] == "21:9", "quick takes every frame the tool offers"
    assert named == BEST[0] and agent_module.DRAWN_QUICK not in silent, "a model named in the call is kept"
    assert large == BEST[0], "a resolution is asked of the model that has them"

    approved(studio, film, "@bottle")
    ((face, _),) = drawn(studio, film, use("generate_image", prompt="Mara", references=["@bottle"]))
    assert face == QUICK[1], "what the person brought is no cast"
    approved(studio, film, "@style")
    ((sheet, told),) = drawn(studio, film, use("generate_image", prompt="Mara's sheet", references=["@style"]))
    assert sheet == BEST[1] and agent_module.DRAWN_QUICK not in told, "the picture and the cast are locked"


def test_a_plan_past_its_development_draws_on_best_again(studio):
    film = new_project(studio.client, style="mf-photoreal")["id"]
    plans = [use("media_route", intent="film", seconds=40), use("media_route", intent="image"),
             use("media_route", intent="film", seconds=40, direct=True)]
    studio.model.script(reply(plans[0]), reply(plans[1]), reply(say(STORY)))
    message(studio.client, film, "A film about a lighthouse keeper")
    assert [endpoint for endpoint, _ in drawn(studio, film, use("generate_image", prompt="Mara"))] == [QUICK[0]], (
        "a plan for one picture says nothing of the film's"
    )
    studio.model.script(reply(plans[2]), reply(say("Making it.")))
    message(studio.client, film, "Just make it")
    assert [endpoint for endpoint, _ in drawn(studio, film, use("generate_image", prompt="Mara"))] == [BEST[0]]


def test_a_film_on_the_cinematic_road_with_no_plan_is_developed_until_a_picture_is_approved(studio):
    film = new_project(studio.client, style="mf-photoreal")["id"]
    studio.model.script(reply(say(STORY)))
    message(studio.client, film, "A short drama about a lighthouse keeper")
    approved(studio, film, "@look-film", {looks.RECORD: {"scene": "film"}})
    assert drawn(studio, film, use("generate_image", prompt="Mara", scene="none"))[0][0] == QUICK[0], "the look card's lock approves no picture"
    approved(studio, film, "@mara")
    assert drawn(studio, film, use("generate_image", prompt="Mara", scene="none"))[0][0] == BEST[0]


def test_a_picture_outside_a_production_is_drawn_on_best_as_before(studio):
    film = new_project(studio.client)["id"]
    ((endpoint, told),) = drawn(studio, film, use("generate_image", prompt="A poster"))
    assert endpoint == BEST[0] and agent_module.DRAWN_QUICK not in told


def test_a_quick_picture_of_a_story_film_is_part_of_showing_the_story_and_is_never_held(studio):
    film = new_project(studio.client, style="mf-photoreal")["id"]
    quick = [use("generate_image", prompt="Mara at the lamp", **named) for named in ({}, {"model": "quick"})]
    by_id = use("generate_image", prompt="Mara at the lamp", model=QUICK[0])
    best = use("generate_image", prompt="Mara at the lamp, for good", model="best")
    video = use("generate_video", prompt="Mara climbs the stairs")
    studio.model.script(reply(*quick, by_id, best, video), reply(say("The first pictures.")))
    message(studio.client, film, "A short drama about a lighthouse keeper")
    told = tool_results(studio.model.requests[-1])
    assert [bool(told[call["id"]].get("is_error")) for call in (*quick, best, video)] == [False, False, True, True]
    assert agent_module.STORY_UNSHOWN not in told[by_id["id"]]["content"], "named by its endpoint, it is the same model"
    assert all(agent_module.STORY_UNSHOWN in told[call["id"]]["content"] for call in (best, video))
    assert [endpoint for endpoint, _ in studio.fal.calls] == [QUICK[0]] * 2
    assert sorted(end["summary"] == agent_module.WORDS_HELD for end in ended(studio.client, film)) == [False] * 3 + [True] * 2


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
