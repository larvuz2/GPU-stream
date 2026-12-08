# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Socials: connecting a Discord channel by a pasted webhook or on Discord's page, and the agent posting to it.

Discord is `FakeDiscord`, reached through the real client (`socials.Discord`)
over a transport that answers as Discord's API does, so what is checked is the
requests the control plane actually builds: the hosts, the token exchange, and
a post's multipart form.
"""

from __future__ import annotations

import itertools
import json
from dataclasses import replace
from email.parser import BytesParser
from email.policy import default as email_policy
from types import SimpleNamespace
from typing import Any
from urllib.parse import parse_qs, urlsplit

import httpx
import pytest
from fastapi.testclient import TestClient

import socials
from agent import SPECS, TOOL_NAMES
from api import create_app
from github_client import sign_state, unseal
from service import MAX_SOCIALS, Sessions
from test_api import (
    ALICE, CATALOG, SECRET, SITE, FakeLauncher, FakeStore, InlineJobs, answering, auth, config, events,
    message, new_project, reply, said, say, studio, tool_results, use,
)

# The backend a test runs on, which pytest finds by name in this module
__all__ = ["studio"]

DISCORD_CLIENT, DISCORD_SECRET = "discord-client", "discord-secret"
TOKEN = "T" * 68


class FakeDiscord:
    """Discord's API, as far as a social reaches it: webhooks by id and token, the authorization's codes, and posts.

    A code is good once and makes a webhook in the channel it names (`codes`),
    and the access token that comes with it lists the servers the code names.
    A post is kept with its words and files (`posts`); `refusing` answers the
    next request to a webhook with that status and body instead, once.
    Every request is kept (`requests`), so a test can say none was made.
    """

    def __init__(self) -> None:
        self.webhooks: dict[str, dict[str, str]] = {}
        self.codes: dict[str, dict[str, str]] = {}
        self.posts: list[dict[str, Any]] = []
        self.deleted: list[str] = []
        self.requests: list[httpx.Request] = []
        self.refusing: tuple[int, dict[str, Any]] | None = None
        # The servers each access token's person is in, by id and name, and whether that list is refused
        self.servers: dict[str, list[tuple[str, str]]] = {}
        self.refusing_guilds = False
        self.serial = itertools.count(900000000000000001)

    def add(self, name: str = "Captain Hook", channel: str = "222222222222222222", guild: str = "333333333333333333") -> str:
        """A webhook a person made in a channel, and the address they would copy."""
        hook = str(next(self.serial))
        self.webhooks[hook] = {"id": hook, "token": TOKEN, "name": name, "channel_id": channel, "guild_id": guild, "type": 1}
        return f"https://discord.com/api/webhooks/{hook}/{TOKEN}"

    def answer(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        assert request.url.host == "discord.com", "only Discord's own host is ever requested"
        path = request.url.path
        if path == "/api/v10/oauth2/token":
            return self.exchange(request)
        if path == "/api/v10/users/@me/guilds":
            return self.guilds(request)
        prefix = "/api/v10/webhooks/"
        assert path.startswith(prefix), path
        hook_id, _, token = path[len(prefix):].partition("/")
        hook = self.webhooks.get(hook_id)
        if hook is None or hook["token"] != token:
            return httpx.Response(404, json={"message": "Unknown Webhook", "code": 10015})
        if self.refusing is not None:
            (status, body), self.refusing = self.refusing, None
            return httpx.Response(status, json=body)
        if request.method == "GET":
            return httpx.Response(200, json=hook)
        if request.method == "DELETE":
            del self.webhooks[hook_id]
            self.deleted.append(hook_id)
            return httpx.Response(204)
        assert request.method == "POST" and request.url.params.get("wait") == "true", "a post waits for its message"
        payload, files = self.read_post(request)
        assert payload["allowed_mentions"] == {"parse": []}, "a post never pings anyone"
        message_id = str(next(self.serial))
        self.posts.append({"webhook": hook_id, "content": payload["content"], "files": files, "id": message_id})
        return httpx.Response(200, json={"id": message_id, "channel_id": hook["channel_id"], "content": payload["content"]})

    def exchange(self, request: httpx.Request) -> httpx.Response:
        """The token exchange: the application's own credentials, then a code good once for the webhook it makes."""
        assert request.headers["authorization"] == httpx.BasicAuth(DISCORD_CLIENT, DISCORD_SECRET)._auth_header
        form = parse_qs(request.content.decode())
        assert form["grant_type"] == ["authorization_code"]
        assert form["redirect_uri"] == ["http://testserver/v1/socials/discord/callback"]
        picked = self.codes.pop(form["code"][0], None)
        if picked is None:
            return httpx.Response(400, json={"error": "invalid_grant"})
        url = self.add(picked["name"], picked["channel"], picked["guild"])
        hook = self.webhooks[url.split("/")[-2]]
        token = f"access-{form['code'][0]}"
        self.servers[token] = picked.get("servers", [])
        return httpx.Response(
            200, json={"access_token": token, "token_type": "Bearer", "scope": socials.SCOPE, "webhook": {**hook, "url": url}}
        )

    def guilds(self, request: httpx.Request) -> httpx.Response:
        """The servers the person who authorized is in, for the access token that came with their webhook."""
        token = request.headers.get("authorization", "").removeprefix("Bearer ")
        if self.refusing_guilds or token not in self.servers:
            return httpx.Response(401, json={"message": "401: Unauthorized", "code": 0})
        return httpx.Response(200, json=[{"id": guild, "name": name} for guild, name in self.servers[token]])

    @staticmethod
    def read_post(request: httpx.Request) -> tuple[dict[str, Any], list[tuple[str, bytes]]]:
        """A post's JSON, and its files by name, from a JSON body or a multipart form."""
        kind = request.headers["content-type"]
        if kind.startswith("application/json"):
            return json.loads(request.content), []
        parsed = BytesParser(policy=email_policy).parsebytes(f"Content-Type: {kind}\r\n\r\n".encode() + request.content)
        payload: dict[str, Any] = {}
        files = []
        for part in parsed.iter_parts():
            if part.get_param("name", header="content-disposition") == "payload_json":
                payload = json.loads(part.get_content())
            else:
                files.append((part.get_filename(), part.get_payload(decode=True)))
        assert [one["filename"] for one in payload.get("attachments", [])] == [name for name, _ in files]
        return payload, files


