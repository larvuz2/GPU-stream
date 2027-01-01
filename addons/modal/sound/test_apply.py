# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""`moody-sound apply`: each mapping gives the numbers its formula does, and the same ones on a sound as on a picture."""

from __future__ import annotations

from pathlib import Path

import pytest

pytest.importorskip("numpy", reason="the commands measure with NumPy")
pytest.importorskip("cv2", reason="pictures are read with OpenCV")

import numpy as np

from moody_sound import cli, media
from moody_sound.commands import apply
from moody_sound.operations import OPERATIONS, operation

RATE = 48000
STEP = 6


def heard(name: str, x: np.ndarray, other: np.ndarray | None = None, **knobs: object) -> np.ndarray:
    """A mapping's sound side on one channel, or on several, at 48 kHz and six samples to a pixel."""
    made = operation(name)
    assert made is not None
    return apply.on_sound(made, made.asked(knobs), np.atleast_2d(x), RATE, None if other is None else np.atleast_2d(other), STEP)[0]


def seen(name: str, light: np.ndarray, **knobs: object) -> np.ndarray:
    """A mapping's picture side on one picture of light, or of codes where it works in them."""
    made = operation(name)
    assert made is not None
    enter, leave = (media.to_code, media.to_light) if made.light else (np.asarray, np.asarray)
    out = next(apply.on_frames(made, made.asked(knobs), iter([enter(light.astype(np.float32))]), 24.0, None, still=True))
    return leave(out)


def film(name: str, lights: list[float], fps: float = 24.0, **knobs: object) -> np.ndarray:
    """A mapping's picture side on gray frames of these lights, as the lights that come out."""
    made = operation(name)
    assert made is not None
    frames = (media.to_code(np.full((4, 4, 3), light, np.float32)) for light in lights)
    return np.array([float(media.to_light(frame[0, 0, 0])) for frame in apply.on_frames(made, made.asked(knobs), frames, fps, None, still=False)])


def impulse(count: int) -> np.ndarray:
    """One sample of 1 and then nothing."""
    return np.eye(1, count)[0]


def tone(hz: float, count: int = 9600, level: float = 1.0) -> np.ndarray:
    """A sine."""
    return level * np.sin(2 * np.pi * hz * np.arange(count) / RATE)


def test_a_comb_of_eight_pixels_takes_out_sixteen_pixel_stripes_and_a_500_hz_tone() -> None:
    along = np.arange(320)
    stripes = np.broadcast_to((0.5 + 0.4 * np.cos(2 * np.pi * along / 16))[None, :, None], (8, 320, 3))
    left = seen("comb", stripes, offset=8)[:, 16:-16]
    assert np.ptp(left) < 2e-3
    assert left.mean() == pytest.approx(0.5, abs=2e-3)
    assert np.abs(heard("comb", tone(500), offset=8)[0, 100:]).max() < 1e-9
    assert np.abs(heard("comb", tone(1000), offset=8)[0, 100:]).max() == pytest.approx(1, abs=1e-3)


def test_a_gain_of_6_db_doubles_a_sample_and_the_light() -> None:
    assert heard("gain", np.array([0.1, -0.2])) == pytest.approx(np.array([[0.2, -0.4]]), abs=1e-6)
    assert seen("gain", np.full((2, 2, 3), 0.2)) == pytest.approx(np.full((2, 2, 3), 0.4), abs=1e-4)


def test_half_the_width_leaves_half_the_difference() -> None:
    sides = heard("width", np.stack([np.full(100, 0.8), np.full(100, 0.2)]), width=0.5)
    assert sides.sum(axis=0) == pytest.approx(np.full(100, 1.0))
    assert np.ptp(sides, axis=0) == pytest.approx(np.full(100, 0.3))
    color = np.array([0.8, 0.2, 0.2])
    made = seen("width", np.broadcast_to(color, (2, 2, 3)), width=0.5)[0, 0]
    gray = color @ np.array([0.2126, 0.7152, 0.0722])
    assert made == pytest.approx(gray + 0.5 * (color - gray), abs=1e-3)


def test_twelve_decibels_over_at_four_to_one_come_out_three_over() -> None:
    level = 10 ** (-6 / 20)
    settled = heard("compress", np.full(48000, level), threshold=-18, ratio=4)[0, -1]
    assert 20 * np.log10(settled) == pytest.approx(-15, abs=0.02)
    swinging = np.abs(heard("compress", tone(1000, 48000, level), threshold=-18, ratio=4)[0, 24000:]).max()
    assert 20 * np.log10(swinging) == pytest.approx(-15, abs=0.6)
    light = seen("compress", np.full((2, 2, 3), level), threshold=-18, ratio=4)[0, 0, 0]
    assert 20 * np.log10(light) == pytest.approx(-15, abs=0.02)


