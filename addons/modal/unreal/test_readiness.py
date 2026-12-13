# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""How far the Unreal Editor is (`readiness.py`), and the wait every command that needs it takes.

Each check of the machine is stood in for: the editor job's status, which
processes run, whether MCP and Remote Control answer, the project's record of
what its last session had open, and the clone at start. One test runs the MCP
client itself with stand-ins on `PATH` and no editor, as a machine with none
open is.
"""

from __future__ import annotations

import json
import os
import stat
import subprocess
import sys
import time
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))

import readiness  # noqa: E402

MCP = Path(__file__).resolve().parent / "mcp.py"


@pytest.fixture
def machine(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> dict:
    """A machine whose every check is a field of `said`, changed by a test as the editor moves on."""
    said: dict = {"job": {"state": "", "started": ""}, "processes": set(), "mcp": False, "remote_control": False,
                  "record": {}, "clone": "", "reopen": ""}
    project = tmp_path / "unreal-project"
    monkeypatch.setattr(readiness, "OPEN_PROJECT", project)
    monkeypatch.setattr(readiness, "editor_job", lambda: said["job"])
    monkeypatch.setattr(readiness, "running", lambda pattern: pattern in said["processes"])
    monkeypatch.setattr(readiness, "mcp_answers", lambda: said["mcp"])
    monkeypatch.setattr(readiness, "remote_control_answers", lambda: said["remote_control"])
    monkeypatch.setattr(readiness, "kept_record", lambda: said["record"])
    monkeypatch.setattr(readiness, "clone_state", lambda: said["clone"])
    monkeypatch.setattr(readiness, "reopen_said", lambda: said["reopen"])
    monkeypatch.setattr(readiness, "POLL_SECONDS", 0.01)
    said["project"] = project
    return said


def started(machine: dict, seconds_ago: int, path: str = "/w/projects/p/capy/MultiverseBR.uproject") -> None:
    """Have the editor's job running here since `seconds_ago`, on a project."""
    stamp = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(time.time() - seconds_ago))
    machine["job"] = {"state": "running", "started": stamp}
    machine["project"].write_text(path + "\n")


def test_an_editor_starting_says_so_and_about_how_long_until_its_mcp_answers(machine: dict) -> None:
    started(machine, 20)
    machine["processes"] = {readiness.EDITOR_PROCESS}
    found = readiness.state()
    assert found["editor"] == "opening" and found["phase"] == "starting the editor" and found["project"] == "MultiverseBR"
    assert 30 <= found["ready_in_seconds"] <= 40 and "MultiverseBR" in found["detail"] and not found["mcp"]
    assert not found["overdue"]


def test_a_start_past_its_usual_time_promises_no_time_and_says_it_is_late_and_whether_its_log_moves(machine: dict) -> None:
    started(machine, 584)
    machine["processes"] = {readiness.EDITOR_PROCESS}
    found = readiness.state()
    assert found["editor"] == "opening" and found["phase"] == "starting the editor" and found["seconds"] >= 584
    assert found["overdue"] and found["ready_in_seconds"] is None and "usually answers in about" not in found["detail"]
    assert "past the 60 s a start usually takes" in found["detail"] and "written no log yet" in found["detail"]


def test_a_cpp_build_before_the_editor_is_said_as_the_build(machine: dict) -> None:
    started(machine, 90)
    machine["processes"] = {readiness.BUILD_PROCESS}
    found = readiness.state()
    assert found["editor"] == "opening" and found["phase"] == "building C++ modules" and found["ready_in_seconds"] is None


def test_an_editor_whose_mcp_answers_is_ready_while_shaders_still_compile(machine: dict) -> None:
    started(machine, 70)
    machine.update(mcp=True, remote_control=True, processes={readiness.EDITOR_PROCESS, readiness.SHADER_PROCESS})
    found = readiness.state()
    assert found["editor"] == "open" and found["phase"] == "compiling shaders" and readiness.ready(found, "mcp")
    assert "does not hold up" in found["detail"], "reading the project does not wait for shaders"


def test_a_record_left_by_another_machine_is_no_editor_here_and_a_kept_project_is_said_to_reopen(machine: dict) -> None:
    machine["job"] = {"state": "not running here (started on another machine)", "started": "2026-12-01T04:39:19Z"}
    machine["record"] = {"app": "unreal", "unreal": {"project": "/w/projects/p/capy/MultiverseBR.uproject", "level": None}}
    machine["clone"] = "cloning"
    found = readiness.state()
    assert found["editor"] == "reopening" and found["phase"] == "waiting for the clone" and found["project"] == "MultiverseBR"
    machine["clone"] = "done"
    assert readiness.state()["phase"] == "about to reopen"
    machine["reopen"] = "selkies-modal-keep: MultiverseBR did not reopen; selkies-modal-unreal-open says why"
    failed = readiness.state()
    assert failed["editor"] == "not_open" and "did not reopen" in failed["detail"]


