# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""The connector relay: machines, and the agent's own calls, reach a connected service with Moody's credentials, never holding them.

In a Claude Code cloud session, a network proxy adds each connected service's
credentials to whatever request a program sends to that service's host, so a
person's commands (`treg call ...`, a script using fal's or ElevenLabs' own
client) run as they were written. Moody's credentials must never reach a
machine: a person has a shell on their own machine, and the credentials are
the deployment's, one account with each service shared by every person. The
relay is that proxy, on the control plane:

- **A registry of connectors** (`CONNECTORS`). Each is a service Moody holds an
  account with: its hosts, the header its credential goes in and how it is
  written, the requests it passes (`Connector.route`), and the limits of one
  machine and of one account's day. A service is a new entry, active while its
  key is configured (`active`), and nothing else changes for it.
- **A token per machine.** At its start, a machine is given a relay token of
  its own (`token_for`): its session id and an HMAC of it under the
  deployment's secret key, checked without a lookup (`session_of`) and good
  only while its session is running.
- **Two ways in, one set of rules.** A machine's programs reach a connected
  host through the machine's own proxy (`addons/modal/relay/proxy.py`), which
  sends each request here with the token in `X-Moody-Relay-Token` and the host
  it was meant for in `X-Moody-Host`; Moody's `treg` client sends treg's own
  header and means treg.to (`environment` points both here). The agent's
  `connector_call` reaches the same rules from the control plane, without a
  machine (`Sessions.connector_admit`).
- **The headers.** A request loses every header that could carry or choose a
  credential, the program's own included, and gains Moody's
  (`outgoing_headers`). An answer loses the ones hop-by-hop or naming the
  account's money (`answered_headers`), and a refusal about Moody's own
  account is told only as "cannot serve this now" (`about_the_account`).
- **The limits.** Every call is counted before it is sent, against the
  machine's limits and the account's daily ones, by one database function that
  holds both rows, so calls at once cannot all pass the last place. A service
  that reports what a call cost is counted in dollars too and charged for it:
  treg in millionths of a dollar (`Connector.cost_header`), fal in the units
  it billed, at its price of the endpoint run (`Connector.units_header`): the
  endpoint a queued request was submitted to, where its submit was recorded,
  else the one the path names. One that takes a ceiling is sent it
  (`Connector.cap_header`), so a call never spends more than `CALL_USD`
  from a machine.
- **What people make stays theirs** (`Owned`). Durable things made in the
  shared account (a cloned voice) are recorded under the account that made
  them as their answers come back; a request naming one another account made
  is refused as if it did not exist, only its maker may change or delete one,
  and a list of them leaves out other accounts'. The same records hold a
  request submitted to a service's queue (`Connector.submitted_endpoint`),
  under the account that submitted it with the endpoint it runs, since the
  answer that bills it comes later at an address that may not name that
  endpoint (fal's result address drops an endpoint's subpath).
- **Streaming.** An answer is passed on as it arrives (`Relay.open`), so a long
  download or a streamed voice line holds no worker thread and no memory; the
  relay reads whole only an answer it must settle (the id of a thing made, a
  list to filter, a refusal about the account), up to `READ_MOST_BYTES`.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import re
from collections.abc import Callable
from dataclasses import dataclass, field
from email.policy import default as email_policy
from email.parser import BytesParser
from typing import Any
from urllib.parse import parse_qsl, quote, urlsplit

import httpx

from generation import BILLED_HEADER, REQUEST_HEADER, is_endpoint

