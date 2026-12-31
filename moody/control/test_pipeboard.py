# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Meta Ads and Google Ads through Pipeboard: provisioning, connecting, syncing, disconnecting, and the agent's relay.

Pipeboard is `FakePipeboard`, reached through the real client
(`pipeboard.Pipeboard`) over a transport that answers as its Partner API does
and as its MCP servers do (`pipeboard.py`'s docblock says which of it is not yet
observed), so what is checked is the requests the control plane
builds: the hosts, the partner key, the project's own Pipeboard user on every
MCP request, and what is relayed.
Nothing here reaches Pipeboard itself.
"""

from __future__ import annotations

import json
from dataclasses import replace
from types import SimpleNamespace
from typing import Any
from urllib.parse import parse_qs, urlsplit

import httpx
import pytest
from fastapi.testclient import TestClient

import pipeboard
from api import create_app
from service import Refused, Sessions
from service_ads import MAX_AD_ACCOUNTS
from test_api import ALICE, BOB, CATALOG, SITE, FakeLauncher, FakeStore, InlineJobs, auth, config, new_project, studio

# The backend a test runs on, which pytest finds by name in this module
__all__ = ["studio"]

KEY = "pb-partner-key-test"
HOSTS = {"pipeboard.co", "meta-ads.mcp.pipeboard.co", "google-ads.mcp.pipeboard.co"}
META_TOOLS = [
    {"name": "get_ad_accounts", "description": "List ad accounts.\nMore detail.", "inputSchema": {"type": "object"}},
    {"name": "get_insights", "description": "Performance of a campaign.", "inputSchema": {"type": "object", "properties": {"object_id": {"type": "string"}}}},
    {"name": "create_campaign", "description": "Create a campaign.", "inputSchema": {"type": "object"}},
    {"name": "update_adset", "description": "Change an ad set.", "annotations": {"readOnlyHint": False}},
    {"name": "bulk_report", "description": "Read many reports.", "annotations": {"readOnlyHint": True}},
    {"name": "get_and_pause", "description": "Marked as writing.", "annotations": {"readOnlyHint": False}},
]
# The sign-in page `oauth/start` gives for each platform, by Pipeboard's name of it
SIGN_IN = {
    "facebook": "https://www.facebook.com/v24.0/dialog/oauth?redirect_uri=https%3A%2F%2Fpipeboard.co%2Fapi%2Fmeta%2Fcallback&state=s1",
    "google": "https://accounts.google.com/o/oauth2/v2/auth?state=s1",
}


class FakePipeboard:
    """Pipeboard's Partner API, with the bodies it answers, and its two MCP servers.

    `users` holds each external id's Pipeboard user; `accounts` each user's
    connected accounts by platform, as the listing tool answers them (a
    platform missing answers as an error); `tools` each server's list. Every
    request is kept (`requests`), every MCP tool call (`calls`), and
    `refusing` answers the next request with that status and body, once.
    A listing is answered as Pipeboard answers one: its JSON as text, and the
    same text again as the structured content's `result`.
    """

    def __init__(self) -> None:
        self.users: dict[str, str] = {}
        self.links: list[dict[str, Any]] = []
        self.accounts: dict[tuple[str, str], Any] = {}
        self.tools = {"meta": META_TOOLS, "google": [{"name": "list_google_ads_customers"}, {"name": "execute_gaql"}]}
        self.calls: list[tuple[str, str, str, dict[str, Any]]] = []
        self.requests: list[httpx.Request] = []
        self.refusing: tuple[int, Any] | None = None
        self.sse = False
        self.sessions = 0

    def answer(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        assert request.url.host in HOSTS and request.url.scheme == "https", "only Pipeboard's own hosts are requested"
        assert request.headers["authorization"] == f"Bearer {KEY}", "the partner key goes with every request"
        if self.refusing is not None:
            (status, body), self.refusing = self.refusing, None
            return httpx.Response(status, text=body) if isinstance(body, str) else httpx.Response(status, json=body)
        sent = json.loads(request.content)
        if request.url.host == "pipeboard.co":
            return self.partner(request.url.path, sent)
        platform = "meta" if request.url.host.startswith("meta") else "google"
        return self.mcp(platform, request, sent)

    def partner(self, path: str, sent: dict[str, Any]) -> httpx.Response:
        if path == "/api/v1/partners/users":
            external = sent["external_user_id"]
            created = external not in self.users
            if created:
                self.users[external] = f"pbu_{len(self.users) + 1}"
            return httpx.Response(201 if created else 200, json={
                "user_id": self.users[external], "external_user_id": external, "created": created, "display_name": None,
            })
        if path == "/api/v1/partners/oauth/start":
            assert sent["user_id"] in self.users.values(), "a link is asked for once the user is made"
            self.links.append(sent)
            return httpx.Response(200, json={"oauth_url": SIGN_IN[sent["platform"]]})
        raise AssertionError(f"Pipeboard was asked for {path}")

    def mcp(self, platform: str, request: httpx.Request, sent: dict[str, Any]) -> httpx.Response:
        assert request.url.path == "/"
        user = request.headers["x-partner-user-id"]
        method = sent["method"]
        if method == "initialize":
            self.sessions += 1
            return self.reply(sent, {"protocolVersion": pipeboard.PROTOCOL_VERSION, "capabilities": {"tools": {}}},
                              {"mcp-session-id": f"s-{self.sessions}"})
        assert request.headers["mcp-session-id"] == f"s-{self.sessions}", "a request carries its session"
        if method == "notifications/initialized":
            return httpx.Response(202)
        if method == "tools/list":
            return self.reply(sent, {"tools": self.tools[platform]})
        assert method == "tools/call"
        name, arguments = sent["params"]["name"], sent["params"]["arguments"]
        if name == pipeboard.ACCOUNT_TOOLS[platform]:
            listed = self.accounts.get((user, platform))
            if listed is None:
                return self.reply(sent, {"content": [{"type": "text", "text": "No account authorized."}], "isError": True})
            text = json.dumps(listed)
            return self.reply(sent, {"content": [{"type": "text", "text": text}], "structuredContent": {"result": text}, "isError": False})
        if name == "nonexistent":
            return self.reply(sent, None, error={"code": -32602, "message": "Unknown tool: nonexistent"})
        self.calls.append((platform, user, name, arguments))
        return self.reply(sent, {"content": [{"type": "text", "text": f"{name} ran"}, {"type": "image", "data": "x"}],
                                 "isError": name == "create_campaign" and not arguments})

    def reply(self, sent: dict[str, Any], result: Any, headers: dict[str, str] | None = None,
              error: dict[str, Any] | None = None) -> httpx.Response:
        message = {"jsonrpc": "2.0", "id": sent["id"], **({"error": error} if error else {"result": result})}
        if self.sse:
            body = f"event: message\ndata: {json.dumps(message)}\n\n"
            return httpx.Response(200, text=body, headers={"content-type": "text/event-stream", **(headers or {})})
        return httpx.Response(200, json=message, headers=headers or {})


@pytest.fixture
def ads(studio: SimpleNamespace) -> SimpleNamespace:
    """The studio, with Pipeboard's partner key, ads for every account, and Pipeboard answering as its fake does."""
    fake = FakePipeboard()
    studio.sessions.config = replace(studio.sessions.config, pipeboard_key=KEY, ads_for="everyone")
    studio.sessions.pipeboard = pipeboard.Pipeboard(KEY, httpx.MockTransport(fake.answer))
    studio.pipeboard = fake
    return studio


