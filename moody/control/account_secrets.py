# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""An account's secrets: keys and values a person keeps once, for their agent to use with any service Moody has no connector for.

A secret is a name and a value of one account (`Sessions.set_secret`), kept
in the table `account_secrets` with the value sealed under the deployment's
secret key for a purpose of its own (`PURPOSE`, `github_client.seal`), so no
other sealed credential opens it and a reader of the table learns only names.
No route answers a value: the page lists names and when each was last set.

The agent of every project of the account uses them three ways, none of which
puts a value in what the model reads:

- **Its names**, in the project's state each turn (`Agent.secrets_state`),
  never their values.
- **Commands.** Every command the agent runs on its workspace or an engine
  (`workspace`, `engine_exec`) is given the account's secrets as environment
  variables of their names, read afresh for that command and handed to Modal
  in an ephemeral Secret made for that one command (`Launcher.exec`), so a
  secret deleted or replaced is gone from, or changed in, the very next
  command, and none is written to a machine's files, its tags, or the Volume.
  A name the platform sets on a machine itself, or keeps for itself, is
  refused when the person names a secret (`reserved`), so a secret never
  takes the place of one.
- **Requests.** `http_request` sends one HTTPS request from the control plane
  to any public address, with `{{secret:NAME}}` placeholders in its address,
  headers, and body replaced by the values there (`placed`), so most uses
  never need a value in a command at all. It follows no redirect, since a
  header a value went in would otherwise travel to wherever the answer points.

What a tool answers, and what a command prints, is redacted before the model
or the log sees it (`redact`): every exact occurrence of a value of the
account's, and of its JSON-escaped form, becomes `[secret:NAME]`. A value
shorter than `REDACTED_SHORTEST` characters is not redacted, since it would
blot out ordinary text. Redaction cannot see a value transformed (encoded in
base64, split, hashed, reversed, or printed a character at a time): a
command that does so shows it, and the model reads what it shows.
"""

from __future__ import annotations

import json
import re
import socket
from collections.abc import Callable, Iterator
from dataclasses import dataclass, field
from typing import Any
from urllib.parse import urlsplit

import httpx

import relay
from treg import public

# What a secret is sealed for, so no other credential's key opens it (`github_client.seal`)
PURPOSE = "account secret"
# A secret's name: an environment variable's, in capitals
NAME = re.compile(r"^[A-Z][A-Z0-9_]{0,63}$")
# The most bytes a value takes, as UTF-8, and the most secrets an account keeps
VALUE_MOST_BYTES = 8192
SECRETS_MOST = 50
# A value shorter than this is not redacted from what the model reads, since it would blot out ordinary text
REDACTED_SHORTEST = 4
# Where a request names a secret, to be replaced by its value on the way out
PLACEHOLDER = re.compile(r"\{\{\s*secret:([A-Za-z0-9_]+)\s*\}\}")
# Name beginnings the platform keeps for itself: Moody's and Selkies' variables, Modal's, the session's runtime and
# sound paths, the dynamic linker's, the locale's, the shell's own functions, and the certificate files
RESERVED_PREFIXES = ("MOODY_", "SELKIES_", "MODAL_", "XDG_", "LD_", "LC_", "BASH_", "PULSE_", "PIPEWIRE_", "SSL_", "TURN_")
# Names a shell, its programs, and their interpreters read, which a secret of that name would break or take over
SHELL_NAMES = frozenset({
    "PATH", "HOME", "USER", "LOGNAME", "SHELL", "PWD", "OLDPWD", "IFS", "TERM", "LANG", "LANGUAGE", "TZ", "TMPDIR",
    "HOSTNAME", "ENV", "BASH_ENV", "PS1", "PS2", "PS3", "PS4", "PROMPT_COMMAND", "SHLVL", "MAIL", "DISPLAY",
    "WAYLAND_DISPLAY", "PYTHONPATH", "PYTHONHOME", "PYTHONSTARTUP", "NODE_OPTIONS", "NODE_PATH", "PERL5LIB",
    "PERL5OPT", "RUBYOPT", "GIT_DIR", "GIT_WORK_TREE",
})
# What a session's entrypoint writes for every command it runs (`addons/base/container-entrypoint.sh`, its
# `container-env`, which `addons/modal/run.sh` reads after a command's own variables), beyond the prefixes above
SESSION_NAMES = frozenset({
    "CUPS_SERVER", "FAKE_UDEV_LIB", "GALLIUM_DRIVER", "GDK_BACKEND", "LIBGL_KOPPER_DRI2", "LIBUDEV_PACKAGE",
    "LIBUDEV_PKG_VERSION", "MESA_LOADER_DRIVER_OVERRIDE", "MOZ_ENABLE_WAYLAND",
})
# How long one request may take, the most of its answer read, and its body's largest size
REQUEST_SECONDS = 60.0
ANSWER_MOST_BYTES = 8 * 1024 * 1024
BODY_MOST_BYTES = 8 * 1024 * 1024
# The answer headers a request's result names: what the answer is and where a redirect points
ANSWER_HEADERS = ("content-type", "content-length", "location", "retry-after")


def reserved(name: str) -> bool:
    """Whether a name is the platform's: a variable it sets on a machine (`relay.machine_names`), or keeps for itself."""
    return name.startswith(RESERVED_PREFIXES) or name in SHELL_NAMES or name in SESSION_NAMES or name in relay.machine_names()


