# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""The parts of `selkies-modal-unreal-tool` (`unreal_tool.py`) that need no editor: conversions, health, and playtests.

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
import render_kit  # noqa: E402


def picture(path: Path, color: tuple[int, int, int], size: tuple[int, int] = (64, 64)) -> Path:
    Image.new("RGB", size, color).save(path)
    return path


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
    monkeypatch.setattr(render_kit, "project_folder", lambda: tmp_path / "moody")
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


def test_a_command_that_needs_the_editors_picture_says_so_on_the_daemon_with_status_6(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    monkeypatch.setattr(unreal_tool.readiness, "open_mode", lambda: "headless")
    monkeypatch.setattr(unreal_tool, "editor_ready", lambda: pytest.fail("a refusal waits for nothing"))
    for command in (["turntable", "/Game/Hero"], ["playtest"], ["catalog"], ["still", "/Game/SEQ"]):
        monkeypatch.setattr(sys, "argv", ["selkies-modal-unreal-tool", *command])
        assert unreal_tool.main() == 6
        said = json.loads(capsys.readouterr().out.strip())
        assert said == {"ok": False, "needs": "editor", "error": unreal_tool.NEEDS_EDITOR}
        assert "headless" not in said["error"]


@pytest.fixture
def daemon(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> dict:
    """The daemon open on a project, its tools and its job stood in for; what it was asked is in `asked`."""
    state: dict = {"asked": [], "running": True, "save_fails": False, "kept": []}

    def call(name: str, arguments: dict | None = None) -> tuple[dict, dict]:
        state["asked"].append(name)
        if name == "headless_save_all":
            if state["save_fails"]:
                raise unreal_tool.EditorError("Unreal Engine did not run headless_save_all: disk full")
            return {"saved": ["/Game/Maps/Arena"], "map": "/Game/Maps/Arena"}, {"projectFile": "/w/Arena/Arena.uproject"}
        if name == "headless_shutdown":
            state["running"] = False
        return {}, {}

    def kept(arguments: list[str], **_: object) -> subprocess.CompletedProcess:
        state["kept"].append(arguments)
        return subprocess.CompletedProcess(arguments, 0)

    monkeypatch.setattr(unreal_tool.readiness, "open_mode", lambda: "headless")
    monkeypatch.setattr(unreal_tool, "daemon_call", call)
    monkeypatch.setattr(unreal_tool, "job_running", lambda: state["running"])
    monkeypatch.setattr(unreal_tool.subprocess, "run", kept)
    state["folder"] = tmp_path
    return state


def test_a_hand_over_saves_records_quits_and_leaves_the_nonce_for_the_control_plane(daemon: dict) -> None:
    said, status = unreal_tool.handed_over("0123456789abcdef0123456789abcdef", lambda: daemon["folder"])
    assert status == 0 and said["ok"] and (said["project"], said["level"]) == ("/w/Arena/Arena.uproject", "/Game/Maps/Arena")
    assert daemon["asked"] == ["headless_save_all", "headless_shutdown"], "saved before it quit"
    assert ["selkies-modal-keep", "--opened", "/w/Arena/Arena.uproject", "/Game/Maps/Arena"] in daemon["kept"]
    record = json.loads((daemon["folder"] / ".moody" / "handover.json").read_text())
    assert record["nonce"] == said["nonce"] and record["mode"] == "headless" and record["level"] == "/Game/Maps/Arena"


def test_a_hand_over_whose_save_fails_leaves_the_engine_running_and_writes_no_nonce(daemon: dict) -> None:
    daemon["save_fails"] = True
    said, status = unreal_tool.handed_over("0123456789abcdef0123456789abcdef", lambda: daemon["folder"])
    assert status == 1 and not said["ok"] and "disk full" in said["error"]
    assert "headless_shutdown" not in daemon["asked"] and daemon["running"]
    assert not (daemon["folder"] / ".moody" / "handover.json").exists()


def test_a_hand_over_nonce_that_is_not_32_hexadecimal_digits_is_refused_before_anything_runs(daemon: dict) -> None:
    for nonce in ("", "xyz", "0123456789ABCDEF0123456789ABCDEF", "0123456789abcdef0123456789abcdef0"):
        said, status = unreal_tool.handed_over(nonce, lambda: daemon["folder"])
        assert status == 2 and not said["ok"]
    assert daemon["asked"] == []


def test_keep_on_the_daemon_saves_through_its_tool_and_quits_it_with_its_job_ended(daemon: dict) -> None:
    kept = unreal_tool.kept(quit_after=True)
    assert kept["project"] == "/w/Arena/Arena.uproject" and kept["level"] == "/Game/Maps/Arena" and kept["ended"]
    assert daemon["asked"] == ["headless_save_all", "headless_shutdown"]


def test_keep_in_the_editor_asks_again_while_a_slow_task_holds_its_tools_and_not_past_the_bound(monkeypatch: pytest.MonkeyPatch) -> None:
    held = unreal_tool.EditorError("The Unreal Editor did not run keep: Not run: the Unreal Editor is running a slow task, which blocks editor tools.")
    answers: list = [held, held, {"project": "/w/G/G.uproject", "level": "/Game/Maps/G"}]
    monkeypatch.setattr(unreal_tool.readiness, "open_mode", lambda: "editor")
    monkeypatch.setattr(unreal_tool.time, "sleep", lambda _: None)

    def ask(which: str, **_: object) -> dict:
        answer = answers.pop(0)
        if isinstance(answer, Exception):
            raise answer
        return answer

    monkeypatch.setattr(unreal_tool, "ask", ask)
    assert unreal_tool.saved_now()["level"] == "/Game/Maps/G" and not answers
    monkeypatch.setattr(unreal_tool, "SLOW_TASK_SECONDS", 0.0)
    answers[:] = [held, {"project": "/w/G/G.uproject"}]
    with pytest.raises(unreal_tool.EditorError, match="slow task"):
        unreal_tool.saved_now()
    answers[:] = [unreal_tool.EditorError("The Unreal Editor did not run keep: disk full")]
    monkeypatch.setattr(unreal_tool, "SLOW_TASK_SECONDS", 30.0)
    with pytest.raises(unreal_tool.EditorError, match="disk full"):
        unreal_tool.saved_now()


def test_a_new_project_on_the_daemon_passes_over_play_and_says_it_has_no_picture(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    template = unreal_tool.templates.find("third-person")
    monkeypatch.setattr(unreal_tool.templates, "stored", lambda *_: None)
    monkeypatch.setattr(unreal_tool.templates, "assemble", lambda found, folder, engine: (folder.mkdir(), folder / f"{folder.name}.uproject")[1])
    machine = unreal_tool.Machine(
        folder=lambda: tmp_path, open=lambda project: None, ready=lambda: None,
        ask=lambda *_, **__: pytest.fail("nothing is played where there is no viewport"), mode=lambda: "headless",
    )
    made = unreal_tool.new_project(template.id, "Arena", True, machine)
    assert made["ok"] and (made["playing"], made["mode"], made["picture"]) == (False, "headless", "none")
