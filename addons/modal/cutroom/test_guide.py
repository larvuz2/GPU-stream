# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Exercise the packaged CLI, trusted C++ renderer, and FFmpeg on a temporary project."""

from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import sys
from copy import deepcopy
from pathlib import Path
from typing import Any

import pytest
from PIL import Image

CUTROOM = Path(__file__).resolve().parent
Plan = dict[str, Any]


@pytest.fixture(scope="module")
def guide_cli(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """Stage the same files as the Cut Room image and build the engine once."""
    root = tmp_path_factory.mktemp("guide-image")
    for folder in ("scripts", "lib", "bin"):
        (root / folder).mkdir()
    script = root / "scripts" / "guide.py"
    shutil.copyfile(CUTROOM / "scripts" / "guide.py", script)
    shutil.copyfile(CUTROOM.parents[2] / "moody" / "control" / "guide_plan.py", root / "lib" / "guide_plan.py")
    sources = sorted((CUTROOM / "scripts" / "guide_engine").glob("*.cpp"))
    subprocess.run(
        ["c++", "-std=c++17", "-O3", "-pthread", *map(str, sources), "-o", str(root / "bin" / "guide-render")],
        check=True,
    )
    return script


@pytest.fixture
def plan() -> Plan:
    """A moving object across one cut followed by a differently framed shot."""
    first = {
        "id": "wide",
        "frames": 5,
        "action": "The skier approaches a gate.",
        "reveal": "An empty course.",
        "movement": "Hold",
        "camera": [{"frame": 0, "eye": [0, 1.8, 5], "target": [0, 1, 0], "lens": 32, "roll": 0}],
        "objects": [{
            "id": "skier", "shape": "person", "color": "#E7846B", "size": [0.55, 1.8, 0.35],
            "keys": [
                {"frame": 0, "position": [-1.3, 0, 0], "rotation": [0, 20, 0], "pose": "walk", "visible": True},
                {"frame": 4, "position": [1.5, 0, 0], "rotation": [0, 50, 0], "pose": "reach", "visible": True},
            ],
        }],
    }
    second = deepcopy(first)
    second["id"] = "wire"
    second["frames"] = 7
    second["camera"][0]["lens"] = 50
    return {
        "title": "The gate",
        "fps": 24,
        "aspect_ratio": "16:9",
        "shots": [first, second],
        "references": [{"role": "skier", "description": "Red raincoat", "tag": ""}],
        "style": "Blue hour",
        "continuity": "One skier",
        "audio": "Two footsteps",
        "exclusions": "No crowds",
    }


def call(
    script: Path, project: Path, *args: str, data: str | None = None, succeed: bool = True,
) -> Plan | str:
    """Call the CLI and parse its JSON result or return the error."""
    done = subprocess.run(
        [sys.executable, str(script), *args],
        cwd=project,
        input=data,
        text=True,
        capture_output=True,
        check=False,
        timeout=60,
    )
    if succeed:
        assert done.returncode == 0, done.stderr
        return json.loads(done.stdout)
    assert done.returncode != 0
    assert not done.stdout
    return done.stderr


def video_data(path: Path) -> Plan:
    """Probe real encoded streams and read the exact frame presentation times."""
    output = subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_streams", "-show_frames", "-of", "json", str(path)],
        text=True,
    )
    return json.loads(output)


def test_guides_keep_exact_cuts_and_reuse_unchanged_shots(
    guide_cli: Path, tmp_path: Path, plan: Plan,
) -> None:
    (tmp_path / "plan.json").write_text(json.dumps(plan), encoding="utf-8")
    saved = call(guide_cli, tmp_path, "save", "ski", "--plan-file", "plan.json", "--expect", "none")
    revision = saved["revision"]
    assert saved["plan"] == plan
    assert saved["video"] is None
    assert saved["sheet"] is None
    assert not (tmp_path / "guides" / "ski" / ".shots").exists()

    shot = call(guide_cli, tmp_path, "render", "ski", "--revision", revision, "--shot", "wide")
    assert shot["rendered_shots"] == ["wide"]
    assert shot["reused_shots"] == []
    assert shot["video"].endswith("/draft-wide.mp4")
    assert call(guide_cli, tmp_path, "review", "ski")["video"] is None

    full_cut = call(guide_cli, tmp_path, "render", "ski", "--revision", revision)
    assert full_cut["rendered_shots"] == ["wire"]
    assert full_cut["reused_shots"] == ["wide"]
    for artifact in ("video", "sheet"):
        assert full_cut["digests"][artifact] == hashlib.sha256((tmp_path / full_cut[artifact]).read_bytes()).hexdigest()
    assert [(row["start_frame"], row["end_frame"]) for row in full_cut["shots"]] == [(0, 5), (5, 12)]
    assert all(row["cached"] for row in full_cut["shots"])
    video = video_data(tmp_path / full_cut["video"])
    assert [stream["codec_type"] for stream in video["streams"]] == ["video"]
    assert video["streams"][0]["r_frame_rate"] == "24/1"
    assert (video["streams"][0]["width"], video["streams"][0]["height"]) == (864, 486)
    assert [frame["pts"] for frame in video["frames"]] == [1000 * index for index in range(12)]
    with Image.open(tmp_path / full_cut["sheet"]) as sheet:
        assert sheet.format == "JPEG"
        assert sheet.height >= 2 * 90

    plan["shots"][0]["action"] = "The skier enters the course."
    plan["shots"][1]["camera"][0]["lens"] = 65
    saved = call(
        guide_cli, tmp_path, "save", "ski", "--plan-file", "-", "--expect", revision, data=json.dumps(plan),
    )
    assert saved["revision"] != revision
    assert "stale" in call(guide_cli, tmp_path, "render", "ski", "--revision", revision, succeed=False)
    old_cut = call(guide_cli, tmp_path, "review", "ski", "--revision", revision)
    assert old_cut["video"] == full_cut["video"]
    assert old_cut["current_revision"] == saved["revision"]
    patched = call(guide_cli, tmp_path, "render", "ski", "--revision", saved["revision"])
    assert patched["rendered_shots"] == ["wire"]
    assert patched["reused_shots"] == ["wide"]