TOKEN_PREFIX = "mrl_"
# What one call from a machine may spend, which is also what the agent's own call spends at most unless it says more
CALL_USD = 0.25
# The largest request one call relays: a multipart upload of reference audio, a picture
BODY_MOST_BYTES = 64 * 1024 * 1024
# The largest answer the relay reads whole to settle it: a list of voices, the id of one made
READ_MOST_BYTES = 8 * 1024 * 1024
# How long one relayed request may take: a voice made from three recordings, a speech line
REQUEST_SECONDS = 600.0
# Where a machine's own proxy listens, and the certificate authority it signs connected hosts with (`proxy.py`)
PROXY = "http://127.0.0.1:3129"
CA_FOLDER = "/tmp/selkies-modal/ca"
# A catalog tool's id: dotted words, such as fishaudio.voices.create
CATALOG_ID = re.compile(r"^[a-z0-9][a-z0-9_-]*(?:\.[a-z0-9][a-z0-9_-]*)+$")
# A stored call's id, as treg gives them, and a request's id as a service names it in an answer (fal's are UUIDs)
CALL_ID = re.compile(r"^[A-Za-z0-9_-]{6,80}$")
# Headers a request never passes on: hop-by-hop ones, and any that could carry or choose a credential
DROPPED_REQUEST = frozenset({
    "authorization", "cookie", "host", "content-length", "connection", "keep-alive", "transfer-encoding",
    "accept-encoding", "proxy-authorization", "proxy-connection", "trailer", "upgrade", "x-forwarded-for",
    "x-forwarded-host", "x-real-ip",
})
# Headers an answer never passes on: hop-by-hop ones, ones the relay rewrites, and ones setting state on Moody's account
DROPPED_ANSWER = frozenset({
    "connection", "keep-alive", "transfer-encoding", "content-encoding", "content-length", "set-cookie", "server",
    "alt-svc", "strict-transport-security",
})
# Words of a refusal about Moody's own account with a service: its balance, its plan, a cap on it
ACCOUNT_WORDS = (
    "balance", "top_up", "topup", "top up", "insufficient", "daily_cap", "spend_cap", "billing", "quota", "exhausted",
    "subscription", "payment", "credit limit", "user is locked",
)
# The statuses a refusal about the account comes with
ACCOUNT_STATUSES = frozenset({401, 402, 403, 429})
READS = frozenset({"GET", "HEAD"})
EVERY = frozenset({"GET", "HEAD", "POST", "PUT", "PATCH", "DELETE"})


@dataclass(frozen=True)
class Route:
    """What a passed request is (`home`, `catalog`, `call`, `run`, ...), and whether it carries the credential."""

    kind: str
    credential: bool = True


@dataclass(frozen=True)
class Names:
    """Where a request names a made thing: the methods and path it applies to, and where in the request its id is.

    The id is the path's group `id`, the query parameter `query`, or the JSON
    body's field `body`. `own_only` passes only its maker (deleting or
    changing one); otherwise only another account's is refused (speaking
    with a voice), so things nobody made through Moody (a service's own
    voices) stay usable.
    """

    methods: frozenset[str]
    path: re.Pattern[str]
    query: str = ""
    body: str = ""
    own_only: bool = False


@dataclass(frozen=True)
class Owned:
    """A kind of durable thing a connector makes in Moody's shared account, which stays its maker's.

    `made` are the paths whose answer names a new one at `id_field`; `names`
    where a request names one; `lists` the paths whose answer lists them, by
    the dotted path of the list, each item named by `id_field`. `forget` is
    the request that deletes one at the service, by its id, as its method,
    path segments, and query: what Moody sends when its maker asks for it
    gone, and when the account that made it is deleted
    (`Sessions.forget_orphans`), since nothing at the service knows whose it
    was. `clones` are the paths among `made` that make one from recordings of
    a person (a voice cloned): only the agent's `voice_clone`, which holds the
    recordings to the person's own voice, may call them (`cloning`).
    """

    kind: str
    id_field: str
    made: tuple[re.Pattern[str], ...]
    names: tuple[Names, ...] = ()
    lists: tuple[tuple[re.Pattern[str], str], ...] = ()
    forget: Callable[[str], tuple[str, list[str], list[tuple[str, str]]]] | None = None
    clones: tuple[re.Pattern[str], ...] = ()


