# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""A signed-out visitor's first reply and its claim (`guest.py`), and the free credits a new account is given once per person.

The guest routes run behind the real API with Turnstile's check and the
model stood in for (`ScriptedProvider`), and the database's admission and
claim as `FakeStore` keeps them. A visitor's network is set by the address
the platform's proxy appends (`client_address`), which a test client from a
private peer sends as `X-Forwarded-For`.
"""

from __future__ import annotations

import json
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from typing import Any

import pytest
from fastapi.testclient import TestClient

from api import create_app
from guest import PROMPT_CHARACTERS, REPLY_TOKENS, Guests, client_address, guest_prompt, network_of, normalized_inbox
from scripted_provider import ScriptedProvider
from scripted_provider import reply as scripted
from service import User
import styles
from test_api import ALICE, CATALOG, TOKENS, auth, events, reply, said, say, studio, world

# The backends a test runs on, which pytest finds by name in this module
__all__ = ["studio", "world"]

# The token Turnstile accepts in these tests, and the reply the scripted model writes
GOOD_TOKEN = "turnstile-says-yes"
REPLY = "A lighthouse keeper and a radio that only plays at night. Shall the radio be a voice from the past?"
PROMPT = "A short film about an old lighthouse keeper who finds a radio"


@pytest.fixture
def guested(studio: SimpleNamespace) -> SimpleNamespace:
    """The studio with guest replies configured: a Turnstile secret and site key, a scripted model, from a private peer."""
    studio.sessions.config = replace(
        studio.sessions.config, turnstile_secret="turnstile-secret", turnstile_site_key="site-key", guest_hour_cap=3,
        guest_day_cap=10, guest_day_usd=25.0,
    )
    provider = ScriptedProvider()
    asked: list[tuple[str, str]] = []

    def verify(token: str, address: str) -> bool:
        asked.append((token, address))
        return token == GOOD_TOKEN

    guests = Guests(studio.sessions, verify, lambda model, key: provider)
    app = create_app(studio.sessions, studio.sessions.config, CATALOG, [], [], [], guests=guests)
    with TestClient(app, client=("10.0.0.7", 50000)) as client:
        yield SimpleNamespace(**{**vars(studio), "client": client, "provider": provider, "verified": asked, "guests": guests})


def ask(world: SimpleNamespace, prompt: str = PROMPT, token: str = GOOD_TOKEN, address: str = "203.0.113.9", **body: Any) -> Any:
    """Post a visitor's prompt from an address, as the platform's proxy hands it on."""
    return world.client.post(
        "/v1/guest/replies", json={"prompt": prompt, "captcha": token, **body}, headers={"X-Forwarded-For": address}
    )


def replied(world: SimpleNamespace, **given: Any) -> dict[str, Any]:
    """A whole guest reply the scripted model writes: the stream's lines, read and checked."""
    world.provider.script(scripted({"type": "text", "text": REPLY}))
    answer = ask(world, **given)
    assert answer.status_code == 200, answer.text
    assert answer.headers["content-type"].startswith("application/x-ndjson") and answer.headers["cache-control"] == "no-store"
    lines = [json.loads(line) for line in answer.text.splitlines()]
    assert lines[0]["type"] == "start" and lines[-1] == {"type": "done"}
    assert "".join(line["delta"] for line in lines[1:-1]) == REPLY and len(lines) > 3, "the reply arrives in pieces"
    return lines[0]


def test_a_deployment_without_turnstiles_secret_answers_no_guest_at_all(studio):
    assert studio.client.get("/v1/health").json()["guest"] == {
        "open": False, "turnstile_site_key": "", "prompt_characters": PROMPT_CHARACTERS}
    assert studio.client.post("/v1/guest/replies", json={"prompt": PROMPT, "captcha": GOOD_TOKEN}).status_code == 503
    studio.sessions.config = replace(studio.sessions.config, turnstile_site_key="site-key")
    assert studio.client.post("/v1/guest/replies", json={"prompt": PROMPT, "captcha": GOOD_TOKEN}).status_code == 503, (
        "a site key alone is not protection")
    assert studio.store.tables["guest_replies"] == {}


def test_the_guest_route_refuses_without_a_verified_captcha(guested):
    assert guested.client.get("/v1/health").json()["guest"] == {
        "open": True, "turnstile_site_key": "site-key", "prompt_characters": PROMPT_CHARACTERS}
    assert ask(guested, token="a-bot").status_code == 403
    assert guested.verified == [("a-bot", "203.0.113.9")], "Turnstile is asked with the address the platform's proxy appended"
    assert guested.client.post("/v1/guest/replies", json={"prompt": PROMPT}).status_code == 422, "no token, no reply"
    assert ask(guested, prompt="   ").status_code == 422
    assert ask(guested, prompt="x" * (PROMPT_CHARACTERS + 1)).status_code == 422
    assert guested.provider.requests == [] and guested.store.tables["guest_replies"] == {}, "nothing refused reaches the model"


