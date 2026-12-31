# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Pipeboard: the service through which a project reads and manages its Meta Ads and Google Ads accounts.

Pipeboard's Partner API holds the ad platforms' sign-ins and serves an MCP
server per platform that acts with them; the control plane reaches both with
the deployment's partner key (`Authorization: Bearer`), which never leaves the
control plane. Each Moody project is one Pipeboard *user*, made the first
time the project connects an ad account (`Pipeboard.ensure_user`) under an
external id named from the project's id (`user_name`), so the accounts signed
in to through it are that project's alone, and nothing the page or the model
writes names another user: every MCP request carries the project's own
Pipeboard user id (`X-Partner-User-Id`), which the control plane keeps and
never takes from a caller.

A person connects an account on the platform's own sign-in page, whose link
Pipeboard makes for one user and one platform (`Pipeboard.connect_url`).
What is connected is read through the platform's MCP server
(`Pipeboard.accounts`), by its own listing tool (`ACCOUNT_TOOLS`). The agent
reaches the rest of the server's tools as they are (`Pipeboard.tools`,
`Pipeboard.schema`, `Pipeboard.call`); a tool is read-only (`read_only`) where
the server marks it so, or where its name starts with one of `READ_PREFIXES`
and the server does not mark it as one that writes.

The MCP servers speak MCP's streamable HTTP transport, which is JSON-RPC over
POST: each operation opens a session (`initialize`, then
`notifications/initialized`), carries the session id the server gave
(`Mcp-Session-Id`) on its request, and reads the answer as JSON or as a
server-sent event stream. It is plain JSON-RPC over httpx rather than the
`mcp` package's client, whose transport is asynchronous: these calls are made
from synchronous code (the API's routes run in its thread pool, the agent's
tools in its worker), and a blocking client keeps them off any event loop.
Every request goes to one of the fixed hosts below (`API_URL`, `MCP_URLS`),
never to an address from a client or an answer; redirects are not followed;
each request is bounded in time (`REQUEST_SECONDS`, `CALL_SECONDS`) and each
answer in size (`ANSWER_MOST_BYTES`).

What the Partner API does, as it answers:

- `POST /api/v1/partners/users` with `external_user_id` is answered with the
  user's `user_id`, 201 where it was made and 200 with `created: false` where
  Pipeboard had it already, so asking twice is harmless. The control plane
  keeps the id (`ad_profiles`) and asks once per project.
- `POST /api/v1/partners/oauth/start` with `user_id` and `platform`
  (`PLATFORMS`) is answered with `oauth_url`, the platform's own sign-in page,
  which returns to Pipeboard's callback. The page to come back to is sent as
  `RETURN_FIELD`: Pipeboard takes it without a word and the link does not show
  it, but it costs nothing, and it is the only thing that could bring the
  person back to the page they left. Nothing depends on it: the page they left
  waits for them and syncs (STUDIO.md, Ads).
- A user can be read and changed, never deleted, and no call disconnects an
  account: forgetting one is Moody's mark alone, and the sign-in stays at
  Pipeboard until the person revokes it on the platform.
- An error is JSON whose `error` is a sentence, or a code such as
  `partner_account_slots_exceeded` with the sentence, at times, in `message`
  (`PipeboardError.code`). A missing or refused key is a 401, from the MCP
  servers too, whose sentence is `error_description`; a 403 is a refusal of
  what was asked (`api_slot_purchase_not_enabled`), not of the key.
- A user without a paid slot is on Pipeboard's free plan, of 30 commands a
  week; a listing may count as one, so a platform is listed only where there
  is something to learn (`Sessions.sync_ads`).
- The partner key is the MCP servers' Bearer token, beside the user's id, as
  it is the Partner API's.
