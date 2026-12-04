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
never comes back in a message. The
tools that use this are tested through the agent in `test_api.py`.
"""

from __future__ import annotations

import pytest

import generation
from generation import (
    CatalogUnreachable,
    Fal,
    TooLarge,
    Unfit,
    call_cost,
    endpoint_input,
    fal_url,
    fitted,
    is_endpoint,
    output_files,
    runnable,
)
from scripted_fal import (
    EDIT, FILES, IMAGE_TO_3D, MESH, MUSIC, REALTIME, RETIRED, SUNBURST, TEXT_TO_3D, TEXT_TO_IMAGE, TRAINER, VIDEO, ScriptedFal,
)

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
    with pytest.raises(Unfit, match="<url>"):
        endpoint_input(edit, "p", {"image": urls * 9}, {}, None)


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
