# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""fal's catalog as `generation.py` reads it, with fal stood in for by `scripted_fal.py` and nothing on the network.

What is tested here is the client's side: that an endpoint id is held to its
form and a request to fal's hosts alone, before anything is sent; that the
catalog, a schema, and a price are each asked once in an hour; that a schema
is read into its fields, their limits, and what the endpoint makes; that a
generation tool's arguments land in the fields that take them and an input
the schema refuses is refused; that references find an endpoint's sibling
that takes them; that a result's files are found wherever it puts them; and
that a price is waited for as fal asks, kept for when fal does not answer,
and what a finished call is charged; that a download is bounded and fal's key
never comes back in a message; and that the presets that are endpoints of the
catalog name references as their endpoints document, hold references to the
limits only the documentation states, and count what fal bills. The
tools that use this are tested through the agent in `test_api.py`, except
the reminder an image's result ends with where the project's style picture
was left out of its references, which is tested here through the agent.
"""

from __future__ import annotations

from typing import Any

import httpx
import pytest

import generation
from generation import (
    AUDIO_MODELS,
    IMAGE_ASPECT_RATIOS,
    IMAGE_MODELS,
    IMAGE_PRESETS,
    MEGABYTE,
    MODEL_NAMES,
    REFERENCE_NAMES,
    SONG_INSTRUMENTAL,
    VIDEO_MODELS,
    VIDEO_PRESETS,
    CatalogUnreachable,
    Fal,
    Price,
    TooLarge,
    Unfit,
    audio_arguments,
    audio_units,
    call_cost,
    checked,
    counted_cost,
    endpoint_input,
    fal_url,
    fitted,
    image_arguments,
    is_endpoint,
    names_for,
    output_files,
    reference_name,
    reference_refusal,
    runnable,
    top_models,
)
from media_route import STYLE_TAG
from scripted_fal import (
    EDIT, FILES, HAPPY_WAN, IMAGE_TO_3D, MESH, MUSIC, REALTIME, RETIRED, STORYBOARD, STORYBOARD_EDIT, SUNBURST, TEXT_TO_3D,
    TEXT_TO_IMAGE, TRAINER, VIDEO, ScriptedFal,
)

from test_api import ended, fal_catalog, message, new_project, picture_entry, reply, say, studio, tool_results, use

__all__ = ["fal_catalog", "studio"]

KEY = "fal-key-that-never-shows"


@pytest.fixture
def fal() -> tuple[Fal, ScriptedFal]:
    scripted = ScriptedFal()
    return Fal(KEY, transport=scripted.transport), scripted


def asked(scripted: ScriptedFal, host: str, path: str) -> int:
    """How many requests fal was sent at one address."""
    return sum(1 for request in scripted.requests if request.url.host == host and request.url.path == path)


def test_an_endpoint_id_is_held_to_its_form_and_a_url_to_fals_own_hosts():
    for good in (EDIT, "fal-ai/nano-banana-pro", "bytedance/seedream/v5.5/edit", "a/b"):
        assert is_endpoint(good), good
    for bad in ("GPT-2.5", "openai", "openai/", "/openai/x", "openai//x", "openai/../x", "openai/./x", "openai/x?y=1",
                "openai/x#y", "openai/x y", "openai/x\n", "https://evil.example/x", "openai\\x", "ÖpenAI/x"):
        assert not is_endpoint(bad), bad

    for good in ("https://api.fal.ai/v1/models", "https://queue.fal.run/a/b", "https://v3b.fal.media/files/x.png",
                 "https://fal.media/files/x.png", "https://fal.ai/api/openapi/queue/openapi.json",
                 "https://storage.googleapis.com/falserverless/x/y.png"):
        assert fal_url(good), good
    for bad in ("http://v3.fal.media/files/x.png", "https://evil.example/x", "https://fal.media.evil.example/x",
                "https://v3.fal.media@evil.example/x", "https://v3.fal.media:8443/x", "https://notfal.media/x",
                "https://storage.googleapis.com/someone-else/x.png", "https://storage.googleapis.com/falserverless/../x",
                "data:image/png;base64,AAAA", "file:///etc/passwd"):
        assert not fal_url(bad), bad


def test_the_quick_image_model_takes_every_frame_the_tool_offers_and_is_left_to_choose_where_none_is_asked(fal):
    client, _ = fal
    for urls, endpoint in (([], IMAGE_MODELS["quick"][0]), (["https://v3.fal.media/files/a.png"], IMAGE_MODELS["quick"][1])):
        for aspect_ratio in IMAGE_ASPECT_RATIOS:
            named, arguments = image_arguments("quick", "A lamp", urls, aspect_ratio, 2)
            sent = checked(client.schema(endpoint), arguments)
            assert named == endpoint and {**sent, **arguments} == sent, aspect_ratio
            assert arguments.get("aspect_ratio") == (None if aspect_ratio == "auto" else aspect_ratio)


def test_a_request_anywhere_but_fal_is_refused_before_it_is_sent(fal):
    client, scripted = fal
    scripted.answers[TEXT_TO_IMAGE] = {"images": [{"url": "https://elsewhere.example/x.png"}]}
    original = scripted.queue

    def misdirected(request):
        answer = original(request)
        if request.method == "POST":
            body = answer.json()
            return type(answer)(200, json={**body, "status_url": "https://elsewhere.example/status"})
        return answer

    scripted.queue = misdirected
    with pytest.raises(RuntimeError, match="not fal's"):
        client.run(TEXT_TO_IMAGE, {"prompt": "a lamp"}, lambda: True, 60)
    with pytest.raises(RuntimeError, match="not fal's"):
        client.download("https://elsewhere.example/x.png", 1024)
    with pytest.raises(ValueError):
        client.run("openai/../../elsewhere", {}, lambda: True, 60)
    assert {request.url.host for request in scripted.requests} == {"queue.fal.run"}, "nothing reached another host"


def test_the_catalog_a_schema_and_a_price_are_each_asked_once_an_hour(fal, monkeypatch):
    client, scripted = fal
    now = [1000.0]
    monkeypatch.setattr(generation.time, "monotonic", lambda: now[0])
    first = client.models("gpt image 2.5", None, 10)
    assert [endpoint.id for endpoint in first][:3] == [TEXT_TO_IMAGE, EDIT, SUNBURST]
    assert client.models("gpt image 2.5", None, 10) == first
    assert client.models(None, "text-to-3d", 10)[0].id == TEXT_TO_3D and client.models(None, "text-to-3d", 10)[1:] == []
    assert client.endpoint(EDIT).category == "image-to-image" and client.endpoint(EDIT) is client.endpoint(EDIT)
    assert client.endpoint("nobody/nothing") is None and client.endpoint("GPT-2.5") is None
    assert client.schema(EDIT) is client.schema(EDIT)
    prices = client.prices([EDIT, TEXT_TO_3D])
    assert (str(prices[EDIT]), str(prices[TEXT_TO_3D])) == ("$1 per unit", "$0.01 per credit")
    assert client.price(EDIT) == prices[EDIT] and client.prices([RETIRED, EDIT]) == {EDIT: prices[EDIT]}, (
        "fal refuses a batch with an endpoint it does not price; the price kept stands"
    )
    counts = (asked(scripted, "api.fal.ai", "/v1/models"), asked(scripted, "fal.ai", "/api/openapi/queue/openapi.json"),
              asked(scripted, "api.fal.ai", "/v1/models/pricing"))
    assert counts == (4, 1, 2), "two searches, two entries, one schema, one batch of prices and the refused one"

    now[0] += generation.CATALOG_SECONDS + 1
    client.models("gpt image 2.5", None, 10)
    client.schema(EDIT)
    client.price(EDIT)
    assert (asked(scripted, "api.fal.ai", "/v1/models"), asked(scripted, "fal.ai", "/api/openapi/queue/openapi.json"),
            asked(scripted, "api.fal.ai", "/v1/models/pricing")) == (5, 2, 3), "an hour on, fal is asked again"
    assert all("authorization" not in request.headers for request in scripted.requests if request.url.host == "fal.ai"), (
        "a schema is public: the key goes only to fal's APIs"
    )

    scripted.down = True
    with pytest.raises(CatalogUnreachable):
        client.models("something new", None, 10)
    assert client.models("gpt image 2.5", None, 10) == client.models("gpt image 2.5", None, 10), "what was read stays read"


def test_a_price_fal_asks_to_be_asked_again_for_is_waited_for_as_its_retry_after_says_within_a_bound(fal):
    client, scripted = fal
    waits: list[float] = []
    client.sleep = waits.append
    scripted.throttled = ["24"]
    assert str(client.price(EDIT)) == "$1 per unit" and waits == [24.0]
    scripted.throttled = ["20", "20"]
    assert client.price(VIDEO) is None and waits == [24.0, 20.0], "a second wait would pass the bound, so fal is not asked a third time"
    assert asked(scripted, "api.fal.ai", "/v1/models/pricing") == 4
    scripted.throttled = ["0"] * 50
    assert client.price(VIDEO) is None and sum(waits[2:]) <= generation.PRICE_WAIT_SECONDS, "a wait of nothing is no leave to ask without end"
    assert all(wait > 0 for wait in waits)


def test_a_price_fal_gave_stands_however_old_when_its_pricing_api_does_not_answer(fal, monkeypatch):
    client, scripted = fal
    now = [1000.0]
    monkeypatch.setattr(generation.time, "monotonic", lambda: now[0])
    given = client.price(EDIT)
    now[0] += 10 * generation.CATALOG_SECONDS
    scripted.prices_down = True
    assert client.price(EDIT) == given and client.prices([EDIT, VIDEO]) == {EDIT: given}, "a price never given stays unknown"
    scripted.prices_down = False
    assert str(client.price(VIDEO)) == "$0.07 per second", "fal answering again is asked again"


def test_a_finished_call_costs_what_fal_billed_else_what_it_counts_else_one_unit_of_its_price(fal):
    client, scripted = fal
    assert call_cost(client, VIDEO, 2, {"second": 6}) == 0.14, "fal's billed units, not the seconds counted"
    assert asked(scripted, "api.fal.ai", "/v1/models/pricing/estimate") == 0
    assert call_cost(client, VIDEO, None, {"second": 6}) == 0.42, "the seconds counted, where fal did not say"
    assert call_cost(client, EDIT, None, {}) == 0.1086, "fal's estimate, where nothing counts its unit"
    assert call_cost(client, MESH, None, {}) == 0.25, "one unit of the price, where fal estimates nothing either"
    scripted.prices_down = True
    assert call_cost(client, "nobody/nothing", 3, {}) is None, "nothing at all where fal never gave a price"
    _, billed = client.run(TEXT_TO_IMAGE, {"prompt": "a lamp", "num_images": 1}, lambda: True, 60)
    assert billed is None, "a result's answer that names no units says none"
    scripted.billing[TEXT_TO_IMAGE] = "3"
    assert client.run(TEXT_TO_IMAGE, {"prompt": "a lamp", "num_images": 1}, lambda: True, 60)[1] == 3.0
    scripted.billing[TEXT_TO_IMAGE] = "several"
    assert client.run(TEXT_TO_IMAGE, {"prompt": "a lamp", "num_images": 1}, lambda: True, 60)[1] is None


def test_a_schema_says_each_input_its_limits_what_the_endpoint_makes_and_which_argument_goes_where(fal):
    client, _ = fal
    edit = client.schema(EDIT)
    summaries = {field.name: field.summary for field in edit.fields.values()}
    assert list(summaries) == ["prompt", "image_urls", "image_size", "num_images", "quality", "sync_mode"], "in fal's order"
    assert summaries["image_urls"] == {"name": "image_urls", "type": "list of string", "required": True, "max_items": 16,
                                       "takes": "image URLs", "description": "The URLs of the images to use as a reference."}
    assert summaries["num_images"]["min"] == 1 and summaries["num_images"]["max"] == 10 and summaries["num_images"]["default"] == 1
    assert summaries["image_size"]["type"] == "object (width, height) or string" and "landscape_16_9" in summaries["image_size"]["choices"]
    assert summaries["prompt"]["max_length"] == 32000 and summaries["prompt"]["required"] is True
    assert edit.outputs == {"images": "list of image files"} and edit.makes == ("image",)
    assert edit.roles() == {"prompt": "prompt", "references": {"image": "image_urls"}, "count": "num_images", "aspect_ratio": "image_size"}

    boat = client.schema(TEXT_TO_3D)
    assert boat.outputs == {"model_mesh": "model file", "rendered_image": "image file", "model_urls": "files", "task_id": "text"}
    assert boat.makes == ("image", "model") and boat.unusable is None
    assert client.schema(MUSIC).roles() == {"prompt": "prompt", "duration_seconds": "music_length_ms", "instrumental": "force_instrumental"}
    assert "real time" in client.schema(REALTIME).unusable
    assert "path on a machine" in client.schema(TRAINER).unusable
    with pytest.raises(Unfit, match="no schema"):
        client.schema("nobody/nothing")


def test_each_argument_lands_in_the_field_that_takes_it_and_an_input_the_schema_refuses_is_refused(fal):
    client, _ = fal
    edit = client.schema(EDIT)
    urls = ["https://storage.example.test/render.png?token=t", "https://storage.example.test/mood.png?token=t"]
    sent = endpoint_input(edit, "Keep @Image1", {"image": urls}, {"count": 2, "aspect_ratio": "21:9"}, {"quality": "medium"})
    assert sent == {"prompt": "Keep @Image1", "image_urls": urls, "num_images": 2, "image_size": "landscape_16_9", "quality": "medium",
                    "sync_mode": False}, "references in their order, the nearest size class, and files asked for by URL"
    assert endpoint_input(edit, "p", {"image": urls[:1]}, {"aspect_ratio": "auto"}, None)["image_size"] == "auto"
    plain = endpoint_input(client.schema(TEXT_TO_IMAGE), "p", {}, {"count": 1, "aspect_ratio": "auto"}, None)
    assert plain == {"prompt": "p", "num_images": 1, "sync_mode": False}, "auto is left to an endpoint whose sizes have no auto"
    clip = endpoint_input(client.schema(VIDEO), "p", {}, {"duration_seconds": 6, "aspect_ratio": "9:16", "resolution": "4K"}, None)
    assert clip == {"prompt": "p", "duration": 6, "aspect_ratio": "9:16", "resolution": "4k"}
    song = endpoint_input(client.schema(MUSIC), "p", {}, {"duration_seconds": 30, "instrumental": True, "lyrics": None}, None)
    assert song == {"prompt": "p", "music_length_ms": 30000, "force_instrumental": True}, "seconds to a field in milliseconds"

    for given, extra, said in (
        ({}, {"quality": "ultra"}, "quality: 'ultra' is not one of"),
        ({}, {"qualty": "high"}, "qualty: openai/gpt-image-2.5/flare/edit has no input of this name"),
        ({}, {"sync_mode": True}, "sync_mode hands the files back inline"),
        ({"count": 11}, None, "num_images: 11 is greater than the maximum of 10"),
        ({"duration_seconds": 6}, None, "takes no length"),
    ):
        with pytest.raises(Unfit, match=said):
            endpoint_input(edit, "p", {"image": urls}, given, extra)
    with pytest.raises(Unfit, match="'image_urls' is a required property"):
        endpoint_input(edit, "p", {}, {}, None)
    with pytest.raises(Unfit, match="resolution is one of 720p, 1080p, 4k; 480p is not"):
        endpoint_input(client.schema(VIDEO), "p", {}, {"resolution": "480p"}, None)
    with pytest.raises(Unfit, match="takes no image references"):
        endpoint_input(client.schema(TEXT_TO_IMAGE), "p", {"image": urls}, {}, None)
    with pytest.raises(Unfit, match=r"^openai/gpt-image-2.5/flare/edit takes at most 16 image references, and 18 were given: leave some out\.$"):
        endpoint_input(edit, "p", {"image": urls * 9}, {}, None)
    with pytest.raises(Unfit, match="<url>") as refused:
        endpoint_input(edit, "p", {}, {}, {"image_urls": urls * 9})
    assert "token=" not in str(refused.value), "a reference's signed link is never repeated to the model"


def test_references_run_on_the_sibling_that_takes_them_and_an_endpoint_that_cannot_run_is_refused_with_its_closest(fal):
    client, scripted = fal
    endpoint, schema, told = fitted(client, TEXT_TO_IMAGE, "image", {"image"})
    assert endpoint.id == EDIT and schema.reference("image").name == "image_urls"
    assert told == f"{TEXT_TO_IMAGE} takes no references, so {EDIT}, its sibling that does, ran with them."
    assert fitted(client, TEXT_TO_IMAGE, "image", set())[0].id == TEXT_TO_IMAGE and fitted(client, EDIT, "image", {"image"})[2] is None

    for wanted, made, said in (
        ("openai/gpt-2.5", "image", f"fal has no endpoint openai/gpt-2.5. Its closest: {TEXT_TO_IMAGE} (GPT Image 2.5 Flare Text to Image, text-to-image); {EDIT}"),
        ("GPT-2.5", "image", "'GPT-2.5' is not a fal endpoint id"),
        (RETIRED, "image", f"{RETIRED} is deprecated on fal and does not run"),
        (TEXT_TO_3D, "image", f"{TEXT_TO_3D} is text-to-3d, not an endpoint that makes images: run it with fal_run"),
        (VIDEO, "video", None),
    ):
        if said is None:
            with pytest.raises(Unfit, match="takes no image references, and fal has no endpoint beside it that does"):
                fitted(client, wanted, made, {"image"})
            continue
        with pytest.raises(Unfit) as refused:
            fitted(client, wanted, made, set())
        assert str(refused.value).startswith(said) or said in str(refused.value), str(refused.value)
    for wanted, said in ((REALTIME, "runs in real time"), (TRAINER, "requires dataset_path, a path on a machine")):
        with pytest.raises(Unfit, match=said):
            runnable(client, wanted)
    assert runnable(client, IMAGE_TO_3D)[1].reference("image").name == "image_url"
    assert scripted.runs == [], "nothing was run to find any of this out"


def test_a_results_files_are_found_wherever_it_puts_them_once_each(fal):
    client, _ = fal
    reference = "https://storage.example.test/render.png?token=t"
    result = {
        "model_mesh": {"url": f"{FILES}/boat.glb", "content_type": "model/gltf-binary"},
        "model_urls": {"glb": {"url": f"{FILES}/boat.glb"}, "fbx": {"url": f"{FILES}/boat.fbx"}},
        "images": [{"url": f"{FILES}/a.png", "width": 1000, "height": 500}],
        "video_url": f"{FILES}/clip.mp4",
        "echo": {"url": reference},
        "task_id": "t-1",
    }
    found = output_files(result, [reference])
    assert [(made.where, made.kind) for made in found] == [
        ("model_mesh", "model"), ("model_urls.fbx", "model"), ("images[0]", "image"), ("video_url", "video")]
    assert found[2].pixels == 500_000 and generation.made_units(result, found)["megapixel"] == 0.5


def test_a_download_is_bounded_and_the_key_never_comes_back_in_a_message(fal):
    client, scripted = fal
    data, content_type = client.download(f"{FILES}/boat.glb", 1024)
    assert data == b"file:boat.glb" and content_type == "model/gltf-binary"
    with pytest.raises(TooLarge, match="boat.glb"):
        client.download(f"{FILES}/boat.glb", 4)
    scripted.refusing.add(EDIT)
    with pytest.raises(RuntimeError) as refused:
        client.run(EDIT, {"prompt": "p"}, lambda: True, 60)
    assert KEY not in str(refused.value) and "Key [key]" in str(refused.value)


def test_a_cinematic_takes_arguments_land_in_happy_wans_fields_with_its_sound_track_a_switch_and_its_counts_held(fal):
    client, _ = fal
    wan = client.schema(HAPPY_WAN)
    assert wan.roles() == {"prompt": "prompt", "references": {"image": "reference_image_urls", "video": "reference_video_urls",
                           "audio": "reference_audio_urls"}, "aspect_ratio": "aspect_ratio", "duration_seconds": "duration",
                           "resolution": "resolution", "audio": "audio"}, "the sound track is the switch, not the voices"
    urls = {kind: [f"https://storage.example.test/{kind}-{n}?token=t" for n in range(2)] for kind in ("image", "video", "audio")}
    given = {"duration_seconds": 45, "aspect_ratio": "auto", "resolution": "720p", "audio": False}
    sent = endpoint_input(wan, "Image 1 speaks in Audio 1.", urls, given, None)
    assert sent == {"prompt": "Image 1 speaks in Audio 1.", "reference_image_urls": urls["image"], "reference_video_urls": urls["video"],
                    "reference_audio_urls": urls["audio"], "duration": 45, "resolution": "720p", "audio": False}, (
        "auto is left to the endpoint's adaptive, and a sound track turned off is sent off")
    with pytest.raises(Unfit, match=rf"^{HAPPY_WAN} takes at most 10 video references, and 11 were given: leave some out\.$"):
        endpoint_input(wan, "p", {"video": urls["video"][:1] * 11}, {}, None)
    with pytest.raises(Unfit, match=rf"^{HAPPY_WAN} makes a length from 2 to 45 seconds; 46 is not\.$"):
        endpoint_input(wan, "p", {}, {"duration_seconds": 46}, None)
    with pytest.raises(Unfit, match=f"^{VIDEO} takes no switch for a sound track of its own"):
        endpoint_input(client.schema(VIDEO), "p", {}, {"audio": True}, None)


def test_references_are_named_in_the_form_each_presets_endpoint_documents_and_by_place_elsewhere():
    assert names_for(HAPPY_WAN) == names_for(STORYBOARD_EDIT) == names_for(STORYBOARD) != REFERENCE_NAMES
    assert [reference_name(names_for(HAPPY_WAN), kind, 1) for kind in ("image", "video", "audio")] == ["Image 1", "Video 1", "Audio 1"]
    assert reference_name(names_for(EDIT), "image", 2) == "@Image2", "an endpoint no preset names keeps the place form"
    assert (IMAGE_PRESETS["storyboard"].endpoint(True), IMAGE_PRESETS["storyboard"].endpoint(False)) == (STORYBOARD_EDIT, STORYBOARD)


def test_a_cinematic_take_bills_its_reference_videos_at_the_outputs_resolution_whichever_resolution_fals_price_quotes():
    cinematic = VIDEO_PRESETS["cinematic"]
    at_720 = Price(0.10, "second")
    assert cinematic.billed_seconds(10, 0, "720p", at_720) == 10
    assert cinematic.billed_seconds(10, 5, "720p", at_720) == 15, "reference video is billed as seconds made"
    assert cinematic.billed_seconds(10, 5, "1080p", at_720) == 30 and cinematic.billed_seconds(10, 5, "480p", at_720) == 7.5
    assert cinematic.billed_seconds(10, 5, "1080p", Price(0.20, "second")) == 15, "fal's price is 1080p's: no weight there"
    assert cinematic.billed_seconds(10, 5, "720p", Price(0.06, "megapixel")) == 15, "a price in another unit is not weighed"
    assert IMAGE_PRESETS["storyboard"].billed_seconds(10, 5, "2K", at_720) == 10, "a preset that bills no reference keeps its seconds"


def test_a_cinematic_take_is_waited_for_longer_than_every_measured_take_took_and_more_for_more_seconds_or_pixels():
    cinematic = VIDEO_PRESETS["cinematic"]
    measured = [(2, "480p", 265), (4, "480p", 221), (18, "480p", 466), (2, "720p", 246)]
    for seconds, resolution, took in measured:
        assert cinematic.wait_seconds(seconds, resolution, 0, 1e9) > took, (seconds, resolution)
    assert cinematic.wait_seconds(45, "480p", 0, 1e9) > cinematic.wait_seconds(18, "480p", 0, 1e9)
    assert cinematic.wait_seconds(45, "720p", 0, 1e9) > cinematic.wait_seconds(45, "480p", 0, 1e9)
    assert cinematic.wait_seconds(2, "480p", 1200, 2700) == 1200 and cinematic.wait_seconds(45, "1080p", 1200, 2700) == 2700, "within bounds"
    assert IMAGE_PRESETS["storyboard"].wait_seconds(45, "2K", 300, 2700) == 300, "a preset with no measured pace waits the floor"


def test_a_cinematic_take_is_expected_to_take_about_what_the_measured_takes_took_and_is_waited_for_longer_than_that():
    cinematic = VIDEO_PRESETS["cinematic"]
    for seconds, resolution, took in [(2, "480p", 265), (4, "480p", 221), (18, "480p", 466), (2, "720p", 246)]:
        expected = cinematic.expected_seconds(seconds, resolution)
        assert expected is not None and took <= expected < 1.5 * took, (seconds, resolution)
        assert expected < cinematic.wait_seconds(seconds, resolution, 0, 1e9), "the expectation is not the timeout"
    assert cinematic.expected_seconds(45, "720p") > cinematic.expected_seconds(45, "480p") > cinematic.expected_seconds(18, "480p")
    assert IMAGE_PRESETS["storyboard"].expected_seconds(45, "2K") is None, "no measured pace, no expectation"


def test_a_reference_past_what_cinematic_documents_is_refused_in_one_sentence_and_one_of_unknown_length_is_left_to_fal():
    cinematic = VIDEO_PRESETS["cinematic"]
    voice, clip = ("@mara-voice", "audio"), ("@pier", "video")
    assert reference_refusal(cinematic, "cinematic", [(*voice, 12.0, 300_000), (*clip, None, None), ("@mara", "image", None, 9_000)]) is None
    refusals = [
        ([(*voice, 1.5, 100)], "@mara-voice's sound runs 1.5 seconds, and the cinematic model takes a sound of 2 to 45 seconds."),
        ([(*clip, 50.0, 100)], "@pier's clip runs 50 seconds, and the cinematic model takes a clip of 2 to 45 seconds."),
        ([(*voice, 30.0, 100), ("@leo-voice", "audio", 20.0, 100)],
         "The sounds given run 50 seconds together, and the cinematic model takes at most 45: leave one out or use shorter ones."),
        ([(*voice, 10.0, 20 * MEGABYTE)], "@mara-voice's sound is 20 MB, and the cinematic model takes a sound of at most 15 MB: use a shorter or smaller one."),
    ]
    for given, said in refusals:
        refused = reference_refusal(cinematic, "cinematic", given)
        assert refused == said and refused.count(". ") == 0, refused


def test_every_model_the_generation_tools_choose_between_has_its_makers_name_so_the_top_models_list_it():
    endpoints = {
        *(plain for plain, _ in (*IMAGE_MODELS.values(), *VIDEO_MODELS.values())), *AUDIO_MODELS.values(),
        *(preset.plain for preset in (*IMAGE_PRESETS.values(), *VIDEO_PRESETS.values())),
    }
    assert endpoints <= set(MODEL_NAMES), f"named nowhere: {endpoints - set(MODEL_NAMES)}"
    for made in ("image", "video", "audio"):
        assert top_models(made), made
    assert top_models("model") == [], "a kind no generation tool makes has no top models"


# What fal's input validation answers, in the shape it answered a reference-to-video call made from words alone
VALIDATION = {
    "loc": ["body"], "msg": "At least one reference image, video, or audio file is required.", "type": "input_value_error",
    "url": "https://docs.fal.ai/errors#input_value_error",
}


def answering(where: str, detail: Any) -> Fal:
    """A client of a fal whose queue answers `detail` where a run can fail: its submission, its status, or its result."""

    def handle(request: httpx.Request) -> httpx.Response:
        base = "https://queue.fal.run/someone/video-maker/requests/1"
        if request.method == "POST":
            if where == "submit":
                return httpx.Response(422, json={"detail": detail})
            return httpx.Response(
                200, json={"request_id": "1", "status_url": f"{base}/status", "response_url": base, "cancel_url": f"{base}/cancel"},
            )
        if request.url.path.endswith("/status"):
            return httpx.Response(200, json={"status": "COMPLETED", **({"error": detail} if where == "status" else {})})
        return httpx.Response(422, json={"detail": detail})

    return Fal(KEY, transport=httpx.MockTransport(handle))


def test_why_fal_refused_a_call_reads_as_its_messages_with_no_repr_no_link_and_no_key_wherever_fal_says_it():
    shapes = [
        ([VALIDATION], "At least one reference image, video, or audio file is required."),
        (VALIDATION, "At least one reference image, video, or audio file is required."),
        (
            [
                {"loc": ["body", "image_urls", 0], "msg": "Input should be a valid URL", "type": "url_parsing",
                 "url": "https://docs.fal.ai/errors#url_parsing"},
                {"loc": ["body", "duration"], "msg": "Input should be '5' or '10'", "type": "literal_error"},
            ],
            "image_urls.0: Input should be a valid URL; duration: Input should be '5' or '10'.",
        ),
        (f"Bad request from Key {KEY}", "Bad request from Key [key]"),
        (f"Could not read https://v3.fal.media/files/abc/mara.png?token={KEY}", "Could not read mara.png"),
    ]
    for where in ("submit", "status", "result"):
        for detail, said in shapes:
            with pytest.raises(RuntimeError) as failed:
                answering(where, detail).run("someone/video-maker", {"prompt": "p"}, lambda: True, 60)
            told = str(failed.value)
            assert told.endswith(f": {said}"), (where, told)
            assert KEY not in told and "http" not in told and "{" not in told and "loc" not in told, (where, told)


# The double reference to a production's art style, through the agent's generate_image


def made_images(studio: Any, project_id: str, *calls: dict[str, Any]) -> dict[str, str]:
    """Run each call in a turn of its own step, in order, and give back the last line of each one's result by its id."""
    studio.model.script(*(reply(call) for call in calls), reply(say("Done.")))
    message(studio.client, project_id, "Pictures, please")
    results: dict[str, Any] = {}
    for request in studio.model.requests[-len(calls):]:
        results.update(tool_results(request))
    return {call["id"]: results[call["id"]]["content"].splitlines()[-1] for call in calls}


