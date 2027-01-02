# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Specialized edits bind explicit media roles before the shared FAL queue and billing path."""

import json
from types import SimpleNamespace
from typing import Any

import pytest

import media_edit
from agent import Result, Turn
from agent_video import TAKE_MADE
from generation import Fal, Schema, Unfit, checked, schema_of
from models import CLAUDE_SDK, MOODY
from scripted_fal import ENDPOINTS, FILE, FILES, PROMPT, REFERENCE_URLS, ScriptedFal, openapi
from scripted_loop import ScriptedLoop
from service import PLAN_NEEDED_CALL
from test_api import (
    all_at_once,
    FAL_KEY, ended, fal_catalog, media_entry, message, new_project, picture_entry, reply, say, studio, tool_results, use,
)
from test_own_loop import answered, moody, on, stand_in, text_of
from test_plans import without_plan

__all__ = ["fal_catalog", "moody", "studio"]

KLING = "fal-ai/kling-video/v3/pro/image-to-video"
SEEDANCE = "bytedance/seedance-2.5/us/image-to-video"
SEEDANCE_REFERENCES = "bytedance/seedance-2.5/us/reference-to-video"
VOICE_CHANGER = "fal-ai/elevenlabs/voice-changer"
KLING_EDIT = "fal-ai/kling-video/o3/pro/video-to-video/edit"
WAN_EDIT = "fal-ai/wan/v2.7/edit-video"
CLIP_OUTPUT = {"video": FILE}
KIND_URL = {"type": "string"}
ANCHORED = {
    "prompt": PROMPT,
    "end_image_url": KIND_URL,
    "generate_audio": {"type": "boolean"},
}
# The instruction edits' inputs in the shapes fal's live schemas give them: Kling's reference images an optional list
EDIT_INPUTS = {
    KLING_EDIT: {
        "prompt": {"type": "string", "maxLength": 2500, "description": "Text prompt for video generation. Reference video as @Video1."},
        "video_url": {"type": "string", "_fal_ui_field": "video"},
        "image_urls": {"anyOf": [{"type": "array", "items": {"type": "string", "_fal_ui_field": "image"}}, {"type": "null"}]},
        "keep_audio": {"type": "boolean", "default": True},
        "elements": {"anyOf": [{"type": "array", "items": {"type": "object"}}, {"type": "null"}]},
        "shot_type": {"type": "string", "const": "customize", "default": "customize"},
    },
    WAN_EDIT: {
        "prompt": {"type": "string", "minLength": 1},
        "video_url": {"type": "string"},
        "reference_image_url": {"anyOf": [{"type": "string", "ui": {"field": "image"}}, {"type": "null"}]},
        "audio_setting": {"type": "string", "enum": ["auto", "origin"], "default": "auto"},
        "aspect_ratio": {"anyOf": [{"type": "string", "enum": ["16:9", "9:16", "1:1", "4:3", "3:4"]}, {"type": "null"}]},
        "resolution": {"type": "string", "enum": ["720p", "1080p"], "default": "1080p"},
        "duration": {"type": "integer", "enum": [0, *range(2, 11)], "default": 0},
        "seed": {"anyOf": [{"type": "integer"}, {"type": "null"}]},
    },
}


def edit_schema(endpoint: str) -> Schema:
    """An instruction edit's schema as `Fal.schema` reads it from its OpenAPI document."""
    return schema_of(endpoint, openapi(endpoint, EDIT_INPUTS[endpoint], ["prompt", "video_url"], CLIP_OUTPUT))


def instruction_edit(controls: dict[str, Any], endpoint: str | None = None, **media: str) -> media_edit.EditRequest:
    """An instruction edit of `@shot` with these settings, guided by any other roles given."""
    return media_edit.request("instruction_edit", {"source_video": "@shot", **media}, "Make @shot snowy.", controls, endpoint)


def candidate_for(request: media_edit.EditRequest, endpoint: str) -> media_edit.Candidate:
    """The request's candidate for one endpoint."""
    return next(candidate for candidate in request.candidates if candidate.endpoint == endpoint)


@pytest.fixture
def edit_catalog(fal_catalog: ScriptedFal, monkeypatch: pytest.MonkeyPatch) -> ScriptedFal:
    install_edit_catalog(fal_catalog, monkeypatch)
    return fal_catalog


