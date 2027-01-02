# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""The browser's kit in a page of Chrome, over drums made here: what it reads, what it moves, the picture it leaves, and what it lets go of.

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
def page(site: dict[str, tuple[str, bytes]], request: pytest.FixtureRequest) -> Iterator[Any]:
    """The page, open, with nothing playing, on a telephone where the test asks for it; a script that fails in it fails the test."""
    failed: list[str] = []
    with twin.chrome(viewport={"width": 320, "height": 240}, **getattr(request, "param", {})) as shown:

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


COUNTED = """() => {
  window.held = { frames: 0, contexts: [], tracks: [], hosts: 0, files: 0 };
  const [Context, frame, hear] = [AudioContext, requestAnimationFrame.bind(window), EventTarget.prototype.addEventListener];
  window.AudioContext = class extends Context { constructor(...given) { super(...given); held.contexts.push(this); } };
  window.requestAnimationFrame = (run) => { held.frames += 1; return frame(run); };
  EventTarget.prototype.addEventListener = function (kind, run, options) {
    if (this === window && kind === 'message') {
      held.hosts += 1;
      options?.signal?.addEventListener('abort', () => (held.hosts -= 1));
    }
    return hear.call(this, kind, run, options);
  };
  const [make, drop] = [URL.createObjectURL, URL.revokeObjectURL];
  URL.createObjectURL = (file) => { held.files += 1; return make(file); };
  URL.revokeObjectURL = (address) => { held.files -= 1; drop(address); };
  navigator.mediaDevices ??= {};
  navigator.mediaDevices.getUserMedia = async () => {
    const { stream } = new Context().createMediaStreamDestination();
    held.tracks.push(...stream.getTracks());
    return stream;
  };
  window.wait = (ms) => new Promise((done) => setTimeout(done, ms));
}"""
"""Counts what a scene takes: turns of the loop, audio contexts, microphones, and files."""


def test_a_closed_scene_holds_nothing(page: Any) -> None:
    page.evaluate(COUNTED)
    left = page.evaluate(
        """async () => {
          const file = await (await fetch('drums.wav')).blob();
          const sound = await new OfflineAudioContext(1, 1, 48000).decodeAudioData(await file.arrayBuffer());
          const control = { format: 'moody.control/1', seconds: 4, rate: 60, channels: {} };
          for (const given of [{ audio: file, live: true }, { audio: sound, control }, { audio: 'drums.wav', live: true, stems: { drums: file } }, { live: 'mic' }, { control, live: 'parent' }]) {
            const sm = await SoundMap.open(given);
            sm.onFrame(() => undefined);
            await sm.play();
            await wait(50);
            sm.close();
            sm.close();
          }
          await wait(300);
          const { frames } = held;
          await wait(200);
          return {
            frames: held.frames - frames,
            contexts: held.contexts.map(({ state }) => state),
            tracks: held.tracks.map(({ readyState }) => readyState),
            files: held.files,
            hosts: held.hosts,
          };
        }"""
    )
    assert left == {"frames": 0, "contexts": ["closed"] * 4, "tracks": ["ended"], "files": 0, "hosts": 0}


def test_an_element_is_opened_again_and_goes_where_it_is_sent(page: Any) -> None:
    levels = page.evaluate(
        """async () => {
          const element = new Audio('drums.wav');
          const context = new AudioContext();
          const ends = [0, 1].map(() => new AnalyserNode(context, { fftSize: 32768 }));
          const loud = (end) => { const samples = new Float32Array(32768); end.getFloatTimeDomainData(samples); return Math.max(...samples) > 0.1; };
          const heard = [];
          for (const output of ends) {
            const sm = await SoundMap.open({ audio: element, live: true, output });
            await sm.play();
            await new Promise((done) => setTimeout(done, 900));
            heard.push([sm.get('level') > 0, ...ends.map(loud)]);
            sm.pause();
          }
          const again = await SoundMap.open({ audio: element, live: true });
          heard.push([await again.play(), again.sampleRate === context.sampleRate, element.paused]);
          return heard;
        }"""
    )
    assert levels == [[True, True, False], [True, False, True], [True, True, False]]