@pytest.fixture
def social(studio: SimpleNamespace) -> SimpleNamespace:
    """The studio, with a Discord application to connect through and Discord answering as `FakeDiscord`."""
    discord = FakeDiscord()
    studio.sessions.config = replace(
        studio.sessions.config, discord_client_id=DISCORD_CLIENT, discord_client_secret=DISCORD_SECRET
    )
    studio.sessions.discord = socials.Discord(httpx.MockTransport(discord.answer))
    studio.discord = discord
    return studio


def paste(studio: SimpleNamespace, url: str, name: str | None = None, token: str = "alice-token") -> httpx.Response:
    body = {"url": url} if name is None else {"url": url, "name": name}
    return studio.client.post("/v1/socials/discord/webhook", headers=auth(token), json=body)


def connected_on_discord(studio: SimpleNamespace, code: str, return_to: str = f"{SITE}/app/?p=1") -> httpx.Response:
    """Connect a channel on Discord's page, as a browser would: the page, then Discord's return with the code."""
    url = studio.client.post("/v1/socials/discord/connect", headers=auth("alice-token"), json={"return_to": return_to}).json()["url"]
    state = parse_qs(urlsplit(url).query)["state"][0]
    return studio.client.get("/v1/socials/discord/callback", params={"code": code, "state": state}, follow_redirects=False)


def test_health_offers_discords_page_only_where_the_deployment_has_a_discord_application():
    store = FakeStore()
    for settings, ways in (
        (config(), {}),
        (config(secret_key=SECRET), {"discord": ["webhook"]}),
        (config(secret_key=SECRET, discord_client_id=DISCORD_CLIENT, discord_client_secret=DISCORD_SECRET),
         {"discord": ["webhook", "oauth"]}),
        (config(discord_client_id=DISCORD_CLIENT, discord_client_secret=DISCORD_SECRET), {}),
    ):
        sessions = Sessions(settings, CATALOG, store, FakeLauncher(), InlineJobs())
        with TestClient(create_app(sessions, settings, CATALOG)) as client:
            assert client.get("/v1/health").json()["socials"] == ways, "a credential is kept only sealed, so no secret is no socials"