def reminds(line: str) -> bool:
    """Whether a result's last line is the reminder to attach the style picture and say its look."""
    return f"style picture is {STYLE_TAG}" in line and "attach it and say the look in the prompt" in line


def test_an_image_made_without_the_projects_style_picture_ends_with_a_reminder_to_attach_it_on_both_paths(studio, fal_catalog):
    film = new_project(studio.client)["id"]
    picture_entry(studio, film, STYLE_TAG, "Hand-drawn watercolor, soft ink lines")
    picture_entry(studio, film, "@mara", "Mara")
    preset = use("generate_image", prompt="@mara at the pier", references=["@mara"])
    endpoint = use("generate_image", prompt="@mara at the pier", references=["@mara"], model=EDIT)
    plain = use("generate_image", prompt="A pier at dusk")
    lines = made_images(studio, film, preset, endpoint, plain)
    assert all(reminds(line) for line in lines.values()), lines
    assert len(fal_catalog.runs) == 3, "the reminder refused nothing"


def test_no_reminder_follows_an_image_with_the_style_picture_attached_one_saving_it_or_one_in_a_project_without_it(studio, fal_catalog):
    film = new_project(studio.client)["id"]
    picture_entry(studio, film, STYLE_TAG, "Stop-motion, felt and clay")
    picture_entry(studio, film, "@mara", "Mara")
    attached = use("generate_image", prompt="@mara in @style", references=["@mara", "@Style"])
    attached_on_endpoint = use("generate_image", prompt="@mara in @style", references=["@mara", STYLE_TAG], model=EDIT)
    saving = use("generate_image", prompt="The pier in stop-motion, felt and clay", save_to={"tag": STYLE_TAG})
    lines = made_images(studio, film, attached, attached_on_endpoint, saving)

    elsewhere = new_project(studio.client)["id"]
    picture_entry(studio, elsewhere, "@mara", "Mara")
    unstyled = use("generate_image", prompt="@mara at the pier", references=["@mara"])
    unstyled_on_endpoint = use("generate_image", prompt="@mara at the pier", references=["@mara"], model=EDIT)
    lines.update(made_images(studio, elsewhere, unstyled, unstyled_on_endpoint))
    assert not any(reminds(line) for line in lines.values()), lines
    assert len(fal_catalog.runs) == 5