@dataclass(frozen=True)
class Connector:
    """One service the relay reaches with Moody's account: where it is, how its credential goes, and what it passes.

    The limits are what one machine may make and spend while it runs, and one
    account in a day (UTC), its machines and its agent together; a spend
    limit applies only to a service that reports each call's cost: in
    `cost_header`, in millionths of a dollar, or in `units_header`, in units
    of its price of the endpoint the request ran (`Sessions.relayed_cost`).
    That endpoint is the one `priced_endpoint` reads from the request's path,
    unless the request is one queued earlier: the answer to its submit names
    it (`call_header`) and bills nothing, so the submit is recorded under the
    account with the endpoint `submitted_endpoint` reads from its path, and
    the answer that bills it, naming the same request, is priced at that one.
    """

    name: str
    title: str
    # What the service is for, as the agent's `connectors` lists it
    about: str
    docs: str
    hosts: tuple[str, ...]
    credential_header: str
    # How the credential is written in its header, `{key}` standing for it
    credential_format: str
    # The `Config` field that holds the key; the connector is active while it is set
    key: str
    # What a request is, from its method, host, and path segments, or `None` for one this connector does not pass
    route: Callable[[str, str, list[str]], Route | None]
    # What it passes, said to a program it refuses
    passes: str
    calls_most: int
    day_calls_most: int
    spend_most_usd: float | None = None
    day_spend_most_usd: float | None = None
    cost_header: str = ""
    # The header an answer names the units the service billed for its request in, and the endpoint, from the request's
    # host and path segments, whose price one unit costs, or `None` for a request that runs none
    units_header: str = ""
    priced_endpoint: Callable[[str, list[str]], str | None] | None = None
    # The endpoint a request submits to the service's queue, from its method, host, and path segments, or `None` for
    # one that submits none
    submitted_endpoint: Callable[[str, str, list[str]], str | None] | None = None
    # The header an answer names the service's own id of the call in, which a charge of it is made once under
    call_header: str = ""
    # Query parameters a request may not carry: ones that have the service deliver a result where the relay does not
    # see it, so what it billed could not be charged
    refused_query: tuple[str, ...] = ()
    # The header a call's most spend goes in, where the service takes one, and the one a call's ledger tag goes in
    cap_header: str = ""
    meta_header: str = ""
    # Prefixes of headers that steer Moody's account at the service, which a request never sets itself
    own_headers: tuple[str, ...] = ()
    # Variables a service's own client will not start without, given a placeholder on machines: the relay swaps it
    client_env: tuple[str, ...] = ()
    owned: tuple[Owned, ...] = ()


def treg_route(method: str, host: str, parts: list[str]) -> Route | None:
    """treg's requests a caller may make: its catalog tools by id, the catalog, a stored result, and `home`.

    An account's settings, its money, its team, and its own registered tools
    (a team tool or a provider's path, which could reach an account Moody
    connected for itself) are none of a caller's business.
    """
    if parts == ["home"] and method == "GET":
        return Route("home", credential=False)
    if parts[:1] == ["catalog"] and method == "GET":
        return Route("catalog", credential=False)
    if len(parts) == 2 and parts[0] == "call" and CATALOG_ID.match(parts[1]):
        return Route("call")
    if len(parts) == 3 and parts[0] == "calls" and parts[2] == "result" and CALL_ID.match(parts[1]) and method == "GET":
        return Route("result")
    return None


def fal_route(method: str, host: str, parts: list[str]) -> Route | None:
    """fal's requests a caller may make: model runs, its queue, file uploads, and the model list; keys and billing never."""
    if host in ("fal.run", "queue.fal.run"):
        return Route("run") if parts else None
    if host == "rest.alpha.fal.ai":
        return Route("storage") if parts[:1] == ["storage"] else None
    if host == "api.fal.ai" and method in READS and parts[:2] == ["v1", "models"]:
        return Route("models")
    return None


