# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""The control track's file: what is written is read back, and what is not one is refused with why."""

from __future__ import annotations

import base64
import json
from pathlib import Path

import pytest

pytest.importorskip("numpy", reason="a control track is NumPy arrays")

import numpy as np

from moody_sound import calm, mapping
from moody_sound import control as ct


def track() -> ct.Control:
    """A short control track with one of everything."""
    ramp = np.linspace(0, 1, 120)
    return ct.Control(
        title="tide",
        seconds=2.0,
        rate=60,
        mix=ct.Part({"level": ramp, "width": ramp[::-1] * 4 - 2}, {"kick": [(0.5, 0.9)]}, {"width": (-2, 2)}),
        tempo=ct.Tempo(120, 0.25, 4, 0.9),
        beats=[0.25, 0.75],
        spectrum=ct.Spectrum(np.outer(ramp, np.ones(32)), 40, 16000),
        cues=[(1.0, "whale")],
        stems={"drums": ct.Part({"level": ramp**2}, {"onset": [(1.5, 0.3)]})},
    )


def test_what_is_written_is_read_back(tmp_path: Path) -> None:
    made = track()
    ct.write(made, tmp_path / "x.json")
    back = ct.read(tmp_path / "x.json")
    for name in ("level", "width"):
        assert np.abs(back.mix.channels[name] - made.mix.channels[name]).max() < 1e-4
    assert np.abs(back.spectrum.levels - made.spectrum.levels).max() <= 0.5 / 255 + 1e-9
    assert np.abs(back.stems["drums"].channels["level"] - made.stems["drums"].channels["level"]).max() < 1e-4
    assert (back.title, back.seconds, back.rate, back.tempo, back.beats) == ("tide", 2, 60, made.tempo, made.beats)
    assert (back.mix.events, back.cues, back.frames) == (made.mix.events, made.cues, 120)


def test_a_channel_is_little_endian_sixteen_bit_from_its_low_to_its_high() -> None:
    packed = ct.packed(np.array([0.0, 1 / 65535, 1.0]))
    assert base64.b64decode(packed["data"]) == bytes((0, 0, 1, 0, 255, 255))


def test_a_level_reads_as_decibels_and_back_as_amplitude() -> None:
    assert ct.perceptual(1.0) == 1
    assert ct.perceptual(0.001) == pytest.approx(0)
    assert ct.perceptual(10 ** (-30 / 20)) == pytest.approx(0.5)
    assert ct.linear(0.5) == pytest.approx(10 ** (-30 / 20))
    assert ct.linear(0.0) == 0


@pytest.mark.parametrize("text", ["[]", '{"format": "other"}', '{"format": "moody.control/1"}', "nope"])
def test_a_file_that_is_not_one_is_refused(tmp_path: Path, text: str) -> None:
    (tmp_path / "x.json").write_text(text)
    with pytest.raises(ct.NotControl, match="control track"):
        ct.read(tmp_path / "x.json")


def test_the_file_holds_the_fields_of_the_format() -> None:
    data = json.loads(json.dumps(ct.to_json(track())))
    assert data["format"] == "moody.control/1"
    assert data["tempo"] == {"bpm": 120, "offset": 0.25, "meter": 4, "confidence": 0.9}
    assert data["cues"] == [{"at": 1.0, "name": "whale"}]
    assert data["events"]["kick"] == [[0.5, 0.9]]


def test_hits_are_thinned_to_three_a_second_and_the_strong_ones_stay() -> None:
    beats = [(number * 0.25, 1.0 if number % 2 == 0 else 0.4) for number in range(40)]
    assert set(beats[::2]) <= set(calm.hits(beats))
    kept = calm.hits([(number * 0.11, (number * 7 % 10) / 10) for number in range(200)])
    seconds = [at for at, _ in kept]
    assert seconds == sorted(seconds)
    assert all(later - first >= 1 for first, later in zip(seconds, seconds[3:], strict=False))
    assert len(kept) >= 50


def test_a_cue_is_climbed_to_climbed_from_and_struck() -> None:
    control = ct.Control("x", 20.0, 60.0, ct.Part({"level": np.zeros(1201)}, {}), cues=[(5.0, "drop"), (9.0, "other"), (12.0, "drop")])
    at = np.array([0.0, 1.0, 3.0, 4.999, 5.0, 7.0, 9.0, 11.0, 12.0, 14.0, 19.0])

    def read(**lane: object) -> list[float]:
        return mapping.value(lane, control, at).tolist()

    assert read(**{"from": "until:drop"}) == pytest.approx([0, 0, 0.5, 0.99975, 0, 0, 0.25, 0.75, 0, 0, 0])
    assert read(**{"from": "since:drop", "over": 2}) == pytest.approx([0, 0, 0, 0, 0, 1, 1, 1, 0, 1, 1])
    assert read(**{"from": "since:drop", "over": 2, "attack": 3, "release": 3}) == read(**{"from": "since:drop", "over": 2})
    assert read(**{"from": "hit:drop", "release": 2})[3:6] == pytest.approx([0, 1, np.exp(-1)])
    assert read(**{"from": "cue:drop"}) == [0, 0, 0, 0, 1, 1, 1, 1, 1, 1, 1]
    assert read(**{"from": "until:nowhere", "to": [3, 1]}) == [3] * 11
    assert 'no cue "nowhere"' in mapping.missing(control, {"from": "until:nowhere"})
    with pytest.raises(mapping.BadMapping, match="longer than 0"):
        read(**{"from": "until:drop", "over": 0})


def test_the_cases_the_web_kit_holds_its_cues_to_come_out_here_too() -> None:
    control = ct.Control("x", 5.0, 60.0, ct.Part({"level": np.zeros(301)}, {}), cues=[(3.0, "door"), (1.0, "door"), (2.0, "whale")])

    def read(lane: dict[str, object], *at: float) -> list[float]:
        return mapping.value(lane, control, at).tolist()

    assert read({"from": "until:door", "over": 0.5}, 0.75, 1, 2.75, 4) == pytest.approx([0.5, 0, 0.5, 0])
    assert read({"from": "since:door", "over": 0.5}, 1.25, 2.9, 3, 3.25) == pytest.approx([0.5, 1, 0, 0.5])
    assert read({"from": "until:whale"}, 1) == pytest.approx([0.75])
    assert read({"from": "hit:door", "release": 0.5}, 1.5) == pytest.approx([np.exp(-1)])
    assert read({"from": "cue:door"}, 0.9, 1, 2) == [0, 1, 1]


def test_cues_of_one_name_are_calmed_as_hits_are() -> None:
    close = [(1 + number * 0.1, "drop") for number in range(20)]
    control = ct.Control("x", 9.0, 60.0, ct.Part({"level": np.zeros(541)}, {}), cues=[*close, (5.0, "end")])
    kept = [at for at, name in calm.track(control).cues if name == "drop"]
    assert kept[0] == 1.0
    assert all(later - first >= 1 for first, later in zip(kept, kept[3:], strict=False))
    assert (5.0, "end") in calm.track(control).cues
