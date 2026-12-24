# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Tests of `cutroom edit`: the timeline its notes move, its refusals, its pieces, and what its renders hold.

The logic tests run anywhere: the sources they edit are described rather
than probed (`fake_sources`), or are black, which needs no file. The tests
that render run real FFmpeg on tiny sources they make with lavfi, in a
temporary project folder, and are skipped, saying so, where `ffmpeg` is not
on the path. Run with `pytest addons/modal/cutroom`.
"""

from __future__ import annotations

import array
import copy
import json
import math
import os
import shutil
import signal
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

import edit
import pytest

FFMPEG = shutil.which("ffmpeg") and shutil.which("ffprobe")
renders = pytest.mark.skipif(
    not FFMPEG, reason="ffmpeg and ffprobe are not on the path"
)

SOURCES = {
    "a.mp4": edit.Source("video", 10.0, True, (1920, 1080), "24"),
    "b.mp4": edit.Source("video", 6.0, False, (1920, 1080), "24"),
    "c.mp4": edit.Source("video", 5.0, True, (1920, 1080), "25"),
    "card.png": edit.Source("picture", math.inf, False, (1280, 720), "30"),
    "black": edit.Source("black", math.inf, False, (1920, 1080), "30"),
}


@pytest.fixture
def fake_sources(monkeypatch: pytest.MonkeyPatch) -> None:
    """Describe the sources of `SOURCES` without files, and every sound file as 30 s long."""
    monkeypatch.setattr(edit, "source", SOURCES.get)
    monkeypatch.setattr(edit, "sound_length", lambda path: 30.0)


def made(*clips: tuple[str, float, float]) -> edit.Edit:
    """An edit at 1920x1080 and 24 fps of clips given as (source, in, out)."""
    work: edit.Edit = {
        "size": [1920, 1080],
        "fps": "24",
        "next": 0,
        "fade": [0, 0],
        "clips": [],
        "sounds": [],
    }
    for path, start, end in clips:
        clip = {"id": edit.fresh_id(work), "source": path, "in": start, "out": end}
        work["clips"].append({**clip, **copy.deepcopy(edit.CLIP)})
    return work


def note(work: edit.Edit, *argv: str) -> str:
    """Apply one changing verb to an edit as the command line gives it, returning its sentence."""
    a = edit.parser().parse_args(list(argv))
    return edit.change(work, a)


def seconds(work: edit.Edit) -> float:
    """The edit's length in seconds."""
    return float(edit.timeline(work).total / edit.rate_of(work))


def refused(work: edit.Edit, *argv: str) -> str:
    """The sentence a verb refuses with, checking that it left the edit as it was."""
    before = copy.deepcopy(work)
    with pytest.raises(edit.Refusal) as caught:
        note(copy.deepcopy(work), *argv)
    assert work == before
    return str(caught.value)


def test_a_clips_screen_length_is_its_holds_and_its_moving_part_at_its_speed():
    work = made(("a.mp4", 2.0, 6.0))
    work["clips"][0].update(speed=2.0, hold=[0.5, 0.25])
    assert edit.screen(work["clips"][0]) == pytest.approx(2.75)
    assert edit.frames(work["clips"][0], edit.rate_of(work)) == (12, 48, 6)


def test_a_dissolve_overlaps_two_clips_so_the_edit_is_that_much_shorter():
    work = made(("a.mp4", 0.0, 4.0), ("b.mp4", 0.0, 2.0))
    work["clips"][1]["dissolve"] = 0.5
    line = edit.timeline(work)
    assert line.starts == [0, 84]
    assert seconds(work) == pytest.approx(5.5)


def test_a_dissolve_is_held_to_half_of_a_clip_a_later_trim_shortened():
    work = made(("a.mp4", 0.0, 4.0), ("b.mp4", 0.0, 2.0))
    work["clips"][1]["dissolve"] = 1.0
    work["clips"][1]["out"] = 1.0
    assert edit.timeline(work).mixes == [0, 12]


def test_handles_are_screen_seconds_and_swap_when_a_clip_plays_backward():
    clip = made(("a.mp4", 2.0, 9.0))["clips"][0]
    clip["speed"] = 2.0
    assert edit.handles(clip, SOURCES["a.mp4"]) == (1.0, 0.5)
    clip["reverse"] = True
    assert edit.handles(clip, SOURCES["a.mp4"]) == (0.5, 1.0)
    assert edit.handles(clip, SOURCES["card.png"]) == (None, None)


def test_extending_past_a_handle_is_refused_with_what_there_is_and_the_ways_out(
    fake_sources: None,
):
    work = made(("a.mp4", 0.0, 9.6))
    assert refused(work, "extend", "1", "--tail", "1") == (
        "Clip 1 has 0.4 s of tail handle, not 1 s. Take the 0.4, freeze its last frame for the rest "
        "(set 1 --hold-tail 0.6), or slow it down (set 1 --speed 0.9)."
    )


def test_extending_within_a_handle_takes_source_from_the_side_that_plays_there(
    fake_sources: None,
):
    work = made(("a.mp4", 2.0, 6.0), ("card.png", 0.0, 3.0))
    note(work, "extend", "1", "--head", "1", "--tail", "0.5")
    assert (work["clips"][0]["in"], work["clips"][0]["out"]) == (1.0, 6.5)
    work["clips"][0]["reverse"] = True
    note(work, "extend", "1", "--head", "1")
    assert work["clips"][0]["out"] == 7.5, "a reversed clip's head is its source's end"
    note(work, "extend", "2", "--tail", "30")
    assert edit.screen(work["clips"][1]) == pytest.approx(33.0)


def test_a_trim_takes_the_hold_first_and_refuses_to_leave_less_than_a_frame(
    fake_sources: None,
):
    work = made(("a.mp4", 2.0, 4.0))
    work["clips"][0]["hold"] = [0.5, 0.0]
    note(work, "trim", "1", "--head", "1")
    assert work["clips"][0]["hold"] == [0.0, 0.0]
    assert work["clips"][0]["in"] == pytest.approx(2.5)
    sentence = refused(work, "trim", "1", "--tail", "1.5")
    assert "less than a frame" in sentence and "remove 1" in sentence


def test_a_roll_moves_the_cut_and_keeps_the_edits_length(fake_sources: None):
    work = made(("a.mp4", 0.0, 4.0), ("b.mp4", 1.0, 3.0))
    note(work, "roll", "1", "0.5")
    assert seconds(work) == pytest.approx(6.0)
    assert (work["clips"][0]["out"], work["clips"][1]["in"]) == (4.5, 1.5)
    note(work, "roll", "1", "-1")
    assert (work["clips"][0]["out"], work["clips"][1]["in"]) == (3.5, 0.5)
    assert refused(work, "roll", "1", "-0.75") == (
        "The cut after clip 1 can move at most 0.5 s earlier: clip 2 has no more head handle."
    )
    assert "clip 2 would be gone" in refused(work, "roll", "1", "3")
    assert "the last" in refused(work, "roll", "2", "1")


def test_a_slip_shows_another_part_of_the_take_in_the_same_place(
    fake_sources: None,
):
    work = made(("a.mp4", 1.0, 3.0), ("b.mp4", 0.0, 5.0))
    before = edit.timeline(work)
    note(work, "slip", "2", "0.5")
    assert (work["clips"][1]["in"], work["clips"][1]["out"]) == (0.5, 5.5)
    assert edit.timeline(work) == before
    assert refused(work, "slip", "2", "1") == (
        "Clip 2 has 0.5 s of take after its out, not 1 s. Slip it 0.5 s at most, or shorten it first "
        "(trim 2 --tail 0.5)."
    )
    assert "no take to slip" in refused(made(("card.png", 0, 3)), "slip", "1", "1")