def test_the_reminder_changes_nothing_of_what_is_generated_sent_or_charged(studio, fal_catalog):
    sent, charged = [], []
    for styled in (True, False):
        project = new_project(studio.client)["id"]
        if styled:
            picture_entry(studio, project, STYLE_TAG, "Painterly, thick oil strokes")
        picture_entry(studio, project, "@mara", "Mara")
        calls = (use("generate_image", prompt="@mara at the pier", references=["@mara"], aspect_ratio="16:9"),
                 use("generate_image", prompt="@mara at the pier", references=["@mara"], model=EDIT, count=2))
        lines = made_images(studio, project, *calls)
        assert [reminds(line) for line in lines.values()] == [styled, styled]
        runs = fal_catalog.runs[-2:]
        sent.append([(endpoint, {key: value for key, value in body.items() if key != "image_urls"}, len(body["image_urls"]))
                     for endpoint, body in runs])
        charged.append([(end["summary"], end["credits"]) for end in ended(studio.client, project)])
    assert sent[0] == sent[1], "the same endpoints, arguments, and number of references"
    assert charged[0] == charged[1], "the same charge"


def test_a_style_kept_from_a_picked_option_brings_the_reminder_to_an_image_made_without_it(studio, fal_catalog):
    film = new_project(studio.client)["id"]
    picture_entry(studio, film, "@style-c", "Option C, stop-motion")
    picture_entry(studio, film, "@mara", "Mara")
    before = use("generate_image", prompt="@mara at the pier", references=["@mara"])
    assert not any(reminds(line) for line in made_images(studio, film, before).values()), "no @style entry yet"
    keep = use("library_upsert", section="Archive", name="Style", tag=STYLE_TAG, description="Stop-motion, felt and clay",
               media_from="@style-c")
    after = use("generate_image", prompt="@mara at the pier", references=["@mara"])
    studio.model.script(reply(keep), reply(after), reply(say("Done.")))
    message(studio.client, film, "Keep option C as the style, then Mara")
    assert reminds(tool_results(studio.model.requests[-1])[after["id"]]["content"].splitlines()[-1])