def base(project_id: str) -> str:
    """Where a project's ad accounts are reached."""
    return f"/v1/projects/{project_id}/ads"


def connect(studio: SimpleNamespace, project_id: str, platform: str, return_to: str = f"{SITE}/app/?p=1",
            token: str = "alice-token") -> httpx.Response:
    return studio.client.post(f"{base(project_id)}/{platform}/connect", headers=auth(token), json={"return_to": return_to})


def sync(studio: SimpleNamespace, project_id: str, token: str = "alice-token", platform: str | None = None) -> httpx.Response:
    """Sync a project's ad accounts: quietly, or, with a platform, as the page does once the person connected it."""
    body = {} if platform is None else {"json": {"platform": platform}}
    return studio.client.post(f"{base(project_id)}/sync", headers=auth(token), **body)


def asked(studio: SimpleNamespace) -> list[str]:
    """The platforms whose accounts Pipeboard was asked to list, in order, and forget them."""
    hosts = [one.url.host for one in studio.pipeboard.requests if b'"tools/call"' in one.content]
    studio.pipeboard.requests.clear()
    return ["meta" if host.startswith("meta") else "google" for host in hosts]


def listed(studio: SimpleNamespace, project_id: str, token: str = "alice-token") -> list[dict[str, Any]]:
    response = studio.client.get(base(project_id), headers=auth(token))
    assert response.status_code == 200, response.text
    return response.json()["ads"]