def test_a_pasted_webhook_is_checked_with_discord_then_kept_sealed_and_listed_without_its_address(social):
    discord, store = social.discord, social.store
    url = discord.add()
    hook_id = url.split("/")[-2]
    pasted = f"https://canary.discordapp.com/api/v9/webhooks/{hook_id}/{TOKEN}/"
    made = paste(social, f"  {pasted}  ", "  #daily   renders ")
    assert made.status_code == 200, made.text
    kept = made.json()["social"]
    assert kept == {
        "id": kept["id"], "network": "discord", "name": "#daily renders", "via": "webhook",
        "url": "https://discord.com/channels/333333333333333333/222222222222222222",
        "server": None, "connected_at": kept["connected_at"], "last_posted_at": None,
    }
    assert [str(request.url) for request in discord.requests] == [f"https://discord.com/api/v10/webhooks/{hook_id}/{TOKEN}"], (
        "the address is rebuilt on Discord's API, never requested as pasted"
    )
    (row,) = store.tables["social_accounts"].values()
    assert TOKEN not in json.dumps(row) and unseal(SECRET, row["credential_encrypted"], socials.CREDENTIAL) == socials.WEBHOOKS_URL + f"{hook_id}/{TOKEN}"
    listed = social.client.get("/v1/socials", headers=auth("alice-token")).json()["socials"]
    assert listed == [kept] and TOKEN not in json.dumps(listed)
    assert social.client.get("/v1/socials", headers=auth("bob-token")).json()["socials"] == [], "a social is its account's alone"

    unnamed = paste(social, discord.add(name="Moody renders")).json()["social"]
    assert unnamed["name"] == "Moody renders", "without a name of the person's, the webhook's own"


def test_an_address_that_is_not_a_discord_webhooks_is_refused_before_anything_is_requested(social):
    hook_id = social.discord.add().split("/")[-2]
    for wrong in (
        "", "not a link", f"https://discord.com.evil.example/api/webhooks/{hook_id}/{TOKEN}",
        f"https://evil.example/api/webhooks/{hook_id}/{TOKEN}", f"http://discord.com/api/webhooks/{hook_id}/{TOKEN}",
        f"https://discord.com/api/webhooks/{hook_id}/{TOKEN}?thread_id=1", f"https://discord.com/api/webhooks/{hook_id}/../../users/@me",
    ):
        refused = paste(social, wrong)
        assert refused.status_code == 400 and "Copy Webhook URL" in refused.json()["detail"], wrong
    assert social.discord.requests == [] and social.store.tables["social_accounts"] == {}


def test_a_webhook_discord_does_not_know_twice_connected_or_past_the_limit_is_refused(social):
    discord = social.discord
    gone = discord.add()
    del discord.webhooks[gone.split("/")[-2]]
    unknown = paste(social, gone)
    assert unknown.status_code == 404 and "deleted" in unknown.json()["detail"]
    url = discord.add()
    assert paste(social, url, "#renders").status_code == 200
    again = paste(social, url)
    assert again.status_code == 409 and "#renders" in again.json()["detail"]
    assert paste(social, discord.add(), "x" * 81).status_code == 400
    assert paste(social, url, token="bob-token").status_code == 200, "another account connects the same channel as its own"
    for _ in range(MAX_SOCIALS - 1):
        assert paste(social, discord.add()).status_code == 200
    full = paste(social, discord.add())
    assert full.status_code == 409 and str(MAX_SOCIALS) in full.json()["detail"]
    on_page = social.client.post("/v1/socials/discord/connect", headers=auth("alice-token"), json={"return_to": f"{SITE}/app/"})
    assert on_page.status_code == 409, "nobody is sent to Discord for a channel that could not be kept"


