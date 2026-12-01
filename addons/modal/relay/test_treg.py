# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Moody's `treg` (`treg.py`) against a stand-in of the control plane's relay.

The commands are the ones a person's instructions for treg's CLI hold, run as
written: a voice made from uploaded recordings and texts, a line spoken with a
header the tool needs, and a generation task waited for. The stand-in records
every request and answers as treg did through the relay on 2026-12-01.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

TREG = Path(__file__).resolve().parent / "treg.py"


class Relay(BaseHTTPRequestHandler):
    """The relay as the client reaches it; what it was sent is in `seen`."""

    seen: list[dict] = []
    polls = 0

    def log_message(self, *_: object) -> None:
        pass

    def reply(self, status: int, body: bytes, headers: dict[str, str]) -> None:
        self.send_response(status)
        for name, value in headers.items():
            self.send_header(name, value)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def handle_any(self) -> None:
        body = self.rfile.read(int(self.headers.get("Content-Length") or 0))
        # Header names are case-insensitive, and urllib capitalizes them as it sends them
        Relay.seen.append({"method": self.command, "path": self.path, "headers": {k.lower(): v for k, v in self.headers.items()}, "body": body})
        path = self.path.split("?", 1)[0]
        if path.endswith("/home"):
            return self.reply(200, b'{"account": "moody (relay)", "team": "moody"}', {"Content-Type": "application/json"})
        if path.endswith("/call/fishaudio.voices.create"):
            return self.reply(200, b'{"_id": "voice123", "state": "trained"}', {"Content-Type": "application/json", "X-Treg-Cost-Micro": "0", "X-Treg-Call-Id": "c1"})
        if path.endswith("/call/fishaudio.tts.s2-1-pro"):
            if self.headers.get("model") != "s2.1-pro":
                return self.reply(400, b'{"detail": "model header required"}', {"Content-Type": "application/json"})
            return self.reply(200, b"RIFFaudio", {"Content-Type": "audio/wav", "X-Treg-Cost-Micro": "800", "X-Treg-Call-Id": "c2"})
        if path.endswith("/call/video.make"):
            descriptor = {"id_from": "task_id", "poll": {"endpoint": "video.status", "param": {"name": "task_id"}}, "interval": 2,
                          "status": {"path": "status", "success": ["done"], "failure": ["failed"]}, "result": {"path": "output.url"}}
            return self.reply(200, b'{"task_id": "t9"}', {"Content-Type": "application/json", "X-Treg-Async": json.dumps(descriptor), "X-Treg-Cost-Micro": "50000"})
        if path.endswith("/call/video.status"):
            Relay.polls += 1
            state = "done" if Relay.polls >= 2 else "running"
            return self.reply(200, json.dumps({"status": state, "output": {"url": "https://cdn.example/v.mp4"}}).encode(), {"Content-Type": "application/json"})
        if path.endswith("/call/pricey.tool"):
            return self.reply(402, b'{"detail": "route_max_cost: the reservation is over the cap"}', {"Content-Type": "application/json", "X-Treg-Error": "1"})
        return self.reply(403, b'{"detail": "not passed"}', {"Content-Type": "application/json"})

    do_GET = do_POST = do_DELETE = handle_any


@pytest.fixture
def relay(tmp_path: Path) -> dict[str, str]:
    """The stand-in on a free loopback port, and the environment of a machine Moody started."""
    Relay.seen, Relay.polls = [], 0
    server = ThreadingHTTPServer(("127.0.0.1", 0), Relay)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield {**os.environ, "TREG_URL": f"http://127.0.0.1:{server.server_address[1]}/v1/relay/treg", "TREG_TOKEN": "mrl_session.mac"}
    server.shutdown()


def treg(environment: dict[str, str], *arguments: str, cwd: Path | None = None) -> subprocess.CompletedProcess:
    """Run the client as a machine's command."""
    return subprocess.run([sys.executable, str(TREG), *arguments], capture_output=True, env=environment, cwd=cwd)


def test_a_voice_is_made_from_uploaded_recordings_and_texts_as_the_clis_upload_sends_them(relay: dict[str, str], tmp_path: Path) -> None:
    for name in ("ref_01.wav", "ref_02.wav"):
        (tmp_path / name).write_bytes(b"RIFF" + name.encode())
    made = treg(relay, "call", "fishaudio.voices.create", "--method", "POST", "--upload", "type=tts",
                "--upload", "title=Bob - dev diary", "--upload", "voices=@ref_01.wav", "--upload", "voices=@ref_02.wav",
                "--upload", "texts=Hey everyone", "--upload", "texts=Okay, but", cwd=tmp_path)
    assert made.returncode == 0, made.stderr
    assert json.loads(made.stdout) == {"_id": "voice123", "state": "trained"}
    assert b"treg: charged $0.0000 \xc2\xb7 call id c1" in made.stderr
    (sent,) = Relay.seen
    assert sent["headers"]["x-treg-token"] == "mrl_session.mac" and sent["headers"]["content-type"].startswith("multipart/form-data; boundary=")
    body = sent["body"]
    assert body.count(b'name="voices"; filename=') == 2 and b"RIFFref_02.wav" in body
    assert body.count(b'name="texts"') == 2 and b"Okay, but" in body and b'name="title"\r\n\r\nBob - dev diary' in body


def test_a_line_is_spoken_with_the_header_its_tool_asks_for_and_its_audio_written_as_it_came(relay: dict[str, str], tmp_path: Path) -> None:
    (tmp_path / "test.json").write_text('{"text": "(excited) Hey! This is Bob!", "reference_id": "voice123"}')
    spoken = treg(relay, "call", "fishaudio.tts.s2-1-pro", "--method", "POST", "-H", "model: s2.1-pro", "--data", "@test.json", cwd=tmp_path)
    assert spoken.returncode == 0 and spoken.stdout == b"RIFFaudio"
    (sent,) = Relay.seen
    assert sent["headers"]["model"] == "s2.1-pro" and sent["headers"]["content-type"] == "application/json"
    unheaded = treg(relay, "call", "fishaudio.tts.s2-1-pro", "--data", '{"text": "hi"}')
    assert unheaded.returncode == 1 and b"refused (400)" in unheaded.stderr


def test_a_generation_task_is_waited_for_and_its_result_printed(relay: dict[str, str]) -> None:
    waited = treg(relay, "call", "video.make", "--data", '{"prompt": "a capybara"}', "--await", "--timeout", "30")
    assert waited.returncode == 0, waited.stderr
    assert json.loads(waited.stdout) == "https://cdn.example/v.mp4"
    assert [entry["path"].split("?")[0].rsplit("/", 1)[-1] for entry in Relay.seen] == ["video.make", "video.status", "video.status"]
    assert "task_id=t9" in Relay.seen[1]["path"]


def test_a_call_over_moodys_cap_says_to_ask_the_agent_and_a_machine_without_the_relay_says_why(relay: dict[str, str]) -> None:
    pricey = treg(relay, "call", "pricey.tool", "--data", "{}")
    assert pricey.returncode == 1 and b"ask Moody's agent" in pricey.stderr
    assert treg(relay).returncode == 0 and b"moody (relay)" in treg(relay).stdout
    bare = {name: value for name, value in relay.items() if name not in ("TREG_URL", "TREG_TOKEN")}
    lost = treg(bare, "catalog", "search", "voice")
    assert lost.returncode == 2 and b"no TREG_URL" in lost.stderr
