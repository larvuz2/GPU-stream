# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Socials: connecting a Discord channel to a project by a pasted webhook or on Discord's page, and the agent posting to it.

A social is its project's alone: another project of the same account neither
lists it nor reaches it by its id, and its agent cannot post to it.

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
from agent import SPECS
from agent_tools import TOOL_NAMES
from api import create_app
from github_client import read_state, sign_state, unseal
from service import Sessions
from service_socials import MAX_SOCIALS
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


def base(project_id: str) -> str:
    """Where a project's socials are reached."""
    return f"/v1/projects/{project_id}/socials"


def listed(studio: SimpleNamespace, project_id: str, token: str = "alice-token") -> list[dict[str, Any]]:
    """The socials a project lists."""
    response = studio.client.get(base(project_id), headers=auth(token))
    assert response.status_code == 200, response.text
    return response.json()["socials"]


def paste(
    studio: SimpleNamespace, project_id: str, url: str, name: str | None = None, token: str = "alice-token"
) -> httpx.Response:
    body = {"url": url} if name is None else {"url": url, "name": name}
    return studio.client.post(f"{base(project_id)}/discord/webhook", headers=auth(token), json=body)


def discords_page(studio: SimpleNamespace, project_id: str, return_to: str = f"{SITE}/app/?p=1") -> httpx.Response:
    """Ask for Discord's page for a project, as the connect dialog does."""
    return studio.client.post(f"{base(project_id)}/discord/connect", headers=auth("alice-token"), json={"return_to": return_to})


def connected_on_discord(
    studio: SimpleNamespace, project_id: str, code: str, return_to: str = f"{SITE}/app/?p=1"
) -> httpx.Response:
    """Connect a channel on Discord's page, as a browser would: the page, then Discord's return with the code."""
    url = discords_page(studio, project_id, return_to).json()["url"]
    state = parse_qs(urlsplit(url).query)["state"][0]
    return studio.client.get("/v1/socials/discord/callback", params={"code": code, "state": state}, follow_redirects=False)


def returned(back: httpx.Response) -> dict[str, list[str]]:
    """What Discord's callback said in the address it sent the browser on to."""
    assert back.status_code == 303, back.text
    return parse_qs(urlsplit(back.headers["location"]).query)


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
    film = new_project(social.client)["id"]
    url = discord.add()
    hook_id = url.split("/")[-2]
    pasted = f"https://canary.discordapp.com/api/v9/webhooks/{hook_id}/{TOKEN}/"
    made = paste(social, film, f"  {pasted}  ", "  #daily   renders ")
    assert made.status_code == 200, made.text
    kept = made.json()["social"]
    assert kept == {
        "id": kept["id"], "network": "discord", "name": "#daily renders", "via": "webhook",
        "url": "https://discord.com/channels/333333333333333333/222222222222222222",
        "server": None, "handle": None, "needs_reconnect": False, "connected_at": kept["connected_at"], "last_posted_at": None,
    }
    assert [str(request.url) for request in discord.requests] == [f"https://discord.com/api/v10/webhooks/{hook_id}/{TOKEN}"], (
        "the address is rebuilt on Discord's API, never requested as pasted"
    )
    (row,) = store.tables["social_accounts"].values()
    assert row["project_id"] == film and row["user_id"] == ALICE.id
    assert TOKEN not in json.dumps(row) and unseal(SECRET, row["credential_encrypted"], socials.CREDENTIAL) == socials.WEBHOOKS_URL + f"{hook_id}/{TOKEN}"
    shown = listed(social, film)
    assert shown == [kept] and TOKEN not in json.dumps(shown)
    assert social.client.get(base(film), headers=auth("bob-token")).status_code == 404, "another account's project is none of Bob's"

    unnamed = paste(social, film, discord.add(name="Moody renders")).json()["social"]
    assert unnamed["name"] == "Moody renders", "without a name of the person's, the webhook's own"


