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

import base64
import contextlib
import functools
import io
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import time
import tomllib
import wave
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
PLACED = """<!doctype html><title>Placed</title><script src="soundmap.js"></script>
<style>
  body { margin: 0; background: #000 }
  div { position: absolute; left: 50%; top: 50%; width: 100px; height: 20px; background: #f00; translate: -50% -50%; rotate: 90deg; scale: 4 }
  p { position: absolute; left: 0; top: 0; margin: 0; width: 100px; height: 100px; background: #0f0 }
  p + p { background: #f00; mix-blend-mode: screen }
</style><div></div><p></p><p></p>
<script>SoundMap.open({ live: 'parent' }).then((sm) => sm.expose({ glow: { min: 0, max: 1, value: 0.5 } }));</script>"""
COLORS = """async ([path, places]) => {
  const picture = await createImageBitmap(new Blob([await window.scoreroom.readFile(path)]));
  const pen = new OffscreenCanvas(picture.width, picture.height).getContext('2d');
  pen.drawImage(picture, 0, 0);
  return places.map(([x, y]) => [...pen.getImageData(x, y, 1, 1).data].slice(0, 3));
}"""
TELLS = "<!doctype html><title>Tells</title><script>throw new Error(`peers: ${typeof RTCPeerConnection}, ${typeof webkitRTCPeerConnection}`)</script>"
# A piece as the room saved it, opened as the studio opens one.
READ = "async (path) => btoa(Array.from(await window.scoreroom.readFile(path), (byte) => String.fromCharCode(byte)).join(''))"
OPEN = """async (piece) => {
  const room = window.scoreroom;
  room.openFile('Piece.ambient', Uint8Array.from(atob(piece), (one) => one.charCodeAt(0)));
  await room.request('film.info', {});
}"""
MARKS = "Object.keys(localStorage).filter((name) => name.startsWith('scoreroom:on-stage:')).length"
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
        page.context.route(f"{CONTROL}/v1/artifact-frame", lambda route: route.abort("connectionrefused") if page.down else route.fulfill(headers=headers, body=genui.CARD_FRAME))
        page.goto(f"{site}/engines/scoreroom/?v=1")
        until(page, lambda: page.evaluate("window.scoreroom !== undefined"), 90)
        yield page
    server.shutdown()
    server.server_close()


def heard(data: bytes, start: float, end: float) -> int:
    """How many bytes of a stretch of a WAV, in seconds, are not silence."""
    with wave.open(io.BytesIO(data)) as sound:
        sound.setpos(round(start * sound.getframerate()))
        return sum(byte != 0 for byte in sound.readframes(round((end - start) * sound.getframerate())))


def call(room: Any, name: str, /, **given: Any) -> Any:
    """What a command of the Score Room answers."""
    return room.evaluate("([name, given]) => window.scoreroom.request(name, given)", [name, given])


def another(room: Any) -> Any:
    """The Score Room in another tab of the browser, with a process of its own."""
    with room.context.expect_page() as opened:
        room.evaluate("window.open(location.href, '_blank', 'noopener')")
    page = opened.value
    until(page, lambda: page.evaluate("window.scoreroom !== undefined"), 90)
    return page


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


def test_a_picture_places_and_blends_as_the_page_does(room: Any) -> None:
    call(room, "sound.add", id="impact-trailer", atSec=0)
    assert call(room, "stage.open", html=PLACED, name="Placed")["driven"] is True
    shot = call(room, "stage.look", atSec=0.5)
    # The bar stands on end in the middle, 80 by 400, and two patches lie over each other in the corner.
    places = [[640, 360], [640, 180], [640, 540], [660, 200], [560, 360], [720, 360], [50, 50]]
    red, black, yellow = [255, 0, 0], [0, 0, 0], [255, 255, 0]
    assert room.evaluate(COLORS, [shot["path"], places]) == [red, red, red, red, black, black, yellow]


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
    heard_at = [gain for at, gain in seen if 0 < at < 0.9 or at > 3.05]
    assert held and max(held) == 0, seen
    assert heard_at and min(heard_at) == 1, seen


def test_a_page_has_no_connection_to_other_browsers(room: Any) -> None:
    told = call(room, "stage.open", html=TELLS, name="Tells")
    assert any("peers: undefined, undefined" in error for error in told["errors"]), told


def test_a_page_that_stopped_the_room_is_shown_only_where_someone_asks(room: Any) -> None:
    call(room, "sound.add", id="impact-trailer", atSec=0)
    call(room, "stage.open", template="silk")
    piece = room.evaluate(READ, call(room, "file.saveAs", path="/projects/Piece.ambient")["path"])
    # Another tab shows the same creation meanwhile, which stopped nothing.
    stopped = another(room)
    stopped.evaluate(OPEN, piece)
    until(stopped, lambda: call(stopped, "stage.info")["title"] is not None, 20)
    # Long after the page opened, its tab is ended from outside, as one that hangs is.
    stopped.wait_for_timeout(4000)
    with contextlib.suppress(Exception):
        stopped.goto("chrome://crash")
    after = another(room)
    after.evaluate(OPEN, piece)
    until(after, lambda: "stopped while it was on the stage" in (call(after, "stage.info").get("waiting", {}).get("why") or ""), 10)
    assert after.locator("#easel iframe").count() == 0
    show = after.get_by_role("button", name="Show the picture")
    assert show.is_visible()
    show.click()
    until(after, lambda: call(after, "stage.info")["title"] is not None and not show.is_visible(), 20)


