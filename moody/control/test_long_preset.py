# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""The `long` preset, Muse Video 2, and the written-mode handoff that targets it.

fal's catalog is stood in for (`scripted_fal.py`) with the inputs Muse Video
2's two endpoints publish that a call here can set.
"""

from __future__ import annotations

from typing import Any

import pytest

import scripted_fal
import takes
from generation import (
    MUSE,
    MUSE_WORDS,
    MODEL_NAMES,
    VIDEO_PRESETS,
    Fal,
    Unfit,
    endpoint_input,
)
from guide_handoff import package
from test_api import ALICE, auth, ended, events, fal_catalog, message, new_project, picture_entry, reply, say, studio, use

__all__ = ["fal_catalog", "studio"]

SHARED = {
    "duration": {"type": "integer", "minimum": 4, "maximum": 30, "default": 5},
    "resolution": {"type": "string", "enum": ["720p"], "const": "720p", "default": "720p"},
    "aspect_ratio": {"type": "string", "enum": ["16:9", "9:16", "1:1", "4:3", "3:4", "21:9"], "default": "16:9"},
}
PROMPT = {"type": "string", "minLength": 1, "maxLength": 32000}
VIDEO = {"video": {"$ref": "#/components/schemas/File"}}
INPUTS = {
    MUSE_WORDS: {"prompt": PROMPT, **SHARED},
    MUSE: {"prompt": PROMPT, **SHARED,
           "reference_image_urls": {**scripted_fal.REFERENCE_URLS, "maxItems": 20},
           "reference_audio_urls": {**scripted_fal.REFERENCE_URLS, "maxItems": 5}},
}


@pytest.fixture(autouse=True)
def muse(monkeypatch: pytest.MonkeyPatch) -> None:
    """Muse Video 2's endpoints in the stand-in's catalog, priced by the second."""
    for endpoint, inputs in INPUTS.items():
        monkeypatch.setitem(scripted_fal.ENDPOINTS, endpoint, {
            "entry": ("Muse Video 2", "text-to-video", "Video with sound.", "active"),
            "price": (0.04, "seconds"), "estimate": 0.2, "schema": (inputs, ["prompt"], VIDEO),
        })


def guide(*frames: int, aspect_ratio: str = "16:9", audio: str = "Low rain.") -> dict[str, Any]:
    """A guide of one person in shots of these lengths."""
    return {
        "title": "Last train", "fps": 24, "aspect_ratio": aspect_ratio,
        "shots": [{
            "id": f"s{index:02}", "frames": length, "action": "A traveler waits.", "reveal": "The platform is empty.",
            "movement": "Hold",
            "camera": [{"frame": 0, "eye": [0, 1.6, 5], "target": [0, 1, 0], "lens": 32, "roll": 0}],
            "objects": [{"id": "traveler", "shape": "person", "color": "#F2B84B", "size": [0.55, 1.8, 0.35],
                         "keys": [{"frame": 0, "position": [0, 0, 0], "rotation": [0, 0, 0], "pose": "stand", "visible": True}]}],
        } for index, length in enumerate(frames, 1)],
        "references": [{"role": "traveler", "description": "Her face.", "tag": "@face"},
                       {"role": "traveler body", "description": "Her coat.", "tag": "@coat"}],
        "style": "Blue hour", "continuity": "One traveler", "audio": audio, "exclusions": "No crowds.",
    }


def test_the_preset_takes_thirty_seconds_and_twenty_pictures_and_drops_a_request_for_sound() -> None:
    client = Fal("k", transport=scripted_fal.ScriptedFal().transport)
    schema = client.schema(MUSE)
    given = {"duration_seconds": 30, "aspect_ratio": "9:16", "resolution": "720p", "audio": True}
    sent = endpoint_input(schema, "p", {"image": [f"u{n}" for n in range(20)]}, given, None)
    assert sent["duration"] == 30 and "audio" not in sent and len(sent["reference_image_urls"]) == 20
    for bad in ({"duration_seconds": 31}, {"duration_seconds": 3}, {"audio": False}):
        with pytest.raises(Unfit):
            endpoint_input(schema, "p", {}, bad, None)
    with pytest.raises(Unfit):
        endpoint_input(schema, "p", {"video": ["u"]}, {}, None)


def test_a_take_on_the_long_preset_is_offered_with_its_lengths_and_read_as_a_timed_shot_list() -> None:
    offered = {item["id"]: item for item in takes.models_offered("long")}
    assert offered["long"]["seconds"] == [4, 30] and offered["long"]["resolutions"] == ["720p"]
    assert takes.family_for("long") is takes.TIMED and takes.family_for(MUSE) is takes.TIMED
    assert MODEL_NAMES[MUSE_WORDS] == "Muse Video 2"
    assert VIDEO_PRESETS["long"].expected_seconds(18, "720p") >= 86


def test_the_written_handoff_sends_the_camera_in_words_and_no_gray_video() -> None:
    handoff = package(guide(72, 72), "@gray", motion="written")
    arguments = handoff["draft"]["arguments"]
    assert arguments["model"] == "long" and arguments["duration_seconds"] == 6 and arguments["resolution"] == "720p"
    assert arguments["references"] == ["@face", "@coat"] and "audio" not in arguments
    prompt = arguments["prompt"]
    assert "@gray" not in prompt and "SHOT 2 | 3.0-6.0 s" in prompt and "the traveler (@face, @coat)" in prompt
    assert handoff["preflight"]["arguments"]["endpoint"] == MUSE


def test_a_guide_over_thirty_seconds_is_divided_at_its_cuts_and_each_part_counts_from_zero() -> None:
    handoff = package(guide(360, 300, 120, 48), "@gray", motion="written")
    assert [item["shots"] for item in handoff["segments"]] == [["s01", "s02"], ["s03", "s04"]]
    first, second = (draft["arguments"] for draft in handoff["drafts"])
    assert first["duration_seconds"] == 28 and second["duration_seconds"] == 7
    assert "SHOT 1 | 0.0-5.0 s" in second["prompt"] and "part 2 of 2" in second["prompt"]


def test_a_short_last_part_borrows_a_shot_so_every_call_lasts_at_least_four_seconds() -> None:
    handoff = package(guide(480, 192, 72), "@gray", motion="written")
    assert [item["shots"] for item in handoff["segments"]] == [["s01"], ["s02", "s03"]]


def test_what_muse_cannot_make_blocks_the_draft_with_its_reason() -> None:
    assert "30 seconds" in package(guide(744), "@gray", motion="written")["blocked"][0]
    assert "frame" in package(guide(96, aspect_ratio="4:5"), "@gray", motion="written")["blocked"][0]
    pinned = package(guide(96), "@gray", model="cinematic", motion="written")
    assert pinned["draft"] is None and "Keep that model" in pinned["blocked"][0]
    with pytest.raises(ValueError):
        package(guide(96), "@gray", motion="traced")


def test_silence_is_written_into_the_prompt_and_left_to_the_edit_since_muse_has_no_switch() -> None:
    handoff = package(guide(96, audio="No sound."), "@gray", motion="written")
    assert "audio" not in handoff["draft"]["arguments"] and "Silence" in handoff["draft"]["arguments"]["prompt"]
    assert "mute" in handoff["verify"]


def test_the_written_draft_runs_on_muse_with_the_pictures_in_order(studio, fal_catalog) -> None:
    project = new_project(studio.client)["id"]
    studio.store.profiles[ALICE.id]["credits"] = 100_000
    face = picture_entry(studio, project, "@face", "Her face")
    coat = picture_entry(studio, project, "@coat", "Her coat")
    fal_catalog.answers[MUSE] = {"video": {"url": f"{scripted_fal.FILES}/clip-1.mp4", "content_type": "video/mp4"}}
    draft = package(guide(120), "@gray", motion="written")["draft"]
    studio.model.script(reply(use(draft["tool"], **draft["arguments"])), reply(say("Done.")))
    message(studio.client, project, "Make it.")
    assert ended(studio.client, project)[-1]["ok"]
    ((endpoint, sent),) = fal_catalog.runs
    assert endpoint == MUSE and sent["duration"] == 5 and sent["aspect_ratio"] == "16:9" and "audio" not in sent
    assert [face["media"][0]["path"] in sent["reference_image_urls"][0], coat["media"][0]["path"] in sent["reference_image_urls"][1]] == [True, True]
    assert "@Image1" in sent["prompt"] and "@face" not in sent["prompt"]


def test_an_approved_take_on_long_is_shown_with_its_price_and_sent_as_its_written_shot_list(studio, fal_catalog) -> None:
    studio.agent.takes_first = True
    project = new_project(studio.client, style="mf-hyperreal")["id"]
    studio.store.profiles[ALICE.id]["credits"] = 100_000
    picture_entry(studio, project, "@face", "Her face")
    fal_catalog.answers[MUSE] = {"video": {"url": f"{scripted_fal.FILES}/take-1.mp4", "content_type": "video/mp4"}}
    take = {
        "take_id": "film", "title": "The platform", "model": "long", "duration_seconds": 18, "aspect_ratio": "16:9",
        "references": [{"tag": "@face", "role": "character"}],
        "beats": [
            {"start": 0, "end": 9, "action": "@face waits.", "camera": "35 mm, push-in 3.0 m (5.6 to 2.6 m), ends knees-up"},
            {"start": 9, "end": 18, "action": "@face turns.", "camera": "50 mm, locked off", "sound": "A train passes."},
        ],
    }
    studio.model.script(reply(use("show_take", title="The platform", takes=[take])))
    message(studio.client, project, "Film it")
    card = [e["data"] for e in events(studio.client, project)["events"] if e["kind"] == "ui"][-1]
    (shown,) = card["takes"]
    assert shown["headline"] == "An 18-second video on Muse Video 2 (long), 16:9 at 720p" and shown["family"] == "timed"
    studio.model.script(reply(use("generate_video", take="film")), reply(say("Made.")))
    answered = studio.client.post(f"/v1/projects/{project}/messages", headers=auth("alice-token"), json={
        "text": "", "ui": {"ui_id": card["ui_id"], "value": {"action": "generate", "takes": [take], "approve": ["film"]}}})
    assert answered.status_code == 202
    assert ended(studio.client, project)[-1]["ok"]
    ((endpoint, sent),) = fal_catalog.runs
    assert endpoint == MUSE and sent["duration"] == 18 and "audio" not in sent
    assert "1. [0-9s] 35 mm, push-in 3.0 m (5.6 to 2.6 m), ends knees-up. @Image1 waits." in sent["prompt"]