def test_a_social_connected_in_one_project_is_neither_listed_nor_reached_from_another_project_of_the_same_person(social):
    client, discord = social.client, social.discord
    film, other = new_project(client)["id"], new_project(client)["id"]
    url = discord.add()
    kept = paste(social, film, url, "#renders").json()["social"]
    assert listed(social, film) == [kept] and listed(social, other) == [], "another project shows none until one is connected there"
    for elsewhere in (client.patch(f"{base(other)}/{kept['id']}", headers=auth("alice-token"), json={"name": "mine"}),
                      client.post(f"{base(other)}/{kept['id']}/test", headers=auth("alice-token")),
                      client.delete(f"{base(other)}/{kept['id']}", headers=auth("alice-token"))):
        assert elsewhere.status_code == 404, "a social of another project of the person's is none of this one's"
    assert discord.posts == [] and listed(social, film) == [kept], "nothing was renamed, posted, or disconnected"

    again = paste(social, other, url, "#renders too")
    assert again.status_code == 200, "the same channel connects in another project as that project's own"
    assert [one["name"] for one in listed(social, other)] == ["#renders too"] and listed(social, film) == [kept]


def test_an_address_that_is_not_a_discord_webhooks_is_refused_before_anything_is_requested(social):
    film = new_project(social.client)["id"]
    hook_id = social.discord.add().split("/")[-2]
    for wrong in (
        "", "not a link", f"https://discord.com.evil.example/api/webhooks/{hook_id}/{TOKEN}",
        f"https://evil.example/api/webhooks/{hook_id}/{TOKEN}", f"http://discord.com/api/webhooks/{hook_id}/{TOKEN}",
        f"https://discord.com/api/webhooks/{hook_id}/{TOKEN}?thread_id=1", f"https://discord.com/api/webhooks/{hook_id}/../../users/@me",
    ):
        refused = paste(social, film, wrong)
        assert refused.status_code == 400 and "Copy Webhook URL" in refused.json()["detail"], wrong
    assert social.discord.requests == [] and social.store.tables["social_accounts"] == {}


def test_a_webhook_is_connected_only_in_a_project_of_the_persons_and_nothing_is_asked_of_discord_otherwise(social):
    film = new_project(social.client)["id"]
    url = social.discord.add()
    for project in (new_project(social.client, token="bob-token")["id"], "00000000-0000-0000-0000-000000000000", "not-an-id"):
        refused = paste(social, project, url)
        assert refused.status_code == 404 and refused.json()["detail"] == "No such project.", project
        assert discords_page(social, project).status_code == 404, project
    assert social.discord.requests == [] and social.store.tables["social_accounts"] == {}
    assert paste(social, film, url).status_code == 200


def test_a_webhook_discord_does_not_know_twice_connected_or_past_the_limit_is_refused(social):
    discord = social.discord
    film, other = new_project(social.client)["id"], new_project(social.client)["id"]
    gone = discord.add()
    del discord.webhooks[gone.split("/")[-2]]
    unknown = paste(social, film, gone)
    assert unknown.status_code == 404 and "deleted" in unknown.json()["detail"]
    url = discord.add()
    assert paste(social, film, url, "#renders").status_code == 200
    again = paste(social, film, url)
    assert again.status_code == 409 and "#renders" in again.json()["detail"]
    assert paste(social, film, discord.add(), "x" * 81).status_code == 400
    bobs = new_project(social.client, token="bob-token")["id"]
    assert paste(social, bobs, url, token="bob-token").status_code == 200, "another account connects the same channel as its own"
    for _ in range(MAX_SOCIALS - 1):
        assert paste(social, film, discord.add()).status_code == 200
    asked = len(discord.requests)
    full = paste(social, film, discord.add())
    assert full.status_code == 409 and full.json()["detail"] == f"A project connects up to {MAX_SOCIALS} socials. Disconnect one first."
    assert len(discord.requests) == asked, "a full project asks Discord nothing"
    assert discords_page(social, film).status_code == 409, "nobody is sent to Discord for a channel that could not be kept"
    assert paste(social, other, discord.add()).status_code == 200, "the limit is each project's"


