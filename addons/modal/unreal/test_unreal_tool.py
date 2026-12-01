# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""The parts of `selkies-modal-unreal-tool` (`unreal_tool.py`) that need no editor: sheets, conversions, and health.

The tools themselves run inside Unreal (`moody_unreal.py`) and were run in the editor on a T4 with the Third
Person template (the launcher's README, Moody's Unreal tools).
"""

from __future__ import annotations

import importlib.util
import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

PIL = pytest.importorskip("PIL")
from PIL import Image  # noqa: E402

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
spec = importlib.util.spec_from_file_location("unreal_tool", HERE / "unreal_tool.py")
unreal_tool = importlib.util.module_from_spec(spec)
spec.loader.exec_module(unreal_tool)


def picture(path: Path, color: tuple[int, int, int], size: tuple[int, int] = (64, 64)) -> Path:
    Image.new("RGB", size, color).save(path)
    return path


def test_a_contact_sheet_lays_out_every_picture_that_exists_and_none_for_nothing(tmp_path: Path) -> None:
    entries = [{"name": f"SKM_{n}", "picture": str(picture(tmp_path / f"{n}.png", (40 * n, 0, 0)))} for n in range(1, 8)]
    entries.append({"name": "Gone", "picture": str(tmp_path / "gone.png")})
    sheet = unreal_tool.contact_sheet(entries, tmp_path / "sheet.png", cell=100, columns=4)
    with Image.open(sheet) as made:
        assert made.size == (400, 2 * (100 + 28)), "seven pictures in two rows of four, the missing one left out"
    assert unreal_tool.contact_sheet([{"name": "Gone", "picture": str(tmp_path / "gone.png")}], tmp_path / "none.png") is None


def test_looks_are_laid_out_two_to_a_row_at_half_size(tmp_path: Path) -> None:
    looks = [(mood, picture(tmp_path / f"{mood}.png", (10 * n, 10 * n, 10 * n), (960, 540))) for n, mood in enumerate(("warm", "cool", "night", "noir"))]
    with Image.open(unreal_tool.side_by_side(looks, tmp_path / "looks.jpg")) as sheet:
        assert sheet.size == (960, 540)


@pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="needs ffmpeg")
def test_files_unreal_cannot_read_are_made_png_or_wav_and_the_rest_pass_as_they_are(tmp_path: Path) -> None:
    webp = tmp_path / "coach.webp"
    Image.new("RGB", (8, 8), (200, 100, 50)).save(webp)
    mp3 = tmp_path / "whistle.mp3"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "sine=frequency=880:duration=0.2", str(mp3)], check=True)
    png = picture(tmp_path / "tile.png", (1, 2, 3))
    broken = tmp_path / "broken.webp"
    broken.write_bytes(b"not a picture")
    ready, refused = unreal_tool.converted([str(webp), str(mp3), str(png), str(broken), str(tmp_path / "missing.wav")])
    assert ready == [str(tmp_path / "coach.png"), str(tmp_path / "whistle.wav"), str(png)]
    assert all(Path(path).is_file() for path in ready)
    assert [entry["file"] for entry in refused] == [str(broken), str(tmp_path / "missing.wav")]


def test_the_health_report_adds_the_heaviest_assets_log_errors_and_missing_plugins(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    project = tmp_path / "Game"
    (project / "Content" / "Maps").mkdir(parents=True)
    (project / "Content" / "Maps" / "Big.umap").write_bytes(b"x" * 3_000_000)
    (project / "Content" / "Small.uasset").write_bytes(b"x" * 1000)
    (project / "Plugins" / "Mine").mkdir(parents=True)
    (project / "Plugins" / "Mine" / "Mine.uplugin").write_text("{}")
    (project / "Game.uproject").write_text(json.dumps({"Plugins": [{"Name": "Mine", "Enabled": True}, {"Name": "Gone", "Enabled": True},
                                                                   {"Name": "Off", "Enabled": False}]}))
    (project / "Saved" / "Logs").mkdir(parents=True)
    (project / "Saved" / "Logs" / "Game.log").write_text(
        "[2026.12.01-02.00.00:000][  0]LogShaderCompilers: Error: Failed to compile Material /Game/M_Water\n"
        "[2026.12.01-02.00.00:000][  0]LogInit: Display: fine\n"
        "[2026.12.01-02.00.01:000][  0]LogShaderCompilers: Error: Failed to compile Material /Game/M_Water\n"
    )
    monkeypatch.setattr(unreal_tool, "project_folder", lambda: tmp_path / "moody")
    found, report = unreal_tool.health_report({
        "project_dir": str(project), "level": "/Game/Maps/Big.Big", "packages": 2, "counts": {"StaticMesh": 1},
        "broken_references": [{"package": "/Game/A", "missing": "/Game/B"}], "actors_missing_meshes": [],
    })
    assert [h["file"] for h in found["heaviest"]] == ["Maps/Big.umap", "Small.uasset"]
    assert found["log_errors"] == ["LogShaderCompilers: Error: Failed to compile Material /Game/M_Water"], "each error once"
    assert unreal_tool.missing_plugins(project, engine=tmp_path / "engine") == ["Gone"] == found["missing_plugins"]
    text = report.read_text()
    assert "`/Game/A` needs `/Game/B`" in text and "M_Water" in text and "None found." in text


def test_a_playtest_names_what_the_editor_logged_while_it_played_and_nothing_from_before(tmp_path: Path) -> None:
    log = tmp_path / "Game.log"
    log.write_text("[2026.12.01-10.00.00:000][  0]LogScript: Error: an error before the playtest\n")
    offset = log.stat().st_size
    with log.open("a") as written:
        written.write("[2026.12.01-10.00.05:000][ 12]LogScript: Warning: Accessed None trying to read property Door\n")
        written.write("[2026.12.01-10.00.06:000][ 13]LogBlueprint: Error: Node Open Gate has no target\n")
        written.write("[2026.12.01-10.00.07:000][ 14]LogTemp: Warning: Footstep sound missing\n")
        written.write("[2026.12.01-10.00.08:000][ 15]LogTemp: Warning: Footstep sound missing\n")
    kept = tmp_path / "playtest.log"
    found = unreal_tool.play_log(log, offset, kept)
    assert found["errors"] == ["LogScript: Warning: Accessed None trying to read property Door", "LogBlueprint: Error: Node Open Gate has no target"]
    assert found["warnings"] == ["LogTemp: Warning: Footstep sound missing"], "a repeated warning is named once"
    assert "before the playtest" not in kept.read_text() and "Open Gate" in kept.read_text()


def test_a_playtest_passes_only_when_it_ended_cleanly_ran_smoothly_logged_no_error_and_the_player_moved() -> None:
    smooth = {"success": True, "average_fps": 58.0, "low_fps": 41.0, "travelled_m": 23.4}
    quiet = {"errors": [], "warnings": ["LogTemp: Warning: a warning alone does not fail it"]}
    assert unreal_tool.playtest_verdict(smooth, quiet, []) == {"verdict": "passed", "reasons": []}
    rough = {"success": True, "average_fps": 22.0, "low_fps": 9.0, "travelled_m": 0.2}
    judged = unreal_tool.playtest_verdict(rough, {"errors": ["LogScript: Error: x"], "warnings": []}, ["/Game/BP_Door"])
    assert judged["verdict"] == "problems"
    assert len(judged["reasons"]) == 5, judged["reasons"]


def test_a_tool_waits_for_an_editor_that_is_opening_and_ends_saying_why_where_none_is(monkeypatch: pytest.MonkeyPatch) -> None:
    import readiness
    import unreal_tool

    answering = iter([False])
    monkeypatch.setattr(unreal_tool, "answers", lambda seconds: next(answering, False))
    waited: list[tuple[float, str]] = []

    def opened(seconds: float, need: str) -> dict:
        waited.append((seconds, need))
        return {"remote_control": True, "detail": "open"}

    monkeypatch.setattr(readiness, "wait", opened)
    unreal_tool.editor_ready()
    assert waited == [(unreal_tool.EDITOR_WAIT_SECONDS, "remote_control")], "an editor still opening is waited for"
    monkeypatch.setattr(readiness, "wait", lambda seconds, need: {"remote_control": False, "detail": "No project is open."})
    with pytest.raises(SystemExit) as ended:
        unreal_tool.editor_ready()
    assert ended.value.code == 1
