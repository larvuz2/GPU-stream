# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""The two analyzers and the two mappers held to each other, the browser's run by Node from the tree.

The written definition (`moody/web/src/soundmap/analyzer.ts`) allows the two
0.002 in a channel, 1 ms and 0.01 in a hit, and 0.01 BPM. They are held here to
what they reach, over every frame of every recipe of `soundmap/fixtures`: a
channel within 0.0001 (six of its 65,536 steps), a hit within 0.01 ms and
0.0001 of strength, and the tempo within 0.0001 BPM. The mappers agree within
0.00001 of the range a mapping comes out in. Node 22.15 or newer is needed;
without one the numbers the kit keeps in `expected.json`, rounded to five
places, still bind.
"""

from __future__ import annotations

import json
import shutil
import subprocess

import pytest

pytest.importorskip("numpy", reason="the analyzer is NumPy")

import numpy as np

import twin
from moody_sound import control as ct
from moody_sound import lanes, mapping
from moody_sound.analyze import analyze

CHANNEL, SECOND, STRENGTH, BPM = 1e-4, 1e-5, 1e-4, 1e-4
NAMES = sorted(twin.recipes())


def node_can() -> bool:
    """Whether this machine's Node has the hooks the kit is loaded with."""
    node = shutil.which("node")
    said = subprocess.run([node, "--version"], capture_output=True, text=True).stdout if node else "v0.0"
    return tuple(int(part) for part in said.strip().lstrip("v").split(".")[:2]) >= (22, 15)


@pytest.fixture(scope="module")
def here() -> dict[str, ct.Control]:
    """Every recipe as this package reads it, through the file's own form."""
    out = {}
    for name, recipe in twin.recipes().items():
        sound, rate = twin.render(recipe)
        out[name] = ct.from_json(json.loads(json.dumps(ct.to_json(analyze(sound, rate, title=name)))))
    return out


@pytest.fixture(scope="module")
def there() -> dict[str, ct.Control]:
    """Every recipe as the browser's kit reads it."""
    if not node_can():
        pytest.skip("needs Node 22.15 or newer")
    made = twin.in_node(
        """
        const { analyze } = await import(KIT + '/analyzer.ts');
        const { render } = await import(KIT + '/fixtures/recipe.ts');
        const out = {};
        for (const name of given) {
          const { channels, sampleRate } = render(name);
          out[name] = analyze(channels, sampleRate, { title: name });
        }
        console.log(JSON.stringify(out));
        """,
        NAMES,
    )
    return {name: ct.from_json(track) for name, track in made.items()}


def same_hits(one: dict[str, list[ct.Event]], other: dict[str, list[ct.Event]]) -> None:
    """Fails unless both have the same hits of each kind, within the tolerance."""
    assert one.keys() == other.keys()
    for kind, rows in one.items():
        assert len(rows) == len(other[kind]), kind
        for (at, strength), (wanted, strong) in zip(rows, other[kind], strict=True):
            assert abs(at - wanted) <= SECOND, (kind, at, wanted)
            assert abs(strength - strong) <= STRENGTH, (kind, at, strength, strong)


@pytest.mark.parametrize("name", NAMES)
def test_the_two_analyzers_agree_on_every_frame(name: str, here: dict[str, ct.Control], there: dict[str, ct.Control]) -> None:
    one, other = here[name], there[name]
    assert (one.frames, one.rate, one.title) == (other.frames, other.rate, other.title)
    assert one.seconds == pytest.approx(other.seconds, abs=1e-6)
    for channel in ct.CHANNELS:
        apart = np.abs(one.mix.channels[channel] - other.mix.channels[channel])
        assert apart.max() <= CHANNEL, (channel, int(apart.argmax()), float(apart.max()))
    assert np.abs(one.spectrum.levels - other.spectrum.levels).max() <= 1.01 / 255
    same_hits(one.mix.events, other.mix.events)
    assert (one.tempo is None) == (other.tempo is None)
    if one.tempo and other.tempo:
        assert abs(one.tempo.bpm - other.tempo.bpm) <= BPM
        assert abs(one.tempo.offset - other.tempo.offset) <= SECOND
        assert abs(one.tempo.confidence - other.tempo.confidence) <= 1e-3
    assert len(one.beats) == len(other.beats)
    assert np.abs(np.array(one.beats) - np.array(other.beats)).max(initial=0) <= SECOND