def install_edit_catalog(fal_catalog: ScriptedFal, monkeypatch: pytest.MonkeyPatch) -> None:
    """Install the two anchor modes and one rights-dependent edit in the offline catalog."""
    for endpoint, start, settings in (
        (KLING, "start_image_url", {"duration": {"type": "string", "enum": ["5", "10"]}}),
        (SEEDANCE, "image_url", {"duration": {"type": "string", "enum": ["4", "5"]},
                                 "resolution": {"type": "string", "enum": ["480p", "720p", "1080p"]}}),
    ):
        inputs = {**ANCHORED, start: KIND_URL, **settings}
        monkeypatch.setitem(ENDPOINTS, endpoint, {
            "entry": (endpoint, "image-to-video", "", "active"),
            "schema": (inputs, [start], CLIP_OUTPUT),
            "price": (0.05, "second"),
        })
        fal_catalog.answers[endpoint] = {"video": {"url": f"{FILES}/transition.mp4", "content_type": "video/mp4"}}
    monkeypatch.setitem(ENDPOINTS, VOICE_CHANGER, {
        "entry": ("Voice changer", "audio-to-audio", "", "active"),
        "schema": ({"audio_url": KIND_URL, "voice": {"type": "string"}}, ["audio_url"], {"audio": FILE}),
        "price": (0.05, "second"),
    })


@pytest.mark.parametrize(("endpoint", "start"), [(KLING, "start_image_url"), (SEEDANCE, "image_url")])
def test_transition_maps_opening_and_closing_to_distinct_fields(endpoint, start):
    """An ordered pair of required anchors is passed into both dedicated fields."""
    request = media_edit.request(
        "transition", {"start_frame": "@closed", "end_frame": "@open"},
        "Animate @closed toward @open.", {"duration_seconds": 5, "generate_audio": False}, endpoint,
    )
    inputs = {**ANCHORED, start: KIND_URL, "duration": {"type": "string", "enum": ["5"]}}
    schema = schema_of(endpoint, openapi(endpoint, inputs, [start], CLIP_OUTPUT))
    settings, references = media_edit.bind(request, request.candidates[0], schema)
    assert references == {start: ["@closed"], "end_image_url": ["@open"]}
    assert settings == {"prompt": "Animate the opening frame toward the closing frame.", "duration": "5", "generate_audio": False}


def test_multimodal_reference_keeps_order_and_uses_the_mode_specific_labels_once():
    """Reference clips and tracks have their own ordered fields and never consume frame anchors."""
    request = media_edit.request(
        "multimodal_reference",
        {"reference_images": ["@hero", "@image1"], "reference_videos": ["@motion"], "reference_audio": ["@theme"]},
        "Follow @motion with @hero and @image1. Use @theme.", {}, None,
    )
    inputs = {
        "prompt": PROMPT,
        "image_urls": REFERENCE_URLS,
        "video_urls": REFERENCE_URLS,
        "audio_urls": REFERENCE_URLS,
        "task": {"type": "string", "enum": ["auto", "reference", "editing", "extension"]},
    }
    schema = schema_of(SEEDANCE_REFERENCES, openapi(SEEDANCE_REFERENCES, inputs, [], CLIP_OUTPUT))
    settings, references = media_edit.bind(request, request.candidates[0], schema)
    assert references == {
        "image_urls": ["@hero", "@image1"], "video_urls": ["@motion"], "audio_urls": ["@theme"],
    }
    assert settings == {"prompt": "Follow @Video1 with @Image1 and @Image2. Use @Audio1.", "task": "reference"}
    assert checked(schema, {**settings, **references}) == {**settings, **references}


def test_animate_uses_the_seedance_start_frame_without_a_synthetic_end():
    """A single opening anchor remains a single opening anchor."""
    request = media_edit.request("animate", {"start_frame": "@open"}, "Move the camera.", {"generate_audio": False}, None)
    inputs = {**ANCHORED, "image_url": KIND_URL}
    schema = schema_of(SEEDANCE, openapi(SEEDANCE, inputs, ["image_url"], CLIP_OUTPUT))
    settings, references = media_edit.bind(request, request.candidates[0], schema)
    assert references == {"image_url": ["@open"]}
    assert settings["generate_audio"] is False


@pytest.mark.parametrize("end_shape", [{}, {"end_image_url": REFERENCE_URLS}, {"end_image_url": {"type": "boolean"}}])
def test_transition_refuses_an_endpoint_that_no_longer_supports_the_end_frame(end_shape):
    """A required closing anchor retains its own scalar image slot when a provider schema changes."""
    request = media_edit.request("transition", {"start_frame": "@closed", "end_frame": "@open"}, None, {}, KLING)
    inputs = {"start_image_url": KIND_URL, "prompt": PROMPT, **end_shape}
    schema = schema_of(KLING, openapi(KLING, inputs, ["start_image_url"], CLIP_OUTPUT))
    with pytest.raises(Unfit, match="end_frame in end_image_url"):
        media_edit.bind(request, request.candidates[0], schema)