def test_discords_page_connects_the_channel_the_person_picks_to_the_project_and_returns_them_to_the_page_they_left(social):
    discord = social.discord
    film, other = new_project(social.client)["id"], new_project(social.client)["id"]
    started = discords_page(social, film)
    page = urlsplit(started.json()["url"])
    asked = parse_qs(page.query)
    assert (page.scheme, page.netloc, page.path) == ("https", "discord.com", "/oauth2/authorize")
    assert asked["scope"] == ["webhook.incoming guilds"] and asked["client_id"] == [DISCORD_CLIENT] and asked["response_type"] == ["code"]
    assert asked["redirect_uri"] == ["http://testserver/v1/socials/discord/callback"], "one callback for every project"
    signed = read_state(SECRET, asked["state"][0], flow="discord")
    assert signed is not None and (signed["u"], signed["p"], signed["r"]) == (ALICE.id, film, f"{SITE}/app/?p=1"), "the state names the project"

    servers = [("111111111111111111", "Elsewhere"), ("555555555555555555", "  Gus's   Studio ")]
    discord.codes["picked"] = {"name": "Moody", "channel": "444444444444444444", "guild": "555555555555555555", "servers": servers}
    back = connected_on_discord(social, film, "picked")
    landed = urlsplit(back.headers["location"])
    said_back = returned(back)
    assert f"{landed.scheme}://{landed.netloc}{landed.path}" == f"{SITE}/app/" and said_back["p"] == ["1"]
    assert said_back["social"] == ["connected"]
    (kept,) = listed(social, film)
    assert listed(social, other) == [], "connected in the project its state named, and no other"
    assert kept["id"] == said_back["social_id"][0] and kept["via"] == "oauth"
    assert kept["name"] == "Gus's Studio" and kept["server"] == "Gus's Studio", "named after its server, not the application"
    assert kept["url"] == "https://discord.com/channels/555555555555555555/444444444444444444"
    renamed = social.client.patch(f"{base(film)}/{kept['id']}", headers=auth("alice-token"), json={"name": "#daily-renders"})
    assert renamed.json()["social"]["server"] == "Gus's Studio", "a name the person gives keeps the server it posts in"

    used = connected_on_discord(social, film, "picked")
    assert returned(used)["social"] == ["failed"], "a code is good once"

    discord.refusing_guilds = True
    discord.codes["unlisted"] = {"name": "Moody", "channel": "666666666666666666", "guild": "555555555555555555"}
    assert returned(connected_on_discord(social, film, "unlisted"))["social"] == ["connected"]
    unnamed = listed(social, film)[-1]
    assert unnamed["name"] == "Moody" and unnamed["server"] is None, "a server Discord would not name still connects"


def test_a_return_from_discord_for_a_project_deleted_meanwhile_keeps_nothing_and_deletes_the_webhook_discord_made(social):
    discord = social.discord
    film = new_project(social.client)["id"]
    url = discords_page(social, film).json()["url"]
    state = parse_qs(urlsplit(url).query)["state"][0]
    assert social.client.delete(f"/v1/projects/{film}", headers=auth("alice-token")).status_code == 204
    discord.codes["late"] = {"name": "Moody", "channel": "444444444444444444", "guild": "555555555555555555"}
    back = social.client.get("/v1/socials/discord/callback", params={"code": "late", "state": state}, follow_redirects=False)
    assert returned(back)["social"] == ["failed"]
    assert social.store.tables["social_accounts"] == {} and len(discord.deleted) == 1 and discord.webhooks == {}


def test_a_return_from_discord_that_moody_did_not_send_is_refused_and_a_declined_one_fails(social):
    film = new_project(social.client)["id"]

    def signed(**change: Any) -> str:
        project = change.get("project", film)
        return sign_state(
            SECRET, ALICE.id, change.get("page", f"{SITE}/app/"), flow=change.get("flow", "discord"),
            project_id=project if isinstance(project, str) else None,
        )

    callback = lambda **params: social.client.get("/v1/socials/discord/callback", params=params, follow_redirects=False)
    assert callback(code="c", state="forged.state").status_code == 400
    assert callback(code="c", state=signed(flow="github")).status_code == 400, "GitHub's state is no state of Discord's"
    assert callback(code="c", state=signed(page="https://elsewhere.example/")).status_code == 400, "never sent off the site"
    assert callback(code="c", state=signed(project=None)).status_code == 400, "a state that names no project connects nowhere"
    declined = callback(error="access_denied", state=signed())
    assert declined.status_code == 303 and declined.headers["location"] == f"{SITE}/app/?social=failed"
    bobs = new_project(social.client, token="bob-token")["id"]
    social.discord.codes["c"] = {"name": "Moody", "channel": "444444444444444444", "guild": "555555555555555555"}
    assert returned(callback(code="c", state=signed(project=bobs)))["social"] == ["failed"], "a project of another's is not the person's"
    assert social.store.tables["social_accounts"] == {} and social.discord.webhooks == {}, "and the webhook Discord made is deleted"
    off_site = discords_page(social, film, "https://elsewhere.example/")
    assert off_site.status_code == 400