def connected(studio: SimpleNamespace, project_id: str, platform: str, accounts: Any) -> list[dict[str, Any]]:
    """Connect a platform as the person would: the link, their sign-in there, and the sync that finishes it."""
    assert connect(studio, project_id, platform).status_code == 200
    user = studio.pipeboard.users[pipeboard.user_name(project_id)]
    studio.pipeboard.accounts[(user, platform)] = accounts
    synced = sync(studio, project_id, platform=platform)
    assert synced.status_code == 200, synced.text
    return synced.json()["ads"]


def test_health_offers_meta_and_google_ads_only_where_the_deployment_has_a_pipeboard_key():
    through = {"meta": ["pipeboard"], "google": ["pipeboard"]}
    for settings, ways in ((config(), {}), (config(pipeboard_key=KEY), through), (config(supabase_url="", pipeboard_key=KEY), {})):
        sessions = Sessions(settings, CATALOG, FakeStore(), FakeLauncher(), InlineJobs())
        with TestClient(create_app(sessions, settings, CATALOG)) as client:
            assert client.get("/v1/health").json()["ads"] == ways


def test_the_catalog_lists_meta_ads_and_google_ads():
    assert [(one["id"], one["status"]) for one in CATALOG.data["ads"]] == [("meta", "available"), ("google", "available")]


def test_connecting_makes_the_projects_pipeboard_user_once_and_returns_the_platforms_sign_in_link(ads):
    film = new_project(ads.client)["id"]
    first = connect(ads, film, "meta")
    assert first.status_code == 200, first.text
    assert first.json() == {"url": SIGN_IN["facebook"]}
    assert ads.pipeboard.users == {f"moody-{film}": "pbu_1"}
    (link,) = ads.pipeboard.links
    assert link["user_id"] == "pbu_1" and link["platform"] == "facebook"
    back = urlsplit(link[pipeboard.RETURN_FIELD])
    assert link[pipeboard.RETURN_FIELD].startswith(f"{SITE}/app/") and parse_qs(back.query) == {
        "p": ["1"], "ads": ["returned"], "platform": ["meta"]
    }
    users = [one for one in ads.pipeboard.requests if one.url.path.endswith("/users")]
    assert connect(ads, film, "google").status_code == 200
    assert ads.pipeboard.links[-1]["platform"] == "google"
    assert [one for one in ads.pipeboard.requests if one.url.path.endswith("/users")] == users, "the user is made once"
    assert listed(ads, film) == [], "nothing is kept until the platform is read"


def test_provisioning_a_user_pipeboard_has_already_takes_the_one_it_names():
    fake = FakePipeboard()
    client = pipeboard.Pipeboard(KEY, httpx.MockTransport(fake.answer))
    assert client.ensure_user("moody-1") == client.ensure_user("moody-1") == "pbu_1"
    fake.refusing = (200, {"external_user_id": "moody-1", "created": False})
    with pytest.raises(pipeboard.PipeboardError) as unnamed:
        client.ensure_user("moody-1")
    assert unnamed.value.status == 502


def test_connecting_is_refused_for_a_platform_not_offered_a_page_off_the_site_a_project_not_the_persons_or_no_key(ads):
    film = new_project(ads.client)["id"]
    for refused, status in (
        (connect(ads, film, "tiktok"), 400),
        (connect(ads, film, "meta", "https://evil.example/"), 400),
        (connect(ads, film, "meta", token="bob-token"), 404),
    ):
        assert refused.status_code == status, refused.text
    assert ads.pipeboard.requests == [], "nothing is asked of Pipeboard for a refused connect"
    ads.sessions.config = replace(ads.sessions.config, pipeboard_key="")
    off = connect(ads, film, "google")
    assert off.status_code == 503 and "Ads are not switched on" in off.json()["detail"] and ads.pipeboard.requests == []