def value_problem(value: str) -> str | None:
    """Why a value cannot be kept, or nothing: it is empty, too long, or holds a character no variable can."""
    size = len(value.encode("utf-8"))
    if size == 0:
        return "Give the secret a value."
    if size > VALUE_MOST_BYTES:
        return f"A secret's value is at most {VALUE_MOST_BYTES:,} bytes."
    if "\x00" in value:
        return "A secret's value cannot hold a null character."
    return None


def name_problem(name: str) -> str | None:
    """Why a name is not one a secret takes, or nothing: capitals, digits, and underscores, a capital first."""
    if NAME.match(name) is None:
        return "Name it in capitals, digits, and underscores, beginning with a capital, at most 64 characters (like NOTION_TOKEN)."
    return None


def named(text: str) -> list[str]:
    """The secrets a text's placeholders name, in order, each once."""
    return list(dict.fromkeys(PLACEHOLDER.findall(text)))


def placed(text: str, values: dict[str, str]) -> str:
    """A text with every placeholder replaced by its secret's value.

    Raises:
        KeyError: A placeholder names a secret `values` has none of, with its name.
    """
    def value(match: re.Match[str]) -> str:
        return values[match.group(1)]

    return PLACEHOLDER.sub(value, text)


def placed_in(given: Any, values: dict[str, str]) -> Any:
    """A JSON value with the placeholders in every string of it replaced, keys left as they are."""
    if isinstance(given, str):
        return placed(given, values)
    if isinstance(given, list):
        return [placed_in(one, values) for one in given]
    if isinstance(given, dict):
        return {key: placed_in(one, values) for key, one in given.items()}
    return given


def placeholders_in(given: Any) -> Iterator[str]:
    """Every secret a JSON value's strings name, keys included."""
    if isinstance(given, str):
        yield from named(given)
    elif isinstance(given, list):
        for one in given:
            yield from placeholders_in(one)
    elif isinstance(given, dict):
        for key, one in given.items():
            yield from named(str(key))
            yield from placeholders_in(one)


def redact(text: str, values: dict[str, str]) -> str:
    """A text with every exact occurrence of a secret's value, raw or JSON-escaped, replaced by `[secret:NAME]`.

    `values` maps each value to its name. The longest values go first, so a
    value that holds another is replaced whole.
    """
    for value in sorted(values, key=len, reverse=True):
        if len(value) < REDACTED_SHORTEST:
            continue
        mark = f"[secret:{values[value]}]"
        escaped = json.dumps(value)[1:-1]
        text = text.replace(value, mark)
        if escaped != value:
            text = text.replace(escaped, mark)
    return text


@dataclass
class Web:
    """Where `http_request` sends from: an HTTP client that follows no redirect, and how a host is resolved.

    A test hands in a transport and a resolver of its own.
    """

    transport: httpx.BaseTransport | None = None
    resolve: Callable[..., Any] = socket.getaddrinfo
    client: httpx.Client = field(init=False)

    def __post_init__(self) -> None:
        self.client = httpx.Client(transport=self.transport, follow_redirects=False, timeout=REQUEST_SECONDS)

    def send(self, method: str, url: str, headers: dict[str, str], content: bytes) -> tuple[int, dict[str, str], bytes, bool]:
        """Send one request and read its answer, up to `ANSWER_MOST_BYTES`.

        Returns the status, the answer's headers that `ANSWER_HEADERS` names,
        its body, and whether the body was cut at the limit.

        Raises:
            ValueError: The address is not HTTPS, or its host is not public (`treg.public`): never the control
                plane itself, a private network, or a cloud's metadata address.
            httpx.HTTPError: The host did not answer.
        """
        parts = urlsplit(url)
        if parts.scheme != "https" or not parts.hostname:
            raise ValueError("Name an https:// address.")
        if not public(parts.hostname, self.resolve):
            raise ValueError(f"{parts.hostname} is not a public address.")
        with self.client.stream(method, url, headers=headers, content=content or None) as response:
            data = bytearray()
            cut = False
            for chunk in response.iter_bytes():
                data += chunk
                if len(data) > ANSWER_MOST_BYTES:
                    del data[ANSWER_MOST_BYTES:]
                    cut = True
                    break
            kept = {name: response.headers[name] for name in ANSWER_HEADERS if name in response.headers}
            return response.status_code, kept, bytes(data), cut
