# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""A page's picture over the seconds of its sound, watched in Chrome.

A page that sets `window.seek` is stepped: each frame is asked for at its
second and taken when it is drawn, so the picture is measured as a film of it
would be. Any other page is played: the page is clicked, its sound runs, and
every picture Chrome shows is taken with the second the sound was at, read
from the media element or the audio buffer that plays. What a speaker adds
after that is not in it.

It runs in the Python that has Playwright (`watch` starts it, by the Cut
Room's own `listen.page_python`), and leaves small gray frames in a file.
"""

from __future__ import annotations

import functools
import http.server
import json
import os
import shutil
import subprocess
import tempfile
import threading
import time
from pathlib import Path
from typing import Any

import numpy as np

from moody_sound.cli import Wrong
from moody_sound.score import scripts

SIZE = (160, 90)
"""The size a frame is kept at."""
VIEW = (640, 360)
"""The page's own size while it is watched."""
CLOCK = r"""
(() => {
  const playing = { media: null, buffer: null };
  const pairs = [];
  const play = HTMLMediaElement.prototype.play;
  HTMLMediaElement.prototype.play = function (...given) { playing.media ??= this; return play.apply(this, given); };
  const start = AudioBufferSourceNode.prototype.start;
  AudioBufferSourceNode.prototype.start = function (when = 0, offset = 0, ...rest) {
    if ((this.buffer?.duration ?? 0) > 2) playing.buffer = { context: this.context, from: Math.max(when, this.context.currentTime) - offset };
    return rest.length ? start.call(this, when, offset, ...rest) : start.call(this, when, offset);
  };
  const at = () => {
    const media = playing.media ?? [...document.querySelectorAll('audio, video')].find((made) => !made.paused);
    if (media && !media.paused && media.currentTime > 0) return media.currentTime;
    const { buffer } = playing;
    return buffer && buffer.context.state === 'running' ? buffer.context.currentTime - buffer.from : null;
  };
  const note = () => {
    const second = at();
    if (second !== null && second >= 0) pairs.push([performance.timeOrigin + performance.now(), second]);
    requestAnimationFrame(note);
  };
  requestAnimationFrame(note);
  Object.defineProperty(window, '__moodySoundPairs', { value: pairs });
})();
"""


def watch(page: Path, seconds: float, fps: float) -> tuple[list[np.ndarray], np.ndarray, str]:
    """A page's frames, their seconds, and how they were had."""
    if scripts() is None:
        raise Wrong("a page is watched with the Cut Room's own Chrome, and its scripts are not on this machine; give a video")
    from listen import CHROME, page_python

    own = next((path for name in ("google-chrome", "chromium") if (path := shutil.which(name))), None)
    env = {**os.environ, "CHROME": own} if own and "CHROME" not in os.environ and not Path(CHROME).exists() else None

    with tempfile.TemporaryDirectory() as folder:
        out = Path(folder) / "frames.npz"
        spec = json.dumps({"page": str(page.resolve()), "seconds": seconds, "fps": fps, "out": str(out)})
        here = Path(__file__).resolve().parents[1]
        try:
            python = page_python()
        except SystemExit as problem:
            raise Wrong("no Python on this machine has Playwright, which drives Chrome for a page; give a video") from problem
        code = "import sys; sys.path.insert(0, sys.argv.pop(1)); from moody_sound.page import main; main(sys.argv[1])"
        done = subprocess.run([python, "-c", code, str(here), spec], env=env, capture_output=True, text=True, check=False)
        if done.returncode:
            raise Wrong(f"{page} could not be watched: {done.stderr.strip().splitlines()[-1][-300:] if done.stderr.strip() else 'Chrome ended'}")
        with np.load(out) as made:
            return list(made["frames"]), made["times"], str(made["how"])


def small(data: bytes) -> np.ndarray:
    """A screenshot as a small gray frame."""
    import io

    from PIL import Image

    return np.asarray(Image.open(io.BytesIO(data)).convert("L").resize(SIZE, Image.Resampling.BOX))


def stepped(page: Any, seconds: float, fps: float) -> tuple[list[np.ndarray], list[float]]:
    """Each frame of a page that seeks."""
    frames, times = [], []
    for index in range(round(seconds * fps)):
        page.evaluate("async ([t, fps]) => { await window.seek(t, fps); }", [index / fps, fps])
        frames.append(small(page.screenshot(type="jpeg", quality=90)))
        times.append(index / fps)
    return frames, times


def played(page: Any, seconds: float, fps: float) -> tuple[list[np.ndarray], list[float]]:
    """What a page shows while its sound plays, held on even steps of the sound's own seconds."""
    import base64

    shown: list[tuple[float, bytes]] = []
    session = page.context.new_cdp_session(page)

    def took(event: dict[str, Any]) -> None:
        shown.append((event["metadata"]["timestamp"] * 1000, base64.b64decode(event["data"])))
        session.send("Page.screencastFrameAck", {"sessionId": event["sessionId"]})

    session.on("Page.screencastFrame", took)
    session.send("Page.startScreencast", {"format": "jpeg", "quality": 80, "maxWidth": VIEW[0], "maxHeight": VIEW[1]})
    page.mouse.click(VIEW[0] / 2, VIEW[1] / 2)
    until = time.monotonic() + 10
    while not page.evaluate("() => window.__moodySoundPairs.length"):
        if time.monotonic() > until:
            for button in page.query_selector_all("button, [role=button]")[:1]:
                button.click()
        if time.monotonic() > until + 5:
            raise SystemExit("its sound did not start after a click and its first button; or set window.seek(t) in the page")
        page.wait_for_timeout(100)
    page.wait_for_timeout(seconds * 1000)
    session.send("Page.stopScreencast")
    wall, sound = np.array(page.evaluate("() => window.__moodySoundPairs")).T
    at = np.interp([when for when, _ in shown], wall, sound, left=-1, right=-1)
    kept = [(float(second), data) for second, (_, data) in zip(at, shown, strict=True) if second >= 0]
    if len(kept) < 3:
        raise SystemExit("its picture did not change while its sound played")
    grid = np.arange(kept[0][0], kept[-1][0], 1 / fps)
    places = np.searchsorted([second for second, _ in kept], grid, side="right") - 1
    made = {index: small(kept[index][1]) for index in np.unique(places).tolist()}
    return [made[index] for index in places.tolist()], grid.tolist()


def main(spec_text: str) -> None:
    """Watches one page, by what `watch` asked."""
    scripts()
    from listen import chrome
    from playwright.sync_api import sync_playwright

    spec = json.loads(spec_text)
    page_path = Path(spec["page"])
    handler = functools.partial(Quiet, directory=str(page_path.parent))
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    with sync_playwright() as playwright:
        browser = chrome(playwright, lambda kind, said: None)
        page = browser.new_page(viewport={"width": VIEW[0], "height": VIEW[1]})
        page.add_init_script(CLOCK)
        page.goto(f"http://127.0.0.1:{server.server_address[1]}/{page_path.name}")
        page.wait_for_load_state("load")
        try:
            page.wait_for_function("() => typeof window.seek === 'function'", timeout=1500)
            how = "stepped through window.seek"
        except Exception:
            how = "played live in Chrome"
        frames, times = (stepped if how.startswith("stepped") else played)(page, spec["seconds"], spec["fps"])
        browser.close()
    np.savez(spec["out"], frames=np.stack(frames), times=np.array(times), how=how)


class Quiet(http.server.SimpleHTTPRequestHandler):
    """Serves the page's folder and says nothing."""

    def log_message(self, *given: object) -> None:
        """Drops the line."""
