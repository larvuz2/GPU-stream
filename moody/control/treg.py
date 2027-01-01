# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""treg: thousands of outside tools behind one token, which the control plane calls for the agent.

treg (treg.to) is a catalog of external APIs, from social profiles, search and
SEO data, ads libraries, and web pages to generation models of many labs,
behind one token: treg holds each provider's key and injects it on its own
server. The agent searches the catalog by the job (`Treg.search`), reads one
tool's inputs and price (`Treg.tool`), and calls it (`Treg.call`), always
through the control plane, so the token (`TREG_TOKEN` in the deployment's
secret) is never in a prompt, a page, or an engine.

The catalog is public and read without the token. A call is `GET` or `POST
https://treg.to/call/<id>`, by the method the catalog gives the tool: its query
and path parameters go in the query string (treg fills a path's `{param}` from
it), and a JSON body as the body. Every call carries:

- `X-Treg-Route-Max-Cost`, the most the call may spend: treg refuses one whose
  reservation is over it (402 `route_max_cost`) and charges nothing;
- `X-Treg-Meta`, the person's id, the project's, and the feature, so treg's
  ledger splits the deployment's spend by them;
- an `Idempotency-Key`, so a call sent again after a lost answer is not paid
  twice.

What a call cost is treg's `X-Treg-Cost-Micro`, in millionths of a dollar. A
generation is a task: its submission answers with `X-Treg-Async` (the same
descriptor the catalog's entry holds), and that header's cost is the amount
reserved, settled when the task ends and refunded when it fails. `call` waits
for a task as treg's own client does: it asks the descriptor's status tool,
which is free, every `interval` seconds until the status is one of its
successes or failures, then reads the result at the descriptor's `path`, or
fetches it with the tool the descriptor names. A task still running when the
call's wait ends is handed back as pending, with what checks on it later.

A call can carry what treg's own client sends with `-H` and `--upload`. Extra
headers a tool's notes ask for (Fish Audio's `model`) go upstream beside
treg's, which no extra header may set or override: the token, treg's
`X-Treg-*` controls, and what the request itself decides (`GUARDED_HEADERS`)
are dropped and named (`forwardable`). Files (a voice's reference recordings)
make the call `multipart/form-data`, as `--upload` does: each input field a
form part, a list repeating its part once per item, and each file a part with
its name and media type (`Upload`), within `UPLOAD_MOST_BYTES` in all.

A refusal treg makes itself carries `X-Treg-Error`; any other error is the
provider's, relayed as it came, and neither is billed. Refusals about the
deployment's own treg account (its balance, a top-up, a daily cap) are not
passed to the model as treg wrote them, since they name the account's money:
the model is told only that treg cannot pay for the call now.

Files a result holds are fetched (`download`) only from hosts that resolve to
public addresses, at every redirect, never from an address the call itself
sent, and never past the size the library keeps. A result that gives a plain
`http://` address, as some providers' storage links are written (MiniMax's),
is asked for over HTTPS first and in the clear only where its host does not
answer that way: what the person sees is the copy the library keeps, served
from Moody's own storage, so a provider's plain link still shows, which a
browser would refuse to show on Moody's HTTPS page as it was given.
"""

from __future__ import annotations

import ipaddress
import json
import mimetypes
import socket
import time
import uuid
from collections.abc import Callable, Iterator
from dataclasses import dataclass, field
from typing import Any
from urllib.parse import urljoin, urlsplit

import httpx

BASE = "https://treg.to"
# How many tools a search lists unless asked for another number, and at most
SEARCH_LISTED = 8
SEARCH_MOST = 25
# The bounds on how often a task's status is asked, whatever its descriptor says
POLL_LEAST_SECONDS = 2.0
POLL_MOST_SECONDS = 15.0
# How many redirects a file's fetch follows, each one checked again
REDIRECTS_MOST = 3
# How many of a task's status asks in a row may fail before the task is handed back as pending
POLL_FAILURES_MOST = 3
# How much of a tool's notes and example the catalog's answers keep, so a search stays readable
NOTE_LIMIT = 240
EXAMPLE_LIMIT = 1500
# What one call may upload in all, and in how many files, as the CLI's --upload parts go to treg in one request
UPLOAD_MOST_BYTES = 64 * 1024 * 1024
UPLOAD_MOST_FILES = 16
# Headers a call's extra headers may never set, beside treg's own `X-Treg-*`: the credentials, and what the request decides
GUARDED_HEADERS = frozenset({
    "authorization", "proxy-authorization", "cookie", "host", "content-length", "content-type", "idempotency-key",
})
# treg's refusals that are about the deployment's own account, which the model is not shown as written
ACCOUNT_REFUSALS = frozenset({
    "insufficient_balance", "funds_required", "own_key_required", "platform_daily_cap_reached",
    "member_spend_cap_reached", "trial_allowance_reached", "tag_blocked", "tag_spend_cap_reached",
})

# What the catalog's data tools do, in the groups a person reads them by: an id, a name, and a line with a few
# examples. The catalog holds thousands of tools and changes daily, so its groups are described here rather than read
# from it on every look (`service.moody_capabilities`)
DATA_GROUPS = (
    ("search", "Search and SEO", "Search results, keyword volume, rankings, and backlinks."),
    ("socials", "Socials", "Profiles, posts, comments, and trends on TikTok, Instagram, YouTube, and X."),
    ("web", "Web", "Opens and reads pages, even ones that need a browser."),
    ("people", "People and companies", "A company's facts, reviews, and the people behind it."),
)


class TregRefused(Exception):
    """A call treg or its provider refused, with what to tell the model: nothing of it was charged."""

    def __init__(self, status: int, message: str) -> None:
        super().__init__(message)
        self.status = status
        self.message = message


class TooLarge(Exception):
    """A file larger than the library keeps, or uploads more than one call may send; the message says which."""


class NotFetched(Exception):
    """A result's file that was not fetched, and why: not a public HTTPS address, or its host did not hand it over."""


