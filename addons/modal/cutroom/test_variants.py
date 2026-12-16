# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Exercise shared-body exports, selective revisions, and invalid briefs through the CLI."""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
from fractions import Fraction
from pathlib import Path
from typing import Any

import pytest

from variants import media_info, picture_packets, stream_duration

SCRIPT = Path(__file__).resolve().parent / "scripts" / "variants.py"
pytestmark = pytest.mark.skipif(
    not shutil.which("ffmpeg") or not shutil.which("ffprobe"),
    reason="ffmpeg and ffprobe are not on the path",
)


def command(project: Path, verb: str, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, SCRIPT, verb, "run", *args],
        cwd=project,
        capture_output=True,
        text=True,
        check=False,
    )


def report(project: Path, verb: str, *args: str) -> dict:
    done = command(project, verb, *args)
    assert done.returncode == 0, done.stderr
    return json.loads(done.stdout)


def manifest(project: Path, plan: dict) -> None:
    (project / "run" / "variants.json").write_text(json.dumps(plan), encoding="utf-8")


def source(path: Path, picture: str, fps: int | str, tone: int | None) -> None:
    """Make a small two-second take with independently recognizable picture and sound."""
    inputs = ["-f", "lavfi", "-i", f"{picture}:size=64x96:rate={fps}:duration=2"]
    if tone:
        inputs.extend(
            [
                "-f",
                "lavfi",
                "-i",
                f"sine=frequency={tone}:sample_rate=48000:duration=2.1",
            ]
        )
    subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-nostdin",
            *inputs,
            "-c:v",
            "libx264",
            "-pix_fmt",
            "yuv420p",
            "-c:a",
            "aac",
            path,
        ],
        check=True,
        capture_output=True,
    )


@pytest.fixture
def project(
    tmp_path: Path, request: pytest.FixtureRequest
) -> tuple[Path, dict[str, Any]]:
    """Make a deliberately unordered family with a moving body and three distinct hooks."""
    fps = getattr(request, "param", 24)
    work = tmp_path / "run"
    work.mkdir()
    for name, picture, tone in (
        ("body", "testsrc2=alpha=255", 660),
        ("one", "color=red", 220),
        ("two", "color=green", 330),
        ("three", "color=blue", 440),
    ):
        source(work / f"{name}.mp4", picture, fps, tone)
    assets = {
        name: {"path": f"run/{name}.mp4", "version": "1"}
        for name in ("body", "one", "two", "three")
    }
    plan = {
        "schema_version": 1,
        "campaign": "spring",
        "format": {"width": 64, "height": 96, "fps": fps},
        "product": {
            "id": "bottle",
            "version": "1",
            "source": "https://example.com",
            "assets": [],
        },
        "presenter": {
            "id": "host",
            "version": "2",
            "source": "Approved reference",
            "assets": [],
        },
        "voice": {
            "id": "voice",
            "version": "1",
            "source": "Approved voice",
            "assets": [],
        },
        "claims": [
            {
                "id": "volume",
                "text": "500 mL",
                "version": "1",
                "source": "Product brief",
            }
        ],
        "assets": assets,
        "body": {"asset": "body", "start_frame": 4, "frames": 24},
        "hooks": [
            {"id": name, "asset": name, "frames": 12, "label": f"Opening {name}"}
            for name in ("three", "one", "two")
        ],
    }
    manifest(tmp_path, plan)
    return tmp_path, plan


@pytest.mark.parametrize("project", [24, "30000/1001"], indirect=True)
def test_only_the_revised_hook_is_rebuilt(project: tuple[Path, dict]) -> None:
    root, plan = project
    assert report(root, "check")["references"]["product"] == plan["product"]
    assert not (root / "run" / "out").exists()
    first = report(root, "build")
    rows = first["variants"]
    assert [row["id"] for row in rows] == ["three", "one", "two"]
    assert not first["body"]["reused"]
    assert all(row["frames"] == 36 and row["body_verified"] for row in rows)
    paths = [root / row["out"] for row in rows]
    receipts = [root / row["receipt"] for row in rows]
    originals = [path.read_text() for path in receipts]
    proof = json.loads(originals[1])
    assert (proof["campaign"], proof["id"], proof["sha256"]) == (
        "spring",
        "one",
        rows[1]["sha256"],
    )
    assert proof["references"]["claims"] == plan["claims"]
    assert proof["references"]["presenter"] == plan["presenter"]
    original_times = [path.stat().st_mtime_ns for path in paths]
    packets = [picture_packets(path) for path in paths]
    assert len({part[0] for part in packets}) == 3
    assert packets[0][12:] == packets[1][12:] == packets[2][12:]
    for path in paths:
        video, audio = media_info(path)
        assert video["nb_frames"] == "36"
        assert audio["channels"] == 2 and audio["sample_rate"] == "48000"

    plan["hooks"][1]["frames"] = 9
    plan["assets"]["one"]["version"] = "2"
    manifest(root, plan)
    second = report(root, "build", "--only", "one")
    replacement = second["variants"][0]
    assert second["body"]["reused"] and not replacement["hook_reused"]
    assert replacement["frames"] == 33 and not replacement["reused"]
    assert replacement["sha256"] != rows[1]["sha256"]
    revision = json.loads(receipts[1].read_text())
    assert revision["sha256"] == replacement["sha256"]
    assert revision["body"] == proof["body"]
    assert revision["assets"]["one"]["version"] == "2"
    assert revision["references"] == proof["references"]
    assert picture_packets(paths[1])[9:] == packets[1][12:]
    assert [paths[i].stat().st_mtime_ns for i in (0, 2)] == [
        original_times[i] for i in (0, 2)
    ]
    assert [receipts[i].read_text() for i in (0, 2)] == [originals[i] for i in (0, 2)]

    again = report(root, "build")
    assert all(row["reused"] and row["hook_reused"] for row in again["variants"])
    from_reversed_selection = report(root, "build", "--only", "two", "three")
    assert [row["id"] for row in from_reversed_selection["variants"]] == [
        "three",
        "two",
    ]
    paths[1].write_bytes(b"interrupted copy")
    recovered = report(root, "build", "--only", "one")
    assert (
        recovered["variants"][0]["hook_reused"]
        and not recovered["variants"][0]["reused"]
    )
    assert picture_packets(paths[1])[9:] == packets[1][12:]