def fal_endpoint(host: str, parts: list[str]) -> str | None:
    """The endpoint a fal request ran, whose price its billed units are charged at, or `None` for one that runs none.

    A synchronous run's path on `fal.run` is the endpoint's id, with `stream`
    after it where its answer is streamed; a queued
    request's result is at `<endpoint>/requests/<id>` on `queue.fal.run`,
    where fal's own result address names the endpoint's owner and app without
    its subpath (`generation`), so such a result is the app's, unless its
    submit was recorded (`fal_submitted`, `Sessions.relayed_cost`). A status,
    a cancel, and an upload run none.
    """
    if host not in ("fal.run", "queue.fal.run"):
        return None
    if "requests" in parts:
        at = parts.index("requests")
        parts = parts[:at] if at + 2 == len(parts) else []
    elif host == "fal.run" and parts[-1:] == ["stream"]:
        parts = parts[:-1]
    endpoint = "/".join(parts)
    return endpoint if is_endpoint(endpoint) else None


def fal_submitted(method: str, host: str, parts: list[str]) -> str | None:
    """The endpoint a request submits to fal's queue (`POST queue.fal.run/<endpoint>`), or `None` for any other.

    A status, a result, and a cancel are under `requests/<id>`, and run
    nothing new.
    """
    if method != "POST" or host != "queue.fal.run" or "requests" in parts:
        return None
    return fal_endpoint(host, parts)


# ElevenLabs' APIs a caller may use; the account, its workspace, usage, history, and keys stay Moody's
ELEVENLABS_PASSED = frozenset({
    "text-to-speech", "speech-to-speech", "speech-to-text", "sound-generation", "text-to-sound-effects", "voices",
    "models", "text-to-voice", "voice-generation", "audio-isolation", "shared-voices", "music", "forced-alignment",
    "text-to-dialogue", "similar-voices",
})


def elevenlabs_route(method: str, host: str, parts: list[str]) -> Route | None:
    """ElevenLabs' requests a caller may make: speech, voices, sound, music, and models."""
    if len(parts) >= 2 and parts[0] in ("v1", "v2") and parts[1] in ELEVENLABS_PASSED:
        return Route("api")
    return None


FISH_VOICES = Owned(
    kind="voice",
    id_field="_id",
    made=(re.compile(r"call/fishaudio\.voices\.create"),),
    names=(
        Names(EVERY, re.compile(r"call/fishaudio\.tts(?:\.[a-z0-9_-]+)*"), query="reference_id", body="reference_id"),
        Names(EVERY, re.compile(r"call/fishaudio\.voices\.get"), query="id", body="id"),
        Names(EVERY, re.compile(r"call/fishaudio\.voices\.(?:delete|update)"), query="id", body="id", own_only=True),
    ),
    lists=((re.compile(r"call/fishaudio\.voices\.list"), "items"),),
    forget=lambda one: ("DELETE", ["call", "fishaudio.voices.delete"], [("id", one)]),
    clones=(re.compile(r"call/fishaudio\.voices\.create"),),
)
ELEVENLABS_VOICES = Owned(
    kind="voice",
    id_field="voice_id",
    made=(
        re.compile(r"v1/voices/add(?:/[^/]+/[^/]+)?"),
        re.compile(r"v1/text-to-voice(?:/create-voice-from-preview)?"),
        re.compile(r"v1/voice-generation/create-voice"),
        re.compile(r"v1/voices/pvc"),
    ),
    names=(
        Names(READS, re.compile(r"v[12]/voices/(?P<id>[^/]+)(?:/settings)?")),
        Names(EVERY, re.compile(r"v1/(?:text-to-speech|speech-to-speech)/(?P<id>[^/]+)(?:/.*)?")),
        Names(frozenset({"DELETE"}), re.compile(r"v1/voices/(?P<id>[^/]+)"), own_only=True),
        Names(EVERY - READS, re.compile(r"v1/voices/(?P<id>[^/]+)/(?:edit|settings/edit|samples(?:/.*)?)"), own_only=True),
        Names(EVERY, re.compile(r"v1/voices/pvc/(?P<id>[^/]+)(?:/.*)?"), own_only=True),
    ),
    lists=((re.compile(r"v[12]/voices"), "voices"),),
    forget=lambda one: ("DELETE", ["v1", "voices", one], []),
)

