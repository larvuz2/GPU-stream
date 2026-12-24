# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""`cutroom study` on videos made here, whose cuts, camera moves, and colors are known."""

from __future__ import annotations

import json
import subprocess
from collections.abc import Callable
from pathlib import Path

import cv2
import numpy as np
import pytest
import study

SIZE = (320, 180)
FPS = 24


def texture(seed: int, tint: tuple[float, float, float]) -> np.ndarray:
    """A large picture of soft blobs, tinted, with features to follow."""
    rng = np.random.default_rng(seed)
    base = cv2.resize(rng.integers(0, 256, (90, 160)).astype(np.float32), (1280, 720), interpolation=cv2.INTER_CUBIC)
    return np.clip(np.dstack([base * channel for channel in tint]), 0, 255).astype(np.uint8)


def window(picture: np.ndarray, x: float, y: float, width: float) -> np.ndarray:
    """A 16:9 window of the picture, its center at `x`, `y`, resampled to the clip's size."""
    scale = SIZE[0] / width
    matrix = np.array([[scale, 0, SIZE[0] / 2 - scale * x], [0, scale, SIZE[1] / 2 - scale * y]], np.float32)
    return cv2.warpAffine(picture, matrix, SIZE, flags=cv2.INTER_LINEAR)


def write(path: Path, frames: list[np.ndarray]) -> None:
    command = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{SIZE[0]}x{SIZE[1]}", "-r", str(FPS),
               "-i", "pipe:0", "-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p", str(path)]
    subprocess.run(command, input=b"".join(frame.tobytes() for frame in frames), check=True)


def clip(seed: int, tint: tuple[float, float, float], seconds: float, at: Callable[[float], tuple[float, float, float]]) -> list[np.ndarray]:
    picture = texture(seed, tint)
    return [window(picture, *at(index / FPS)) for index in range(round(seconds * FPS))]


@pytest.fixture(scope="module")
def project(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """A project holding one film of four shots: a pan right, a push-in, a still, and a tilt up."""
    root = tmp_path_factory.mktemp("project")
    frames = [
        *clip(1, (0.4, 0.6, 1.0), 3.0, lambda t: (400 + 70 * t, 360, 480)),
        *clip(2, (1.0, 0.6, 0.3), 2.0, lambda t: (640, 360, 640 * (1 - 0.12 * t))),
        *clip(3, (0.5, 1.0, 0.5), 1.5, lambda t: (640, 360, 640)),
        *clip(4, (0.8, 0.8, 0.8), 2.5, lambda t: (640, 500 - 60 * t, 480)),
    ]
    write(root / "film.mp4", frames)
    return root


def test_the_cuts_the_moves_and_the_colors_are_read_as_they_were_made(project: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.chdir(project)
    report = study.study(["film.mp4"], "out")
    shots = report["files"][0]["shots"]
    assert [shot["start"] for shot in shots] == pytest.approx([0.0, 3.0, 5.0, 6.5], abs=0.1)
    assert [shot["move"] for shot in shots] == ["pan right", "push in", "still", "tilt up"]
    # The push narrows its window from 640 to 487 pixels from its first frame to its last
    assert [shot["grows"] for shot in shots] == pytest.approx([1, 640 / 487, 1, 1], abs=0.05)
    # The first shot is tinted warm and the second cool
    assert shots[0]["warmth"] > 5 > -5 > shots[1]["warmth"]
    assert report["overall"]["shot_seconds"]["middle"] == pytest.approx(2.25, abs=0.15)
    assert report["overall"]["camera_share_of_time"]["pan right"] > 0.25
    written = (project / "out" / "style.md").read_text()
    assert "4 shots" in written and "never send a frame" in written
    assert cv2.imread(str(project / "out" / "sheet.jpg")) is not None
    assert json.loads((project / "out" / "style.json").read_text()) == report


def test_black_bars_are_cut_from_the_picture_before_it_is_read(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.chdir(tmp_path)
    boxed = []
    for frame in clip(5, (1.0, 1.0, 1.0), 1.0, lambda t: (640, 360, 640)):
        frame[:23] = 0
        frame[-23:] = 0
        boxed.append(frame)
    write(tmp_path / "boxed.mp4", boxed)
    report = study.study(["boxed.mp4"], "out")["files"][0]
    assert report["letterboxed"] and report["picture_aspect"] == pytest.approx(2.39, abs=0.1)


@pytest.mark.parametrize("sources, out", [
    (["../film.mp4"], "out"),
    (["/etc/hostname"], "out"),
    (["film.mp4"], "../out"),
    (["film.mp4"] * 6, "out"),
    (["notes.mp4"], "out"),
    (["list.mp4"], "out"),
])
def test_what_is_outside_the_project_or_is_no_video_is_refused(
    project: Path, monkeypatch: pytest.MonkeyPatch, sources: list[str], out: str,
) -> None:
    monkeypatch.chdir(project)
    (project / "notes.mp4").write_text("not a video")
    # A playlist would have FFmpeg open the files it names
    (project / "list.mp4").write_text("ffconcat version 1.0\nfile '/etc/hostname'\n")
    with pytest.raises(study.Refused):
        study.study(sources, out)


def test_a_link_out_of_the_project_is_not_followed(project: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.chdir(project)
    (project / "linked").mkdir(exist_ok=True)
    (project / "linked" / "style.md").symlink_to(tmp_path / "elsewhere.md")
    with pytest.raises(study.Refused):
        study.study(["film.mp4"], "linked")
    assert not (tmp_path / "elsewhere.md").exists()