def test_inspect_accepts_the_assembled_deliverable(project: tuple[Path, dict]) -> None:
    root, _ = project
    row = report(root, "build", "--only", "three")["variants"][0]
    done = subprocess.run(
        [
            sys.executable,
            SCRIPT.with_name("inspect_media.py"),
            row["out"],
            "--size",
            "64x96",
            "--aspect",
            "2:3",
            "--fps",
            "24",
            "--duration",
            str(row["seconds"]),
            "--audio",
            "required",
        ],
        cwd=root,
        capture_output=True,
        text=True,
        check=False,
    )
    assert done.returncode == 0, done.stderr or done.stdout
    findings = {
        item["check"]: item["status"] for item in json.loads(done.stdout)["checks"]
    }
    for name in ("size", "aspect", "fps", "duration", "audio_stream", "video_decode"):
        assert findings[name] == "pass"


@pytest.mark.parametrize("project", ["30000/1001"], indirect=True)
def test_picture_only_exports_preserve_frames_and_use_their_own_cache(
    project: tuple[Path, dict],
) -> None:
    root, plan = project
    with_audio = report(root, "build", "--only", "three")["variants"][0]
    filename = root / with_audio["out"]
    previous = picture_packets(filename)
    assert report(root, "check", "--no-audio")["format"]["audio"] is False

    silent = report(root, "build", "--only", "three", "--no-audio")
    variant = silent["variants"][0]
    assert silent["format"]["audio"] is False
    assert variant["sha256"] != with_audio["sha256"]
    assert variant["body_verified"] and not variant["reused"]
    assert picture_packets(filename) == previous
    video, audio = media_info(filename, audio_required=False)
    assert audio is None
    assert video["nb_frames"] == "36"
    assert stream_duration(video) == 36 / Fraction(plan["format"]["fps"])
    assert (
        json.loads((root / variant["receipt"]).read_text())["format"]["audio"] is False
    )

    plan["format"]["audio"] = False
    source(
        root / "run" / "picture-only.mp4", "color=yellow", plan["format"]["fps"], None
    )
    plan["assets"]["one"] = {"path": "run/picture-only.mp4", "version": "2"}
    manifest(root, plan)
    assert report(root, "check")["format"]["audio"] is False
    again = report(root, "build", "--only", "one", "three")
    assert again["body"]["reused"]
    assert again["variants"][0]["reused"]
    assert not again["variants"][1]["reused"]
    revised, audio = media_info(
        root / again["variants"][1]["out"], audio_required=False
    )
    assert audio is None
    assert stream_duration(revised) == 36 / Fraction(plan["format"]["fps"])


@pytest.mark.parametrize(
    ("failure", "message"),
    [
        ("geometry", "needs geometry"),
        ("fps", "needs a constant"),
        ("duration", "runs out of picture"),
        ("audio", "one mixed audio track"),
        ("escape", "must stay inside the project"),
        ("output", "generated path is a symlink"),
    ],
)
def test_invalid_media_or_paths_fail_before_export(
    project: tuple[Path, dict],
    failure: str,
    message: str,
) -> None:
    root, plan = project
    if failure == "geometry":
        plan["format"]["height"] = 98
    elif failure == "fps":
        plan["format"]["fps"] = 25
    elif failure == "duration":
        plan["body"]["frames"] = 2400
    elif failure == "audio":
        source(root / "run" / "silent.mp4", "color=red", 24, None)
        plan["assets"]["one"]["path"] = "run/silent.mp4"
    elif failure == "escape":
        (root / "run" / "outside.mp4").symlink_to("/etc/passwd")
        plan["assets"]["one"]["path"] = "run/outside.mp4"
    else:
        (root / "run" / "out").symlink_to(root / "outside", target_is_directory=True)
    manifest(root, plan)
    refused = command(root, "build")
    assert refused.returncode == 1
    assert message in refused.stderr
    assert not (root / "run" / "out" / "one.mp4").exists()