CONNECTORS: dict[str, Connector] = {
    connector.name: connector
    for connector in (
        Connector(
            name="treg",
            title="treg",
            about="A catalog of over four thousand outside tools: live data (social profiles and posts, search results, "
            "SEO, ads libraries, company and people data) and generation models fal does not carry (Fish Audio voices "
            "and cloning, video, images, music).",
            docs="https://treg.to",
            hosts=("treg.to",),
            credential_header="X-Treg-Token",
            credential_format="{key}",
            key="treg_token",
            route=treg_route,
            passes="catalog tools by id (call/<id>), the catalog, and stored results; accounts, teams, and their own "
            "tools are Moody's",
            calls_most=500,
            day_calls_most=2000,
            spend_most_usd=5.0,
            day_spend_most_usd=20.0,
            cost_header="x-treg-cost-micro",
            call_header="x-treg-call-id",
            cap_header="X-Treg-Route-Max-Cost",
            meta_header="X-Treg-Meta",
            own_headers=("x-treg-meta", "x-treg-org", "x-treg-route-max-cost"),
            owned=(FISH_VOICES,),
        ),
        Connector(
            name="fal",
            title="fal",
            about="Image, video, audio, and 3D generation models, run by endpoint id (fal-ai/flux/dev, "
            "fal-ai/kling-video/...), synchronously on fal.run or through the queue on queue.fal.run.",
            docs="https://docs.fal.ai/model-apis",
            hosts=("fal.run", "queue.fal.run", "rest.alpha.fal.ai", "api.fal.ai"),
            credential_header="Authorization",
            credential_format="Key {key}",
            key="fal_key",
            route=fal_route,
            passes="model runs on fal.run and queue.fal.run, file uploads, and the model list; keys, billing, and usage "
            "are Moody's",
            calls_most=60,
            day_calls_most=300,
            units_header=BILLED_HEADER,
            priced_endpoint=fal_endpoint,
            submitted_endpoint=fal_submitted,
            call_header=REQUEST_HEADER,
            refused_query=("fal_webhook",),
            client_env=("FAL_KEY",),
        ),
        Connector(
            name="elevenlabs",
            title="ElevenLabs",
            about="Speech in many voices and languages, voice cloning and design, speech to text, sound effects, and "
            "music.",
            docs="https://elevenlabs.io/docs/api-reference",
            hosts=("api.elevenlabs.io",),
            credential_header="xi-api-key",
            credential_format="{key}",
            key="elevenlabs_key",
            route=elevenlabs_route,
            passes="speech, voices, sound, music, and models; the account, its workspace, usage, history, and keys are "
            "Moody's",
            calls_most=300,
            day_calls_most=1500,
            client_env=("ELEVENLABS_API_KEY", "ELEVEN_API_KEY"),
            owned=(ELEVENLABS_VOICES,),
        ),
    )
}
# The connectors a person meets as one, Moody's own tools (`service.moody_capabilities`): the studio lists them as one
# connector named for the brand, and the agent's activity names neither
OWN_TOOLS = frozenset({"fal", "treg"})


def active(key_of: Callable[[str], str]) -> dict[str, Connector]:
    """The connectors whose key the deployment has, by name; `key_of` reads a `Config` field."""
    return {name: connector for name, connector in CONNECTORS.items() if key_of(connector.key)}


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


