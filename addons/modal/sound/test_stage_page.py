# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""The Score Room's stage in the site as it is built and served: a page opens on it and follows the music.

The stage runs a page in a frame of the control plane's, under that frame's
policy, inside a page of the site's, under the site's own. A page that runs in
development may be stopped by any of these once it is deployed, so the site is
built here (`vite build`) and served with the headers `netlify.toml` gives each
address, and the frame is the control plane's own document with its own policy
(`genui.py`). The site is at `localhost`, which a browser trusts as it does an
HTTPS address, and the control plane is answered from memory, so nothing leaves
the machine.

It needs Node with the web's packages (`npm ci --prefix moody/web`), Chrome,
and Playwright for Python:

```bash
python3 -m pytest -rs addons/modal/sound/test_stage_page.py
```
"""

from __future__ import annotations

import functools
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import time
import tomllib
import zipfile
from collections.abc import Callable, Iterator
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import unquote, urlsplit

import pytest

pytest.importorskip("numpy", reason="the Chrome helper is beside the drums")

import twin

ROOT = Path(__file__).resolve().parents[3]
WEB = ROOT / "moody" / "web"
CONTROL = "https://control.test"
BUILD = """
import { build } from 'vite';
await build({ logLevel: 'error', build: { outDir: process.argv[1], emptyOutDir: true, copyPublicDir: false } });
"""
MINE = """<!doctype html><title>Mine</title><script src="soundmap.js"></script><p id="dot">.</p>
<script>
  SoundMap.open({ live: 'parent' }).then((sm) => {
    sm.expose({ glow: { min: 0, max: 1, value: 0.5 } }, { glow: { from: 'level', to: [0, 1] } });
    sm.onFrame((t, v) => { dot.style.opacity = v.glow; });
  });
</script>"""
HEARD = """() => {
  const app = [...document.querySelectorAll('iframe')].map((one) => one.contentWindow.scoreRoomApp).find(Boolean);
  const { node, beganAt } = app.gate();
  const began = beganAt();
  return [began === null ? -1 : node.context.currentTime - began, node.gain.value];
}"""
DEAF = "<!doctype html><title>Deaf</title><p>It does not listen.</p>"


def headers_of(path: str) -> dict[str, str]:
    """The headers `netlify.toml` gives an address."""
    given: dict[str, str] = {}
    for rule in tomllib.loads((ROOT / "netlify.toml").read_text())["headers"]:
        if re.fullmatch(".*".join(map(re.escape, rule["for"].split("*"))), path):
            given |= rule["values"]
    return given


class Served(SimpleHTTPRequestHandler):
    """The built site, with its headers."""

    def end_headers(self) -> None:
        """Adds what `netlify.toml` gives the address."""
        for name, value in headers_of(unquote(urlsplit(self.path).path)).items():
            self.send_header(name, value)
        super().end_headers()

    def log_message(self, *given: object) -> None:
        """Drops the line."""


@pytest.fixture(scope="module")
def built(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """The site as its build leaves it, with the Score Room's program unpacked where the build puts it."""
    if shutil.which("node") is None or not (WEB / "node_modules" / "vite").is_dir():
        pytest.skip("needs Node and the web's packages")
    out = tmp_path_factory.mktemp("site") / "dist"
    env = {**os.environ, "VITE_MOODY_API_URL": CONTROL}
    done = subprocess.run(["node", "--input-type=module", "--eval", BUILD, str(out)], cwd=WEB, env=env, capture_output=True, text=True, check=False)
    assert done.returncode == 0, done.stderr[-2000:]
    version = next(app["browser"]["version"] for app in json.loads((ROOT / "moody" / "catalog.json").read_text())["apps"] if app["id"] == "scoreroom")
    with zipfile.ZipFile(WEB / "engines" / "archives" / f"scoreroom-web-{version}.zip") as program:
        program.extractall(out / "engines" / "scoreroom")
    return out