def test_discords_page_is_not_offered_without_a_discord_application(studio):
    film = new_project(studio.client)["id"]
    refused = discords_page(studio, film, f"{SITE}/app/")
    assert refused.status_code == 503 and "Paste a webhook" in refused.json()["detail"]


def test_a_social_is_renamed_tested_and_disconnected_and_only_a_webhook_moody_made_is_deleted_on_discord(social):
    client, discord = social.client, social.discord
    film = new_project(client)["id"]
    pasted = paste(social, film, discord.add(), "#renders").json()["social"]
    discord.codes["picked"] = {"name": "Moody", "channel": "444444444444444444", "guild": "555555555555555555"}
    made_id = returned(connected_on_discord(social, film, "picked"))["social_id"][0]
    path = base(film)

    renamed = client.patch(f"{path}/{made_id}", headers=auth("alice-token"), json={"name": " #daily "})
    assert renamed.status_code == 200 and renamed.json()["social"]["name"] == "#daily"
    assert client.patch(f"{path}/{made_id}", headers=auth("alice-token"), json={"name": "  "}).status_code == 400
    for other in (client.patch(f"{path}/{made_id}", headers=auth("bob-token"), json={"name": "mine"}),
                  client.post(f"{path}/{made_id}/test", headers=auth("bob-token")),
                  client.delete(f"{path}/{made_id}", headers=auth("bob-token")),
                  client.delete(f"{path}/not-an-id", headers=auth("alice-token"))):
        assert other.status_code == 404, "another account's social is none of this one's"

    tested = client.post(f"{path}/{pasted['id']}/test", headers=auth("alice-token"))
    assert tested.status_code == 200, tested.text
    (post,) = discord.posts
    assert post["content"] == "Connected to Moody. What the project Mara posts will appear here." and post["files"] == []
    assert tested.json()["url"] == f"https://discord.com/channels/333333333333333333/222222222222222222/{post['id']}"
    assert tested.json()["social"]["last_posted_at"] is not None

    hooks = set(discord.webhooks)
    assert client.delete(f"{path}/{pasted['id']}", headers=auth("alice-token")).status_code == 204
    assert discord.deleted == [] and set(discord.webhooks) == hooks, "a webhook the person made stays where they made it"
    assert client.delete(f"{path}/{made_id}", headers=auth("alice-token")).status_code == 204
    assert len(discord.deleted) == 1 and social.store.tables["social_accounts"] == {}


def test_deleting_a_project_deletes_on_discord_the_webhooks_moody_made_for_its_socials_and_no_others(social):
    client, discord = social.client, social.discord
    film, other = new_project(client)["id"], new_project(client)["id"]
    pasted_url = discord.add()
    paste(social, film, pasted_url, "#renders")
    discord.codes["film"] = {"name": "Moody", "channel": "444444444444444444", "guild": "555555555555555555"}
    discord.codes["other"] = {"name": "Moody", "channel": "666666666666666666", "guild": "555555555555555555"}
    returned(connected_on_discord(social, film, "film"))
    kept = returned(connected_on_discord(social, other, "other"))["social_id"][0]
    film_hook = next(row["external_id"] for row in social.store.tables["social_accounts"].values()
                     if row["project_id"] == film and row["via"] == "oauth")

    assert client.delete(f"/v1/projects/{film}", headers=auth("alice-token")).status_code == 204
    assert discord.deleted == [film_hook], "only the project's own webhook Moody made goes; a pasted one stays"
    assert pasted_url.split("/")[-2] in discord.webhooks
    assert [one["id"] for one in listed(social, other)] == [kept], "another project's social stays"


def test_a_project_is_deleted_even_where_discord_does_not_delete_its_webhook(social):
    client, discord = social.client, social.discord
    film = new_project(client)["id"]
    discord.codes["film"] = {"name": "Moody", "channel": "444444444444444444", "guild": "555555555555555555"}
    returned(connected_on_discord(social, film, "film"))
    discord.refusing = (500, {"message": "Internal Server Error"})
    assert client.delete(f"/v1/projects/{film}", headers=auth("alice-token")).status_code == 204
    assert client.get(f"/v1/projects/{film}", headers=auth("alice-token")).status_code == 404 and discord.deleted == []


