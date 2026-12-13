# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Meta Ads and Google Ads through Pipeboard: provisioning, connecting, syncing, disconnecting, and the agent's relay.

Pipeboard is `FakePipeboard`, reached through the real client
(`pipeboard.Pipeboard`) over a transport that answers as its Partner API and
its MCP servers are assumed to (`pipeboard.py`'s docblock), so what is checked
is the requests the control plane builds: the hosts, the partner key, the
project's own Pipeboard user on every MCP request, and what is relayed.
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
from service import MAX_AD_ACCOUNTS, Refused, Sessions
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


class FakePipeboard:
    """Pipeboard's Partner API and its two MCP servers, as `pipeboard.py` assumes they answer.

    `users` holds each external id's Pipeboard user; `accounts` each user's
    connected accounts by platform, as the listing tool answers them (a
    platform missing answers as an error); `tools` each server's list. Every
    request is kept (`requests`), every MCP tool call (`calls`), and
    `refusing` answers the next request with that status and body, once.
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
            if external in self.users:
                return httpx.Response(409, json={"error": "exists", "user": {"user_id": self.users[external]}})
            self.users[external] = f"pbu_{len(self.users) + 1}"
            return httpx.Response(201, json={"id": self.users[external], "external_user_id": external})
        if path == "/api/v1/partners/oauth/start":
            assert sent["user_id"] in self.users.values(), "a link is asked for once the user is made"
            self.links.append(sent)
            return httpx.Response(200, json={"data": {"authorization_url": f"https://pipeboard.co/connect/{sent['platform']}?t=1"}})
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
            return self.reply(sent, {"content": [{"type": "text", "text": json.dumps(listed)}]})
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
    """The studio, with Pipeboard's partner key and Pipeboard answering as its fake does."""
    fake = FakePipeboard()
    studio.sessions.config = replace(studio.sessions.config, pipeboard_key=KEY)
    studio.sessions.pipeboard = pipeboard.Pipeboard(KEY, httpx.MockTransport(fake.answer))
    studio.pipeboard = fake
    return studio


def base(project_id: str) -> str:
    """Where a project's ad accounts are reached."""
    return f"/v1/projects/{project_id}/ads"


def connect(studio: SimpleNamespace, project_id: str, platform: str, return_to: str = f"{SITE}/app/?p=1",
            token: str = "alice-token") -> httpx.Response:
    return studio.client.post(f"{base(project_id)}/{platform}/connect", headers=auth(token), json={"return_to": return_to})


def sync(studio: SimpleNamespace, project_id: str, token: str = "alice-token") -> httpx.Response:
    return studio.client.post(f"{base(project_id)}/sync", headers=auth(token))


def listed(studio: SimpleNamespace, project_id: str, token: str = "alice-token") -> list[dict[str, Any]]:
    response = studio.client.get(base(project_id), headers=auth(token))
    assert response.status_code == 200, response.text
    return response.json()["ads"]


def connected(studio: SimpleNamespace, project_id: str, platform: str, accounts: Any) -> list[dict[str, Any]]:
    """Connect a platform as the person would: the link, their sign-in there, and the sync on their return."""
    assert connect(studio, project_id, platform).status_code == 200
    user = studio.pipeboard.users[pipeboard.user_name(project_id)]
    studio.pipeboard.accounts[(user, platform)] = accounts
    synced = sync(studio, project_id)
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
    assert first.json() == {"url": "https://pipeboard.co/connect/facebook?t=1"}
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
    assert listed(ads, film) == [], "nothing is kept until the platform is read on the person's return"


def test_provisioning_a_user_pipeboard_has_already_takes_the_one_it_names():
    fake = FakePipeboard()
    client = pipeboard.Pipeboard(KEY, httpx.MockTransport(fake.answer))
    assert client.ensure_user("moody-1") == client.ensure_user("moody-1") == "pbu_1"
    fake.refusing = (409, {"error": "exists"})
    with pytest.raises(pipeboard.PipeboardError) as unnamed:
        client.ensure_user("moody-1")
    assert unnamed.value.status == 409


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
        ((401, {"message": "Invalid partner key"}), 502, "PIPEBOARD_PARTNER_KEY"),
        ((429, {"error": "slow down"}), 429, "Try again"),
        ((500, f"<html>key {KEY} failed</html>"), 502, "Pipeboard refused"),
        ((400, {"detail": f"bad request for {KEY}"}), 400, "[key]"),
    ):
        ads.pipeboard.refusing = refusal
        refused = connect(ads, film, "meta")
        assert refused.status_code == status and words in refused.json()["detail"], refused.text
        assert KEY not in refused.text


def test_disconnecting_forgets_the_row_and_only_in_the_persons_project(ads):
    film = new_project(ads.client)["id"]
    (account,) = connected(ads, film, "meta", [{"id": "act_1", "name": "One"}])
    assert ads.client.delete(f"{base(film)}/{account['id']}", headers=auth("bob-token")).status_code == 404
    assert ads.client.delete(f"{base(film)}/not-an-id", headers=auth("alice-token")).status_code == 404
    assert ads.client.delete(f"{base(film)}/{account['id']}", headers=auth("alice-token")).status_code == 204
    assert listed(ads, film) == []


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


def test_unknown_field_names_are_read_tolerantly():
    assert pipeboard._user_id({"pipeboard_user_id": "u1"}) == "u1"
    assert pipeboard._user_id({"data": {"user_id": 42}}) == "42"
    assert pipeboard._user_id({"ok": True}) == ""
    for body in ({"url": "https://a"}, {"auth_url": "https://a"}, {"oauth_url": "https://a"}, {"data": {"authorization_url": "https://a"}}):
        assert pipeboard._link(body) == "https://a"
    assert pipeboard._link({"url": "http://plain"}) == "", "a link is an https address"
    entries = pipeboard._entries({"ad_accounts": [{"id": "act_1"}]}) + pipeboard._entries({"results": [{"customer_id": 7}]})
    accounts = [pipeboard._account("meta", one) for one in [*entries, "junk", {"name": "no id"}]]
    assert [one.external_id if one else None for one in accounts] == ["act_1", "7", None, None]
    assert pipeboard._listing({"structuredContent": {"data": []}}) == {"data": []}
    assert pipeboard._listing({"content": [{"type": "text", "text": "not json"}]}) is None


def test_an_answer_past_its_bound_is_refused(monkeypatch):
    monkeypatch.setattr(pipeboard, "ANSWER_MOST_BYTES", 64)
    client = pipeboard.Pipeboard(KEY, httpx.MockTransport(lambda request: httpx.Response(200, json={"id": "u" * 100})))
    with pytest.raises(pipeboard.PipeboardError) as heavy:
        client.ensure_user("moody-1")
    assert heavy.value.status == 502 and "too large" in heavy.value.message