@dataclass
class Upload:
    """One file part of a multipart call: the form field it is sent as, its file name, its bytes, and its media type."""

    field: str
    name: str
    data: bytes
    media_type: str


def media_type_of(name: str, kind: str = "") -> str:
    """A file's media type from its name, else from the kind of media the library calls it, else bytes."""
    guessed = mimetypes.guess_type(name)[0]
    if guessed:
        return guessed
    return {"audio": "audio/mpeg", "image": "image/png", "video": "video/mp4"}.get(kind, "application/octet-stream")


def forwardable(headers: dict[str, Any] | None) -> tuple[dict[str, str], list[str]]:
    """The extra headers a call may carry upstream, and the names of those it may not, which are dropped.

    A name of treg's own (`X-Treg-*`) or in `GUARDED_HEADERS`, either case, is
    dropped, and so is one whose name or value would break the request's head
    (a line break, a colon in the name).
    """
    kept: dict[str, str] = {}
    dropped: list[str] = []
    for name, value in (headers or {}).items():
        key = str(name).strip()
        written = str(value)
        lowered = key.lower()
        if (
            not key
            or lowered.startswith("x-treg-")
            or lowered in GUARDED_HEADERS
            or any(character in key for character in "\r\n: ")
            or any(character in written for character in "\r\n")
        ):
            dropped.append(key)
            continue
        kept[key] = written
    return kept, dropped


def form_fields(given: dict[str, Any]) -> dict[str, list[str]]:
    """An input as multipart form fields, as `--upload NAME=value` sends them.

    A list repeats its field once per item (three `texts`, one per recording);
    a string goes as it is, anything else as JSON (`true`, `3`, an object), and
    a missing value (`None`) is left out.
    """
    fields: dict[str, list[str]] = {}
    for name, value in given.items():
        for item in value if isinstance(value, list) else [value]:
            if item is not None:
                fields.setdefault(name, []).append(item if isinstance(item, str) else json.dumps(item))
    return fields


@dataclass
class Called:
    """What a call answered: its body, a file where the answer is one, what it cost, and a task's state.

    `body` is the answer's JSON, or its text where it is not JSON, or `None`
    for a file (`data` and `content_type`). `cost_usd` is treg's own figure,
    `None` where treg sent none (a tool served on a key of the team's own);
    `reserved` says it is the amount held for a task that has not settled.
    `pending` is a task still running when the wait ended, with `task`, how to
    ask after it: the status tool and its input. `method` is the one the call
    went with, the catalog's for the tool.
    """

    body: Any
    cost_usd: float | None
    call_id: str
    served_by: str
    method: str = "POST"
    data: bytes | None = None
    content_type: str = ""
    reserved: bool = False
    pending: bool = False
    task: dict[str, Any] = field(default_factory=dict)
    result: Any = None


def dig(value: Any, path: str) -> Any:
    """The value at a dotted path (`task.content.url`, `output.0`), or `None` where the path leads nowhere."""
    for part in [p for p in path.split(".") if p]:
        if isinstance(value, dict):
            value = value.get(part)
        elif isinstance(value, list) and part.isdigit() and int(part) < len(value):
            value = value[int(part)]
        else:
            return None
    return value