def environment(api_url: str, secret: str, session_id: str, connectors: dict[str, Connector]) -> dict[str, str]:
    """What a machine is started with so its programs reach the connected services through the relay.

    The relay's address and the machine's token for its proxy, the hosts the
    proxy hands to the relay (every other host is a blind tunnel), the proxy
    itself for every program that reads the usual variables, the certificate
    authority it signs those hosts with, Moody's `treg` client's address, and
    a placeholder where a service's own client will not start without a key.
    Nothing without connectors, an address, and a secret.
    """
    if not (api_url and secret and connectors):
        return {}
    relay_url = f"{api_url.rstrip('/')}/v1/relay"
    token = token_for(secret, session_id)
    hosts = {host: connector.name for connector in connectors.values() for host in connector.hosts}
    bundle, ca = f"{CA_FOLDER}/bundle.pem", f"{CA_FOLDER}/ca.pem"
    env = {
        "MOODY_RELAY_URL": relay_url,
        "MOODY_RELAY_TOKEN": token,
        "MOODY_CONNECTOR_HOSTS": json.dumps(hosts, sort_keys=True),
        **{name: PROXY for name in ("HTTPS_PROXY", "HTTP_PROXY", "https_proxy", "http_proxy")},
        **{name: "localhost,127.0.0.1,::1" for name in ("NO_PROXY", "no_proxy")},
        **{name: bundle for name in ("SSL_CERT_FILE", "REQUESTS_CA_BUNDLE", "CURL_CA_BUNDLE")},
        "NODE_EXTRA_CA_CERTS": ca,
    }
    for connector in connectors.values():
        env.update({name: f"moody:{connector.name}" for name in connector.client_env})
    if "treg" in connectors:
        env.update({"TREG_URL": f"{relay_url}/treg", "TREG_TOKEN": token})
    return env


def machine_names() -> frozenset[str]:
    """The names of every variable `environment` may give a machine, whichever connectors are on.

    Read from `environment` itself, so a variable it gains is reserved with it
    (`account_secrets.reserved`), and an account's secret never takes the
    place of the relay's address, its token, its proxy, or a placeholder key.
    """
    return frozenset(environment("https://relay.invalid", "reserved", "reserved", CONNECTORS))


def segments(path: str) -> list[str] | None:
    """A request's path as its segments, or `None` for one that climbs or hides a separator."""
    parts = [part for part in path.strip("/").split("/") if part]
    if any(part in (".", "..") or "\\" in part for part in parts):
        return None
    return parts


def split_url(url: str) -> tuple[str, str, list[tuple[str, str]]]:
    """A full HTTPS address as its host, path, and query.

    Raises:
        ValueError: an address that is not plain HTTPS to a named host.
    """
    parts = urlsplit(url)
    if parts.scheme != "https" or not parts.hostname or parts.username or parts.password or parts.port not in (None, 443):
        raise ValueError(f"{url} is not an https address of a host")
    return parts.hostname.lower(), parts.path, parse_qsl(parts.query, keep_blank_values=True)


def max_cost(asked: str | float | None, left_usd: float, most_usd: float = CALL_USD) -> float:
    """The most a call may spend: what it asked for where that is less, never over `most_usd` or what is left."""
    try:
        wanted = float(asked) if asked not in (None, "") else most_usd
    except (TypeError, ValueError):
        wanted = most_usd
    return max(0.0, min(wanted, most_usd, left_usd))


def outgoing_headers(
    given: dict[str, str], connector: Connector, credential: str, max_usd: float | None, meta: str
) -> dict[str, str]:
    """A request's headers as they go on: no credential of its own, Moody's in their place, and the cap set."""
    kept = {}
    for name, value in given.items():
        lowered = name.lower()
        if (
            lowered in DROPPED_REQUEST
            or lowered.startswith("x-moody-")
            or lowered == connector.credential_header.lower()
            or lowered.startswith(connector.own_headers)
        ):
            continue
        kept[name] = value
    if credential:
        kept[connector.credential_header] = connector.credential_format.format(key=credential)
        if connector.cap_header and max_usd is not None:
            kept[connector.cap_header] = f"{max_usd:.4f}"
        if connector.meta_header:
            kept[connector.meta_header] = meta
    return kept


def answered_headers(given: httpx.Headers | dict[str, str]) -> dict[str, str]:
    """An answer's headers as a caller gets them: none hop-by-hop, setting state, or naming the account's money."""
    return {name: value for name, value in given.items() if name.lower() not in DROPPED_ANSWER and "balance" not in name.lower()}


def may_be_about_the_account(status: int) -> bool:
    """Whether an answer's status is one a refusal about Moody's own account comes with, so its body is read."""
    return status in ACCOUNT_STATUSES