def test_full_size_and_inspection_pass_are_independent_of_draft(
    guide_cli: Path, tmp_path: Path, plan: Plan,
) -> None:
    plan["aspect_ratio"] = "9:16"
    shot = plan["shots"][1]
    shot["frames"] = 1
    shot["objects"][0]["keys"] = shot["objects"][0]["keys"][:1]
    plan["shots"] = [shot]
    saved = call(guide_cli, tmp_path, "save", "ski", "--plan-file", "-", data=json.dumps(plan))
    revision = saved["revision"]
    quality = call(guide_cli, tmp_path, "render", "ski", "--revision", revision, "--quality", "full")
    video = video_data(tmp_path / quality["video"])
    assert (video["streams"][0]["width"], video["streams"][0]["height"]) == (1080, 1920)
    assert len(video["frames"]) == 1
    with Image.open(tmp_path / quality["sheet"]) as sheet:
        assert sheet.size == (595, 470)
    assert call(guide_cli, tmp_path, "review", "ski")["video"] is None

    normal = call(guide_cli, tmp_path, "render", "ski", "--revision", revision, "--shot", "wire")
    inspection = call(guide_cli, tmp_path, "render", "ski", "--revision", revision, "--pass", "wire")
    assert normal["video"].endswith("/draft-wire.mp4")
    assert inspection["video"].endswith("/draft.wire.mp4")
    assert inspection["pass"] == "wire"
    assert inspection["rendered_shots"] == ["wire"]
    assert (tmp_path / inspection["video"]).read_bytes() != (tmp_path / normal["video"]).read_bytes()
    assert call(guide_cli, tmp_path, "review", "ski")["video"] is None


def test_contact_sheet_has_room_for_the_maximum_number_of_portrait_shots(
    guide_cli: Path, tmp_path: Path, plan: Plan,
) -> None:
    plan["aspect_ratio"] = "9:16"
    template = plan["shots"][0]
    template["frames"] = 1
    template["objects"][0]["keys"] = template["objects"][0]["keys"][:1]
    plan["shots"] = [{**template, "id": f"shot-{index:02}"} for index in range(48)]
    saved = call(guide_cli, tmp_path, "save", "ski", "--plan-file", "-", data=json.dumps(plan))
    preview = call(guide_cli, tmp_path, "render", "ski", "--revision", saved["revision"])
    assert len(preview["rendered_shots"]) == 1
    assert len(preview["reused_shots"]) == 47
    with Image.open(tmp_path / preview["sheet"]) as sheet:
        assert sheet.size == (3410, 3060)
        assert (tmp_path / preview["sheet"]).stat().st_size < 4 * 1024 * 1024


def test_save_validates_path_and_compares_revision(guide_cli: Path, tmp_path: Path, plan: Plan) -> None:
    project = tmp_path / "project"
    project.mkdir()
    external = tmp_path / "external.json"
    external.write_text(json.dumps(plan), encoding="utf-8")
    (project / "unsafe.json").symlink_to(external)
    for filename in ("../external.json", "unsafe.json", str(external)):
        call(guide_cli, project, "save", "ski", "--plan-file", filename, succeed=False)
    assert not (project / "guides").exists()
    error = call(guide_cli, project, "review", "ski", succeed=False)
    assert error.strip() == "cutroom guide: guide 'ski' has no saved revision"
    duplicate = json.dumps(plan).replace('"fps": 24', '"fps": 24, "fps": 24')
    assert "duplicate" in call(guide_cli, project, "save", "ski", "--plan-file", "-", data=duplicate, succeed=False)
    good = call(guide_cli, project, "save", "ski", "--plan-file", "-", data=json.dumps(plan))
    same = call(guide_cli, project, "save", "ski", "--plan-file", "-", data=json.dumps(plan, sort_keys=True))
    assert same["revision"] == good["revision"]
    plan["title"] = "A different title"
    for expect in ([], ["--expect", "none"], ["--expect", "1" * 64]):
        call(guide_cli, project, "save", "ski", "--plan-file", "-", *expect, data=json.dumps(plan), succeed=False)
    assert call(guide_cli, project, "review", "ski")["revision"] == good["revision"]
