# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""The limit of three flashes a second, held by counting: what the lanes put out is drawn as light and its flashes are counted."""

from __future__ import annotations

from typing import Any

import pytest

pytest.importorskip("numpy", reason="the lanes are NumPy's")

import numpy as np

from moody_sound import calm, flashes, lanes
from moody_sound import control as ct

SECONDS = 20
TO = {"flash": [0, 0.8], "dim": [1, 0.2], "invert": [0, 1], "exposure": [0, 1.5]}
"""What each lane of the scenes drives, over what range."""

Scene = list[tuple[str, dict[str, Any]]]


def kept(hits: list[ct.Event]) -> list[ct.Event]:
    """The hits of one kind that stay when it flashes a picture alone."""
    return calm.hits({"kick": hits}, {"kick": 1}, calm.Swings())["kick"]


def struck(rate: float, first: float = 0.1) -> list[ct.Event]:
    """Hits so many a second, of uneven strength."""
    return [(at, 0.7 + 0.3 * (index * 7 % 10) / 10) for index, at in enumerate(np.arange(first, SECONDS, 1 / rate).tolist())]


def gated(rate: float, hard: bool) -> np.ndarray:
    """A channel that opens and shuts so many times a second, at once or as a sine does."""
    at = np.arange(SECONDS * 60 + 1) / 60
    return 0.5 + 0.5 * np.sign(np.sin(2 * np.pi * rate * at)) if hard else np.abs(np.sin(np.pi * rate * at))


def control(events: dict[str, list[ct.Event]], channels: dict[str, np.ndarray], bpm: float = 120.0) -> ct.Control:
    """A track of these."""
    return ct.Control("x", float(SECONDS), 60.0, ct.Part(channels, events), ct.Tempo(bpm, 0.1, 4, 1.0))


def counted(track: ct.Control, scene: Scene, fps: int, rest: float, held: bool = True) -> int:
    """The most flashes a second of a gray picture that the lanes of a scene move, `rest` being its light."""
    times = np.arange(SECONDS * fps) / fps
    made = lanes.values([lanes.Lane(name, [{"to": TO[name], **given}], None, held) for name, given in scene], track, times, 1 / fps)
    light = np.clip(rest * made.get("dim", 1.0) * 2 ** made.get("exposure", 0.0) * np.ones(len(times)), 0, 1)
    light = light + (1 - light) * made.get("flash", 0.0)
    light = light + (1 - 2 * light) * made.get("invert", 0.0)
    swings, way = [], 0
    for frame, turned, _ in flashes.turns(light[:, None]):
        if turned != way:
            swings.append(float(times[frame]))
        way = turned
    return flashes.most(swings)


@pytest.mark.parametrize("fps", [24, 30, 60])
@pytest.mark.parametrize("rate", [4, 5, 6, 7, 8])
def test_lanes_that_flash_add_up_to_three_flashes_a_second(rate: int, fps: int) -> None:
    track = control({"kick": struck(rate / 2), "snare": struck(rate / 2, 0.1 + 1 / rate)}, {"level": gated(rate, True), "bass": gated(rate, False)})
    drums: Scene = [("flash", {"from": "kick", "release": 0.08}), ("exposure", {"from": "snare", "release": 0.08})]
    scenes: dict[str, Scene] = {
        "a kick and a snare by turns": drums,
        "a channel that is gated": [("dim", {"from": "level"})],
        "a channel that swells": [("flash", {"from": "bass"})],
        "all of them": [*drums, ("dim", {"from": "level"})],
        "a pulse beside kicks": [("flash", {"from": "kick"}), ("dim", {"from": "beat", "every": 0.5, "to": [0.3, 1]})],
    }
    for name, scene in scenes.items():
        for rest in (0.1, 0.35, 0.7):
            assert counted(track, scene, fps, rest) <= 3, (name, rest)
    assert counted(track, drums, fps, 0.35, held=False) > 3