- Meta's server lists the accounts a user connected by `get_ad_accounts`,
  called with no arguments. The answer is an object, sent as text, and as the
  same text again under the structured content's `result` (`_listing`): `data`
  is every account, once for the user, `connections` the same accounts under
  the Facebook sign-in each came through, and `summary` counts both. An
  account has its `id` (`act_<digits>`), `name`, `currency`, and
  `account_status_label`.

What is not yet observed, where this module stays tolerant or says what it was
told:

- The shape of Google's listing (`list_google_ads_customers`, called with no
  arguments), whose tool says it holds `customers`. Either platform's answer is
  read as JSON in the result's structured content or its text: a list, or an object
  holding one under `data`, `accounts`, `ad_accounts`, `customers`, or
  `results`; each entry's id is its `id`, `account_id`, `customer_id`, or
  `external_id` (a Google `customers/<id>` resource name is cut to its id),
  its name `name`, `descriptive_name`, or `account_name`, and its currency
  `currency` or `currency_code` (`_account`). An answer with no list in it is
  refused with what it said, never read as an empty list, which would forget
  every account. One the tool marks as an error (`isError`) is taken to mean
  nothing of the platform is connected, or no longer is (`NotConnected`).
- What a rate limit or the weekly command limit looks like; a 429 is taken as
  the former.
- Where the person lands once they signed in.
"""

from __future__ import annotations

import json
import re
import time
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

import httpx

# Pipeboard's Partner API, and the MCP server of each platform Moody connects through it, by Moody's id of the
# platform: the only addresses this module requests
API_URL = "https://pipeboard.co/api/v1/partners"
MCP_URLS = {"meta": "https://meta-ads.mcp.pipeboard.co/", "google": "https://google-ads.mcp.pipeboard.co/"}
# Each platform by Moody's id, as Pipeboard's `oauth/start` names it, and as a person reads it
PLATFORMS = {"meta": "facebook", "google": "google"}
TITLES = {"meta": "Meta Ads", "google": "Google Ads"}
# How an ad account is connected, as the database's `ad_accounts.via` takes it
VIA = "pipeboard"
# The prefix of a project's external user id at Pipeboard, before the project's id
USER_PREFIX = "moody-"
# The field of `oauth/start` that carries the page to return the person to, which Pipeboard is not seen to use (above)
RETURN_FIELD = "redirect_url"
# The tool of each platform's MCP server that lists the ad accounts its user connected
ACCOUNT_TOOLS = {"meta": "get_ad_accounts", "google": "list_google_ads_customers"}
# The beginnings of a tool's name that read and change nothing, where the server does not mark it either way
READ_PREFIXES = ("get_", "list_", "search_", "describe_")
# What a tool's name may be, which is also what is safe to send
TOOL_NAME = re.compile(r"[A-Za-z0-9_.-]{1,128}")
# What an error's code looks like, where `error` is one rather than a sentence
ERROR_CODE = re.compile(r"[a-z0-9]+(?:_[a-z0-9]+)+")
# The MCP revision this client speaks
PROTOCOL_VERSION = "2025-06-18"
# How long a request of the Partner API or a listing may take, and a tool's call, which reads reports
REQUEST_SECONDS = 30.0
CALL_SECONDS = 120.0
# The most one answer may weigh before it is refused, and the most of a tool's text that is passed on
ANSWER_MOST_BYTES = 4 * 1024 * 1024
TEXT_MOST = 100_000
# The most pages of a server's tool list read, the longest description kept of a tool, and how long a list is reused
TOOL_PAGES_MOST = 10
DESCRIPTION_MOST = 300
TOOLS_SECONDS = 300.0
# The longest ad account name, id, and currency kept, as the database takes them
NAME_MOST = 200
EXTERNAL_ID_MOST = 100
CURRENCY_MOST = 8


class PipeboardError(Exception):
    """A request Pipeboard refused or did not answer as it should: its status, what it said, and its code where it gave one."""

    def __init__(self, status: int, message: str, code: str = "") -> None:
        super().__init__(message)
        self.status = status
        self.message = message
        self.code = code


class NotConnected(PipeboardError):
    """A listing of a platform's accounts its server answered as an error: nothing of the platform is connected."""