def urls_in(value: Any) -> Iterator[str]:
    """Every web address in an answer, HTTPS or plain, in the order it holds them."""
    if isinstance(value, str):
        if value.startswith(("https://", "http://")):
            yield value
    elif isinstance(value, dict):
        for item in value.values():
            yield from urls_in(item)
    elif isinstance(value, list):
        for item in value:
            yield from urls_in(item)


def short(text: Any, limit: int = NOTE_LIMIT) -> str:
    """A note cut to `limit` characters, with an ellipsis where it was cut."""
    text = str(text or "")
    return text if len(text) <= limit else text[: limit - 1] + "…"


def price_of(cost: dict[str, Any] | None) -> dict[str, Any]:
    """What the catalog says a tool costs, kept to what a choice needs: the dollars, per what, and its note."""
    cost = cost or {}
    listed: dict[str, Any] = {"usd": cost.get("usd"), "type": cost.get("type"), "unit": cost.get("unit")}
    if cost.get("table"):
        listed["by_input"] = [{"when": row.get("when"), "usd": row.get("value")} for row in cost["table"][:8]]
    if cost.get("note"):
        listed["note"] = short(cost["note"])
    return {key: value for key, value in listed.items() if value is not None}


def inputs_of(entry: dict[str, Any], detailed: bool) -> dict[str, Any]:
    """A tool's inputs by where they go: each field's type and whether it is required, and, `detailed`, its note,
    choices, default, limits, and example."""
    given = entry.get("input") or {}
    found: dict[str, Any] = {}
    for place in ("queryParams", "pathParams", "body"):
        for name, spec in (given.get(place) or {}).items():
            if not isinstance(spec, dict):
                continue
            listed: dict[str, Any] = {"in": "body" if place == "body" else "query", "type": spec.get("type"), "required": bool(spec.get("required"))}
            if detailed:
                for key in ("enum", "default", "min", "max", "example", "properties"):
                    if key in spec:
                        listed[key] = spec[key]
                if spec.get("note"):
                    listed["note"] = short(spec["note"])
            found[name] = listed
    return found


def listed_tool(entry: dict[str, Any], detailed: bool = False) -> dict[str, Any]:
    """A catalog entry as the agent reads it: what it does, whether treg routes it among providers, its price, whether
    it is a generation task, and its inputs."""
    listed = {
        "id": entry.get("id"),
        "summary": short(entry.get("summary") or entry.get("name"), 300),
        "platform": entry.get("platform"),
        "kind": entry.get("kind"),
        "price": price_of(entry.get("cost")),
        "task": bool(entry.get("async")),
        "inputs": inputs_of(entry, detailed),
    }
    if detailed and (entry.get("input") or {}).get("note"):
        listed["input_note"] = short(entry["input"]["note"], 600)
    if entry.get("status"):
        listed["status"] = entry["status"]
    return listed


def public(host: str, resolve: Callable[..., Any]) -> bool:
    """Whether every address a host resolves to is a public one: never this machine, a private network, or a cloud's
    metadata address. A host written as an address is that address, never resolved."""
    try:
        return ipaddress.ip_address(host.strip("[]")).is_global
    except ValueError:
        pass
    try:
        addresses = {info[4][0] for info in resolve(host, 443, proto=socket.IPPROTO_TCP)}
    except OSError:
        return False
    return bool(addresses) and all(ipaddress.ip_address(address.split("%")[0]).is_global for address in addresses)


