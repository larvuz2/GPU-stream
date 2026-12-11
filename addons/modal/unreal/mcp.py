#!/usr/bin/env python3
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Epic's Unreal MCP, in the Unreal Editor open on this machine, for the agent's commands.

    selkies-modal-unreal-mcp toolsets [--match WORDS]
    selkies-modal-unreal-mcp describe TOOLSET... [--schemas]
    selkies-modal-unreal-mcp tools TOOLSET.TOOL...
    selkies-modal-unreal-mcp call TOOLSET.TOOL [ARGUMENTS_JSON] [--arguments-base64 B64]
    selkies-modal-unreal-mcp catalog [--out FILE]
    selkies-modal-unreal-mcp status [--wait SECONDS]
    selkies-modal-unreal-mcp index CATALOG [--out FILE]

The editor serves Unreal MCP (the engine's `ModelContextProtocol` plugin) on
loopback, `MCP_URL`, from the flags `unreal/open.sh` starts it with. It has no
authentication of its own; loopback is what guards it, in a Sandbox that runs
one person's session and exposes none of its ports but the stream's. Its
transport is streamable HTTP: an `initialize` request answered with an
`Mcp-Session-Id` header that every later request carries, the `initialized`
notification, the request itself, and a `DELETE` that ends the session. Each
command here is one such session, so nothing is left open between commands.
The editor runs tool calls one at a time on its game thread, so a session sends
one request at a time. A tool call carries a progress token: an editor that
answers it as an event stream sends progress while it works, which keeps a
long call alive past `REQUEST_SECONDS` (a wait for silence, not for the whole
call), and one that answers with one JSON body is read the same, told apart by
the response's content type. A call given up on, after `REQUEST_SECONDS` with
no word or because the command was stopped (`SIGTERM`, `SIGHUP`, `SIGINT`), is
canceled in the editor (`notifications/cancelled`) before the session ends
(`Session`).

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
- `catalog` writes every toolset, every tool's access mode, description, and
  input schema, and the engine's version, to one JSON file (`catalog_of`).
  Moody's agent answers what the editor can do from that file without a
  machine (moody/control/unreal_mcp_catalog.json), so this is run once per
  Unreal release to refresh it.
- `index` writes a catalog as Markdown the agent reads at a glance: the
  toolsets grouped by the module that provides them, each with its count of
  tools and the first line of its description (`index_of`). It needs no
  editor, so the index is made wherever the catalog is.

What the editor answers is printed as one line of JSON, the last line, as
`selkies-modal-unreal-tool` prints: `ok`, the tool's `structured` content
where it gave one, its text where that says more than the structured content
does, and `files`, with `instance`, what the editor's initialize result said
of itself (its engine version and project), where it said that. A picture, a sound, or
other media in an answer is written under `renders/mcp/` in the project folder
and named there, never printed, so no media reaches the agent's context as
text; `preview` shows it and `library_keep` keeps it. Text longer than
`TEXT_LIMIT` is cut there, the whole written beside the media and named in
`full_text`.

Every command that asks the editor takes `--wait SECONDS`: while the editor
is opening (building, starting, or about to reopen what the last session
left), it waits that long for the MCP server to answer, saying on standard
error what the editor is doing (`readiness.py`). It does not wait where no
editor is open or opening, and it never waits for shaders, which compile in
the background while the editor answers. `status` prints how far the editor
is, as one line of JSON (`readiness.state`), and with `--wait` waits the same
way first: what its log says it is doing (`activity`: opening, idle, busy and
building what, silent, or crashed with the fatal line), which needs no answer
from the editor, and `detail`, one plain sentence saying it; with `mode`
(`headless` for the daemon `selkies-modal-unreal-open` starts on a machine
with no GPU, `editor` for the streamed editor, `null` where nothing was
opened), `picture` (`none`, `stream`, or `null`), and `python`, whether
Python can be run in it now (`python_answers`).

Exit status: 0 done, 1 the tool reported an error or the editor refused the
request (the editor's words in `error`), 2 a request this command could not
make, 3 the editor's MCP server is not answering, with what the editor is
doing in `editor` (no editor open, one still starting, or one silent past
`REQUEST_SECONDS`), 4 the command was stopped while the editor worked, and
the editor told to cancel the request; `status` is 0 whatever it finds.
"""

from __future__ import annotations

import argparse
import base64
import binascii
import json
import os
import re
import signal
import subprocess
import sys
import time
import urllib.error
import urllib.request
from collections.abc import Iterable
from itertools import chain
from pathlib import Path

sys.path[:0] = ["/usr/local/share/selkies-modal/unreal", str(Path(__file__).resolve().parent)]

import readiness  # noqa: E402

MCP_URL = os.environ.get("MOODY_UNREAL_MCP_URL", "http://127.0.0.1:8000/mcp")
PROTOCOL_VERSION = "2025-06-18"
# How long the editor may send nothing during one request before it is given up and canceled: a tool runs on the
# editor's game thread, and some (a build, a capture) take minutes, which progress it streams keeps alive
REQUEST_SECONDS = float(os.environ.get("MOODY_UNREAL_MCP_SECONDS", "600"))
# Where an initialize result names the editor that answered: its engine version and project
INSTANCE_META = "com.epicgames.unrealengine/instance"
# How much of a tool's text is printed; the rest is written to a file and named
TEXT_LIMIT = 12000
# How many toolsets the catalog asks the editor to describe, schemas and all, in one request
CATALOG_BATCH = 8
# The editor's MCP server answers a few seconds before its toolsets are registered, listing none meanwhile (seen on a
# T4: an empty list at 70 s, every toolset at 73 s). So an editor started this recently is asked until it lists
# some, for up to `TOOLSETS_SECONDS`, before a command runs
REGISTERING_SECONDS = 300
TOOLSETS_SECONDS = 60
TOOLSETS_POLL_SECONDS = 2
# Epic's toolset that runs Python in the engine, which `editor.py` calls where Remote Control does not answer
PYTHON_TOOLSET = "editor_toolset.toolsets.python_scripting.PythonScriptingTools"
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


class GaveUp(Exception):
    """The command was stopped by a signal while it waited on the editor."""


class Session:
    """One MCP session with the editor: opened, used for requests one at a time, and ended.

    The editor runs tool calls one at a time on its game thread, and a session
    here never has two requests in flight. A tool call carries a progress
    token, so an editor that streams its answer as an event stream sends
    progress while it works, and every event it sends restarts the wait of
    `timeout`, which is for silence rather than for the whole call. An answer
    sent as one JSON body is read as well, told apart by its content type. A
    request given up on (no word within `timeout`, or the command stopped) is
    canceled with `notifications/cancelled`, so the editor does not go on with
    work nobody waits for.

    `instance` is what the editor's initialize result says of itself (its
    engine version and project, as `INSTANCE_META` holds them), or `None`
    where it says nothing.
    """

    def __init__(self, url: str = MCP_URL, timeout: float = REQUEST_SECONDS) -> None:
        self.url = url
        self.timeout = timeout
        self.id: str | None = None
        self.next_id = 1
        self.instance: dict | None = None

    def __enter__(self) -> Session:
        started = self.request(
            "initialize",
            {"protocolVersion": PROTOCOL_VERSION, "capabilities": {}, "clientInfo": {"name": "moody", "version": "1"}},
        )
        named = (started.get("_meta") or {}).get(INSTANCE_META)
        self.instance = named if isinstance(named, dict) else None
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
                if "event-stream" in kind:
                    return answer_in_events(answer, body.get("id"))
                raw = answer.read().decode("utf-8", "replace")
        except urllib.error.HTTPError as error:
            raise Refused(f"the editor's MCP server answered {error.code}: {error.read().decode('utf-8', 'replace')[:500]}") from error
        except TimeoutError as error:
            raise Unavailable(f"no word from it for {self.timeout:g} s") from error
        except (urllib.error.URLError, OSError) as error:
            raise Unavailable(str(getattr(error, "reason", error))) from error
        if not raw.strip():
            return None
        return json.loads(raw)

    def request(self, method: str, params: dict) -> dict:
        """A request and its result; one given up on is canceled with the editor before the failure is raised.

        Raises:
            Refused: The server answered with an error.
            Unavailable: The server did not answer, or went silent for `timeout`.
            GaveUp: The command was stopped while it waited.
        """
        ident = self.next_id
        self.next_id += 1
        try:
            answer = self.post({"jsonrpc": "2.0", "id": ident, "method": method, "params": params}) or {}
        except (Unavailable, GaveUp, KeyboardInterrupt) as error:
            if self.id is not None:
                self.cancel(ident, str(error) or type(error).__name__)
            raise
        if "error" in answer:
            raise Refused(answer["error"].get("message") or json.dumps(answer["error"]))
        return answer.get("result") or {}

    def cancel(self, ident: int, reason: str) -> None:
        """Tell the editor to stop the request `ident`, which nothing waits for any more; best effort, briefly."""
        body = {"jsonrpc": "2.0", "method": "notifications/cancelled", "params": {"requestId": ident, "reason": reason}}
        headers = {"Content-Type": "application/json", "Accept": "application/json, text/event-stream", "Mcp-Session-Id": self.id or ""}
        try:
            urllib.request.urlopen(urllib.request.Request(self.url, json.dumps(body).encode(), headers), timeout=10).close()
        except (urllib.error.URLError, OSError):
            # An editor that cannot take the cancellation either has ended or ends the session when it is deleted
            pass

    def tool(self, name: str, arguments: dict) -> dict:
        """Call one of the server's own tools (`call_tool` and the three that describe), with a token for its progress."""
        return self.request("tools/call", {"name": name, "arguments": arguments, "_meta": {"progressToken": f"moody-{self.next_id}"}})


def answer_in_events(stream: Iterable[bytes], ident: object) -> dict | None:
    """The response to request `ident` in an event stream, read as it arrives, saying its progress on standard error.

    Each event is its `data:` lines joined, one JSON-RPC message. Progress
    notifications are said as they come; anything else the server sends
    before the response (its log, a request of its own) is passed over.
    """
    data: list[str] = []
    # A blank line ends each event; the end of the stream ends the last one
    for raw in chain(stream, [b""]):
        line = raw.decode("utf-8", "replace").rstrip("\r\n")
        if line.startswith("data:"):
            data.append(line[5:].removeprefix(" "))
            continue
        if line or not data:
            continue
        message = json.loads("\n".join(data))
        data = []
        if message.get("id") == ident and ("result" in message or "error" in message):
            return message
        if message.get("method") == "notifications/progress":
            said = message.get("params") or {}
            done = f"{said.get('progress', '?')}" + (f"/{said['total']}" if said.get("total") is not None else "")
            print(f"selkies-modal-unreal-mcp: {said.get('message') or 'working'} ({done})", file=sys.stderr, flush=True)
    return None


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


def registered(seconds: float = TOOLSETS_SECONDS) -> list[dict[str, str]]:
    """The editor's toolsets, asked again while it lists none, for up to `seconds`: the moments after its server answers.

    Each ask is a session of its own, ended before the command's own session
    opens, so whatever the server remembers of what a session was listed
    never thins the command's answer.
    """
    deadline = time.monotonic() + seconds
    while True:
        with Session() as asking:
            listed = toolsets(text_of(asking.tool("list_toolsets", {})))
        if listed or time.monotonic() >= deadline:
            return listed
        time.sleep(TOOLSETS_POLL_SECONDS)


def engine_version(build: Path = Path("/opt/unreal/Engine/Build/Build.version")) -> str:
    """The installed engine's version as Epic's `Build.version` names it (`5.9.0 (++UE5+Release-5.9)`), or empty."""
    try:
        found = json.loads(build.read_text())
    except (OSError, ValueError):
        return ""
    return f"{found.get('MajorVersion')}.{found.get('MinorVersion')}.{found.get('PatchVersion')} ({found.get('BranchName', '')})"


def catalog_of(session: Session, batch: int = CATALOG_BATCH) -> dict:
    """Every toolset with its tools, each tool's access mode, description, and input schema, in the order listed.

    `describe_toolsets` with schemas is asked a few toolsets at a time, so no
    one answer grows past what the editor writes at once.

    Raises:
        Refused: the editor refused a description, or answered one in another shape.
    """
    listed = toolsets(text_of(session.tool("list_toolsets", {})))
    described: dict = {}
    for start in range(0, len(listed), batch):
        names = [entry["name"] for entry in listed[start : start + batch]]
        result = session.tool("describe_toolsets", {"toolset_names": names, "include_schemas": True})
        try:
            described.update(json.loads(text_of(result))["toolsets"])
        except (json.JSONDecodeError, KeyError, TypeError) as error:
            raise Refused(f"the editor described {', '.join(names)} in a shape this does not read: {error}") from error
    found = []
    for entry in listed:
        toolset = described.get(entry["name"]) or {}
        found.append({
            "name": entry["name"],
            "description": (toolset.get("description") or entry["description"]).strip(),
            "tools": [
                {
                    "name": tool["name"],
                    "mode": (tool.get("annotations") or {}).get("accessMode", ""),
                    "description": (tool.get("description") or "").strip(),
                    "input_schema": tool.get("inputSchema") or tool.get("input_schema") or {},
                }
                for tool in toolset.get("tools") or []
            ],
        })
    return {
        "captured_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "engine": engine_version(),
        "toolsets": found,
    }


def catalog_text(catalog: dict) -> str:
    """A catalog as the file keeps it: valid JSON with one toolset to a line, so a new release reads as a diff of lines."""
    head = {key: value for key, value in catalog.items() if key != "toolsets"}
    lines = [json.dumps(entry, separators=(",", ":"), ensure_ascii=False) for entry in catalog.get("toolsets") or []]
    opening = json.dumps(head, ensure_ascii=False)[:-1]
    return opening + (', "toolsets": [\n' if head else '{"toolsets": [\n') + ",\n".join(lines) + "\n]}\n"


def index_of(catalog: dict) -> str:
    """A catalog as Markdown: the toolsets by the module providing them, each with its tools' count and first line."""
    toolsets = catalog.get("toolsets") or []
    groups: dict[str, list[dict]] = {}
    for entry in toolsets:
        groups.setdefault(entry["name"].split(".", 1)[0], []).append(entry)
    tools = sum(len(entry.get("tools") or []) for entry in toolsets)
    lines = [
        "# Unreal MCP catalog",
        "",
        f"Every toolset of Epic's Unreal MCP in Unreal {catalog.get('engine') or '(version unknown)'}, captured "
        f"{(catalog.get('captured_at') or '')[:10]} from a live editor: {len(toolsets)} toolsets, {tools} tools. "
        "`unreal_mcp` with no engine_id answers `toolsets`, `describe`, and `schema` from the whole catalog, inputs and "
        "all; a running editor is needed only to `call` a tool. Made by `selkies-modal-unreal-mcp index`.",
    ]
    for module in sorted(groups):
        lines += ["", f"## {module}", ""]
        for entry in groups[module]:
            first = ((entry.get("description") or "").strip().splitlines() or [""])[0]
            lines.append(f"- `{entry['name']}` ({len(entry.get('tools') or [])}): {first}".rstrip(": "))
    return "\n".join(lines) + "\n"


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
    if options.command == "catalog":
        made = catalog_of(session)
        out = Path(options.out) if options.out else project_folder() / "renders" / "mcp" / "catalog.json"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(catalog_text(made))
        tools = sum(len(entry["tools"]) for entry in made["toolsets"])
        return {"ok": True, "file": str(out), "toolsets": len(made["toolsets"]), "tools": tools, "engine": made["engine"]}
    toolset, _, _ = options.tool.rpartition(".")
    arguments = {"tool_name": options.tool, "arguments": arguments_of(options)}
    if toolset:
        arguments["toolset_name"] = toolset
    return answer_of(session.tool("call_tool", arguments), options.tool)


def python_answers(found: dict) -> bool:
    """Whether Python can be run in what is open: its Remote Control answers, or its MCP lists Epic's Python toolset.

    The streamed editor runs Python through Remote Control (`editor.py`); the
    daemon may not serve Remote Control, and runs it through `PYTHON_TOOLSET`
    instead, which only an engine with Python enabled lists.
    """
    if found.get("remote_control"):
        return True
    if not found.get("mcp"):
        return False
    try:
        with Session(timeout=10) as asking:
            return any(entry["name"] == PYTHON_TOOLSET for entry in toolsets(text_of(asking.tool("list_toolsets", {}))))
    except (Unavailable, Refused, ValueError):
        return False


def give_up(number: int, _frame: object) -> None:
    """A signal's handler that stops the wait on the editor, so the request is canceled there before the command ends."""
    raise GaveUp(signal.Signals(number).name)


def closed(found: dict, why: str) -> int:
    """Say that the editor's MCP server is not answering, and what the editor is doing instead; returns status 3."""
    engine = "Unreal Engine's" if found.get("mode") == "headless" else "The Unreal Editor's"
    print(json.dumps({
        "ok": False,
        "error": f"{engine} MCP server is not answering ({why}). {found['detail']}",
        "editor": found,
    }))
    return 3


def main() -> int:
    """Run the command asked for and print its answer as one line of JSON."""
    parser = argparse.ArgumentParser(description="Epic's Unreal MCP in this machine's open Unreal Editor.")
    commands = parser.add_subparsers(dest="command", required=True)

    def asking(name: str) -> argparse.ArgumentParser:
        """A command that asks the editor, which may wait for it first."""
        made = commands.add_parser(name)
        made.add_argument("--wait", type=float, default=0.0, help="seconds to wait for an editor that is opening")
        return made

    asking("toolsets").add_argument("--match", nargs="+", default=[])
    describe = asking("describe")
    describe.add_argument("toolset", nargs="+")
    describe.add_argument("--schemas", action="store_true")
    asking("tools").add_argument("tool", nargs="+")
    call = asking("call")
    call.add_argument("tool")
    call.add_argument("arguments", nargs="?", default="")
    call.add_argument("--arguments-base64", default="")
    asking("catalog").add_argument("--out", default="")
    asking("status")
    indexed = commands.add_parser("index")
    indexed.add_argument("catalog")
    indexed.add_argument("--out", default="")
    options = parser.parse_args()
    if options.command == "index":
        try:
            made = index_of(json.loads(Path(options.catalog).read_text()))
        except (OSError, ValueError, KeyError) as error:
            print(json.dumps({"ok": False, "error": f"{options.catalog} is not a catalog: {error}"}))
            return 2
        if not options.out:
            sys.stdout.write(made)
            return 0
        Path(options.out).write_text(made)
        print(json.dumps({"ok": True, "file": options.out}))
        return 0
    found = readiness.wait(options.wait, "mcp") if options.wait > 0 else None
    if options.command == "status":
        found = found or readiness.state()
        print(json.dumps({"ok": True, **found, "python": python_answers(found)}))
        return 0
    if found is not None and not found["mcp"]:
        return closed(found, f"after waiting {options.wait:g} s")
    for stop in (signal.SIGTERM, signal.SIGHUP):
        signal.signal(stop, give_up)
    try:
        if options.command in ("toolsets", "catalog") or (found and (found.get("seconds") or 0) < REGISTERING_SECONDS):
            registered()
        with Session() as session:
            answer = run(options, session)
            if session.instance is not None:
                answer["instance"] = session.instance
    except (GaveUp, KeyboardInterrupt):
        print(json.dumps({"ok": False, "error": "stopped while the editor worked; the editor was told to cancel the request"}))
        return 4
    except ValueError as error:
        print(json.dumps({"ok": False, "error": str(error)}))
        return 2
    except Unavailable as error:
        return closed(readiness.state(), str(error))
    except Refused as error:
        print(json.dumps({"ok": False, "error": str(error)}))
        return 1
    print(json.dumps(answer))
    return 0 if answer.get("ok") else 1


if __name__ == "__main__":
    sys.exit(main())