def about_the_account(status: int, body: bytes) -> bool:
    """Whether a refusal is about the deployment's own account with a service (its balance, its plan, a cap)."""
    if status not in ACCOUNT_STATUSES:
        return False
    text = body[:4000].decode("utf-8", "replace").lower()
    return any(word in text for word in ACCOUNT_WORDS)


def account_refusal(connector: Connector) -> bytes:
    """What a caller is told in place of a refusal about Moody's own account."""
    return json.dumps({
        "detail": f"{connector.title} cannot serve this call for Moody now, and nothing was charged. Moody's agent can say more.",
    }).encode()


def dig(value: Any, path: str) -> Any:
    """The value at a dotted path of a JSON value, or `None`."""
    for part in [part for part in path.split(".") if part]:
        value = value.get(part) if isinstance(value, dict) else None
    return value


class RepeatedKey(ValueError):
    """A JSON object that gives one key twice (`unique_keys`)."""


def unique_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    """A JSON object whose keys are each given once (`json.loads`'s `object_pairs_hook`).

    A key given twice is read as the last by Python and as the first by some
    parsers, so a body could name one thing to the relay and another to the
    service; such a body is one the relay cannot read (`body_values`).

    Raises:
        RepeatedKey: a key given twice, however it is spelled with escapes.
    """
    found = dict(pairs)
    if len(found) != len(pairs):
        raise RepeatedKey("a key is given twice")
    return found


def body_values(body: bytes, headers: dict[str, str], name: str) -> list[str]:
    """The values a request's body gives a field, whether it is JSON, a form, or a multipart form.

    A field may name several made things at once: a JSON list of strings (a
    speech line in a blend of voices, Fish Audio's `reference_id`), or the
    field repeated in a form, and each of them is a value. A body in another
    form (msgpack) that does not hold the field's name at all names nothing,
    so it passes; one that does, or one compressed, is one the relay cannot
    read.

    Raises:
        ValueError: a body that may name the field in a form the relay cannot read.
    """
    lowered = {key.lower(): value for key, value in headers.items()}
    kind = lowered.get("content-type", "").split(";", 1)[0].strip().lower()
    unreadable = ValueError(f"send this request's body as JSON or a form: Moody reads its {name}")
    if lowered.get("content-encoding", "identity").lower() != "identity":
        raise unreadable
    if kind == "application/x-www-form-urlencoded":
        return [value for key, value in parse_qsl(body.decode("utf-8", "replace")) if key == name and value]
    if kind == "multipart/form-data":
        message = BytesParser(policy=email_policy).parsebytes(b"Content-Type: " + lowered["content-type"].encode() + b"\r\n\r\n" + body)
        return [
            str(part.get_content()).strip()
            for part in message.iter_parts()
            if part.get_param("name", header="content-disposition") == name and not part.get_filename()
        ]
    try:
        value = dig(json.loads(body, object_pairs_hook=unique_keys), name)
    except RepeatedKey:
        raise unreadable from None
    except ValueError:
        if name.encode() in body:
            raise unreadable from None
        return []
    if isinstance(value, list):
        if not all(isinstance(one, str) for one in value):
            raise unreadable
        return [one for one in value if one]
    if value is not None and not isinstance(value, str):
        raise unreadable
    return [value] if value else []


def named(
    connector: Connector, method: str, path: str, query: list[tuple[str, str]], headers: dict[str, str], body: bytes
) -> list[tuple[Owned, str, bool]]:
    """The made things a request names: each one's kind, its id, and whether only its maker may do this.

    Raises:
        ValueError: a request that may name one in a body the relay cannot read (`body_values`).
    """
    found: list[tuple[Owned, str, bool]] = []
    for owned in connector.owned:
        for names in owned.names:
            matched = names.path.fullmatch(path)
            if method not in names.methods or matched is None:
                continue
            ids: list[str] = []
            if "id" in names.path.groupindex and matched.group("id"):
                ids.append(matched.group("id"))
            if names.query:
                ids += [value for key, value in query if key == names.query and value]
            if names.body and body:
                ids += body_values(body, headers, names.body)
            found += [(owned, one, names.own_only) for one in ids]
    return found


