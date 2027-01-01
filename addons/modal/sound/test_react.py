# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""`moody-sound react`: the picture moves on the frame that shows at the hit's own second, and the same whichever way it is drawn."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

pytest.importorskip("numpy", reason="the commands measure with NumPy")
pytest.importorskip("cv2", reason="frames are drawn with OpenCV")

import numpy as np

from moody_sound import cli, media, react

CLICKS = [0.513, 1.271, 2.046, 2.9, 3.67]
"""Where the clicks are, on no frame's own second."""
REST = dict(react.EFFECTS)


@pytest.fixture(scope="module")
def sound(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """Clicks at known seconds on silence."""
    at = np.arange(round(4.5 * media.RATE)) / media.RATE
    made = np.zeros_like(at)
    for click in CLICKS:
        since = at - click
        made += np.where(since >= 0, np.sin(2 * np.pi * 1800 * since) * np.exp(-np.maximum(since, 0) * 120), 0) * 0.8
    path = tmp_path_factory.mktemp("sound") / "clicks.wav"
    media.write_sound(path, np.stack([made, made]))
    return path


@pytest.fixture(scope="module")
def card(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """A gray card with a brighter square in the middle."""
    made = np.full((180, 320, 3), 0.2)
    made[60:120, 130:190] = 0.7
    path = tmp_path_factory.mktemp("card") / "card.png"
    media.write_picture(path, made)
    return path


def asked(capsys: pytest.CaptureFixture[str], *words: object) -> str:
    """Runs the command and gives what it printed."""
    status = cli.main(["react", *map(str, words)])
    said = capsys.readouterr()
    assert status == 0, said.err
    return said.out


def gray(path: Path) -> np.ndarray:
    """A video's frames in gray, a tenth of a code apart at best."""
    return np.stack(list(media.frames_of(media.open_video(path), gray=True))).astype(float)


def starts(path: Path) -> np.ndarray:
    """The second each click starts at in a finished file's sound."""
    heard = np.abs(media.read_sound(path, 48000, 1)[0])
    loud = np.flatnonzero(heard > 0.2 * heard.max())
    return loud[np.concatenate([[True], np.diff(loud) > 4800])] / 48000


@pytest.mark.parametrize("fps", [24, 30, 29.97])
def test_a_flash_shows_on_the_first_frame_at_or_after_its_click(sound: Path, card: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str], fps: float) -> None:
    out = tmp_path / "out.mp4"
    asked(capsys, card, sound, "--preset", "flash", "--fps", fps, "--out", out)
    light = gray(out).mean(axis=(1, 2))
    rise = np.flatnonzero(np.diff(light) > 20) + 1
    seen = rise / float(media.open_video(out).fps)
    clicks = starts(out)
    assert clicks == pytest.approx(CLICKS, abs=0.002)
    late = seen - clicks
    assert len(late) == len(CLICKS)
    assert late.min() > -0.002 and late.max() < 1 / fps + 0.002


def test_a_film_that_starts_later_stays_in_time(sound: Path, card: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    out = tmp_path / "out.mp4"
    asked(capsys, card, sound, "--preset", "flash", "--start", 1.0, "--seconds", 2.5, "--out", out)
    video = media.open_video(out)
    assert video.frames == 75
    seen = (np.flatnonzero(np.diff(gray(out).mean(axis=(1, 2))) > 20) + 1) / 30
    assert starts(out) == pytest.approx([0.271, 1.046, 1.9], abs=0.002)
    assert np.abs(seen - starts(out)).max() < 1 / 30 + 0.002


def test_a_punch_is_as_large_as_its_mapping_says(sound: Path, card: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    out = tmp_path / "out.mp4"
    what = {"scale": {"from": "cue:big", "to": [1, 1.5]}}
    track = tmp_path / "x.control.json"
    assert cli.main(["map", str(sound), "--cues", "2 big", "--out", str(track)]) == 0
    asked(capsys, card, sound, "--control", track, "--map", json.dumps(what), "--fps", 30, "--out", out)
    wide = (gray(out)[:, 90] > 110).sum(axis=1)
    assert np.abs(wide[:60] - 60).max() <= 1
    assert np.abs(wide[60:] - 90).max() <= 1


def test_cuts_land_on_their_hits_and_show_the_next_source(sound: Path, card: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    white = tmp_path / "white.png"
    media.write_picture(white, np.ones((180, 320, 3)))
    out = tmp_path / "out.mp4"
    said = asked(capsys, card, sound, "--with", white, "--cut", "onset:0.5", "--fps", 30, "--out", out)
    assert "5 cuts" in said
    light = gray(out).mean(axis=(1, 2))
    changes = np.flatnonzero(np.abs(np.diff(light)) > 50) + 1
    assert changes.tolist() == [round(click * 30) for click in CLICKS]


def test_one_source_is_cut_to_other_parts_of_itself() -> None:
    plan = react.shots([300], [30, 60, 90], 120, 30)
    firsts = [plan[start][1] for start in (0, 30, 60, 90)]
    assert all(abs(one - other) > 30 for one, other in zip(firsts, firsts[1:], strict=False))
    assert all(plan[n][1] == plan[n - 1][1] + 1 for n in range(1, 120) if n % 30)


def test_frames_are_the_same_on_one_thread_as_on_four() -> None:
    frames = [(np.random.default_rng(n).random((40, 64, 3)) * 255).astype(np.uint8) for n in range(20)]
    values = {"scale": np.linspace(1, 1.3, 20), "echo": np.full(20, 0.6), "shake": np.full(20, 0.02), "glow": np.ones(20)}
    one, four = (list(react.render(iter(frames), values, 30, workers=count)) for count in (1, 4))
    assert all(np.array_equal(a, b) for a, b in zip(one, four, strict=True))


def test_a_frame_at_rest_is_the_source_to_the_byte() -> None:
    frame = (np.random.default_rng(1).random((40, 64, 3)) * 255).astype(np.uint8)
    assert np.array_equal(react.drawn(frame, [frame], REST, 0, 0.1), frame)


def test_dimming_by_half_halves_the_light_and_not_the_code() -> None:
    frame = np.full((8, 8, 3), 200, np.uint8)
    out = react.drawn(frame, [], {**REST, "dim": 0.5}, 0, 0.1)
    assert media.to_light(out[0, 0, 0] / 255) == pytest.approx(media.to_light(200 / 255) / 2, rel=0.01)
    assert out[0, 0, 0] == 146


def test_color_turns_and_drains_at_the_same_luminance() -> None:
    color = np.array([0.5, 0.2, 0.1])
    for saturation, hue in ((0, 0), (1, 120), (0.5, 40)):
        made = react.color_matrix(saturation, hue) @ color
        assert made @ react.LUMA == pytest.approx(color @ react.LUMA, rel=1e-5)
    assert np.ptp(react.color_matrix(0, 0) @ color) < 1e-6


def test_a_lane_no_frame_has_is_named_and_a_look_that_is_not_there_is_refused(sound: Path, card: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    what = '{"wobble": {"from": "kick"}, "zoom": {"from": "onset", "to": [1, 1.1]}}'
    said = asked(capsys, card, sound, "--map", what, "--seconds", 0.5, "--out", tmp_path / "x.mp4")
    assert "NOTE: wobble is nothing a frame has" in said
    assert cli.main(["react", str(card), str(sound), "--preset", "nowhere", "--out", str(tmp_path / "y.mp4")]) == 1
    assert "punch, glow, shake" in capsys.readouterr().err


def test_every_value_says_its_unit_and_a_mapping_written_in_another_is_refused(capsys: pytest.CaptureFixture[str]) -> None:
    assert react.UNITS.keys() == react.EFFECTS.keys()
    assert all(least <= react.EFFECTS[name] <= most for name, (_, least, most) in react.UNITS.items())
    for lane, high in (("split", 10), ("blur", 8), ("shake", 12), ("x", -40), ("flash", 255)):
        assert cli.main(["react", "a.mp4", "a.wav", "--map", json.dumps({lane: {"from": "snare", "to": [0, high]}}), "--out", "a.mp4"]) != 0
        assert react.UNITS[lane][0] in "".join(capsys.readouterr())
    with pytest.raises(SystemExit):
        cli.main(["react", "--help"])
    told = capsys.readouterr().out
    assert all(name in told and unit in told for name, (unit, _, _) in react.UNITS.items())


def test_a_roll_of_hits_flashes_no_more_than_three_times_a_second(card: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    at = np.arange(3 * media.RATE) / media.RATE
    roll = np.sin(2 * np.pi * 1500 * at) * np.exp(-(at % 0.125) * 60) * 0.8
    media.write_sound(tmp_path / "roll.wav", np.stack([roll, roll]))
    what = '{"flash": {"from": "onset", "release": 0.04, "to": [0, 0.9]}}'
    for words, most in (((), 3), (("--flashes",), 9)):
        out = tmp_path / f"{most}.mp4"
        asked(capsys, card, tmp_path / "roll.wav", "--map", what, "--fps", 30, "--out", out, *words)
        rises = (np.flatnonzero(np.diff(gray(out).mean(axis=(1, 2))) > 20) + 1) / 30
        fullest = max(int(((rises >= rise) & (rises < rise + 1)).sum()) for rise in rises)
        assert fullest <= most
        assert most == 3 or fullest >= 7