def test_with_no_editor_and_nothing_kept_the_wait_returns_at_once_saying_how_to_open_one(machine: dict) -> None:
    began = time.monotonic()
    found = readiness.wait(60, "mcp", say=lambda line: None)
    assert time.monotonic() - began < 1, "nothing is opening, so nothing is waited for"
    assert found["editor"] == "not_open" and "selkies-modal-unreal-open" in found["detail"]


def test_the_wait_returns_as_soon_as_mcp_answers_and_says_what_it_waited_on_meanwhile(machine: dict, monkeypatch: pytest.MonkeyPatch) -> None:
    started(machine, 10)
    asked = {"times": 0}

    def answering() -> bool:
        asked["times"] += 1
        return asked["times"] >= 4

    monkeypatch.setattr(readiness, "mcp_answers", answering)
    monkeypatch.setattr(readiness, "PROGRESS_SECONDS", 0.0)
    lines: list[str] = []
    found = readiness.wait(30, "mcp", say=lines.append)
    assert found["editor"] == "open" and asked["times"] == 4
    assert lines and all("starting on MultiverseBR" in line for line in lines)


def test_the_wait_gives_up_at_its_bound_with_what_the_editor_was_doing(machine: dict) -> None:
    started(machine, 5)
    began = time.monotonic()
    found = readiness.wait(0.2, "mcp", say=lambda line: None)
    assert 0.15 <= time.monotonic() - began < 2 and found["editor"] == "opening" and not found["mcp"]


def test_the_mcp_client_waits_for_nothing_where_no_editor_is_open_and_says_what_opens_one(tmp_path: Path) -> None:
    stand_ins = tmp_path / "bin"
    stand_ins.mkdir()
    for name, body in {
        "selkies-modal-job": "exit 1",
        "selkies-modal-project": f'echo "{tmp_path}/project"',
        "pgrep": "exit 1",
    }.items():
        script = stand_ins / name
        script.write_text(f"#!/bin/sh\n{body}\n")
        script.chmod(script.stat().st_mode | stat.S_IXUSR)
    environment = {
        **os.environ, "PATH": f"{stand_ins}:{os.environ['PATH']}", "MOODY_UNREAL_MCP_URL": "http://127.0.0.1:9/mcp",
        "MOODY_UNREAL_REMOTE_CONTROL": "http://127.0.0.1:9", "SELKIES_MODAL_UNREAL_OPEN_PROJECT": str(tmp_path / "none"),
    }
    began = time.monotonic()
    ran = subprocess.run([sys.executable, str(MCP), "call", "EditorToolset.LevelToolset.GetCurrentLevel", "--wait", "120"],
                         capture_output=True, text=True, env=environment)
    answer = json.loads(ran.stdout.strip().splitlines()[-1])
    assert ran.returncode == 3 and time.monotonic() - began < 10
    assert answer["editor"]["editor"] == "not_open" and "selkies-modal-unreal-open opens one" in answer["error"]
    status = subprocess.run([sys.executable, str(MCP), "status"], capture_output=True, text=True, env=environment)
    assert status.returncode == 0 and json.loads(status.stdout)["editor"] == "not_open"


START = "[2026.11.30-09.00.00:000][  0]LogInit: Display: Starting the editor of a made-up game"
STARTED = "[2026.11.30-09.01.00:000][  0]LogUnrealEdMisc: Total Editor Startup Time, took 60.000"


def logged(machine: dict, *lines: str, still: float = 0.0) -> None:
    """Have the editor of a made-up project running, its log holding `lines` and last grown `still` seconds ago."""
    project = machine["project"].parent / "Capystone" / "Capystone.uproject"
    started(machine, 600, str(project))
    log = project.parent / "Saved" / "Logs" / "Capystone.log"
    log.parent.mkdir(parents=True, exist_ok=True)
    log.write_text("\n".join(lines) + "\n")
    os.utime(log, (time.time() - still, time.time() - still))


def building(count: int) -> list[str]:
    """Lines of an editor building textures and distance fields after it started, a second apart."""
    return [f"[2026.11.30-09.10.{index % 60:02d}:000][{index:3d}]{'LogTexture' if index % 2 else 'LogStaticMesh'}: Display: "
            f"Building T_Fur_{index} of /Game/Capy/Hero" for index in range(count)]