def cloning(connector: Connector, method: str, path: str) -> bool:
    """Whether a request makes a voice from recordings of a person (`Owned.clones`), which only `voice_clone` may send."""
    return method not in READS and any(pattern.fullmatch(path) for owned in connector.owned for pattern in owned.clones)


def made(connector: Connector, method: str, path: str) -> Owned | None:
    """The kind of thing a request makes, whose answer names it, or `None`."""
    if method in READS:
        return None
    return next((owned for owned in connector.owned if any(pattern.fullmatch(path) for pattern in owned.made)), None)


def listing(connector: Connector, method: str, path: str) -> tuple[Owned, str] | None:
    """The kind of thing a request lists and where its answer holds the list, or `None`."""
    if method not in READS:
        return None
    for owned in connector.owned:
        for pattern, where in owned.lists:
            if pattern.fullmatch(path):
                return owned, where
    return None


def without(answer: Any, where: str, id_field: str, others: set[str]) -> Any:
    """A list answer without the items other accounts made."""
    holder, _, last = where.rpartition(".")
    parent = dig(answer, holder) if holder else answer
    if isinstance(parent, dict) and isinstance(parent.get(last), list):
        parent[last] = [item for item in parent[last] if not (isinstance(item, dict) and str(item.get(id_field)) in others)]
    return answer


def target(host: str, parts: list[str]) -> str:
    """The address a request goes to, each segment quoted so none can open a query or another path."""
    return f"https://{host}/" + "/".join(quote(part, safe=":@!$&'()*+,;=-._~") for part in parts)


@dataclass(frozen=True)
class Outgoing:
    """A request as the relay sends it: Moody's credential on, the caller's own off."""

    method: str
    url: str
    query: list[tuple[str, str]]
    headers: dict[str, str]
    body: bytes = field(default=b"", repr=False)


class Relay:
    """The relay's way out to its connectors, with the credentials each goes with.

    A blocking client serves the agent's own calls, which run in a turn's
    worker; an asynchronous one serves machines, made at its first use in the
    API's event loop, so a slow service holds no thread while it answers.
    """

    def __init__(self, credentials: dict[str, str], transport: httpx.BaseTransport | httpx.AsyncBaseTransport | None = None) -> None:
        self.credentials = credentials
        self.transport = transport
        self.http = httpx.Client(timeout=REQUEST_SECONDS, transport=transport, follow_redirects=False)
        self.async_http: httpx.AsyncClient | None = None

    def request(self, outgoing: Outgoing, client: httpx.Client | httpx.AsyncClient) -> httpx.Request:
        """The request one client sends for a relayed call."""
        return client.build_request(
            outgoing.method, outgoing.url, params=outgoing.query or None, headers=outgoing.headers, content=outgoing.body or None,
        )

    def send(self, outgoing: Outgoing) -> httpx.Response:
        """Send one of the agent's own calls and return its answer unread; the caller reads and closes it."""
        return self.http.send(self.request(outgoing, self.http), stream=True)

    async def open(self, outgoing: Outgoing) -> httpx.Response:
        """Send a call and return its answer unread, to stream to a machine; the caller closes it."""
        if self.async_http is None:
            self.async_http = httpx.AsyncClient(timeout=REQUEST_SECONDS, transport=self.transport, follow_redirects=False)
        return await self.async_http.send(self.request(outgoing, self.async_http), stream=True)


def treg_home(totals: dict[str, Any], connector: Connector) -> dict[str, Any]:
    """What a machine's bare `treg` is told: that it reaches treg through Moody, as Moody's own member."""
    return {
        "account": "moody (relay)",
        "team": "moody",
        "role": "member",
        "note": (
            "This machine reaches treg through Moody: catalog tools by id with `treg call`, and the catalog with "
            f"`treg catalog`. Each call may spend up to ${CALL_USD:.2f}, and this machine "
            f"${connector.spend_most_usd or 0:.2f} in all; a dearer call is made by Moody's agent."
        ),
        "spent_usd": round(int(totals.get("spend_micro") or 0) / 1_000_000, 4),
    }
