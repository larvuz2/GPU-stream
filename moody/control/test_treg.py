# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""The treg client over a scripted treg (`scripted_treg.py`): its catalog, its calls, a task's wait, and the files it fetches."""

from __future__ import annotations

import json

import httpx
import pytest

import treg as treg_module
from scripted_treg import (
    AVATAR, CLONE, FILES, PICTURE, PICTURE_BYTES, PROFILE, READER, SPEAK, SPEECH_BYTES, STATUS, VOICE, VOICE_BYTES, ScriptedTreg,
)
from treg import NotFetched, TooLarge, Treg, TregRefused, Upload, forwardable, urls_in

TOKEN = "treg-token-of-the-tests"
META = {"customer": "user-1", "workspace": "project-1", "feature": "moody"}


@pytest.fixture
def scripted(monkeypatch: pytest.MonkeyPatch) -> ScriptedTreg:
    """A scripted treg whose tasks are asked after with no wait between asks."""
    monkeypatch.setattr(treg_module, "POLL_LEAST_SECONDS", 0.0)
    monkeypatch.setattr(treg_module, "POLL_MOST_SECONDS", 0.0)
    return ScriptedTreg()


@pytest.fixture
def client(scripted: ScriptedTreg) -> Treg:
    return Treg(TOKEN, transport=scripted.transport, resolve=scripted.resolve)


def always() -> bool:
    return True


def test_a_search_lists_each_tool_with_its_price_and_inputs_and_carries_no_token(client, scripted):
    found = client.search("tiktok profile", 3)
    assert found["tools"][0]["id"] == PROFILE and found["total"] >= 1
    profile = found["tools"][0]
    assert profile["price"] == {"usd": 0.002, "type": "per_call", "unit": "call"}
    assert profile["inputs"] == {"handle": {"in": "query", "type": "string", "required": True}}, "a search lists inputs without their notes"
    assert all("x-treg-token" not in request.headers for request in scripted.requests), "the catalog is public"
    assert client.search("x", 500) and scripted.requests[-1].url.params["limit"] == str(treg_module.SEARCH_MOST)


def test_reading_a_tool_gives_its_inputs_in_detail_an_example_and_a_routed_tools_providers(client, scripted):
    profile = client.tool(PROFILE)
    assert profile["inputs"]["handle"]["note"] == "The handle, without the @." and profile["inputs"]["handle"]["example"]
    assert "followerCount" in profile["example_answer"]
    assert client.tool(READER)["providers"] == ["firecrawl.scrape", "jina.reader"]
    client.tool(PROFILE)
    assert sum(request.url.path.endswith(PROFILE) for request in scripted.requests) == 1, "an entry is read once"
    with pytest.raises(TregRefused) as missing:
        client.tool("no.such.tool")
    assert missing.value.status == 404 and "treg_tools.search" in missing.value.message


def test_a_call_sends_its_input_where_the_tool_takes_it_with_its_ceiling_and_ledger_tags_and_reads_its_cost(client, scripted):
    called = client.call(PROFILE, {"handle": "mara"}, 0.2, META, always, 60)
    tool, request = scripted.calls[-1]
    assert (tool, request.method, dict(request.url.params)) == (PROFILE, "GET", {"handle": "mara"}) and not request.content
    assert request.headers["x-treg-token"] == TOKEN and request.headers["x-treg-route-max-cost"] == "0.2000"
    assert request.headers["x-treg-meta"] == "customer=user-1, workspace=project-1, feature=moody"
    assert len(request.headers["idempotency-key"]) == 32
    assert (called.cost_usd, called.call_id, called.served_by, called.reserved, called.pending) == (0.002, "call-1", PROFILE, False, False)
    assert called.body["stats"]["followerCount"] == 12400

    voiced = client.call(VOICE, {"voice_id": "v1", "text": "Hello"}, 0.2, META, always, 60)
    _, request = scripted.calls[-1]
    assert (request.method, dict(request.url.params), json.loads(request.content)) == ("POST", {"voice_id": "v1"}, {"text": "Hello"})
    assert (voiced.body, voiced.data, voiced.content_type, voiced.cost_usd) == (None, VOICE_BYTES, "audio/mpeg", 0.03)


def test_a_task_is_asked_after_until_it_settles_and_its_result_is_read_where_its_descriptor_says(client, scripted):
    scripted.polls_before_done = 2
    called = client.call(PICTURE, {"input": {"prompt": "a lighthouse"}}, 0.2, META, always, 60)
    submitted = scripted.calls[0][1]
    assert json.loads(submitted.content) == {"input": {"prompt": "a lighthouse"}}
    polls = [request for tool, request in scripted.calls if tool == STATUS]
    assert len(polls) == 3 and all(dict(poll.url.params) == {"id": "prediction-1"} for poll in polls)
    assert all("x-treg-route-max-cost" not in poll.headers and poll.headers["x-treg-token"] == TOKEN for poll in polls)
    assert called.reserved and not called.pending and called.cost_usd == 0.003, "the submission's figure is its reserve"
    assert called.result == [f"{FILES}/one.webp", f"{FILES}/two.webp"]
    assert called.task == {"tool": STATUS, "input": {"id": "prediction-1"}, "task_id": "prediction-1"}


