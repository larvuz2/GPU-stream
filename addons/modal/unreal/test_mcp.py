# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""`selkies-modal-unreal-mcp` (`mcp.py`) against a stand-in of the editor's MCP server.

The stand-in answers as Unreal MCP on 5.9 was seen to on a T4: an `initialize` that hands out an
`Mcp-Session-Id`, the four tools of its tool search, toolsets listed as `- Name: description` lines,
and a toolset's tools described as JSON text.
"""

from __future__ import annotations

import base64
import json
import os
import subprocess
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

MCP = Path(__file__).resolve().parent / "mcp.py"
PNG = base64.b64encode(b"\x89PNG\r\n\x1a\nstand-in").decode()
LISTING = (
    "- EditorToolset.ActorToolset: Provides tools for inspecting and modifying actors.\n"
    "- SequencerScripting.MovieSceneSectionExtensions: Reads and edits section channels, keys, ranges\n"
    "and evaluation settings.\n"
    "- SceneCaptureToolset.SceneCaptureToolset: Captures viewports and scenes.\n"
)
DESCRIBED = {
    "toolsets": {
        "EditorToolset.ActorToolset": {
            "name": "EditorToolset.ActorToolset",
            "description": "Provides tools for inspecting and modifying actors.",
            "tools": [
                {"name": "EditorToolset.ActorToolset.GetActorTransform", "description": "Returns the position.\nMore.", "annotations": {"accessMode": "read"}},
                {"name": "EditorToolset.ActorToolset.SetActorTransform", "description": "Updates the position.", "annotations": {"accessMode": "write"}},
            ],
        }
    }
}


class Server(BaseHTTPRequestHandler):
    """The editor's MCP endpoint, as far as the client reaches it; every call it was sent is in `calls`."""

    calls: list[dict] = []
    sessions: list[str] = []
    ended: list[str] = []

    def log_message(self, *_: object) -> None:
        pass

    def do_DELETE(self) -> None:
        Server.ended.append(self.headers.get("Mcp-Session-Id", ""))
        self.send_response(200)
        self.end_headers()

    def do_POST(self) -> None:
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        method = body["method"]
        if method != "initialize" and self.headers.get("Mcp-Session-Id") not in Server.sessions:
            self.send_response(400)
            self.end_headers()
            self.wfile.write(b"no session")
            return
        if method == "notifications/initialized":
            self.send_response(202)
            self.end_headers()
            return
        result: dict = {}
        if method == "initialize":
            Server.sessions.append(f"s{len(Server.sessions)}")
            result = {"protocolVersion": "2025-06-18", "capabilities": {"tools": {}}}
        elif method == "tools/call":
            name, arguments = body["params"]["name"], body["params"]["arguments"]
            Server.calls.append({"name": name, "arguments": arguments})
            if name == "list_toolsets":
                result = {"content": [{"type": "text", "text": LISTING}]}
            elif name == "describe_toolsets":
                result = {"content": [{"type": "text", "text": json.dumps(DESCRIBED)}]}
            elif arguments.get("tool_name", "").endswith("CaptureEditorViewport"):
                result = {"content": [{"type": "text", "text": "captured"}, {"type": "image", "mimeType": "image/png", "data": PNG}]}
            elif arguments.get("tool_name", "").endswith("GetPlaybackEnd"):
                result = {"content": [{"type": "text", "text": "{\"returnValue\":48}"}], "structuredContent": {"returnValue": 48}}
            elif arguments.get("tool_name", "").endswith("Fails"):
                result = {"content": [{"type": "text", "text": "No actor named Door"}], "isError": True}
            else:
                result = {"content": [{"type": "text", "text": "x" * 20000}], "structuredContent": {"returnValue": 1}}
        payload = json.dumps({"jsonrpc": "2.0", "id": body.get("id"), "result": result}).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        if method == "initialize":
            self.send_header("Mcp-Session-Id", Server.sessions[-1])
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)


@pytest.fixture
def editor(tmp_path: Path) -> dict[str, str]:
    """The stand-in server on a free loopback port, and the environment that points the client at it."""
    Server.calls, Server.sessions, Server.ended = [], [], []
    server = ThreadingHTTPServer(("127.0.0.1", 0), Server)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    project = tmp_path / "project"
    stand_ins = tmp_path / "bin"
    stand_ins.mkdir()
    helper = stand_ins / "selkies-modal-project"
    helper.write_text(f"#!/bin/sh\necho {project}\n")
    helper.chmod(0o755)
    yield {
        **os.environ,
        "MOODY_UNREAL_MCP_URL": f"http://127.0.0.1:{server.server_address[1]}/mcp",
        "PATH": f"{stand_ins}:{os.environ['PATH']}",
        "PROJECT": str(project),
    }
    server.shutdown()