def until(page: Any, holds: Callable[[], bool], seconds: float) -> None:
    """Waits for a condition; the site's policy lets no page wait for one itself, since that evaluates a string."""
    end = time.monotonic() + seconds
    while not holds():
        assert time.monotonic() < end, f"not so within {seconds} s"
        page.wait_for_timeout(100)


@pytest.fixture
def room(built: Path) -> Iterator[Any]:
    """The Score Room's page, open and ready for commands; with `room.down` set, the control plane does not answer."""
    sys.path.insert(0, str(ROOT / "moody" / "control"))
    import genui

    server = ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Served, directory=str(built)))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    site = f"http://localhost:{server.server_port}"
    headers = {"Content-Type": "text/html; charset=utf-8", "Content-Security-Policy": genui.artifact_frame_policy(site, genui.catalog())}
    with twin.chrome(viewport={"width": 1280, "height": 800}) as page:
        page.down = False
        page.route(f"{CONTROL}/v1/artifact-frame", lambda route: route.abort("connectionrefused") if page.down else route.fulfill(headers=headers, body=genui.CARD_FRAME))
        page.goto(f"{site}/engines/scoreroom/?v=1")
        until(page, lambda: page.evaluate("window.scoreroom !== undefined"), 90)
        yield page
    server.shutdown()
    server.server_close()


def call(room: Any, name: str, /, **given: Any) -> Any:
    """What a command of the Score Room answers."""
    return room.evaluate("([name, given]) => window.scoreroom.request(name, given)", [name, given])


def test_a_creation_of_the_site_opens_and_follows(room: Any) -> None:
    opened = call(room, "stage.open", template="terrain")
    assert opened["driven"] is True, opened
    assert opened["errors"] == []
    assert {"height", "rough", "ink"} <= set(opened["knobs"])


def test_a_page_of_the_agents_moves_with_the_music_and_can_be_pictured(room: Any) -> None:
    opened = call(room, "stage.open", html=MINE, name="Mine")
    assert opened["driven"] is True, opened
    room.mouse.click(5, 5)
    call(room, "start_audio")
    call(room, "sound.add", id="braam-classic", atSec=0.5)
    call(room, "set_transport", state="playing")
    until(room, lambda: call(room, "stage.info")["knobs"]["glow"]["now"] > 0.2, 30)
    shot = call(room, "stage.look", live=True)
    assert (shot["width"], shot["height"]) == (1280, 720)
    assert opened["errors"] == []


def test_a_page_that_does_not_listen_is_told_apart_from_a_frame_that_did_not_open(room: Any) -> None:
    deaf = call(room, "stage.open", html=DEAF, name="Deaf")
    assert deaf["driven"] is False
    assert "SoundMap.open" in deaf["note"]
    room.down = True
    shut = call(room, "stage.open", template="terrain")
    assert shut["driven"] is False
    assert "control.test, which did not answer" in shut["note"]
    assert "SoundMap.open" not in shut["note"]
    assert not room.locator("#easel iframe").is_visible()
    room.down = False
    assert call(room, "stage.open", template="terrain")["driven"] is True


def test_a_silence_is_held_on_the_way_to_the_loudspeakers(room: Any) -> None:
    room.mouse.click(5, 5)
    call(room, "start_audio")
    call(room, "sound.add", id="impact-trailer", atSec=0)
    call(room, "silence.add", fromSec=1, toSec=3)
    call(room, "set_transport", state="playing")
    seen: list[tuple[float, float]] = []
    until(room, lambda: seen.append(tuple(room.evaluate(HEARD))) or seen[-1][0] > 3.2, 30)
    held = [gain for at, gain in seen if 1.1 < at < 2.9]
    heard = [gain for at, gain in seen if 0 < at < 0.9 or at > 3.05]
    assert held and max(held) == 0, seen
    assert heard and min(heard) == 1, seen