def test_a_task_still_running_or_whose_status_will_not_answer_comes_back_pending_never_failed(client, scripted):
    scripted.polls_before_done = 10**6
    stopped = iter([True, True, False])
    called = client.call(PICTURE, {"input": {"prompt": "p"}}, 0.2, META, lambda: next(stopped), 60)
    assert called.pending and called.result is None and called.task["input"] == {"id": "prediction-1"}, "a stopped turn stops waiting"

    waited = client.call(PICTURE, {"input": {"prompt": "p"}}, 0.2, META, always, 0)
    assert waited.pending, "the wait has a bound"

    scripted.polls_before_done, scripted.failing_polls = 0, treg_module.POLL_FAILURES_MOST
    assert client.call(PICTURE, {"input": {"prompt": "p"}}, 0.2, META, always, 60).pending, "the task may still finish and be charged"
    scripted.failing_polls = treg_module.POLL_FAILURES_MOST - 1
    assert client.call(PICTURE, {"input": {"prompt": "p"}}, 0.2, META, always, 60).result, "fewer failures are asked past"


def test_a_failed_task_is_refused_with_its_reserve_refunded(client, scripted):
    scripted.task_state = "failed"
    with pytest.raises(TregRefused) as failed:
        client.call(PICTURE, {"input": {"prompt": "p"}}, 0.2, META, always, 60)
    assert failed.value.status == 502 and "ended as failed" in failed.value.message and "NSFW" in failed.value.message
    assert "refunded" in failed.value.message


@pytest.mark.parametrize("code", sorted(treg_module.ACCOUNT_REFUSALS))
def test_a_refusal_about_the_deployments_own_account_never_reaches_the_model_as_written(client, scripted, code):
    scripted.refusing[PROFILE] = (402, {"error": code, "message": "Balance $0.01 on team acme; top up at treg.to/billing", "balance_micro": 10000}, True)
    with pytest.raises(TregRefused) as refused:
        client.call(PROFILE, {"handle": "mara"}, 0.2, META, always, 60)
    assert "cannot pay" in refused.value.message and "Nothing was charged" in refused.value.message
    assert "acme" not in refused.value.message and "0.01" not in refused.value.message and "top up" not in refused.value.message


def test_a_ceiling_refusal_says_what_the_call_needs_and_the_providers_refusal_is_relayed(client, scripted):
    scripted.refusing[PROFILE] = (402, {"error": "route_max_cost", "estimated_cost_micro": 450000}, True)
    with pytest.raises(TregRefused) as ceiling:
        client.call(PROFILE, {"handle": "mara"}, 0.2, META, always, 60)
    assert ceiling.value.status == 402 and "max_usd" in ceiling.value.message and "$0.45" in ceiling.value.message
    scripted.refusing[PROFILE] = (400, {"message": "handle must not start with @"}, False)
    with pytest.raises(TregRefused) as provider:
        client.call(PROFILE, {"handle": "@mara"}, 0.2, META, always, 60)
    assert provider.value.message.startswith("the provider refused the call (400)") and "handle must not start with @" in provider.value.message


def test_a_result_given_as_a_plain_http_address_is_kept_over_https_where_its_host_answers_so_else_as_given(client, scripted):
    answer = {"data": {"image_urls": ["http://storage.example/out/a.jpeg?Expires=1&Signature=x"]}, "id": "abc"}
    assert list(urls_in(answer)) == ["http://storage.example/out/a.jpeg?Expires=1&Signature=x"]
    assert client.download("http://storage.example/out/a.jpeg?Expires=1", 1000, []) == (PICTURE_BYTES, "image/webp")
    assert str(scripted.requests[-1].url).startswith("https://storage.example/"), "asked over HTTPS first"
    scripted.files["https://plain.example/b.jpeg"] = httpx.Response(503)
    assert client.download("http://plain.example/b.jpeg", 1000, []) == (PICTURE_BYTES, "image/webp")
    assert [str(request.url) for request in scripted.requests[-2:]] == ["https://plain.example/b.jpeg", "http://plain.example/b.jpeg"]
    with pytest.raises(NotFetched):
        client.download("http://internal.example/c.jpeg", 1000, [])


