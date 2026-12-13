# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Tests of `cutroom minifilm`: the plan's problems, the motion it is held to, the timeline a line lengthens, the cast cut, the border check, the mix, a build, and the sheet the clips are looked at by.

The plan and timeline tests run anywhere. The cast and border tests draw
their pictures with Pillow. The mix, the cover, the build, and the clip
sheets make stills, clips, takes, and a score with FFmpeg's own sources in a
temporary run folder; the build renders a whole film of about 20 s from a
still and clips at the sizes the models make, which takes about a minute on
four cores.
Those are skipped, saying so, where `ffmpeg` is not on the path. Run with
`pytest addons/modal/cutroom`.
"""

from __future__ import annotations

import argparse
import copy
import json
import os
import shutil
import subprocess
import sys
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
        {"id": "s01", "secs": 4.0, "amb": "rain"},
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


def test_a_film_shorter_than_ten_seconds_with_its_cards_is_named():
    plan = planned(
        **{name: {"secs": 1.5} for name in ("s01", "s02", "s03", "s04", "s05")}
    )
    del plan["shots"][2]["card"]
    assert any(
        "a mini film is 10 to 90 s" in problem
        for problem in minifilm.problems(plan, {})
    )


def test_a_fifteen_second_film_of_five_moving_shots_is_sound_and_in_the_format():
    plan = planned(
        **{name: {"secs": 3.0} for name in ("s01", "s02", "s03", "s04", "s05")}
    )
    assert minifilm.problems(plan, {}) == []
    assert minifilm.warnings(plan) == []
    assert 10 <= minifilm.seconds(minifilm.timeline(plan, {}).frames) <= 20


def test_a_plan_of_stills_is_refused_naming_every_shot_to_make_a_clip_of_but_the_last():
    plan = planned(s01={"still": True}, s02={"still": True}, s04={"still": True})
    found = minifilm.problems(plan, {})
    assert len(found) == 1 and "a mini film moves" in found[0]
    assert "s01, s02, s04" in found[0], "the shots to make clips of"
    assert "s05" not in found[0], "the last picture may stay a still"
    assert "asked_for_stills" in found[0], (
        "how a film of stills the person asked for is planned"
    )


def test_one_still_besides_the_moving_shots_is_allowed_wherever_it_falls():
    assert (
        minifilm.problems(planned(s05={"still": False}, s02={"still": True}), {}) == []
    )


def test_a_film_of_stills_the_person_asked_for_is_built():
    plan = planned(s01={"still": True}, s02={"still": True}, s04={"still": True})
    assert minifilm.problems({**plan, "asked_for_stills": True}, {}) == []
    assert any(
        "asked_for_stills is true or false" in problem
        for problem in minifilm.problems({**plan, "asked_for_stills": "yes"}, {})
    )


def test_a_shot_count_outside_the_format_is_a_warning_and_not_a_problem():
    few = planned()
    assert minifilm.problems(few, {}) == [] and minifilm.warnings(few) == []
    many = copy.deepcopy(few)
    many["shots"] = [
        {"id": f"s{index:02d}", "secs": 2.0, "amb": "room"} for index in range(1, 19)
    ]
    assert minifilm.problems(many, {}) == []
    assert any("18 shots" in warning for warning in minifilm.warnings(many))
    four = copy.deepcopy(few)
    four["shots"] = [
        {"id": f"s{index:02d}", "secs": 3.0, "amb": "room"} for index in range(1, 5)
    ]
    assert minifilm.problems(four, {}) == []
    assert any("4 shots" in warning for warning in minifilm.warnings(four))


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


def edge_chroma_gaps(video: Path, every: float) -> list[float]:
    """The largest gap, in levels, between the mean U or V of a 1080x1920 film's last 8 columns and the 16 before.

    One gap a frame, every `every` seconds, each mean taken down the whole
    height of the 4:2:0 color planes, where the last 8 columns are 4.
    """
    width, height = 1080, 1920
    raw = subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-i",
            str(video),
            "-vf",
            f"fps=1/{every}",
            "-f",
            "rawvideo",
            "-pix_fmt",
            "yuv420p",
            "-",
        ],
        capture_output=True,
        check=True,
    ).stdout
    luma, chroma = width * height, width * height // 4
    gaps = []
    for start in range(0, len(raw) - luma - 2 * chroma + 1, luma + 2 * chroma):
        gap = 0.0
        for plane in (start + luma, start + luma + chroma):
            rows = [
                raw[plane + row * width // 2 : plane + (row + 1) * width // 2]
                for row in range(height // 2)
            ]
            edge = sum(sum(row[-4:]) for row in rows) / (4 * len(rows))
            near = sum(sum(row[-12:-4]) for row in rows) / (8 * len(rows))
            gap = max(gap, abs(edge - near))
        gaps.append(gap)
    return gaps


@renders
def test_a_build_makes_a_vertical_film_of_the_planned_length_with_sound_opening_on_a_lit_frame(
    tmp_path: Path,
):
    run = tmp_path / "run"
    for folder in ("shots", "clips", "vo", "music"):
        (run / folder).mkdir(parents=True)
    # Sources at the sizes the image and video models make, gray all over, so any color at an edge is the edit's
    gray = "format=gray,geq=lum='60+150*X/W*Y/H+20*sin((X+3*N)/37)'"
    ffmpeg(
        "-f",
        "lavfi",
        "-i",
        f"color=gray:s=1536x2752,{gray}",
        "-frames:v",
        "1",
        "-pix_fmt",
        "rgb24",
        str(run / "shots" / "s05.png"),
    )
    for name in ("s01", "s02", "s03", "s04"):
        ffmpeg(
            "-f",
            "lavfi",
            "-i",
            f"color=gray:s=716x1284:r=24:d=2,{gray}",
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
    gaps = edge_chroma_gaps(run / "out" / "video.mp4", 0.5)
    assert len(gaps) > 30 and max(gaps) < 2.0, (
        f"the right edge's color matches its neighbors', not a stripe {max(gaps):.1f} levels off"
    )


def sheet_of(
    video: Path, out: Path, env: dict[str, str] | None = None
) -> subprocess.CompletedProcess[str]:
    """Run `cutroom sheet VIDEO --every 1` as the skill does after the clips, writing into `out`."""
    script = Path(minifilm.__file__).with_name("sheet.py")
    return subprocess.run(
        [sys.executable, str(script), str(video), "--every", "1", "--out", str(out)],
        capture_output=True,
        text=True,
        check=False,
        timeout=120,
        env=env,
    )


@renders
@pytest.mark.parametrize("size", ["716x1284", "717x1285"])
def test_a_sheet_is_made_of_a_silent_clip_at_the_video_models_size(
    tmp_path: Path, size: str
):
    clip = tmp_path / "s03.mp4"
    ffmpeg(
        "-f",
        "lavfi",
        "-i",
        f"testsrc2=s={size}:r=24:d=4.5",
        "-pix_fmt",
        "yuv420p",
        str(clip),
    )
    done = sheet_of(clip, tmp_path / "sheets")
    assert done.returncode == 0, done.stderr
    found = json.loads(done.stdout)
    assert found["sound"] is None, "a clip without sound has no level"
    assert (
        all(Path(path).stat().st_size > 0 for path in found["sheets"])
        and found["sheets"]
    )


@renders
def test_a_sheet_ffmpeg_cannot_make_ends_on_one_line_naming_the_signal(tmp_path: Path):
    clip = tmp_path / "s03.mp4"
    ffmpeg(
        "-f",
        "lavfi",
        "-i",
        "testsrc2=s=716x1284:r=24:d=1",
        "-pix_fmt",
        "yuv420p",
        str(clip),
    )
    tools = tmp_path / "bin"
    tools.mkdir()
    (tools / "ffprobe").symlink_to(shutil.which("ffprobe") or "ffprobe")
    aborting = tools / "ffmpeg"
    aborting.write_text(
        "#!/bin/sh\necho 'Assertion w > 0 failed at libavfilter/vf_tile.c:1' >&2\nkill -ABRT $$\n",
        encoding="utf-8",
    )
    aborting.chmod(0o755)
    env = {**os.environ, "PATH": f"{tools}{os.pathsep}{os.environ['PATH']}"}
    done = sheet_of(clip, tmp_path / "sheets", env)
    assert done.returncode == 1
    told = done.stderr.strip()
    assert (
        "\n" not in told
        and "SIGABRT" in told
        and "Assertion" in told
        and "s03.mp4" in told
    )


def test_the_film_look_and_a_warmed_clip_reach_rgb_packed_never_planar() -> None:
    """Planar RGB loses the columns past the last multiple of 16 on the image's FFmpeg, so neither graph names it."""
    import edit

    warmed = ",".join(edit.graded({**edit.CLIP, "warmth": 0.5}))
    for graph in (minifilm.film_look(1080, 1920), warmed):
        assert "format=rgb24" in graph
        assert "gbrp" not in graph
