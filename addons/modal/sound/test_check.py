# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""`moody-sound check`: a shift put between a picture and its sound is found again, and a picture that follows nothing is said to."""

from __future__ import annotations

import importlib.util
import shutil
from dataclasses import replace
from fractions import Fraction
from pathlib import Path

import pytest

pytest.importorskip("numpy", reason="the commands measure with NumPy")
pytest.importorskip("cv2", reason="frames are read with OpenCV")

import numpy as np

from moody_sound import cli, follow, media, page
from moody_sound.control import read

FPS = 30
HITS = np.array([0.5, 1.1, 1.45, 2.3, 2.95, 3.3, 4.2, 4.65, 5.5, 6.05, 6.6, 7.4])
"""Hits at uneven gaps, so that no shift but the true one fits."""


@pytest.fixture(scope="module")
def track(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """The control track of clicks at `HITS`."""
    folder = tmp_path_factory.mktemp("track")
    at = np.arange(round(8.2 * media.RATE)) / media.RATE
    made = np.zeros_like(at)
    for hit in HITS:
        since = at - hit
        made += np.where(since >= 0, np.sin(2 * np.pi * 900 * since) * np.exp(-np.maximum(since, 0) * 18), 0) * 0.7
    media.write_sound(folder / "hits.wav", np.stack([made, made]))
    assert cli.main(["map", str(folder / "hits.wav"), "--out", str(folder / "hits.control.json")]) == 0
    return folder / "hits.control.json"


def lit(late: float) -> follow.Picture:
    """A picture that flashes at every hit, `late` seconds after it, and fades as the sound does."""
    times = np.arange(round(8.2 * FPS)) / FPS
    since = times[:, None] - HITS[None, :] - late
    light = 0.1 + 0.7 * np.where(since >= -1e-9, np.exp(-np.maximum(since, 0) * 18), 0).sum(axis=1)
    return follow.Picture(times, light, np.abs(np.diff(light, prepend=light[0])))


@pytest.mark.parametrize("late", [-0.2, -0.05, 0.0, 0.08, 0.25])
def test_a_known_shift_comes_back_within_a_frame(track: Path, late: float) -> None:
    control, picture = read(track), lit(late)
    found = follow.followed({"onset": control.mix.events["onset"]}, picture)
    assert found.late is not None and found.kinds[0].answered == found.kinds[0].count and found.kinds[0].chance < 0.5
    assert 0 <= found.late - late + 0.003 <= 1 / FPS + 0.003
    best = follow.curves(control, picture)[0]
    assert best.r > 0.8
    assert abs(best.late - late) < 1 / FPS


@pytest.mark.parametrize("late", [0.02, 0.15, 0.2])
def test_a_beat_the_picture_does_not_follow_is_not_taken_for_its_own(late: float) -> None:
    kicks, snares = [(at, 1.0) for at in np.arange(1, 12, 1.0).tolist()], [(at, 1.0) for at in np.arange(1.5, 12, 1.0).tolist()]
    hats = [(at, 0.6) for at in np.arange(0.75, 12, 0.5).tolist()]
    times = np.arange(13 * FPS) / FPS
    since = times[:, None] - np.array([at for at, _ in [*kicks, *snares]])[None, :] - late
    light = 0.1 + 0.6 * np.where(since >= -1e-9, np.exp(-np.maximum(since, 0) * 12), 0).sum(axis=1)
    picture = follow.Picture(times, light, np.abs(np.diff(light, prepend=light[0])))
    some = follow.followed({"kick": kicks[::2], "snare": snares, "hat": hats[::3]}, picture)
    assert some.late is not None and 0 <= some.late - late + 0.003 <= 1 / FPS + 0.003
    every = follow.followed({"kick": kicks[::2], "snare": snares, "hat": hats}, picture)
    assert any(lag is not None and -0.01 <= lag - late <= 1 / FPS + 0.01 for lag in (every.late, every.other))
    assert late > 0.1 or every.late is not None and abs(every.late - late) <= 1 / FPS


def test_a_kind_that_is_not_gone_by_says_why() -> None:
    times = np.arange(8 * FPS) / FPS
    light = 0.2 + 0.5 * (times % 1 < 0.2)
    events = {
        "onset": [(at, 1.0) for at in (1.0, 2.0, 3.0, 4.0, 5.0, 6.0)],
        "kick": [(0.1, 1.0), (1.0, 1.0), (2.0, 1.0)],
        "snare": [(1.0, 1.0), (2.0, 0.2), (3.0, 0.2), (4.0, 0.2)],
        "hat": [],
    }
    found = follow.followed(events, follow.Picture(times, light, np.abs(np.diff(light, prepend=light[0]))))
    assert [made.kind for made in found.kinds] == ["onset"]
    assert found.left == {
        "kick": "2 from 0.4 to 7.6 s; it takes 3",
        "snare": "4 from 0.4 to 7.6 s, of which 1 is 0.35 strong or more; it takes 3",
        "hat": "the sound has none",
    }


def test_a_picture_that_follows_nothing_is_seldom_said_to_hit() -> None:
    rng, times, said = np.random.default_rng(1), np.arange(12 * FPS) / FPS, 0
    events = {"kick": [(at, 1.0) for at in np.arange(0.5, 12, 1.0).tolist()], "hat": [(at, 0.6) for at in np.arange(0.25, 12, 0.5).tolist()]}
    for _ in range(40):
        since = times[:, None] - rng.uniform(0, 12, 12)[None, :]
        light = 0.1 + 0.5 * np.where(since >= 0, np.exp(-np.maximum(since, 0) * 9), 0).sum(axis=1)
        said += follow.followed(events, follow.Picture(times, light, np.abs(np.diff(light, prepend=light[0])))).late is not None
    assert said <= 4


def film(path: Path, light: np.ndarray) -> Path:
    """A video whose every frame is one gray."""
    with media.VideoWriter(path, (128, 72), Fraction(FPS)) as out:
        for level in light:
            out.write(np.full((72, 128, 3), round(255 * min(float(level), 1)), np.uint8))
    return path


def test_a_video_in_time_passes_and_one_shifted_fails(track: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    for name, late in (("good", 0.0), ("late", 0.15)):
        film(tmp_path / f"{name}.mp4", lit(late).light)
    assert cli.main(["check", str(tmp_path / "good.mp4"), str(track), "--within", "50"]) == 0
    assert "in time" in capsys.readouterr().out
    assert cli.main(["check", str(tmp_path / "late.mp4"), str(track), "--within", "50"]) == 1
    said = capsys.readouterr().out
    assert "ms late" in said and "move the picture earlier by" in said


def test_a_still_picture_follows_nothing(track: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    film(tmp_path / "still.mp4", np.full(90, 0.35))
    assert cli.main(["check", str(tmp_path / "still.mp4"), str(track), "--within", "50"]) == 1
    assert "nothing follows" in capsys.readouterr().out


def test_a_picture_that_moves_on_its_own_is_not_taken_for_one_that_follows(track: Path) -> None:
    control = read(track)
    times = np.arange(round(8.2 * FPS)) / FPS
    light = np.random.default_rng(3).random(len(times)) * 0.2
    picture = follow.Picture(times, light, np.abs(np.diff(light, prepend=light[0])))
    assert all(made.over < 0.45 for made in follow.followed(control.mix.events, picture).kinds)
    assert all(abs(row.r) < 0.5 for row in follow.curves(control, picture))


PAGE = """<!doctype html><body style="margin:0;height:100vh;background:#222"><audio id="a" src="hits.wav"></audio><script>
const hits = HITS, a = document.getElementById('a');
const draw = (t) => {
  const since = Math.min(...hits.map((hit) => t - hit - LATE).filter((gone) => gone >= 0), 9);
  const light = Math.round(30 + 200 * Math.exp(-since * 12));
  document.body.style.background = `rgb(${light},${light},${light})`;
};
MODE
</script></body>"""


@pytest.fixture
def watched(track: Path):
    """Writes the page beside its sound and measures how late it is; the test skipped where no Chrome can be driven."""
    if shutil.which("google-chrome") is None or importlib.util.find_spec("playwright") is None:
        pytest.skip("needs Chrome and Playwright")

    def watch(mode: str, late: float) -> tuple[follow.Followed, str]:
        path = track.parent / "page.html"
        path.write_text(PAGE.replace("HITS", str(HITS.tolist())).replace("LATE", str(late)).replace("MODE", mode), encoding="utf-8")
        frames, times, how = page.watch(path, 7.9, FPS)
        found = follow.followed({"onset": read(track).mix.events["onset"]}, follow.pictured(frames, times))
        assert found.late is not None
        return found, how

    return watch


@pytest.mark.parametrize("late", [0.0, 0.1])
def test_a_page_that_seeks_is_stepped_frame_by_frame(watched, late: float) -> None:
    found, how = watched("window.seek = draw;", late)
    assert "stepped" in how
    assert found.kinds[0].answered == found.kinds[0].count
    assert -0.003 <= found.late - late <= 1 / FPS + 0.003


def test_a_page_that_plays_is_timed_by_the_sound_it_plays(watched) -> None:
    live = "document.onclick = () => a.play(); (function next() { draw(a.currentTime); requestAnimationFrame(next); })();"
    found, how = watched(live, 0.15)
    assert "played live" in how
    assert found.kinds[0].answered >= 0.75 * found.kinds[0].count
    assert -0.02 <= found.late - 0.15 <= 0.12


def blinking(path: Path, rate: float, share: float, low: int = 20, high: int = 230, fps: int = 30, seconds: float = 4.0) -> Path:
    """A film of which so much of the picture is lit and dark by turns, so many times a second, after a second of nothing."""
    with media.VideoWriter(path, (160, 90), Fraction(fps)) as out:
        for index in range(round(seconds * fps)):
            frame = np.full((90, 160, 3), low, np.uint8)
            if index >= fps and int((index / fps - 1) * 2 * rate + 1e-6) % 2 == 0:
                frame[:, : round(160 * share)] = high
            out.write(frame)
    return path


@pytest.mark.parametrize(
    ("rate", "share", "low", "high", "warned"),
    [(5, 1, 20, 230, True), (5, 0.5, 20, 230, True), (3, 1, 20, 230, False), (5, 0.15, 20, 230, False), (5, 1, 100, 110, False), (5, 1, 235, 255, False)],
    ids=["five a second", "over half of it", "three a second", "a small part of it", "hardly lighter", "nearly white all along"],
)
def test_a_film_that_flashes_too_often_is_warned_of_with_its_times(
    track: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str], rate: float, share: float, low: int, high: int, warned: bool
) -> None:
    assert cli.main(["check", str(blinking(tmp_path / "x.mp4", rate, share, low, high)), str(track)]) == 0
    said = capsys.readouterr().out
    assert ("WARNING: more than 3 flashes within a second" in said) is warned
    if warned:
        assert float(said.partition("seizure: ")[2].partition(" to ")[0]) == pytest.approx(1, abs=0.05)


def test_flashes_are_counted_past_what_was_watched(track: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert cli.main(["check", str(blinking(tmp_path / "x.mp4", 6, 1)), str(track), "--seconds", "1"]) == 0
    assert "WARNING" in capsys.readouterr().out


def test_a_film_react_makes_passes_and_one_with_its_flashes_free_does_not(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    sound = np.zeros((1, 4 * media.RATE), np.float32)
    for at in np.arange(0.3, 3.8, 0.12):
        first = round(at * media.RATE)
        sound[0, first : first + 2400] = 0.8 * np.sin(np.arange(2400) * 0.3) * np.exp(-np.arange(2400) / 500)
    media.write_sound(tmp_path / "roll.wav", sound)
    media.write_picture(tmp_path / "card.png", np.full((90, 160, 3), 0.3))
    what = '{"flash": {"from": "onset", "release": 0.03, "to": [0, 0.9]}, "dim": {"from": "level", "to": [1, 0.3]}}'
    for words, warned in (((), False), (("--flashes",), True)):
        assert cli.main(["react", str(tmp_path / "card.png"), str(tmp_path / "roll.wav"), "--map", what, "--out", str(tmp_path / "x.mp4"), *words]) == 0
        assert ("held to three flashes a second" in capsys.readouterr().out) is not warned
        assert cli.main(["check", str(tmp_path / "x.mp4")]) == 0
        assert ("WARNING" in capsys.readouterr().out) is warned


def jumping(at: list[float]) -> follow.Picture:
    """Twenty seconds of a picture that jumps at these seconds."""
    times = np.arange(20 * FPS) / FPS
    since = times[:, None] - np.array(at)[None, :]
    light = 0.1 + 0.6 * np.where(since >= -1e-9, np.exp(-np.maximum(since, 0) * 12), 0).sum(axis=1)
    return follow.Picture(times, light, np.abs(np.diff(light, prepend=light[0])))


def test_a_lag_that_rests_on_a_few_weak_hits_is_not_told() -> None:
    hats = [(at, 0.5) for at in (2.1, 4.75, 8.3, 11.6, 16.9)]
    kicks = [(at, 1.0) for at in (1.0, 3.4, 6.2, 9.5, 13.1, 14.25, 18.0)]
    found = follow.followed({"kick": kicks, "hat": hats}, jumping([at - 0.1 for at, _ in hats[:4]]))
    assert found.by == ("hat",) and not found.sure
    assert found.strongest == 1.0
    assert follow.followed({"kick": kicks, "hat": hats}, jumping([at - 0.1 for at, _ in kicks[:5]])).sure


def test_what_is_not_told_gives_no_advice_and_does_not_pass(track: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch) -> None:
    film(tmp_path / "x.mp4", lit(0.15).light)
    told = follow.followed
    monkeypatch.setattr(follow, "followed", lambda events, picture: replace(told(events, picture), sure=False))
    assert cli.main(["check", str(tmp_path / "x.mp4"), str(track), "--within", "400"]) == 1
    said = capsys.readouterr().out
    assert "was not measured" in said and "look at the frame of the strongest hit" in said
    assert "move the picture" not in said
