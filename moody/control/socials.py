# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Socials: the places a project's agent posts its work to, and Discord, the first of them.

A social belongs to the one project it was connected in, and is listed,
posted to, renamed, tested, and disconnected only there (`Sessions.socials`,
`Agent.tool_social_post`); another project of the same account has none until
one is connected in it, the same channel included, or added there from the
person's other projects (`Sessions.add_socials_from_elsewhere`), which makes it
that project's own social. Discord needs no service
between Moody and it: a channel's webhook posts a message with files there,
and its address is the whole credential, so a Discord social is one webhook.
A person connects one of two ways (`Sessions.social_ways`):

- **Through Discord's page** (`authorize_url`, `Discord.exchange`), where the
  deployment has a Discord application: the authorization asks for the
  `webhook.incoming` and `guilds` scopes, Discord has the person pick a server
  and a channel, and the code it returns is traded for the webhook Discord
  made there. The access token that comes with it is used once, to read the
  name of the server the channel is in from the person's list of servers
  (`guilds`), which names the social, since Discord names the webhook after
  the application and tells an app a channel's name only through a bot in the
  server; it is not kept. The `state` is signed and read as GitHub's is (`github_client.sign_state`
  under the flow `discord`), which names the person, the project, and the page to return to, since
  Discord returns every project's authorization to the one callback its application registers.
- **By pasting a webhook's address**, which needs no application: only a
  Discord webhook's address is taken (`webhook_address`), on any of Discord's
  hosts and API versions, and it is always rebuilt on `WEBHOOKS_URL` from its
  id and token, so the control plane never requests an address a person
  wrote. Discord is asked for the webhook (`Discord.webhook`) before it is
  kept, which is what names its channel and server.

The address is kept sealed (`github_client.seal` under `CREDENTIAL`), and
leaves the control plane only in requests to Discord.

A post (`Discord.post`) is one message of up to `TEXT_MOST` characters and up
to `FILES_MOST` files, sent multipart where it has files, with `wait=true` so
Discord answers with the message, whose link is the post's
(`message_url`). Mentions in the text are never resolved (`allowed_mentions`),
so a post written by an agent never pings a channel. Discord's own refusals
come back as `DiscordError` with its status and message: 404 for a webhook
deleted in the channel, 413 for files past the server's upload limit (20 MiB a
file on a server without boosts, 100 MiB at its third boost level), and 429 where the webhook is posted to too fast,
which a post retries once after the wait Discord names when it is short.
"""

from __future__ import annotations

import json
import re
import time
from dataclasses import dataclass, replace
from typing import Any, NamedTuple
from urllib.parse import urlencode

import httpx

DISCORD = "discord"
# The networks a social may be of, as the database's `social_accounts.network` takes them
NETWORKS = (DISCORD,)
# The two ways a social is connected: a webhook the person pasted, or one Discord made on its authorization page
PASTED = "webhook"
AUTHORIZED = "oauth"
API_URL = "https://discord.com/api/v10"
AUTHORIZE_URL = "https://discord.com/oauth2/authorize"
TOKEN_URL = f"{API_URL}/oauth2/token"
# Where every webhook is reached, whichever host or API version its address was pasted with
WEBHOOKS_URL = f"{API_URL}/webhooks/"
CHANNELS_URL = "https://discord.com/channels/"
SCOPE = "webhook.incoming guilds"
# The person's servers, which the authorization's access token reads once for the name of the one they picked
GUILDS_URL = f"{API_URL}/users/@me/guilds"
# The flow a Discord authorization's state is signed for, and the purpose a social's credential is sealed under
FLOW = "discord"
CREDENTIAL = "social credential"
# A webhook's address as Discord gives it, on its own hosts and with or without an API version
WEBHOOK_ADDRESS = re.compile(
    r"https://(?:(?:ptb|canary)\.)?discord(?:app)?\.com/api(?:/v\d{1,2})?/webhooks/(\d{15,25})/([A-Za-z0-9_-]{20,200})/?"
)
# What one Discord message holds: its characters, and its files
TEXT_MOST = 2000
FILES_MOST = 10
# What one post reads of its files in all: a file at a server's third boost level. The server's own limit (20 MiB a
# file without boosts) is Discord's to say
UPLOAD_MOST_BYTES = 100 * 1024 * 1024
# The longest name a person gives a social, as the database takes it
NAME_MOST = 80
# The longest name Discord gives a server
SERVER_NAME_MOST = 100
# How long one request to Discord may take: a post's files go up in it
REQUEST_SECONDS = 120.0
# The longest wait Discord may name for a post to be retried once rather than refused
RETRY_MOST_SECONDS = 5.0


class DiscordError(Exception):
    """A request Discord refused or did not answer as it should, with its status and what it said."""

    def __init__(self, status: int, message: str) -> None:
        super().__init__(message)
        self.status = status
        self.message = message


@dataclass(frozen=True)
class Webhook:
    """One channel's webhook, as Discord describes it: its id and token, its name, and where it posts."""

    id: str
    token: str
    name: str
    channel_id: str
    # The server the channel is in; empty where Discord did not say
    guild_id: str
    # That server's name, read where the person authorized on Discord's page; empty for a pasted webhook
    server: str = ""

    @property
    def url(self) -> str:
        """The webhook's address, the credential a post is made with."""
        return f"{WEBHOOKS_URL}{self.id}/{self.token}"