def test_reference_preflight_refuses_a_schema_without_explicit_reference_mode():
    """Multimodal guidance needs a provider mode that keeps video references as guidance."""
    request = media_edit.request("multimodal_reference", {"reference_videos": ["@guide"]}, "Use @guide.", {}, None)
    inputs = {"prompt": PROMPT, "video_urls": REFERENCE_URLS}
    schema = schema_of(SEEDANCE_REFERENCES, openapi(SEEDANCE_REFERENCES, inputs, [], CLIP_OUTPUT))
    with pytest.raises(Unfit, match="task"):
        media_edit.bind(request, request.candidates[0], schema)


def test_lip_sync_does_not_repurpose_a_delivery_toggle_as_a_timing_mode():
    """FAL's boolean inline delivery switch cannot fulfill a requested lip-sync timing mode."""
    request = media_edit.request(
        "lip_sync", {"source_video": "@shot", "dialogue_audio": "@line"}, None, {"sync_mode": "loop"}, None,
    )
    candidate, = request.candidates
    inputs = {"video_url": KIND_URL, "audio_url": KIND_URL, "sync_mode": {"type": "boolean"}}
    schema = schema_of(candidate.endpoint, openapi(candidate.endpoint, inputs, [], CLIP_OUTPUT))
    with pytest.raises(Unfit, match="lip-sync timing mode"):
        media_edit.bind(request, candidate, schema)


def test_the_upscaler_is_asked_for_h264_which_a_browser_plays():
    request = media_edit.request("upscale", {"source_video": "@shot"}, None, {"upscale_factor": 2}, None)
    candidate = request.candidates[0]
    inputs = {"video_url": KIND_URL, "upscale_factor": {"type": "number"}, "H264_output": {"type": "boolean"}}
    settings, _ = media_edit.bind(request, candidate, schema_of(candidate.endpoint, openapi(candidate.endpoint, inputs, [], {"video": FILE})))
    assert settings["H264_output"] is True


@pytest.mark.parametrize(
    ("operation", "roles", "prompt", "controls", "fields"),
    [
        ("upscale", {"source_video": "@shot"}, None, {"upscale_factor": 2}, {"video_url": ["@shot"]}),
        ("outpaint", {"source_image": "@art"}, None, {"expand_left": 32}, {"image_url": ["@art"]}),
        ("reframe", {"source_video": "@shot"}, None, {"aspect_ratio": "9:16"}, {"video_url": ["@shot"]}),
        ("remove_background", {"source_image": "@art"}, None, {"crop_to_bbox": True}, {"image_url": ["@art"]}),
        ("remove_background", {"source_video": "@shot"}, None, {"output_codec": "vp9"}, {"video_url": ["@shot"]}),
        ("motion_control", {"subject_image": "@cast", "motion_video": "@move"}, None, {"character_orientation": "video"},
         {"image_url": ["@cast"], "video_url": ["@move"]}),
        ("voice_change", {"source_audio": "@guide"}, None, {"voice": "Rachel"}, {"audio_url": ["@guide"]}),
        ("dubbing", {"source_video": "@shot"}, None, {"target_lang": "fr"}, {"video_url": ["@shot"]}),
        ("dubbing", {"source_audio": "@line"}, None, {"target_lang": "fr"}, {"audio_url": ["@line"]}),
        ("lip_sync", {"source_video": "@shot", "dialogue_audio": "@line"}, None, {"sync_mode": "silence"},
         {"video_url": ["@shot"], "audio_url": ["@line"]}),
        ("extend", {"source_video": "@shot"}, "Continue the push in.", {}, {"video_url": ["@shot"]}),
        ("instruction_edit", {"source_video": "@shot", "reference_image": "@art"}, "Change the color of the scarf.",
         {"audio_setting": "origin"}, {"video_url": ["@shot"], "reference_image_url": ["@art"]}),
    ],
)
def test_specialized_edits_bind_only_their_documented_input_fields(operation, roles, prompt, controls, fields):
    """Distinct editable sources, performance guides and new lines retain their purpose at submission."""
    request = media_edit.request(operation, roles, prompt, controls, None)
    candidate, = (candidate for candidate in request.candidates if set(fields) <= set(candidate.fields.values()))
    control_types = {
        "upscale_factor": {"type": "number"},
        "expand_left": {"type": "integer"},
        "aspect_ratio": {"type": "string"},
        "crop_to_bbox": {"type": "boolean"},
        "output_codec": {"enum": ["vp9", "h264"], "type": "string"},
        "character_orientation": {"enum": ["image", "video"], "type": "string"},
        "voice": {"type": "string"},
        "target_lang": {"type": "string"},
        "sync_mode": {"enum": ["cut_off", "loop", "bounce", "silence", "remap"], "type": "string"},
        "audio_setting": {"enum": ["auto", "origin"], "type": "string"},
    }
    inputs = {**dict.fromkeys(fields, KIND_URL), **{name: control_types[name] for name in controls}, "prompt": PROMPT}
    schema = schema_of(candidate.endpoint, openapi(candidate.endpoint, inputs, [], {candidate.makes: FILE}))
    settings, bound = media_edit.bind(request, candidate, schema)
    assert bound == fields
    assert settings == {**controls, **({"prompt": prompt} if prompt else {})}
    mock_urls = {field: f"https://storage.example/{tags[0][1:]}" for field, tags in bound.items()}
    assert checked(schema, {**settings, **mock_urls}) == {**settings, **mock_urls}