def test_an_open_editor_that_does_not_answer_reads_as_busy_with_what_while_its_log_moves(machine: dict) -> None:
    logged(machine, START, STARTED, *building(40), still=2)
    found = readiness.state()
    assert found["editor"] == "open" and found["activity"] == "busy" and not found["mcp"], "not taken for an editor still opening"
    assert found["building"] == ["textures", "meshes"] and found["log_categories"]["LogTexture"] == 20
    assert "building textures, meshes" in found["detail"] and found["log_seconds"] in (2, 3)


def test_an_open_editor_whose_log_stays_still_and_does_not_answer_reads_as_silent_naming_a_long_call_a_dialog_or_a_hang(
    machine: dict,
) -> None:
    logged(machine, START, STARTED, *building(4), still=readiness.SILENT_SECONDS + 60)
    found = readiness.state()
    assert found["activity"] == "silent" and found["phase"] == "not answering"
    assert all(cause in found["detail"] for cause in ("long call", "dialog", "hangs")) and "stop" not in found["detail"]


def test_an_editor_compiling_shaders_reads_as_busy_however_long_its_log_stays_still(machine: dict) -> None:
    logged(machine, START, STARTED, *building(4), still=readiness.SILENT_SECONDS + 60)
    machine["processes"] = {readiness.SHADER_PROCESS}
    found = readiness.state()
    assert found["activity"] == "busy" and found["phase"] == "busy" and "dialog" not in found["detail"]
    assert "shaders" in found["detail"] and "shader compilers are running" in readiness.activity()["sentence"]


def test_the_texture_formats_every_start_lists_are_not_a_build(machine: dict) -> None:
    machine["mcp"] = True
    logged(machine, START, STARTED, "[2026.11.30-09.01.01:000][  1]LogTextureFormatASTC: Display: a made-up format line",
           "[2026.11.30-09.01.02:000][  2]LogTextureFormatManager: Display: another made-up line")
    found = readiness.state()
    assert found["building"] == [] and found["activity"] == "idle"


def test_a_crash_in_the_log_of_the_run_before_is_not_read_once_the_editor_starts_again(machine: dict) -> None:
    logged(machine, START, STARTED, "[2026.11.30-09.20.00:000][ 77]LogCore: === Critical error: ===",
           "Assertion failed: Fur.Num() > 0 [File:./Runtime/MadeUp.cpp] [Line: 12]", still=120)
    assert readiness.state()["activity"] == "crashed"
    started(machine, 5, machine["project"].read_text().strip())
    found = readiness.state()
    assert found["editor"] == "opening" and found["activity"] == "opening" and found["fatal"] is None


def test_an_editor_that_answers_is_idle_or_busy_by_what_its_log_builds(machine: dict) -> None:
    machine["mcp"] = True
    logged(machine, START, STARTED, "[2026.11.30-09.02.00:000][ 12]LogSlate: Took 0.01 seconds to synchronously load a font")
    assert readiness.state()["activity"] == "idle"
    logged(machine, START, STARTED, *building(3))
    answered = readiness.state()
    assert answered["activity"] == "busy" and answered["editor"] == "open" and "background" in answered["detail"]


def test_an_editor_whose_log_has_not_reached_its_start_is_still_opening(machine: dict) -> None:
    logged(machine, START, "[2026.11.30-09.00.30:000][  0]LogModuleManager: Loaded a made-up plugin")
    found = readiness.state()
    assert found["editor"] == "opening" and found["activity"] == "opening" and found["phase"] == "starting the editor"


def test_a_crash_in_the_log_reads_as_crashed_with_its_fatal_line_and_the_editor_is_not_asked_once_its_job_has_ended(
    machine: dict, monkeypatch: pytest.MonkeyPatch,
) -> None:
    logged(machine, START, STARTED, *building(3), "[2026.11.30-09.20.00:000][ 77]LogCore: === Critical error: ===",
           "Assertion failed: Fur.Num() > 0 [File:./Runtime/MadeUp.cpp] [Line: 12]", "", "0x00007f00 libUnrealEditor-MadeUp.so!Groom()")
    found = readiness.state()
    assert found["editor"] == "ended" and found["phase"] == "crashed" and found["activity"] == "crashed"
    assert found["fatal"].startswith("Assertion failed: Fur.Num() > 0") and "selkies-modal-job stop unreal-editor" in found["detail"]

    def asked() -> bool:
        raise AssertionError("the editor of a job that has ended is not asked")

    monkeypatch.setattr(readiness, "mcp_answers", asked)
    monkeypatch.setattr(readiness, "remote_control_answers", asked)
    machine["job"] = {"state": "failed (exit 134)", "started": ""}
    assert readiness.state()["phase"] == "crashed"
    after = readiness.activity()
    assert after["activity"] == "crashed" and "Assertion failed" in after["sentence"], "the crash is still said once the job ended"


