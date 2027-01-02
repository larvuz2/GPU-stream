# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Files as they come: an output that is the input, names and titles with anything in them, samples that are no numbers, and videos that do not say how long they are."""

from __future__ import annotations

import ast
import json
import os
import shutil
import subprocess
from fractions import Fraction
from pathlib import Path

import pytest

pytest.importorskip("numpy", reason="the commands measure with NumPy")
pytest.importorskip("cv2", reason="frames are read with OpenCV")

import numpy as np

from moody_sound import bake, cli, lanes, media, page
from moody_sound import control as ct
from moody_sound.commands import inline
from moody_sound.libraries import render

TITLE = 'a\ntouch ran #\r"""\nopen("ran", "w")  # \\"""\\'
"""A title that would leave any comment or docstring it is put in as it stands."""


@pytest.fixture(autouse=True)
def _ffmpeg() -> None:
    """Every test here writes or reads a file with FFmpeg, or is next to one that does."""
    if shutil.which("ffmpeg") is None:
        pytest.skip("needs FFmpeg")


@pytest.fixture
def clip(tmp_path: Path) -> Path:
    """Two seconds of a bright picture with clicks under it."""
    made = np.zeros((2, 2 * media.RATE), np.float32)
    made[:, [12000, 36000, 60000]] = 0.9
    media.write_sound(tmp_path / "clicks.wav", made)
    with media.VideoWriter(tmp_path / "clip.mp4", (64, 48), Fraction(25), tmp_path / "clicks.wav", 2.0) as out:
        for index in range(50):
            out.write(np.full((48, 64, 3), 60 + 2 * index, np.uint8))
    return tmp_path / "clip.mp4"


def frames(path: Path) -> list[np.ndarray]:
    """Every frame of a video, small and gray."""
    return [frame.copy() for frame in media.frames_of(media.open_video(path), (16, 12), gray=True)]


def test_a_film_can_be_written_over_the_footage_it_is_made_of(clip: Path) -> None:
    assert cli.main(["react", str(clip), str(clip), "--map", '{"zoom": {"from": "onset", "to": [1, 1.1]}}', "--out", str(clip)]) == 0
    made = frames(clip)
    assert len(made) == 50
    assert np.ptp([frame.mean() for frame in made]) > 60
    assert cli.main(["apply", "1", str(clip), str(clip)]) == 0
    assert len(frames(clip)) == 50


def test_what_was_there_stays_when_a_film_fails(clip: Path) -> None:
    before = clip.read_bytes()
    with pytest.raises(RuntimeError), media.VideoWriter(clip, (64, 48), Fraction(25)) as out:
        out.write(np.zeros((48, 64, 3), np.uint8))
        raise RuntimeError
    with pytest.raises(cli.Wrong), media.VideoWriter(clip, (64, 48), Fraction(25), clip.parent / "none.wav") as out:
        for _ in range(200):
            out.write(np.zeros((48, 64, 3), np.uint8))
    assert clip.read_bytes() == before
    assert sorted(made.name for made in clip.parent.iterdir()) == ["clicks.wav", "clip.mp4"]


def test_a_reader_that_fails_is_no_end_of_the_film(clip: Path) -> None:
    video = media.open_video(clip)
    clip.write_bytes(b"not a film")
    with pytest.raises(cli.Wrong, match="could not be read to its end"):
        list(media.frames_of(video))