def test_sync_adds_updates_and_forgets_the_projects_ad_accounts_and_never_another_projects(ads):
    client, fake = ads.client, ads.pipeboard
    film, other = new_project(client)["id"], new_project(client)["id"]
    elsewhere = connected(ads, other, "meta", {"data": [{"id": "act_9", "name": "Other", "currency": "EUR"}]})

    found = connected(ads, film, "meta", [{"account_id": "act_1", "name": "Mara  Films", "currency": "usd"},
                                          {"id": "act_2", "account_name": "Shop"}])
    first = found[0]
    assert first == {
        "id": first["id"], "platform": "meta", "external_id": "act_1", "name": "Mara Films", "currency": "USD",
        "via": "pipeboard", "needs_reconnect": False, "connected_at": first["connected_at"],
    }
    assert [(one["external_id"], one["name"], one["currency"]) for one in found] == [("act_1", "Mara Films", "USD"), ("act_2", "Shop", "")]
    google = connected(ads, film, "google", {"customers": [{"resourceName": "x", "customer_id": "customers/123",
                                                            "descriptive_name": "Search", "currency_code": "GBP"}]})
    assert [(one["platform"], one["external_id"], one["currency"]) for one in google][-1] == ("google", "123", "GBP")

    user = fake.users[f"moody-{film}"]
    fake.accounts[(user, "meta")] = [{"id": "act_1", "name": "Renamed", "currency": "USD"}, {"id": "act_3", "name": "New"}]
    now = {one["external_id"]: one for one in sync(ads, film).json()["ads"]}
    assert set(now) == {"act_1", "act_3", "123"}, "an account no longer listed is forgotten"
    assert now["act_1"]["id"] == first["id"] and now["act_1"]["name"] == "Renamed"

    del fake.accounts[(user, "google")]
    lapsed = {one["external_id"]: one for one in sync(ads, film).json()["ads"]}
    assert lapsed["123"]["needs_reconnect"] is True and lapsed["act_1"]["needs_reconnect"] is False, (
        "a listing the server answers as an error keeps the rows, marked for reconnecting"
    )
    fake.accounts[(user, "google")] = {"customers": [{"customer_id": "123", "descriptive_name": "Search", "currency_code": "GBP"}]}
    assert {one["external_id"]: one["needs_reconnect"] for one in sync(ads, film).json()["ads"]}["123"] is False
    assert listed(ads, other) == elsewhere, "another project's ad accounts are its own"

    requests = len(fake.requests)
    listed(ads, film)
    assert len(fake.requests) == requests, "listing reads the database alone"
    assert sync(ads, film, "bob-token").status_code == 404


def test_a_real_listing_of_metas_connects_the_account_it_names_once(ads):
    film = new_project(ads.client)["id"]
    account = {"id": "act_123", "account_id": "123", "account_status": 1, "currency": "USD", "name": "Moody Tools",
               "account_status_label": "ACTIVE"}
    (found,) = connected(ads, film, "meta", {
        "summary": {"total_accounts": 1, "total_connections": 1},
        "connections": [{"connection_id": "c-1", "facebook_user_name": "Moody Tools", "accounts": [account]}],
        "data": [account],
    })
    assert (found["external_id"], found["name"], found["currency"], found["needs_reconnect"]) == ("act_123", "Moody Tools", "USD", False)


@pytest.mark.parametrize("result", [
    {"structuredContent": {"result": '[{"id": "act_1"}]'}},
    {"structuredContent": {"result": [{"id": "act_1"}]}},
    {"structuredContent": {"data": [{"id": "act_1"}]}},
    {"content": [{"type": "text", "text": '{"data": [{"id": "act_1"}]}'}]},
], ids=["wrapped text", "wrapped list", "structured", "text alone"])
def test_a_listing_is_read_however_its_server_carries_it(result):
    def answer(request: httpx.Request) -> httpx.Response:
        sent = json.loads(request.content)
        return httpx.Response(200, json={"jsonrpc": "2.0", "id": sent.get("id"), "result": result})

    (account,) = pipeboard.Pipeboard(KEY, httpx.MockTransport(answer)).accounts("pbu_1", "meta")
    assert account.external_id == "act_1"


def test_a_sync_after_connecting_asks_that_platform_alone_and_a_quiet_one_only_platforms_with_accounts(ads):
    film = new_project(ads.client)["id"]
    connected(ads, film, "meta", [{"id": "act_1", "name": "One"}])
    assert asked(ads) == ["meta"], "the platform connected"
    assert sync(ads, film).status_code == 200 and asked(ads) == ["meta"], "the one platform the project has accounts of"
    connected(ads, film, "google", [{"id": "7", "name": "Search"}])
    assert asked(ads) == ["google"]
    assert sync(ads, film).status_code == 200 and asked(ads) == ["meta", "google"]
    for account in listed(ads, film):
        assert ads.client.delete(f"{base(film)}/{account['id']}", headers=auth("alice-token")).status_code == 204
    assert sync(ads, film).json() == {"ads": []} and asked(ads) == [], "a forgotten account asks for no listing"
    refused = sync(ads, film, platform="tiktok")
    assert refused.status_code == 400 and asked(ads) == []


def test_an_answer_that_is_no_listing_is_refused_with_what_it_said_and_forgets_nothing(ads):
    film = new_project(ads.client)["id"]
    connected(ads, film, "meta", [{"id": "act_1", "name": "One"}])
    user = ads.pipeboard.users[f"moody-{film}"]
    for answer, words in ((({"error": "weekly_limit", "message": "Out of commands."}), "Out of commands."), ("No accounts yet.", "No accounts yet.")):
        ads.pipeboard.accounts[(user, "meta")] = answer
        refused = sync(ads, film, platform="meta")
        assert refused.status_code == 502 and words in refused.json()["detail"], refused.text
    assert [one["external_id"] for one in listed(ads, film)] == ["act_1"]