@pytest.mark.parametrize("stem", ["address", "file", "buffer"])
def test_a_stem_of_a_live_sound_is_heard_beside_it(page: Any, stem: str) -> None:
    heard = page.evaluate(
        """async (stem) => {
          const file = await (await fetch('drums.wav')).blob();
          const given = { address: 'drums.wav', file, buffer: await new OfflineAudioContext(2, 1, 48000).decodeAudioData(await file.arrayBuffer()) };
          const sm = await SoundMap.open({ audio: 'drums.wav', live: true, stems: { drums: given[stem] } });
          const apart = [];
          const kicks = [];
          sm.onEvent('drums.kick', (_, second) => kicks.push(second));
          await sm.play();
          return new Promise((done) => sm.onFrame((t) => {
            if (t > 1.5) apart.push(Math.abs(sm.get('level') - sm.get('drums.level')));
            if (t > 4) done({ kicks, apart: apart.sort((one, other) => one - other)[apart.length >> 1] });
          }));
        }""",
        stem,
    )
    struck = [at for at in KICKS if 0.5 < at < 3.8]
    found = [at for at in struck if min(abs(at - second) for second in heard["kicks"]) < 0.08]
    assert len(found) >= len(struck) - 1
    assert heard["apart"] < 0.05


def test_the_waveform_of_a_buffer_is_at_its_own_rate(page: Any) -> None:
    peaks = page.evaluate(
        """async () => {
          const audio = new AudioBuffer({ length: 44100 * 10, sampleRate: 44100, numberOfChannels: 1 });
          audio.getChannelData(0)[44100 * 8] = 1;
          const sm = await SoundMap.open({ audio, control: { format: 'moody.control/1', seconds: 10, rate: 60, channels: {} }, wave: true });
          return [8, 8 * 44100 / 48000].map((second) => Math.max(...sm.draw(second).wave(new Float32Array(1024))));
        }"""
    )
    assert peaks == [1, 0]


@pytest.mark.parametrize("markup", ["<audio id='lost' src='lost.wav'></audio>", "<audio id='lost'><source src='lost.wav'><source src='gone.wav'></audio>"])
def test_an_element_that_has_failed_is_refused(page: Any, markup: str) -> None:
    told = page.evaluate(
        """async (markup) => {
          document.body.insertAdjacentHTML('beforeend', markup);
          await new Promise((done) => setTimeout(done, 500));
          const control = { format: 'moody.control/1', seconds: 4, rate: 60, channels: {} };
          const opened = SoundMap.open({ audio: document.getElementById('lost'), control }).then(() => 'opened', (error) => error.message);
          return Promise.race([opened, new Promise((done) => setTimeout(done, 2000, 'waits'))]);
        }""",
        markup,
    )
    assert "cannot be played" in told


class Hands:
    """A person at a page that plays by itself as it opens, in which nothing but their own hands counts as theirs: Playwright's calls into a page count as a click."""

    def __init__(self, page: Any) -> None:
        self.page, self.wire = page, page.context.new_cdp_session(page)

    def read(self, script: str) -> Any:
        """What a script of the page answers."""
        told = self.wire.send("Runtime.evaluate", {"expression": script, "userGesture": False, "awaitPromise": True, "returnByValue": True})
        assert "exceptionDetails" not in told, told
        return told["result"].get("value")

    def refused(self, options: str = "{}") -> bool:
        """Whether the browser holds the page's own first try back, of a scene opened with these."""
        return self.read(f"(async () => {{ await ready({options}); await sm.play(); return sm.waiting && !sm.playing; }})()")

    def plays(self) -> bool:
        """Whether it plays within five seconds."""
        for _ in range(50):
            self.page.wait_for_timeout(100)
            if self.read("sm.playing && !sm.waiting && sm.time > 0.2"):
                return True
        return False


@pytest.mark.parametrize("page", [{"has_touch": True, "is_mobile": True}], indirect=True)
@pytest.mark.parametrize("options", ["{}", "{ live: true }", "{ audio: await new OfflineAudioContext(1, 1, 48000).decodeAudioData(await (await fetch('drums.wav')).arrayBuffer()) }"])
def test_one_tap_starts_the_sound_that_waits(page: Any, options: str) -> None:
    hands = Hands(page)
    assert hands.refused(options)
    hands.read("document.onclick = null")
    hands.wire.send("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": [{"x": 200, "y": 20}]})
    page.wait_for_timeout(120)
    hands.wire.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
    assert hands.plays()


def test_a_button_that_plays_or_stops_starts_what_waits(page: Any) -> None:
    hands = Hands(page)
    assert hands.refused()
    hands.read("document.onclick = () => void (sm.playing ? sm.pause() : sm.play())")
    page.mouse.click(200, 20)
    assert hands.plays()
