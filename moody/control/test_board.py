"""`board`: how a call is made to Kling's reference endpoint, and where the film it sends back is cut."""

from __future__ import annotations

import json
import re
import subprocess
import time
from pathlib import Path
from typing import Any

import pytest

import board
import takes
from looking import NoPicture

FPS = 24


def film(folder: Path, *parts: tuple[str, float]) -> bytes:
    """A small film with a tone, made of the parts joined in order, each an ffmpeg picture source and its seconds."""
    inputs: list[str] = []
    for source, seconds in parts:
        inputs += ["-f", "lavfi", "-t", str(seconds), "-i", source]
    total = sum(seconds for _, seconds in parts)
    joined = "".join(f"[{number}:v]" for number in range(len(parts))) + f"concat=n={len(parts)}:v=1:a=0[v]"
    out = folder / "film.mp4"
    subprocess.run(
        ["ffmpeg", "-nostdin", "-v", "error", *inputs, "-f", "lavfi", "-t", str(total), "-i", "sine=frequency=440",
         "-filter_complex", joined, "-map", "[v]", "-map", f"{len(parts)}:a", "-c:v", "libx264", "-pix_fmt", "yuv420p",
         "-c:a", "aac", str(out)],
        check=True,
    )
    return out.read_bytes()


def frames(folder: Path, data: bytes) -> int:
    path = folder / "counted.mp4"
    path.write_bytes(data)
    counted = subprocess.run(
        ["ffprobe", "-v", "error", "-count_frames", "-select_streams", "v:0", "-show_entries", "stream=nb_read_frames",
         "-of", "csv=p=0", str(path)],
        capture_output=True, text=True, check=True,
    )
    return int(counted.stdout.split()[0].rstrip(","))


STILL = f"color=c=gray:s=160x90:r={FPS}"
MOVING = f"testsrc2=s=160x90:r={FPS}"
# A picture that moves off the still gray slowly, with no jump
DRIFTING = f"color=c=gray:s=160x90:r={FPS},eq=brightness='min(t*0.08,0.3)':eval=frame"


@pytest.mark.real_trim
def test_a_board_that_ends_in_a_jump_is_cut_at_the_jump(tmp_path: Path):
    data = film(tmp_path, (STILL, 1.5), (MOVING, 2.0))
    cut, _ = board.trimmed(data, 1)
    assert frames(tmp_path, data) - frames(tmp_path, cut) == 36, "cut where the film begins, later than the asked second"


@pytest.mark.real_trim
def test_a_board_that_is_the_films_own_first_view_loses_the_asked_seconds(tmp_path: Path):
    data = film(tmp_path, (STILL, 1.0), (DRIFTING, 2.0))
    cut, _ = board.trimmed(data, 1)
    assert frames(tmp_path, data) - frames(tmp_path, cut) == FPS


@pytest.mark.real_trim
def test_a_film_that_moves_from_its_start_is_given_back_as_it_came(tmp_path: Path):
    data = film(tmp_path, (MOVING, 2.0), ("color=c=white:s=160x90:r=24", 1.0))
    assert board.trimmed(data, 1)[0] is data


@pytest.mark.real_trim
def test_what_ffmpeg_cannot_read_is_not_passed_off_as_cut():
    with pytest.raises((board.Uncut, NoPicture)):
        board.trimmed(b"not a film" * 100, 1)


@pytest.mark.real_trim
def test_a_board_of_two_pictures_that_runs_over_is_cut_at_its_jump_and_says_how_much_later(tmp_path: Path):
    data = film(tmp_path, (STILL, 3.0), (MOVING, 2.0))
    cut, over = board.trimmed(data, 2)
    assert frames(tmp_path, data) - frames(tmp_path, cut) == 3 * FPS and over == pytest.approx(2.0, abs=0.05)


@pytest.mark.real_trim
def test_one_picture_that_holds_until_a_late_hard_cut_loses_only_the_asked_second(tmp_path: Path):
    data = film(tmp_path, (STILL, 3.5), (MOVING, 1.0))
    cut, over = board.trimmed(data, 1)
    assert frames(tmp_path, data) - frames(tmp_path, cut) == FPS and over == 0


@pytest.mark.real_trim
def test_no_board_asked_for_leaves_the_bytes_alone():
    assert board.trimmed(b"anything", 0)[0] == b"anything"


