# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Reviewed guide timing and look roles stay bound through the catalog video tool."""

from __future__ import annotations

import pytest

from generation import HAPPY_WAN, VIDEO_MODELS
from guide_handoff import package
from test_api import ALICE, ended, fal_catalog, media_entry, message, new_project, picture_entry, reply, say, studio, use

__all__ = ["fal_catalog", "studio"]


def short_plan(*frames: int, aspect_ratio: str = "9:16") -> dict:
    return {
        "title": "Last train", "fps": 24, "aspect_ratio": aspect_ratio,
        "shots": [{
            "id": f"s{index:02}", "frames": length, "action": "A traveler reaches for a bag.",
            "reveal": "The platform is empty.", "movement": "Slow push in.",
            "camera": [{"frame": 0, "eye": [0, 1.6, 5], "target": [0, 1, 0], "lens": 32, "roll": 0}],
            "objects": [{"id": "traveler", "shape": "person", "color": "#F2B84B", "size": [0.55, 1.8, 0.35],
                         "keys": [{"frame": 0, "position": [0, 0, 0], "rotation": [0, 50, 0], "pose": "stand",
                                   "visible": True}]}],
        } for index, length in enumerate(frames, 1)],
        "references": [{"role": "traveler", "description": "Worn saffron coat", "tag": "@traveler"},
                       {"role": "station", "description": "A concrete platform", "tag": ""}],
        "style": "Blue hour, fine rain", "continuity": "One traveler and a green bag",
        "audio": "Distant train", "exclusions": "No crowds",
    }


def test_look_approval_and_positional_bindings_follow_the_approved_plan():
    plan = short_plan(54, 18)
    missing = package(plan, "@motion")
    assert missing["missing_references"] == ["station"] and missing["draft"] is None
    handoff = package(plan, "@motion", {"station": "@station"})
    assert [ref["provider_label"] for ref in handoff["look"]] == ["Image 1", "Image 2"]
    assert handoff["guide"]["provider_label"] == "Video 1"
    assert [(s["id"], s["start_frame"], s["end_frame"]) for s in handoff["shots"]] == [
        ("s01", 0, 54), ("s02", 54, 72),
    ]
    assert "2.250–3.000s" in handoff["prompt"] and "32 mm" in handoff["prompt"]
    assert "Distant train" in handoff["prompt"] and "No crowds" in handoff["prompt"]
    assert handoff["draft"]["arguments"]["references"] == ["@motion", "@traveler", "@station"]
    assert "shot_redo" in handoff["patch"] and "both sides of each cut" in handoff["verify"]
    reused = package(plan, "@motion", {"station": "@TRAVELER"})
    assert [ref["provider_label"] for ref in reused["look"]] == ["Image 1", "Image 1"]
    assert reused["draft"]["arguments"]["references"] == ["@motion", "@traveler"]
    with pytest.raises(ValueError, match="separate"):
        package(plan, "@motion", {"station": "@Motion"})
    with pytest.raises(ValueError, match="reference roles"):
        package(plan, "@motion", {"other": "@station"})


def test_a_written_camera_takes_the_pictures_made_after_the_plan_was_settled():
    plan = short_plan(96, 48, aspect_ratio="16:9")
    plan["references"] = []
    for shot in plan["shots"]:
        shot["objects"][0]["id"] = "night_courier"
    pictures = {"night courier": "@courier", "night courier body": "@courier-body", "station": "@station"}
    handoff = package(plan, "@motion", pictures, motion="written")
    arguments = handoff["draft"]["arguments"]
    assert arguments["references"] == list(pictures.values()) and not handoff["blocked"]
    assert "the night courier (@courier, @courier-body)" in arguments["prompt"]
    assert "@station sets station." in arguments["prompt"] and plan["references"] == []
    with pytest.raises(ValueError):
        package(plan, "@motion", {"x" * 81: "@station"}, motion="written")


@pytest.mark.parametrize(("frames", "intervals"), [
    ((720, 576), [(0, 720), (720, 1296)]),
    ((1090,), [(0, 1042), (1042, 1090)]),
    ((20,), [(0, 20)]),
])
def test_local_reference_slices_preserve_every_frame_and_respect_provider_limits(frames, intervals):
    handoff = package(short_plan(*frames), "@motion", {"station": "@station"})
    assert handoff["draft"] is None and "slices" in handoff["blocked"][-1]
    segments = handoff["segments"]
    assert [(s["start_frame"], s["end_frame"]) for s in segments] == intervals
    for segment in segments:
        length = segment["keep_output_frames"]
        assert 2 <= segment["draft_seconds"] <= 45
        assert length <= segment["draft_seconds"] * 24
        assert 48 <= length + segment["pad_reference_end_frames"] <= 1080
    if len(frames) == 1 and len(segments) > 1:
        assert segments[1]["shots"] == [{"id": "s01", "start_frame": 0, "end_frame": 48, "source_offset_frames": 1042}]