def test_a_split_keeps_the_first_parts_id_hold_dissolve_and_sounds(
    fake_sources: None,
):
    work = made(("a.mp4", 0.0, 2.0), ("b.mp4", 1.0, 5.0))
    second = work["clips"][1]
    second.update(hold=[0.5, 1.0], dissolve=0.5, text="Later", flip="h")
    work["sounds"].append(
        {
            "source": "vo.wav",
            "as": "voice",
            "clip": second["id"],
            "offset": 0.2,
            "from": 0.0,
            "volume": 1.0,
            "fade": [0, 0],
        }
    )
    length = seconds(work)
    note(work, "split", "2", "1.5")
    first, other = work["clips"][1], work["clips"][2]
    assert seconds(work) == pytest.approx(length)
    assert (first["id"], first["hold"], first["dissolve"]) == (
        second["id"],
        [0.5, 0.0],
        0.5,
    )
    assert (other["hold"], other["dissolve"], other["text"], other["flip"]) == (
        [0.0, 1.0],
        0.0,
        "Later",
        "h",
    )
    assert (first["out"], other["in"]) == (2.0, 2.0)
    assert other["id"] not in {clip["id"] for clip in work["clips"][:2]}
    assert work["sounds"][0]["clip"] == first["id"]
    assert "split it there" in refused(work, "split", "2", "0.25")


@pytest.mark.parametrize("push", [1.4, 0.7])
def test_the_parts_of_a_split_push_meet_at_one_size_and_keep_the_sizes_at_its_ends(
    fake_sources: None, push: float
):
    work = made(("a.mp4", 0.0, 4.0))
    note(work, "set", "1", "--push", str(push), "--zoom", "1.5")

    def sizes(clip: dict[str, Any]) -> list[float]:
        return [clip["zoom"] * edit.grown(clip["push"], at) for at in (0, 1)]

    first, last = sizes(work["clips"][0])
    assert last / first == pytest.approx(push)
    note(work, "split", "1", "1.5")
    before, after = (sizes(clip) for clip in work["clips"])
    assert (before[0], after[1]) == pytest.approx((first, last))
    assert before[1] == pytest.approx(after[0])
    assert min(first, last) < before[1] < max(first, last)


def test_a_reversed_clip_splits_into_the_parts_it_plays_in_order(fake_sources: None):
    work = made(("a.mp4", 2.0, 6.0))
    work["clips"][0]["reverse"] = True
    note(work, "split", "1", "1")
    assert [(c["in"], c["out"]) for c in work["clips"]] == [(5.0, 6.0), (2.0, 5.0)]


def test_a_moved_clip_takes_its_new_number(fake_sources: None):
    work = made(("a.mp4", 0, 1), ("b.mp4", 0, 1), ("card.png", 0, 1))
    note(work, "move", "3", "1")
    assert [c["source"] for c in work["clips"]] == ["card.png", "a.mp4", "b.mp4"]


def test_a_sound_on_a_removed_clip_stays_where_it_sounds(fake_sources: None):
    work = made(("a.mp4", 0, 2), ("b.mp4", 0, 3), ("card.png", 0, 3))
    note(work, "sound", "vo.wav", "--as", "voice", "--clip", "2", "--offset", "0.5")
    sentence = note(work, "remove", "1-2")
    assert work["sounds"][0]["clip"] is None
    assert work["sounds"][0]["offset"] == pytest.approx(2.5)
    assert "stays where it sounds" in sentence
    assert [c["source"] for c in work["clips"]] == ["card.png"]


def test_a_replacement_keeps_the_place_and_length_and_drops_the_old_pictures_treatments(
    fake_sources: None,
):
    work = made(("a.mp4", 0, 2), ("b.mp4", 1, 3))
    work["clips"][1].update(
        flip="h", speed=0.5, saturation=0.0, dissolve=0.5, text="Two", note="the door"
    )
    sentence = note(work, "replace", "2", "a.mp4", "--in", "3")
    clip = work["clips"][1]
    assert (clip["in"], clip["out"], clip["speed"], clip["flip"]) == (3, 7, 1.0, "")
    assert (clip["dissolve"], clip["text"], clip["note"]) == (0.5, "Two", "the door")
    assert clip["saturation"] == 1.0
    assert "dropping flipped, 0.5x, saturation 0" in sentence
    sentence = note(work, "replace", "2", "b.mp4", "--in", "4")
    assert work["clips"][1]["out"] == 6.0
    assert "2 s shorter" in sentence


def test_setting_a_speed_keeps_the_source_and_says_the_new_length(fake_sources: None):
    work = made(("a.mp4", 1.0, 5.0))
    sentence = note(work, "set", "1", "--speed", "0.5")
    assert (work["clips"][0]["in"], work["clips"][0]["out"]) == (1.0, 5.0)
    assert "8 s long" in sentence


def test_settings_out_of_their_range_are_refused(fake_sources: None):
    work = made(("a.mp4", 0, 2), ("b.mp4", 0, 2))
    assert "0.25 to 4" in refused(work, "set", "1", "--speed", "5")
    assert "1 to 4" in refused(work, "set", "1", "--zoom", "0.5")
    assert "nothing comes before it" in refused(work, "set", "1", "--dissolve", "0.5")
    assert "1 s at most" in refused(work, "set", "2", "--dissolve", "1.5")
    note(work, "set", "all", "--dissolve", "0.5")
    assert [c["dissolve"] for c in work["clips"]] == [0.0, 0.5]


def test_a_clip_too_heavy_to_hold_backward_is_refused(fake_sources: None):
    work = made(("a.mp4", 0.0, 10.0))
    work["size"] = [3840, 2160]
    assert "split it" in refused(work, "set", "1", "--reverse")
    work["size"] = [1920, 1080]
    note(work, "set", "1", "--reverse")
    assert work["clips"][0]["reverse"] is True
    assert "split it" in refused(work, "size", "3840x2160"), (
        "a later change that makes the backward clip too heavy is refused as well"
    )


def test_music_is_laid_at_the_settled_level_and_a_voice_at_full(fake_sources: None):
    work = made(("a.mp4", 0, 2))
    note(work, "sound", "bed.mp3", "--as", "music")
    note(work, "sound", "vo.wav", "--as", "voice", "--clip", "1")
    assert [s["volume"] for s in work["sounds"]] == [0.16, 1.0]
    assert work["sounds"][1]["clip"] == work["clips"][0]["id"]


def test_show_prints_a_row_for_each_clip_and_sound_with_its_handles_and_treatments(
    fake_sources: None,
):
    work = made(("a.mp4", 0.0, 4.0), ("b.mp4", 1.2, 4.4), ("card.png", 0.0, 3.0))
    work["clips"][0]["note"] = "the gate opens"
    work["clips"][1].update(flip="h", speed=0.5)
    work["clips"][2].update(text="Three days earlier")
    note(work, "sound", "bed.mp3", "--as", "music")
    rows = edit.table(work, "teaser").splitlines()
    assert rows[0] == "teaser: 3 clips, 0:13.4, 1920x1080 at 24 fps"
    assert (
        rows[2].split() == "1 0:00.0 4.0 0.0 6.0 a.mp4 0.0 4.0 the gate opens".split()
    )
    assert rows[3].split()[3:5] == ["2.4", "3.2"]
    assert rows[3].endswith("flipped, 0.5x")
    assert rows[4].split()[3:5] == ["any", "any"]
    assert rows[4].endswith('text "Three days earlier"')
    assert rows[5].split()[:4] == ["A", "0:00.0", "13.4", "music"]
    assert rows[1].index("source") == rows[2].index("a.mp4")


def test_a_note_changes_the_hash_of_the_touched_clips_piece_only_and_a_move_of_none(tmp_path: Path):
    work = made(("black", 0, 1), ("black", 0, 2), ("black", 0, 3))
    glimpse, full = (edit.Cutter(work, tmp_path, tier) for tier in ("glimpse", "full"))
    before = [glimpse.key(piece) for piece in edit.plan(work, 0, 2)]
    note(work, "set", "2", "--flip", "h")
    after = [glimpse.key(piece) for piece in edit.plan(work, 0, 2)]
    assert [b == a for b, a in zip(before, after)] == [True, False, True]
    kept = {
        tier.tier.name: {tier.key(piece) for piece in edit.plan(work, 0, 2)}
        for tier in (glimpse, full)
    }
    note(work, "move", "3", "1")
    for tier in (glimpse, full):
        assert {tier.key(piece) for piece in edit.plan(work, 0, 2)} == kept[tier.tier.name], (
            f"a {tier.tier.name} piece does not depend on its clip's number: no label is drawn on it"
        )


