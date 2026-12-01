#!/usr/bin/env python3
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""`treg` on a Moody machine: treg's catalog and its tools, through Moody's connector relay.

    treg
    treg catalog search QUERY [--limit N]
    treg catalog get TOOL
    treg call TOOL [--method M] [-p K=V]... [--data DATA | --file FILE] [--content-type TYPE]
                   [-H 'K: V']... [--upload NAME=@FILE | --upload NAME=VALUE]... [--await] [--timeout S]

A person's own instructions for treg are written for treg's CLI, so this takes
the same commands and flags, and a command copied from them runs as it is: the
body from `--data` (`@file`, `@-` for standard input) or `--file`, query
parameters from `-p`, extra headers from `-H` (a model a tool's notes ask
for), and multipart parts from `--upload`, a file where the value starts with
`@` and a plain field otherwise, repeated for a list. The answer is written to
standard output as it came (a JSON answer, or the bytes of a voice line); what
the call cost and its id go to standard error, as `treg: charged $0.0180 ·
call id ...`. `--await` waits for a generation task to settle and prints its
result.

It is Moody's own client, not treg's: it reaches the relay of the control
plane that started this machine (`TREG_URL`, with this machine's token in
`TREG_TOKEN`), which sends each call on with Moody's credential, so no
credential is on this machine (moody/control/relay.py). The relay passes
catalog tools by id and the catalog, and caps what a call and the machine may
spend; a call over the cap is refused by treg with nothing charged, and this
says to ask Moody's agent for it instead.

Exit status: 0 for an answer of 2xx, 1 for a refusal (its body on standard
output, why on standard error), 2 for a command this cannot make.
"""

from __future__ import annotations

import argparse
import json
import mimetypes
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
from pathlib import Path

REQUEST_SECONDS = 600
# The bounds on how often a task's status is asked, whatever its descriptor says
POLL_LEAST_SECONDS = 2.0
POLL_MOST_SECONDS = 15.0


class Refused(Exception):
    """A command this client cannot make, with why."""


def address() -> tuple[str, str]:
    """The relay's address and this machine's token for it.

    Raises:
        Refused: The machine was not started by Moody with them.
    """
    base, token = os.environ.get("TREG_URL", "").rstrip("/"), os.environ.get("TREG_TOKEN", "")
    if not base or not token:
        raise Refused("this machine has no TREG_URL or TREG_TOKEN: treg is reached through Moody, on a machine Moody started")
    return base, token


def request(
    method: str,
    path: str,
    query: list[tuple[str, str]] | None = None,
    headers: dict[str, str] | None = None,
    body: bytes | None = None,
) -> tuple[int, dict[str, str], bytes]:
    """One request to the relay; returns the status, the headers (names lowercase), and the body."""
    base, token = address()
    url = f"{base}/{path.lstrip('/')}" + (f"?{urllib.parse.urlencode(query)}" if query else "")
    sent = urllib.request.Request(url, data=body, method=method, headers={**(headers or {}), "X-Treg-Token": token})
    try:
        with urllib.request.urlopen(sent, timeout=REQUEST_SECONDS) as answer:
            return answer.status, {name.lower(): value for name, value in answer.headers.items()}, answer.read()
    except urllib.error.HTTPError as error:
        return error.code, {name.lower(): value for name, value in error.headers.items()}, error.read()


def pairs(values: list[str], separator: str, what: str) -> list[tuple[str, str]]:
    """`NAME<separator>VALUE` arguments as pairs.

    Raises:
        Refused: one has no separator.
    """
    found = []
    for value in values:
        name, mark, rest = value.partition(separator)
        if not mark or not name.strip():
            raise Refused(f"{what} {value!r} is not NAME{separator.strip()}VALUE")
        found.append((name.strip(), rest.strip() if separator.strip() == ":" else rest))
    return found


def read_value(value: str) -> bytes:
    """A `--data` value: the text itself, a file's bytes for `@path`, or standard input for `@-`."""
    if value == "@-":
        return sys.stdin.buffer.read()
    if value.startswith("@"):
        return Path(value[1:]).expanduser().read_bytes()
    return value.encode()


def multipart(parts: list[tuple[str, str]]) -> tuple[bytes, str]:
    """`--upload` parts as a multipart/form-data body and its content type: `@path` a file, anything else a field."""
    boundary = f"moody{uuid.uuid4().hex}"
    chunks: list[bytes] = []
    for name, value in parts:
        if value.startswith("@"):
            path = Path(value[1:]).expanduser()
            kind = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
            head = f'Content-Disposition: form-data; name="{name}"; filename="{path.name}"\r\nContent-Type: {kind}\r\n\r\n'
            chunks += [f"--{boundary}\r\n".encode(), head.encode(), path.read_bytes(), b"\r\n"]
        else:
            chunks += [f"--{boundary}\r\n".encode(), f'Content-Disposition: form-data; name="{name}"\r\n\r\n'.encode(), value.encode(), b"\r\n"]
    chunks.append(f"--{boundary}--\r\n".encode())
    return b"".join(chunks), f"multipart/form-data; boundary={boundary}"


def dig(value: object, path: str) -> object:
    """The value at a dotted path of a JSON answer, or `None`."""
    for part in [part for part in path.split(".") if part]:
        if isinstance(value, dict):
            value = value.get(part)
        elif isinstance(value, list) and part.isdigit() and int(part) < len(value):
            value = value[int(part)]
        else:
            return None
    return value