def test_a_room_that_is_closed_leaves_no_mark_of_a_stop(room: Any) -> None:
    room.context.route("**/studio-stand-in", lambda route: route.fulfill(content_type="text/html", body=f'<iframe src="{room.url}" style="width:1000px;height:700px"></iframe>'))
    room.goto(room.url.split("/engines/")[0] + "/studio-stand-in")
    framed = room.frames[1]
    until(room, lambda: framed.evaluate("window.scoreroom !== undefined"), 90)
    call(framed, "stage.open", template="silk")
    assert room.evaluate(MARKS) == 1
    # The studio closes an engine by taking its frame away.
    room.evaluate("document.querySelector('iframe').remove()")
    until(room, lambda: room.evaluate(MARKS) == 0, 5)


def test_undo_and_redo_hold_the_order_of_edits_and_silences(room: Any) -> None:
    call(room, "sound.add", id="drone-dark", atSec=0)
    call(room, "silence.add", fromSec=6, toSec=7)
    call(room, "sound.add", id="impact-trailer", atSec=7)

    def stands() -> Any:
        return [call(room, "silence.list"), [[one[key] for key in ("name", "startSec", "endSec")] for one in call(room, "list_strokes")["strokes"]]]

    whole = stands()
    for way in ("undo", "redo"):
        for _ in range(3):
            call(room, way)
    assert stands() == whole
    assert whole[0]["silences"] != []
    # A silence taken back is given up by the next edit, also once that is undone and made again.
    call(room, "undo", steps=2)
    call(room, "sound.add", id="impact-trailer", atSec=7)
    call(room, "undo")
    call(room, "redo")
    assert call(room, "silence.list")["silences"] == []


def test_moods_that_do_not_load_are_asked_for_once_and_again_on_a_press(room: Any) -> None:
    asked: list[str] = []

    def refuse(route: Any) -> None:
        asked.append(route.request.url)
        route.abort("connectionrefused")

    room.route(re.compile(r"/moodBook-[^/]*\.js"), refuse)
    call(room, "stage.open", template="silk")
    again = room.get_by_role("button", name="Try again")
    until(room, again.is_visible, 10)
    room.wait_for_timeout(1500)
    assert len(asked) == 1
    assert "moods could not be loaded" in room.locator("#status").inner_text()
    room.unroute(re.compile(r"/moodBook-[^/]*\.js"))
    again.click()
    until(room, lambda: room.get_by_role("button", name="Wonder").first.is_visible(), 10)
    assert "could not be loaded" not in room.locator("#status").inner_text()


def test_a_silence_is_taken_away_by_the_keyboard_alone_and_by_a_thumb(room: Any) -> None:
    call(room, "sound.add", id="impact-trailer", atSec=0)
    call(room, "silence.add", fromSec=1, toSec=2, resume=True)
    call(room, "silence.add", fromSec=4, toSec=5, resume=True)
    room.get_by_role("button", name="2 silences").focus()
    room.keyboard.press("Enter")
    first = room.get_by_role("button", name="Remove the silence from 1.00 s to 2.00 s")
    first.focus()
    room.keyboard.press("Enter")
    until(room, lambda: len(call(room, "silence.list")["silences"]) == 1, 5)
    assert room.evaluate("document.activeElement.getAttribute('aria-label')") == "Remove the silence from 4.00 s to 5.00 s"
    room.set_viewport_size({"width": 390, "height": 844})
    assert room.evaluate("document.activeElement.getBoundingClientRect().height") >= 44
    room.keyboard.press("Enter")
    until(room, lambda: call(room, "silence.list")["silences"] == [], 5)
    assert not room.locator("#silence-box").is_visible()


def test_an_export_of_the_program_holds_the_silences_in_every_pass(room: Any) -> None:
    room.mouse.click(5, 5)
    call(room, "start_audio")
    call(room, "set_length", bars=4)
    call(room, "sound.add", id="impact-trailer", atSec=0)
    call(room, "silence.add", fromSec=0.5, toSec=1, resume=True)
    call(room, "export_audio", passes=2)
    paths: list[str] = []
    until(room, lambda: paths.extend(one["path"] for one in room.evaluate("window.scoreroom.files()") if one["path"].startswith("/exports/")) or paths != [], 10)
    data = base64.b64decode(room.evaluate(READ, paths[0]))
    sounding = [heard(data, at, at + 0.3) for at in (0.1, 0.6, 8.1, 8.6)]
    assert sounding[0] > 0 and sounding[1] == 0 and sounding[2] > 0 and sounding[3] == 0, sounding
