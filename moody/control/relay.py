# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""The connector relay: commands on an engine reach a connected service with Moody's credentials, never holding them.

In a Claude Code cloud session, a network proxy adds each connected service's
credentials to whatever request a program sends to that service's host, so a
person's commands (`treg call ...`) run as they were written. A Moody engine
has no such proxy, and Moody's credentials must never reach it: a person has a
shell on their own machine, and the credentials are the deployment's, shared
by every account. The relay is that proxy on the control plane:

- **A token per machine.** At its start, a machine is given a relay token of its
  own (`token_for`): its session id and an HMAC of it under the deployment's
  secret key. The service's address is pointed at the relay (`TREG_URL`,
  `TREG_TOKEN`; `environment`), so a client of the service runs unchanged. The
  token is checked without a lookup (`session_of`), and is good only while its
  session is running.
- **The paths a machine may use.** A machine may reach a catalog tool by its id
  (`call/<id>`), the catalog (`catalog/...`, read without any credential), and
  the stored result of a call (`calls/<id>/result`). `home` is answered here
  with Moody's own identity, never the deployment's account. Every other path
  is refused (`route`): an account's settings, its money, its team, and its
  own registered tools (a team tool or a provider's path, which could reach an
  account Moody connected for itself) are none of a machine's business.
- **The headers.** A request loses every header that could carry or choose a
  credential, and gains Moody's (`forwarded_headers`). An answer loses the
  ones that would tell a machine about the deployment's account (`answered_headers`).
- **The money.** Every call goes with `X-Treg-Route-Max-Cost`, so treg refuses
  one that would spend more, and charges nothing (`max_cost`). The most is
  `UNASKED_USD`, what the agent spends without asking the person; a dearer call
  is the agent's `treg_call`, which asks first. A machine's calls together
  spend at most `SESSION_MOST_USD`, which the session's row counts.

`treg` is the one connector today (`CONNECTORS`). Another is a new entry: the
service's address, the header its credential goes in, and the paths it passes.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import re
from dataclasses import dataclass
from typing import Any

import httpx

TOKEN_PREFIX = "mrl_"
# What one call from a machine may spend, which is also what the agent spends without asking the person
UNASKED_USD = 0.25
# What all the calls of one machine may spend together
SESSION_MOST_USD = 5.0
# The largest request a machine may relay: a multipart upload of reference audio, a picture
BODY_MOST_BYTES = 64 * 1024 * 1024
# How long one relayed request may take: a voice made from three recordings, a speech line
REQUEST_SECONDS = 600.0
# A catalog tool's id: dotted words, such as fishaudio.voices.create
CATALOG_ID = re.compile(r"^[a-z0-9][a-z0-9_-]*(?:\.[a-z0-9][a-z0-9_-]*)+$")
# A stored call's id, as treg gives them
CALL_ID = re.compile(r"^[A-Za-z0-9_-]{6,80}$")
# Headers a machine's request never passes on: hop-by-hop ones, and any that could carry or choose a credential
DROPPED_REQUEST = frozenset({
    "authorization", "cookie", "host", "content-length", "connection", "keep-alive", "transfer-encoding",
    "accept-encoding", "proxy-authorization", "trailer", "upgrade", "x-forwarded-for", "x-real-ip",
})
# Headers an answer never passes on: hop-by-hop ones, ones the relay rewrites, and any naming the account's money
DROPPED_ANSWER = frozenset({
    "connection", "keep-alive", "transfer-encoding", "content-encoding", "content-length", "set-cookie", "server",
})
# treg's refusals that are about the deployment's own account, which a machine is not shown as written
ACCOUNT_REFUSALS = ("balance", "top_up", "topup", "insufficient", "daily_cap", "spend_cap", "billing")


@dataclass(frozen=True)
class Connector:
    """One service the relay reaches: where it is, and the header its credential goes in."""

    base: str
    credential_header: str


CONNECTORS = {"treg": Connector(base="https://treg.to", credential_header="X-Treg-Token")}


@dataclass(frozen=True)
class Route:
    """What a relayed path is: `home`, `catalog`, `call`, or `result`, and whether it carries the credential."""

    kind: str
    credential: bool


def token_for(secret: str, session_id: str) -> str:
    """The relay token of one session's machine: its id, and an HMAC of it under the deployment's secret."""
    mac = hmac.new(secret.encode(), f"relay:{session_id}".encode(), hashlib.sha256).hexdigest()[:40]
    return f"{TOKEN_PREFIX}{session_id}.{mac}"


def session_of(secret: str, token: str) -> str | None:
    """The session a relay token was made for, or `None` for one this deployment did not make."""
    if not secret or not token.startswith(TOKEN_PREFIX) or "." not in token:
        return None
    session_id = token[len(TOKEN_PREFIX) :].rsplit(".", 1)[0]
    return session_id if hmac.compare_digest(token_for(secret, session_id), token) else None