@pytest.mark.parametrize("name", NAMES)
def test_the_numbers_kept_beside_the_recipes_are_read_here_too(name: str, here: dict[str, ct.Control]) -> None:
    made = here[name]
    kept = json.loads((twin.KIT / "fixtures" / "expected.json").read_text(encoding="utf-8"))[name]
    assert made.frames == kept["frames"]
    for channel, values in kept["channels"].items():
        assert np.abs(made.mix.channels[channel][kept["at"]] - np.array(values)).max() <= CHANNEL, channel
    same_hits(made.mix.events, {kind: [(row[0], row[1]) for row in rows] for kind, rows in kept["events"].items()})
    assert (made.tempo.bpm if made.tempo else None) == (pytest.approx(kept["tempo"]["bpm"], abs=BPM) if kept["tempo"] else None)


LANES = [
    {"from": "level"},
    {"from": "rms", "low": 0.02, "high": 0.2, "attack": 0.02, "release": 0.18, "to": [1, 0.25]},
    {"from": "bass", "curve": "smooth", "to": [1, 1.4], "blend": "multiply"},
    {"from": "level", "curve": "pow:2", "attack": 0.1, "to": [-10, 10], "blend": "add"},
    {"from": "peak", "curve": "db", "release": 0.3},
    {"from": "bright", "curve": "steps:4"},
    {"from": "mid", "curve": "ease-in", "low": 1, "high": 0},
    {"from": "flux", "curve": "ease-out"},
    {"from": "kick", "release": 0.3},
    {"from": "onset", "attack": 0.03, "release": 0.1, "to": [0, 20]},
    {"from": "hat"},
    {"from": "beat"},
    {"from": "beat", "every": 2, "phase": 0.25, "release": 0.05},
    {"from": "bar", "every": 2},
    {"from": "lfo", "every": 8, "phase": 0.5, "to": [0, 360]},
    {"from": "time", "low": 2, "high": 9, "curve": "smooth"},
    {"from": "cue:drop"},
    {"from": "level", "low": 0.6, "high": 0.6},
    {"from": "level", "low": 0.6, "high": None, "to": [2, 0]},
    {"from": "brass.level", "to": [0.4, 1]},
    {"from": "cue:nowhere", "to": [3, 1], "attack": 0.1},
    {"from": "cue:drop", "attack": 0.5},
    {"from": "until:drop"},
    {"from": "until:drop", "over": 1.5, "curve": "pow:3", "attack": 1, "to": [1, 1.4]},
    {"from": "since:drop", "over": 2, "low": 0.2, "high": 0.9, "release": 1},
    {"from": "since:nowhere", "to": [3, 1]},
    {"from": "hit:drop"},
    {"from": "hit:drop", "attack": 0.1, "release": 0.6, "to": [0, 20], "blend": "add"},
]
"""Mappings that between them use every source, curve, and blend."""


@pytest.mark.parametrize("name", ["drums-93.7", "drone"])
def test_the_two_mappers_agree_on_every_kind_of_mapping(name: str, here: dict[str, ct.Control]) -> None:
    if not node_can():
        pytest.skip("needs Node 22.15 or newer")
    made = here[name]
    made.cues = [(4.0, "drop"), (9.0, "end"), (11.5, "drop")]
    times = np.random.default_rng(3).uniform(-0.5, made.seconds + 1, 200)
    theirs = twin.in_node(
        """
        const { openControl } = await import(KIT + '/control.ts');
        const { evaluate, readMapping } = await import(KIT + '/mapper.ts');
        const control = openControl(given.track);
        console.log(JSON.stringify(given.lanes.map(readMapping).map((lane) => given.times.map((at) => evaluate(control, lane, at, 3)))));
        """,
        {"track": ct.to_json(made), "lanes": LANES, "times": times.tolist()},
    )
    for lane, row in zip(LANES, theirs, strict=True):
        ours = mapping.value(lane, ct.from_json(ct.to_json(made)), times, 3.0)
        scale = max(1, *(abs(end) for end in lane.get("to", (0, 1))))
        assert np.abs(ours - np.array(row)).max() <= 1e-5 * scale, lane


