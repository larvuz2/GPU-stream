# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""`selkies-modal-keep` (`keep.sh`): what a session ends with is what the next session of its project opens.

The applications are stand-ins on `PATH`, each a few lines of shell: which ones
run is a file the stand-in `pgrep` reads, the editor answers through stand-ins
of `curl` and `selkies-modal-unreal-tool`, Blender writes its `quit.blend` when
told to quit, and every opener writes down what it was asked to open.
"""

from __future__ import annotations

import json
import os
import stat
import subprocess
import time
from collections.abc import Callable
from pathlib import Path

import pytest

KEEP = Path(__file__).resolve().parent / "keep.sh"

STAND_INS = {
    "selkies-modal-project": 'mkdir -p "$PROJECT" && echo "$PROJECT"',
    "pgrep": 'name="${@: -1}"; grep -qx -- "$name" "$STATE/running" 2> /dev/null',
    "curl": (
        'if grep -qx daemon "$STATE/running" && [[ "$*" == */mcp* ]]; then exit 0; fi;'
        ' if grep -qx editor "$STATE/running" && ! grep -qx no-remote-control "$STATE/running"; then echo 200; else echo 000; exit 7; fi'
    ),
    "selkies-modal-unreal-tool": (
        'echo "$*" >> "$STATE/tool"; sed -i "/^editor$/d; /^daemon$/d" "$STATE/running";'
        ' echo \'{"project": "\'"$UPROJECT"\'", "level": "/Game/Maps/Harbor"}\''
    ),
    "selkies-modal-job": (
        'if grep -qxE "editor|daemon" "$STATE/running"; then printf "unreal-editor\\trunning\\n"; else printf "unreal-editor\\tdone\\n"; fi'
    ),
    "selkies-modal-blender": (
        'cat > /dev/null; mkdir -p "$PROJECT/.blender/autosave"; echo scene > "$PROJECT/.blender/autosave/quit.blend";'
        ' sed -i "/^blender$/d" "$STATE/running"'
    ),
    "selkies-modal-unreal-open": 'echo "$*" >> "$STATE/opened"',
    "selkies-modal-unreal-blender": 'echo blender >> "$STATE/opened"',
    "selkies-modal-unreal-github": 'echo github >> "$STATE/opened"',
}


@pytest.fixture
def machine(tmp_path: Path) -> dict[str, str]:
    """A session's environment whose commands are the stand-ins, over an empty project folder."""
    stand_ins = tmp_path / "bin"
    stand_ins.mkdir()
    for name, body in STAND_INS.items():
        script = stand_ins / name
        script.write_text(f"#!/bin/bash\n{body}\n")
        script.chmod(script.stat().st_mode | stat.S_IXUSR)
    state = tmp_path / "state"
    state.mkdir()
    uproject = tmp_path / "Harbor" / "Harbor.uproject"
    uproject.parent.mkdir()
    uproject.write_text("{}")
    return {
        **os.environ,
        "PATH": f"{stand_ins}:{os.environ['PATH']}",
        "PROJECT": str(tmp_path / "projects" / "p1"),
        "STATE": str(state),
        "UPROJECT": str(uproject),
        "MODAL_SANDBOX_ID": "sb-first",
        "SELKIES_MODAL_UNREAL_OPEN_MODE": str(state / "unreal-mode"),
    }


def keep(environment: dict[str, str], *arguments: str) -> subprocess.CompletedProcess:
    """Run the keep step in the stand-in machine, as session.sh runs it: by its path, so it has to be executable."""
    return subprocess.run([str(KEEP), *arguments], capture_output=True, text=True, env=environment)


def running(environment: dict[str, str], *names: str) -> None:
    """Have exactly these applications running."""
    Path(environment["STATE"], "running").write_text("".join(f"{name}\n" for name in names))


def opened(environment: dict[str, str]) -> list[str]:
    """What the reopen asked each opener for, in order."""
    path = Path(environment["STATE"], "opened")
    return path.read_text().splitlines() if path.exists() else []


def wait_for(condition: Callable[[], bool], seconds: float = 5.0) -> None:
    """Wait for a reopen started in the background to have asked for what the test expects."""
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline and not condition():
        time.sleep(0.05)


def test_an_unreal_session_reopens_on_the_level_it_ended_on_with_the_windows_it_had(machine: dict[str, str]) -> None:
    machine = {**machine, "SELKIES_MODAL_APP": "unreal"}
    running(machine, "editor", "blender", "desktop-plus")
    ended = keep(machine)
    assert ended.returncode == 0, ended.stdout + ended.stderr
    assert "keep --quit" in Path(machine["STATE"], "tool").read_text(), "the editor saves and quits"
    record = json.loads(Path(machine["PROJECT"], ".moody", "open.json").read_text())
    assert record["unreal"] == {"project": machine["UPROJECT"], "level": "/Game/Maps/Harbor"}
    assert record["desktop"] == ["blender", "github"]
    assert Path(machine["PROJECT"], ".blender", "autosave", "resume-sb-first.blend").exists(), "Blender's scene is kept"

    running(machine)
    started = keep(machine, "--reopen")
    assert started.returncode == 0, started.stderr
    wait_for(lambda: len(opened(machine)) == 3)
    assert opened(machine)[0] == f"{machine['UPROJECT']} /Game/Maps/Harbor"
    assert sorted(opened(machine)[1:]) == ["blender", "github"]