@dataclass(frozen=True)
class AdAccount:
    """One ad account connected for a Pipeboard user: the platform's own id of it, its name, and its currency."""

    platform: str
    external_id: str
    name: str
    currency: str


def user_name(project_id: str) -> str:
    """The external id of a project's Pipeboard user: the project's id behind `USER_PREFIX`."""
    return f"{USER_PREFIX}{project_id}"


def read_only(tool: dict[str, Any]) -> bool:
    """Whether an MCP tool, as its server lists it, reads and changes nothing.

    The server's own `readOnlyHint` decides where it gives one; otherwise
    the name does, by `READ_PREFIXES`.
    """
    annotations = tool.get("annotations")
    hint = annotations.get("readOnlyHint") if isinstance(annotations, dict) else None
    if isinstance(hint, bool):
        return hint
    name = tool.get("name")
    return isinstance(name, str) and name.startswith(READ_PREFIXES)


def _first(found: dict[str, Any], keys: tuple[str, ...]) -> str:
    """The first of the keys whose value is a non-empty string or a number, as a string; empty where none is."""
    for key in keys:
        value = found.get(key)
        if isinstance(value, bool):
            continue
        if isinstance(value, (str, int)) and str(value).strip():
            return str(value).strip()
    return ""


def _told(found: Any) -> tuple[str, str]:
    """What an error's JSON says, as its sentence and its code, each empty where it gives none (the module's docblock).

    An `error` that is an object is JSON-RPC's, as an MCP server answers a
    message it cannot take, and its `message` is the sentence.
    """
    if not isinstance(found, dict):
        return "", ""
    error = found.get("error")
    if isinstance(error, dict):
        return _first(error, ("message",)), ""
    said = _first(found, ("message", "error_description", "error"))
    return said, error if isinstance(error, str) and ERROR_CODE.fullmatch(error) else ""


def _account(platform: str, found: Any) -> AdAccount | None:
    """An ad account from an entry of a listing (the module's docblock); nothing for an entry that names none."""
    if not isinstance(found, dict):
        return None
    external_id = _first(found, ("id", "account_id", "customer_id", "external_id")).removeprefix("customers/")
    if not external_id or len(external_id) > EXTERNAL_ID_MOST:
        return None
    name = " ".join(_first(found, ("name", "descriptive_name", "account_name")).split())
    currency = _first(found, ("currency", "currency_code")).upper()
    return AdAccount(platform, external_id, name[:NAME_MOST], currency if len(currency) <= CURRENCY_MOST else "")


def _entries(found: Any) -> list[Any] | None:
    """The entries of a listing's JSON: the list itself, or the one an object holds (the module's docblock); else nothing."""
    if isinstance(found, list):
        return found
    if isinstance(found, dict):
        for key in ("data", "accounts", "ad_accounts", "customers", "results"):
            if isinstance(found.get(key), list):
                return found[key]
    return None


def _text(result: dict[str, Any]) -> str:
    """The text of a tool's result, its items one after another; an item that is not text is named for its kind."""
    content = result.get("content")
    parts = []
    for item in content if isinstance(content, list) else []:
        if isinstance(item, dict) and item.get("type") == "text" and isinstance(item.get("text"), str):
            parts.append(item["text"])
        elif isinstance(item, dict):
            parts.append(f"[{item.get('type') or 'content'}]")
    return "\n".join(parts)


def _listing(result: dict[str, Any]) -> Any:
    """The JSON a listing tool answered: its structured content, else its text read as JSON; nothing where neither is.

    Structured content that is a `result` alone is a wrapper, since MCP takes
    only an object there: what it holds is the answer, and is read as JSON
    where it is text (the module's docblock).
    """
    structured = result.get("structuredContent")
    if isinstance(structured, dict) and structured.keys() == {"result"}:
        structured = structured["result"]
    if isinstance(structured, (dict, list)):
        return structured
    try:
        return json.loads(structured if isinstance(structured, str) else _text(result))
    except ValueError:
        return None


