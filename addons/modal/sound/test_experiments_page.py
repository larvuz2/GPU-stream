# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""The experiments of the `sound-and-image` skill in a page of Chrome, as a person meets them: packed, opened, and played.

Each page is packed by the folder's own `pack.ts` with the kit as it is built
here, so a change of either that leaves a page still, silent in its checks, or
without names for its controls is found. It needs Node with the web's packages
(`npm ci --prefix moody/web`), Chrome, and Playwright for Python:

```bash
python3 -m pytest -rs addons/modal/sound/test_experiments_page.py
```
"""

from __future__ import annotations

import os
import re
import subprocess
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest

pytest.importorskip("numpy", reason="the Chrome helper is beside the drums")

import twin

FOLDER = Path(__file__).resolve().parents[3] / "moody" / "skills" / "sound-and-image" / "experiments"
PAGES = sorted(path.stem for path in FOLDER.glob("*.html") if path.name != "bench.html")
HOST = "http://experiments.test/"
# What the canvas shows, small: read inside a frame, before WebGL lets go of it.
SEEN = """() => new Promise((done) => requestAnimationFrame(() => {
  const small = new OffscreenCanvas(64, 36).getContext('2d');
  small.drawImage(document.querySelector('canvas'), 0, 0, 64, 36);
  done([...small.getImageData(0, 0, 64, 36).data].join());
}))"""
# How often more than a quarter of the picture turns lighter or darker by a tenth of full light within a fifteenth of a
# second, each turn the other way from the last: two turns are a flash. Answers the most turns any second holds.
TURNS = """async ([from, to]) => {
  const small = new OffscreenCanvas(96, 54).getContext('2d', { willReadFrequently: true });
  const linear = (code) => (code <= 0.04045 ? code / 12.92 : ((code + 0.055) / 1.055) ** 2.4);
  const frames = [];
  const turns = [];
  for (let n = from * 60; n < to * 60; n += 1) {
    await window.frame(n, 60);
    small.drawImage(document.querySelector('canvas'), 0, 0, 96, 54);
    const { data } = small.getImageData(0, 0, 96, 54);
    const light = Float32Array.from({ length: 96 * 54 }, (_, i) => 0.2126 * linear(data[i * 4] / 255) + 0.7152 * linear(data[i * 4 + 1] / 255) + 0.0722 * linear(data[i * 4 + 2] / 255));
    const before = frames.at(-4);
    frames.push(light);
    if (before === undefined) continue;
    const share = (way) => light.filter((now, i) => way * (now - before[i]) >= 0.1 && Math.min(now, before[i]) < 0.8).length / light.length;
    const [up, down] = [share(1), share(-1)];
    const way = Math.max(up, down) <= 0.25 ? 0 : up > down ? 1 : -1;
    if (way !== 0 && way !== turns.at(-1)?.way) turns.push({ way, at: n / 60 });
  }
  return Math.max(0, ...turns.map(({ at }) => turns.filter((turn) => turn.at >= at && turn.at < at + 1).length));
}"""


@pytest.fixture(scope="module")
def packed(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """Every experiment as one file with the kit inside."""
    kit = twin.built(tmp_path_factory.mktemp("kit"))
    out = tmp_path_factory.mktemp("packed")
    done = subprocess.run(
        ["node", "--experimental-strip-types", str(FOLDER / "pack.ts"), str(out)], capture_output=True, text=True, check=False, env={**os.environ, "MOODY_SOUND_WEB": str(kit)}
    )
    assert done.returncode == 0, done.stderr
    return out


def shown(view: Any, packed: Path, name: str, query: str = "") -> list[str]:
    """Open a page, ready to be played; what it says that is wrong comes into the list as it is said."""
    wrong: list[str] = []

    def answer(route: Any) -> None:
        if route.request.url.startswith(HOST):
            route.fulfill(content_type="text/html", body=(packed / f"{name}.html").read_bytes())
        else:
            wrong.append(f"asked for {route.request.url}")
            route.abort()

    view.route(re.compile("^https?:"), answer)
    view.on("pageerror", lambda error: wrong.append(str(error)))
    view.on("console", lambda message: wrong.append(message.text) if message.type == "error" else None)
    view.goto(f"{HOST}{name}.html{query}")
    view.wait_for_function("!document.querySelector('#play').disabled", timeout=90_000)
    return wrong


def until(view: Any, holds: Callable[[], bool], seconds: int = 15) -> bool:
    """Whether something comes to hold within some seconds."""
    for _ in range(seconds * 10):
        if holds():
            return True
        view.wait_for_timeout(100)
    return False


@pytest.mark.parametrize("name", PAGES)
def test_a_page_moves_once_it_is_played_and_goes_on_moving_after_its_first_control_is_turned(packed: Path, name: str):
    with twin.chrome(viewport={"width": 800, "height": 500}) as view:
        wrong = shown(view, packed, name)
        still = view.evaluate(SEEN)
        view.wait_for_timeout(300)
        assert view.evaluate(SEEN) == still, "it moves before it is played"
        view.click("#play")
        # More than one change: leaving the still is one by itself
        pictures: set[str] = {still}
        assert until(view, lambda: pictures.add(view.evaluate(SEEN)) or len(pictures) > 4), "it stands still while it plays"
        slider = view.get_by_role("slider").first
        slider.focus()
        slider.press("ArrowLeft")
        view.wait_for_timeout(1500)
        pictures.clear()
        assert until(view, lambda: pictures.add(view.evaluate(SEEN)) or len(pictures) > 4), "it stands still after a control is turned"
        assert view.inner_text("#play") == "Pause"
        assert wrong == []


@pytest.mark.parametrize("name", PAGES)
def test_every_control_of_a_page_has_its_name_and_its_checks_pass(packed: Path, name: str):
    own = (FOLDER / f"{name}.html").read_text().partition("<!-- /bench -->")[2]
    with twin.chrome(viewport={"width": 800, "height": 500}) as view:
        wrong = shown(view, packed, name)
        named = re.findall(r"\{ label: '([^']+)', (min|options)", own) or [("Openness", "min")]
        for label, kind in named:
            found = view.get_by_role("slider" if kind == "min" else "group", name=label, exact=True)
            assert found.count() == 1, label
        assert view.get_by_role("slider").count() == sum(kind == "min" for _, kind in named)
        if own:
            assert view.get_by_role("radio", name="Hear only", exact=True).count() == 1
            view.wait_for_function("window.checks")
            checks = view.evaluate("window.checks")
            assert checks
            assert all(check["passes"] for check in checks), checks
        assert wrong == []


@pytest.mark.parametrize("query", ["", "?doors=40&rush=0.5", "?doors=6&rush=5", "?doors=40&rush=5"])
def test_the_doorways_rush_by_without_flashing_more_than_three_times_a_second(packed: Path, query: str):
    with twin.chrome(viewport={"width": 800, "height": 450}) as view:
        shown(view, packed, "whiteout", query)
        assert view.evaluate(TURNS, [5, 8.5]) <= 6