@pytest.mark.parametrize("fps", [24, 30, 30000 / 1001])
def test_a_page_drawn_frame_by_frame_has_the_numbers_bake_writes(fps: float, here: dict[str, ct.Control]) -> None:
    if not node_can():
        pytest.skip("needs Node 22.15 or newer")
    made = here["drums-93.7"]
    hits = [at for at, _ in made.mix.events["kick"]]
    made.cues = [(hits[2] - 0.012, "drop"), (9.0, "end"), (hits[6] + 0.3, "drop")]
    made = ct.from_json(ct.to_json(made))
    known = [*LANES, {"from": "since:drop", "over": 0.01}, {"from": "bar", "phase": 0.3}]
    frames = np.arange(int(made.seconds * fps))
    theirs = twin.in_node(
        """
        const { openControl } = await import(KIT + '/control.ts');
        const { Mapper, readMapping } = await import(KIT + '/mapper.ts');
        const { filmOf } = await import(KIT + '/film.ts');
        const mapper = new Mapper(filmOf(openControl(given.track), given.fps).reader);
        console.log(JSON.stringify(given.lanes.map(readMapping).map((lane) => given.frames.map((n) => mapper.value(lane, n / given.fps, 3)))));
        """,
        {"track": ct.to_json(made), "lanes": known, "frames": frames.tolist(), "fps": fps},
    )
    for lane, row in zip(known, theirs, strict=True):
        ours = lanes.Lane("v", [lane], 3.0).values(made, frames / fps, 1 / fps)
        scale = max(1, *(abs(end) for end in lane.get("to", (0, 1))))
        apart = np.abs(ours - np.array(row))
        assert apart.max() <= 2e-4 * scale, (lane, int(apart.argmax()))


def flashing(name: str, **lanes_of: dict[str, object]) -> dict[str, object]:
    """A look whose lanes all flash."""
    return {"name": name, "lanes": [{"drives": drives, "flash": True, "map": made} for drives, made in lanes_of.items()]}


TORN = [
    flashing("hits by turns", flash={"from": "kick", "to": [0, 0.8]}, dim={"from": "snare", "to": [1, 0.2], "release": 0.05}, exposure={"from": "onset"}),
    flashing("channels beside hits", flash={"from": "hat", "release": 0.05}, dim={"from": "flux", "to": [1, 0.3]}, exposure={"from": "level", "low": 0.3, "high": 0.9}),
    flashing("a pulse beside kicks", flash={"from": "kick"}, dim={"from": "beat", "every": 0.5, "to": [0.3, 1]}),
    flashing("an inverted picture", invert={"from": "beat"}, flash={"from": "lfo", "every": 1}, exposure={"from": "hit:drop", "to": [0, 2]}),
]
"""Lanes that flash more often together than any does alone."""


def test_every_look_comes_out_the_same_in_a_page_and_here(here: dict[str, ct.Control]) -> None:
    if not node_can():
        pytest.skip("needs Node 22.15 or newer")
    looks = json.loads((twin.KIT / "presets.json").read_text(encoding="utf-8"))["looks"] + TORN
    made = here["drums-93.7"]
    made.cues = [(4.0, "drop"), (5.0, "next")]
    times = np.random.default_rng(5).uniform(0, made.seconds, 120)
    theirs = twin.in_node(
        """
        const { openControl } = await import(KIT + '/control.ts');
        const { Mapper, readMapping, readerOf } = await import(KIT + '/mapper.ts');
        const { Calm } = await import(KIT + '/calm.ts');
        const control = openControl(given.track);
        const { bpm } = given.track.tempo;
        const reader = readerOf(control);
        console.log(JSON.stringify(given.looks.map((look) => {
          const flashes = new Set(look.filter((lane) => lane.flash).map((lane) => lane.drives));
          const lanes = look.map((lane) => ({ drives: lane.drives, map: readMapping(lane.map), flash: flashes.has(lane.drives) }));
          const held = lanes.filter((lane) => lane.flash);
          const plain = new Mapper(reader);
          const calm = new Calm(reader, held.map((lane) => lane.map), { beatSec: () => 60 / bpm, inverts: flashes.has('invert') });
          return given.times.map((at) => lanes.reduce((out, { drives, map, flash }) => {
            out[drives] = (flash ? calm : plain).value(map, at, out[drives] ?? (map.blend === 'multiply' ? 1 : 0));
            return out;
          }, {}));
        })));
        """,
        {"track": ct.to_json(made), "looks": [look["lanes"] for look in looks], "times": times.tolist()},
    )
    read = ct.from_json(ct.to_json(made))
    for look, rows in zip(looks, theirs, strict=True):
        known = lanes.parsed(look)
        ours = lanes.values(known, read, times)
        for lane in known:
            low, high = lane.span
            apart = np.abs(ours[lane.name] - np.array([row[lane.name] for row in rows]))
            assert apart.max() <= 1e-4 * max(1, abs(low), abs(high)), (look["name"], lane.name, float(times[apart.argmax()]))