def test_a_webhook_deleted_in_the_channel_is_told_as_one_to_connect_again(social):
    film = new_project(social.client)["id"]
    social_id = paste(social, film, social.discord.add(), "#renders").json()["social"]["id"]
    social.discord.webhooks.clear()
    tested = social.client.post(f"{base(film)}/{social_id}/test", headers=auth("alice-token"))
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
    social_id = paste(social, film["id"], discord.add(), "#renders").json()["social"]["id"]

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


def test_the_agent_neither_lists_names_nor_posts_to_a_social_connected_in_another_project(social):
    client, discord, model = social.client, social.discord, social.model
    film, other = new_project(client), new_project(client)
    social_id = paste(social, film["id"], discord.add(), "#renders").json()["social"]["id"]

    posted = use("social_post", social=social_id, text="Today's render")
    model.script(reply(posted), reply(say("That channel is not this project's.")))
    message(client, other["id"], "Post to #renders")
    _, state = said(model.requests[0])
    assert "Socials: none connected" in state and social_id not in state and "#renders" not in state
    result = tool_results(model.requests[-1])[posted["id"]]
    assert result["is_error"] and f"No social of this project has the id {social_id}; connected: none." in result["content"]
    assert discord.posts == [], "nothing went to the other project's channel"
    started = next(e["data"] for e in events(client, other["id"])["events"] if e["kind"] == "tool_start")
    assert started["title"] == "Posting to a social", "its name is not told to another project either"


def test_the_agent_is_told_to_post_only_when_asked_and_to_show_files_it_is_asked_to_send_in_the_conversation():
    told = " ".join(SPECS["social_post"]["description"].split())
    assert "post only when the person asks for a post there in this conversation" in told
    assert "Being asked to send, show, or give the person files means this conversation: show them with `preview`, never post them" in told
    assert "The approval a post waits for is not a way to ask" in told, "an approval card is no question about whether to post"
    assert "preview" in TOOL_NAMES


def test_a_post_waits_for_the_person_and_one_they_decline_is_never_sent(social):
    client, discord, model = social.client, social.discord, social.model
    film = new_project(client, asks=True)
    social_id = paste(social, film["id"], discord.add(), "#renders").json()["social"]["id"]
    keep_teaser(social, film["id"])
    posted = use("social_post", social=social_id, text="Hello", files=[{"tag": "@teaser"}, {"tag": "@teaser"}])
    model.script(reply(posted), reply(say("Not posted.")))
    waiter = answering(social, film["id"], "deny")
    message(client, film["id"], "Post it")
    waiter.join()
    asked = next(e["data"] for e in events(client, film["id"])["events"] if e["kind"] == "approval")
    assert asked["title"] == "Posting to #renders on Discord"
    assert asked["detail"] == "A post with 2 files everyone there sees, in your name."
    assert discord.posts == [] and tool_results(model.requests[-1])[posted["id"]]["is_error"]


def test_the_person_is_never_asked_to_approve_a_post_that_would_be_refused(social):
    client, discord, model = social.client, social.discord, social.model
    film = new_project(client, asks=True)
    social_id = paste(social, film["id"], discord.add(), "#renders").json()["social"]["id"]
    long_post = use("social_post", social=social_id, text="x" * (socials.TEXT_MOST + 1))
    stranger = use("social_post", social="00000000-0000-0000-0000-000000000000", text="Hi")
    model.script(reply(long_post, stranger), reply(say("Neither went.")))
    message(client, film["id"], "Post")
    results = tool_results(model.requests[-1])
    assert "2,000 characters" in results[long_post["id"]]["content"] and social_id in results[stranger["id"]]["content"]
    assert not [e for e in events(client, film["id"])["events"] if e["kind"] == "approval"]
    assert discord.posts == []


def test_a_post_discord_would_refuse_is_refused_first_and_one_it_refuses_is_told_to_the_agent(social):
    client, discord, model = social.client, social.discord, social.model
    film = new_project(client)
    keep_teaser(social, film["id"])
    social_id = paste(social, film["id"], discord.add(), "#renders").json()["social"]["id"]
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
    film = new_project(social.client)["id"]
    social_id = paste(social, film, discord.add(), "#renders").json()["social"]["id"]
    discord.refusing = (429, {"message": "You are being rate limited.", "retry_after": 0.01, "global": False})
    assert social.client.post(f"{base(film)}/{social_id}/test", headers=auth("alice-token")).status_code == 200
    assert len(discord.posts) == 1
    discord.refusing = (429, {"message": "You are being rate limited.", "retry_after": 60, "global": False})
    slow = social.client.post(f"{base(film)}/{social_id}/test", headers=auth("alice-token"))
    assert slow.status_code == 429 and len(discord.posts) == 1, "a long wait is the person's to take, not the request's"