def test_sync_lists_alone_for_a_project_with_no_pipeboard_user_or_with_ads_off(ads):
    film = new_project(ads.client)["id"]
    assert sync(ads, film).json() == {"ads": []} and ads.pipeboard.requests == []
    connected(ads, film, "meta", [{"id": "act_1", "name": "One"}])
    ads.sessions.config = replace(ads.sessions.config, pipeboard_key="")
    requests = len(ads.pipeboard.requests)
    assert len(sync(ads, film).json()["ads"]) == 1 and len(ads.pipeboard.requests) == requests


def test_a_project_keeps_at_most_its_limit_of_ad_accounts(ads):
    film = new_project(ads.client)["id"]
    many = [{"id": f"act_{index}", "name": f"Account {index}"} for index in range(MAX_AD_ACCOUNTS + 5)]
    assert len(connected(ads, film, "meta", many)) == MAX_AD_ACCOUNTS
    refused = connect(ads, film, "google")
    assert refused.status_code == 409 and str(MAX_AD_ACCOUNTS) in refused.json()["detail"]
    assert connect(ads, film, "meta").status_code == 200, "a platform connected already may be connected again"


def test_pipeboards_refusals_are_plain_and_never_carry_the_key(ads):
    film = new_project(ads.client)["id"]
    for refusal, status, words in (
        ((401, {"error": "Missing or invalid Authorization header. Expected: Bearer <partner_api_key>"}), 502, "PIPEBOARD_PARTNER_KEY"),
        ((403, {"error": "api_slot_purchase_not_enabled", "message": "Slots are bought in the portal."}), 502, "Slots are bought in the portal."),
        ((429, {"error": "slow down"}), 429, "Try again"),
        ((500, f"<html>key {KEY} failed</html>"), 502, "Pipeboard refused"),
        ((400, {"error": f"bad request for {KEY}"}), 400, "[key]"),
    ):
        ads.pipeboard.refusing = refusal
        refused = connect(ads, film, "meta")
        assert refused.status_code == status and words in refused.json()["detail"], refused.text
        assert KEY not in refused.text
        assert status == 502 and refusal[0] == 401 or "PIPEBOARD_PARTNER_KEY" not in refused.text, "only a 401 is the key"


def test_an_mcp_servers_refusal_of_the_key_is_said_as_the_key_and_leaves_the_accounts_as_they_are(ads):
    film = new_project(ads.client)["id"]
    kept = connected(ads, film, "meta", [{"id": "act_1", "name": "One"}])
    refusal = (401, {"error": "invalid_token", "error_description": "The token is expired."})
    ads.pipeboard.refusing = refusal
    refused = sync(ads, film)
    assert refused.status_code == 502 and "PIPEBOARD_PARTNER_KEY" in refused.json()["detail"], refused.text
    assert listed(ads, film) == kept
    ads.pipeboard.refusing = refusal
    with pytest.raises(pipeboard.PipeboardError) as said:
        ads.sessions.pipeboard.accounts("pbu_1", "meta")
    assert (said.value.status, said.value.code, said.value.message) == (401, "invalid_token", "The token is expired.")


def test_a_refusal_keeps_pipeboards_code_apart_from_its_sentence():
    fake = FakePipeboard()
    client = pipeboard.Pipeboard(KEY, httpx.MockTransport(fake.answer))
    for body, code, message in (
        ({"error": "partner_account_slots_exceeded", "message": "No slot is left."}, "partner_account_slots_exceeded", "No slot is left."),
        ({"error": "partner_account_slots_exceeded"}, "partner_account_slots_exceeded", "partner_account_slots_exceeded"),
        ({"error": "external_user_id is required and must be a non-empty string"}, "", "external_user_id is required and must be a non-empty string"),
        ("<html>no</html>", "", "Bad Request"),
    ):
        fake.refusing = (400, body)
        with pytest.raises(pipeboard.PipeboardError) as refused:
            client.ensure_user("moody-1")
        assert (refused.value.code, refused.value.message) == (code, message)


def test_disconnecting_forgets_the_row_and_only_in_the_persons_project(ads):
    film = new_project(ads.client)["id"]
    (account,) = connected(ads, film, "meta", [{"id": "act_1", "name": "One"}])
    assert ads.client.delete(f"{base(film)}/{account['id']}", headers=auth("bob-token")).status_code == 404
    assert ads.client.delete(f"{base(film)}/not-an-id", headers=auth("alice-token")).status_code == 404
    assert ads.client.delete(f"{base(film)}/{account['id']}", headers=auth("alice-token")).status_code == 204
    assert listed(ads, film) == []
    assert ads.client.delete(f"{base(film)}/{account['id']}", headers=auth("alice-token")).status_code == 404