class Pipeboard:
    """Pipeboard's Partner API and its MCP servers, as far as a project's ad accounts reach them.

    `transport` stands in for the network and `clock` for the time a tool
    list is reused, which is how the tests answer as Pipeboard would.
    """

    def __init__(
        self, partner_key: str, transport: httpx.BaseTransport | None = None, clock: Callable[[], float] = time.monotonic
    ) -> None:
        self.http = httpx.Client(
            timeout=httpx.Timeout(REQUEST_SECONDS, connect=10.0),
            transport=transport,
            follow_redirects=False,
            headers={"Authorization": f"Bearer {partner_key}"},
        )
        self._key = partner_key
        self.clock = clock
        # Each server's tools for a user, by (platform, user id), with when they were read
        self._tools: dict[tuple[str, str], tuple[float, list[dict[str, Any]]]] = {}

    def _said(self, text: str) -> str:
        """What Pipeboard said, short, with the partner key cut out should an answer ever repeat it."""
        said = " ".join(text.split())[:500]
        return said.replace(self._key, "[key]") if self._key else said

    def _send(self, request: httpx.Request) -> tuple[httpx.Response, bytes]:
        """Send a request, and read its answer up to `ANSWER_MOST_BYTES`.

        Raises:
            PipeboardError: 502 for an answer heavier than that.
            httpx.HTTPError: Pipeboard did not answer.
        """
        response = self.http.send(request, stream=True)
        try:
            body = bytearray()
            for chunk in response.iter_bytes():
                body.extend(chunk)
                if len(body) > ANSWER_MOST_BYTES:
                    raise PipeboardError(502, "Pipeboard's answer was too large.")
            return response, bytes(body)
        finally:
            response.close()

    def _refusal(self, response: httpx.Response, body: bytes) -> PipeboardError:
        """What a refusal of Pipeboard's says, from its JSON where it gave one."""
        try:
            said, code = _told(json.loads(body))
        except ValueError:
            said, code = "", ""
        return PipeboardError(
            response.status_code, self._said(said) or response.reason_phrase or "Pipeboard refused the request.", code
        )

    def _partner(self, path: str, payload: dict[str, Any]) -> dict[str, Any]:
        """POST to the Partner API, and return the answer's JSON object.

        Raises:
            PipeboardError: Pipeboard's refusal, or 502 for an answer that is not a JSON object.
            httpx.HTTPError: Pipeboard did not answer.
        """
        response, body = self._send(self.http.build_request("POST", f"{API_URL}{path}", json=payload))
        if response.is_error:
            raise self._refusal(response, body)
        try:
            found = json.loads(body) if body else {}
        except ValueError as error:
            raise PipeboardError(502, "Pipeboard answered with something other than JSON.") from error
        if not isinstance(found, dict):
            raise PipeboardError(502, "Pipeboard answered with something other than an object.")
        return found

    def ensure_user(self, external_id: str) -> str:
        """The id of the Pipeboard user of an external id, made where Pipeboard has none yet.

        Raises:
            PipeboardError: Pipeboard's refusal, or 502 for an answer that names no user.
            httpx.HTTPError: Pipeboard did not answer.
        """
        user_id = _first(self._partner("/users", {"external_user_id": external_id}), ("user_id",))
        if not user_id:
            raise PipeboardError(502, "Pipeboard did not name the user it made.")
        return user_id

    def connect_url(self, user_id: str, platform: str, return_to: str) -> str:
        """The address of the page on which a person signs in to a platform's ad account for a Pipeboard user.

        Raises:
            PipeboardError: Pipeboard's refusal, or 502 for an answer without the address.
            httpx.HTTPError: Pipeboard did not answer.
        """
        url = self._partner(
            "/oauth/start", {"user_id": user_id, "platform": PLATFORMS[platform], RETURN_FIELD: return_to}
        ).get("oauth_url")
        if not isinstance(url, str) or not url.startswith("https://"):
            raise PipeboardError(502, "Pipeboard did not give the page to connect on.")
        return url

    def _rpc(self, url: str, headers: dict[str, str], message: dict[str, Any], seconds: float) -> tuple[httpx.Response, Any]:
        """POST one JSON-RPC message to an MCP server; its answer's response to the message, else nothing.

        Raises:
            PipeboardError: the server's refusal of the request, 502 for an answer that is no JSON-RPC response.
            httpx.HTTPError: the server did not answer.
        """
        request = self.http.build_request(
            "POST", url, json=message, timeout=httpx.Timeout(seconds, connect=10.0),
            headers={**headers, "Accept": "application/json, text/event-stream"},
        )
        response, body = self._send(request)
        if response.is_error:
            raise self._refusal(response, body)
        if "id" not in message:
            return response, None
        texts = (
            [line[5:].strip() for line in body.decode(errors="replace").splitlines() if line.startswith("data:")]
            if response.headers.get("content-type", "").startswith("text/event-stream")
            else [body.decode(errors="replace")]
        )
        for text in texts:
            try:
                found = json.loads(text)
            except ValueError:
                continue
            if isinstance(found, dict) and found.get("id") == message["id"]:
                return response, found
        raise PipeboardError(502, "Pipeboard's MCP server answered with something other than its response.")

    def _mcp(self, user_id: str, platform: str, method: str, params: dict[str, Any], seconds: float = REQUEST_SECONDS) -> dict[str, Any]:
        """Open a session on a platform's MCP server for a user, and return the result of one request in it.

        Raises:
            PipeboardError: the server's refusal, its JSON-RPC error (400 for a request it says is wrong, else 502),
                or 502 for a result that is not an object.
            httpx.HTTPError: the server did not answer.
        """
        url = MCP_URLS[platform]
        headers = {"X-Partner-User-Id": user_id}
        opened, _ = self._rpc(
            url,
            headers,
            {"jsonrpc": "2.0", "id": 0, "method": "initialize", "params": {
                "protocolVersion": PROTOCOL_VERSION, "capabilities": {}, "clientInfo": {"name": "moody", "version": "1"},
            }},
            REQUEST_SECONDS,
        )
        session = opened.headers.get("mcp-session-id")
        if session:
            headers["Mcp-Session-Id"] = session
        headers["MCP-Protocol-Version"] = PROTOCOL_VERSION
        self._rpc(url, headers, {"jsonrpc": "2.0", "method": "notifications/initialized"}, REQUEST_SECONDS)
        _, answer = self._rpc(url, headers, {"jsonrpc": "2.0", "id": 1, "method": method, "params": params}, seconds)
        error = answer.get("error")
        if isinstance(error, dict):
            code = error.get("code")
            said = self._said(str(error.get("message") or "")) or "Pipeboard's MCP server refused the request."
            raise PipeboardError(400 if code in (-32602, -32601) else 502, said)
        result = answer.get("result")
        if not isinstance(result, dict):
            raise PipeboardError(502, "Pipeboard's MCP server gave no result.")
        return result

    def accounts(self, user_id: str, platform: str) -> list[AdAccount]:
        """The ad accounts a user connected on a platform, by the platform's listing tool, each once.

        Raises:
            NotConnected: the tool answered as an error, which is taken as nothing of the platform connected.
            PipeboardError: 502 for an answer that holds no list, with what it said, and as `_mcp` does.
            httpx.HTTPError: Pipeboard did not answer.
        """
        result = self._mcp(user_id, platform, "tools/call", {"name": ACCOUNT_TOOLS[platform], "arguments": {}})
        if result.get("isError") is True:
            raise NotConnected(409, self._said(_text(result)) or f"No {TITLES[platform]} account is connected.")
        listing = _listing(result)
        entries = _entries(listing)
        if entries is None:
            said, code = _told(listing)
            raise PipeboardError(502, self._said(said or _text(result)) or "It did not list the ad accounts.", code)
        found: dict[str, AdAccount] = {}
        for entry in entries:
            account = _account(platform, entry)
            if account is not None:
                found.setdefault(account.external_id, account)
        return list(found.values())

    def _listed(self, user_id: str, platform: str) -> list[dict[str, Any]]:
        """A platform server's tools for a user as it lists them, page by page up to `TOOL_PAGES_MOST`, reused a while.

        Raises:
            PipeboardError: as `_mcp` does.
            httpx.HTTPError: Pipeboard did not answer.
        """
        kept = self._tools.get((platform, user_id))
        if kept is not None and self.clock() - kept[0] < TOOLS_SECONDS:
            return kept[1]
        tools: list[dict[str, Any]] = []
        cursor: str | None = None
        for _ in range(TOOL_PAGES_MOST):
            result = self._mcp(user_id, platform, "tools/list", {"cursor": cursor} if cursor else {})
            listed = result.get("tools")
            tools += [tool for tool in listed if isinstance(tool, dict) and isinstance(tool.get("name"), str)] if isinstance(listed, list) else []
            cursor = result.get("nextCursor") if isinstance(result.get("nextCursor"), str) else None
            if not cursor:
                break
        self._tools[(platform, user_id)] = (self.clock(), tools)
        return tools

    def tools(self, user_id: str, platform: str) -> list[dict[str, Any]]:
        """A platform's tools for a user: each one's name, the first line of its description, and whether it is read-only.

        Raises:
            PipeboardError: as `_mcp` does.
            httpx.HTTPError: Pipeboard did not answer.
        """
        return [
            {
                "name": tool["name"],
                "description": next(iter(str(tool.get("description") or "").strip().splitlines()), "")[:DESCRIPTION_MOST],
                "read_only": read_only(tool),
            }
            for tool in self._listed(user_id, platform)
        ]

    def schema(self, user_id: str, platform: str, tool: str) -> dict[str, Any]:
        """One tool of a platform: its name, its whole description, what it takes, and whether it is read-only.

        Raises:
            PipeboardError: 404 where the server lists no such tool, and as `_mcp` does.
            httpx.HTTPError: Pipeboard did not answer.
        """
        found = next((one for one in self._listed(user_id, platform) if one["name"] == tool), None)
        if found is None:
            raise PipeboardError(404, f"{TITLES[platform]} has no tool {tool}.")
        schema = found.get("inputSchema")
        return {
            "name": tool,
            "description": str(found.get("description") or ""),
            "input_schema": schema if isinstance(schema, dict) else {"type": "object"},
            "read_only": read_only(found),
        }

    def call(self, user_id: str, platform: str, tool: str, arguments: dict[str, Any]) -> dict[str, Any]:
        """Run a platform's tool for a user, and return its text (up to `TEXT_MOST` characters) and whether it failed.

        Raises:
            PipeboardError: as `_mcp` does.
            httpx.HTTPError: Pipeboard did not answer.
        """
        result = self._mcp(user_id, platform, "tools/call", {"name": tool, "arguments": arguments}, CALL_SECONDS)
        text = self._said_long(_text(result))
        return {"text": text, "is_error": result.get("isError") is True}

    def _said_long(self, text: str) -> str:
        """A tool's text, up to `TEXT_MOST` characters, with the partner key cut out should it ever repeat it."""
        text = text if len(text) <= TEXT_MOST else f"{text[:TEXT_MOST]}\n[cut at {TEXT_MOST:,} characters]"
        return text.replace(self._key, "[key]") if self._key else text