def test_discords_page_connects_the_channel_the_person_picks_and_returns_them_to_the_page_they_left(social):
    discord = social.discord
    started = social.client.post("/v1/socials/discord/connect", headers=auth("alice-token"), json={"return_to": f"{SITE}/app/?p=1"})
    page = urlsplit(started.json()["url"])
    asked = parse_qs(page.query)
    assert (page.scheme, page.netloc, page.path) == ("https", "discord.com", "/oauth2/authorize")
    assert asked["scope"] == ["webhook.incoming guilds"] and asked["client_id"] == [DISCORD_CLIENT] and asked["response_type"] == ["code"]
    assert asked["redirect_uri"] == ["http://testserver/v1/socials/discord/callback"]

    servers = [("111111111111111111", "Elsewhere"), ("555555555555555555", "  Gus's   Studio ")]
    discord.codes["picked"] = {"name": "Moody", "channel": "444444444444444444", "guild": "555555555555555555", "servers": servers}
    back = connected_on_discord(social, "picked")
    assert back.status_code == 303
    landed = urlsplit(back.headers["location"])
    returned = parse_qs(landed.query)
    assert f"{landed.scheme}://{landed.netloc}{landed.path}" == f"{SITE}/app/" and returned["p"] == ["1"]
    assert returned["social"] == ["connected"]
    (kept,) = social.client.get("/v1/socials", headers=auth("alice-token")).json()["socials"]
    assert kept["id"] == returned["social_id"][0] and kept["via"] == "oauth"
    assert kept["name"] == "Gus's Studio" and kept["server"] == "Gus's Studio", "named after its server, not the application"
    assert kept["url"] == "https://discord.com/channels/555555555555555555/444444444444444444"
    renamed = social.client.patch(f"/v1/socials/{kept['id']}", headers=auth("alice-token"), json={"name": "#daily-renders"})
    assert renamed.json()["social"]["server"] == "Gus's Studio", "a name the person gives keeps the server it posts in"

    used = connected_on_discord(social, "picked")
    assert parse_qs(urlsplit(used.headers["location"]).query)["social"] == ["failed"], "a code is good once"

    discord.refusing_guilds = True
    discord.codes["unlisted"] = {"name": "Moody", "channel": "666666666666666666", "guild": "555555555555555555"}
    assert parse_qs(urlsplit(connected_on_discord(social, "unlisted").headers["location"]).query)["social"] == ["connected"]
    unnamed = social.client.get("/v1/socials", headers=auth("alice-token")).json()["socials"][-1]
    assert unnamed["name"] == "Moody" and unnamed["server"] is None, "a server Discord would not name still connects"


def test_a_return_from_discord_that_moody_did_not_send_is_refused_and_a_declined_one_fails(social):
    signed = lambda **change: sign_state(SECRET, ALICE.id, change.get("page", f"{SITE}/app/"), flow=change.get("flow", "discord"))
    callback = lambda **params: social.client.get("/v1/socials/discord/callback", params=params, follow_redirects=False)
    assert callback(code="c", state="forged.state").status_code == 400
    assert callback(code="c", state=signed(flow="github")).status_code == 400, "GitHub's state is no state of Discord's"
    assert callback(code="c", state=signed(page="https://elsewhere.example/")).status_code == 400, "never sent off the site"
    declined = callback(error="access_denied", state=signed())
    assert declined.status_code == 303 and declined.headers["location"] == f"{SITE}/app/?social=failed"
    assert not any(request.url.path.endswith("/token") for request in social.discord.requests)
    off_site = social.client.post("/v1/socials/discord/connect", headers=auth("alice-token"), json={"return_to": "https://elsewhere.example/"})
    assert off_site.status_code == 400


def test_discords_page_is_not_offered_without_a_discord_application(studio):
    refused = studio.client.post("/v1/socials/discord/connect", headers=auth("alice-token"), json={"return_to": f"{SITE}/app/"})
    assert refused.status_code == 503 and "Paste a webhook" in refused.json()["detail"]