def test_an_answer_of_discords_that_is_not_json_is_told_as_discords_refusal_and_keeps_nothing(social):
    film = new_project(social.client)["id"]
    url = social.discord.add()
    social.sessions.discord = socials.Discord(httpx.MockTransport(lambda request: httpx.Response(200, text="<html>Bad gateway</html>")))
    refused = paste(social, film, url)
    assert refused.status_code == 502 and "Discord" in refused.json()["detail"]
    assert social.store.tables["social_accounts"] == {}


def test_socials_are_off_where_no_secret_seals_their_credential(social):
    social.sessions.config = replace(social.sessions.config, secret_key="")
    refused = paste(social, new_project(social.client)["id"], social.discord.add())
    assert refused.status_code == 503 and social.discord.requests == []


def elsewhere(studio: SimpleNamespace, project_id: str, token: str = "alice-token") -> httpx.Response:
    """The socials of the person's other projects that a project is offered, as the add-socials dialog reads them."""
    return studio.client.get(f"{base(project_id)}/elsewhere", headers=auth(token))


def add_from_elsewhere(studio: SimpleNamespace, project_id: str, ids: list[str], token: str = "alice-token") -> httpx.Response:
    """Add socials of the person's other projects to a project, as the dialog's Add and Add all do."""
    return studio.client.post(f"{base(project_id)}/elsewhere", headers=auth(token), json={"ids": ids})


def test_a_project_is_offered_the_persons_own_channels_from_their_other_projects_once_newest_first_and_none_it_has(social):
    client, discord = social.client, social.discord
    film, trailer, fresh = new_project(client)["id"], new_project(client)["id"], new_project(client)["id"]
    renders, shared = discord.add(), discord.add()
    paste(social, film, renders, "#renders")
    paste(social, film, shared, "#shared, from the film")
    discord.codes["picked"] = {"name": "Moody", "channel": "444444444444444444", "guild": "555555555555555555",
                               "servers": [("555555555555555555", "Gus's Studio")]}
    returned(connected_on_discord(social, trailer, "picked"))
    newest = paste(social, trailer, shared, "#shared").json()["social"]
    bobs = new_project(client, token="bob-token")["id"]
    paste(social, bobs, discord.add(), "#bobs", token="bob-token")

    offered = elsewhere(social, fresh)
    assert offered.status_code == 200, offered.text
    offers = offered.json()["socials"]
    assert [(one["name"], one["server"], one["way"]) for one in offers] == [
        ("#shared", None, "copy"), ("Gus's Studio", "Gus's Studio", "copy"), ("#renders", None, "copy"),
    ], "each channel once, from where it was connected last, newest first, and none of another person's"
    assert offers[0]["id"] == newest["id"]
    assert TOKEN not in offered.text and "credential" not in offered.text and "discord.com" not in offered.text, (
        "an offer carries no credential and no address"
    )
    assert [one["name"] for one in elsewhere(social, film).json()["socials"]] == ["Gus's Studio"], (
        "a project is offered none of the channels it has"
    )


