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

A page is filmed as it is stepped, at its full size and with what it leaves
clear (`drawn`).

Both run in the Python that has Playwright (`started`, by the Cut Room's own
`listen.page_python`): a watched page leaves small gray frames in a file, and a
filmed one hands over each frame as it is taken.
"""

from __future__ import annotations

import functools
import http.server
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from collections.abc import Iterator, Sequence
from contextlib import contextmanager
from fractions import Fraction
from pathlib import Path
from typing import IO, Any
from urllib.parse import quote

import numpy as np

from moody_sound.cli import Wrong
from moody_sound.score import scripts

SIZE = (160, 90)
"""The size a frame is kept at."""
VIEW = (640, 360)
"""The page's own size while it is watched."""
STEP = "typeof window.seek === 'function' ? 'seek' : typeof window.frame === 'function' ? 'frame' : typeof window.sm?.frame === 'function' ? 'sm' : null"
"""What a page offers to be drawn by, in the order it is asked."""
DRAW = f"""async ([n, fps]) => {{
  const by = {STEP};
  if (by === 'seek') await window.seek(n / fps);
  else if (by === 'frame') await window.frame(n, fps);
  else {{ window.sm.frame(n, fps); await window.sm.settled(); }}
  await new Promise((done) => requestAnimationFrame(() => requestAnimationFrame(done)));
}}"""
NOTED = """window.__moodyErrors = [];
addEventListener('error', (event) => { window.__moodyErrors.push(event.message); });
addEventListener('unhandledrejection', (event) => { window.__moodyErrors.push(String(event.reason)); });"""
"""Keeps what a page breaks on, for a page that cannot be drawn."""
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


@contextmanager
def apart_from_here() -> Iterator[None]:
    """Keeps Pythons started meanwhile from importing out of the caller's folder; those started later may need their own."""
    before = os.environ.get("PYTHONSAFEPATH")
    os.environ["PYTHONSAFEPATH"] = "1"
    try:
        yield
    finally:
        del os.environ["PYTHONSAFEPATH"]
        if before is not None:
            os.environ["PYTHONSAFEPATH"] = before


def started(function: str, spec: dict[str, Any], out: int | IO[bytes], err: int | IO[bytes]) -> subprocess.Popen[bytes]:
    """One of this module's functions at work on `spec`, in the Python that has Playwright.

    The spec goes over its standard input, since it may name more frames than a
    command line holds. Nothing is imported from the caller's folder, neither
    by it nor by the Pythons `page_python` tries (`apart_from_here`).
    """
    if scripts() is None:
        raise Wrong("a page is opened with the Cut Room's own Chrome, and its scripts are not on this machine")
    from listen import CHROME, page_python

    own = next((path for name in ("google-chrome", "chromium") if (path := shutil.which(name))), None)
    env = {**os.environ, "CHROME": own} if own and "CHROME" not in os.environ and not Path(CHROME).exists() else None
    try:
        with apart_from_here():
            python = page_python()
    except SystemExit as problem:
        raise Wrong("no Python on this machine has Playwright, which drives Chrome for a page") from problem
    code = f"import sys; sys.path[:] = [sys.argv[1], *(place for place in sys.path if place)]; from moody_sound.page import {function}; {function}(sys.stdin.read())"
    with tempfile.TemporaryFile() as given:
        given.write(json.dumps(spec).encode())
        given.seek(0)
        return subprocess.Popen([python, "-c", code, str(Path(__file__).resolve().parents[1])], env=env, stdin=given, stdout=out, stderr=err)


def last_words(said: bytes) -> str:
    """What a program that failed said last."""
    lines = said.decode(errors="replace").strip().splitlines()
    return lines[-1][-300:] if lines else "Chrome ended"


def watch(page: Path, seconds: float, fps: float) -> tuple[list[np.ndarray], np.ndarray, str]:
    """A page's frames, their seconds, and how they were had."""
    with tempfile.TemporaryDirectory() as folder:
        out = Path(folder) / "frames.npz"
        spec = {"page": str(page.resolve()), "seconds": seconds, "fps": fps, "out": str(out)}
        with started("main", spec, subprocess.DEVNULL, subprocess.PIPE) as work:
            said = work.communicate()[1]
        if work.returncode:
            raise Wrong(f"{page} could not be watched: {last_words(said)}")
        with np.load(out) as made:
            return list(made["frames"]), made["times"], str(made["how"])