def test_a_call_with_references_is_sent_longer_and_its_takes_times_move_past_the_board():
    written = takes.assemble(takes.read_take({
        "take_id": "door", "title": "The knock", "model": "standard", "duration_seconds": 10,
        "references": [{"tag": "@mara", "role": "character"}],
        "beats": [{"start": 0, "end": 4, "action": "@mara freezes."}, {"start": 4, "end": 10, "action": "She turns."}],
    }), {"@mara": "Mara"})
    sent = board.led({"prompt": written, "duration": "10", "image_urls": ["a"]})
    assert sent["duration"] == "11"
    assert sent["prompt"].startswith("[THE KNOCK - 11s - 3 SHOTS]")
    assert "SHOTS\n0. [0-1s] The board:" in sent["prompt"]
    assert "1. [1-5s]" in sent["prompt"] and "2. [5-11s]" in sent["prompt"]
    heard = board.prompted("[T - 4s - 1 SHOT]\n\nSHOTS\n1. [0-4s] A door.\n\nSOUND\n[0-4s] A knock.", 1)
    assert heard.startswith("[T - 5s - 2 SHOTS]") and "SOUND\n[0-1s] Silence.\n[1-5s] A knock." in heard


def test_a_freely_written_prompt_gets_the_board_first_and_its_times_moved_by_two_seconds_past_six_pictures():
    sent = board.led({"prompt": "[0-3s] A door. (3-5s) A knock.", "duration": 5, "image_urls": ["a"] * 7})
    assert sent["duration"] == 7
    assert sent["prompt"].startswith("[0-2s] The board:")
    assert "[2-5s] A door." in sent["prompt"] and "(5-7s) A knock." in sent["prompt"]


def test_a_prompt_with_no_times_only_gains_the_board_and_a_call_with_no_picture_is_left_alone():
    sent = board.led({"prompt": "A dog runs.", "image_urls": ["a"]})
    assert sent["prompt"].endswith("\n\nA dog runs.") and sent["duration"] == 11
    plain = {"prompt": "A dog runs.", "duration": 45}
    assert board.led(plain) == plain
    assert board.led({**plain, "image_urls": ["a"]})["duration"] == 45, "never past what the model makes"


def timed(seconds: int, lighting: str, music: str) -> str:
    """A prompt of the timed family with these two paragraphs, as `takes.TimedFamily` lays one out."""
    return (
        f"[T - {seconds}s - 1 SHOT]\n\nLIGHTING\n{lighting}\n\nCAMERA\nOne push at 2 s, held.\n\n"
        f"SHOTS\n1. [0-{seconds}s] @orla turns at 2 s; 0 to 0.8 s: the click.\n\nSOUND\n[0-{seconds}s] A click at 2 s.\n\n"
        f"MUSIC\n{music}\n\nCONSTRAINTS\nNothing changes after 3 s."
    )


def paragraph(prompt: str, heading: str) -> str:
    """One section of a prompt, without its heading."""
    return prompt.split(f"\n\n{heading}\n", 1)[1].split("\n\n", 1)[0]


def worked_takes() -> list[takes.Take]:
    """The takes written out in the guides that have a music or a lighting paragraph."""
    skills = Path(__file__).resolve().parent.parent / "skills"
    found: list[takes.Take] = []

    def walk(value: Any) -> None:
        if isinstance(value, dict) and "beats" in value:
            standing = value.get("standing") or {}
            if standing.get("music") or standing.get("lighting"):
                found.append(takes.read_take({**value, "model": "kling-draft"}))
        elif isinstance(value, (dict, list)):
            for item in value.values() if isinstance(value, dict) else value:
                walk(item)

    for name in ("cinematic/references/prompt.md", "cinematic/references/movie.md", "storytelling/references/packed-stories.md"):
        for block in re.findall(r"^```json\n(.*?)^```", (skills / name).read_text(encoding="utf-8"), re.DOTALL | re.MULTILINE):
            walk(json.loads(block))
    return found


def moved_numbers(before: str, after: str) -> list[tuple[float, float]]:
    """Each number of a text that changed, with what it became; the words around the numbers are held to be the same."""
    number = r"\d+(?:\.\d+)?"
    assert re.split(number, before) == re.split(number, after)
    return [(float(one), float(other)) for one, other in zip(re.findall(number, before), re.findall(number, after)) if one != other]