def test_a_forgotten_ad_account_stays_forgotten_until_its_platform_is_connected_again(ads):
    film = new_project(ads.client)["id"]
    one, two = connected(ads, film, "meta", [{"id": "act_1", "name": "One", "currency": "USD"}, {"id": "act_2", "name": "Two"}])
    assert ads.client.delete(f"{base(film)}/{one['id']}", headers=auth("alice-token")).status_code == 204
    assert sync(ads, film).json()["ads"] == [two], "Pipeboard still lists it, and a quiet sync leaves it forgotten"
    assert [account["external_id"] for account in ads.sessions.ad_accounts(ALICE, film)] == ["act_2"]
    assert ads.sessions.ads_forgotten(ALICE, film, "meta") == ["act_1"] and ads.sessions.ads_forgotten(ALICE, film, "google") == []
    row = next(row for row in ads.store.tables["ad_accounts"].values() if row["external_id"] == "act_1")
    assert (row["state"], row["name"], row["currency"]) == ("forgotten", "", ""), "the mark keeps the platform's id alone"

    connected(ads, film, "google", [{"id": "7", "name": "Search"}])
    assert "act_1" not in {account["external_id"] for account in listed(ads, film)}, "another platform's connecting leaves it"
    again = connected(ads, film, "meta", [{"id": "act_1", "name": "One", "currency": "USD"}, {"id": "act_2", "name": "Two"}])
    back = next(account for account in again if account["external_id"] == "act_1")
    assert (back["name"], back["currency"], back["needs_reconnect"]) == ("One", "USD", False)
    assert back["connected_at"] > one["connected_at"], "connected again, it dates from then"


def test_forgotten_ad_accounts_take_no_room_and_offer_the_agent_nothing(ads):
    film = new_project(ads.client)["id"]
    many = [{"id": f"act_{index}", "name": f"Account {index}"} for index in range(MAX_AD_ACCOUNTS)]
    for account in connected(ads, film, "meta", many):
        assert ads.client.delete(f"{base(film)}/{account['id']}", headers=auth("alice-token")).status_code == 204
    with pytest.raises(Refused) as none:
        ads.sessions.ads_tools(ALICE, film, "meta")
    assert none.value.status == 409
    assert len(connected(ads, film, "google", many)) == MAX_AD_ACCOUNTS
    assert len(connected(ads, film, "google", many)) == MAX_AD_ACCOUNTS


def test_the_agents_reach_is_refused_without_a_key_in_another_persons_project_or_with_nothing_connected(ads):
    sessions = ads.sessions
    film = new_project(ads.client)["id"]
    with pytest.raises(Refused) as none:
        sessions.ads_tools(ALICE, film, "meta")
    assert none.value.status == 409 and "Socials panel's Ads group" in none.value.message
    connected(ads, film, "meta", [{"id": "act_1", "name": "One"}])
    with pytest.raises(Refused) as google:
        sessions.ads_call(ALICE, film, "google", "execute_gaql", {})
    assert google.value.status == 409 and "Google Ads" in google.value.message
    for reach in (
        lambda: sessions.ads_tools(BOB, film, "meta"),
        lambda: sessions.ads_schema(BOB, film, "meta", "get_insights"),
        lambda: sessions.ads_call(BOB, film, "meta", "get_insights", {}),
        lambda: sessions.ads_read_only(BOB, film, "meta", "get_insights"),
        lambda: sessions.ad_accounts(BOB, film),
    ):
        with pytest.raises(Refused) as other:
            reach()
        assert other.value.status == 404
    assert ads.pipeboard.calls == []
    sessions.config = replace(sessions.config, pipeboard_key="")
    for reach in (lambda: sessions.ads_tools(ALICE, film, "meta"), lambda: sessions.ad_accounts(ALICE, film)):
        with pytest.raises(Refused) as off:
            reach()
        assert off.value.status == 503 and "not switched on" in off.value.message