def drawn(page: Path, size: tuple[int, int], fps: Fraction, frames: Sequence[int] | None, otherwise: float | None = None) -> Iterator[Any]:
    """How many frames come, then each of them, `(height, width, 4)` with its alpha, as the page draws it for its second.

    `frames` names them by number, at `fps`; without it they are all of the
    page's own `window.seconds`, or of `otherwise` seconds where it has none.
    """
    width, height = size
    spec = {"page": str(page.resolve()), "size": size, "fps": float(fps), "frames": None if frames is None else list(frames), "seconds": otherwise}
    with tempfile.TemporaryFile() as said, started("film", spec, subprocess.PIPE, said) as work:
        try:
            count = int(work.stdout.readline() or 0)
            if count:
                yield count
            for _ in range(count):
                data = work.stdout.read(width * height * 4)
                if len(data) < width * height * 4:
                    break
                yield np.frombuffer(data, np.uint8).reshape(height, width, 4)
            else:
                if count:
                    return
            work.wait()
            said.seek(0)
            raise Wrong(f"{page} could not be filmed: {last_words(said.read())}")
        finally:
            work.stdout.close()
            work.terminate()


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


@contextmanager
def opened(path: Path, size: tuple[int, int], script: str | None = None) -> Iterator[Any]:
    """A page in Chrome, loaded from a server of its folder, `script` run ahead of its own."""
    scripts()
    from listen import chrome
    from playwright.sync_api import sync_playwright

    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=str(path.parent)))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    with sync_playwright() as playwright:
        browser = chrome(playwright, lambda kind, said: None)
        page = browser.new_page(viewport={"width": size[0], "height": size[1]})
        if script is not None:
            page.add_init_script(script)
        page.goto(f"http://127.0.0.1:{server.server_address[1]}/{quote(path.name)}")
        page.wait_for_load_state("load")
        yield page
        browser.close()


def main(spec_text: str) -> None:
    """Watches one page, by what `watch` asked."""
    spec = json.loads(spec_text)
    with opened(Path(spec["page"]), VIEW, CLOCK) as page:
        try:
            page.wait_for_function("() => typeof window.seek === 'function'", timeout=1500)
            how = "stepped through window.seek"
        except Exception:
            how = "played live in Chrome"
        frames, times = (stepped if how.startswith("stepped") else played)(page, spec["seconds"], spec["fps"])
    np.savez(spec["out"], frames=np.stack(frames), times=np.array(times), how=how)


def film(spec_text: str) -> None:
    """Draws the frames `drawn` asked for, and writes how many there are and then their bytes."""
    import io

    from PIL import Image
    from playwright.sync_api import Error

    spec = json.loads(spec_text)
    fps = spec["fps"]
    with opened(Path(spec["page"]), spec["size"], NOTED) as page:
        try:
            page.wait_for_function(f"() => ({STEP}) !== null", timeout=15_000)
        except Exception:
            errors = page.evaluate("() => window.__moodyErrors")
            raise SystemExit(f"it has no window.seek(second), window.frame(n, fps), or scene as window.sm{f'; it broke on: {errors[0]}' if errors else ''}") from None
        frames = spec["frames"]
        if frames is None:
            seconds = page.evaluate("() => window.seconds ?? window.sm?.seconds ?? null") or spec["seconds"]
            if not seconds:
                raise SystemExit("it does not say how long it is (window.seconds); give --seconds or --sound")
            frames = range(max(1, round(seconds * fps)))
        page.add_style_tag(content="#play { display: none !important }")
        page.evaluate("async () => { await document.fonts.ready; }")
        print(len(frames), flush=True)
        for n in frames:
            try:
                page.evaluate(DRAW, [n, fps])
            except Error as problem:
                raise SystemExit(f"it broke at {n / fps:.2f} s: {str(problem).splitlines()[0].removeprefix('Page.evaluate: ')}") from None
            taken = page.screenshot(type="png", omit_background=True)
            sys.stdout.buffer.write(Image.open(io.BytesIO(taken)).convert("RGBA").tobytes())
        sys.stdout.buffer.flush()


class Quiet(http.server.SimpleHTTPRequestHandler):
    """Serves the page's folder and says nothing."""

    def log_message(self, *given: object) -> None:
        """Drops the line."""