def test_a_session_that_ended_with_nothing_open_reopens_nothing(machine: dict[str, str]) -> None:
    machine = {**machine, "SELKIES_MODAL_APP": "unreal"}
    running(machine)
    assert keep(machine).returncode == 0
    record = json.loads(Path(machine["PROJECT"], ".moody", "open.json").read_text())
    assert record["unreal"] is None and record["desktop"] == []
    assert keep(machine, "--reopen").returncode == 0
    time.sleep(0.3)
    assert opened(machine) == []


def test_another_applications_session_of_the_project_does_not_open_the_unreal_editor(machine: dict[str, str]) -> None:
    running(machine, "editor")
    assert keep({**machine, "SELKIES_MODAL_APP": "unreal"}).returncode == 0
    assert keep({**machine, "SELKIES_MODAL_APP": "blender"}, "--reopen").returncode == 0
    time.sleep(0.3)
    assert opened(machine) == [], "a Blender machine of the project leaves the editor to an Unreal one"


def test_a_project_whose_file_is_gone_is_not_opened_and_the_reopen_says_nothing_failed(machine: dict[str, str]) -> None:
    machine = {**machine, "SELKIES_MODAL_APP": "unreal"}
    running(machine, "editor")
    assert keep(machine).returncode == 0
    Path(machine["UPROJECT"]).unlink()
    assert keep(machine, "--reopen").returncode == 0
    time.sleep(0.3)
    assert opened(machine) == []


def test_a_project_is_recorded_as_it_opens_so_a_machine_that_never_kept_its_work_still_has_the_next_reopen_it(machine: dict[str, str]) -> None:
    machine = {**machine, "SELKIES_MODAL_APP": "unreal"}
    record = Path(machine["PROJECT"], ".moody", "open.json")
    assert keep(machine, "--opened", machine["UPROJECT"]).returncode == 0
    written = json.loads(record.read_text())
    assert written["unreal"] == {"project": machine["UPROJECT"], "level": None} and written["app"] == "unreal"
    assert written["desktop"] == [] and "opened_at" in written
    # The machine crashes here: nothing keeps its work, and the next machine reopens what it had open
    running(machine)
    assert keep(machine, "--reopen").returncode == 0
    wait_for(lambda: len(opened(machine)) == 1)
    assert opened(machine) == [machine["UPROJECT"]], "on its default level, as it was opened"


def test_recording_an_open_keeps_the_desktop_and_a_later_keep_writes_the_level_it_ended_on(machine: dict[str, str]) -> None:
    machine = {**machine, "SELKIES_MODAL_APP": "unreal"}
    running(machine, "blender", "desktop-plus")
    assert keep(machine).returncode == 0
    assert keep(machine, "--opened", machine["UPROJECT"], "/Game/Maps/Start").returncode == 0
    record = json.loads(Path(machine["PROJECT"], ".moody", "open.json").read_text())
    assert record["unreal"]["level"] == "/Game/Maps/Start" and record["desktop"] == ["blender", "github"]
    running(machine, "editor")
    assert keep(machine).returncode == 0
    assert json.loads(Path(machine["PROJECT"], ".moody", "open.json").read_text())["unreal"]["level"] == "/Game/Maps/Harbor"
    assert keep(machine, "--opened").returncode == 2, "a project is named"


def test_a_stop_while_the_editor_cannot_be_asked_yet_keeps_the_project_recorded_at_its_open(machine: dict[str, str]) -> None:
    machine = {**machine, "SELKIES_MODAL_APP": "unreal"}
    record = Path(machine["PROJECT"], ".moody", "open.json")
    assert keep(machine, "--opened", machine["UPROJECT"], "/Game/Maps/Start").returncode == 0
    running(machine, "editor", "no-remote-control")
    assert keep(machine).returncode == 0
    kept = json.loads(record.read_text())
    assert kept["unreal"] == {"project": machine["UPROJECT"], "level": "/Game/Maps/Start"}, "not written over with no project"
    running(machine)
    assert keep(machine).returncode == 0
    assert json.loads(record.read_text())["unreal"] is None, "an editor that was closed leaves nothing to reopen"


def test_the_daemon_on_a_machine_with_no_gpu_saves_through_its_mcp_server_and_quits_as_the_editor_does(machine: dict[str, str]) -> None:
    machine = {**machine, "SELKIES_MODAL_APP": "unreal"}
    Path(machine["SELKIES_MODAL_UNREAL_OPEN_MODE"]).write_text("headless\n")
    running(machine, "daemon")
    kept = keep(machine)
    assert kept.returncode == 0 and "Unreal Engine saved its work and quit on /Game/Maps/Harbor" in kept.stdout, kept.stdout
    assert Path(machine["STATE"], "tool").read_text().split() == ["keep", "--quit"]
    record = json.loads(Path(machine["PROJECT"], ".moody", "open.json").read_text())
    assert record["unreal"] == {"project": machine["UPROJECT"], "level": "/Game/Maps/Harbor"}