def environment(api_url: str, secret: str, session_id: str) -> dict[str, str]:
    """What a machine is started with so its own `treg` reaches the relay: the address and its token."""
    if not (api_url and secret):
        return {}
    return {"TREG_URL": f"{api_url.rstrip('/')}/v1/relay/treg", "TREG_TOKEN": token_for(secret, session_id)}


def route(method: str, path: str) -> Route | None:
    """What a machine's request is, or `None` for one the relay does not pass."""
    parts = [part for part in path.strip("/").split("/") if part]
    if parts == ["home"] and method == "GET":
        return Route("home", credential=False)
    if parts[:1] == ["catalog"] and method == "GET" and ".." not in parts:
        return Route("catalog", credential=False)
    if len(parts) == 2 and parts[0] == "call" and CATALOG_ID.match(parts[1]):
        return Route("call", credential=True)
    if len(parts) == 3 and parts[0] == "calls" and parts[2] == "result" and CALL_ID.match(parts[1]) and method == "GET":
        return Route("result", credential=True)
    return None


def max_cost(asked: str | None, spent_micro: int) -> float:
    """The most a call may spend: what it asked for where that is less, never over `UNASKED_USD` or what is left."""
    left = SESSION_MOST_USD - spent_micro / 1_000_000
    try:
        wanted = float(asked) if asked else UNASKED_USD
    except ValueError:
        wanted = UNASKED_USD
    return max(0.0, min(wanted, UNASKED_USD, left))


def forwarded_headers(given: dict[str, str], connector: Connector, credential: str, max_usd: float, meta: str) -> dict[str, str]:
    """A machine's request headers as they go on: no credential of its own, Moody's in their place, the cap set."""
    kept = {
        name: value
        for name, value in given.items()
        if name.lower() not in DROPPED_REQUEST
        and name.lower() != connector.credential_header.lower()
        and not name.lower().startswith(("x-treg-meta", "x-treg-org", "x-treg-route-max-cost"))
    }
    if credential:
        kept[connector.credential_header] = credential
        kept["X-Treg-Route-Max-Cost"] = f"{max_usd:.4f}"
        kept["X-Treg-Meta"] = meta
    return kept


def answered_headers(given: httpx.Headers) -> dict[str, str]:
    """An answer's headers as a machine gets them: none that are hop-by-hop or name the account's money."""
    return {name: value for name, value in given.items() if name.lower() not in DROPPED_ANSWER and "balance" not in name.lower()}


def about_the_account(status: int, body: bytes) -> bool:
    """Whether a refusal is about the deployment's own treg account (its balance, a top-up, a cap)."""
    if status not in (402, 403, 429):
        return False
    text = body[:4000].decode("utf-8", "replace").lower()
    return any(word in text for word in ACCOUNT_REFUSALS)


def home(session: dict[str, Any]) -> dict[str, Any]:
    """What a machine's bare `treg` is told: that it reaches treg through Moody, as Moody's own member."""
    return {
        "account": "moody (relay)",
        "team": "moody",
        "role": "member",
        "note": (
            "This machine reaches treg through Moody: catalog tools by id with `treg call`, and the catalog with "
            f"`treg catalog`. Each call may spend up to ${UNASKED_USD:.2f}, and this machine ${SESSION_MOST_USD:.2f} in all; "
            "a dearer call is made by Moody's agent, which asks first."
        ),
        "spent_usd": round(int(session.get("connector_spend_micro") or 0) / 1_000_000, 4),
    }


class Relay:
    """The relay's way out to its connectors, over one HTTP client."""

    def __init__(self, credentials: dict[str, str], transport: httpx.BaseTransport | None = None) -> None:
        self.credentials = credentials
        self.http = httpx.Client(timeout=REQUEST_SECONDS, transport=transport, follow_redirects=False)

    def forward(
        self,
        connector: str,
        path: str,
        method: str,
        query: list[tuple[str, str]],
        headers: dict[str, str],
        body: bytes,
        max_usd: float,
        meta: str,
    ) -> tuple[int, dict[str, str], bytes]:
        """Send a machine's request on with Moody's credential, and return the answer as the machine gets it.

        A refusal about the deployment's own account is rewritten: the machine
        is told only that the service cannot pay for the call now.

        Raises:
            KeyError: a connector the relay does not have.
        """
        target = CONNECTORS[connector]
        which = route(method, path)
        credential = self.credentials.get(connector, "") if which is not None and which.credential else ""
        response = self.http.request(
            method,
            f"{target.base}/{path.strip('/')}",
            params=query or None,
            headers=forwarded_headers(headers, target, credential, max_usd, meta),
            content=body or None,
        )
        content = response.content
        kept = answered_headers(response.headers)
        if about_the_account(response.status_code, content):
            content = json.dumps({
                "detail": f"{connector} cannot pay for this call now, and nothing was charged. Moody's agent can say more.",
            }).encode()
            kept = {"content-type": "application/json"}
        return response.status_code, kept, content