def test_a_dissolve_makes_a_piece_of_its_own_from_both_clips_ends():
    work = made(("black", 0, 2), ("black", 0, 2), ("black", 0, 2))
    work["clips"][1]["dissolve"] = 0.5
    work["clips"][2]["dissolve"] = 0.25
    assert edit.plan(work, 0, 2) == [
        ((0, 0, 36),),
        ((0, 36, 48), (1, 0, 12)),
        ((1, 12, 42),),
        ((1, 42, 48), (2, 0, 6)),
        ((2, 6, 48),),
    ]
    assert edit.plan(work, 1, 1) == [((1, 0, 48),)], (
        "a stretch rendered alone keeps its clip whole"
    )


def test_a_piece_made_before_there_were_pushes_keeps_its_name_and_a_push_changes_it(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    work = made(("black", 0, 1))
    piece = edit.plan(work, 0, 0)[0]
    monkeypatch.setattr(edit, "MADE_BY", tuple(key for key in edit.MADE_BY if key != "push"))
    earlier = edit.Cutter(work, tmp_path, "full").key(piece)
    monkeypatch.undo()
    assert edit.Cutter(work, tmp_path, "full").key(piece) == earlier
    note(work, "set", "1", "--push", "1.2")
    assert edit.Cutter(work, tmp_path, "full").key(piece) != earlier


def test_an_edit_and_a_take_put_aside_before_there_were_pushes_read_as_standing_still(
    fake_sources: None,
):
    work = made(("a.mp4", 0, 1))
    note(work, "replace", "1", "b.mp4")
    clip = work["clips"][0]
    del clip["push"], clip["takes"][0]["push"]
    note(edit.upgraded(work), "take", "1", "0")
    assert (clip["source"], clip["push"], clip["takes"][1]["push"]) == ("a.mp4", 1, 1)


def test_a_clips_picture_is_framed_from_its_own_size_and_its_sound_keeps_pitch_below_half_speed():
    clip = made(("a.mp4", 0, 1))["clips"][0]
    assert "force_original_aspect_ratio=decrease" in edit.framing(1920, 1080, clip)[0]
    clip.update(frame="fill", zoom=2.0, x=0.25)
    framed = ",".join(edit.framing(1920, 1080, clip))
    assert "scale=3840:2160:force_original_aspect_ratio=increase" in framed
    assert "x='(iw-ow)*0.25'" in framed and "pad=" not in framed
    assert edit.tempo(0.25) == ["atempo=0.5", "atempo=0.5"]
    assert edit.tempo(0.3) == ["atempo=0.5", "atempo=0.6"]
    assert edit.tempo(3) == ["atempo=3"]
    assert edit.tempo(1) == []


@renders
@pytest.mark.parametrize(
    ("source", "frame"),
    [
        ((604, 1284), (1920, 1080)),
        ((611, 1284), (1242, 2208)),
        ((716, 1284), (1242, 2208)),
        ((717, 1285), (1080, 1920)),
        ((1070, 2752), (1080, 1920)),
    ],
)
def test_a_filled_picture_of_any_size_reaches_every_edge_of_the_frame(
    source: tuple[int, int], frame: tuple[int, int]
):
    width, height = frame
    clip = {**edit.CLIP, "frame": "fill"}
    raw = subprocess.run(
        ["ffmpeg", "-v", "error", "-f", "lavfi"]
        + ["-i", f"color=c=0x808080:s={source[0]}x{source[1]},format=yuv420p"]
        + [
            "-frames:v",
            "1",
            "-vf",
            ",".join([*edit.framing(width, height, clip), "format=gray"]),
        ]
        + ["-f", "rawvideo", "-"],
        capture_output=True,
        check=True,
    ).stdout
    assert len(raw) == width * height, "the picture is the frame's size"
    rows = [raw[row * width : (row + 1) * width] for row in range(height)]
    edges = {
        "left": [row[0] for row in rows],
        "right": [row[-1] for row in rows],
        "top": rows[0],
        "bottom": rows[-1],
    }
    dark = {
        side: sum(line) / len(line)
        for side, line in edges.items()
        if sum(line) / len(line) < 100
    }
    assert not dark, (
        f"a {source[0]}x{source[1]} picture leaves a dark band at {dark} of {width}x{height}"
    )


def test_a_clips_color_filters_are_those_of_what_was_set_none_as_shot_and_before_the_bars(
    fake_sources: None,
):
    work = made(("a.mp4", 0, 2))
    assert edit.graded(work["clips"][0]) == []
    note(work, "set", "1", "--saturation", "0", "--warmth", "0.5")
    graded = edit.graded(work["clips"][0])
    assert graded[0] == "eq=brightness=0:contrast=1:saturation=0"
    assert "colortemperature=temperature=5000" in graded
    framed = edit.framing(1920, 1080, work["clips"][0])
    assert framed.index(graded[0]) < next(
        i for i, step in enumerate(framed) if step.startswith("pad=")
    )
    assert "-0.5 to 0.5" in refused(work, "set", "1", "--brightness", "2")
    assert edit.table(work, "t").splitlines()[2].endswith("saturation 0, warmth 0.5")


def test_the_full_render_is_timed_on_the_piece_that_reads_the_most_video(
    fake_sources: None,
):
    work = made(("a.mp4", 0, 4), ("b.mp4", 0, 5), ("card.png", 0, 12))
    note(work, "set", "1", "--speed", "0.5")
    pieces = edit.plan(work, 0, 2)
    assert [piece[0][2] for piece in pieces] == [192, 120, 288]
    assert edit.timed(work, pieces) == pieces[1]
    assert edit.timed(work, pieces[2:]) == pieces[2]


def test_a_clip_played_backward_is_not_what_the_full_render_is_timed_on(
    fake_sources: None,
):
    work = made(("a.mp4", 0, 4), ("b.mp4", 0, 5))
    note(work, "set", "2", "--reverse")
    pieces = edit.plan(work, 0, 1)
    assert edit.timed(work, pieces) == pieces[0]
    assert edit.timed(work, pieces[1:]) == pieces[1]


def test_the_table_shows_a_dissolve_as_short_as_a_later_trim_left_it(
    fake_sources: None,
):
    work = made(("a.mp4", 0.0, 4.0), ("b.mp4", 0.0, 2.0))
    note(work, "set", "2", "--dissolve", "1")
    assert edit.table(work, "t").splitlines()[3].endswith("dissolve 1")
    note(work, "trim", "2", "--tail", "1")
    assert edit.table(work, "t").splitlines()[3].endswith("dissolve 0.5")


def test_a_sound_that_starts_before_the_edit_is_said_from_where_it_is_heard(
    fake_sources: None,
):
    work = made(("a.mp4", 0.0, 4.0))
    said = note(
        work, "sound", "vo.wav", "--as", "voice", "--clip", "1", "--offset", "-1.5"
    )
    assert "starts at 0:00.0 on clip 1 and sounds 4 s" in said
    assert edit.table(work, "t").splitlines()[-1].split()[:3] == ["A", "0:00.0", "4.0"]


def test_a_fade_is_at_most_as_long_as_the_clip_it_falls_on_and_the_table_says_it(
    fake_sources: None,
):
    work = made(("a.mp4", 0.0, 3.0), ("b.mp4", 0.0, 1.0))
    assert "fade out over 1 s at most" in refused(work, "fade", "--out", "2")
    note(work, "fade", "--in", "0.5", "--out", "1")
    note(work, "trim", "2", "--tail", "0.5")
    head = edit.table(work, "t").splitlines()[0]
    assert head.endswith("fades in 0.5 s and out 0.5 s")
    assert "fade=t=out:st=0.000000:d=0.5" in ",".join(
        edit.Cutter(work, Path("edits/t"), "full").clip((1, 0, 12), 0, "")[1]
    )


def test_a_sound_takes_no_negative_fade_and_an_edit_no_sound_past_z(
    fake_sources: None,
):
    work = made(("a.mp4", 0.0, 4.0))
    said = refused(work, "sound", "bed.mp3", "--as", "music", "--fade-in", "-1")
    assert "A fade is seconds" in said
    for _ in range(26):
        note(work, "sound", "hit.wav", "--as", "sfx")
    assert "26 sounds" in refused(work, "sound", "hit.wav", "--as", "sfx")


def test_a_clip_cannot_start_past_its_sources_end(fake_sources: None):
    with pytest.raises(edit.Refusal, match="10 s long, so it cannot start at 12 s"):
        edit.new_clip("a.mp4", 12.0, None)


def test_a_video_whose_rate_varies_gives_the_standard_rate_at_or_above_its_average():
    def rate(named: str, average: str) -> str:
        return edit.steady_rate({"r_frame_rate": named, "avg_frame_rate": average})

    assert rate("120/1", "269/10") == "30"
    assert rate("90000/1", "2997/100") == "30"
    assert rate("50/1", "25/1") == "25"
    assert rate("30000/1001", "30000/1001") == "30000/1001"
    assert rate("24/1", "0/0") == "24/1"


def test_an_edit_cannot_take_the_name_its_glimpse_is_written_under():
    with pytest.raises(edit.Refusal, match="glimpse of teaser"):
        edit.slug("Teaser glimpse")
    assert edit.slug("Teaser #2") == "teaser-2"


def test_the_glimpse_is_640_on_its_long_side_in_even_numbers():
    work = made(("black", 0, 1))
    work["size"] = [1080, 1920]
    assert edit.tier(work, "glimpse")[1:3] == (360, 640)
    assert edit.tier(work, "full")[1:3] == (1080, 1920)


def test_a_frame_rate_is_an_integer_where_it_is_one_else_a_fraction():
    assert edit.rate_text("24/1") == "24"
    assert edit.rate_text("2997/100") == "2997/100"
    assert edit.rate_text("30000/1001") == "30000/1001"
    assert edit.rate_text("0/0") == "30"


def test_an_edit_that_holds_no_video_takes_the_rate_of_the_first_one_it_gets_and_keeps_it(
    fake_sources: None,
):
    work = edit.start_edit("card.png")
    note(work, "add", "card.png", "black")
    assert work["fps"] == "30"
    note(work, "add", "a.mp4")
    assert work["fps"] == "24"
    note(work, "add", "c.mp4")
    assert work["fps"] == "24"
    other = edit.start_edit("black")
    note(other, "add", "black")
    note(other, "replace", "1", "c.mp4")
    assert other["fps"] == "25"
    note(other, "replace", "1", "a.mp4")
    assert other["fps"] == "25"


def test_a_split_sends_a_sound_to_the_part_it_starts_in(fake_sources: None):
    work = made(("a.mp4", 0.0, 4.0))
    note(work, "sound", "line.wav", "--as", "voice", "--clip", "1", "--offset", "3")
    note(work, "split", "1", "1.5")
    sound = work["sounds"][0]
    assert sound["clip"] == work["clips"][1]["id"]
    assert edit.sound_start(work, sound, edit.timeline(work)) == pytest.approx(3.0)


def test_a_dissolve_set_from_clip_1_on_skips_clip_1_and_nothing_else_asked_of_it(
    fake_sources: None,
):
    work = made(("a.mp4", 0.0, 3.0), ("b.mp4", 0.0, 3.0), ("a.mp4", 3.0, 6.0))
    note(work, "set", "1-3", "--flip", "h", "--dissolve", "0.5")
    assert [clip["flip"] for clip in work["clips"]] == ["h"] * 3
    assert [clip["dissolve"] for clip in work["clips"]] == [0.0, 0.5, 0.5]
    note(work, "set", "1", "--dissolve", "0")
    assert "nothing comes before" in refused(work, "set", "1", "--dissolve", "0.5")


def test_a_number_that_is_not_finite_is_not_taken():
    for word in ("nan", "inf"):
        with pytest.raises(SystemExit):
            edit.parser().parse_args(["trim", "1", "--head", word])
        with pytest.raises(SystemExit):
            edit.parser().parse_args(["set", "1", "--speed", word])


def test_the_table_shows_a_clip_whose_file_no_longer_reads_as_a_source(
    monkeypatch: pytest.MonkeyPatch,
):
    def found(path: str) -> edit.Source | None:
        """Describe the sources of `SOURCES`, refusing `a.mp4` as a file with no picture is refused."""
        if path == "a.mp4":
            raise edit.Refusal("a.mp4 has no picture; lay it as a sound instead.")
        return SOURCES.get(path)

    monkeypatch.setattr(edit, "source", found)
    work = made(("a.mp4", 0.0, 3.0), ("b.mp4", 0.0, 2.0))
    rows = edit.table(work, "t").splitlines()
    assert "unreadable" in rows[2] and "unreadable" not in rows[3]
    note(work, "add", "c.mp4")
    assert work["fps"] == "24"


def test_the_edits_fade_is_held_to_the_time_its_first_and_last_clips_play_alone(
    fake_sources: None,
):
    work = made(("a.mp4", 0.0, 3.0), ("b.mp4", 0.0, 2.0))
    note(work, "set", "2", "--dissolve", "0.5")
    assert "fade in over 2.5 s at most" in refused(work, "fade", "--in", "3")
    assert "fade out over 1.5 s at most" in refused(work, "fade", "--out", "2")
    note(work, "fade", "--in", "2.5", "--out", "1.5")
    assert "no clips to fade" in refused(made(), "fade", "--in", "1")


def test_a_sounds_length_is_asked_of_ffprobe_once_for_each_version_of_its_file(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    asked = []

    def said(path: str) -> dict[str, Any]:
        """Stand in for `ffprobe`, keeping what it is asked."""
        asked.append(path)
        return {"streams": [{"codec_type": "audio"}], "format": {"duration": "3.0"}}

    monkeypatch.setattr(edit, "ffprobe", said)
    bed = tmp_path / "bed.wav"
    bed.write_bytes(b"one")
    assert [edit.sound_length(str(bed)) for _ in range(3)] == [3.0] * 3
    assert len(asked) == 1
    bed.write_bytes(b"another take")
    edit.sound_length(str(bed))
    assert len(asked) == 2


def here() -> dict[str, str]:
    """The environment `cutroom edit` is run with: this one, its temporary folder the current folder, so an edit's lock is left there."""
    return {**os.environ, "TMPDIR": os.getcwd()}


def cli(*argv: str) -> tuple[str, str, int]:
    """Run `cutroom edit` in the current folder, returning what it printed, what it said on stderr, and its status."""
    done = subprocess.run(
        [sys.executable, str(Path(edit.__file__)), *argv],
        capture_output=True,
        text=True,
        check=False,
        env=here(),
    )
    return done.stdout, done.stderr, done.returncode


def test_a_refusal_is_one_sentence_on_stderr_with_status_1_and_changes_nothing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    monkeypatch.chdir(tmp_path)
    assert cli("teaser", "add", "black", "black")[2] == 0
    stored = (tmp_path / "edits/teaser/edit.json").read_text()
    out, said, status = cli("teaser", "trim", "1", "--head", "5")
    assert status == 1 and out == ""
    assert said.strip().count("\n") == 0 and "Traceback" not in said
    assert "less than a frame" in said
    assert (tmp_path / "edits/teaser/edit.json").read_text() == stored


def test_undo_walks_back_one_change_at_a_time_and_refuses_with_nothing_left(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    monkeypatch.chdir(tmp_path)
    cli("teaser", "add", "black", "--out", "2")
    cli("teaser", "extend", "1", "--tail", "1")
    cli("teaser", "set", "1", "--text", "Hello")
    out, _, status = cli("teaser", "undo")
    assert status == 0 and "0:03.0" in out
    stored = json.loads((tmp_path / "edits/teaser/edit.json").read_text())
    assert stored["clips"][0]["text"] == ""
    cli("teaser", "undo")
    assert "0:02.0" in cli("teaser")[0]
    _, said, status = cli("teaser", "undo")
    assert status == 1 and "nothing to take back" in said


def test_notes_given_at_the_same_time_all_land(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    monkeypatch.chdir(tmp_path)
    cli("teaser", "add", *["black"] * 6)
    script = str(Path(edit.__file__))
    running = [
        subprocess.Popen(
            [sys.executable, script, "teaser", "set", str(number), "--flip", "h"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            env=here(),
        )
        for number in range(1, 7)
    ]
    assert [process.wait() for process in running] == [0] * 6
    stored = json.loads((tmp_path / "edits/teaser/edit.json").read_text())
    assert [clip["flip"] for clip in stored["clips"]] == ["h"] * 6
    assert len(list((tmp_path / "edits/teaser/history").glob("*.json"))) == 6


def test_a_command_that_waited_out_another_on_the_same_edit_is_refused(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    monkeypatch.setattr(edit, "HELD", 0.3)
    monkeypatch.setattr(edit.tempfile, "tempdir", str(tmp_path))
    with edit.held(tmp_path / "edits/teaser"):
        with pytest.raises(edit.Refusal, match="still working on teaser"):
            with edit.held(tmp_path / "edits/teaser"):
                pass
        with edit.held(tmp_path / "edits/other"):
            pass
    with edit.held(tmp_path / "edits/teaser"):
        pass


def test_an_edit_without_a_folder_is_refused_and_the_listing_names_the_edits(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    monkeypatch.chdir(tmp_path)
    _, said, status = cli("Teaser!", "show")
    assert status == 1 and "no edit named teaser" in said
    cli("Teaser!", "add", "black")
    assert cli()[0].split() == ["teaser", "1", "clip", "0:01.0"]


def lavfi(path: Path, picture: str, sound: str | None = None) -> None:
    """Write a tiny H.264 source from lavfi, with AAC sound where `sound` is given."""
    cmd = ["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", picture]
    if sound:
        cmd += ["-f", "lavfi", "-i", sound, "-c:a", "aac"]
    subprocess.run(
        [*cmd, "-c:v", "libx264", "-pix_fmt", "yuv420p", "-shortest", str(path)],
        check=True,
    )


def probe(path: Path) -> dict[str, Any]:
    """The frame count of a file's picture and the length of its picture and sound streams."""
    done = subprocess.run(
        [
            "ffprobe",
            "-v",
            "error",
            "-count_frames",
            "-show_entries",
            "stream=codec_type,nb_read_frames,duration",
            "-of",
            "json",
            str(path),
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    streams = {s["codec_type"]: s for s in json.loads(done.stdout)["streams"]}
    return {
        "frames": int(streams["video"]["nb_read_frames"]),
        "picture": float(streams["video"]["duration"]),
        "sound": float(streams["audio"]["duration"]),
    }


def decodes(path: Path) -> bool:
    """Whether every frame of a file decodes without an error."""
    done = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", str(path), "-f", "null", "-"],
        capture_output=True,
        text=True,
        check=False,
    )
    return done.returncode == 0 and not done.stderr.strip()


def last_json(out: str) -> dict[str, Any]:
    """The JSON line a render verb prints last."""
    return json.loads(out.strip().splitlines()[-1])


@pytest.fixture
def project(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """A project folder with two 320x180 clips at 24 fps, one with a tone and one silent, and a picture."""
    lavfi(
        tmp_path / "a.mp4",
        "testsrc2=s=320x180:r=24:d=3",
        "sine=f=440:d=3:sample_rate=48000",
    )
    lavfi(tmp_path / "b.mp4", "testsrc2=s=320x180:r=24:d=2,hue=h=90")
    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-v",
            "error",
            "-f",
            "lavfi",
            "-i",
            "testsrc2=s=320x180",
            "-frames:v",
            "1",
            str(tmp_path / "p.png"),
        ],
        check=True,
    )
    monkeypatch.chdir(tmp_path)
    return tmp_path


@renders
def test_a_glimpse_has_every_frame_the_timeline_counts_and_decodes_cleanly(
    project: Path,
):
    cli("teaser", "add", "a.mp4", "b.mp4", "p.png", "black")
    cli("teaser", "set", "2", "--dissolve", "0.5", "--reverse", "--text", "Two")
    cli("teaser", "set", "3", "--hold-tail", "0.5", "--fill", "--zoom", "1.5")
    cli("teaser", "fade", "--in", "0.5", "--out", "0.5")
    out, said, status = cli("teaser", "glimpse")
    assert status == 0, said
    found = last_json(out)
    assert (found["made"], found["reused"]) == (5, 0)
    assert found["glimpse"] == "edits/teaser-glimpse.mp4"
    assert found["final_render_minutes"] == 1 and found["final_render_seconds"] > 0
    assert not list((project / "edits/teaser/pieces").glob("*.tmp"))
    got = probe(project / found["glimpse"])
    assert got["frames"] == round(found["seconds"] * 24) == 216
    assert got["sound"] == pytest.approx(got["picture"], abs=0.01)
    assert decodes(project / found["glimpse"])


@renders
def test_dialogue_repair_preserves_the_slot_stems_and_treatments_and_can_be_undone(project: Path):
    """Install a silent test reply through the CLI and check the actual stored edit and render."""
    subprocess.run(
        ["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "sine=f=440:r=48000:d=3", "effects.wav"], check=True,
    )
    subprocess.run(
        ["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "sine=f=550:r=48000:d=1.5", "line.wav"], check=True,
    )
    assert cli("film", "add", "b.mp4")[2] == 0
    assert cli("film", "add", "a.mp4", "--in", "0.5", "--out", "2")[2] == 0
    assert cli("film", "add", "b.mp4")[2] == 0
    assert cli("film", "stems", "2", "--effects", "effects.wav", "--music", "effects.wav", "--dialogue", "effects.wav")[2] == 0
    assert cli("film", "stems", "2", "--effects-volume", "0.3", "--dialogue-volume", "0.8")[2] == 0
    assert cli("film", "set", "2", "--flip", "h", "--zoom", "1.3", "--text", "Hello", "--dissolve", "0.25")[2] == 0
    stored = project / "edits/film/edit.json"
    before = json.loads(stored.read_text())
    out, error, status = cli("film", "dialogue-input", "c2", "reply.mp4", "--at", "2")
    assert status == 0, error
    exported = last_json(out)
    assert exported["frames"] == 36
    assert edit.dialogue_picture("reply.mp4") == (36, edit.rate_of(before), (320, 180))
    assert not any(stream["codec_type"] == "audio" for stream in edit.ffprobe("reply.mp4")["streams"])
    assert cli("film", "dialogue-input", "c2", "retry.mp4")[2] == 0
    assert (project / "reply.mp4").read_bytes() == (project / "retry.mp4").read_bytes()
    assert cli("film", "set", "3", "--note", "Unrelated change")[2] == 0
    latest = json.loads(stored.read_text())
    out, error, status = cli("film", "dialogue-replace", "c2", "reply.mp4", "line.wav", "--expect", exported["token"])
    assert status == 0, error
    assert last_json(out)["kept_stems"] == ["effects", "music"]
    after = json.loads(stored.read_text())
    assert edit.timeline(latest) == edit.timeline(after)
    assert after["clips"][::2] == latest["clips"][::2]
    original, repaired = latest["clips"][1], after["clips"][1]
    assert all(original[key] == repaired[key] for key in (*edit.PICTURE_KEYS, "text", "dissolve"))
    assert repaired["stems"] == {
        "effects": {"source": "effects.wav", "offset": 0.5, "volume": 0.3},
        "music": {"source": "effects.wav", "offset": 0.5, "volume": 1.0},
        "dialogue": {"source": "line.wav", "offset": 0.0, "volume": 0.8},
    }
    _, error, status = cli("film", "replace", "2", "b.mp4", "--expect-shot", "c2", "--expect", exported["token"])
    assert status == 1 and "target shot changed" in error
    assert json.loads(stored.read_text()) == after
    _, error, status = cli("film", "glimpse")
    assert status == 0, error
    assert cli("film", "undo")[2] == 0
    assert json.loads(stored.read_text()) == latest


@renders
def test_dialogue_repair_refuses_mixed_sound_stale_tokens_and_short_video(project: Path):
    """Refuse unsafe inputs and output without creating a take or writing edit history."""
    assert cli("film", "add", "a.mp4", "b.mp4")[2] == 0
    _, error, status = cli("film", "dialogue-input", "c1", "reply.mp4")
    assert status == 1 and "Separate and attach" in error
    out, error, status = cli("film", "dialogue-input", "c2", "reply.mp4")
    assert status == 0, error
    token = last_json(out)["token"]
    stored = project / "edits/film/edit.json"
    before = stored.read_bytes()
    lavfi(project / "short.mp4", "testsrc2=s=320x180:r=24:d=1")
    _, error, status = cli("film", "dialogue-replace", "c2", "short.mp4", "line.wav", "--expect", token)
    assert status == 1 and "frame count" in error and stored.read_bytes() == before
    assert cli("film", "set", "2", "--note", "Changed during lip sync")[2] == 0
    before = stored.read_bytes()
    _, error, status = cli("film", "dialogue-replace", "c2", "reply.mp4", "line.wav", "--expect", token)
    assert status == 1 and "changed while lip sync ran" in error and stored.read_bytes() == before


@renders
def test_a_second_glimpse_after_one_note_makes_that_clips_piece_only(project: Path):
    cli("teaser", "add", "a.mp4", "b.mp4", "p.png")
    assert last_json(cli("teaser", "glimpse")[0])["made"] == 3
    cli("teaser", "set", "2", "--flip", "v")
    found = last_json(cli("teaser", "glimpse")[0])
    assert (found["made"], found["reused"]) == (1, 2)
    assert len(list((project / "edits/teaser/pieces").glob("glimpse-*.mkv"))) == 3


@renders
def test_a_take_written_over_its_file_is_made_again_by_the_next_glimpse(
    project: Path,
):
    cli("teaser", "add", "a.mp4", "b.mp4")
    assert last_json(cli("teaser", "glimpse")[0])["made"] == 2
    lavfi(project / "b.mp4", "testsrc2=s=320x180:r=24:d=2,hue=h=180")
    found = last_json(cli("teaser", "glimpse")[0])
    assert (found["made"], found["reused"]) == (1, 1)


@renders
def test_what_a_stopped_render_left_is_swept_by_the_next(project: Path):
    cli("teaser", "add", "a.mp4")
    assert cli("teaser", "glimpse")[2] == 0
    pieces = project / "edits/teaser/pieces"
    for name in ("glimpse-0000.mkv.tmp", "teaser-glimpse.mp4.tmp"):
        (pieces / name).write_bytes(b"stopped")
    assert cli("teaser", "glimpse")[2] == 0
    assert not list(pieces.glob("*.tmp"))
    assert [path.name for path in (project / "edits").glob("*.tmp*")] == []


def tone(path: Path, hertz: int, seconds: float) -> None:
    """Write a sine tone as a 48 kHz WAV."""
    source = f"sine=f={hertz}:d={seconds}:sample_rate=48000"
    subprocess.run(
        ["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", source, str(path)],
        check=True,
    )


@renders
def test_a_glimpse_of_some_clips_has_sound_as_long_as_its_picture(project: Path):
    tone(project / "bed.wav", 220, 10)
    cli("teaser", "add", "a.mp4", "b.mp4", "p.png")
    cli("teaser", "sound", "bed.wav", "--as", "music")
    out, said, status = cli("teaser", "glimpse", "--clips", "2-2")
    assert status == 0, said
    got = probe(project / last_json(out)["glimpse"])
    assert got["frames"] == 48
    assert got["sound"] == pytest.approx(got["picture"], abs=0.05)


@renders
def test_each_stretch_of_sound_on_the_timeline_carries_its_own_files_bars_measured_once(
    project: Path,
):
    tone(project / "voice.wav", 440, 3)
    subprocess.run(
        ["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "anullsrc=r=48000:d=3", str(project / "quiet.wav")],
        check=True,
    )
    cli("teaser", "add", "a.mp4", "b.mp4")
    cli("teaser", "stems", "1", "--dialogue", "voice.wav", "--effects", "quiet.wav")
    cli("teaser", "set", "1", "--hold-tail", "0.5")
    cli("teaser", "sound", "voice.wav", "--as", "music")
    found = json.loads((project / "edits/teaser/timeline.json").read_text())
    lanes = {entry["lane"]: entry for entry in found["audio"]}
    dialogue, effects, music = lanes["dialogue"], lanes["effects"], lanes["music"]
    assert len(dialogue["bars"]) == len(effects["bars"]) == 35, "ten a second of the shot on screen, its hold among them"
    assert min(dialogue["bars"][:30]) > 10 and dialogue["bars"][30:] == [0] * 5, "the voice, then silence where the clip holds"
    assert effects["bars"] == [0] * 35, "a lane draws its own file, not the mix"
    assert len(music["bars"]) == 30 and min(music["bars"]) > 10, "an eighth of full scale, as the tone was made"
    kept = (project / "edits/teaser/bars.json").stat().st_mtime_ns
    cli("teaser", "show", "--json")
    assert (project / "edits/teaser/bars.json").stat().st_mtime_ns == kept, "nothing measured again where nothing changed"


@renders
def test_a_render_is_refused_when_a_source_became_shorter_than_its_clip(
    project: Path,
):
    cli("teaser", "add", "a.mp4", "b.mp4")
    lavfi(
        project / "a.mp4",
        "testsrc2=s=320x180:r=24:d=1",
        "sine=f=440:d=1:sample_rate=48000",
    )
    out, said, status = cli("teaser", "glimpse")
    assert status == 1 and "a.mp4, is now 1" in said, said
    assert "source now 1" in cli("teaser")[0]
    assert cli("teaser", "still", "1")[2] == 1
    assert "runs out" in cli("teaser", "replace", "1", "a.mp4")[0]
    assert cli("teaser", "glimpse")[2] == 0


@renders
def test_an_edit_started_on_a_video_whose_rate_varies_does_not_take_the_rate_it_names(
    project: Path,
):
    parts = ["testsrc2=s=160x90:r=24:d=1", "testsrc2=s=160x90:r=30:d=1"]
    subprocess.run(
        ["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", parts[0]]
        + ["-f", "lavfi", "-i", parts[1]]
        + ["-filter_complex", "[0:v][1:v]concat=n=2:v=1[v]", "-map", "[v]"]
        + ["-fps_mode", "vfr", "-c:v", "libx264", "-pix_fmt", "yuv420p", "mixed.mp4"],
        check=True,
    )
    named = edit.ffprobe("mixed.mp4")["streams"][0]["r_frame_rate"]
    assert edit.Fraction(named) > 60, (
        "the source has to name a rate above what it holds"
    )
    out, said, status = cli("mixed", "add", "mixed.mp4")
    assert status == 0, said
    assert "at 30 fps" in out.splitlines()[1]


@renders
def test_a_still_of_any_kind_is_a_picture_and_a_video_that_names_no_length_is_refused(
    project: Path,
):
    for name in ("p.bmp", "p.tga"):
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", "p.png", name], check=True)
    out, said, status = cli("teaser", "add", "p.bmp", "p.tga")
    assert status == 0, said
    rows = out.splitlines()
    assert [row.split()[3:5] for row in rows[-2:]] == [["any", "any"]] * 2
    assert cli("teaser", "glimpse")[2] == 0
    subprocess.run(
        ["ffmpeg", "-y", "-v", "error", "-i", "b.mp4", "-c", "copy", "raw.h264"],
        check=True,
    )
    _, said, status = cli("teaser", "add", "raw.h264")
    assert status == 1 and "does not say how long it is" in said


def level(path: Path, start: float, below: int) -> float:
    """The mean level in dB of one second of a file's sound from `start`, under `below` hertz."""
    done = subprocess.run(
        ["ffmpeg", "-v", "info", "-ss", f"{start}", "-t", "1", "-i", str(path)]
        + ["-af", f"lowpass=f={below},lowpass=f={below},volumedetect"]
        + ["-vn", "-f", "null", "-"],
        capture_output=True,
        text=True,
        check=True,
    )
    return float(done.stderr.split("mean_volume:")[1].split()[0])


@renders
def test_music_is_pushed_down_while_a_voice_speaks(project: Path):
    tone(project / "bed.wav", 220, 6)
    tone(project / "voice.wav", 3000, 2)
    cli("teaser", "add", "black", "--out", "6")
    cli("teaser", "sound", "bed.wav", "--as", "music", "--volume", "1")
    cli("teaser", "sound", "voice.wav", "--as", "voice", "--offset", "3")
    out, said, status = cli("teaser", "glimpse")
    assert status == 0, said
    film = project / last_json(out)["glimpse"]
    assert level(film, 3.5, 600) < level(film, 1, 600) - 3


def gray(path: Path) -> bytes:
    """A picture's pixels as 8-bit gray, row by row."""
    return subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-i",
            str(path),
            "-f",
            "rawvideo",
            "-pix_fmt",
            "gray",
            "-",
        ],
        capture_output=True,
        check=True,
    ).stdout


def colors(path: Path) -> tuple[float, float]:
    """A picture's mean red less its mean blue, and how far apart a pixel's red, green, and blue are on average."""
    raw = subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-i",
            str(path),
            "-f",
            "rawvideo",
            "-pix_fmt",
            "rgb24",
            "-",
        ],
        capture_output=True,
        check=True,
    ).stdout
    pixels = len(raw) // 3
    spread = sum(
        max(raw[i : i + 3]) - min(raw[i : i + 3]) for i in range(0, len(raw), 3)
    )
    return (sum(raw[0::3]) - sum(raw[2::3])) / pixels, spread / pixels


def flat(
    path: Path, size: tuple[int, int], yuv: tuple[int, int, int], *names: str
) -> None:
    """Write a half-second 24 fps H.264 source of one color given as Y, U, and V, naming the color tags in `names`, or none.

    The tags are written by a bitstream filter (`h264_metadata`), so the
    values stay the ones given whichever FFmpeg makes the file.
    """
    width, height = size
    frame = bytes([yuv[0]]) * (width * height) + b"".join(
        bytes([value]) * (width * height // 4) for value in yuv[1:]
    )
    cmd = ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "yuv420p"]
    cmd += ["-s", f"{width}x{height}", "-r", "24", "-i", "-", "-c:v", "libx264"]
    if names:
        cmd += ["-bsf:v", "h264_metadata=" + ":".join(names)]
    subprocess.run(
        [*cmd, "-pix_fmt", "yuv420p", str(path)], input=frame * 12, check=True
    )


def rgb(path: Path, matrix: str = "auto") -> list[float]:
    """The mean red, green, and blue of a file's first frame, its picture read by `matrix`."""
    raw = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", str(path), "-frames:v", "1"]
        + [
            "-vf",
            f"scale=in_color_matrix={matrix},format=rgb24",
            "-f",
            "rawvideo",
            "-",
        ],
        capture_output=True,
        check=True,
    ).stdout
    return [sum(raw[channel::3]) / (len(raw) // 3) for channel in range(3)]


def color_tags(path: Path) -> tuple[str, ...]:
    """A file's pixel format, range, matrix, primaries, and transfer, as its picture stream names them."""
    done = subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries"]
        + ["stream=pix_fmt,color_range,color_space,color_primaries,color_transfer"]
        + ["-of", "json", str(path)],
        capture_output=True,
        text=True,
        check=True,
    )
    stream = json.loads(done.stdout)["streams"][0]
    keys = (
        "pix_fmt",
        "color_range",
        "color_space",
        "color_primaries",
        "color_transfer",
    )
    return tuple(stream.get(key, "unknown") for key in keys)


@renders
def test_every_piece_is_rec_709_at_limited_range_whatever_its_source_names(
    project: Path,
):
    flat(project / "sd601.mp4", (320, 180), (120, 90, 200), "matrix_coefficients=5")
    full = ("matrix_coefficients=1", "video_full_range_flag=1")
    flat(project / "full.mp4", (320, 180), (120, 90, 200), *full)
    cli("teaser", "add", "a.mp4", "p.png", "black", "sd601.mp4", "full.mp4")
    cli("teaser", "set", "2", "--dissolve", "0.5", "--warmth", "0.5")
    cli("teaser", "set", "4", "--saturation", "1.5")
    assert cli("teaser", "glimpse")[2] == 0
    pieces = list((project / "edits/teaser/pieces").glob("glimpse-*.mkv"))
    assert len(pieces) == 6
    assert {color_tags(piece) for piece in pieces} == {
        ("yuv420p", "tv", "bt709", "bt709", "bt709")
    }


@renders
def test_a_sources_color_comes_out_of_the_render_as_a_player_reads_the_source(
    project: Path,
):
    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-v",
            "error",
            "-f",
            "lavfi",
            "-i",
            "color=c=0xC8283C:s=320x180",
        ]
        + ["-frames:v", "1", "red.png"],
        check=True,
    )
    color = (110, 90, 170)
    flat(project / "hd.mp4", (1280, 720), color)
    flat(project / "sd.mp4", (320, 180), color)
    flat(project / "named.mp4", (1280, 720), color, "matrix_coefficients=5")
    read_by = {
        "red.png": "auto",
        "hd.mp4": "bt709",
        "sd.mp4": "bt601",
        "named.mp4": "bt601",
    }
    for number, (name, matrix) in enumerate(read_by.items()):
        cli(f"e{number}", "add", name)
        cli(f"e{number}", "set", "1", "--warmth", "0.2")
        warm = rgb(project / last_json(cli(f"e{number}", "still", "1")[0])["still"])
        cli(f"e{number}", "set", "1", "--warmth", "0")
        film = project / last_json(cli(f"e{number}", "render")[0])["render"]
        shot = project / last_json(cli(f"e{number}", "still", "1")[0])["still"]
        source = rgb(project / name, matrix)
        for found in (rgb(film, "bt709"), rgb(shot)):
            assert found == pytest.approx(source, abs=4), name
        assert warm[0] == pytest.approx(source[0], abs=4), name
        assert warm[2] < source[2] - 2, name


@renders
def test_the_bars_beside_a_fitted_picture_stay_black_when_the_clip_is_brightened(
    project: Path,
):
    flat(project / "tall.mp4", (180, 320), (120, 128, 128))
    cli("teaser", "add", "a.mp4", "tall.mp4")

    def bar_and_picture() -> tuple[int, int]:
        shot = gray(project / last_json(cli("teaser", "still", "2")[0])["still"])
        return shot[90 * 320 + 4], shot[90 * 320 + 160]

    bar, picture = bar_and_picture()
    cli("teaser", "set", "2", "--brightness", "0.3")
    bright_bar, bright_picture = bar_and_picture()
    assert bright_bar == bar < 8
    assert bright_picture > picture + 40


@renders
def test_a_clip_set_warmer_is_redder_and_one_with_no_saturation_has_no_color(
    project: Path,
):
    cli("teaser", "add", "a.mp4")

    def frame() -> tuple[float, float]:
        return colors(project / last_json(cli("teaser", "still", "1")[0])["still"])

    red, colorful = frame()
    cli("teaser", "set", "1", "--warmth", "1")
    assert frame()[0] > red + 10
    cli("teaser", "set", "1", "--warmth", "0", "--saturation", "0")
    assert frame()[1] < colorful / 10


@renders
def test_a_flipped_clips_frame_is_the_mirror_of_the_unflipped_one(project: Path):
    cli("teaser", "add", "a.mp4")
    plain = gray(
        project / last_json(cli("teaser", "still", "1", "--at", "1")[0])["still"]
    )
    cli("teaser", "set", "1", "--flip", "h")
    flipped = gray(
        project / last_json(cli("teaser", "still", "1", "--at", "1")[0])["still"]
    )
    assert len(plain) == len(flipped) == 320 * 180
    rows = [plain[y * 320 : (y + 1) * 320] for y in range(180)]
    mirrored = b"".join(row[::-1] for row in rows)
    off = sum(abs(p - q) for p, q in zip(mirrored, flipped)) / len(plain)
    unchanged = sum(abs(p - q) for p, q in zip(plain, flipped)) / len(plain)
    assert off < 2 < unchanged


@renders
@pytest.mark.parametrize(("push", "ends"), [(1.5, (1, 1.5)), (0.5, (2, 1))])
def test_a_pushed_clip_moves_at_every_step_from_the_size_it_starts_at_to_the_size_it_ends_on(
    project: Path, push: float, ends: tuple[float, float]
):
    lavfi(
        project / "box.mp4",
        "color=c=black:s=320x180:r=24:d=1,drawbox=x=140:y=70:w=40:h=40:c=white:t=fill",
    )
    cli("teaser", "add", "box.mp4")
    cli("teaser", "set", "1", "--push", str(push))

    def side(*at: str) -> float:
        """How many times its 40 pixels the white square is wide in one frame of the clip."""
        shown = gray(project / last_json(cli("teaser", "still", "1", *at)[0])["still"])
        return (sum(shown) / 255) ** 0.5 / 40

    sizes = [side("--at", str(frame / 24)) for frame in range(0, 24, 4)]
    sizes.append(side("--last"))
    assert (sizes[0], sizes[-1]) == pytest.approx(ends, abs=0.02)
    steps = [after - before for before, after in zip(sizes, sizes[1:])]
    assert all(step > 0 for step in steps) or all(step < 0 for step in steps)


def flash_and_beep(path: Path) -> None:
    """A 2 s source that is black and silent but for one white frame and a 40 ms beep, both at 1 s."""
    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-v",
            "error",
            "-f",
            "lavfi",
            "-i",
            "color=c=black:s=320x180:r=24:d=2,drawbox=c=white:t=fill:enable='eq(n,24)'",
            "-f",
            "lavfi",
            "-i",
            "aevalsrc='if(between(t,1,1.04),0.5*sin(2*PI*1000*t),0)':s=48000:d=2",
            "-c:v",
            "libx264",
            "-pix_fmt",
            "yuv420p",
            "-c:a",
            "pcm_s16le",
            str(path),
        ],
        check=True,
    )


def flashes(path: Path) -> list[float]:
    """The seconds of a render's bright frames."""
    pixels = subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-i",
            str(path),
            "-vf",
            "scale=8:8",
            "-f",
            "rawvideo",
            "-pix_fmt",
            "gray",
            "-",
        ],
        capture_output=True,
        check=True,
    ).stdout
    frames = [pixels[i : i + 64] for i in range(0, len(pixels), 64)]
    return [n / 24 for n, frame in enumerate(frames) if sum(frame) / 64 > 128]