def test_files_are_fetched_only_from_public_hosts_and_never_from_what_the_call_sent(client, scripted):
    assert client.download(f"{FILES}/one.webp", 1000, []) == (PICTURE_BYTES, "image/webp")
    for url in ("ftp://replicate.delivery/out/one.webp", "https://metadata.example/latest", "https://internal.example/a.png",
                "https://loopback.example/a.png", "https://[::1]/a.png"):
        with pytest.raises(NotFetched):
            client.download(url, 1000, [])
    with pytest.raises(NotFetched):
        client.download(AVATAR, 1000, [AVATAR])
    scripted.files[f"{FILES}/moved.webp"] = httpx.Response(302, headers={"location": "https://metadata.example/latest"})
    with pytest.raises(NotFetched):
        client.download(f"{FILES}/moved.webp", 1000, [])
    assert not any(request.url.host in ("metadata.example", "internal.example", "loopback.example") for request in scripted.requests), (
        "a host that is not public is never asked, a redirect's included")
    with pytest.raises(TooLarge):
        client.download(f"{FILES}/one.webp", 4, [])
    scripted.files[f"{FILES}/gone.webp"] = httpx.Response(404)
    with pytest.raises(NotFetched):
        client.download(f"{FILES}/gone.webp", 1000, [])


def parts(request: httpx.Request) -> list[tuple[str, str | None, bytes]]:
    """A multipart request's parts as treg receives them: each one's field name, file name, and bytes."""
    boundary = request.headers["content-type"].split("boundary=", 1)[1].encode()
    found = []
    for chunk in request.content.split(b"--" + boundary)[1:-1]:
        head, _, body = chunk.strip(b"\r\n").partition(b"\r\n\r\n")
        disposition = next(line for line in head.split(b"\r\n") if line.lower().startswith(b"content-disposition"))
        name = disposition.split(b'name="', 1)[1].split(b'"', 1)[0].decode()
        filename = disposition.split(b'filename="', 1)[1].split(b'"', 1)[0].decode() if b"filename=" in disposition else None
        found.append((name, filename, body))
    return found


def test_files_make_a_multipart_call_each_field_a_part_and_a_list_repeated_once_per_item_as_the_clis_upload_does(client, scripted):
    recordings = [Upload("voices", f"ref_0{n}.wav", f"RIFF recording {n}".encode(), "audio/wav") for n in (1, 2, 3)]
    given = {"type": "tts", "title": "Bob", "train_mode": "fast", "texts": ["one", "two", "three"], "enhance": False}
    called = client.call(CLONE, given, 0.2, META, always, 60, uploads=recordings)
    assert called.body == {"_id": "voice-bob", "state": "trained"}
    _, request = scripted.calls[-1]
    assert request.headers["content-type"].startswith("multipart/form-data") and request.headers["x-treg-token"] == TOKEN
    sent = parts(request)
    assert [(name, value.decode()) for name, filename, value in sent if filename is None] == [
        ("type", "tts"), ("title", "Bob"), ("train_mode", "fast"), ("texts", "one"), ("texts", "two"), ("texts", "three"), ("enhance", "false")]
    assert [(name, filename, value) for name, filename, value in sent if filename] == [
        ("voices", f"ref_0{n}.wav", f"RIFF recording {n}".encode()) for n in (1, 2, 3)]

    with pytest.raises(TregRefused) as refused:
        client.call(CLONE, {"type": "tts", "title": "Bob", "voices": ["@bob-ref-01"]}, 0.2, META, always, 60)
    assert refused.value.status == 422 and "voices" in refused.value.message, "a tag in place of a file is what Fish Audio refused"


def test_extra_headers_ride_with_the_call_and_none_of_them_sets_a_credential_or_one_of_tregs_own(client, scripted):
    kept, dropped = forwardable({"model": "s2.1-pro", "X-Treg-Token": "stolen", "x-treg-route-max-cost": "99",
                                 "Authorization": "Bearer x", "cookie": "a=b", "Idempotency-Key": "k", "Bad: Name": "v"})
    assert kept == {"model": "s2.1-pro"}
    assert dropped == ["X-Treg-Token", "x-treg-route-max-cost", "Authorization", "cookie", "Idempotency-Key", "Bad: Name"]
    spoken = client.call(SPEAK, {"text": "Hey! This is Bob!", "reference_id": "voice-bob"}, 0.2, META, always, 60, extra_headers=kept)
    _, request = scripted.calls[-1]
    assert request.headers["model"] == "s2.1-pro" and request.headers["x-treg-token"] == TOKEN
    assert request.headers["x-treg-route-max-cost"] == "0.2000", "the ceiling is Moody's, whatever the headers asked"
    assert (spoken.data, spoken.content_type, spoken.cost_usd) == (SPEECH_BYTES, "audio/wav", 0.015)
    with pytest.raises(TregRefused) as refused:
        client.call(SPEAK, {"text": "Hey!", "reference_id": "voice-bob"}, 0.2, META, always, 60)
    assert refused.value.status == 400 and "model header" in refused.value.message


def test_uploads_over_what_one_call_sends_are_refused_before_anything_is_sent(client, scripted, monkeypatch):
    monkeypatch.setattr(treg_module, "UPLOAD_MOST_BYTES", 10)
    before = len(scripted.calls)
    with pytest.raises(TooLarge) as large:
        client.call(CLONE, {"type": "tts", "title": "Bob"}, 0.2, META, always, 60, uploads=[Upload("voices", "a.wav", b"x" * 11, "audio/wav")])
    assert "one call may upload" in str(large.value) and len(scripted.calls) == before