def test_a_named_music_model_is_counted_as_fal_prices_it_whether_or_not_fal_says_what_it_billed():
    live = {
        AUDIO_MODELS["loop"]: Price(0.0376, "audio"), AUDIO_MODELS["song"]: Price(0.005, "unit"), SONG_INSTRUMENTAL: Price(0.005, "unit"),
    }
    loop_at, loop_given = audio_arguments("loop", "Solo drum break, 86 BPM", None, None, None, 24)
    sung_at, sung = audio_arguments("song", "Slow soul, A minor", "[verse]\nHold on", "female", None, None)
    band_at, band = audio_arguments("song", "Slow soul, no singing", None, None, None, None)
    assert loop_at == "fal-ai/stable-audio-3/medium/text-to-audio" and loop_given["duration"] == 24 and loop_given["output_format"] == "wav"
    assert sung_at == "mureka/v9.5/generate/song" and sung["gender"] == "female" and sung["lyrics"].startswith("[verse]")
    assert band_at == "mureka/v9.5/generate/instrumental" and "lyrics" not in band
    for endpoint, kind, dollars in ((loop_at, "loop", 0.0376), (sung_at, "song", 0.15), (band_at, "song", 0.15)):
        units = audio_units(kind, "x", 171590)
        assert counted_cost(live[endpoint], units) == pytest.approx(dollars), "Mureka answers its length in milliseconds, which is not what it bills"