def beeps(path: Path) -> list[float]:
    """The seconds each beep of a render starts, read off its sound in 5 ms steps."""
    raw = subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-i",
            str(path),
            "-ac",
            "1",
            "-ar",
            "48000",
            "-f",
            "s16le",
            "-",
        ],
        capture_output=True,
        check=True,
    ).stdout
    sound = array.array("h", raw)
    peak = max(abs(s) for s in sound)
    found, loud = [], False
    for start in range(0, len(sound), 240):
        now = max(abs(s) for s in sound[start : start + 240]) > peak / 4
        if now and not loud:
            found.append(start / 48000)
        loud = now
    return found


@renders
def test_sound_stays_in_step_with_the_picture_after_ten_joins_and_a_second_render_makes_nothing(
    project: Path,
):
    flash_and_beep(project / "sync.mkv")
    for index in range(10):
        start = f"{0.2 + 0.05 * index:.2f}"
        assert cli("sync", "add", "sync.mkv", "--in", start, "--out", "1.6")[2] == 0
    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-v",
            "error",
            "-f",
            "lavfi",
            "-i",
            "aevalsrc='0.1*sin(2*PI*110*t)':s=48000:d=20",
            str(project / "bed.wav"),
        ],
        check=True,
    )
    assert cli("sync", "sound", "bed.wav", "--as", "music")[2] == 0
    out, said, status = cli("sync", "render")
    assert status == 0, said
    found = last_json(out)
    assert (found["made"], found["reused"]) == (10, 0)
    film = project / found["render"]
    got = probe(film)
    work = json.loads((project / "edits/sync/edit.json").read_text())
    line = edit.timeline(work)
    assert got["frames"] == line.total
    assert got["sound"] == pytest.approx(got["picture"], abs=0.01)
    starts = [start / 24 for start in line.starts]
    shown = [
        start + (24 - math.ceil(clip["in"] * 24 - 1e-9)) / 24
        for start, clip in zip(starts, work["clips"])
    ]
    heard = [start + 1 - clip["in"] for start, clip in zip(starts, work["clips"])]
    assert flashes(film) == pytest.approx(shown, abs=1e-6), (
        "a clip starts on the first frame at or after its in"
    )
    assert beeps(film) == pytest.approx(heard, abs=1 / 24)
    assert decodes(film)
    again = last_json(cli("sync", "render")[0])
    assert (again["made"], again["reused"]) == (0, 10)


