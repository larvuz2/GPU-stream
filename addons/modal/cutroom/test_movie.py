# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Tests of what `cutroom edit` does for a movie made of generated chunks: its shots, stems, takes, and timeline file.

A chunk here is one generated video cut from solid colors at hard cuts,
with a one-frame white flash inside a shot, and a tone for its own sound; its
stems are a dialogue stem of beeps at known source seconds, at 44.1 kHz and
five milliseconds longer than the chunk, and an effects stem of a steady tone
as MP3 at 32 kHz, as a separation service may return them. The logic tests
describe their sources (`described`); the rest run FFmpeg in a
temporary project folder and are skipped, saying so, without it.
"""

from __future__ import annotations

import json
import subprocess
from fractions import Fraction
from pathlib import Path

import edit
import pytest
import sheet
from test_edit import (
    SOURCES,
    beeps,
    cli,
    last_json,
    level,
    made,
    note,
    probe,
    refused,
    renders,
    tone,
)

SHOTS = ("red", "0x00FF00", "blue", "yellow")
SECONDS = (2.0, 1.5, 1.5, 1.0)


def chunk(path: Path, colors: tuple[str, ...] = SHOTS) -> None:
    """Write a 6 s 180x320 chunk at 24 fps: a shot of each color for `SECONDS`, a white frame at 4.25 s inside the third, and a 300 Hz tone."""
    inputs = []
    for color, seconds in zip(colors, SECONDS):
        inputs += ["-f", "lavfi", "-i", f"color=c={color}:s=180x320:r=24:d={seconds}"]
    joined = "".join(f"[{n}:v]" for n in range(len(colors)))
    flash = "drawbox=c=white:t=fill:enable='eq(n,102)'"
    subprocess.run(
        ["ffmpeg", "-y", "-v", "error", *inputs]
        + ["-f", "lavfi", "-i", "sine=f=300:d=6:sample_rate=48000"]
        + ["-filter_complex", f"{joined}concat=n={len(colors)}:v=1,{flash}[v]"]
        + ["-map", "[v]", "-map", f"{len(colors)}:a", "-c:v", "libx264"]
        + ["-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", str(path)],
        check=True,
    )


def dialogue_stem(path: Path, *at: float) -> None:
    """Write a dialogue stem 6.005 s long at 44.1 kHz with a 50 ms 3 kHz beep at each second of `at`."""
    beeps_ = "+".join(f"between(t,{t},{t + 0.05})" for t in at)
    subprocess.run(
        ["ffmpeg", "-y", "-v", "error", "-f", "lavfi"]
        + [
            "-i",
            f"aevalsrc='({beeps_})*0.5*sin(2*PI*3000*t)':s=44100:d=6.005",
            str(path),
        ],
        check=True,
    )


def effects_stem(path: Path) -> None:
    """Write an effects stem of a steady 600 Hz tone, 5.997 s of MP3 at 32 kHz."""
    subprocess.run(
        ["ffmpeg", "-y", "-v", "error", "-f", "lavfi"]
        + [
            "-i",
            "sine=f=600:d=5.997:sample_rate=32000",
            "-c:a",
            "libmp3lame",
            str(path),
        ],
        check=True,
    )


def stored(project: Path, name: str = "movie") -> edit.Edit:
    """An edit as its file holds it."""
    return json.loads((project / f"edits/{name}/edit.json").read_text())


def timeline_file(project: Path, name: str = "movie") -> dict:
    """The timeline file an edit's last command wrote."""
    return json.loads((project / f"edits/{name}/timeline.json").read_text())


def mean_rgb(path: Path, frames: str = "") -> list[tuple[int, int, int]]:
    """Each frame's mean color, or that of the frames `select` names in `frames`."""
    picked = f"select='{frames}'," if frames else ""
    raw = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", str(path), "-vf", f"{picked}scale=1:1"]
        + ["-fps_mode", "passthrough", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
        capture_output=True,
        check=True,
    ).stdout
    return [tuple(raw[i : i + 3]) for i in range(0, len(raw), 3)]


def hue(color: tuple[int, int, int]) -> str:
    """The test chunk's color a mean color is."""
    names = {
        "red": (255, 0, 0),
        "green": (0, 255, 0),
        "blue": (0, 0, 255),
        "yellow": (255, 255, 0),
        "magenta": (255, 0, 255),
    }
    return min(
        names, key=lambda name: sum(abs(a - b) for a, b in zip(names[name], color))
    )