@pytest.mark.parametrize(("duration_field", "duration"), [("duration", 4), ("duration_ms", 4000)])
def test_extension_duration_is_added_length_independent_of_source_length(duration_field, duration):
    """Four added seconds stay four seconds when the measured source clip is ten seconds."""
    request = media_edit.request("extend", {"source_video": "@shot"}, "Continue.", {"duration_seconds": 4}, None)
    candidate, = request.candidates
    inputs = {"video_url": KIND_URL, "prompt": PROMPT, duration_field: {"type": "integer"}}
    schema = schema_of(candidate.endpoint, openapi(candidate.endpoint, inputs, [], CLIP_OUTPUT))

    media_edit.check_source_lengths(request, candidate, {"source_video": [10]})
    settings, _ = media_edit.bind(request, candidate, schema)
    assert settings[duration_field] == duration


def test_extension_refuses_to_round_a_fractional_duration_when_the_schema_changes():
    """Fractional milliseconds are never rounded into an unrequested extension."""
    request = media_edit.request("extend", {"source_video": "@shot"}, "Continue.", {"duration_seconds": 4.0005}, None)
    candidate, = request.candidates
    inputs = {"video_url": KIND_URL, "prompt": PROMPT, "duration_ms": {"type": "integer"}}
    schema = schema_of(candidate.endpoint, openapi(candidate.endpoint, inputs, [], CLIP_OUTPUT))
    with pytest.raises(Unfit, match="whole number of milliseconds"):
        media_edit.bind(request, candidate, schema)


@pytest.mark.parametrize(("operation", "seconds"), [("extend", 1), ("extend", 16), ("reframe", 61)])
def test_documented_source_runtime_limits_apply_when_media_has_a_duration(operation, seconds):
    """A clip outside the mode's documented input range is refused before pricing."""
    controls = {"aspect_ratio": "9:16"} if operation == "reframe" else {}
    request = media_edit.request(operation, {"source_video": "@shot"}, "Continue." if operation == "extend" else None, controls, None)
    candidate, = request.candidates
    with pytest.raises(media_edit.EditError) as error:
        media_edit.check_source_lengths(request, candidate, {"source_video": [seconds]})
    assert error.value.code == "source_duration_unsupported"


def test_instruction_edit_tries_kling_first_and_keeps_wan_for_what_kling_cannot_take():
    """The edit that keeps every cut on its frame runs first, and the other still takes the rest."""
    assert [candidate.endpoint for candidate in instruction_edit({}).candidates] == [KLING_EDIT, WAN_EDIT]


@pytest.mark.parametrize("pin", [KLING_EDIT, WAN_EDIT])
def test_a_pinned_instruction_edit_runs_only_that_endpoint(pin):
    """Either curated endpoint can be pinned, and the pin is the only candidate."""
    assert [candidate.endpoint for candidate in instruction_edit({}, pin).candidates] == [pin]


def test_the_live_kling_shape_takes_one_source_clip_and_a_list_of_reference_images():
    """Kling's optional list of images reads as a list of image URLs, and its clip as one video URL."""
    schema = edit_schema(KLING_EDIT)
    clip, images = schema.fields["video_url"], schema.fields["image_urls"]
    assert (clip.takes, clip.many) == ("video", False)
    assert (images.takes, images.many) == ("image", True)


def test_kling_takes_the_single_reference_image_as_a_one_item_list():
    """One reference image goes to Kling's list field as a list of one, and the payload holds to its schema."""
    request = instruction_edit({}, reference_image="@art")
    schema = edit_schema(KLING_EDIT)
    settings, references = media_edit.bind(request, candidate_for(request, KLING_EDIT), schema)
    assert references == {"video_url": ["@shot"], "image_urls": ["@art"]}
    payload = {**settings, "video_url": "https://storage.example/shot", "image_urls": ["https://storage.example/art"]}
    assert checked(schema, payload) == payload


def test_a_single_role_is_still_refused_where_its_candidate_does_not_send_it_as_a_list():
    """Wan's reference image stays one image: a schema that turned it into a list is a drift, not a fit."""
    request = instruction_edit({}, WAN_EDIT, reference_image="@art")
    inputs = {**EDIT_INPUTS[WAN_EDIT], "reference_image_url": {"type": "array", "items": {"type": "string"}}}
    schema = schema_of(WAN_EDIT, openapi(WAN_EDIT, inputs, ["prompt", "video_url"], CLIP_OUTPUT))
    with pytest.raises(Unfit, match="reference_image in reference_image_url"):
        media_edit.bind(request, request.candidates[0], schema)