def mcp(environment: dict[str, str], *arguments: str) -> tuple[int, dict]:
    """Run the client and return its status and the JSON it printed last."""
    ran = subprocess.run([sys.executable, str(MCP), *arguments], capture_output=True, text=True, env=environment)
    return ran.returncode, json.loads(ran.stdout.strip().splitlines()[-1])


def test_toolsets_are_listed_one_line_each_and_found_by_words_in_any_case(editor: dict[str, str]) -> None:
    status, listed = mcp(editor, "toolsets")
    assert status == 0 and listed["count"] == 3
    assert listed["toolsets"][1] == "SequencerScripting.MovieSceneSectionExtensions: Reads and edits section channels, keys, ranges"
    status, found = mcp(editor, "toolsets", "--match", "KEYS", "evaluation")
    assert [line.split(":")[0] for line in found["toolsets"]] == ["SequencerScripting.MovieSceneSectionExtensions"]
    assert Server.ended == ["s0", "s1"], "every command ends the session it opened"


def test_a_toolset_is_described_one_line_per_tool_with_whether_it_reads_or_writes(editor: dict[str, str]) -> None:
    status, described = mcp(editor, "describe", "EditorToolset.ActorToolset")
    assert status == 0
    assert described["toolsets"]["EditorToolset.ActorToolset"]["tools"] == [
        "GetActorTransform (read): Returns the position.",
        "SetActorTransform (write): Updates the position.",
    ]


def test_a_call_names_its_toolset_and_passes_arguments_given_as_json_or_base64(editor: dict[str, str]) -> None:
    arguments = {"actor": {"refPath": "/Game/Maps/Main.Main:PersistentLevel.Door"}}
    mcp(editor, "call", "EditorToolset.ActorToolset.GetActorTransform", json.dumps(arguments))
    encoded = base64.b64encode(json.dumps(arguments).encode()).decode()
    mcp(editor, "call", "EditorToolset.ActorToolset.GetActorTransform", "--arguments-base64", encoded)
    expected = {"toolset_name": "EditorToolset.ActorToolset", "tool_name": "EditorToolset.ActorToolset.GetActorTransform", "arguments": arguments}
    assert Server.calls == [{"name": "call_tool", "arguments": expected}] * 2


def test_long_text_is_cut_with_the_whole_kept_and_a_picture_is_written_to_a_file_never_printed(editor: dict[str, str]) -> None:
    status, long = mcp(editor, "call", "PerfToolset.StatsToolset.Dump")
    assert status == 0 and long["structured"] == {"returnValue": 1}
    assert len(long["text"]) < 13000 and Path(long["full_text"]).read_text() == "x" * 20000
    status, captured = mcp(editor, "call", "SceneCaptureToolset.SceneCaptureToolset.CaptureEditorViewport")
    assert status == 0 and captured["text"] == "captured"
    (picture,) = captured["files"]
    assert picture.startswith(str(Path(editor["PROJECT"]) / "renders" / "mcp")) and Path(picture).read_bytes().startswith(b"\x89PNG")
    assert PNG not in json.dumps(captured)


def test_a_tool_error_bad_arguments_and_a_closed_editor_each_say_what_happened(editor: dict[str, str]) -> None:
    status, failed = mcp(editor, "call", "EditorToolset.ActorToolset.Fails", "{}")
    assert status == 1 and not failed["ok"] and failed["text"] == "No actor named Door"
    status, refused = mcp(editor, "call", "EditorToolset.ActorToolset.GetLabel", "[1, 2]")
    assert status == 2 and "JSON object" in refused["error"]
    status, closed = mcp({**editor, "MOODY_UNREAL_MCP_URL": "http://127.0.0.1:9/mcp"}, "toolsets")
    assert status == 3 and "not answering" in closed["error"]


def test_text_that_only_repeats_the_structured_answer_is_left_out(editor: dict[str, str]) -> None:
    status, answer = mcp(editor, "call", "SequencerScripting.MovieSceneSequenceExtensions.GetPlaybackEnd", "{}")
    assert status == 0 and answer["structured"] == {"returnValue": 48} and "text" not in answer
