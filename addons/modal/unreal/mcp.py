#!/usr/bin/env python3
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Epic's Unreal MCP, in the Unreal Editor open on this machine, for the agent's commands.

    selkies-modal-unreal-mcp toolsets [--match WORDS]
    selkies-modal-unreal-mcp describe TOOLSET... [--schemas]
    selkies-modal-unreal-mcp tools TOOLSET.TOOL...
    selkies-modal-unreal-mcp call TOOLSET.TOOL [ARGUMENTS_JSON] [--arguments-base64 B64]

The editor serves Unreal MCP (the engine's `ModelContextProtocol` plugin) on
loopback, `MCP_URL`, from the flags `unreal/open.sh` starts it with. It has no
authentication of its own; loopback is what guards it, in a Sandbox that runs
one person's session and exposes none of its ports but the stream's. Its
transport is streamable HTTP: an `initialize` request answered with an
`Mcp-Session-Id` header that every later request carries, the `initialized`
notification, the request itself, and a `DELETE` that ends the session. Each
command here is one such session, so nothing is left open between commands.

The server lists four tools, as Epic's tool search does by default:
`list_toolsets`, `describe_toolsets`, `describe_tools`, and `call_tool`. Every
other tool (about a hundred toolsets on 5.9: actors, assets, levels,
materials, meshes, Blueprints, Sequencer, Control Rig, Niagara, PCG, UMG, the
console and the log, profiling, automation tests, scene capture, source
control, Python) is reached through those, by its full name,
`Toolset.Tool` (`EditorToolset.ActorToolset.GetActorTransform`). Each tool says
whether it reads, writes, or executes (`accessMode`).

- `toolsets` lists them, one line each: the name and the first line of its
  description; `--match` keeps those whose name or description holds every
  word given.
- `describe` lists the tools of toolsets, one line each: the tool's short name,
  its access mode, and the first line of its description; with `--schemas`, the
  server's whole answer, inputs and outputs included.
- `tools` gives the full input schema of tools named in full.
- `call` runs one tool with its arguments, a JSON object, given as an argument
  or base64 (`--arguments-base64`), which a caller that cannot quote JSON for
  a shell passes instead.

What the editor answers is printed as one line of JSON, the last line, as
`selkies-modal-unreal-tool` prints: `ok`, the tool's `structured` content
where it gave one, its text where that says more than the structured content
does, and `files`. A picture, a sound, or
other media in an answer is written under `renders/mcp/` in the project folder
and named there, never printed, so no media reaches the agent's context as
text; `preview` shows it and `library_keep` keeps it. Text longer than
`TEXT_LIMIT` is cut there, the whole written beside the media and named in
`full_text`.

Exit status: 0 done, 1 the tool reported an error or the editor refused the
request (the editor's words in `error`), 2 a request this command could not
make, 3 the editor's MCP server is not answering (no editor open yet, or one
still starting).
"""

from __future__ import annotations

import argparse
import base64
import binascii
import json
import os
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

MCP_URL = os.environ.get("MOODY_UNREAL_MCP_URL", "http://127.0.0.1:8000/mcp")
PROTOCOL_VERSION = "2025-06-18"
# How long one request may take: a tool runs on the editor's game thread, and some (a build, a capture) take minutes
REQUEST_SECONDS = 600
# How much of a tool's text is printed; the rest is written to a file and named
TEXT_LIMIT = 12000
# A toolset in list_toolsets' text: a line that starts it, its description running on until the next
TOOLSET_LINE = re.compile(r"^- ([A-Za-z0-9_.]+): ?(.*)$")
# The suffix each media type is written with
SUFFIXES = {
    "image/png": ".png",
    "image/jpeg": ".jpg",
    "image/webp": ".webp",
    "audio/ogg": ".ogg",
    "audio/wav": ".wav",
    "audio/mpeg": ".mp3",
}


class Unavailable(Exception):
    """The editor's MCP server did not answer: no editor is open, or it is still starting."""


class Refused(Exception):
    """The server answered with a JSON-RPC error, in its own words."""


class Session:
    """One MCP session with the editor: opened, used for requests, and ended."""

    def __init__(self, url: str = MCP_URL, timeout: float = REQUEST_SECONDS) -> None:
        self.url = url
        self.timeout = timeout
        self.id: str | None = None
        self.next_id = 1

    def __enter__(self) -> Session:
        self.request(
            "initialize",
            {"protocolVersion": PROTOCOL_VERSION, "capabilities": {}, "clientInfo": {"name": "moody", "version": "1"}},
        )
        self.post({"jsonrpc": "2.0", "method": "notifications/initialized"})
        return self

    def __exit__(self, *_: object) -> None:
        if self.id is None:
            return
        try:
            urllib.request.urlopen(
                urllib.request.Request(self.url, method="DELETE", headers={"Mcp-Session-Id": self.id}), timeout=10
            ).close()
        except (urllib.error.URLError, OSError):
            # A server that keeps the session past this ends it itself; nothing waits on it
            pass

    def post(self, body: dict) -> dict | None:
        """Send one JSON-RPC message, and return the response to it, from JSON or from an event stream."""
        headers = {"Content-Type": "application/json", "Accept": "application/json, text/event-stream"}
        if self.id is not None:
            headers["Mcp-Session-Id"] = self.id
        request = urllib.request.Request(self.url, json.dumps(body).encode(), headers)
        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as answer:
                self.id = answer.headers.get("Mcp-Session-Id") or self.id
                kind = answer.headers.get("Content-Type", "")
                raw = answer.read().decode("utf-8", "replace")
        except urllib.error.HTTPError as error:
            raise Refused(f"the editor's MCP server answered {error.code}: {error.read().decode('utf-8', 'replace')[:500]}") from error
        except (urllib.error.URLError, OSError) as error:
            raise Unavailable(str(getattr(error, "reason", error))) from error
        if not raw.strip():
            return None
        if "event-stream" in kind:
            messages = [json.loads(line[5:]) for line in raw.splitlines() if line.startswith("data:") and line[5:].strip()]
            answers = [message for message in messages if message.get("id") == body.get("id")]
            return answers[-1] if answers else None
        return json.loads(raw)

    def request(self, method: str, params: dict) -> dict:
        """A request and its result.

        Raises:
            Refused: The server answered with an error.
        """
        ident = self.next_id
        self.next_id += 1
        answer = self.post({"jsonrpc": "2.0", "id": ident, "method": method, "params": params}) or {}
        if "error" in answer:
            raise Refused(answer["error"].get("message") or json.dumps(answer["error"]))
        return answer.get("result") or {}

    def tool(self, name: str, arguments: dict) -> dict:
        """Call one of the server's own tools (`call_tool` and the three that describe)."""
        return self.request("tools/call", {"name": name, "arguments": arguments})


def text_of(result: dict) -> str:
    """The text parts of a tool's result, joined."""
    return "\n".join(part.get("text", "") for part in result.get("content") or [] if part.get("type") == "text")


def toolsets(listing: str) -> list[dict[str, str]]:
    """The toolsets in `list_toolsets`' text: each one's name and description."""
    found: list[dict[str, str]] = []
    for line in listing.splitlines():
        start = TOOLSET_LINE.match(line)
        if start:
            found.append({"name": start.group(1), "description": start.group(2).strip()})
        elif found:
            found[-1]["description"] = (found[-1]["description"] + "\n" + line).strip()
    return found


def matching(found: list[dict[str, str]], words: str) -> list[dict[str, str]]:
    """The toolsets whose name or description holds every one of `words`, regardless of case."""
    wanted = words.lower().split()
    return [entry for entry in found if all(word in f"{entry['name']} {entry['description']}".lower() for word in wanted)]


def briefly(described: str) -> dict | None:
    """`describe_toolsets`' answer as one line per tool: short name, access mode, and what it does; nothing where it is not that answer."""
    try:
        found = json.loads(described)["toolsets"]
    except (json.JSONDecodeError, KeyError, TypeError):
        return None
    return {
        name: {
            "description": (toolset.get("description") or "").splitlines()[0] if toolset.get("description") else "",
            "tools": [
                f"{tool['name'].rsplit('.', 1)[-1]} ({(tool.get('annotations') or {}).get('accessMode', '?')}): "
                + ((tool.get("description") or "").splitlines() or [""])[0]
                for tool in toolset.get("tools") or []
            ],
        }
        for name, toolset in found.items()
    }


def project_folder() -> Path:
    """The session's project folder (`selkies-modal-project`), or the current directory outside a session."""
    try:
        return Path(subprocess.run(["selkies-modal-project"], capture_output=True, text=True, check=True).stdout.strip())
    except (OSError, subprocess.CalledProcessError):
        return Path.cwd()


def keep_media(result: dict, name: str) -> list[str]:
    """Write the media parts of a result under `renders/mcp/`, and return their paths."""
    written = []
    stem = re.sub(r"[^A-Za-z0-9_.-]", "_", name.rsplit(".", 1)[-1]) + time.strftime("-%Y%m%d-%H%M%S")
    folder = project_folder() / "renders" / "mcp"
    for index, part in enumerate(result.get("content") or []):
        if part.get("type") not in ("image", "audio") or not part.get("data"):
            continue
        folder.mkdir(parents=True, exist_ok=True)
        path = folder / f"{stem}-{index}{SUFFIXES.get(part.get('mimeType', ''), '.bin')}"
        path.write_bytes(base64.b64decode(part["data"]))
        written.append(str(path))
    return written


def answer_of(result: dict, name: str) -> dict:
    """What a call prints: whether it worked, its text (cut where long, the whole kept), and its media as files."""
    text = text_of(result)
    answer: dict = {"ok": not result.get("isError"), "files": keep_media(result, name)}
    if len(text) > TEXT_LIMIT:
        folder = project_folder() / "renders" / "mcp"
        folder.mkdir(parents=True, exist_ok=True)
        whole = folder / f"{re.sub(r'[^A-Za-z0-9_.-]', '_', name)}-{time.strftime('%Y%m%d-%H%M%S')}.txt"
        whole.write_text(text)
        answer["full_text"] = str(whole)
        text = text[:TEXT_LIMIT] + f"\n[cut at {TEXT_LIMIT} of {len(text)} characters; the whole is in full_text]"
    structured = result.get("structuredContent")
    if structured is not None:
        answer["structured"] = structured
    # Unreal MCP writes a tool's structured answer as its text as well; once is enough for the agent to read
    if structured is None or "full_text" in answer or not same_json(text, structured):
        answer["text"] = text
    return answer


def same_json(text: str, value: object) -> bool:
    """Whether `text` is the JSON of `value`."""
    try:
        return json.loads(text) == value
    except json.JSONDecodeError:
        return False


def arguments_of(options: argparse.Namespace) -> dict:
    """A call's arguments, from JSON or base64-encoded JSON; nothing given is an empty object.

    Raises:
        ValueError: They are not a JSON object.
    """
    if options.arguments_base64:
        try:
            raw = base64.b64decode(options.arguments_base64, validate=True).decode("utf-8")
        except (binascii.Error, UnicodeDecodeError) as error:
            raise ValueError(f"--arguments-base64 is not base64 of UTF-8 text: {error}") from error
    else:
        raw = options.arguments or "{}"
    try:
        parsed = json.loads(raw)
    except json.JSONDecodeError as error:
        raise ValueError(f"the arguments are not JSON: {error}") from error
    if not isinstance(parsed, dict):
        raise ValueError("the arguments are a JSON object, the tool's inputs by name")
    return parsed


def run(options: argparse.Namespace, session: Session) -> dict:
    """Carry out one command in an open session, and return what it prints."""
    if options.command == "toolsets":
        found = toolsets(text_of(session.tool("list_toolsets", {})))
        shown = matching(found, " ".join(options.match)) if options.match else found
        return {
            "ok": True,
            "count": len(shown),
            "of": len(found),
            "toolsets": [f"{entry['name']}: {entry['description'].splitlines()[0] if entry['description'] else ''}" for entry in shown],
        }
    if options.command == "describe":
        result = session.tool("describe_toolsets", {"toolset_names": options.toolset, "include_schemas": options.schemas})
        brief = None if options.schemas or result.get("isError") else briefly(text_of(result))
        return {"ok": True, "toolsets": brief} if brief is not None else answer_of(result, "describe")
    if options.command == "tools":
        return answer_of(session.tool("describe_tools", {"tool_names": options.tool}), "tools")
    toolset, _, _ = options.tool.rpartition(".")
    arguments = {"tool_name": options.tool, "arguments": arguments_of(options)}
    if toolset:
        arguments["toolset_name"] = toolset
    return answer_of(session.tool("call_tool", arguments), options.tool)


def main() -> int:
    """Run the command asked for and print its answer as one line of JSON."""
    parser = argparse.ArgumentParser(description="Epic's Unreal MCP in this machine's open Unreal Editor.")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("toolsets").add_argument("--match", nargs="+", default=[])
    describe = commands.add_parser("describe")
    describe.add_argument("toolset", nargs="+")
    describe.add_argument("--schemas", action="store_true")
    commands.add_parser("tools").add_argument("tool", nargs="+")
    call = commands.add_parser("call")
    call.add_argument("tool")
    call.add_argument("arguments", nargs="?", default="")
    call.add_argument("--arguments-base64", default="")
    options = parser.parse_args()
    try:
        with Session() as session:
            answer = run(options, session)
    except ValueError as error:
        print(json.dumps({"ok": False, "error": str(error)}))
        return 2
    except Unavailable as error:
        print(json.dumps({
            "ok": False,
            "error": f"The Unreal Editor's MCP server is not answering ({error}): no project is open in the editor yet, "
            "or the editor is still starting. selkies-modal-job status unreal-editor says which.",
        }))
        return 3
    except Refused as error:
        print(json.dumps({"ok": False, "error": str(error)}))
        return 1
    print(json.dumps(answer))
    return 0 if answer.get("ok") else 1


if __name__ == "__main__":
    sys.exit(main())