def late(path: Path, source: Path, stream: str) -> None:
    """Copy a source with its picture (`v`) or its sound (`a`) starting half a second late."""
    first, second = ["-itsoffset", "0.5"], []
    if stream == "a":
        first, second = second, first
    subprocess.run(
        ["ffmpeg", "-y", "-v", "error", *first, "-i", str(source)]
        + [*second, "-i", str(source), "-map", "0:v", "-map", "1:a", "-c", "copy"]
        + [str(path)],
        check=True,
    )


@renders
def test_a_file_whose_sound_and_picture_start_apart_plays_as_a_player_plays_it(
    project: Path,
):
    flash_and_beep(project / "sync.mkv")
    late(project / "late-sound.mkv", project / "sync.mkv", "a")
    late(project / "late-picture.mkv", project / "sync.mkv", "v")
    assert cli("apart", "add", "late-sound.mkv", "late-picture.mkv")[2] == 0
    out, said, status = cli("apart", "render")
    assert status == 0, said
    film = project / last_json(out)["render"]
    work = json.loads((project / "edits/apart/edit.json").read_text())
    second = edit.timeline(work).starts[1] / 24
    assert flashes(film) == pytest.approx([1.0, second + 1.5], abs=1e-6)
    assert beeps(film) == pytest.approx([1.5, second + 1.0], abs=1 / 24)