class Upload(NamedTuple):
    """A file a post carries: its name in the channel, its bytes, and its media type."""

    name: str
    data: bytes
    media_type: str


def webhook_address(url: str) -> tuple[str, str] | None:
    """A pasted Discord webhook address's id and token, or nothing where it is not one."""
    found = WEBHOOK_ADDRESS.fullmatch(url.strip())
    return (found.group(1), found.group(2)) if found else None


def channel_url(guild_id: str, channel_id: str) -> str | None:
    """The address that opens a channel in Discord, or nothing where its server is not known."""
    return f"{CHANNELS_URL}{guild_id}/{channel_id}" if guild_id and channel_id else None


def message_url(guild_id: str, channel_id: str, message_id: str) -> str | None:
    """The address of one message in Discord, or nothing where its server is not known."""
    channel = channel_url(guild_id, channel_id)
    return f"{channel}/{message_id}" if channel and message_id else None


def authorize_url(client_id: str, redirect_uri: str, state: str) -> str:
    """Discord's authorization page, where the person picks the server and channel the webhook posts to."""
    query = {"response_type": "code", "client_id": client_id, "scope": SCOPE, "state": state, "redirect_uri": redirect_uri}
    return f"{AUTHORIZE_URL}?{urlencode(query)}"


def _refusal(response: httpx.Response) -> DiscordError:
    """What a refusal of Discord's says, from its JSON where it gave one."""
    said = ""
    try:
        body = response.json()
        if isinstance(body, dict):
            said = str(body.get("message") or body.get("error_description") or body.get("error") or "")
    except ValueError:
        pass
    return DiscordError(response.status_code, said or response.reason_phrase or "Discord refused the request.")


def _answer(response: httpx.Response) -> Any:
    """The JSON of an answer of Discord's that succeeded.

    Raises:
        DiscordError: 502 where the answer is not JSON, as a proxy's page in Discord's place is not.
    """
    try:
        return response.json()
    except ValueError as error:
        raise DiscordError(502, "Discord answered with something other than JSON.") from error


def _webhook(found: Any) -> Webhook:
    """A webhook from Discord's description of it.

    Raises:
        DiscordError: 502 where the description lacks its id, token, or channel.
    """
    if not isinstance(found, dict) or not all(isinstance(found.get(key), str) for key in ("id", "token", "channel_id")):
        raise DiscordError(502, "Discord did not describe the webhook.")
    return Webhook(
        id=found["id"],
        token=found["token"],
        name=str(found.get("name") or "Discord"),
        channel_id=found["channel_id"],
        guild_id=str(found.get("guild_id") or ""),
    )