def test_adding_channels_from_other_projects_copies_them_once_and_the_copy_posts_as_one_connected_here_would(social):
    client, discord = social.client, social.discord
    film, fresh = new_project(client)["id"], new_project(client)["id"]
    first = paste(social, film, discord.add(), "#renders").json()["social"]
    second = paste(social, film, discord.add(), "#stills").json()["social"]

    added = add_from_elsewhere(social, fresh, [first["id"], second["id"]])
    assert added.status_code == 200, added.text
    answer = added.json()
    assert [one["name"] for one in answer["socials"]] == ["#renders", "#stills"]
    assert answer["added"] == [one["id"] for one in answer["socials"]] and not set(answer["added"]) & {first["id"], second["id"]}
    assert TOKEN not in added.text, "the answer carries no credential"
    assert listed(social, fresh) == answer["socials"] and elsewhere(social, fresh).json()["socials"] == []

    again = add_from_elsewhere(social, fresh, [first["id"], second["id"]])
    assert again.status_code == 200 and again.json() == answer, "asking twice adds nothing twice"
    assert len(social.store.tables["social_accounts"]) == 4

    copy = answer["socials"][0]
    tested = client.post(f"{base(fresh)}/{copy['id']}/test", headers=auth("alice-token"))
    assert tested.status_code == 200, tested.text
    copied = next(row for row in social.store.tables["social_accounts"].values() if row["id"] == copy["id"])
    origin = next(row for row in social.store.tables["social_accounts"].values() if row["id"] == first["id"])
    (post,) = discord.posts
    assert post["webhook"] == origin["external_id"], "the copy posts to the channel it was connected to"
    assert copied["credential_encrypted"] != origin["credential_encrypted"], "the address is sealed afresh"
    assert unseal(SECRET, copied["credential_encrypted"], socials.CREDENTIAL) == unseal(SECRET, origin["credential_encrypted"], socials.CREDENTIAL)


def test_another_persons_social_or_project_is_none_to_add_from_and_nothing_is_added(social):
    client, discord = social.client, social.discord
    film, fresh = new_project(client)["id"], new_project(client)["id"]
    mine = paste(social, film, discord.add(), "#renders").json()["social"]
    bobs_project = new_project(client, token="bob-token")["id"]
    bobs = paste(social, bobs_project, discord.add(), "#bobs", token="bob-token").json()["social"]

    for ids in ([bobs["id"]], [mine["id"], bobs["id"]], ["not-an-id"], ["00000000-0000-0000-0000-000000000000"]):
        refused = add_from_elsewhere(social, fresh, ids)
        assert refused.status_code == 404 and refused.json()["detail"] == "No such social.", ids
    for project in (bobs_project, "00000000-0000-0000-0000-000000000000"):
        assert add_from_elsewhere(social, project, [mine["id"]]).status_code == 404, project
        assert elsewhere(social, project).status_code == 404, project
    assert elsewhere(social, bobs_project, token="bob-token").json()["socials"] == [], "Bob is offered none of Alice's"
    assert add_from_elsewhere(social, fresh, []).status_code == 400
    assert listed(social, fresh) == [] and listed(social, bobs_project, token="bob-token") == [bobs]


def test_a_copy_of_a_channel_moody_made_on_discord_keeps_posting_after_its_source_goes_and_the_last_one_deletes_it(social):
    client, discord = social.client, social.discord
    film, fresh = new_project(client)["id"], new_project(client)["id"]
    discord.codes["picked"] = {"name": "Moody", "channel": "444444444444444444", "guild": "555555555555555555"}
    source = returned(connected_on_discord(social, film, "picked"))["social_id"][0]
    (copy,) = add_from_elsewhere(social, fresh, [source]).json()["socials"]
    assert copy["via"] == "oauth"

    assert client.delete(f"{base(film)}/{source}", headers=auth("alice-token")).status_code == 204
    assert discord.deleted == [], "the webhook stays on Discord while the copy posts through it"
    assert client.post(f"{base(fresh)}/{copy['id']}/test", headers=auth("alice-token")).status_code == 200

    again = add_from_elsewhere(social, film, [copy["id"]]).json()["socials"][0]
    assert client.delete(f"/v1/projects/{fresh}", headers=auth("alice-token")).status_code == 204
    assert discord.deleted == [] and client.post(f"{base(film)}/{again['id']}/test", headers=auth("alice-token")).status_code == 200
    assert client.delete(f"{base(film)}/{again['id']}", headers=auth("alice-token")).status_code == 204
    assert len(discord.deleted) == 1 and discord.webhooks == {}, "the last social to go deletes the webhook Moody made"


def test_adding_past_a_projects_limit_adds_none_of_them(social):
    client, discord = social.client, social.discord
    film, full = new_project(client)["id"], new_project(client)["id"]
    ids = [paste(social, film, discord.add()).json()["social"]["id"] for _ in range(2)]
    for _ in range(MAX_SOCIALS - 1):
        paste(social, full, discord.add())
    refused = add_from_elsewhere(social, full, ids)
    assert refused.status_code == 409 and "up to" in refused.json()["detail"]
    assert len(listed(social, full)) == MAX_SOCIALS - 1