def test_a_gate_keeps_what_is_over_and_drops_what_is_under() -> None:
    assert np.abs(heard("gate", tone(1000, 48000, 0.01), threshold=-18)[0, 24000:]).max() < 1e-3
    assert np.abs(heard("gate", tone(1000, 48000, 0.5), threshold=-18)[0, 24000:]).max() == pytest.approx(0.5, abs=0.01)


def test_echoes_weigh_a_half_a_quarter_and_an_eighth() -> None:
    wanted = np.array([1, 0, 0.5, 0, 0.25, 0, 0, 0])
    frames = film("echo", [0.5, *[0.0] * 7], delay=2 / 24, copies=2, amount=0.5, decay=0.5)
    sound = heard("echo", impulse(8 * 100), delay=200 / RATE, copies=2, amount=0.5, decay=0.5)[0]
    assert sound[::100] / sound[0] == pytest.approx(wanted, abs=1e-9)
    assert frames / frames[0] == pytest.approx(wanted, abs=1e-3)


def test_a_loop_settles_where_its_sum_says_on_both_sides() -> None:
    frames = film("feedback", [0.4] * 40, delay=1 / 24, amount=0.5, back=0.5)
    sound = heard("feedback", np.full(4000, 0.4), delay=100 / RATE, amount=0.5, back=0.5)[0]
    assert sound[-1] == pytest.approx(frames[-1], abs=1e-3)
    assert frames[-1] == pytest.approx(0.4, abs=1e-3)


def test_a_trail_halves_in_the_same_time_at_any_frame_rate() -> None:
    for fps in (24.0, 60.0):
        trail = film("persist", [0.9, *[0.0] * 59], fps, half=0.5, delay=1 / fps)
        assert trail[round(fps / 2)] / trail[0] == pytest.approx(0.5, abs=5e-3)
        assert trail[1] / trail[0] == pytest.approx(0.5 ** (1 / fps / 0.5), abs=2e-3)


def test_an_average_is_the_same_on_both_and_late_by_half_its_length_on_a_sound() -> None:
    row = 0.5 + 0.3 * np.sin(np.arange(64) * 0.7)
    picture = seen("average", np.broadcast_to(row[None, :, None], (4, 64, 3)), size=5)[2, :, 0]
    sound = heard("average", np.repeat(row, STEP), size=5)[0][STEP - 1 :: STEP]
    assert sound[22:60] == pytest.approx(picture[20:58], abs=1e-3)


def test_equal_power_keeps_the_power_and_linear_the_sum() -> None:
    left, right = tone(500), tone(730)
    power = heard("crossfade", left, right, mix=0.5)[0]
    assert np.mean(power**2) == pytest.approx(0.5, abs=5e-3)
    assert heard("crossfade", left, left, mix=0.5, law="linear")[0] == pytest.approx(left, abs=1e-9)


def test_a_null_of_a_signal_with_itself_is_nothing() -> None:
    assert np.abs(heard("null", tone(500), tone(500))).max() == 0


def test_every_mapping_runs_on_both_sides_by_one_command(tmp_path: Path) -> None:
    card, clip = tmp_path / "card.png", tmp_path / "clip.mp4"
    media.write_picture(card, apply.test_card(160, 90))
    with media.VideoWriter(clip, (160, 90), media.Fraction(24)) as out:
        for index in range(24):
            out.write(media.bytes_of(np.roll(apply.test_card(160, 90), index * 3, axis=1)))
    for number, made in OPERATIONS.items():
        still = made.picture is not None
        given, out = (card, tmp_path / f"{number}.png") if still else (clip, tmp_path / f"{number}.mp4")
        second = ["--with", str(given)] if made.second else []
        assert cli.main(["apply", str(number), str(given), str(out), "--both", *second]) == 0, number
        assert out.is_file(), number
        beside = out.with_suffix(".wav")
        if beside.is_file():
            sound = media.read_sound(beside)
            assert np.isfinite(sound).all(), number


def test_a_setting_that_is_not_there_is_refused_with_those_that_are(capsys: pytest.CaptureFixture[str], tmp_path: Path) -> None:
    media.write_picture(tmp_path / "x.png", np.full((8, 8, 3), 0.5))
    assert cli.main(["apply", "comb", str(tmp_path / "x.png"), str(tmp_path / "y.png"), "--bits", "3"]) == 1
    assert "it has --offset" in capsys.readouterr().err
    assert cli.main(["apply", "echo", str(tmp_path / "x.png"), str(tmp_path / "y.png")]) == 1
    assert "give it a video" in capsys.readouterr().err