def test_scenes_drawn_by_chance_stay_under_the_limit() -> None:
    """Two lanes that pull against each other may pass it by one where neither moves far, which is rare."""
    drawn = np.random.default_rng(3)
    free, held = 0, []
    for _ in range(60):
        bpm = float(drawn.uniform(70, 180))
        beat = bpm / 60
        events = {"kick": struck(beat), "snare": struck(beat, 0.1 + 0.5 / beat), "hat": struck(2 * beat, 0.1 + 0.25 / beat), "onset": struck(4 * beat)}
        track = control(events, {name: gated(float(drawn.uniform(2, 10)), bool(drawn.random() < 0.5)) for name in ("level", "bass")}, bpm)
        scene: Scene = []
        for name in drawn.choice(list(TO), 2, replace=False).tolist():
            source = str(drawn.choice([*events, "level", "bass", "beat", "lfo"]))
            scene.append((name, {"from": source, **({"release": 0.08} if source in events else {"every": 0.5} if source in ("beat", "lfo") else {})}))
        fps, rest = int(drawn.choice([24, 30, 60])), float(drawn.choice([0.1, 0.35, 0.7]))
        held.append(counted(track, scene, fps, rest))
        free += counted(track, scene, fps, rest, held=False) > 3
    assert free > 40
    assert max(held) <= 4 and held.count(4) <= 1


@pytest.mark.parametrize("bpm", [90, 120, 140])
def test_a_flash_on_the_kick_and_a_pulse_on_the_beat_go_along(bpm: int) -> None:
    track = control({"kick": struck(bpm / 60)}, {"level": gated(1, False)}, bpm)
    times = np.arange(SECONDS * 60) / 60
    for to in ([1, 0.3], [0.3, 1]):
        scene = [lanes.Lane("flash", [{"from": "kick", "to": [0, 0.8]}]), lanes.Lane("dim", [{"from": "beat", "to": to}])]
        free = lanes.values(scene, track, times, 1 / 60)
        for lane in scene:
            lane.flash = True
        made = lanes.values(scene, track, times, 1 / 60)
        assert np.abs(np.diff(made["flash"])).sum() == pytest.approx(np.abs(np.diff(free["flash"])).sum())
        assert np.abs(np.diff(made["dim"])).sum() >= 0.95 * np.abs(np.diff(free["dim"])).sum()


def test_hits_are_thinned_to_three_a_second_and_the_strong_ones_stay() -> None:
    beats = [(number * 0.25, 1.0 if number % 2 == 0 else 0.4) for number in range(40)]
    assert set(beats[::2]) <= set(kept(beats))
    seconds = [at for at, _ in kept([(number * 0.11, (number * 7 % 10) / 10) for number in range(200)])]
    assert seconds == sorted(seconds)
    assert all(later - first >= 1 - 1e-6 for first, later in zip(seconds, seconds[3:], strict=False))
    assert len(seconds) >= 50


def test_strikes_a_whole_second_apart_are_kept_on_any_frames() -> None:
    for fps in (24, 25, 30, 60):
        for first in range(200):
            strikes = [((first + step) / fps, 1.0) for step in (0, fps // 3, 2 * fps // 3, fps)]
            assert kept(strikes) == strikes
            assert len(kept([*strikes[:3], ((first + fps - 1) / fps, 1.0)])) == 3


def test_what_strikes_together_flashes_once() -> None:
    made = calm.hits({"kick": [(1.0, 1.0), (1.5, 1.0)], "snare": [(1.03, 0.8), (1.2, 0.6)]}, {"kick": 1, "snare": 1}, calm.Swings())
    assert made == {"kick": [(1.0, 1.0), (1.5, 1.0)], "snare": [(1.0, 0.8), (1.2, 0.6)]}


def test_cues_are_thinned_with_the_hits() -> None:
    cues = [*((1 + number * 0.1, "drop") for number in range(20)), (5.0, "end")]
    track = ct.Control("x", 9.0, 60.0, ct.Part({"level": np.zeros(541)}, {"kick": [(1.35, 0.9), (5.2, 0.9)]}), cues=cues)
    made = calm.together([{"from": "hit:drop"}, {"from": "kick"}], track, np.zeros(1)).control
    drops = [at for at, name in made.cues if name == "drop"]
    assert drops[0] == 1.0
    assert all(later - first >= 1 - 1e-6 for first, later in zip(drops, drops[3:], strict=False))
    assert (5.0, "end") in made.cues
    assert made.mix.events["kick"] == [(5.2, 0.9)]
