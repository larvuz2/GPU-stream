# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Tests of `cutroom codefilm`: the runs a film is split into, the take a folder draws, and a render and a proof.

The render and proof tests compile a small study of their own, laid out as
`extract` lays one out (`run.sh`, `src/<unit>/build.sh`, a program that
writes RGB frames), whose every frame is a flat gray that brightens with the
frame number, so the order of the joined parts can be read back from the
film. They are skipped, saying so, where clang++ or FFmpeg is not on the
path. The lookup tests run against the real library and are skipped where it
is not installed (`CODEFILM_LIBRARY`, /opt/cutroom/code-film in the image).
Run with `pytest addons/modal/cutroom`.
"""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

import codefilm
import pytest

builds = pytest.mark.skipif(
    not (shutil.which("clang++") and shutil.which("ffmpeg") and shutil.which("ffprobe")),
    reason="clang++, ffmpeg, and ffprobe, which build and encode a study, are not all on the path",
)
library = pytest.mark.skipif(
    not (codefilm.LIBRARY / "scripts" / "styles.py").is_file(), reason=f"the library is not at {codefilm.LIBRARY}"
)

# A study's program: `render LETTER WIDTH HEIGHT FIRST COUNT`, each frame a flat gray of 60 + 2 x its number,
# or black from frame 0 for take `d`, the dark one
PROGRAM = r"""
#include <cstdio>
#include <cstdlib>
#include <vector>
int main(int argc, char **argv) {
  if (argc != 6) return 2;
  bool dark = argv[1][0] == 'd';
  int w = std::atoi(argv[2]), h = std::atoi(argv[3]), first = std::atoi(argv[4]), count = std::atoi(argv[5]);
  std::vector<unsigned char> frame(w * h * 3);
  for (int f = first; f < first + count; f++) {
    int level = dark && f < 12 ? 0 : 60 + 2 * f;
    for (auto &byte : frame) byte = level > 255 ? 255 : level;
    std::fwrite(frame.data(), 1, frame.size(), stdout);
  }
}
"""


def study(root: Path, take: str = "9a") -> Path:
    """A folder laid out as `extract` writes one, drawing take `take`."""
    folder = root / f"study-{take}"
    unit = folder / "src" / take[:-1]
    unit.mkdir(parents=True)
    (folder / "run.sh").write_text(f'#!/bin/bash\nexec python3 tools/render.py {take} "$@"\n')
    (unit / "main.cpp").write_text(PROGRAM)
    (unit / "build.sh").write_text("clang++ -std=c++20 -O1 main.cpp -o render\n")
    (folder / "recipe.json").write_text('{"recipe": {"frame": 20}}')
    return folder


def gray(video: Path, frame: int) -> float:
    """The mean level of one frame of `video`, 0 to 255."""
    pixels = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", str(video), "-vf", f"select=eq(n\\,{frame}),format=gray", "-frames:v", "1",
         "-f", "rawvideo", "-"],
        check=True, capture_output=True,
    ).stdout  # fmt: skip
    return sum(pixels) / len(pixels)


def test_the_runs_cover_every_frame_once_in_order():
    for start, frames in ((0, 144), (60, 36), (5, 1), (0, 13)):
        parts = codefilm.runs(start, frames)
        drawn = [frame for first, count in parts for frame in range(first, first + count)]
        assert drawn == list(range(start, start + frames))
        assert all(count <= codefilm.RUN_FRAMES for _, count in parts)


def test_the_take_is_read_from_either_kind_of_run_sh(tmp_path):
    for script, take in (("tools/render.py 04a", "04a"), ("tools/print_study.py 126c", "126c")):
        (tmp_path / "run.sh").write_text(f'#!/bin/bash\nset -eu\ncd "$(dirname "$0")"\nexec python3 {script} "$@"\n')
        assert codefilm.study_code(tmp_path) == take


def test_a_folder_extract_did_not_write_is_refused(tmp_path):
    with pytest.raises(SystemExit, match="no run.sh"):
        codefilm.study_code(tmp_path)


def test_a_width_upstreams_printer_would_refuse_is_refused():
    assert codefilm.frame_size(1024) == (1024, 576)
    for width in (1000, 32):
        with pytest.raises(SystemExit, match="divisible by 32"):
            codefilm.frame_size(width)


def test_a_height_gives_a_film_any_even_shape():
    assert codefilm.frame_size(1080, 1920) == (1080, 1920)
    assert (codefilm.drawn_width(1080), codefilm.drawn_width(1024)) == (1088, 1024)
    for size in ((1081, 1920), (1080, 1921), (1080, 32)):
        with pytest.raises(SystemExit, match="even width and height"):
            codefilm.frame_size(*size)


def test_a_study_cannot_be_rendered_past_its_last_frame(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    folder = study(tmp_path)
    with pytest.raises(SystemExit, match="frames 0 to 143"):
        codefilm.main(["render", str(folder), "--start", "100", "--frames", "60"])


@builds
def test_a_film_drawn_in_parallel_runs_comes_out_whole_in_order_with_its_cover_and_sheet(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    folder = study(tmp_path)
    assert codefilm.main(["render", str(folder), "--width", "128", "--frames", "40", "--jobs", "3", "--name", "t"]) == 0
    film = folder / "out" / "t.mp4"
    made = codefilm.facts(film)
    assert (made["frames"], made["rate"], made["width"], made["height"]) == (40, "24/1", 128, 72)
    assert made["primaries"] == "bt709", "the film says how its colors are to be shown"
    levels = [gray(film, frame) for frame in (0, 11, 12, 25, 39)]
    assert levels == sorted(levels) and levels[-1] - levels[0] > 60, levels
    assert (folder / "out" / "t.jpg").is_file() and (folder / "out" / "t-sheet.jpg").is_file()
    assert not list((folder / "out").glob(".render-*")), "the parts are cleared away"
    said = capsys.readouterr().out
    assert "40 frames" in said and "first frame: brightness" in said


@builds
def test_a_tall_film_is_the_middle_of_a_picture_drawn_at_a_width_every_study_takes(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    folder = study(tmp_path)
    # Each frame gray, but for the two columns the film leaves out at each side, which are white
    edged = PROGRAM.replace("std::fwrite(", "for (int i = 0; i < w * h * 3; i++) if (i / 3 % w < 2 || i / 3 % w > w - 3) frame[i] = 255;\n    std::fwrite(")
    (folder / "src" / "9" / "main.cpp").write_text(edged.replace("if (argc != 6)", "if (argc != 6 || std::atoi(argv[2]) % 32)"))
    size = ["--width", "92", "--height", "160"]
    assert codefilm.main(["render", str(folder), *size, "--frames", "24", "--name", "tall"]) == 0
    made = codefilm.facts(folder / "out" / "tall.mp4")
    assert (made["width"], made["height"], made["frames"]) == (92, 160, 24)
    assert codefilm.main(["proof", str(folder), *size, "--at", "0"]) == 0
    pixels = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", str(folder / "out" / "proof-000.png"), "-f", "rawvideo", "-pix_fmt", "gray", "-"],
        check=True, capture_output=True,
    ).stdout  # fmt: skip
    assert len(pixels) == 92 * 160 and set(pixels) == {60}, "the whole picture, and nothing of what was drawn beside it"


@builds
def test_a_film_that_opens_on_black_is_kept_but_fails_naming_it(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    folder = study(tmp_path, "9d")
    assert codefilm.main(["render", str(folder), "--width", "64", "--frames", "24", "--name", "dark"]) == 1
    assert (folder / "out" / "dark.mp4").is_file()
    assert "near black" in capsys.readouterr().err
    assert codefilm.main(["render", str(folder), "--width", "64", "--start", "12", "--frames", "12", "--name", "lit"]) == 0


@builds
def test_a_proof_draws_the_frames_named_and_one_sheet(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    folder = study(tmp_path)
    assert codefilm.main(["proof", str(folder), "--at", "0,50,143", "--width", "96"]) == 0
    out = folder / "out"
    assert sorted(p.name for p in out.glob("proof-*.png")) == ["proof-000.png", "proof-050.png", "proof-143.png"]
    assert (out / "proof.jpg").is_file()


@builds
def test_a_program_that_does_not_build_says_why(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    folder = study(tmp_path)
    (folder / "src" / "9" / "main.cpp").write_text("int main( {")
    with pytest.raises(SystemExit, match="did not build"):
        codefilm.main(["proof", str(folder), "--at", "0"])


@library
def test_the_library_finds_a_style_and_extracts_it_with_its_keep_and_change(tmp_path, monkeypatch, capfd):
    monkeypatch.chdir(tmp_path)
    assert codefilm.main(["find", "wet", "street", "night", "reflections"]) == 0
    assert "Wet streets at night" in capfd.readouterr().out
    assert codefilm.main(["extract", "503"]) == 0
    folder = tmp_path / "codefilm" / "503-wet-streets-at-night"
    assert codefilm.study_code(folder) == "126c" and (folder / "src" / "126" / "coach.hpp").is_file()
    said = capfd.readouterr().out
    assert "Keep the matched shutter samples" in said and "Replace Car::render" in said
    with pytest.raises(SystemExit, match="exists"):
        codefilm.main(["extract", "503"])