@pytest.mark.parametrize("name", ["take-1:dawn.mp4", "-y.mp4", "a%03d.mp4"])
def test_a_file_may_be_called_anything(clip: Path, name: str, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.chdir(clip.parent)
    os.rename(clip, name)
    sound = Path(name).with_suffix(".wav")
    assert len(frames(Path(name))) == 50
    media.write_sound(sound, media.read_sound(name))
    with media.VideoWriter(name, (64, 48), Fraction(25), sound) as out:
        for _ in range(50):
            out.write(np.zeros((48, 64, 3), np.uint8))
    assert media.open_video(name).sound


def test_samples_that_are_no_numbers_are_read_as_silence_and_counted(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    made = np.tile(np.sin(np.arange(media.RATE) * 0.1).astype(np.float32) * 0.5, (2, 1))
    made[0, 100:110], made[1, 200] = np.nan, np.inf
    media.write_sound(tmp_path / "x.wav", made)
    assert cli.main(["map", str(tmp_path / "x.wav")]) == 0
    assert "11 of the 96000 samples" in capsys.readouterr().err
    assert ct.read(tmp_path / "x.control.json").mix.channels["level"][30] > 0.7


def test_a_recording_that_does_not_say_how_long_it_is_is_measured(clip: Path) -> None:
    streamed = clip.with_suffix(".webm")
    with open(streamed, "wb") as out:
        subprocess.run([media.tool("ffmpeg"), "-v", "error", "-i", str(clip), "-c", "copy", "-f", "matroska", "-"], stdout=out, check=True)
    assert "duration" not in media.probe(streamed)["format"]
    video = media.open_video(streamed)
    assert video.fps == 25 and video.frames in (50, 51)
    assert media.seconds_of(streamed) == pytest.approx(2, abs=0.05)
    out = clip.with_name("out.mp4")
    assert cli.main(["react", str(streamed), str(streamed), "--map", '{"glow": {"from": "onset"}}', "--out", str(out)]) == 0
    assert len(frames(out)) in (50, 51)


def test_a_clock_of_a_thousand_ticks_is_no_frame_rate(clip: Path) -> None:
    assert media._rate(clip, {"avg_frame_rate": "0/0", "r_frame_rate": "1000/1"}) == 25


@pytest.fixture
def named() -> ct.Control:
    """A track whose title, cue, and stem would run as code."""
    part = ct.Part({"level": np.linspace(0, 1, 121)}, {"kick": [(0.5, 1.0), (1.5, 1.0)]})
    return ct.Control(TITLE, 2.0, 60.0, part, ct.Tempo(120), [0.0, 0.5, 1.0, 1.5], cues=[(1.0, 'x"\n</script>-->\n')], stems={"dr\nums": part})


def test_names_are_on_one_line_wherever_a_track_comes_from(named: ct.Control, tmp_path: Path) -> None:
    data = ct.to_json(ct.Control("x", 2.0, 60.0, named.mix)) | {"title": TITLE, "cues": [{"at": 1, "name": "a\u2028b"}]}
    (tmp_path / "x.json").write_text(json.dumps(data))
    read = ct.read(tmp_path / "x.json")
    for text in (named.title, read.title, named.cues[0][1], read.cues[0][1], *named.stems):
        assert len(text.splitlines()) == 1


@pytest.mark.parametrize("target", sorted(bake.targets()))
def test_a_title_stays_a_title_in_every_file_that_is_baked(target: str, named: ct.Control, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.chdir(tmp_path)
    ending = bake.targets()[target].ENDING
    places = {"blender": 'objects["Cube"].scale', "lottie": "disc.scale", "ffmpeg": "brightness", "cutroom": "brightness"}
    known = [lanes.Lane('v"""\n\\', [{"from": "level"}])]
    made = bake.Baked(named, known, 24, 0, 2, {known[0].name: places.get(target, "value")})
    out = tmp_path / f"it's $(touch ran) \\{ending}"
    written = bake.targets()[target].write(made, out)
    for path in tmp_path.iterdir():
        if path.suffix == ".py":
            ast.parse(path.read_text(encoding="utf-8"))
            assert not any(isinstance(node, ast.Call) and getattr(node.func, "id", "") == "open" for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))))
        if path.suffix in (".js", ".glsl", ".srt"):
            assert "</script" not in path.read_text(encoding="utf-8") or path.suffix != ".js"
            assert "\\\n" not in path.read_text(encoding="utf-8")
        if path.suffix == ".sh":
            (tmp_path / "cutroom").write_text("#!/bin/sh\n")
            (tmp_path / "cutroom").chmod(0o755)
            subprocess.run(["sh", str(path), "edit"], env={**os.environ, "PATH": f"{tmp_path}:{os.environ['PATH']}"}, check=True)
    for _, use in written:
        if use.startswith(("sh ", "python3 ", "blender ", "ffmpeg ")):
            command = use.partition(": ")[0] if use.startswith("sh ") else use.partition("   (")[0]
            subprocess.run(["sh", "-c", f"{command.split()[0]}() {{ :; }}; {command}"], check=True)
    assert not (tmp_path / "ran").exists()