@pytest.mark.parametrize(
    ("seconds", "fits"),
    [(2.5, [WAN_EDIT]), (3, [KLING_EDIT, WAN_EDIT]), (10, [KLING_EDIT, WAN_EDIT]), (12, [KLING_EDIT]), (15.015, [KLING_EDIT]), (15.1, []), (16, [])],
)
def test_each_instruction_edit_candidate_takes_only_the_source_lengths_its_endpoint_does(seconds, fits):
    """Kling takes a clip of 3 to 15.05 seconds and Wan one of 2 to 10, so a clip one cannot take falls to the other."""
    request = instruction_edit({})
    taken = []
    for candidate in request.candidates:
        try:
            media_edit.check_source_lengths(request, candidate, {"source_video": [seconds]})
        except media_edit.EditError as error:
            assert error.code == "source_duration_unsupported"
        else:
            taken.append(candidate.endpoint)
    assert taken == fits


@pytest.mark.parametrize(
    ("controls", "endpoint", "sent"),
    [
        ({"keep_audio": True}, KLING_EDIT, {"keep_audio": True}),
        ({"keep_audio": False}, KLING_EDIT, {"keep_audio": False}),
        ({"keep_audio": True}, WAN_EDIT, {"audio_setting": "origin"}),
        ({"keep_audio": False}, WAN_EDIT, {"audio_setting": "auto"}),
        ({"audio_setting": "origin"}, KLING_EDIT, {"keep_audio": True}),
        ({"audio_setting": "origin"}, WAN_EDIT, {"audio_setting": "origin"}),
        ({"audio_setting": "auto"}, WAN_EDIT, {"audio_setting": "auto"}),
    ],
)
def test_the_source_sound_setting_reaches_each_endpoint_in_its_own_field(controls, endpoint, sent):
    """Keeping the source's sound is one setting, sent as a switch to Kling and as an audio mode to Wan."""
    request = instruction_edit(controls)
    schema = edit_schema(endpoint)
    settings, _ = media_edit.bind(request, candidate_for(request, endpoint), schema)
    assert {name: value for name, value in settings.items() if name != "prompt"} == sent
    assert checked(schema, {**settings, "video_url": "https://storage.example/shot"})


def test_letting_the_model_decide_the_sound_makes_kling_unfit():
    """Kling can keep or drop the source's sound but has no mode where the model decides."""
    request = instruction_edit({"audio_setting": "auto"})
    with pytest.raises(Unfit, match="audio_setting auto"):
        media_edit.bind(request, candidate_for(request, KLING_EDIT), edit_schema(KLING_EDIT))


@pytest.mark.parametrize("controls", [{"keep_audio": True, "audio_setting": "origin"}, {"keep_audio": "yes"}])
def test_the_source_sound_is_given_once_as_one_kind_of_setting(controls):
    """Both sound settings at once, or a switch that is not a boolean, is refused before the provider is asked."""
    with pytest.raises(media_edit.EditError) as error:
        instruction_edit(controls)
    assert error.value.code == "invalid_settings"


@pytest.mark.parametrize(
    "controls",
    [{"aspect_ratio": "9:16"}, {"resolution": "720p"}, {"seed": 7}, {"duration_seconds": 4}, {"duration": 4}],
)
def test_a_setting_only_wan_takes_makes_kling_unfit_and_binds_on_wan(controls):
    """A setting the first endpoint lacks moves the edit to the one that takes it, with a refusal true of either."""
    request = instruction_edit(controls)
    with pytest.raises(Unfit, match=f"{KLING_EDIT} (does not take|takes no)"):
        media_edit.bind(request, candidate_for(request, KLING_EDIT), edit_schema(KLING_EDIT))
    settings, _ = media_edit.bind(request, candidate_for(request, WAN_EDIT), edit_schema(WAN_EDIT))
    assert settings["duration" if "duration_seconds" in controls else next(iter(controls))] == next(iter(controls.values()))


@pytest.mark.parametrize(
    ("endpoint", "prompt", "sent"),
    [
        (KLING_EDIT, "Make @shot snowy, the sky of @art.", "Make @Video1 snowy, the sky of @Image1."),
        (WAN_EDIT, "Make @shot snowy, the sky of @art.", "Make the source clip snowy, the sky of the reference image."),
        (KLING_EDIT, "Make it snowy.", "Make it snowy."),
        (WAN_EDIT, "Make it snowy.", "Make it snowy."),
    ],
)
def test_an_instruction_edit_prompt_names_its_media_as_each_endpoint_does(endpoint, prompt, sent):
    """Kling's prompt names its clip and image by its own reference names, and Wan's by their roles."""
    request = media_edit.request("instruction_edit", {"source_video": "@shot", "reference_image": "@art"}, prompt, {}, None)
    settings, _ = media_edit.bind(request, candidate_for(request, endpoint), edit_schema(endpoint))
    assert settings["prompt"] == sent