def test_the_agent_lists_describes_and_calls_tools_as_the_projects_own_pipeboard_user(ads):
    sessions, fake = ads.sessions, ads.pipeboard
    film, other = new_project(ads.client)["id"], new_project(ads.client)["id"]
    connected(ads, other, "meta", [{"id": "act_9"}])
    connected(ads, film, "meta", [{"id": "act_1", "name": "One", "currency": "USD"}])
    mine = fake.users[f"moody-{film}"]

    assert [(one["platform"], one["external_id"]) for one in sessions.ad_accounts(ALICE, film)] == [("meta", "act_1")]
    tools = {one["name"]: one for one in sessions.ads_tools(ALICE, film, "meta")}
    assert tools["get_ad_accounts"]["description"] == "List ad accounts.", "one line of each description"
    assert {name: one["read_only"] for name, one in tools.items()} == {
        "get_ad_accounts": True, "get_insights": True, "create_campaign": False, "update_adset": False,
        "bulk_report": True, "get_and_pause": False,
    }, "the server's own mark decides where it gives one, else the name"
    described = sessions.ads_schema(ALICE, film, "meta", "get_insights")
    assert described["input_schema"]["properties"] == {"object_id": {"type": "string"}} and described["read_only"] is True
    assert sessions.ads_read_only(ALICE, film, "meta", "create_campaign") is False

    fake.sse = True
    ran = sessions.ads_call(ALICE, film, "meta", "get_insights", {"object_id": "act_1"})
    assert ran == {"text": "get_insights ran\n[image]", "is_error": False}
    assert fake.calls == [("meta", mine, "get_insights", {"object_id": "act_1"})], "the call is the project's own user's"
    assert sessions.ads_call(ALICE, film, "meta", "create_campaign", {})["is_error"] is True, "a tool's own failure is passed on"
    calls = [one for one in fake.requests if one.url.host == "meta-ads.mcp.pipeboard.co"]
    assert all(one.headers["x-partner-user-id"] == mine for one in calls[-6:])
    assert all(one.headers["authorization"] == f"Bearer {KEY}" for one in calls)

    for wrong, status in ((lambda: sessions.ads_schema(ALICE, film, "meta", "missing"), 404),
                          (lambda: sessions.ads_call(ALICE, film, "meta", "nonexistent", {}), 400),
                          (lambda: sessions.ads_call(ALICE, film, "meta", "../x", {}), 400),
                          (lambda: sessions.ads_call(ALICE, film, "meta", "get_insights", {"x": "y" * 70_000}), 400)):
        with pytest.raises(Refused) as refused:
            wrong()
        assert refused.value.status == status, refused.value.message


def test_a_tool_list_is_read_page_by_page_and_reused_a_while():
    fake, now = FakePipeboard(), [0.0]
    pages = [{"tools": [{"name": "get_a"}], "nextCursor": "2"}, {"tools": [{"name": "delete_b"}]}]

    def answer(request: httpx.Request) -> httpx.Response:
        sent = json.loads(request.content)
        if sent["method"] == "tools/list":
            fake.requests.append(request)
            return fake.reply(sent, pages[1] if sent["params"].get("cursor") == "2" else pages[0])
        return httpx.Response(202) if "id" not in sent else fake.reply(sent, {}, {"mcp-session-id": "s"})

    client = pipeboard.Pipeboard(KEY, httpx.MockTransport(answer), clock=lambda: now[0])
    assert [(one["name"], one["read_only"]) for one in client.tools("u", "google")] == [("get_a", True), ("delete_b", False)]
    client.tools("u", "google")
    assert len(fake.requests) == 2
    now[0] = pipeboard.TOOLS_SECONDS + 1
    client.tools("u", "google")
    assert len(fake.requests) == 4


def test_a_listing_is_read_tolerantly_since_its_shape_is_not_yet_observed():
    entries = pipeboard._entries({"ad_accounts": [{"id": "act_1"}]}) + pipeboard._entries({"results": [{"customer_id": 7}]})
    accounts = [pipeboard._account("meta", one) for one in [*entries, "junk", {"name": "no id"}]]
    assert [one.external_id if one else None for one in accounts] == ["act_1", "7", None, None]
    assert pipeboard._entries({"data": []}) == [] and pipeboard._entries({"error": "x"}) is None and pipeboard._entries(None) is None
    assert pipeboard._listing({"structuredContent": {"data": []}}) == {"data": []}
    assert pipeboard._listing({"content": [{"type": "text", "text": "not json"}]}) is None


def test_a_sign_in_link_is_an_https_address_or_none():
    for body in ({"oauth_url": "http://plain.example/"}, {"oauth_url": 1}, {}):
        client = pipeboard.Pipeboard(KEY, httpx.MockTransport(lambda request, body=body: httpx.Response(200, json=body)))
        with pytest.raises(pipeboard.PipeboardError) as unnamed:
            client.connect_url("pbu_1", "meta", f"{SITE}/app/")
        assert unnamed.value.status == 502