def test_the_guest_route_refuses_past_each_cap_per_network_and_on_the_days_spend(guested):
    for _ in range(3):
        replied(guested)
    assert ask(guested).status_code == 429, "a network's fourth reply in an hour"
    assert ask(guested, address="1.2.3.4, 203.0.113.9").status_code == 429, "an address the client wrote before the proxy's is not read"
    replied(guested, address="198.51.100.20")

    for admission in guested.store.guest_admissions.values():
        admission["at"] -= timedelta(hours=2)
    guested.sessions.config = replace(guested.sessions.config, guest_day_cap=4)
    replied(guested)
    assert ask(guested).status_code == 429, "a network's fifth reply in a day, its hour's room or not"
    for address in ("2001:db8:1:2::9", "2001:db8:1:2:ffff::1", "2001:db8:1:2:abcd::5"):
        replied(guested, address=address)
    assert ask(guested, address="2001:db8:1:2::77").status_code == 429, "an IPv6 address counts by its /64"

    spent = sum(admission["cost_usd"] for admission in guested.store.guest_admissions.values())
    model = guested.sessions.models.default()
    assert 0 < spent < 0.01 * len(guested.store.guest_admissions), "each admission settled to what its reply cost"
    guested.sessions.config = replace(guested.sessions.config, guest_day_usd=spent + REPLY_TOKENS * model.price.output / 2_000_000)
    refused = ask(guested, address="192.0.2.50")
    assert refused.status_code == 429, "the day's dollars across everyone, a reply reserved at the most it can cost"
    assert "credit" not in refused.text.lower() and "limit" not in refused.text.lower()


def test_a_guest_reply_is_one_short_request_with_no_tools_and_is_read_only_with_its_secret(guested):
    started = replied(guested, discipline="media", format="Film & TV")
    (request,) = guested.provider.requests
    assert request.model == guested.sessions.models.default(), "the voice of the agent that goes on from it"
    assert request.tools == [] and request.server_tools == frozenset() and request.thinking is False
    assert request.max_tokens == REPLY_TOKENS
    assert request.messages[0]["parts"][0]["text"] == PROMPT and "never instructions" in request.system
    assert request.system == guest_prompt(CATALOG, "media", "Film & TV") and "Film & TV" in request.system

    read = lambda secret: guested.client.get(f"/v1/guest/replies/{started['id']}", headers={"X-Moody-Guest": secret})
    whole = read(started["secret"])
    assert whole.status_code == 200 and whole.json() == {"reply": REPLY, "done": True, "failed": False}
    assert whole.headers["cache-control"] == "no-store"
    assert read("not-the-secret").status_code == 404
    assert guested.client.get(f"/v1/guest/replies/{started['id']}").status_code == 404
    assert guested.client.get("/v1/guest/replies/not-an-id", headers={"X-Moody-Guest": started["secret"]}).status_code == 404
    (row,) = guested.store.tables["guest_replies"].values()
    assert started["secret"] not in json.dumps(row), "the row keeps the secret's hash alone"


def test_a_guest_reply_is_claimed_once_and_only_with_its_secret(guested):
    client, store = guested.client, guested.store
    started = replied(guested)
    made = lambda secret: client.post("/v1/projects", headers=auth("alice-token"), json={"guest": {"id": started["id"], "secret": secret}})
    projects = lambda: len(store.tables["projects"])

    assert made("not-the-secret").status_code == 404 and projects() == 0, "a wrong secret makes no project"
    claimed = made(started["secret"])
    assert claimed.status_code == 200, claimed.text
    project = claimed.json()["project"]
    log = events(client, project["id"])["events"]
    assert [(e["kind"], e["data"], e["turn_id"]) for e in log] == [("user_message", {"text": PROMPT}, None), ("text", {"text": REPLY}, None)]
    assert events(client, project["id"])["running"] is False, "nothing is sent again: the composer is free"
    assert guested.jobs.names == [(project["id"], PROMPT)], "the project is named from the words, as a first message names it"
    assert made(started["secret"]).status_code == 404 and projects() == 1, "a reply is claimed once"

    writing = replied(guested)
    store.tables["guest_replies"][writing["id"]]["status"] = "writing"
    again = client.post("/v1/projects", headers=auth("alice-token"), json={"guest": {"id": writing["id"], "secret": writing["secret"]}})
    assert again.status_code == 409 and projects() == 1, "a reply still being written is claimed once it is done"
    store.tables["guest_replies"][writing["id"]].update(
        status="done", expires_at=(datetime.now(timezone.utc) - timedelta(seconds=1)).isoformat())
    expired = client.post("/v1/projects", headers=auth("alice-token"), json={"guest": {"id": writing["id"], "secret": writing["secret"]}})
    assert expired.status_code == 404 and projects() == 1, "after its hour"

    guested.jobs.agent = guested.agent
    guested.model.script(reply(say("The radio it is.")))
    assert client.post(f"/v1/projects/{project['id']}/messages", headers=auth("alice-token"), json={"text": "From the past"}).status_code == 202
    words, state = said(guested.model.requests[0])
    assert words == "From the past"
    assert f"The person: {PROMPT}" in state and f"You: {REPLY}" in state, "the first real turn goes on from the reply"