class Discord:
    """Discord's API, as far as a social reaches it: the authorization's exchange, and a webhook's read, post, and delete.

    `transport` stands in for the network, which is how the tests answer as
    Discord does.
    """

    def __init__(self, transport: httpx.BaseTransport | None = None) -> None:
        self.http = httpx.Client(timeout=REQUEST_SECONDS, transport=transport)

    def exchange(self, client_id: str, client_secret: str, code: str, redirect_uri: str) -> Webhook:
        """Trade an authorization's code for the webhook Discord made in the channel the person picked.

        Raises:
            DiscordError: Discord's refusal, or 502 for an answer that is not JSON or has no webhook.
            httpx.HTTPError: Discord did not answer.
        """
        response = self.http.post(
            TOKEN_URL,
            data={"grant_type": "authorization_code", "code": code, "redirect_uri": redirect_uri},
            auth=(client_id, client_secret),
        )
        if response.is_error:
            raise _refusal(response)
        granted = _answer(response)
        webhook = _webhook(granted.get("webhook") if isinstance(granted, dict) else None)
        return replace(webhook, server=self.server_name(str(granted.get("access_token") or ""), webhook.guild_id))

    def server_name(self, access_token: str, guild_id: str) -> str:
        """The name of the server a webhook was made in, from the list of servers of the person who authorized it.

        A person is in at most 200 servers, which is one page of the list.
        The name only labels the social, so where Discord does not give it
        (a refusal, no answer, a server missing from the list) it is empty and
        the channel connects all the same.
        """
        if not (access_token and guild_id):
            return ""
        try:
            response = self.http.get(GUILDS_URL, params={"limit": 200}, headers={"Authorization": f"Bearer {access_token}"})
            servers = response.json() if response.is_success else []
        except (httpx.HTTPError, ValueError):
            return ""
        for server in servers if isinstance(servers, list) else []:
            if isinstance(server, dict) and server.get("id") == guild_id and isinstance(server.get("name"), str):
                return " ".join(server["name"].split())[:SERVER_NAME_MOST]
        return ""

    def webhook(self, webhook_id: str, token: str) -> Webhook:
        """A webhook as Discord describes it, by its id and token, which is how a pasted one is checked.

        Raises:
            DiscordError: 404 (or 401) for a webhook Discord does not know, any other refusal, and 502 for an answer
                that is not a webhook.
            httpx.HTTPError: Discord did not answer.
        """
        response = self.http.get(f"{WEBHOOKS_URL}{webhook_id}/{token}")
        if response.is_error:
            raise _refusal(response)
        return _webhook(_answer(response))

    def post(self, webhook: Webhook, text: str, files: list[Upload]) -> dict[str, Any]:
        """Post a message, with files, through a webhook, and return the message Discord made.

        Mentions are never resolved. A 429 is retried once where Discord names
        a wait of at most `RETRY_MOST_SECONDS`.

        Raises:
            DiscordError: Discord's refusal (404 for a webhook deleted in the channel, 413 for files past the
                server's limit), or 502 for an answer that is not a message.
            httpx.HTTPError: Discord did not answer.
        """
        payload: dict[str, Any] = {"content": text, "allowed_mentions": {"parse": []}}
        if files:
            payload["attachments"] = [{"id": index, "filename": upload.name} for index, upload in enumerate(files)]
        form = {"payload_json": json.dumps(payload)} if files else None
        parts = [(f"files[{index}]", (upload.name, upload.data, upload.media_type)) for index, upload in enumerate(files)]
        for attempt in range(2):
            if files:
                response = self.http.post(webhook.url, params={"wait": "true"}, data=form, files=parts)
            else:
                response = self.http.post(webhook.url, params={"wait": "true"}, json=payload)
            if response.status_code == 429 and attempt == 0:
                wait = _retry_after(response)
                if wait is not None and wait <= RETRY_MOST_SECONDS:
                    time.sleep(wait)
                    continue
            break
        if response.is_error:
            raise _refusal(response)
        message = _answer(response)
        if not isinstance(message, dict) or not isinstance(message.get("id"), str):
            raise DiscordError(502, "Discord did not say what it posted.")
        return message

    def delete(self, webhook: Webhook) -> None:
        """Delete a webhook in its channel; one Discord no longer knows is gone already.

        Raises:
            DiscordError: any other refusal.
            httpx.HTTPError: Discord did not answer.
        """
        response = self.http.delete(webhook.url)
        if response.is_error and response.status_code != 404:
            raise _refusal(response)


def _retry_after(response: httpx.Response) -> float | None:
    """The seconds a 429 of Discord's says to wait, from its body or its header, or nothing where it says none."""
    try:
        body = response.json()
        if isinstance(body, dict) and isinstance(body.get("retry_after"), (int, float)):
            return float(body["retry_after"])
    except ValueError:
        pass
    try:
        return float(response.headers.get("retry-after", ""))
    except ValueError:
        return None
