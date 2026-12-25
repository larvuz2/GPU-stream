"""`board`: how a call is made to Kling's reference endpoint, and where the film it sends back is cut."""

from __future__ import annotations

import subprocess
from pathlib import Path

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
    if "SOUND\n" in written:
        assert "SOUND\n[0-1s] Silence.\n" in sent["prompt"]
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