def awaited(answer: bytes, descriptor: dict, timeout: float) -> tuple[int, dict[str, str], bytes]:
    """A generation task waited for until it settles, as treg's descriptor says; returns the result's answer.

    Raises:
        Refused: the task ended as a failure, or did not settle in `timeout` seconds (it may still finish).
    """
    task = dig(json.loads(answer), str(descriptor.get("id_from") or "id"))
    if task is None:
        raise Refused("the answer names no task to wait for")
    poll, status = descriptor.get("poll") or {}, descriptor.get("status") or {}
    param = (poll.get("param") or {}).get("name") or "id"
    interval = min(max(float(descriptor.get("interval") or POLL_LEAST_SECONDS), POLL_LEAST_SECONDS), POLL_MOST_SECONDS)
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        time.sleep(interval)
        code, _, body = request("GET", f"call/{poll.get('endpoint')}", [(param, str(task))])
        if code >= 400:
            continue
        settled = json.loads(body)
        state = str(dig(settled, str(status.get("path") or "status")) or "")
        if state in [str(one) for one in status.get("failure") or []]:
            raise Refused(f"the task {task} ended as {state}; its reserve is refunded")
        if state in [str(one) for one in status.get("success") or []]:
            how = descriptor.get("result") or {}
            if how.get("fetch"):
                fetching = how.get("fetch_param") or {}
                value = dig(settled, str(fetching["value_from"])) if fetching.get("value_from") else task
                return request("GET", f"call/{how['fetch']}", [(fetching.get("name") or "id", str(value))])
            return 200, {"content-type": "application/json"}, json.dumps(dig(settled, str(how.get("path") or "output"))).encode()
    raise Refused(f"the task {task} had not settled after {timeout:g} s; it may still finish: ask Moody's agent to check it")


def call(options: argparse.Namespace) -> tuple[int, dict[str, str], bytes]:
    """`treg call`: the request its flags describe, waited for where `--await` asks."""
    headers = dict(pairs(options.header, ":", "the header"))
    body = None
    if options.upload:
        body, headers["Content-Type"] = multipart(pairs(options.upload, "=", "the upload"))
    elif options.data is not None or options.file is not None:
        body = read_value(options.data) if options.data is not None else Path(options.file).expanduser().read_bytes()
        if options.content_type:
            headers["Content-Type"] = options.content_type
        else:
            try:
                json.loads(body)
                headers["Content-Type"] = "application/json"
            except ValueError:
                headers["Content-Type"] = "application/octet-stream"
    method = options.method or ("POST" if body is not None else "GET")
    code, answered, content = request(method.upper(), f"call/{options.target}", pairs(options.query, "=", "the query parameter"), headers, body)
    descriptor = answered.get("x-treg-async")
    if options.wait and code < 400 and descriptor:
        tell(answered)
        return awaited(content, json.loads(descriptor), options.timeout)
    return code, answered, content


def tell(answered: dict[str, str]) -> None:
    """What a call cost and its id, on standard error, as treg's CLI says them."""
    cost, call_id = answered.get("x-treg-cost-micro"), answered.get("x-treg-call-id", "")
    if cost and cost.lstrip("-").isdigit():
        print(f"treg: charged ${int(cost) / 1_000_000:.4f}" + (f" · call id {call_id}" if call_id else ""), file=sys.stderr)


def main() -> int:
    """Run the command asked for."""
    parser = argparse.ArgumentParser(prog="treg", description="treg's catalog and tools, through Moody's relay.")
    commands = parser.add_subparsers(dest="command")
    catalog = commands.add_parser("catalog").add_subparsers(dest="what", required=True)
    search = catalog.add_parser("search")
    search.add_argument("query", nargs="+")
    search.add_argument("--limit", type=int, default=8)
    catalog.add_parser("get").add_argument("tool")
    called = commands.add_parser("call")
    called.add_argument("target")
    called.add_argument("--method")
    called.add_argument("-p", "--query", action="append", default=[])
    called.add_argument("--data")
    called.add_argument("--file")
    called.add_argument("--content-type")
    called.add_argument("-H", "--header", action="append", default=[])
    called.add_argument("--upload", action="append", default=[])
    called.add_argument("--await", dest="wait", action="store_true")
    called.add_argument("--timeout", type=float, default=900.0)
    options = parser.parse_args()
    try:
        if options.command is None:
            code, answered, content = request("GET", "home")
        elif options.command == "catalog" and options.what == "search":
            code, answered, content = request("GET", "catalog/search", [("q", " ".join(options.query)), ("limit", str(options.limit))])
        elif options.command == "catalog":
            code, answered, content = request("GET", f"catalog/endpoints/{urllib.parse.quote(options.tool, safe='')}")
        else:
            code, answered, content = call(options)
    except (Refused, OSError, ValueError) as error:
        print(f"treg: {error}", file=sys.stderr)
        return 2
    tell(answered)
    sys.stdout.buffer.write(content)
    if content and not content.endswith(b"\n") and answered.get("content-type", "").startswith(("application/json", "text/")):
        sys.stdout.buffer.write(b"\n")
    if code >= 400:
        if code == 402 and b"route_max_cost" in content:
            print("treg: Moody lets one call from a machine spend so much; ask Moody's agent to make this call (treg_call), which asks the person first", file=sys.stderr)
        print(f"treg: refused ({code})", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