def test_an_editor_that_answers_is_not_read_as_crashed_whatever_its_log_says(machine: dict) -> None:
    machine["remote_control"] = True
    logged(machine, START, STARTED, "[2026.11.30-09.20.00:000][ 77]LogCore: === Critical error: ===",
           "Assertion failed: Fur.Num() > 0 [File:./Runtime/MadeUp.cpp] [Line: 12]")
    found = readiness.state()
    assert found["editor"] == "open" and found["activity"] == "idle" and found["phase"] == "ready"


def test_only_the_engines_own_crash_lines_read_as_a_crash_and_a_scripts_output_never_does(machine: dict) -> None:
    logged(machine, START, STARTED, "[2026.11.30-09.10.00:000][ 40]LogPython: Assertion failed: the made-up check of a script",
           "[2026.11.30-09.10.01:000][ 41]LogPython: Fatal error in a made-up script, Unhandled Exception: SIGSEGV as text",
           "[2026.11.30-09.10.02:000][ 42]LogTemp: Signal 11 caught by a made-up tool", "Signal 11 caught.", still=5)
    assert readiness.state()["activity"] != "crashed" and readiness.state()["fatal"] is None
    logged(machine, START, STARTED,
           "[2026.11.30-09.20.00:000][ 77]LogCore: Error: appError called: Assertion failed: Thing != nullptr "
           "[File:./Runtime/MadeUp/Private/Thing.cpp] [Line: 12]",
           "[2026.11.30-09.20.00:000][ 77]LogCore: === Critical error: ===",
           "Unhandled Exception: SIGSEGV: invalid attempt to write memory at address 0x0000000000000003",
           "Assertion failed: Thing != nullptr [File:./Runtime/MadeUp/Private/Thing.cpp] [Line: 12]", still=5)
    found = readiness.state()
    assert found["activity"] == "crashed" and "Assertion failed: Thing != nullptr" in found["fatal"]
    logged(machine, START, STARTED, "[2026.11.30-09.20.00:000][ 77]LogCore: === Critical error: ===",
           "Unhandled Exception: SIGSEGV: invalid attempt to read memory at address 0x0000000000000008", still=5)
    assert readiness.state()["fatal"].startswith("Unhandled Exception: SIGSEGV")


def test_an_editor_stuck_before_its_start_with_a_still_log_reads_as_silent_not_about_to_answer(machine: dict) -> None:
    machine["processes"] = {readiness.EDITOR_PROCESS}
    logged(machine, START, "[2026.11.30-09.00.30:000][  0]LogModuleManager: Loaded a made-up plugin", still=readiness.SILENT_SECONDS + 60)
    found = readiness.state()
    assert found["activity"] == "silent" and found["phase"] == "not answering" and "usually answers" not in found["detail"]
    assert "has not reached its first frame" in found["detail"] and "loading its shaders" in found["detail"]
    assert "a long call" not in found["detail"], "no call runs in an editor before its first frame"
    assert readiness.activity()["activity"] == "silent"
    machine["processes"] = {readiness.EDITOR_PROCESS, readiness.SHADER_PROCESS}
    assert readiness.state()["activity"] == "opening", "a shader compiler at work is no stuck editor"


def test_the_log_named_for_the_project_is_read_though_another_log_beside_it_is_newer(machine: dict) -> None:
    logged(machine, START, STARTED, *building(40), still=30)
    other = machine["project"].parent / "Capystone" / "Saved" / "Logs" / "made-up-browser.log"
    other.write_text("a made-up line of another component\n")
    found = readiness.state()
    assert found["activity"] == "busy" and found["building"] == ["textures", "meshes"]


def test_with_no_editor_job_the_reading_says_not_open(machine: dict) -> None:
    assert readiness.activity()["activity"] == "not_open" and readiness.state()["activity"] == "not_open"


def test_the_daemon_on_a_machine_with_no_gpu_reads_as_unreal_engine_with_no_picture(machine: dict, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    opened = tmp_path / "unreal-mode"
    opened.write_text("headless\n")
    monkeypatch.setattr(readiness, "OPEN_MODE", opened)
    started(machine, 20)
    machine["processes"] = {readiness.DAEMON_PROCESS}
    found = readiness.state()
    assert (found["editor"], found["mode"], found["picture"]) == ("opening", "headless", "none"), found
    assert "Unreal Editor" not in found["detail"], "no editor is shown, so none is named"
    machine["mcp"] = True
    found = readiness.state()
    assert found["editor"] == "open" and found["detail"].startswith("Unreal Engine is open on MultiverseBR")
    opened.write_text("editor\n")
    found = readiness.state()
    assert (found["mode"], found["picture"]) == ("editor", "stream") and found["detail"].startswith("The Unreal Editor is open")
