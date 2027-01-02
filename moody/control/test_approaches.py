# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""The list of the ways video and music are made: everything it names is there, and a person's link or words find it.

The first tests read `approaches.json` against the tree: the skills, their
files, the tools, the commands, and the models an entry names. The next look
ways up as a person asks for them. The last two read the admin route, on the
fakes of `test_api.py`.
"""

from __future__ import annotations

import json
import re
from types import SimpleNamespace
from typing import Any
from urllib.parse import urlsplit

import pytest

import approaches
import media_route
from agent import TOOLS
from definitions import deployed_skills, read_skills, skills_directory, moved_skills
from generation import AUDIO_MODELS, IMAGE_MODELS, IMAGE_PRESETS, VIDEO_MODELS, VIDEO_PRESETS
from test_api import ALICE, admin_auth, admin_get, operated, world

__all__ = ["operated", "world"]

ENTRIES = approaches.approaches()
COMMANDS = skills_directory().parents[1] / "addons" / "modal" / "cutroom" / "scripts"
# A command whose script has another name
SCRIPTS = {"inspect": "inspect_media"}
# Moody's skills that make no video or music, and those opened only where the person names their tool: every other
# folder has to be a way's skill
OTHER_SKILLS = {
    "ads", "blood", "bloodshot", "brand", "cadcraft", "cards", "games", "lightcraft", "photocraft", "retina", "seeing", "storytelling", "vectorcraft",
    "walkable-worlds",
}


def test_every_entry_has_its_own_id():
    ids = [entry["id"] for entry in ENTRIES]
    assert len(ids) == len(set(ids))


def test_every_skill_and_reference_file_an_entry_names_is_there():
    deployed = deployed_skills()
    skills = {skill.name: skill for skill in [*deployed, *moved_skills(deployed)]}
    missing = []
    for entry in ENTRIES:
        skill = skills.get(entry["skill"])
        if skill is None:
            missing.append(f"{entry['id']}: skill {entry['skill']}")
            continue
        missing += [f"{entry['id']}: {entry['skill']}/{reference}"
                    for reference in entry.get("references", []) if not (skill.directory / reference).is_file()]
    assert not missing


def test_every_tool_an_entry_names_is_one_of_the_agents():
    tools = {tool["name"] for tool in TOOLS}
    assert not [(entry["id"], name) for entry in ENTRIES for name in entry["tools"] if name not in tools]


def test_every_command_an_entry_names_is_a_cutroom_script():
    missing = []
    for entry in ENTRIES:
        for command in entry["commands"]:
            program, _, name = command.partition(" ")
            if program != "cutroom" or not (COMMANDS / f"{SCRIPTS.get(name, name)}.py").is_file():
                missing.append(f"{entry['id']}: {command}")
    assert not missing


def test_every_model_an_entry_names_is_a_preset_or_an_endpoint_the_tools_run():
    named = {*VIDEO_MODELS, *VIDEO_PRESETS, *IMAGE_MODELS, *IMAGE_PRESETS, *AUDIO_MODELS}
    endpoints = {endpoint for rows in approaches.model_table().values() for row in rows for endpoint in row["endpoints"]}
    priced = (skills_directory().parent / "catalog" / "fal_costs.json").read_text()
    missing = [(entry["id"], model) for entry in ENTRIES for model in entry["models"]
               if model not in named and model not in endpoints and not ("/" in model and f'"{model}"' in priced)]
    assert not missing


def test_every_skill_that_makes_video_or_music_is_named_by_an_entry():
    named = {entry["skill"] for entry in ENTRIES}
    own = {skill.name for skill in read_skills(skills_directory())}
    assert not own - named - OTHER_SKILLS
    assert {"shader-video-editing", "slack-gif-creator"} <= named


def test_every_link_is_https_and_every_youtube_source_names_its_video():
    for entry in ENTRIES:
        for field in ("url", "channel"):
            link = entry["source"].get(field)
            assert link is None or urlsplit(link).scheme == "https", (entry["id"], link)
        url = entry["source"].get("url", "")
        if "youtu" in url:
            assert re.fullmatch(r"[\w-]{11}", approaches.video_id(url) or ""), (entry["id"], url)


def test_every_way_the_router_can_put_in_a_plan_is_listed():
    ids = {entry["id"] for entry in ENTRIES}
    routed = {way for way in (*approaches.ROUTES.values(), *approaches.STARTERS)}
    assert routed <= ids


def found(request: str) -> str | None:
    """The id of the way a request names outright, or `None`."""
    return approaches.answer(request).get("approach", {}).get("id")


@pytest.mark.parametrize("link", [
    "https://youtu.be/6a_1vLkNc7g?si=abc123",
    "https://www.youtube.com/watch?v=6a_1vLkNc7g",
    "https://m.youtube.com/watch?app=desktop&v=6a_1vLkNc7g&t=42s",
    "can you do this: youtube.com/shorts/6a_1vLkNc7g",
])
def test_a_tutorials_link_in_any_form_finds_its_way(link):
    assert found(link) == "vibe-sampling"


@pytest.mark.parametrize("request_words, way", [
    ("the thing Nobody & The Computer showed", "vibe-sampling"),
    ("do it like @canal-labs does", "draft-to-film"),
    ("make me a boom bap beat", "vibe-sampling"),
    ("hazme un beat", "vibe-sampling"),
    ("I want to control the camera", "draft-to-film"),
    ("quiero controlar la cámara", "draft-to-film"),
    ("cut my talk into vertical clips", "vertical-clips"),
    ("haz un anuncio para mi café", "commercial"),
])
def test_a_creator_or_a_persons_words_find_the_way_first(request_words, way):
    answer = approaches.answer(request_words)
    first = answer.get("approach") or answer["matches"][0]
    assert first["id"] == way


def test_a_link_to_a_tutorial_not_in_the_list_is_said_to_be_unknown_with_the_closest_ways():
    answer = approaches.answer("make it like https://www.youtube.com/watch?v=AAAAAAAAAAA, a beat from samples")
    assert "approach" not in answer and answer["not_ours"]
    assert any(way["id"] == "vibe-sampling" for way in answer["closest"])


@pytest.mark.parametrize("link", ["https://[x", "https://youtu.be/", "https://www.youtube.com/watch", "https://youtu.be/" + "a" * 3000])
def test_a_broken_link_is_answered_as_one_no_way_comes_from(link):
    assert approaches.answer(f"{link} like this")["not_ours"]


def test_words_that_only_share_letters_with_a_creator_find_nothing_of_theirs():
    answer = approaches.answer("a video of science labs")
    assert answer.get("approach", {}).get("id") != "draft-to-film"


def test_the_catalog_and_an_answer_stay_short_enough_to_read_in_a_turn():
    assert len(json.dumps(approaches.catalog(), ensure_ascii=False)) < 8000
    assert len(json.dumps(approaches.answer("make me a video"), ensure_ascii=False)) < 6000


def test_the_router_takes_the_approach_argument_and_refuses_an_empty_one():
    assert media_route.PROPERTIES["approach"]["type"] == "string"
    listed = media_route.resolve("catalog")
    assert set(listed["approaches"]) == set(approaches.GROUPS)
    assert media_route.resolve("catalog", approach="hazme un beat")["approach"]["id"] == "vibe-sampling"
    with pytest.raises(ValueError):
        media_route.resolve("catalog", approach="  ")


def read_list(operated: SimpleNamespace) -> dict[str, Any]:
    return admin_get(operated.client, "approaches")


def test_the_admin_route_lists_every_way_and_model_and_nothing_of_a_person(operated):
    listed = read_list(operated)
    assert [entry["id"] for entry in listed["approaches"]] == [entry["id"] for entry in ENTRIES]
    assert listed["groups"] == list(approaches.GROUPS)
    assert {row["name"] for row in listed["models"]["video"]} >= set(VIDEO_PRESETS)
    assert all(listed["models"][kind] for kind in ("video", "image", "audio"))
    assert ALICE.email not in json.dumps(listed)


def test_the_admin_route_refuses_no_password_and_a_wrong_one_and_is_not_there_without_one_set(operated, world):
    for headers in ({}, admin_auth("wrong")):
        response = operated.client.get("/v1/admin/approaches", headers=headers)
        assert response.status_code == 401 and response.headers["cache-control"] == "no-store"
        assert "vibe-sampling" not in response.text
    assert world[0].get("/v1/admin/approaches", headers=admin_auth()).status_code == 404
