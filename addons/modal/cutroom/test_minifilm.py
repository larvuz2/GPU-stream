# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Tests of `cutroom minifilm`: the plan's problems, the timeline a line lengthens, the cast cut, the border check, the mix, and a build.

The plan and timeline tests run anywhere. The cast and border tests draw
their pictures with Pillow. The mix, the cover, and the build make tiny
stills, clips, takes, and a score with FFmpeg's own sources in a temporary
run folder; the build renders a whole film from them at full size, the
shortest a plan allows (20 s), which takes about a minute on four cores.
Those are skipped, saying so, where `ffmpeg` is not on the path. Run with
`pytest addons/modal/cutroom`.
"""

from __future__ import annotations

import argparse
import copy
import json
import shutil
import subprocess
from pathlib import Path
from typing import Any

import minifilm
import pytest

FFMPEG = shutil.which("ffmpeg") and shutil.which("ffprobe")
renders = pytest.mark.skipif(
    not FFMPEG, reason="ffmpeg and ffprobe are not on the path"
)

PLAN: dict[str, Any] = {
    "title": "The Last Chair",
    "logline": "A chair waits.",
    "style": "warm tungsten light, soft film grain",
    "people": [
        {"id": "barber", "describe": "a barber"},
        {"id": "boy", "describe": "a boy"},
    ],
    "cast_sheet": {"cols": 2, "rows": 1, "order": ["barber", "boy"]},
    "shots": [
        {"id": "s01", "secs": 4.0, "still": True, "amb": "rain"},
        {
            "id": "s02",
            "secs": 4.0,
            "cast": ["barber"],
            "amb": "rain",
            "line": {"who": "barber", "text": "Sit."},
        },
        {
            "id": "s03",
            "secs": 4.0,
            "still": True,
            "move": "drift",
            "amb": "room",
            "card": "one winter",
        },
        {"id": "s04", "secs": 3.5, "cast": ["boy"], "amb": "room"},
        {"id": "s05", "secs": 3.0, "still": True, "move": "pull", "title": True},
    ],
}


def planned(**shot_changes: dict[str, Any]) -> dict[str, Any]:
    """A copy of `PLAN` with fields of some shots changed, by shot id."""
    plan = copy.deepcopy(PLAN)
    for shot in plan["shots"]:
        shot.update(shot_changes.get(shot["id"], {}))
    return plan


def test_a_sound_plan_has_no_problems():
    assert minifilm.problems(planned(), {}) == []


def test_each_problem_of_a_plan_is_named_with_its_shot():
    plan = planned(
        s02={"secs": 9, "line": {"who": "stranger", "text": "Sit."}},
        s03={"id": "s01"},
        s04={"title": True, "move": "spin"},
    )
    found = "\n".join(minifilm.problems(plan, {}))
    assert "s02 is 9 s" in found, "a shot longer than 8 s"
    assert "'stranger', who is not one of the people" in found, (
        "a line spoken by nobody in the plan"
    )
    assert "The id s01 names two shots" in found
    assert "s04 carries the title" in found, "a title before the last shot"
    assert "'spin'" in found, "a move there is none of"


def test_a_film_shorter_than_twenty_seconds_with_its_cards_is_named():
    plan = planned(s01={"secs": 2.0}, s02={"secs": 2.0}, s03={"secs": 2.0})
    assert any(
        "a mini film is 20 to 90 s" in problem
        for problem in minifilm.problems(plan, {})
    )


def test_a_card_on_the_first_shot_is_named_since_a_film_opens_on_a_picture():
    found = minifilm.problems(planned(s01={"card": "one winter"}), {})
    assert any("s01 has a card" in problem for problem in found)


def test_a_line_longer_than_its_shot_lengthens_that_shot_and_says_so():
    short = minifilm.timeline(planned(), {"s02": 1.0})
    long = minifilm.timeline(planned(), {"s02": 4.5})
    shot = long.shots[1]
    assert minifilm.seconds(shot.frames) >= 4.5 + minifilm.LINE_ROOM, (
        "the take and its room fit the shot"
    )
    assert short.shots[1].frames < shot.frames
    assert [s.frames for s in short.shots if s.id != "s02"] == [
        s.frames for s in long.shots if s.id != "s02"
    ]
    assert long.frames > short.frames, "the film is longer by as much"
    assert short.lengthened == [] and "s02" in long.lengthened[0]


def test_a_card_plays_before_its_shot_and_counts_in_the_length():
    line = minifilm.timeline(planned(), {})
    carded = line.shots[2]
    before = line.shots[1]
    assert carded.card == before.first + before.frames
    assert carded.first > carded.card
    assert line.frames == sum(shot.frames for shot in line.shots) + (
        carded.first - carded.card
    )


def test_the_cast_sheet_is_cut_by_its_grid_into_each_persons_face(tmp_path: Path):
    from PIL import Image, ImageDraw

    colors = [(200, 30, 30), (30, 30, 200), (30, 160, 30), (220, 200, 40)]
    sheet = Image.new("RGB", (800, 600), "white")
    draw = ImageDraw.Draw(sheet)
    for index, color in enumerate(colors):
        row, col = divmod(index, 2)
        # Each face's cell, with a white gutter of 3 px left around it
        draw.rectangle(
            (col * 400 + 3, row * 300 + 3, col * 400 + 396, row * 300 + 296), fill=color
        )
    names = ["barber", "boy", "man", "old-barber"]
    written, _ = minifilm.cut_refs(sheet, 2, 2, names, tmp_path)
    assert [path.stem for path in written] == names
    for path, color in zip(written, colors):
        with Image.open(path) as ref:
            assert ref.width < 400 and ref.height < 300
            corners = [
                ref.getpixel(at) for at in ((0, 0), (ref.width - 1, ref.height - 1))
            ]
            assert corners == [color, color], (
                f"{path.name} is its own cell, the gutter left out"
            )


def test_a_cast_sheet_drawn_with_a_margin_and_uneven_gutters_is_cut_at_its_cells(
    tmp_path: Path,
):
    from PIL import Image, ImageDraw, ImageStat

    # A print on a table: a textured margin, a flat paper edge, and three cells of texture behind gutters
    # of 40 and 12 px, none where an even division by three would fall
    sheet = Image.effect_noise((1200, 500), 30).convert("RGB")
    draw = ImageDraw.Draw(sheet)
    draw.rectangle((40, 30, 1160, 470), fill=(230, 222, 205))
    tints = [(200, 60, 60), (60, 60, 200), (60, 170, 60)]
    spans = [(70, 400), (440, 760), (772, 1130)]
    for (left, right), tint in zip(spans, tints):
        cell = Image.effect_noise((right - left, 400), 25).convert("RGB")
        sheet.paste(
            Image.blend(cell, Image.new("RGB", cell.size, tint), 0.6), (left, 50)
        )
    written, found = minifilm.cut_refs(sheet, 3, 1, ["a", "b", "c"], tmp_path)
    assert found, "the cells are found by their gutters"
    for path, tint in zip(written, tints):
        with Image.open(path) as ref:
            for x in (0, ref.width - 1):
                edge = ImageStat.Stat(ref.crop((x, 0, x + 1, ref.height))).mean
                # The edge column leans to the cell's own tint, not the paper or a neighbor
                assert max(range(3), key=lambda c: edge[c]) == max(
                    range(3), key=lambda c: tint[c]
                ), f"{path.name} is its own cell, with no margin or neighbor in it"


def picture(path: Path, dark_edge: bool = False, band: str = "") -> Path:
    """Draw a still with texture all over: optionally darkening smoothly to black at its top, or with a flat band."""
    from PIL import Image, ImageDraw

    width, height = 360, 640
    still = Image.effect_noise((width, height), 40).convert("RGB")
    draw = ImageDraw.Draw(still)
    if dark_edge:
        for y in range(height // 3):
            fade = y / (height / 3)
            draw.line((0, y, width, y), fill=(round(60 * fade),) * 3)
    if band == "letterbox":
        draw.rectangle((0, 0, width, 70), fill="black")
        draw.rectangle((0, height - 70, width, height), fill="black")
    elif band == "frame":
        draw.rectangle((0, 0, 24, height), fill="white")
        draw.rectangle((width - 24, 0, width, height), fill="white")
    still.save(path)
    return path


def test_a_bordered_still_is_flagged_and_a_full_bleed_one_is_not(tmp_path: Path):
    assert minifilm.border(picture(tmp_path / "plain.png")) is None
    assert minifilm.border(picture(tmp_path / "night.png", dark_edge=True)) is None, (
        "a sky fading to black is no band"
    )
    assert "top" in (
        minifilm.border(picture(tmp_path / "letterbox.png", band="letterbox")) or ""
    )
    assert "left" in (
        minifilm.border(picture(tmp_path / "frame.png", band="frame")) or ""
    )


def ffmpeg(*arguments: str) -> None:
    """Run FFmpeg quietly, failing the test where it fails."""
    subprocess.run(["ffmpeg", "-y", "-v", "error", *arguments], check=True)


def probe(path: Path) -> dict[str, Any]:
    """What `ffprobe` says of a file's streams and length."""
    done = subprocess.run(
        [
            "ffprobe",
            "-v",
            "error",
            "-show_entries",
            "stream=codec_type,width,height,r_frame_rate:format=duration",
            "-of",
            "json",
            str(path),
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    return json.loads(done.stdout)


def frame_brightness(video: Path, at: float, out: Path) -> float:
    """The mean brightness, 0 to 255, of a video's frame at a second."""
    ffmpeg("-ss", f"{at:.3f}", "-i", str(video), "-frames:v", "1", str(out))
    return minifilm.brightness(out)


@renders
def test_the_cover_is_taken_past_a_dark_first_shot(tmp_path: Path):
    video = tmp_path / "film.mp4"
    ffmpeg(
        "-f",
        "lavfi",
        "-i",
        "color=c=black:s=180x320:r=24:d=1",
        "-f",
        "lavfi",
        "-i",
        "testsrc2=s=180x320:r=24:d=1",
        "-filter_complex",
        "[0:v][1:v]concat=n=2:v=1[v]",
        "-map",
        "[v]",
        "-pix_fmt",
        "yuv420p",
        str(video),
    )
    shots = [
        minifilm.Shot("s01", 0, 24, 1.0, 0.0, None),
        minifilm.Shot("s02", 24, 24, 1.0, 0.0, None),
    ]
    at, lit = minifilm.make_cover(
        video, minifilm.Timeline(shots, 48, []), tmp_path / "cover.jpg"
    )
    assert at > 1.0, "the cover is the second shot's middle"
    assert lit > minifilm.DARK


@renders
def test_a_score_that_opens_on_a_click_enters_the_mix_without_it(tmp_path: Path):
    run = tmp_path / "run"
    (run / "music").mkdir(parents=True)
    # A quiet tone whose first sample is a full-scale click, shorter than the film so it is laid late
    ffmpeg(
        "-f",
        "lavfi",
        "-i",
        "sine=f=220:d=10,volume=0.02",
        "-af",
        "aeval='if(lt(t,0.002),0.95,val(0))'",
        str(run / "music" / "score.wav"),
    )
    plan = {**planned(), "music": {"file": "music/score.wav", "align": "end"}}
    for shot in plan["shots"]:
        shot["amb"] = "none"
    line = minifilm.timeline(plan, {})
    mixed = run / "mix.wav"
    minifilm.mix_sound(plan, run, line, {}, mixed)
    enters = minifilm.seconds(line.frames) - 10.0
    entry = subprocess.run(
        [
            "ffmpeg",
            "-v",
            "info",
            "-ss",
            f"{enters - 0.05:.3f}",
            "-t",
            "0.1",
            "-i",
            str(mixed),
            "-af",
            "astats=metadata=0",
            "-f",
            "null",
            "-",
        ],
        capture_output=True,
        text=True,
        check=True,
    ).stderr
    peak = float(entry.rsplit("Peak level dB:", 1)[1].split()[0])
    assert peak < -40, (
        f"the score's first sample is faded out of the mix, not a click at {peak:.1f} dB"
    )


@renders
def test_a_build_makes_a_vertical_film_of_the_planned_length_with_sound_opening_on_a_lit_frame(
    tmp_path: Path,
):
    run = tmp_path / "run"
    for folder in ("shots", "clips", "vo", "music"):
        (run / folder).mkdir(parents=True)
    for name in ("s01", "s03", "s05"):
        ffmpeg(
            "-f",
            "lavfi",
            "-i",
            "testsrc2=s=360x640",
            "-frames:v",
            "1",
            str(run / "shots" / f"{name}.png"),
        )
    for name in ("s02", "s04"):
        ffmpeg(
            "-f",
            "lavfi",
            "-i",
            "testsrc2=s=240x426:r=24:d=2",
            "-pix_fmt",
            "yuv420p",
            str(run / "clips" / f"{name}.mp4"),
        )
    ffmpeg("-f", "lavfi", "-i", "sine=f=220:d=1.5", str(run / "vo" / "s02.wav"))
    ffmpeg("-f", "lavfi", "-i", "sine=f=330:d=30", str(run / "music" / "score.wav"))
    plan = {
        **planned(),
        "music": {"file": "music/score.wav", "align": "end"},
        "mark": "A TEST",
    }
    (run / "plan.json").write_text(json.dumps(plan), encoding="utf-8")

    minifilm.cmd_build(argparse.Namespace(run=str(run), preview=False))

    film = probe(run / "out" / "video.mp4")
    picture_stream = next(s for s in film["streams"] if s["codec_type"] == "video")
    assert (picture_stream["width"], picture_stream["height"]) == (1080, 1920)
    assert picture_stream["r_frame_rate"] == "24/1"
    assert any(s["codec_type"] == "audio" for s in film["streams"])
    length = minifilm.seconds(minifilm.timeline(plan, {"s02": 1.5}).frames)
    assert abs(float(film["format"]["duration"]) - length) < 2 / minifilm.FPS
    first = frame_brightness(run / "out" / "video.mp4", 0, tmp_path / "first.png")
    assert first > minifilm.DARK, "the film opens on its first picture, not on black"
    assert minifilm.brightness(run / "out" / "cover.jpg") > minifilm.DARK