def test_a_social_is_renamed_tested_and_disconnected_and_only_a_webhook_moody_made_is_deleted_on_discord(social):
    client, discord = social.client, social.discord
    pasted = paste(social, discord.add(), "#renders").json()["social"]
    discord.codes["picked"] = {"name": "Moody", "channel": "444444444444444444", "guild": "555555555555555555"}
    made_id = parse_qs(urlsplit(connected_on_discord(social, "picked").headers["location"]).query)["social_id"][0]
    base = "/v1/socials"

    renamed = client.patch(f"{base}/{made_id}", headers=auth("alice-token"), json={"name": " #daily "})
    assert renamed.status_code == 200 and renamed.json()["social"]["name"] == "#daily"
    assert client.patch(f"{base}/{made_id}", headers=auth("alice-token"), json={"name": "  "}).status_code == 400
    for other in (client.patch(f"{base}/{made_id}", headers=auth("bob-token"), json={"name": "mine"}),
                  client.post(f"{base}/{made_id}/test", headers=auth("bob-token")),
                  client.delete(f"{base}/{made_id}", headers=auth("bob-token")),
                  client.delete(f"{base}/not-an-id", headers=auth("alice-token"))):
        assert other.status_code == 404, "another account's social is none of this one's"

    tested = client.post(f"{base}/{pasted['id']}/test", headers=auth("alice-token"))
    assert tested.status_code == 200, tested.text
    (post,) = discord.posts
    assert post["content"].startswith("Connected to Moody.") and post["files"] == []
    assert tested.json()["url"] == f"https://discord.com/channels/333333333333333333/222222222222222222/{post['id']}"
    assert tested.json()["social"]["last_posted_at"] is not None

    hooks = set(discord.webhooks)
    assert client.delete(f"{base}/{pasted['id']}", headers=auth("alice-token")).status_code == 204
    assert discord.deleted == [] and set(discord.webhooks) == hooks, "a webhook the person made stays where they made it"
    assert client.delete(f"{base}/{made_id}", headers=auth("alice-token")).status_code == 204
    assert len(discord.deleted) == 1 and social.store.tables["social_accounts"] == {}


def test_a_webhook_deleted_in_the_channel_is_told_as_one_to_connect_again(social):
    social_id = paste(social, social.discord.add(), "#renders").json()["social"]["id"]
    social.discord.webhooks.clear()
    tested = social.client.post(f"/v1/socials/{social_id}/test", headers=auth("alice-token"))
    assert tested.status_code == 409 and "connect again" in tested.json()["detail"]


def keep_teaser(studio: SimpleNamespace, project_id: str) -> None:
    """A library entry tagged @teaser whose newest media is a short film."""
    base = f"/v1/projects/{project_id}/library"
    entry = studio.client.post(base, headers=auth("alice-token"), json={"section": "Props", "name": "Teaser", "tag": "teaser"}).json()["asset"]
    studio.client.post(f"{base}/{entry['id']}/media", headers=auth("alice-token"), files={"file": ("teaser.mp4", b"FILM", "video/mp4")})


def test_the_agent_posts_a_library_file_to_the_social_the_projects_state_lists(social):
    client, discord, model = social.client, social.discord, social.model
    film = new_project(client)
    keep_teaser(social, film["id"])
    social_id = paste(social, discord.add(), "#renders").json()["social"]["id"]

    posted = use("social_post", social=social_id, text="Today's render", files=[{"tag": "@teaser"}])
    model.script(reply(say("Posting it."), posted), reply(say("Posted.")))
    message(client, film["id"], "Post the teaser to Discord")
    _, state = said(model.requests[0])
    assert f"Socials, which social_post posts to only when the person asks for a post (files to send or show them go to preview): {social_id} (Discord: #renders)" in state
    result = tool_results(model.requests[-1])[posted["id"]]
    assert not result.get("is_error"), result
    (post,) = discord.posts
    assert post["content"] == "Today's render" and post["files"] == [("teaser.mp4", b"FILM")]
    said_back = json.loads(result["content"])
    assert said_back["posted_to"] == "#renders" and said_back["url"].endswith(f"/{post['id']}") and said_back["files"] == ["teaser.mp4"]
    started = next(e["data"] for e in events(client, film["id"])["events"] if e["kind"] == "tool_start")
    assert started["title"] == "Posting to #renders on Discord"