@renders
def test_a_render_told_to_stop_ends_its_ffmpeg_with_it(project: Path):
    assert cli("long", "add", "p.png", "--out", "600")[2] == 0
    render = subprocess.Popen(
        [sys.executable, str(Path(edit.__file__)), "long", "render"],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        env=here(),
        start_new_session=True,
    )
    try:
        deadline = time.monotonic() + 20
        while not list((project / "edits/long/pieces").glob("*.tmp")):
            assert render.poll() is None and time.monotonic() < deadline
            time.sleep(0.05)
        render.terminate()
        render.wait(timeout=20)
        with pytest.raises(ProcessLookupError):
            os.killpg(render.pid, 0)
    finally:
        try:
            os.killpg(render.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        render.wait()


@renders
def test_a_sound_file_with_a_cover_picture_is_laid_as_a_sound_and_not_cut_as_a_clip(
    project: Path,
):
    subprocess.run(
        ["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "sine=f=440:d=2"]
        + ["-i", "p.png", "-map", "0:a", "-map", "1:v", "-c:a", "aac", "-c:v", "png"]
        + ["-disposition:v:0", "attached_pic", "song.m4a"],
        check=True,
    )
    _, said, status = cli("teaser", "add", "song.m4a")
    assert status == 1 and "has no picture" in said
    assert cli("teaser", "add", "a.mp4")[2] == 0
    assert cli("teaser", "sound", "song.m4a", "--as", "music")[2] == 0


@renders
def test_a_file_whose_name_starts_with_a_dash_is_cut_and_laid_like_any_other(
    project: Path,
):
    shutil.copy("a.mp4", "-a.mp4")
    tone(project / "-bed.wav", 220, 3)
    assert cli("teaser", "add", "--", "-a.mp4")[2] == 0
    _, said, status = cli("teaser", "sound", "--as", "music", "--", "-bed.wav")
    assert status == 0, said
    _, said, status = cli("teaser", "glimpse")
    assert status == 0, said


@renders
def test_a_sheet_and_a_still_are_written_where_they_say(project: Path):
    cli("teaser", "add", "a.mp4", "b.mp4")
    found = last_json(cli("teaser", "sheet")[0])
    assert found == {"edit": "teaser", "sheet": "edits/teaser/frames.jpg", "clips": 2}
    assert (project / found["sheet"]).stat().st_size > 0
    shot = last_json(cli("teaser", "still", "2", "--last")[0])
    assert shot["still"] == "edits/teaser/stills/clip-2-47.png"
    assert (project / shot["still"]).exists()


@renders
def test_check_frames_are_taken_on_both_sides_of_a_change_of_color_tags(
    project: Path,
):
    """Sixteen frames, so the readings that cross the change run ahead of the picture, where FFmpeg 8 stalled."""
    flat(project / "one.mp4", (320, 180), (120, 90, 200))
    flat(project / "two.mp4", (320, 180), (120, 90, 200), "matrix_coefficients=5")
    Path("list.txt").write_text("file 'one.mp4'\nfile 'two.mp4'\n", encoding="utf-8")
    subprocess.run(
        ["ffmpeg", "-y", "-v", "error", "-f", "concat", "-i", "list.txt"]
        + ["-c", "copy", "joined.mp4"],
        check=True,
    )
    script = Path(edit.__file__).with_name("sheet.py")
    every = ",".join(f"{frame / 24:.3f}" for frame in range(4, 20))
    done = subprocess.run(
        [sys.executable, str(script), "joined.mp4", "--at", every, "--out", "frames"],
        capture_output=True,
        text=True,
        check=False,
        timeout=120,
    )
    assert done.returncode == 0, done.stderr
    assert (project / "frames/frames.jpg").stat().st_size > 0
