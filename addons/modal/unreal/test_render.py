# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""The render and editor-Python commands (`render.py`, `python.py`) against a stand-in for the editor's Remote Control.

What runs inside Unreal (`sequence_render.py`) was run in the editor itself, on a T4 with the Third Person
template (`render.py`'s docblock gives the measurements); these hold the parts around it that need no editor.
"""

from __future__ import annotations

import importlib.util
import json
import os
import socket
import subprocess
import sys
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
spec = importlib.util.spec_from_file_location("render", HERE / "render.py")
render = importlib.util.module_from_spec(spec)
spec.loader.exec_module(render)
import editor  # noqa: E402


def free_port() -> int:
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        return probe.getsockname()[1]


def stand_in(reply: dict) -> tuple[HTTPServer, list[dict]]:
    """A Remote Control that answers every call with `reply`, keeping what it was asked."""
    asked: list[dict] = []

    class Handler(BaseHTTPRequestHandler):
        def do_PUT(self) -> None:
            asked.append(json.loads(self.rfile.read(int(self.headers["Content-Length"]))))
            body = json.dumps(reply).encode()
            self.send_response(200)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *_: object) -> None:
            pass

    server = HTTPServer(("127.0.0.1", free_port()), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server, asked


def test_the_final_estimate_comes_from_the_glimpse_frames_own_timestamps_not_its_warm_up(tmp_path: Path) -> None:
    for frame in range(96):
        path = tmp_path / f"{frame:04d}.jpeg"
        path.write_bytes(b"x")
        os.utime(path, (1000 + frame * 0.179, 1000 + frame * 0.179))
    measured = render.final_minutes(tmp_path, 96, 21.2)
    assert measured == render.final_minutes(tmp_path, 96, 60.0) == 2, "a cold editor's warm-up changes nothing"
    slower = tmp_path / "slower"
    slower.mkdir()
    for frame in range(240):
        path = slower / f"{frame:04d}.jpeg"
        path.write_bytes(b"x")
        os.utime(path, (1000 + frame * 0.3, 1000 + frame * 0.3))
    assert render.final_minutes(slower, 240, 80.0) > measured, "a longer, heavier shot takes longer"


def test_the_editors_answer_is_read_from_what_it_printed_and_a_refusal_ends_the_command() -> None:
    shot = {"frames": 96, "fps": 24.0, "level": "/Game/Map.Map", "sequence": "/Game/SEQ.SEQ", "unset": []}
    ran = editor.Ran(["LogPython: hello", render.RESULT_PREFIX + json.dumps(shot)], "", True)
    assert render.answer_of(ran) == shot
    with pytest.raises(SystemExit) as refused:
        render.answer_of(editor.Ran([render.RESULT_PREFIX + json.dumps({"error": "ValueError: not a Level Sequence"})], "", True))
    assert refused.value.code == 1


def test_python_runs_in_the_editor_through_remote_control_and_its_failure_is_told_apart(tmp_path: Path) -> None:
    script = tmp_path / "make.py"
    script.write_text("print('made')\n")
    server, asked = stand_in({"ReturnValue": True, "LogOutput": [{"Output": "made"}]})
    environment = {**os.environ, "MOODY_UNREAL_REMOTE_CONTROL": f"http://127.0.0.1:{server.server_port}"}
    ran = subprocess.run([sys.executable, str(HERE / "python.py"), str(script)], capture_output=True, text=True, env=environment)
    assert (ran.returncode, ran.stdout.strip()) == (0, "made")
    (call,) = asked
    assert call["objectPath"].endswith("Default__PythonScriptLibrary") and str(script) in call["parameters"]["PythonCommand"]
    server.shutdown()

    server, _ = stand_in({"ReturnValue": False, "CommandResult": "Traceback ...\nNameError: name 'x' is not defined"})
    environment["MOODY_UNREAL_REMOTE_CONTROL"] = f"http://127.0.0.1:{server.server_port}"
    raised = subprocess.run([sys.executable, str(HERE / "python.py"), str(script)], capture_output=True, text=True, env=environment)
    assert raised.returncode == 2 and "NameError" in raised.stderr
    server.shutdown()

    environment["MOODY_UNREAL_REMOTE_CONTROL"] = f"http://127.0.0.1:{free_port()}"
    closed = subprocess.run([sys.executable, str(HERE / "python.py"), str(script)], capture_output=True, text=True, env=environment)
    assert closed.returncode == 1 and "not open" in closed.stderr


def test_a_render_whose_frames_are_all_black_says_the_level_is_unlit_and_one_that_shows_something_says_nothing(tmp_path: Path) -> None:
    from PIL import Image

    dark, lit = tmp_path / "dark", tmp_path / "lit"
    dark.mkdir()
    lit.mkdir()
    for index in range(12):
        Image.new("RGB", (32, 18), (1, 1, 2)).save(dark / f"{index:04d}.png")
        Image.new("RGB", (32, 18), (1, 1, 2) if index < 6 else (90, 110, 140)).save(lit / f"{index:04d}.png")
    assert "no light" in render.unlit(dark)
    assert render.unlit(lit) == "", "a shot that fades in from black is not called unlit"


def test_a_call_the_editor_has_not_finished_in_time_says_not_to_send_it_again_and_what_its_log_shows_it_doing(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    with socket.socket() as listening:
        listening.bind(("127.0.0.1", 0))
        listening.listen()
        monkeypatch.setattr(editor, "ENDPOINT", f"http://127.0.0.1:{listening.getsockname()[1]}")
        monkeypatch.setattr(editor, "CALL_SECONDS", 0.3)
        busy = "The Unreal Editor is busy building textures and takes no call until it finishes; its log moved 2 s ago, so it is moving."
        monkeypatch.setattr(editor.readiness, "activity", lambda: {"activity": "busy", "sentence": busy})
        with pytest.raises(editor.EditorError, match="busy building textures") as raised:
            editor.run("pass")
    said = str(raised.value)
    assert "not open" not in said, "a busy editor is not called closed"
    assert "has not finished this call within 0.3 s" in said and "do not send it again" in said
    assert "did not take the call" not in said, "a call the editor may be running is not said to be untaken"


def test_a_stalled_render_waits_on_a_busy_editor_and_ends_at_once_on_a_crashed_one(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(render, "STALL_SECONDS", 0)
    monkeypatch.setattr(render, "answers", lambda: False)
    monkeypatch.setattr(render.time, "sleep", lambda seconds: None)
    monkeypatch.setattr(render.readiness, "activity", lambda: {"activity": "busy", "sentence": "busy building shaders"})
    with pytest.raises(SystemExit) as waited:
        render.wait_for(tmp_path / "marker", tmp_path / "frames", 10, 0.05)
    said = capsys.readouterr().err
    assert waited.value.code == 4 and "busy building shaders" in said and "did not end within" in said, "waited for to its own limit"
    monkeypatch.setattr(render.readiness, "activity", lambda: {"activity": "crashed", "sentence": "The Unreal Editor crashed: Assertion failed"})
    with pytest.raises(SystemExit) as crashed:
        render.wait_for(tmp_path / "marker", tmp_path / "frames", 10, 60)
    assert crashed.value.code == 4 and "The render stopped: The Unreal Editor crashed" in capsys.readouterr().err


def test_a_stalled_render_that_finds_no_editor_says_none_runs_rather_than_a_dialog(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(render, "STALL_SECONDS", 0)
    monkeypatch.setattr(render, "answers", lambda: False)
    monkeypatch.setattr(render.time, "sleep", lambda seconds: None)
    monkeypatch.setattr(render.readiness, "activity", lambda: {"activity": "not_open", "sentence": "No Unreal Editor runs on this machine."})
    with pytest.raises(SystemExit) as ended:
        render.wait_for(tmp_path / "marker", tmp_path / "frames", 10, 60)
    said = capsys.readouterr().err
    assert ended.value.code == 4 and "no Unreal Editor runs on this machine" in said and "dialog" not in said


def test_python_runs_in_the_daemon_through_its_mcp_server_where_remote_control_does_not_answer(monkeypatch: pytest.MonkeyPatch) -> None:
    sent: list[dict] = []

    class Daemon:
        """The daemon's MCP server: it runs the script as Epic's Python toolset does, returning its last expression."""

        def __init__(self, timeout: float) -> None:
            self.timeout = timeout

        def __enter__(self) -> Daemon:
            return self

        def __exit__(self, *_: object) -> None:
            pass

        def tool(self, name: str, arguments: dict) -> dict:
            sent.append({"name": name, **arguments})
            *body, last = arguments["arguments"]["script"]["content"].rstrip("\n").split("\n")
            scope: dict = {}
            exec("\n".join(body), scope)
            value = eval(last, scope)
            return {"content": [{"type": "text", "text": value}], "structuredContent": {"returnValue": value}}

    monkeypatch.setattr(editor.readiness, "remote_control_answers", lambda: False)
    monkeypatch.setattr(editor.readiness, "mcp_answers", lambda: True)
    monkeypatch.setattr(editor.mcp, "Session", Daemon)
    ran = editor.run("print('made')\nprint('twice')\n")
    assert (ran.lines, ran.traceback, ran.ok) == (["made", "twice"], "", True), "what it printed comes back, not to the log"
    assert sent[0]["tool_name"].endswith("PythonScriptingTools.execute_python") and sent[0]["toolset_name"] == editor.mcp.PYTHON_TOOLSET
    raised = editor.run("print('before')\nraise ValueError('not a Level Sequence')\n")
    assert raised.lines == ["before"] and not raised.ok and "ValueError: not a Level Sequence" in raised.traceback
    assert editor.answers(1.0), "the daemon that runs Python answers"
    monkeypatch.setattr(editor.readiness, "mcp_answers", lambda: False)
    assert not editor.answers(1.0), "nothing answers where neither server does"