def test_the_agent_is_told_to_post_only_when_asked_and_to_show_files_it_is_asked_to_send_in_the_conversation():
    told = " ".join(SPECS["social_post"]["description"].split())
    assert "post only when the person asks for a post there in this conversation" in told
    assert "Being asked to send, show, or give the person files means this conversation: show them with `preview`, never post them" in told
    assert "The approval a post waits for is not a way to ask" in told, "an approval card is no question about whether to post"
    assert "preview" in TOOL_NAMES


def test_a_post_waits_for_the_person_and_one_they_decline_is_never_sent(social):
    client, discord, model = social.client, social.discord, social.model
    film = new_project(client, asks=True)
    social_id = paste(social, discord.add(), "#renders").json()["social"]["id"]
    posted = use("social_post", social=social_id, text="Hello", files=[{"tag": "@nothing"}, {"tag": "@else"}])
    model.script(reply(posted), reply(say("Not posted.")))
    waiter = answering(social, film["id"], "deny")
    message(client, film["id"], "Post it")
    waiter.join()
    asked = next(e["data"] for e in events(client, film["id"])["events"] if e["kind"] == "approval")
    assert asked["title"] == "Posting to #renders on Discord"
    assert asked["detail"] == "A post with 2 files everyone in the channel sees, in your name."
    assert discord.posts == [] and tool_results(model.requests[-1])[posted["id"]]["is_error"]


def test_a_post_discord_would_refuse_is_refused_first_and_one_it_refuses_is_told_to_the_agent(social):
    client, discord, model = social.client, social.discord, social.model
    film = new_project(client)
    keep_teaser(social, film["id"])
    social_id = paste(social, discord.add(), "#renders").json()["social"]["id"]
    long_post = use("social_post", social=social_id, text="x" * (socials.TEXT_MOST + 1))
    empty = use("social_post", social=social_id, text="  ")
    many = use("social_post", social=social_id, files=[{"tag": "@teaser"}] * (socials.FILES_MOST + 1))
    stranger = use("social_post", social="00000000-0000-0000-0000-000000000000", text="Hi")
    model.script(reply(long_post, empty, many, stranger), reply(say("None went.")))
    message(client, film["id"], "Post")
    results = tool_results(model.requests[-1])
    assert "2,000 characters" in results[long_post["id"]]["content"] and "words, files" in results[empty["id"]]["content"]
    assert "up to 10 files" in results[many["id"]]["content"]
    assert social_id in results[stranger["id"]]["content"], "an unknown id is answered with the socials there are"
    assert discord.posts == [] and all(result["is_error"] for result in results.values())

    discord.refusing = (413, {"message": "Request entity too large", "code": 40005})
    heavy = use("social_post", social=social_id, files=[{"tag": "@teaser"}])
    model.script(reply(heavy), reply(say("Too large.")))
    message(client, film["id"], "Post the teaser")
    refused = tool_results(model.requests[-1])[heavy["id"]]
    assert refused["is_error"] and "20 MiB" in refused["content"] and "lighter export" in refused["content"]


def test_a_post_is_retried_once_where_discord_names_a_short_wait(social):
    discord = social.discord
    social_id = paste(social, discord.add(), "#renders").json()["social"]["id"]
    discord.refusing = (429, {"message": "You are being rate limited.", "retry_after": 0.01, "global": False})
    assert social.client.post(f"/v1/socials/{social_id}/test", headers=auth("alice-token")).status_code == 200
    assert len(discord.posts) == 1
    discord.refusing = (429, {"message": "You are being rate limited.", "retry_after": 60, "global": False})
    slow = social.client.post(f"/v1/socials/{social_id}/test", headers=auth("alice-token"))
    assert slow.status_code == 429 and len(discord.posts) == 1, "a long wait is the person's to take, not the request's"


def test_socials_are_off_where_no_secret_seals_their_credential(social):
    social.sessions.config = replace(social.sessions.config, secret_key="")
    refused = paste(social, social.discord.add())
    assert refused.status_code == 503 and social.discord.requests == []
