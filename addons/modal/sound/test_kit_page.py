# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""The browser's kit in a page of Chrome, over drums made here: what it reads, what it moves, and the picture it leaves.

The kit's own tests (`moody/web/src/soundmap`) run under Node, with no sound
card, canvas, or stylesheet. Here the built file is opened in a page that
decodes, plays, listens, and draws. It needs Node with the web's packages
(`npm ci --prefix moody/web`), Chrome, and Playwright for Python:

```bash
python3 -m pytest -rs addons/modal/sound/test_kit_page.py
```
"""

from __future__ import annotations

import io
import json
import wave
from collections.abc import Iterator
from typing import Any

import pytest

pytest.importorskip("numpy", reason="the drums are made with NumPy")

import numpy as np

import twin

HOST = "http://kit.test/"
DRUMS = twin.recipes()["drums-128"]
KICKS = DRUMS["voices"][0]["at"]
PUNCH = {"from": "kick", "release": 0.25, "to": [1, 2]}
PAGE = """<!doctype html>
<style>body { margin: 0; background: #101018 } #logo { width: 40px; height: 40px; margin: 40px; background: #f53 }</style>
<div id="logo"></div><canvas id="bars" width="320" height="120"></canvas>
<script src="soundmap.js"></script><script src="soundmap-maps.js"></script>
<script>
  const pen = bars.getContext('2d');
  const ready = async (options) => {
    window.sm = await SoundMap.open({ audio: 'drums.wav', ...options });
    window.thing = { size: 0 };
    sm.bind(thing, 'size', PUNCH);
    sm.bind('#logo', 'style.scale', PUNCH);
    sm.onFrame(() => {
      pen.clearRect(0, 0, 320, 120);
      pen.fillStyle = '#6af';
      for (const { index, level } of SoundMap.bands(sm, 16)) pen.fillRect(index * 20, 120 - 120 * level, 16, 120 * level);
    });
  };
  document.onclick = () => sm.play();
</script>
""".replace("PUNCH", json.dumps(PUNCH))


def sounding() -> bytes:
    """The drums as a WAV file."""
    sound, rate = twin.render(DRUMS)
    out = io.BytesIO()
    with wave.open(out, "wb") as file:
        file.setnchannels(2)
        file.setsampwidth(2)
        file.setframerate(rate)
        file.writeframes((np.clip(sound.T, -1, 1) * 32767).round().astype("<i2").tobytes())
    return out.getvalue()


@pytest.fixture(scope="module")
def site(tmp_path_factory: pytest.TempPathFactory) -> dict[str, tuple[str, bytes]]:
    """What the page's address answers: each file's type and its bytes."""
    kit = twin.built(tmp_path_factory.mktemp("kit"))
    scripts = {name: ("text/javascript", (kit / name).read_bytes()) for name in ("soundmap.js", "soundmap-maps.js")}
    return {"": ("text/html", PAGE.encode()), "drums.wav": ("audio/wav", sounding()), **scripts}


@pytest.fixture
def page(site: dict[str, tuple[str, bytes]]) -> Iterator[Any]:
    """The page, open, with nothing playing; a script that fails in it fails the test."""
    failed: list[str] = []
    with twin.chrome(viewport={"width": 320, "height": 240}) as shown:

        def answer(route: Any) -> None:
            kind, body = site.get(route.request.url.removeprefix(HOST), ("", b""))
            route.fulfill(status=200 if kind else 404, content_type=kind or "text/plain", body=body)

        shown.route(f"{HOST}**", answer)
        shown.on("pageerror", lambda error: failed.append(str(error)))
        shown.goto(HOST)
        yield shown
    assert failed == []


def test_the_page_hears_every_kick_where_it_was_put(page: Any) -> None:
    page.evaluate("ready()")
    hits = page.evaluate("sm.control.track.events.kick.map(([second]) => second)")
    assert hits == pytest.approx(KICKS, abs=0.005)
    assert page.evaluate("sm.tempo.bpm") == pytest.approx(128, abs=0.01)


def test_a_frame_drawn_twice_in_any_order_is_the_same_picture(page: Any) -> None:
    page.evaluate("ready()")
    drawn: dict[int, list[tuple[Any, bytes]]] = {}
    frames = [0, 14, 27, 28, 43, 55, 56, 90]
    for n in [*frames, *reversed(frames)]:
        value = page.evaluate(
            """async (n) => {
              sm.frame(n, 30);
              await sm.settled();
              await new Promise((done) => requestAnimationFrame(() => requestAnimationFrame(done)));
              return [thing.size, logo.getBoundingClientRect().width / 40];
            }""",
            n,
        )
        drawn.setdefault(n, []).append((value, page.screenshot()))
    for n, (one, other) in drawn.items():
        assert one == other, f"frame {n}"
        assert one[0][0] == pytest.approx(one[0][1], abs=0.01)
    assert len({picture for (_, picture), _ in drawn.values()}) == len(frames)
    size = {n: one[0][0] for n, (one, _) in drawn.items()}
    assert min(size[28], size[56]) > 1.95 and size[27] < 1.2 and size[55] < 1.2


@pytest.mark.parametrize("live", [False, True])
def test_what_plays_moves_the_page(page: Any, live: bool) -> None:
    page.evaluate("(live) => ready(live ? { live } : {})", live)
    page.mouse.click(200, 20)
    page.wait_for_function("sm.time > 0.1")
    rows = np.array(
        page.evaluate(
            """() => new Promise((done) => {
              const rows = [];
              sm.onFrame(() => {
                if (rows.push([sm.time, thing.size, sm.value({ from: 'kick', release: 0.25, to: [1, 2] })]) && sm.time > 5) done(rows);
              });
            })"""
        )
    )
    assert rows[:, 1] == pytest.approx(rows[:, 2])
    risen = rows[1:, 0][(rows[1:, 1] > 1.5) & (rows[:-1, 1] < 1.5)]
    heard = [at for at in KICKS if 0.5 < at < 4.8]
    answered = [at for at in heard if np.any((risen > at - 0.02) & (risen < at + 0.15))]
    assert len(answered) >= len(heard) - 1


def test_every_look_moves_something_and_lets_go(page: Any) -> None:
    page.evaluate("ready({ cues: { drop: 4, next: 4 } })")
    still = page.evaluate(
        """() => SoundMap.LOOKS.filter((look) => {
          const seen = {};
          const undo = sm.look(look, Object.fromEntries(look.lanes.map(({ drives }) => [drives, (value) => (seen[drives] ??= new Set()).add(value)])));
          for (let n = 0; n < 180; n += 1) sm.frame(n, 30);
          undo();
          return !Object.values(seen).some(({ size }) => size > 5);
        }).map(({ name }) => name)"""
    )
    assert still == []