def test_fractional_delivery_retains_exact_frames_and_can_hold_a_provider_tail():
    plan = short_plan(61)
    key = plan["shots"][0]["camera"][0]
    plan["shots"][0]["camera"].extend([{**key, "frame": 30, "lens": 50}, {**key, "frame": 60}])
    handoff = package(plan, "@motion", {"station": "@station"}, model=HAPPY_WAN, audio=False)
    assert handoff["draft"]["arguments"]["duration_seconds"] == 3
    assert handoff["segments"][0]["keep_output_frames"] == 61
    assert "after frame 60" in handoff["prompt"]
    assert "32 to 50 to 32 mm" in handoff["prompt"]
    assert not handoff["draft"]["arguments"]["audio"] and "Deliver a silent take" in handoff["prompt"]


def test_incompatible_format_and_a_different_model_pin_still_get_a_timed_prompt():
    plan = short_plan(72, aspect_ratio="4:5")
    handoff = package(plan, "@motion", {"station": "@station"})
    assert handoff["draft"] is None and "crop or pad" in handoff["blocked"][0]
    assert handoff["aspect_ratio"] == "4:5" and "[TIMED SHOTS]" in handoff["prompt"]
    pinned = package(plan, "@motion", {"station": "@station"}, model="vendor/requested")
    assert pinned["draft"] is None and pinned["model"] == "vendor/requested"
    assert pinned["preflight"] == {"tool": "fal_model", "arguments": {"endpoint": "vendor/requested"}}
    assert "provider_label" not in pinned["guide"]
    alias = package(plan, "@motion", {"station": "@station"}, model="fast")
    assert alias["preflight"] == {"tool": "fal_model", "arguments": {"endpoint": VIDEO_MODELS["fast"][1]}}
    assert alias["model"] == "fast" and alias["draft"] is None


def test_an_oversize_prompt_requests_condensing_instead_of_losing_the_last_reveal():
    plan = short_plan(*(48 for _ in range(6)))
    for shot in plan["shots"]:
        shot["action"] = "A traveler reaches. " * 80
        shot["movement"] = "Physical camera move. " * 80
        shot["reveal"] = "An empty platform. " * 80
    assert len(plan["shots"][0]["movement"]) <= 2000
    handoff = package(plan, "@motion", {"station": "@station"})
    assert handoff["draft"] is None and "25,000-character" in handoff["blocked"][0]
    assert "s06" in handoff["prompt"] and len(handoff["shots"]) == 6


def test_the_handoff_draft_runs_on_happy_wan_only_when_explicitly_called(studio, fal_catalog):
    project = new_project(studio.client)["id"]
    studio.store.profiles[ALICE.id]["credits"] = 100_000
    traveler = picture_entry(studio, project, "@traveler", "Traveler")
    station = picture_entry(studio, project, "@station", "Platform")
    motion = media_entry(studio, project, "@motion", "Approved guide", "video", 3)
    handoff = package(short_plan(42, 30), "@motion", {"station": "@station"})
    assert not fal_catalog.runs
    draft = handoff["draft"]
    studio.model.script(reply(use(draft["tool"], **draft["arguments"])), reply(say("Draft ready.")))
    message(studio.client, project, "Generate the approved 480p draft.")
    assert ended(studio.client, project)[-1]["ok"]
    ((endpoint, sent),) = fal_catalog.runs
    assert endpoint == HAPPY_WAN and sent["duration"] == 3 and sent["resolution"] == "480p"
    assert sent["aspect_ratio"] == "9:16" and sent["audio"] is True
    assert traveler["media"][0]["path"] in sent["reference_image_urls"][0]
    assert station["media"][0]["path"] in sent["reference_image_urls"][1]
    assert motion["media"][0]["path"] in sent["reference_video_urls"][0]
    assert "Video 1 for composition" in sent["prompt"]
    assert "Image 1 sets traveler" in sent["prompt"] and "Image 2 sets station" in sent["prompt"]