def test_an_answer_past_its_bound_is_refused(monkeypatch):
    monkeypatch.setattr(pipeboard, "ANSWER_MOST_BYTES", 64)
    client = pipeboard.Pipeboard(KEY, httpx.MockTransport(lambda request: httpx.Response(200, json={"user_id": "u" * 100})))
    with pytest.raises(pipeboard.PipeboardError) as heavy:
        client.ensure_user("moody-1")
    assert heavy.value.status == 502 and "too large" in heavy.value.message


@pytest.fixture
def team_ads(ads: SimpleNamespace) -> SimpleNamespace:
    """The same studio with ads kept to the team, and Alice, not Bob, on it."""
    ads.sessions.config = replace(ads.sessions.config, ads_for="team", team_emails=frozenset({ALICE.email}))
    return ads


def test_an_account_off_the_team_is_not_offered_ads_where_they_are_kept_to_the_team(studio):
    fake = FakePipeboard()
    studio.sessions.config = replace(studio.sessions.config, pipeboard_key=KEY, ads_for="team")
    studio.sessions.pipeboard = pipeboard.Pipeboard(KEY, httpx.MockTransport(fake.answer))
    film = new_project(studio.client)["id"]
    refused = connect(studio, film, "meta")
    assert refused.status_code == 503 and refused.json()["detail"] == "Ads are not switched on here yet.", refused.text
    assert fake.requests == [], "nothing is asked of Pipeboard for them"


def test_ads_kept_to_the_team_are_the_teams_until_the_deployment_says_everyone(team_ads):
    def opened() -> list[bool]:
        return [team_ads.client.get("/v1/me", headers=auth(token)).json()["ads_open"] for token in ("alice-token", "bob-token")]

    sessions = team_ads.sessions
    assert opened() == [True, False]
    film = new_project(team_ads.client)["id"]
    assert len(connected(team_ads, film, "meta", [{"id": "act_1"}])) == 1
    assert len(sessions.ads_tools(ALICE, film, "meta")) == len(META_TOOLS), "her agent reaches the platform"
    theirs = new_project(team_ads.client, token="bob-token")["id"]
    assert connect(team_ads, theirs, "meta", token="bob-token").status_code == 503
    sessions.config = replace(sessions.config, ads_for="everyone")
    assert opened() == [True, True] and connect(team_ads, theirs, "meta", token="bob-token").status_code == 200
    sessions.config = replace(sessions.config, pipeboard_key="")
    assert opened() == [False, False], "no key, no ads, whoever they are for"


def test_an_account_that_left_the_team_lists_and_forgets_its_ad_accounts_and_connects_none(team_ads):
    film = new_project(team_ads.client)["id"]
    kept = connected(team_ads, film, "meta", [{"id": "act_1", "name": "One"}, {"id": "act_2", "name": "Two"}])
    sessions = team_ads.sessions
    sessions.config = replace(sessions.config, team_emails=frozenset())
    team_ads.pipeboard.requests.clear()
    assert listed(team_ads, film) == kept and sync(team_ads, film).json()["ads"] == kept
    assert sync(team_ads, film, platform="meta").json()["ads"] == kept
    refused = connect(team_ads, film, "meta")
    assert refused.status_code == 503 and refused.json()["detail"] == "Ads are not switched on here yet."
    for reach in (
        lambda: sessions.ad_accounts(ALICE, film),
        lambda: sessions.ads_tools(ALICE, film, "meta"),
        lambda: sessions.ads_schema(ALICE, film, "meta", "get_insights"),
        lambda: sessions.ads_read_only(ALICE, film, "meta", "get_insights"),
        lambda: sessions.ads_call(ALICE, film, "meta", "get_insights", {}),
    ):
        with pytest.raises(Refused) as off:
            reach()
        assert off.value.status == 503
    assert team_ads.client.delete(f"{base(film)}/{kept[0]['id']}", headers=auth("alice-token")).status_code == 204
    assert listed(team_ads, film) == [kept[1]] and team_ads.pipeboard.requests == []


def test_who_ads_are_for_is_read_from_the_environment_and_a_word_of_neither_kind_is_refused(monkeypatch):
    import app

    monkeypatch.setattr(app, "own_address", lambda function="api": "")  # else it asks Modal
    monkeypatch.delenv("MOODY_ADS_FOR", raising=False)
    assert app.config().ads_for == "everyone"
    monkeypatch.setenv("MOODY_ADS_FOR", "team")
    assert app.config().ads_for == "team"
    monkeypatch.setenv("MOODY_ADS_FOR", "all")
    with pytest.raises(ValueError, match="MOODY_ADS_FOR is 'all'; it is team or everyone"):
        app.config()
