# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""What the rendering tools share (`render_kit.py`): pictures laid out on a sheet and frames made a video."""

from __future__ import annotations

import shutil
import subprocess
import wave
from pathlib import Path

import pytest
import render_kit

PIL = pytest.importorskip("PIL")
from PIL import Image  # noqa: E402


def picture(path: Path, color: tuple[int, int, int], size: tuple[int, int] = (64, 64)) -> Path:
    Image.new("RGB", size, color).save(path)
    return path


def test_a_contact_sheet_lays_out_every_picture_that_exists_and_none_for_nothing(tmp_path: Path) -> None:
    entries = [{"name": f"SKM_{n}", "picture": str(picture(tmp_path / f"{n}.png", (40 * n, 0, 0)))} for n in range(1, 8)]
    entries.append({"name": "Gone", "picture": str(tmp_path / "gone.png")})
    sheet = render_kit.contact_sheet(entries, tmp_path / "sheet.png", cell=100, columns=4)
    with Image.open(sheet) as made:
        assert made.size == (400, 2 * (100 + 28)), "seven pictures in two rows of four, the missing one left out"
    assert render_kit.contact_sheet([{"name": "Gone", "picture": str(tmp_path / "gone.png")}], tmp_path / "none.png") is None


def test_a_contact_sheet_of_pictures_that_are_not_square_keeps_their_shape(tmp_path: Path) -> None:
    entries = [{"name": name, "picture": str(picture(tmp_path / f"{name}.png", (90, 90, 90), (320, 180)))} for name in ("Wide", "Close", "Top")]
    with Image.open(render_kit.contact_sheet(entries, tmp_path / "sheet.png", cell=(320, 180), columns=2)) as made:
        assert made.size == (640, 2 * (180 + 28))


def test_looks_are_laid_out_two_to_a_row_at_half_size(tmp_path: Path) -> None:
    looks = [(mood, picture(tmp_path / f"{mood}.png", (10 * n, 10 * n, 10 * n), (960, 540))) for n, mood in enumerate(("warm", "cool", "night", "noir"))]
    with Image.open(render_kit.side_by_side(looks, tmp_path / "looks.jpg")) as sheet:
        assert sheet.size == (960, 540)


@pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="needs ffmpeg")
def test_frames_become_a_video_of_their_number_with_a_sound_cut_to_them_and_a_folder_with_none_ends_the_tool(tmp_path: Path) -> None:
    frames = tmp_path / "frames"
    frames.mkdir()
    for n in range(1, 7):
        picture(frames / f"frame_{n:04d}.png", (40 * n, 0, 0), (65, 37))
    video = tmp_path / "clip.mp4"
    render_kit.encode(frames, 12, video, "glimpse")
    counted = subprocess.run(
        ["ffprobe", "-v", "error", "-count_frames", "-select_streams", "v:0", "-show_entries", "stream=nb_read_frames,width,height", "-of", "csv=p=0", str(video)],
        check=True, capture_output=True, text=True,
    ).stdout.strip()
    assert counted == "64,36,6", "six frames, and a size no browser refuses: an odd side is made even"
    tone = tmp_path / "tone.wav"
    with wave.open(str(tone), "wb") as out:
        out.setnchannels(1), out.setsampwidth(2), out.setframerate(8000)
        out.writeframes(bytes(2 * 8000 * 3))
    render_kit.encode(frames, 12, video, "glimpse", str(tone))
    heard = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "stream=codec_type:format=duration", "-of", "csv=p=0", str(video)], check=True, capture_output=True, text=True
    ).stdout.split()
    assert heard[:2] == ["video", "audio"] and float(heard[2]) < 1.0, "three seconds of sound under half a second of picture are cut to the picture"
    (tmp_path / "empty").mkdir()
    with pytest.raises(SystemExit) as ended:
        render_kit.encode(tmp_path / "empty", 12, tmp_path / "none.mp4", "glimpse")
    assert ended.value.code == 5