@pytest.mark.parametrize(
    ("operation", "roles", "controls", "pin", "code"),
    [
        ("transition", {"start_frame": "@a"}, {}, None, "missing_roles"),
        ("animate", {"start_frame": "@a", "end_frame": "@b"}, {}, None, "unsupported_roles"),
        ("transition", {"start_frame": "@a", "end_frame": "@b"}, {}, "fal-ai/other", "incompatible_pin"),
        ("transition", {"start_frame": "@a", "end_frame": "@b"}, {"end_image_url": "https://example.test"}, None, "invalid_settings"),
        ("transition", {"start_frame": "@a", "end_frame": "@b"}, {"aspect_ratio": "9:16"}, SEEDANCE, "native_aspect_unsupported"),
        ("multimodal_reference", {"reference_images": "@a"}, {}, None, "invalid_media"),
        ("outpaint", {"source_image": "@a"}, {"expand_left": 0}, None, "invalid_settings"),
        ("remove_background", {"source_image": "@a", "source_video": "@b"}, {}, None, "invalid_media"),
        ("dubbing", {"source_video": "@a", "source_audio": "@b"}, {"target_lang": "fr"}, None, "invalid_media"),
        ("reframe", {"source_video": "@a"}, {}, None, "invalid_settings"),
    ],
)
def test_incompatible_requests_fail_before_provider_discovery(operation, roles, controls, pin, code):
    """Role, model pin, and settings failures have actionable categories without calling FAL."""
    with pytest.raises(media_edit.EditError) as error:
        media_edit.request(operation, roles, None, controls, pin)
    assert error.value.code == code


def test_media_edit_preflight_and_submission_share_validated_bindings(studio, edit_catalog, monkeypatch):
    """A stale closing field allows an unpinned fallback, and the pinned paid edit is refused."""
    kling = ENDPOINTS[KLING]
    inputs, required, outputs = kling["schema"]
    monkeypatch.setitem(ENDPOINTS, KLING, {
        **kling, "schema": ({name: field for name, field in inputs.items() if name != "end_image_url"}, required, outputs),
    })
    project = new_project(studio.client)
    opening = picture_entry(studio, project["id"], "@closed", "Closed bottle")
    closing = picture_entry(studio, project["id"], "@open", "Open bottle")
    controls = {"duration_seconds": 5, "generate_audio": False, "resolution": "1080p"}
    edit = {"operation": "transition", "media": {"start_frame": "@closed", "end_frame": "@open"},
            "prompt": "Opening movement", "input": controls}
    target = {"section": "Shots", "name": "Open up", "tag": "@opened"}
    dry = use("media_edit", **edit, preflight=True, save_to=target)
    pinned = use("media_edit", **edit, endpoint=KLING)
    paid = use("media_edit", **edit, save_to=target)
    studio.model.script(reply(dry), reply(pinned), reply(paid), reply(say("Done.")))
    message(studio.client, project["id"], "Make a five-second 1080p silent transition between @closed and @open.")

    assert len(edit_catalog.runs) == 1, ended(studio.client, project["id"])
    (endpoint, body), = edit_catalog.runs
    assert endpoint == SEEDANCE
    assert opening["media"][0]["path"] in body["image_url"]
    assert closing["media"][0]["path"] in body["end_image_url"]
    assert (body["duration"], body["generate_audio"], body["resolution"]) == ("5", False, "1080p")

    dry_result = json.loads(tool_results(studio.model.requests[1])[dry["id"]]["content"])
    assert dry_result["status"] == "validated" and dry_result["endpoint"] == SEEDANCE
    assert dry_result["rejected"][0]["endpoint"] == KLING
    assert dry_result["bindings"]["end_frame"] == {"field": "end_image_url", "tags": ["@open"]}
    assert "http" not in json.dumps(dry_result)
    pinned_result = json.loads(tool_results(studio.model.requests[2])[pinned["id"]]["content"])
    assert pinned_result["error"] == "incompatible_schema" and pinned_result["rejected"][0]["endpoint"] == KLING
    assert "end_frame" in pinned_result["message"]

    dry_end, pin_end, paid_end = ended(studio.client, project["id"])
    assert "credits" not in dry_end and "credits" not in pin_end
    assert paid_end["credits"] > 0
    assert paid_end["media_edit"]["bindings"] == {"start_frame": "image_url", "end_frame": "end_image_url"}
    assert "@closed" not in json.dumps(paid_end["media_edit"])
    assert paid_end["media"][0]["made_with"]
    handed = tool_results(studio.model.requests[3])[paid["id"]]["content"]
    assert TAKE_MADE in str(handed), "an edited video is handed over as any finished one is"