@pytest.mark.parametrize("seconds", [1, 2])
def test_the_moments_of_a_worked_takes_music_and_lighting_move_with_its_shots(seconds: int):
    worked = worked_takes()
    assert worked, "the guides write takes out"
    for take in worked:
        written = takes.assemble(take, {})
        sent = board.prompted(written, seconds)
        for heading in ("MUSIC", "LIGHTING"):
            if f"\n\n{heading}\n" not in written:
                continue
            before, after = paragraph(written, heading), paragraph(sent, heading)
            moved = moved_numbers(before, after)
            assert all(other == one + seconds for one, other in moved)
            # Every number of seconds in these paragraphs is a moment of the take, and every one moved
            assert len(moved) == len(re.findall(r"\d+(?:\.\d+)?", before)), (take.take_id, heading, before)


def test_the_music_still_stops_on_the_shot_it_stops_on():
    (take,) = [one for one in worked_takes() if "everything stops dead" in one.standing_text("music")][:1]
    for seconds in (1, 2):
        music = paragraph(board.prompted(takes.assemble(take, {}), seconds), "MUSIC")
        stop = float(re.search(r"At (\d+(?:\.\d+)?) s: everything stops dead", music)[1])
        assert stop - seconds in [beat.start for beat in take.beats]


def test_a_shots_own_seconds_and_lengths_stay_where_they_are():
    lengths = (
        "A note held for 2 s, swelling over 3 seconds, a 2-second pause, in 2 s, every 4 s, every 2 to 3 seconds, "
        "a 2 s-long hold, 90 bpm, 2 s later the drum, up to 3 seconds of rain, at 90 bpm, at 2 a.m. and after 50 s."
    )
    moments = "0 to 3 s: hush. From 3 s the lamp sways; between 4 and 6 s it swings, 7-8.5 s, dark, from 3s-7s it sways, and it leaves at 9."
    written = timed(10, moments, lengths)
    sent = board.prompted(written, 2)
    assert paragraph(sent, "MUSIC") == lengths
    assert paragraph(sent, "LIGHTING") == (
        "2 to 5 s: hush. From 5 s the lamp sways; between 6 and 8 s it swings, 9-10.5 s, dark, from 5s-9s it sways, and it leaves at 11."
    )
    for heading in ("CAMERA", "CONSTRAINTS"):
        assert paragraph(sent, heading) == paragraph(written, heading), "no other paragraph is moved"
    assert "@orla turns at 2 s; 0 to 0.8 s: the click." in sent and "] A click at 2 s." in sent


def test_a_paragraph_of_empty_lines_is_given_back_as_it_was():
    empty = "Hush." + "\n" * 20_000 + "Hush."
    started = time.perf_counter()
    sent = board.prompted(timed(10, "Dim.", empty), 2)
    assert time.perf_counter() - started < 1, "read in linear time"
    assert paragraph(sent, "MUSIC").strip() == empty.split("\n\n", 1)[0]


@pytest.mark.parametrize("seconds", [1, 2])
def test_a_range_that_opens_a_clause_names_a_moment_whatever_follows_it(seconds: int):
    def score(move: int) -> str:
        at = lambda value: f"{value + move:g}"
        return (
            f"Thin and close, behind the voices. {at(0)} to {at(4)} s nothing, only the tide. {at(4)} to {at(9)} s a low accordion "
            f"drone. {at(9)} to {at(15)} s a plucked fiddle keeps time with the oars; it halts with them at {at(14.5)} s. "
            f"{at(15)} to {at(22)} s a toy piano asks a question, {at(22)} to {at(26)} s one held viola note: {at(26)}-{at(30)} s wind "
            f"alone.\n{at(30)} to {at(33)} s nothing."
        )

    assert paragraph(board.prompted(timed(40, "Dim.", score(0)), seconds), "MUSIC") == score(seconds)


def test_a_range_that_says_how_long_stays_where_it_is():
    lengths = (
        "2 to 3 s of silence, soft hits, 1 to 2 s apart. 1 to 2 s later the bass answers; 2 to 3 s long, 1 to 2 s each, "
        "3 to 4 s per phrase. A slow swell, 2 to 3 s. Then a hush (2 to 3 s fade)."
    )
    assert paragraph(board.prompted(timed(10, "Dim.", lengths), 2), "MUSIC") == lengths