def test_a_page_is_drawn_by_more_frame_numbers_than_a_command_line_holds(tmp_path: Path) -> None:
    (tmp_path / "x.html").write_text("<p>nothing to draw by</p>")
    try:
        with page.started("json.loads and len", {"frames": list(range(200_000))}, subprocess.DEVNULL, subprocess.DEVNULL) as work:
            work.wait(60)
    except cli.Wrong as problem:
        pytest.skip(str(problem))


def test_nothing_is_imported_from_the_folder_it_is_called_in(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    for name in ("numpy", "json", "http", "moody_sound"):
        (tmp_path / f"{name}.py").write_text("open('ran', 'w').close()\n")
    monkeypatch.chdir(tmp_path)
    try:
        with page.started("last_words", {}, subprocess.PIPE, subprocess.PIPE) as work:
            work.communicate(timeout=60)
    except cli.Wrong as problem:
        pytest.skip(str(problem))
    with pytest.raises(cli.Wrong):
        render.host({"plugin": "none.vst3"})
    assert not (tmp_path / "ran").exists()


@pytest.mark.parametrize(
    ("lane", "said"),
    [({"from": 3}, '"from" is a word'), ({"from": "level", "to": 2}, "two numbers"), ({"from": "level", "to": [0, "x"]}, "two numbers"), ({"from": "level", "low": "a"}, '"low" is a number'), ({"from": "kick", "release": [1]}, '"release" is a number')],
)
def test_a_mapping_of_the_wrong_kind_is_refused_in_words(named: ct.Control, lane: dict[str, object], said: str) -> None:
    for flash in (False, True):
        with pytest.raises(cli.Wrong, match=said):
            lanes.Lane("x", [lane], None, flash).values(named, np.zeros(1))


def test_what_cannot_be_opened_or_read_is_said_in_a_line(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    (tmp_path / "latin.html").write_bytes("<html><head></head><body>café</body></html>".encode("latin-1"))
    assert cli.main(["inline", str(tmp_path / "latin.html")]) == 1
    assert "not UTF-8" in capsys.readouterr().err
    (tmp_path / "file").write_text("x")
    media.write_sound(tmp_path / "x.wav", np.zeros((1, 4800), np.float32))
    assert cli.main(["map", str(tmp_path / "x.wav"), "--out", str(tmp_path / "file" / "x.json")]) == 1
    assert capsys.readouterr().err.startswith("ERROR: ")


def test_a_track_with_its_level_alone_is_drawn(named: ct.Control, tmp_path: Path) -> None:
    ct.write(named, tmp_path / "x.json")
    assert cli.main(["map", str(tmp_path / "x.json"), "--sheet", str(tmp_path / "x.png")]) == 0
    assert (tmp_path / "x.png").stat().st_size > 1000


def test_a_tag_counts_where_a_browser_reads_one() -> None:
    page_of = '<!-- <script src="soundmap.js"></script> <head> --><html><header>x</header><script>"<head>"</script><body>y</body></html>'
    assert inline.aside(page_of) == (page_of, set())
    made = inline.put(page_of, "K", [r"<head(?=[\s>/])[^>]*>", r"<html(?=[\s>/])[^>]*>"])
    assert made.index("<html>") < made.index("K") < made.index("<header>")
    assert inline.aside('<!-- x --><script src="soundmap.js"></script>')[1] == {"soundmap.js"}