class Treg:
    """treg's catalog and its calls, with the deployment's token; `transport` and `resolve` are a test's stand-ins."""

    def __init__(
        self,
        token: str,
        transport: httpx.BaseTransport | None = None,
        base: str = BASE,
        resolve: Callable[..., Any] = socket.getaddrinfo,
    ) -> None:
        self.token = token
        self.base = base
        self.resolve = resolve
        self.http = httpx.Client(base_url=base, transport=transport, timeout=httpx.Timeout(120.0, connect=15.0))
        self.files = httpx.Client(transport=transport, timeout=httpx.Timeout(120.0, connect=15.0), follow_redirects=False)
        self.entries: dict[str, dict[str, Any]] = {}

    def search(self, query: str, limit: int = SEARCH_LISTED) -> dict[str, Any]:
        """The catalog's tools for a job, best first: each listed as `listed_tool` lists it, with how many there are.

        Raises:
            TregRefused: the catalog did not answer.
        """
        limit = max(1, min(int(limit), SEARCH_MOST))
        response = self.http.get("/catalog/search", params={"q": query, "limit": limit})
        if response.status_code >= 400:
            raise TregRefused(response.status_code, f"treg's catalog did not answer ({response.status_code}).")
        found = response.json()
        return {
            "query": query,
            "total": found.get("total"),
            "tools": [listed_tool(entry) for entry in (found.get("results") or [])[:limit]],
        }

    def entry(self, tool: str) -> dict[str, Any]:
        """A tool's catalog entry, with its example answer and its routing, read once per process.

        Raises:
            TregRefused: 404 for an id the catalog has no tool of.
        """
        if tool not in self.entries:
            response = self.http.get(f"/catalog/endpoints/{tool}")
            if response.status_code == 404:
                raise TregRefused(404, f"treg's catalog has no tool {tool!r}; find its id with treg_tools.search.")
            if response.status_code >= 400:
                raise TregRefused(response.status_code, f"treg's catalog did not answer ({response.status_code}).")
            self.entries[tool] = response.json()
        return self.entries[tool]

    def tool(self, tool: str) -> dict[str, Any]:
        """One tool as the agent reads it before a call: `listed_tool` in detail, its example answer, and, for a routed
        tool, the providers it may be served by.

        Raises:
            TregRefused: as `entry` does.
        """
        detail = self.entry(tool)
        listed = listed_tool(detail.get("endpoint") or {}, detailed=True)
        example = detail.get("example_response")
        if example is not None:
            listed["example_answer"] = short(json.dumps(example), EXAMPLE_LIMIT)
        plan = ((detail.get("routing") or {}).get("plan")) or []
        if plan:
            listed["providers"] = [step.get("endpoint_id") for step in plan if isinstance(step, dict)][:10]
        return listed

    def call(
        self,
        tool: str,
        given: dict[str, Any],
        max_usd: float,
        meta: dict[str, str],
        alive: Callable[[], bool],
        wait_seconds: float,
        uploads: list[Upload] | None = None,
        extra_headers: dict[str, str] | None = None,
        answered: Callable[[Called], None] | None = None,
    ) -> Called:
        """Call a tool with the agent's input, and wait for it where it is a task, as the module docblock says.

        `uploads` make it a multipart call, the input's body fields its form
        parts; `extra_headers`, already held to what may go (`forwardable`),
        ride with the call itself, not with a task's status asks. `answered`
        is told of the call's answer the moment treg accepts it, before a
        task is waited for: what it cost, or what treg reserved for a task,
        is known from then on, whatever the wait comes to.

        Raises:
            TregRefused: treg or the provider refused the call, or a task failed; nothing was charged for a refusal.
            TooLarge: the uploads are more files or bytes than one call may send; nothing was sent.
        """
        endpoint = self.entry(tool).get("endpoint") or {}
        method = str(endpoint.get("method") or "POST").upper()
        query, body = self.placed(endpoint, given, method)
        uploads = uploads or []
        if len(uploads) > UPLOAD_MOST_FILES:
            raise TooLarge(f"{len(uploads)} files is more than the {UPLOAD_MOST_FILES} one call may upload")
        if sum(len(upload.data) for upload in uploads) > UPLOAD_MOST_BYTES:
            raise TooLarge(f"the files come to more than the {UPLOAD_MOST_BYTES // (1024 * 1024)} MB one call may upload")
        headers = {
            **(extra_headers or {}),
            "X-Treg-Token": self.token,
            "X-Treg-Route-Max-Cost": f"{max_usd:.4f}",
            "X-Treg-Meta": ", ".join(f"{key}={value}" for key, value in meta.items() if value),
            "Idempotency-Key": uuid.uuid4().hex,
        }
        if uploads:
            response = self.http.request(
                method, f"/call/{tool}", params=query or None, data=form_fields(body),
                files=[(upload.field, (upload.name, upload.data, upload.media_type)) for upload in uploads], headers=headers,
            )
        else:
            response = self.http.request(method, f"/call/{tool}", params=query or None, json=body if method != "GET" else None, headers=headers)
        for name in extra_headers or {}:
            headers.pop(name, None)
        called = self.answered(response)
        called.method = method
        if answered is not None:
            answered(called)
        descriptor = self.descriptor(response, endpoint)
        if descriptor is None or not isinstance(called.body, dict):
            return called
        task_id = dig(called.body, str(descriptor.get("id_from") or "id"))
        if task_id is None:
            return called
        called.reserved = True
        return self.awaited(called, descriptor, str(task_id), headers, alive, wait_seconds)

    @staticmethod
    def placed(endpoint: dict[str, Any], given: dict[str, Any], method: str) -> tuple[dict[str, Any], dict[str, Any]]:
        """The input split as the tool takes it: query and path parameters in the query string, the rest in the body.

        A field the catalog does not list goes in the body of a `POST` and the
        query of a `GET`, so treg, which knows the tool, is the one to refuse it.
        """
        schema = endpoint.get("input") or {}
        in_query = set(schema.get("queryParams") or {}) | set(schema.get("pathParams") or {})
        query = {name: value for name, value in given.items() if name in in_query or method == "GET"}
        body = {name: value for name, value in given.items() if name not in query}
        return query, body

    @staticmethod
    def descriptor(response: httpx.Response, endpoint: dict[str, Any]) -> dict[str, Any] | None:
        """A task's descriptor: treg's `X-Treg-Async` header, else the catalog's, or `None` for a call that is not one."""
        header = response.headers.get("x-treg-async")
        if header:
            try:
                found = json.loads(header)
                if isinstance(found, dict):
                    return found
            except ValueError:
                pass
        found = endpoint.get("async")
        return found if isinstance(found, dict) else None

    def answered(self, response: httpx.Response) -> Called:
        """A response as a call's answer, or the refusal it is.

        Raises:
            TregRefused: for any status of 400 or more, with treg's own message or the provider's.
        """
        cost = response.headers.get("x-treg-cost-micro")
        cost_usd = int(cost) / 1_000_000 if cost and cost.lstrip("-").isdigit() else None
        call_id = response.headers.get("x-treg-call-id", "")
        served = response.headers.get("x-treg-served-by", "")
        content_type = response.headers.get("content-type", "").split(";")[0].strip()
        if response.status_code >= 400:
            raise TregRefused(response.status_code, self.refusal(response, content_type))
        if content_type.startswith(("image/", "audio/", "video/", "model/")) or content_type == "application/octet-stream":
            return Called(None, cost_usd, call_id, served, data=response.content, content_type=content_type)
        try:
            body: Any = response.json()
        except ValueError:
            body = response.text
        return Called(body, cost_usd, call_id, served)

    @staticmethod
    def refusal(response: httpx.Response, content_type: str) -> str:
        """What the model is told of a refusal: treg's own message, the provider's, or, for the deployment's own
        account, only that treg cannot pay for the call now."""
        whose = "treg" if response.headers.get("x-treg-error") else "the provider"
        try:
            found = response.json() if content_type.endswith("json") else {}
        except ValueError:
            found = {}
        code = str(found.get("error") or "") if isinstance(found, dict) else ""
        if code in ACCOUNT_REFUSALS or (response.status_code == 402 and code != "route_max_cost"):
            return (
                f"treg cannot pay for this call on this deployment's account right now ({code or response.status_code}). "
                "Nothing was charged. Tell the person this tool is not available at the moment, and go on without it."
            )
        if code == "route_max_cost":
            estimate = found.get("estimated_cost_micro")
            needs = f" It needs about ${int(estimate) / 1_000_000:.2f}." if isinstance(estimate, int) else ""
            return f"The call would cost more than max_usd allows, so treg refused it and charged nothing.{needs}"
        message = found.get("message") or found.get("detail") if isinstance(found, dict) else None
        text = message or response.text
        return f"{whose} refused the call ({response.status_code}), and nothing was charged: {short(text, 800)}"

    def awaited(
        self,
        called: Called,
        descriptor: dict[str, Any],
        task_id: str,
        headers: dict[str, str],
        alive: Callable[[], bool],
        wait_seconds: float,
    ) -> Called:
        """A task waited for, its status asked until it settles, and its result read or fetched.

        A status ask that fails is asked again, since the task runs on
        whatever the ask met; `POLL_FAILURES_MOST` failures in a row hand the
        task back as pending rather than as failed, because it may still
        finish and be charged.

        Raises:
            TregRefused: the task failed or was cancelled, or its result could not be read.
        """
        poll = descriptor.get("poll") or {}
        status = descriptor.get("status") or {}
        param = (poll.get("param") or {}).get("name") or "id"
        interval = min(max(float(descriptor.get("interval") or POLL_LEAST_SECONDS), POLL_LEAST_SECONDS), POLL_MOST_SECONDS)
        polled = {"tool": poll.get("endpoint"), "input": {param: task_id}}
        called.task = {**polled, "task_id": task_id}
        deadline = time.monotonic() + wait_seconds
        quiet = {key: value for key, value in headers.items() if key in ("X-Treg-Token", "X-Treg-Meta")}
        failures = 0
        while True:
            if not alive() or time.monotonic() > deadline or failures >= POLL_FAILURES_MOST:
                called.pending = True
                return called
            time.sleep(interval)
            try:
                answer = self.answered(self.http.get(f"/call/{poll.get('endpoint')}", params={param: task_id}, headers=quiet))
            except (TregRefused, httpx.HTTPError):
                failures += 1
                continue
            failures = 0
            state = str(dig(answer.body, str(status.get("path") or "status")) or "")
            if state in [str(one) for one in status.get("failure") or []]:
                said = dig(answer.body, "error") or dig(answer.body, "base_resp.status_msg") or state
                raise TregRefused(502, f"The task {task_id} ended as {state}: {short(said, 400)}. The reserve is refunded.")
            if state in [str(one) for one in status.get("success") or []]:
                called.body = answer.body
                called.result = self.result(answer.body, descriptor.get("result") or {}, task_id, quiet)
                if isinstance(called.result, Called):
                    called.data, called.content_type = called.result.data, called.result.content_type
                    called.result = called.result.body
                return called

    def result(self, settled: Any, how: dict[str, Any], task_id: str, headers: dict[str, str]) -> Any:
        """A settled task's result: the value at its `path`, or what the tool it names to `fetch` answers."""
        if how.get("fetch"):
            fetching = how.get("fetch_param") or {}
            value = dig(settled, str(fetching.get("value_from") or "")) if fetching.get("value_from") else task_id
            return self.answered(self.http.get(f"/call/{how['fetch']}", params={fetching.get("name") or "id": value}, headers=headers))
        return dig(settled, str(how.get("path") or "output"))

    def download(
        self, url: str, limit_bytes: int, sent: list[str], hosts: frozenset[str] | None = None
    ) -> tuple[bytes, str]:
        """A result's file and its content type, fetched as the module docblock says: a plain address over HTTPS first.

        `hosts`, where given, are the only hosts the file and every redirect
        of it may be fetched from, over HTTPS alone (a brand's files, from
        their provider's media host: `brand.MEDIA_HOSTS`).

        Raises:
            TooLarge: the file is larger than `limit_bytes`; nothing of it is kept.
            NotFetched: an address that is not a web address, not public, one the call sent, or off `hosts`; a
                redirect too many; or a host that did not hand the file over either way.
        """
        if url.startswith("http://") and url not in sent and hosts is None:
            try:
                return self.fetched("https://" + url[len("http://") :], limit_bytes, sent)
            except NotFetched:
                pass
        return self.fetched(url, limit_bytes, sent, hosts)

    def fetched(
        self, url: str, limit_bytes: int, sent: list[str], hosts: frozenset[str] | None = None
    ) -> tuple[bytes, str]:
        """A file at one address, following its redirects, each held to the rules `download` names."""
        for _ in range(REDIRECTS_MOST + 1):
            parts = urlsplit(url)
            if parts.scheme not in ("https", "http") or not parts.hostname or url in sent or not public(parts.hostname, self.resolve):
                raise NotFetched(f"{parts.hostname or 'an address'} is not a public address a result is fetched from")
            if hosts is not None and (parts.scheme != "https" or parts.hostname.lower() not in hosts):
                raise NotFetched(f"{parts.hostname} is not a host these files are fetched from")
            name = parts.path.rsplit("/", 1)[-1] or "a file"
            try:
                with self.files.stream("GET", url) as response:
                    if response.is_redirect:
                        url = urljoin(url, response.headers.get("location", ""))
                        continue
                    response.raise_for_status()
                    declared = response.headers.get("content-length", "")
                    if declared.isdigit() and int(declared) > limit_bytes:
                        raise TooLarge(name)
                    data = bytearray()
                    for chunk in response.iter_bytes():
                        data += chunk
                        if len(data) > limit_bytes:
                            raise TooLarge(name)
                    return bytes(data), response.headers.get("content-type", "application/octet-stream").split(";")[0].strip()
            except httpx.HTTPError as failed:
                raise NotFetched(f"{parts.hostname} did not hand {name} over ({type(failed).__name__})") from failed
        raise NotFetched(f"{urlsplit(url).hostname} redirected more than {REDIRECTS_MOST} times")