@pytest.fixture
def described(monkeypatch: pytest.MonkeyPatch) -> None:
    """Describe the sources of `test_edit.SOURCES` without files, and every sound file as 30 s long."""
    monkeypatch.setattr(edit, "source", SOURCES.get)
    monkeypatch.setattr(edit, "sound_length", lambda path: 30.0)


@pytest.fixture
def movie(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """A project folder holding a chunk, its dialogue stem with beeps at 1 s and 4.5 s, its effects stem, and a magenta redo."""
    chunk(tmp_path / "chunk.mp4")
    dialogue_stem(tmp_path / "speech.wav", 1.0, 4.5)
    effects_stem(tmp_path / "effects.mp3")
    subprocess.run(
        ["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i"]
        + ["color=c=magenta:s=180x320:r=24:d=3", "-f", "lavfi", "-i", "sine=f=200:d=3"]
        + ["-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest"]
        + [str(tmp_path / "redo.mp4")],
        check=True,
    )
    monkeypatch.chdir(tmp_path)
    return tmp_path


def test_planned_shot_starts_take_the_nearest_cut_found_and_keep_their_time_where_none_is_near():
    found = edit.shot_bounds(
        [2.0, 3.5, 4.25, 5.0], [0, 2.1, 3.3, 5.6], 144, Fraction(24)
    )
    bounds = found["boundaries"]
    assert [b["frame"] for b in bounds] == [48, 84, 134]
    assert [b["confirmed"] for b in bounds] == [True, True, False]
    assert [b["detected"] for b in bounds] == [2.0, 3.5, None]
    assert found["unplanned"] == [4.25, 5.0]
    unplanned = edit.shot_bounds([2.0, 3.5], None, 144, Fraction(24))["boundaries"]
    assert [b["frame"] for b in unplanned] == [48, 84]


def test_two_planned_starts_never_share_a_cut_and_a_cut_at_an_end_makes_no_shot():
    found = edit.shot_bounds([0.1, 2.0, 5.95], [1.9, 2.1], 144, Fraction(24))
    bounds = found["boundaries"]
    assert [(b["frame"], b["confirmed"]) for b in bounds] == [(48, True), (50, False)]
    assert found["edges"] == [0.1, 5.95]


def test_a_time_is_read_as_seconds_minutes_and_seconds_or_hours_minutes_and_seconds():
    assert [edit.moment(t) for t in ("43", "0:43", "0:43.2", "1:02:10")] == [
        43.0,
        43.0,
        pytest.approx(43.2),
        3730.0,
    ]
    for bad in ("1:75", "-3", "1::2", "a", "1:2:3:4"):
        with pytest.raises(ValueError):
            edit.moment(bad)


def test_the_shot_at_a_time_on_a_cut_is_the_later_one_and_a_time_past_the_end_is_refused(
    described: None,
):
    work = made(("a.mp4", 0, 2), ("b.mp4", 1, 4), ("c.mp4", 0, 1))

    def at(text: str) -> dict:
        return edit.shot_at(work, edit.parser().parse_args(["at", text]))

    assert at("0:02")["shot"]["id"] == "c2"
    assert at("1.99")["shot"]["id"] == "c1"
    found = at("0:04.5")
    assert (found["previous"], found["shot"]["id"], found["next"]) == ("c1", "c2", "c3")
    assert found["shot"]["seconds"] == [2.0, 5.0]
    assert (found["shot"]["start"], found["shot"]["frames"]) == (48, 72)
    with pytest.raises(edit.Refusal, match="0:06.0 long, so nothing plays at 0:06.0"):
        at("6")


def test_a_new_take_keeps_the_old_one_and_choosing_it_again_brings_it_back_in_the_same_slot(
    described: None,
):
    work = made(("a.mp4", 0, 2), ("b.mp4", 1, 3), ("a.mp4", 5, 6))
    note(work, "set", "2", "--flip", "h", "--speed", "0.5")
    slot = edit.timeline(work)
    note(work, "replace", "2", "c.mp4", "--in", "0.5", "--note", "redo: she smiles")
    clip = work["clips"][1]
    assert (clip["source"], clip["in"], clip["flip"], clip["take"]) == (
        "c.mp4",
        0.5,
        "",
        1,
    )
    assert [take["note"] for take in clip["takes"]] == ["", "redo: she smiles"]
    assert edit.timeline(work) == slot, "nothing after the shot moves"
    note(work, "trim", "2", "--tail", "1")
    note(work, "take", "2", "0")
    clip = work["clips"][1]
    assert (clip["source"], clip["in"], clip["flip"], clip["speed"]) == (
        "b.mp4",
        1,
        "h",
        0.5,
    )
    assert edit.screen(clip) == pytest.approx(3.0), "the take fills the slot it is now"
    assert material_of(clip, 1)["source"] == "c.mp4"
    assert "plays already" in refused(work, "take", "2", "0")
    assert "takes 0 to 1, not 2" in refused(work, "take", "2", "2")


def material_of(clip: dict, k: int) -> dict:
    """What take `k` of a clip is cut from."""
    return edit.material(clip, k)


def test_a_new_take_shorter_than_its_slot_says_by_how_much_and_what_moves(
    described: None,
):
    work = made(("a.mp4", 0, 2), ("a.mp4", 0, 8))
    said = note(work, "replace", "2", "c.mp4", "--in", "1")
    assert "4 s shorter" in said and "--hold-tail 4" in said


def test_a_kept_dialogue_stem_is_moved_so_the_slot_hears_what_it_heard_and_new_stems_replace_it(
    described: None,
):
    work = made(("a.mp4", 0, 2), ("b.mp4", 1, 3))
    note(work, "stems", "2", "--dialogue", "d.wav", "--effects", "e.mp3")
    note(work, "replace", "2", "c.mp4", "--in", "0.5", "--keep-dialogue")
    stems = work["clips"][1]["stems"]
    assert list(stems) == ["dialogue"]
    assert stems["dialogue"]["offset"] == pytest.approx(0.5)
    assert set(edit.material(work["clips"][1], 0)["stems"]) == {"dialogue", "effects"}
    note(work, "replace", "2", "a.mp4", "--dialogue", "d2.wav", "--music", "m.wav")
    assert {
        lane: stem["source"] for lane, stem in work["clips"][1]["stems"].items()
    } == {
        "dialogue": "d2.wav",
        "music": "m.wav",
    }
    assert "not both" in refused(
        work, "replace", "2", "c.mp4", "--keep-dialogue", "--dialogue", "x.wav"
    )


def test_stems_given_to_a_chunk_go_on_every_take_cut_from_its_file_and_not_on_a_redo(
    described: None,
):
    work = made(("a.mp4", 0, 2), ("a.mp4", 2, 4), ("a.mp4", 4, 6), ("b.mp4", 0, 1))
    for clip in work["clips"][:3]:
        clip["chunk"] = "c01"
    note(work, "replace", "2", "c.mp4")
    said = note(work, "stems", "--chunk", "c01", "--dialogue", "d.wav")
    assert [bool(clip["stems"]) for clip in work["clips"]] == [True, False, True, False]
    assert "dialogue" in edit.material(work["clips"][1], 0)["stems"]
    assert "clip 2 plays a take from another file" in said
    note(work, "stems", "1", "--dialogue-volume", "0.5")
    assert work["clips"][0]["stems"]["dialogue"]["volume"] == 0.5
    assert "no dialogue stem to level" in refused(
        work, "stems", "1-2", "--dialogue-volume", "1"
    )
    assert "no chunk c09" in refused(
        work, "stems", "--chunk", "c09", "--dialogue", "d.wav"
    )
    note(work, "stems", "--chunk", "c01", "--remove", "all")
    assert not any(clip["stems"] for clip in work["clips"])


def test_a_lane_is_leveled_or_muted_for_the_whole_edit_and_the_table_says_so(
    described: None,
):
    work = made(("a.mp4", 0, 2))
    note(work, "lane", "music", "--volume", "0.5")
    note(work, "lane", "effects", "--mute")
    assert edit.lane_gain(work, "music") == 0.5 and edit.lane_gain(work, "effects") == 0
    head = edit.table(work, "t").splitlines()[0]
    assert head.endswith("effects muted, music at 0.5")
    assert "--volume V, --mute, or --unmute" in refused(work, "lane", "dialogue")


def test_a_frame_is_named_by_its_shape_and_set_by_its_name(described: None):
    assert [
        edit.aspect(*size) for size in ((1080, 1920), (1920, 1080), (2560, 1080))
    ] == [
        "9:16",
        "16:9",
        "21:9",
    ]
    assert edit.aspect(1000, 300) == "10:3"
    work = made(("a.mp4", 0, 2))
    for name in ("21:9", "9:16", "16:9"):
        note(work, "size", name)
        width, height = work["size"]
        assert width % 2 == height % 2 == 0 and edit.aspect(width, height) == name
    assert "or a shape" in refused(work, "size", "wide")


def test_the_timeline_file_has_every_field_a_page_draws_from(
    described: None, tmp_path: Path
):
    work = made(("a.mp4", 0, 2), ("b.mp4", 1, 3))
    work["clips"][0].update(shot="s01", chunk="c01")
    note(work, "stems", "1", "--dialogue", "d.wav")
    note(work, "set", "2", "--dissolve", "0.5")
    note(work, "sound", "line.wav", "--as", "voice", "--clip", "2")
    note(work, "sound", "bed.mp3", "--as", "music")
    found = edit.timeline_json(work, tmp_path / "edits/movie")
    assert {
        "schema",
        "edit",
        "render",
        "fps",
        "size",
        "aspect",
        "seconds",
        "frames",
    }.issubset(found)
    assert {"shots", "audio", "lanes", "history", "current"}.issubset(found)
    assert (found["schema"], found["current"], found["frames"]) == (1, False, 84)
    first, second = found["shots"]
    assert {
        "id",
        "n",
        "label",
        "chunk",
        "start",
        "frames",
        "source",
        "in",
        "out",
    } <= set(first)
    assert {"handles", "dissolve", "text", "note", "takes", "active", "stems"} <= set(
        first
    )
    assert (first["label"], first["chunk"], first["stems"]["dialogue"]) == (
        "s01",
        "c01",
        True,
    )
    assert (second["start"], second["dissolve"], second["handles"]) == (
        36,
        12,
        [1.0, 3.0],
    )
    lanes = [(entry["lane"], entry["shot"]) for entry in found["audio"]]
    assert lanes == [("dialogue", "c1"), ("dialogue", "c2"), ("music", None)], (
        "b.mp4 has no sound of its own, and the voice laid on clip 2 is in the dialogue lane"
    )
    assert set(found["lanes"]) >= {"dialogue", "effects", "music"}


@renders
def test_a_chunk_is_cut_where_its_picture_changes_and_a_flash_inside_a_shot_is_no_cut(
    movie: Path,
):
    assert sheet.scene_cuts("chunk.mp4") == sheet.Cuts([2.0, 3.5, 5.0], [[4.25]])
    out, said, status = cli("movie", "add", "chunk.mp4", "--shots", "--chunk", "c01")
    assert status == 0, said
    found = last_json(out)
    assert [b["frame"] for b in found["boundaries"]] == [48, 84, 120]
    work = stored(movie)
    assert work["fps"] == "24"
    assert [(clip["in"], clip["out"]) for clip in work["clips"]] == [
        (0.0, 2.0),
        (2.0, 3.5),
        (3.5, 5.0),
        (5.0, 6.0),
    ]
    assert [(c["shot"], c["chunk"]) for c in work["clips"]][-1] == ("s04", "c01")
    out, said, status = cli(
        "movie", "add", "chunk.mp4", "--shots", "--expect", "0,2.2,3.4,4.7"
    )
    assert status == 0, said
    found = last_json(out)
    assert [(b["frame"], b["confirmed"]) for b in found["boundaries"]] == [
        (48, True),
        (84, True),
        (120, True),
    ]
    assert found["chunk"] == "c02" and found["shots"][0] == "s05"
    assert (
        "Chunk c01 is in the edit already"
        in cli("movie", "add", "chunk.mp4", "--shots", "--chunk", "c01")[1]
    )


@renders
def test_a_cut_between_two_night_shots_is_found_and_the_moving_light_in_one_is_no_cut(
    tmp_path: Path,
):
    night = tmp_path / "night.mp4"
    subprocess.run(
        ["ffmpeg", "-y", "-v", "error"]
        + ["-f", "lavfi", "-i", "color=c=0x030305:s=320x180:r=24:d=2"]
        + ["-f", "lavfi", "-i", "color=c=0x1a2a33:s=40x40:r=24:d=2"]
        + ["-f", "lavfi", "-i", "color=c=0x101418:s=320x180:r=24:d=2"]
        + ["-filter_complex"]
        + [
            "[0][1]overlay=x=60*t:y=70[a];[2]noise=all_strength=4:all_flags=t[b];"
            "[a][b]concat=n=2:v=1[v]"
        ]
        + ["-map", "[v]", "-pix_fmt", "yuv420p", str(night)],
        check=True,
    )
    assert sheet.scene_cuts(str(night)) == sheet.Cuts([2.0], [])


@renders
def test_a_faint_change_beside_a_planned_start_is_the_cut_and_no_cut_where_none_was_planned(
    movie: Path,
):
    subprocess.run(
        ["ffmpeg", "-y", "-v", "error"]
        + ["-f", "lavfi", "-i", "color=c=0x202020:s=320x180:r=24:d=2"]
        + ["-f", "lavfi", "-i", "color=c=0x3a3a3a:s=320x180:r=24:d=2"]
        + ["-filter_complex", "[0][1]concat=n=2:v=1", "-pix_fmt", "yuv420p"]
        + [str(movie / "dark.mp4")],
        check=True,
    )
    whole = last_json(cli("movie", "add", "dark.mp4", "--shots")[0])
    assert whole["boundaries"] == []
    planned = last_json(
        cli("movie", "add", "dark.mp4", "--shots", "--expect", "0,2.2,3.5")[0]
    )
    assert [(b["frame"], b["confirmed"]) for b in planned["boundaries"]] == [
        (48, True),
        (84, False),
    ]


@renders
def test_stems_play_in_place_of_the_shots_sound_and_stay_with_their_picture_through_trim_split_move_and_replace(
    movie: Path,
):
    cli("movie", "add", "chunk.mp4", "--shots")
    _, said, status = cli(
        "movie",
        "stems",
        "--chunk",
        "c01",
        "--dialogue",
        "speech.wav",
        "--effects",
        "effects.mp3",
    )
    assert status == 0, said
    film = movie / last_json(cli("movie", "render")[0])["render"]
    assert beeps(film) == pytest.approx([1.0, 4.5], abs=0.01)
    assert level(film, 0.2, 400) < level(film, 0.2, 700) - 10, (
        "the effects play and the chunk's own tone does not"
    )
    cli("movie", "trim", "1", "--head", "0.5")
    cli("movie", "split", "3", "0.6")
    cli("movie", "move", "1", "3")
    cli("movie", "replace", "2", "redo.mp4", "--in", "0.3", "--keep-dialogue")
    out, said, status = cli("movie", "render")
    assert status == 0, said
    film = movie / last_json(out)["render"]
    work = stored(movie)
    line = edit.timeline(work)
    heard = []
    for start, clip in zip(line.starts, work["clips"]):
        stem = clip["stems"]["dialogue"]
        for beep in (1.0, 4.5):
            into = beep - stem["offset"] - clip["in"]
            if 0 <= into < clip["out"] - clip["in"]:
                heard.append(start / 24 + into)
    assert len(heard) == 2
    assert beeps(film) == pytest.approx(sorted(heard), abs=0.01)
    got = probe(film)
    assert got["frames"] == line.total
    assert got["sound"] == pytest.approx(got["picture"], abs=0.01)


@renders
def test_music_is_pushed_down_under_a_dialogue_stem_and_a_muted_lane_is_not_heard(
    movie: Path,
):
    subprocess.run(
        ["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i"]
        + [
            "aevalsrc='if(between(t,3,5),0.5*sin(2*PI*3000*t),0)':s=48000:d=6",
            "talk.wav",
        ],
        check=True,
    )
    tone(movie / "bed.wav", 220, 6)
    cli("movie", "add", "chunk.mp4", "--shots")
    cli(
        "movie",
        "stems",
        "--chunk",
        "c01",
        "--dialogue",
        "talk.wav",
        "--effects",
        "effects.mp3",
    )
    cli("movie", "sound", "bed.wav", "--as", "music", "--volume", "1")
    film = movie / last_json(cli("movie", "render")[0])["render"]
    assert level(film, 3.5, 300) < level(film, 1, 300) - 3
    scored = level(film, 1, 300)
    cli("movie", "lane", "music", "--mute")
    again = last_json(cli("movie", "render")[0])
    assert again["made"] == 0, "a lane is leveled at the last mix, after the pieces"
    assert level(movie / again["render"], 1, 300) < scored - 15


@renders
def test_a_swap_renders_again_only_the_swapped_shot_and_the_dissolve_into_it(
    movie: Path,
):
    cli("movie", "add", "chunk.mp4", "--shots")
    cli("movie", "set", "3", "--dissolve", "0.25")
    assert last_json(cli("movie", "render")[0])["made"] == 5
    pieces = set((movie / "edits/movie/pieces").glob("full-*.mkv"))
    out, said, status = cli("movie", "replace", "2", "redo.mp4", "--in", "0.5")
    assert status == 0, said
    again = last_json(cli("movie", "render")[0])
    assert (again["made"], again["reused"]) == (2, 3)
    assert len(pieces & set((movie / "edits/movie/pieces").glob("full-*.mkv"))) == 3
    film = movie / again["render"]
    colors = [hue(color) for color in mean_rgb(film, "eq(n,47)+eq(n,48)+eq(n,77)")]
    assert colors == ["red", "magenta", "magenta"]
    assert timeline_file(movie)["current"] is True
    cli("movie", "take", "2", "0")
    assert timeline_file(movie)["current"] is False
    cli("movie", "undo")
    assert timeline_file(movie)["current"] is True, (
        "undo brings back the edit the render was made of"
    )


@renders
def test_a_shot_is_cut_out_exact_to_the_frame_with_its_pad_and_its_neighbors_frames(
    movie: Path,
):
    cli("movie", "add", "chunk.mp4", "--shots")
    cli("movie", "stems", "--chunk", "c01", "--dialogue", "speech.wav")
    out, said, status = cli("movie", "shot", "1", "--pad", "0.5")
    assert status == 0, said
    found = last_json(out)
    assert found["pad"] == [0.0, 0.5], "the first shot has no source before it"
    assert found["previous"] is None
    out, said, status = cli("movie", "shot", "2", "--pad", "0.5")
    found = last_json(out)
    assert (found["pad"], found["frames"], found["fps"], found["size"]) == (
        [0.5, 0.5],
        60,
        "24",
        [180, 320],
    )
    assert found["seconds"] == 1.5
    colors = [hue(color) for color in mean_rgb(movie / found["clip"])]
    assert colors == ["red"] * 12 + ["green"] * 36 + ["blue"] * 12
    shown = {
        side: hue(mean_rgb(movie / found[side])[0])
        for side in ("first", "last", "previous", "next")
    }
    assert shown == {
        "first": "green",
        "last": "green",
        "previous": "red",
        "next": "blue",
    }
    assert probe_audio(movie / found["dialogue"]) == pytest.approx(2.5, abs=0.001)


def probe_audio(path: Path) -> float:
    """A sound file's length in seconds."""
    return float(edit.ffprobe(path)["format"]["duration"])


@renders
def test_the_shot_at_a_time_is_said_as_json_and_a_time_past_the_end_in_one_line(
    movie: Path,
):
    cli("movie", "add", "chunk.mp4", "--shots")
    out, said, status = cli("movie", "at", "0:03.5")
    assert status == 0, said
    found = json.loads(out)
    assert (
        found["shot"]["label"],
        found["shot"]["start"],
        found["shot"]["handles"],
    ) == ("s03", 84, [3.5, 1.0])
    out, said, status = cli("movie", "at", "0:07")
    assert (status, out) == (1, "") and said.strip().count("\n") == 0
    shown = json.loads(cli("movie", "show", "--json")[0])
    assert shown == timeline_file(movie) and shown["aspect"] == "9:16"


@renders
def test_an_edit_written_before_stems_and_takes_reads_and_renders_as_one_with_none(
    movie: Path,
):
    folder = movie / "edits/old"
    folder.mkdir(parents=True)
    clip = {
        key: value
        for key, value in edit.CLIP.items()
        if key not in ("shot", "chunk", "stems", "takes", "take")
    }
    old = {"size": [180, 320], "fps": "24", "next": 1, "fade": [0, 0], "sounds": []}
    old["clips"] = [{"id": "c1", "source": "chunk.mp4", "in": 0.0, "out": 2.0, **clip}]
    (folder / "edit.json").write_text(json.dumps(old))
    assert cli("old", "show")[2] == 0
    out, said, status = cli("old", "render")
    assert status == 0, said
    assert level(movie / last_json(out)["render"], 0.5, 400) > -40, (
        "its own sound plays"
    )
    assert timeline_file(movie, "old")["shots"][0]["takes"] == [
        {"k": 0, "note": "", "when": "", "source": "chunk.mp4"}
    ]