def test_voice_change_needs_confirmed_permission_before_paid_submission(studio, edit_catalog):
    """An unchecked rights claim stops a paid tool before catalog, queue, or credit work."""
    project = new_project(studio.client)
    edit = use("media_edit", operation="voice_change", media={"source_audio": "@line"}, input={"voice": "Rachel"})
    studio.model.script(reply(edit), reply(say("Please confirm permission.")))
    message(studio.client, project["id"], "Change the voice in @line.")
    result = json.loads(tool_results(studio.model.requests[1])[edit["id"]]["content"])
    assert result["error"] == "consent_required"
    assert not edit_catalog.requests


def test_preflight_checks_an_edit_without_a_balance_or_a_video_plan(studio, edit_catalog, monkeypatch):
    """Preflight does not hold credits or create the destination. Paid video still needs a plan."""
    project = without_plan(studio)
    picture_entry(studio, project["id"], "@opening", "Opening")
    target = {"section": "Shots", "name": "First shot", "tag": "@new-shot"}
    options = {"operation": "animate", "media": {"start_frame": "@opening"}, "save_to": target}
    dry = use("media_edit", **options, preflight=True)
    spent = use("media_edit", **options)
    no_plan = use("media_edit", **options)
    studio.model.script(reply(dry), reply(spent), reply(say("Ready to run when eligible.")))
    with monkeypatch.context() as zero_balance:
        zero_balance.setattr(studio.agent, "reserve", lambda *_args: pytest.fail("Preflight must not reserve credits."))
        zero_balance.setattr(studio.sessions, "balance", lambda _user_id: 0)
        message(studio.client, project["id"], "Check whether I can animate @opening.")
    dry_result = json.loads(tool_results(studio.model.requests[1])[dry["id"]]["content"])
    assert dry_result["status"] == "validated" and dry_result["plan_required"]
    assert not edit_catalog.runs
    assert "@new-shot" not in {asset["tag"] for asset in studio.sessions.project_assets(project)}

    studio.model.script(reply(no_plan), reply(say("That waits on you.")))
    message(studio.client, project["id"], "Now animate @opening.")
    assert tool_results(studio.model.requests[-1])[no_plan["id"]]["content"] == PLAN_NEEDED_CALL
    assert not edit_catalog.runs


@pytest.mark.parametrize("loop", (MOODY, CLAUDE_SDK))
def test_media_edit_schema_and_preflight_survive_each_tool_bridge(
    moody: SimpleNamespace, monkeypatch: pytest.MonkeyPatch, loop: str,
) -> None:
    """Both loops apply the nested tool schema and pass valid roles to one mock FAL run."""
    all_at_once(moody)
    catalog = ScriptedFal()
    install_edit_catalog(catalog, monkeypatch)
    moody.agent.generator = Fal(FAL_KEY, transport=catalog.transport)
    called_edit = moody.agent.tool_media_edit
    invoked: list[dict[str, Any]] = []

    def note_invocation(turn: Turn, **arguments: Any) -> Result:
        invoked.append(arguments)
        return called_edit(turn, **arguments)

    monkeypatch.setattr(moody.agent, "tool_media_edit", note_invocation)
    on(moody, loop)
    model = stand_in(moody, loop)
    project = new_project(moody.client)
    opening = picture_entry(moody, project["id"], "@open", "Opening")
    closing = picture_entry(moody, project["id"], "@end", "Closing")
    roles = {"start_frame": "@open", "end_frame": "@end"}
    settings = {"duration_seconds": 5, "generate_audio": False}
    edit = {"operation": "transition", "endpoint": SEEDANCE, "prompt": "From @open to @end."}
    wrong_role = use("media_edit", **edit, media={**roles, "unknown_role": "@open"})
    wrong_flag = use("media_edit", **edit, media=roles, input={**settings, "generate_audio": "false"})
    dry = use("media_edit", **edit, media=roles, input=settings, preflight=True)
    paid = use("media_edit", **edit, media=roles, input=settings, save_to={"section": "Shots", "name": "Transition", "tag": "@result"})
    calls = [wrong_role, wrong_flag, dry, paid]
    model.script(*(reply(call) for call in calls), reply(say("Done.")))
    assert message(moody.client, project["id"], "Make a five-second silent transition.").status_code == 202

    if isinstance(model, ScriptedLoop):
        schema = model.clients[-1].tools[paid["name"]]["inputSchema"]
        results = [tool_results(request)[call["id"]] for request, call in zip(model.requests[1:], calls, strict=True)]
        texts = [result["content"] for result in results]
    else:
        schema = next(tool.input_schema for tool in model.requests[0].tools if tool.name == "media_edit")
        results = [answered(request)[call["id"]] for request, call in zip(model.requests[1:], calls, strict=True)]
        texts = [text_of(result) for result in results]
    media_schema = schema["properties"]["media"]
    assert media_schema["additionalProperties"] is False
    assert media_schema["properties"]["start_frame"]["type"] == "string"
    assert media_schema["properties"]["reference_images"]["type"] == "array"
    assert media_schema["properties"]["reference_images"]["maxItems"] == 30
    assert schema["properties"]["preflight"]["type"] == "boolean"
    assert [bool(result.get("is_error")) for result in results] == [True, True, False, False]
    assert "Input validation error" in texts[0] and "unknown_role" in texts[0]
    assert json.loads(texts[1])["error"] == "invalid_input"
    verified = json.loads(texts[2])
    assert verified["status"] == "validated"
    assert {role: binding["field"] for role, binding in verified["bindings"].items()} == {
        "start_frame": "image_url", "end_frame": "end_image_url",
    }
    assert json.loads(texts[3].splitlines()[0])["status"] == "output_saved"
    assert [invocation["media"] for invocation in invoked] == [roles, roles, roles]

    (endpoint, payload), = catalog.runs
    assert endpoint == SEEDANCE and payload["generate_audio"] is False and payload["duration"] == "5"
    assert opening["media"][0]["path"] in payload["image_url"]
    assert closing["media"][0]["path"] in payload["end_image_url"]
    assert payload["prompt"] == "From the opening frame to the closing frame."
    *unbilled, completed = ended(moody.client, project["id"])
    assert len(unbilled) == 3 and all("credits" not in end for end in unbilled)
    assert completed["credits"] > 0 and completed["media"][0]["made_with"]