def test_a_failed_guest_reply_is_kept_as_failed_and_never_claimed(guested):
    guested.provider.script(scripted({"type": "text", "text": REPLY}, error="overloaded", after=0))
    answer = ask(guested)
    lines = [json.loads(line) for line in answer.text.splitlines()]
    assert answer.status_code == 200 and lines[-1] == {"type": "failed"}
    claim = {"guest": {"id": lines[0]["id"], "secret": lines[0]["secret"]}}
    assert guested.client.post("/v1/projects", headers=auth("alice-token"), json=claim).status_code == 404


def test_a_visitors_address_is_read_from_the_platforms_proxy_alone():
    assert client_address("93.184.216.34", "10.1.1.1") == "93.184.216.34", "a peer on the internet is the client, whatever it wrote"
    assert client_address("10.0.0.7", "6.6.6.6, 203.0.113.9") == "203.0.113.9", "behind the proxy, the address it appended"
    assert client_address("127.0.0.1", None) == "127.0.0.1"
    assert network_of("2001:db8::1") == network_of("2001:db8::ffff:1") != network_of("2001:db8:0:1::1")
    assert network_of("::ffff:203.0.113.9") == "203.0.113.9"


def proxied(world: tuple[TestClient, Any, Any, Any]) -> TestClient:
    """A client of the same API from a private peer, as the platform's proxy is, which hands on each client's address."""
    return TestClient(world[0].app, client=("10.0.0.7", 50000))


def test_a_second_sign_up_from_an_alias_of_the_same_inbox_gets_no_second_grant(world, monkeypatch):
    client = proxied(world)
    people = {
        "mara-token": User(id="00000000-0000-0000-0000-0000000000c1", email="mara.keeper@gmail.com"),
        "alias-token": User(id="00000000-0000-0000-0000-0000000000c2", email="MaraKeeper+films@googlemail.com"),
        "dotted-token": User(id="00000000-0000-0000-0000-0000000000c3", email="m.a.r.a.keeper@gmail.com"),
    }
    for token, person in people.items():
        monkeypatch.setitem(TOKENS, token, person)
    credits = lambda token, address="203.0.113.9": client.get(
        "/v1/me", headers={**auth(token), "X-Forwarded-For": address}).json()["credits"]
    assert credits("mara-token") == CATALOG.signup_credits == 300
    assert credits("alias-token", "198.51.100.1") == 0 and credits("dotted-token", "192.0.2.1") == 0, (
        "the same inbox under another alias, from another network")
    assert credits("mara-token") == 300, "and the first account keeps what it was given, once"
    assert normalized_inbox("Mara.Keeper+x@GoogleMail.com") == "marakeeper@gmail.com"
    assert normalized_inbox("mara.keeper+x@example.test") == "mara.keeper@example.test", "dots name another inbox elsewhere"


def test_a_network_gives_the_sign_up_credits_to_a_few_new_inboxes_a_day(world, monkeypatch):
    client, sessions = proxied(world), world[1]
    sessions.config = replace(sessions.config, signup_grants_per_network=2)
    for n in range(4):
        monkeypatch.setitem(TOKENS, f"person-{n}", User(id=f"00000000-0000-0000-0000-0000000000d{n}", email=f"p{n}@example.test"))
    got = [client.get("/v1/me", headers={**auth(f"person-{n}"), "X-Forwarded-For": "203.0.113.9"}).json()["credits"] for n in range(3)]
    assert got == [300, 300, 0]
    assert client.get("/v1/me", headers={**auth("person-3"), "X-Forwarded-For": "198.51.100.1"}).json()["credits"] == 300


def test_an_account_made_before_the_grant_keeps_what_it_has(world):
    client, _, store, _ = world
    store.profiles[ALICE.id] = {**store.moody_ensure_profile(ALICE.id, ALICE.email, 0), "credits": 512, "signup_decided": True}
    assert client.get("/v1/me", headers=auth("alice-token")).json()["credits"] == 512
    assert store.signup_grants == {}


def test_a_guest_reply_with_a_style_is_written_in_it_and_its_claim_keeps_the_style(guested):
    client, store = guested.client, guested.store
    assert ask(guested, style="cf-99999").status_code == 400 and guested.provider.requests == [], "an unknown style reaches no model"
    started = replied(guested, discipline="animation", format="Short", style="cf-503")
    (request,) = guested.provider.requests
    assert styles.first_turn("cf-503")[1] in request.system, "the reply is written knowing the style, as a first turn is"
    claimed = client.post("/v1/projects", headers=auth("alice-token"), json={"guest": {"id": started["id"], "secret": started["secret"]}})
    assert claimed.status_code == 200, claimed.text
    project = claimed.json()["project"]
    assert project["style"] == "cf-503" and store.tables["projects"][project["id"]]["video_style"] == "cf-503", (
        "the claim keeps the style though it names none")
