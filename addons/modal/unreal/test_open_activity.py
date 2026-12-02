# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""How long an Unreal Editor counts as use of its session on its own (`editor_at_work` in `open.sh`).

The functions are taken from open.sh as they stand and run against stand-in
processes: an editor that never answers, shader compilers that sit idle as the
editor keeps them, and one that compiles. Only real work may keep a machine
billed, and never past its bound.
"""

from __future__ import annotations

import subprocess
import time
from pathlib import Path

OPEN = Path(__file__).resolve().parent / "open.sh"


def functions() -> str:
    """`editor_at_work` and what it calls, as open.sh defines them."""
    lines = OPEN.read_text().splitlines()
    start = next(i for i, line in enumerate(lines) if line.startswith("EDITOR_START_SECONDS="))
    end = next(i for i, line in enumerate(lines) if line.startswith("editor_at_work()"))
    end = next(i for i in range(end, len(lines)) if lines[i] == "}")
    return "\n".join(lines[start : end + 1])


def watch(tmp_path: Path, setup: str, start_seconds: int, seconds: float) -> list[float]:
    """Run `editor_at_work` over a stand-in editor for `seconds`, and return when the activity file was marked, from its start."""
    activity = tmp_path / "activity"
    marks = tmp_path / "marks"
    script = f"""
set -u
{functions()}
EDITOR_START_SECONDS={start_seconds}
MCP_PORT=9
REMOTE_CONTROL=http://127.0.0.1:9
curl() {{ printf 000; }}
touch() {{ date +%s.%N >> {marks}; command touch "$@"; }}
{setup}
sleep 600 & editor=$!
SELKIES_MODAL_ACTIVITY_FILE={activity} SELKIES_MODAL_ACTIVITY_SECONDS=0.2 editor_at_work "$editor" &
watcher=$!
sleep {seconds}
kill "$editor" "$watcher" 2> /dev/null
pkill -f 'Binaries/Linux/ShaderCompileWorker {tmp_path.name}' 2> /dev/null
exit 0
"""
    # Run from a file: a command line holding the compilers' name would be taken for one
    runner = tmp_path / "watch.sh"
    runner.write_text(script)
    began = time.time()
    subprocess.run(["bash", str(runner)], check=True, timeout=seconds + 20)
    return [float(line) - began for line in marks.read_text().split()] if marks.exists() else []


def compiler(tmp_path: Path, busy: bool) -> str:
    """A stand-in shader compiler, named as Unreal's is: busy computing, or idle as the editor keeps it."""
    work = "python3 -c 'while True: pass'" if busy else "sleep 600"
    return f"(exec -a '/opt/unreal/Engine/Binaries/Linux/ShaderCompileWorker {tmp_path.name}' {work}) &"


def test_an_editor_that_never_answers_counts_only_for_its_start_bound(tmp_path: Path) -> None:
    marks = watch(tmp_path, "", start_seconds=2, seconds=4.5)
    assert len(marks) >= 3 and min(marks) < 1.0, "it counts while it starts"
    assert all(mark < 2.8 for mark in marks), "and never past its bound, however long it hangs"


def test_idle_shader_compilers_the_editor_keeps_alive_do_not_keep_the_session(tmp_path: Path) -> None:
    marks = watch(tmp_path, compiler(tmp_path, busy=False), start_seconds=0, seconds=2.5)
    assert len(marks) <= 1, "compilers that only sit there are not work"


def test_compiling_shaders_counts_as_use(tmp_path: Path) -> None:
    marks = watch(tmp_path, compiler(tmp_path, busy=True), start_seconds=0, seconds=2.5)
    assert len(marks) >= 4, "a compiler using CPU is work"