def test_instruction_edit_runs_kling_and_falls_to_wan_for_a_clip_kling_cannot_take(studio, fal_catalog, monkeypatch):
    """A 12-second clip runs on Kling with its image as a list, a 2.5-second one on Wan, and a 16-second one on neither."""
    for endpoint in (KLING_EDIT, WAN_EDIT):
        monkeypatch.setitem(ENDPOINTS, endpoint, {
            "entry": (endpoint, "video-to-video", "", "active"),
            "schema": (EDIT_INPUTS[endpoint], ["prompt", "video_url"], CLIP_OUTPUT),
            "price": (0.1, "second"),
        })
        fal_catalog.answers[endpoint] = {"video": {"url": f"{FILES}/edited.mp4", "content_type": "video/mp4"}}
    project = new_project(studio.client)
    art = picture_entry(studio, project["id"], "@art", "Snowy sky")
    clips = {seconds: media_entry(studio, project["id"], tag, tag, "video", seconds) for tag, seconds in (
        ("@long", 12.0), ("@short", 2.5), ("@longer", 16.0),
    )}
    paid = use("media_edit", operation="instruction_edit", media={"source_video": "@long", "reference_image": "@art"},
               prompt="Make @long snowy under the sky of @art.", input={"keep_audio": False},
               save_to={"section": "Shots", "name": "Snowy", "tag": "@snowy"})
    short = use("media_edit", operation="instruction_edit", media={"source_video": "@short"}, prompt="Make @short snowy.",
                input={"keep_audio": True}, preflight=True)
    longer = use("media_edit", operation="instruction_edit", media={"source_video": "@longer"}, prompt="Make it snowy.",
                 preflight=True)
    studio.model.script(reply(paid), reply(short), reply(longer), reply(say("Done.")))
    message(studio.client, project["id"], "Make @long, @short and @longer snowy.")

    (endpoint, body), = fal_catalog.runs
    assert endpoint == KLING_EDIT, ended(studio.client, project["id"])
    assert clips[12.0]["media"][0]["path"] in body["video_url"]
    image, = body["image_urls"]
    assert art["media"][0]["path"] in image
    assert body["prompt"] == "Make @Video1 snowy under the sky of @Image1." and body["keep_audio"] is False

    results = [json.loads(tool_results(studio.model.requests[place])[call["id"]]["content"].splitlines()[0])
               for place, call in ((1, paid), (2, short), (3, longer))]
    assert results[0]["status"] == "output_saved" and results[0]["rejected"] == []
    assert results[1]["status"] == "validated" and results[1]["endpoint"] == WAN_EDIT
    assert [(one["endpoint"], one["code"]) for one in results[1]["rejected"]] == [(KLING_EDIT, "source_duration_unsupported")]
    assert results[2]["error"] == "no_eligible_endpoint"
    assert [(one["endpoint"], one["code"]) for one in results[2]["rejected"]] == [
        (KLING_EDIT, "source_duration_unsupported"), (WAN_EDIT, "source_duration_unsupported"),
    ]
