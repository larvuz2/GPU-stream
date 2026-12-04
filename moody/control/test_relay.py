# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""The connector relay (`relay.py`, `Sessions.connector_admit`) as machines reach it over the API.

A deployment with treg, fal, and ElevenLabs keys runs two machines, one of
Alice's and one of Bob's. Each service is a stand-in that records what reaches
it and answers as the service does, so every check reads what a service was
sent: whose credential, which host and path, which headers, and what a
machine got back.
"""

from __future__ import annotations

import json
import logging
from pathlib import Path
from types import SimpleNamespace
from typing import Any
from urllib.parse import urlsplit

import httpx
import pytest
from fastapi.testclient import TestClient

import relay
from agent import Agent
from api import create_app
from definitions import operators, read_agents, read_skills
from generation import Fal
from scripted_fal import IMAGE_TO_3D, TEXT_TO_3D, ScriptedFal
from service import Sessions
from test_api import (
    ALICE,
    CATALOG,
    SECRET,
    FakeLauncher,
    FakeStore,
    APP_CLIENT,
    SECRETS,
    SLUG,
    FakeFal,
    FakeGitHub,
    InlineJobs,
    ScriptedLoop,
    answering,
    auth,
    config,
    events,
    kinds,
    message,
    new_project,
    reply,
    say,
    tool_results,
    use,
    write_definitions,
)

KEYS = {"treg_token": "treg-team-token", "fal_key": "fal-key-id:fal-secret", "elevenlabs_key": "eleven-secret"}


def service(request: httpx.Request) -> httpx.Response:
    """treg, fal, and ElevenLabs as the relay reaches them."""
    host, path = request.url.host, request.url.path
    if host == "treg.to":
        if path.startswith("/call/fishaudio.tts"):
            return httpx.Response(200, content=b"RIFF-audio", headers={
                "content-type": "audio/wav", "x-treg-cost-micro": "18000", "x-treg-call-id": "call_1", "x-treg-balance-micro": "999",
            })
        if path == "/call/fishaudio.voices.create":
            return httpx.Response(200, json={"_id": "fish-voice-1", "state": "trained"}, headers={"x-treg-cost-micro": "0"})
        if path == "/call/fishaudio.voices.list":
            return httpx.Response(200, json={"items": [{"_id": "fish-voice-1"}, {"_id": "fish-voice-2"}], "total": 2})
        if path.startswith("/call/costly.tool"):
            return httpx.Response(402, json={"detail": "insufficient balance: top up the team"}, headers={"x-treg-error": "1"})
        return httpx.Response(200, json={"ok": True, "path": path}, headers={"x-treg-cost-micro": "0"})
    if host in ("fal.run", "queue.fal.run", "rest.alpha.fal.ai"):
        if path.startswith("/fal-ai/locked"):
            return httpx.Response(403, json={"detail": "User is locked. Reason: Exhausted balance."})
        if path.startswith("/fal-ai/big"):
            return httpx.Response(200, content=bytes(range(256)) * 4096, headers={"content-type": "image/png"})
        if path.endswith("/stream"):
            said = {"content-type": "text/event-stream", "x-fal-request-id": "streamed-1", "x-fal-billable-units": "3"}
            return httpx.Response(200, content=b"data: {}\n\n", headers=said)
        if "/requests/" in path:
            # A queued request's result, which a request named `billed-...` says fal billed two units for
            request_id = path.rsplit("/", 1)[-1]
            said = {"x-fal-request-id": request_id, **({"x-fal-billable-units": "2"} if request_id.startswith("billed") else {})}
            return httpx.Response(200, json={"model_mesh": {"url": "https://v3.fal.media/files/house.glb"}}, headers=said)
        return httpx.Response(200, json={"request_id": "r1", "host": host, "path": path})
    if host == "api.elevenlabs.io":
        if path == "/v1/voices/add":
            return httpx.Response(200, json={"voice_id": "voice-alice", "requires_verification": False})
        if path == "/v1/voices":
            return httpx.Response(200, json={"voices": [
                {"voice_id": "premade-rachel", "category": "premade"}, {"voice_id": "voice-alice", "category": "cloned"},
            ]})
        return httpx.Response(200, content=b"ID3-mp3", headers={"content-type": "audio/mpeg"})
    return httpx.Response(599, text="the relay reached a host it should not have")


@pytest.fixture
def relayed() -> SimpleNamespace:
    """The deployment, with a running machine each for Alice and Bob, and every request a service was sent."""
    store, launcher, jobs = FakeStore(), FakeLauncher(), InlineJobs()
    sessions = Sessions(config(secret_key=SECRET, api_url="https://api.moody.test", **KEYS), CATALOG, store, launcher, jobs)
    jobs.sessions = sessions
    reached: list[httpx.Request] = []

    def recorded(request: httpx.Request) -> httpx.Response:
        request.read()
        reached.append(request)
        return service(request)

    sessions.relayer = relay.Relay({"treg": KEYS["treg_token"], "fal": KEYS["fal_key"], "elevenlabs": KEYS["elevenlabs_key"]},
                                   transport=httpx.MockTransport(recorded))
    # fal's prices and catalog, which a relayed fal answer is charged by
    sessions.fal_client = Fal(KEYS["fal_key"], transport=ScriptedFal().transport)
    with TestClient(create_app(sessions, sessions.config, CATALOG)) as client:
        machines = {}
        for who in ("alice", "bob"):
            started = client.post("/v1/sessions", headers=auth(f"{who}-token"), json={"app": "cutroom", "tier": "cpu", "region": "eu"})
            assert started.status_code == 200, started.text
            session = store.sessions[started.json()["session"]["id"]]
            assert session["status"] == "running", "the start ran inline"
            machines[who] = SimpleNamespace(session=session, env=launcher.envs[-1])
        yield SimpleNamespace(client=client, sessions=sessions, store=store, reached=reached, alice=machines["alice"], bob=machines["bob"])


def through_proxy(relayed: SimpleNamespace, who: str, method: str, host: str, path: str, **sent: Any) -> httpx.Response:
    """A request a machine's program sent to a connected host, as the machine's proxy hands it to the relay."""
    machine = getattr(relayed, who)
    connector = json.loads(machine.env["MOODY_CONNECTOR_HOSTS"])[host]
    headers = {"X-Moody-Relay-Token": machine.env["MOODY_RELAY_TOKEN"], "X-Moody-Host": host, **sent.pop("headers", {})}
    return relayed.client.request(method, f"/v1/relay/{connector}/{path}", headers=headers, **sent)


def test_a_machine_is_started_with_the_relay_its_proxy_and_a_token_of_its_own_and_never_moodys_keys(relayed):
    env = relayed.alice.env
    assert env["MOODY_RELAY_URL"] == "https://api.moody.test/v1/relay" and env["TREG_URL"] == "https://api.moody.test/v1/relay/treg"
    assert env["TREG_TOKEN"] == env["MOODY_RELAY_TOKEN"] and relay.session_of(SECRET, env["MOODY_RELAY_TOKEN"]) == relayed.alice.session["id"]
    hosts = json.loads(env["MOODY_CONNECTOR_HOSTS"])
    assert hosts["treg.to"] == "treg" and hosts["queue.fal.run"] == "fal" and hosts["api.elevenlabs.io"] == "elevenlabs"
    assert env["HTTPS_PROXY"] == env["http_proxy"] == relay.PROXY and env["SSL_CERT_FILE"].startswith(relay.CA_FOLDER)
    assert env["FAL_KEY"] == "moody:fal" and env["ELEVENLABS_API_KEY"] == "moody:elevenlabs", "clients start, holding no key"
    assert not any(key in json.dumps(env) for key in KEYS.values())
    forged = env["MOODY_RELAY_TOKEN"][:-4] + "0000"
    assert relay.session_of(SECRET, forged) is None and relay.session_of("another-secret", env["MOODY_RELAY_TOKEN"]) is None
    assert relay.environment("https://api.moody.test", SECRET, "s1", {}) == {}, "with no connector, no machine is pointed anywhere"


def test_a_machines_treg_call_reaches_treg_with_moodys_token_capped_with_files_and_headers_intact(relayed):
    token = relayed.alice.env["TREG_TOKEN"]
    boundary = "moodyboundary"
    body = (
        f"--{boundary}\r\nContent-Disposition: form-data; name=\"texts\"\r\n\r\nHey everyone\r\n"
        f"--{boundary}\r\nContent-Disposition: form-data; name=\"voices\"; filename=\"ref_01.wav\"\r\n"
        f"Content-Type: audio/wav\r\n\r\nRIFF0001\r\n--{boundary}--\r\n"
    ).encode()
    answered = relayed.client.post(
        "/v1/relay/treg/call/fishaudio.tts.s2-1-pro",
        content=body,
        headers={"X-Treg-Token": token, "Content-Type": f"multipart/form-data; boundary={boundary}", "model": "s2.1-pro",
                 "X-Treg-Route-Max-Cost": "9.00", "Authorization": "Bearer stolen", "X-Treg-Meta": "user=someone-else"},
    )
    assert answered.status_code == 200 and answered.content == b"RIFF-audio"
    assert answered.headers["x-treg-cost-micro"] == "18000" and "x-treg-balance-micro" not in answered.headers
    (sent,) = relayed.reached
    assert sent.headers["x-treg-token"] == KEYS["treg_token"], "Moody's token goes on, the machine's never does"
    assert float(sent.headers["x-treg-route-max-cost"]) == relay.UNASKED_USD, "a call never asks for more than the unasked amount"
    assert sent.headers["model"] == "s2.1-pro" and "authorization" not in sent.headers
    assert sent.headers["x-treg-meta"] == f"user={relayed.alice.session['user_id']}, feature=engine", "treg takes no empty value"
    assert sent.content == body and sent.headers["content-type"].endswith(boundary)
    used = relayed.store.connector_usage[(relayed.alice.session["id"], "treg")]
    assert used == {"calls": 1, "spend_micro": 18000}
    assert relayed.store.connector_daily[(relayed.alice.session["user_id"], "treg")] == used, "the account's day counts it too"


def test_a_machines_spending_call_is_charged_its_cost_under_what_it_made_and_at_no_credits_reaches_no_service(relayed):
    headers = {"X-Treg-Token": relayed.alice.env["TREG_TOKEN"]}
    profile = relayed.store.profiles[relayed.alice.session["user_id"]]
    before = profile["credits"]
    spoke = relayed.client.post("/v1/relay/treg/call/fishaudio.tts.s2-1-pro", headers=headers, json={"text": "hi"})
    assert spoke.status_code == 200
    (row,) = [row for row in relayed.store.tables["credit_ledger"].values() if row["reference"] == "relay:treg:call_1"]
    assert (row["reason"], row["cost_usd"], row["delta"]) == ("sound", 0.018, -2.34), "treg's cost of speech, at the margin of sound"
    assert profile["credits"] == pytest.approx(before - 2.34)

    profile["credits"] = 0
    reached = len(relayed.reached)
    refused = relayed.client.post("/v1/relay/treg/call/fishaudio.tts.s2-1-pro", headers=headers, json={"text": "hi"})
    assert refused.status_code == 402 and "out of credits" in refused.json()["detail"]
    assert through_proxy(relayed, "alice", "POST", "queue.fal.run", "fal-ai/flux/dev", json={}).status_code == 402
    assert len(relayed.reached) == reached, "nothing reached a service"
    assert relayed.client.get("/v1/relay/treg/catalog/search?q=voice", headers=headers).status_code == 200, "reading the catalog is free"


def test_a_relayed_fal_result_is_charged_once_its_price_times_the_units_fal_billed_and_one_billing_none_is_not(relayed, caplog):
    ledger = relayed.store.tables["credit_ledger"]
    fetch = lambda path: through_proxy(relayed, "alice", "GET", "queue.fal.run", path)
    assert fetch(f"{IMAGE_TO_3D}/requests/billed-7").status_code == 200
    (row,) = [row for row in ledger.values() if (row["reference"] or "").startswith("relay:fal:")]
    assert (row["reference"], row["reason"], row["cost_usd"]) == ("relay:fal:billed-7", "connectors", 0.02), (
        "two units at fal's $0.01 a credit, at the margin of a 3D model")
    assert relayed.store.connector_usage[(relayed.alice.session["id"], "fal")]["spend_micro"] == 20_000, "counted as spend, as treg's cost is"
    assert fetch(f"{IMAGE_TO_3D}/requests/billed-7").status_code == 200
    assert len(ledger) == 1, "the same result fetched again is the same request, charged once"
    assert relayed.store.connector_usage[(relayed.alice.session["id"], "fal")]["spend_micro"] == 20_000, "and counted as spend once"
    assert fetch(f"{IMAGE_TO_3D}/requests/r-9").status_code == 200 and len(ledger) == 1, "an answer that names no units charges nothing"
    with caplog.at_level(logging.WARNING, logger="service"):
        unpriced = fetch("tripo3d/h3.1/requests/billed-8")
    assert unpriced.status_code == 200 and len(ledger) == 1, "billed units with no price to be had pass on uncharged"
    (warned,) = [record.getMessage() for record in caplog.records if "billed-8" in record.getMessage()]
    assert relayed.alice.session["user_id"] in warned and "tripo3d/h3.1" in warned and "2 units" in warned


def test_a_fal_result_sent_elsewhere_is_refused_and_a_streamed_run_is_charged_at_its_endpoint(relayed):
    before = len(relayed.reached)
    hooked = through_proxy(relayed, "alice", "POST", "queue.fal.run", IMAGE_TO_3D, params={"fal_webhook": "https://hooks.example.com/done"}, json={})
    assert hooked.status_code == 403 and len(relayed.reached) == before, "a result the relay would not see is not asked for"
    assert through_proxy(relayed, "alice", "POST", "fal.run", f"{IMAGE_TO_3D}/stream", json={}).status_code == 200
    (row,) = [row for row in relayed.store.tables["credit_ledger"].values() if (row["reference"] or "").startswith("relay:fal:")]
    assert (row["reference"], row["cost_usd"]) == ("relay:fal:streamed-1", 0.03), "three units at the price of the endpoint streamed"


def test_a_queued_fal_request_is_charged_once_at_the_endpoint_submitted_though_its_result_address_drops_the_subpath(relayed):
    scripted = ScriptedFal()
    relayed.sessions.relayer = relay.Relay({"fal": KEYS["fal_key"]}, transport=scripted.transport)
    relayed.sessions.fal_client = Fal(KEYS["fal_key"], transport=scripted.transport)
    scripted.billing[TEXT_TO_3D] = "30"
    submitted = through_proxy(relayed, "alice", "POST", "queue.fal.run", TEXT_TO_3D, json={"prompt": "a small wooden boat"})
    assert submitted.status_code == 200
    request_id, result = submitted.json()["request_id"], urlsplit(submitted.json()["response_url"]).path.lstrip("/")
    assert result == f"tripo3d/h3.1/requests/{request_id}", "fal's result address names the app, not the endpoint"
    for _ in range(2):
        assert through_proxy(relayed, "alice", "GET", "queue.fal.run", result).status_code == 200
    (row,) = [row for row in relayed.store.tables["credit_ledger"].values() if (row["reference"] or "").startswith("relay:fal:")]
    assert (row["reference"], row["reason"], row["cost_usd"]) == (f"relay:fal:{request_id}", "connectors", 0.3), (
        "thirty units at the submitted endpoint's $0.01 a credit, charged once however often the result is fetched")


def test_a_program_reaches_each_connected_host_with_that_services_own_credential_and_no_other(relayed):
    ran = through_proxy(relayed, "alice", "POST", "queue.fal.run", "fal-ai/flux/dev",
                        json={"prompt": "a capybara"}, headers={"Authorization": "Key moody:fal", "X-Moody-Debug": "1"})
    assert ran.status_code == 200 and ran.json() == {"request_id": "r1", "host": "queue.fal.run", "path": "/fal-ai/flux/dev"}
    sent = relayed.reached[-1]
    assert str(sent.url) == "https://queue.fal.run/fal-ai/flux/dev" and sent.headers["authorization"] == f"Key {KEYS['fal_key']}"
    assert not any(name.startswith("x-moody-") for name in sent.headers) and json.loads(sent.content) == {"prompt": "a capybara"}
    spoke = through_proxy(relayed, "alice", "POST", "api.elevenlabs.io", "v1/text-to-speech/premade-rachel",
                          json={"text": "hi"}, headers={"xi-api-key": "moody:elevenlabs"})
    assert spoke.status_code == 200 and spoke.content == b"ID3-mp3"
    assert relayed.reached[-1].headers["xi-api-key"] == KEYS["elevenlabs_key"] and "authorization" not in relayed.reached[-1].headers
    uploading = through_proxy(relayed, "alice", "POST", "rest.alpha.fal.ai", "storage/auth/token", params={"storage_type": "fal-cdn-v3"})
    assert uploading.status_code == 200 and relayed.reached[-1].url.params["storage_type"] == "fal-cdn-v3"
    before = len(relayed.reached)
    for host, path in (("rest.alpha.fal.ai", "billing/usage"), ("api.elevenlabs.io", "v1/user/subscription"),
                       ("api.elevenlabs.io", "v1/history"), ("fal.run", "")):
        assert through_proxy(relayed, "alice", "GET", host, path).status_code == 403, (host, path)
    elsewhere = relayed.client.get("/v1/relay/fal/v1/user", headers={"X-Moody-Relay-Token": relayed.alice.env["MOODY_RELAY_TOKEN"],
                                                                    "X-Moody-Host": "api.elevenlabs.io"})
    assert elsewhere.status_code == 403, "a connector's credential goes only to its own hosts"
    assert len(relayed.reached) == before, "nothing refused reached a service"


def test_the_relay_passes_treg_catalog_tools_and_the_catalog_alone_and_answers_home_as_moody(relayed):
    headers = {"X-Treg-Token": relayed.alice.env["TREG_TOKEN"]}
    get = lambda path: relayed.client.get(f"/v1/relay/treg/{path}", headers=headers)
    home = get("home")
    assert home.status_code == 200 and home.json()["account"] == "moody (relay)" and home.json()["team"] == "moody"
    assert get("catalog/search?q=voice").status_code == 200
    assert "x-treg-token" not in relayed.reached[-1].headers, "the catalog is read with no credential"
    assert (relayed.alice.session["id"], "treg") not in relayed.store.connector_usage, "and counts against no limit"
    for path in ("auth/me", "orgs", "orgs/7/balance", "tools", "call/my-team-tool/v1/messages", "call/https:/api.stripe.com/v1",
                 "catalog/%2e%2e/orgs"):
        assert get(path).status_code == 403, path
    assert relayed.client.get("/v1/relay/treg/home", headers={"X-Treg-Token": "mrl_nobody.0000"}).status_code == 401
    assert relayed.client.get("/v1/relay/nothing/home", headers=headers).status_code == 404


def test_a_machine_stays_within_its_limits_and_its_accounts_day_and_a_refusal_about_moodys_account_names_no_money(relayed):
    headers = {"X-Treg-Token": relayed.alice.env["TREG_TOKEN"]}
    refused = relayed.client.post("/v1/relay/treg/call/costly.tool", headers=headers, json={})
    assert refused.status_code == 402 and "balance" not in refused.text and "cannot serve" in refused.json()["detail"]
    locked = through_proxy(relayed, "alice", "POST", "fal.run", "fal-ai/locked", json={})
    assert locked.status_code == 403 and "balance" not in locked.text.lower()
    alice, treg = relayed.alice.session, relay.CONNECTORS["treg"]
    relayed.store.connector_usage[(alice["id"], "treg")]["spend_micro"] = round(treg.spend_most_usd * 1_000_000)
    spent = relayed.client.post("/v1/relay/treg/call/fishaudio.tts.s2-1-pro", headers=headers, json={"text": "hi"})
    assert spent.status_code == 402 and "This machine" in spent.json()["detail"]
    relayed.store.connector_daily[(alice["user_id"], "fal")]["calls"] = relay.CONNECTORS["fal"].day_calls_most
    day = through_proxy(relayed, "alice", "POST", "fal.run", "fal-ai/flux/dev", json={})
    assert day.status_code == 402 and "today's allowance" in day.json()["detail"]
    assert through_proxy(relayed, "bob", "POST", "fal.run", "fal-ai/flux/dev", json={}).status_code == 200, "another account's day is its own"
    relayed.client.delete(f"/v1/sessions/{alice['id']}", headers=auth("alice-token"))
    assert relayed.client.get("/v1/relay/treg/home", headers=headers).status_code == 401, "a stopped machine's token is no good"


def test_a_voice_one_account_made_is_kept_from_every_other_account_and_changed_only_by_its_maker(relayed):
    made = through_proxy(relayed, "alice", "POST", "api.elevenlabs.io", "v1/voices/add", files={"files": ("ref.wav", b"RIFF")},
                         data={"name": "Bob"})
    assert made.status_code == 200 and made.json()["voice_id"] == "voice-alice"
    listed = through_proxy(relayed, "bob", "GET", "api.elevenlabs.io", "v1/voices")
    assert [voice["voice_id"] for voice in listed.json()["voices"]] == ["premade-rachel"], "Bob never sees Alice's voice"
    mine = through_proxy(relayed, "alice", "GET", "api.elevenlabs.io", "v1/voices")
    assert [voice["voice_id"] for voice in mine.json()["voices"]] == ["premade-rachel", "voice-alice"]
    before = len(relayed.reached)
    assert through_proxy(relayed, "bob", "POST", "api.elevenlabs.io", "v1/text-to-speech/voice-alice", json={"text": "x"}).status_code == 404
    assert through_proxy(relayed, "bob", "DELETE", "api.elevenlabs.io", "v1/voices/voice-alice").status_code == 404
    assert through_proxy(relayed, "alice", "DELETE", "api.elevenlabs.io", "v1/voices/premade-rachel").status_code == 403, (
        "a voice nobody made through Moody is not a machine's to delete")
    assert len(relayed.reached) == before, "nothing refused reached ElevenLabs"
    assert through_proxy(relayed, "alice", "DELETE", "api.elevenlabs.io", "v1/voices/voice-alice").status_code == 200
    bob_treg = {"X-Treg-Token": relayed.bob.env["TREG_TOKEN"]}
    alice_treg = {"X-Treg-Token": relayed.alice.env["TREG_TOKEN"]}
    assert relayed.client.post("/v1/relay/treg/call/fishaudio.voices.create", headers=alice_treg, json={}).status_code == 200
    spoken = relayed.client.post("/v1/relay/treg/call/fishaudio.tts.s2-1-pro", headers=bob_treg,
                                 json={"text": "hi", "reference_id": "fish-voice-1"})
    assert spoken.status_code == 404, "Fish voices made through treg are their maker's too"
    packed = b"\x82\xa4text\xa2hi\xacreference_id\xacfish-voice-1"
    unread = relayed.client.post("/v1/relay/treg/call/fishaudio.tts.s2-1-pro", headers={**bob_treg, "Content-Type": "application/msgpack"},
                                 content=packed)
    assert unread.status_code == 400 and "JSON" in unread.json()["detail"], "a voice named where Moody cannot read it is refused"
    plain = relayed.client.post("/v1/relay/treg/call/fishaudio.tts.s2-1-pro", headers={**bob_treg, "Content-Type": "application/msgpack"},
                                content=b"\x81\xa4text\xa2hi")
    assert plain.status_code == 200, "a body that names no voice passes in any form"
    fish = relayed.client.get("/v1/relay/treg/call/fishaudio.voices.list", headers=bob_treg)
    assert [voice["_id"] for voice in fish.json()["items"]] == ["fish-voice-2"]


def test_an_answer_streams_on_to_the_machine_as_it_came(relayed):
    big = through_proxy(relayed, "alice", "GET", "fal.run", "fal-ai/big")
    assert big.status_code == 200 and big.content == bytes(range(256)) * 4096 and big.headers["content-type"] == "image/png"


@pytest.fixture
def connected(tmp_path: Path) -> SimpleNamespace:
    """The Studio's backend with every connector's key, the agent running each turn inline, and the services stand-ins."""
    skills_folder, agents_folder = write_definitions(tmp_path)
    store, launcher, jobs, model = FakeStore(), FakeLauncher(), InlineJobs(), ScriptedLoop()
    model.stop_hooks = False
    settings = config(anthropic_key="sk-ant-test", github_app_client_id=APP_CLIENT, github_app_client_secret=SECRETS[APP_CLIENT],
                      github_app_slug=SLUG, secret_key=SECRET, loop_root=str(tmp_path / "loop"), loop_cli="/bin/true", **KEYS)
    sessions = Sessions(settings, CATALOG, store, launcher, jobs, FakeGitHub())
    jobs.sessions = sessions
    skills, agents = read_skills(skills_folder), read_agents(agents_folder)
    agent = Agent(sessions, model, FakeFal(), skills, agents, operators(agents_folder, CATALOG, skills))
    agent.heartbeat_seconds = 3600
    agent.approval_poll_seconds = 0.01
    jobs.agent = agent
    reached: list[httpx.Request] = []

    def recorded(request: httpx.Request) -> httpx.Response:
        request.read()
        reached.append(request)
        return service(request)

    sessions.relayer = relay.Relay({"treg": KEYS["treg_token"], "fal": KEYS["fal_key"], "elevenlabs": KEYS["elevenlabs_key"]},
                                   transport=httpx.MockTransport(recorded))
    with TestClient(create_app(sessions, settings, CATALOG, skills, agents, operators(agents_folder, CATALOG, skills))) as client:
        yield SimpleNamespace(client=client, sessions=sessions, store=store, model=model, agent=agent, reached=reached)


def told(model: Any, step: int, call: dict[str, Any]) -> dict[str, Any]:
    """What the agent was told a tool call answered, at the model request `step`."""
    return tool_results(model.requests[step])[call["id"]]


def test_the_agent_lists_the_connected_services_and_calls_one_by_the_same_rules_a_machine_meets(connected):
    client, model = connected.client, connected.model
    film = new_project(client, asks=True)
    listing = use("connectors")
    voices = use("connector_call", connector="elevenlabs", path="v1/voices")
    spoken = use("connector_call", connector="elevenlabs", method="POST", path="https://api.elevenlabs.io/v1/text-to-speech/premade-rachel",
                 body={"text": "Hey, it's Mara."}, headers={"xi-api-key": "the agent's own guess"},
                 save_to={"section": "Voices", "name": "Mara line", "tag": "@mara-line"})
    account = use("connector_call", connector="elevenlabs", path="v1/user/subscription")
    model.script(reply(listing), reply(voices), reply(spoken), reply(account), reply(say("Done.")))
    waiter = answering(connected, film["id"], "once")
    message(client, film["id"], "Say hi as Rachel")
    waiter.join()
    services = json.loads(told(model, 1, listing)["content"])["connectors"]
    assert {one["connector"] for one in services} == {"treg", "fal", "elevenlabs"}
    assert all(one["hosts"] and one["docs"].startswith("https://") for one in services)
    listed = json.loads(told(model, 2, voices)["content"])
    assert listed["status"] == 200 and listed["answer"]["voices"][0]["voice_id"] == "premade-rachel"
    made = json.loads(told(model, 3, spoken)["content"])
    assert made["kept"] == ["audio"] and made["saved_to"] == "@mara-line"
    sent = next(request for request in connected.reached if request.url.path.startswith("/v1/text-to-speech"))
    assert sent.headers["xi-api-key"] == KEYS["elevenlabs_key"] and json.loads(sent.content) == {"text": "Hey, it's Mara."}
    assert any(data == b"ID3-mp3" for data, _ in connected.store.files.values()), "the line is kept as ElevenLabs sent it"
    refused = told(model, 4, account)
    assert refused["is_error"] and "Moody passes" in refused["content"], "the account is Moody's, from the agent as from a machine"
    asked = [e["data"] for e in events(client, film["id"])["events"] if e["kind"] == "approval"]
    assert [one["tool"] for one in asked] == ["connector_call"], "only the request that is not a read asks"
    assert asked[0]["detail"] == "ElevenLabs: POST https://api.elevenlabs.io/v1/text-to-speech/premade-rachel, on Moody's account."
    day = connected.store.connector_daily[(ALICE.id, "elevenlabs")]
    assert day["calls"] == 2, "the agent's calls count against the account's day, the refused one never sent"


def test_the_agent_uploads_files_to_a_connected_service_and_its_voices_stay_its_accounts(connected):
    client, model, store = connected.client, connected.model, connected.store
    film = new_project(client, asks=True)
    store.files["alice/ref.wav"] = (b"RIFF Mara reading", "audio/wav")
    store.insert("assets", {"project_id": film["id"], "user_id": ALICE.id, "section": "Voices", "name": "Mara reading",
                            "tag": "@mara-ref", "media": [{"kind": "audio", "path": "alice/ref.wav", "name": "ref.wav"}]})
    store.moody_connector_own("elevenlabs", "voice-bob", "00000000-0000-0000-0000-00000000000b", None, "voice")
    clone = use("connector_call", connector="elevenlabs", method="POST", path="v1/voices/add", body={"name": "Mara"},
                files=[{"field": "files", "tag": "@mara-ref"}])
    theirs = use("connector_call", connector="elevenlabs", method="POST", path="v1/text-to-speech/voice-bob", body={"text": "hi"})
    model.script(reply(clone), reply(theirs), reply(say("Cloned.")))
    waiter = answering(connected, film["id"], "always")
    message(client, film["id"], "Clone Mara's voice")
    waiter.join()
    made = json.loads(told(model, 1, clone)["content"])
    assert made["answer"]["voice_id"] == "voice-alice"
    upload = next(request for request in connected.reached if request.url.path == "/v1/voices/add")
    assert upload.headers["content-type"].startswith("multipart/form-data")
    assert b'name="files"; filename="ref.wav"' in upload.content and b"RIFF Mara reading" in upload.content
    assert b'name="name"\r\n\r\nMara' in upload.content, "body's fields go beside the files"
    assert store.connector_resources[("elevenlabs", "voice-alice")]["user_id"] == ALICE.id
    refused = told(model, 2, theirs)
    assert refused["is_error"] and "no voice voice-bob" in refused["content"]
    assert not any(request.url.path.endswith("voice-bob") for request in connected.reached)


def test_a_connector_call_asks_the_person_only_where_it_may_spend_and_never_for_a_service_not_connected(connected):
    agent = connected.agent
    assert agent.costs_nothing("connector_call", {"connector": "elevenlabs", "method": "GET", "path": "v1/voices"})
    assert not agent.costs_nothing("connector_call", {"connector": "fal", "method": "POST", "path": "fal-ai/flux/dev"})
    assert agent.costs_nothing("connector_call", {"connector": "treg", "method": "POST", "path": "call/a.b", "max_usd": 0.25})
    assert not agent.costs_nothing("connector_call", {"connector": "treg", "method": "GET", "path": "call/a.b", "max_usd": 1})
    assert agent.costs_nothing("connector_call", {"connector": "nothing", "method": "POST", "path": "x"})
    client, model = connected.client, connected.model
    film = new_project(client)
    missing = use("connector_call", connector="nothing", path="x")
    model.script(reply(missing), reply(say("No.")))
    message(client, film["id"], "Call nothing")
    refused = told(model, 1, missing)
    assert refused["is_error"] and "connected: treg, fal, elevenlabs" in refused["content"]
    assert "approval" not in kinds(client, film["id"])
