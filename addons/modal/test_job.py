# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""`selkies-modal-job` (`job.sh`): a job runs only on the machine that started it, whatever its process number does."""

from __future__ import annotations

import ctypes
import os
import subprocess
import time
from pathlib import Path

JOB = Path(__file__).resolve().parent / "job.sh"
# prctl(2): orphaned descendants are handed to this process, as they are to a machine's first one
PR_SET_CHILD_SUBREAPER = 36


def job(workspace: Path, machine: str, *arguments: str) -> subprocess.CompletedProcess:
    """Run the job helper as a machine named `machine` would, over a shared workspace."""
    environment = {
        **os.environ,
        "SELKIES_MODAL_WORKSPACE": str(workspace),
        "SELKIES_MODAL_ACTIVITY_FILE": str(workspace / "activity"),
        "MODAL_TASK_ID": machine,
    }
    return subprocess.run(["bash", str(JOB), *arguments], capture_output=True, text=True, env=environment)


def test_a_job_another_machine_left_running_never_reads_as_running_here_even_where_its_process_number_lives(tmp_path: Path) -> None:
    started = job(tmp_path, "ta-first", "start", "unreal-editor", "--", "sleep", "30")
    assert started.returncode == 0, started.stderr
    try:
        assert "running" in job(tmp_path, "ta-first", "status", "unreal-editor").stdout
        again = job(tmp_path, "ta-first", "start", "unreal-editor", "--", "sleep", "30")
        assert again.returncode == 1 and "already running" in again.stderr, "on its own machine it is running"

        # The workspace outlives the machine; the next machine finds the record, its old pid still a live process
        seen = job(tmp_path, "ta-second", "status", "unreal-editor").stdout.split("\t")
        assert seen[1] == "not running here (started on another machine)", "a stale record is not the job of this machine"
        replaced = job(tmp_path, "ta-second", "start", "unreal-editor", "--", "sleep", "1")
        assert replaced.returncode == 0, "a job of another machine never blocks this one's"
        assert (tmp_path / "jobs" / "unreal-editor" / "machine").read_text() == "ta-second"
    finally:
        pid = (tmp_path / "jobs" / "unreal-editor" / "pid").read_text().strip()
        subprocess.run(["kill", pid], capture_output=True)
        time.sleep(0.2)


def test_a_job_counts_as_use_while_it_runs_unless_it_was_started_not_to(tmp_path: Path) -> None:
    activity = tmp_path / "activity"
    counted = job(tmp_path, "ta-one", "start", "render", "--", "sleep", "2")
    assert counted.returncode == 0, counted.stderr
    time.sleep(0.5)
    assert activity.exists(), "a render marks the session in use"
    activity.unlink()
    environment_off = {"SELKIES_MODAL_JOB_COUNTS": "no"}
    uncounted = subprocess.run(
        ["bash", str(JOB), "start", "unreal-editor", "--", "sleep", "8"], capture_output=True, text=True,
        env={**os.environ, "SELKIES_MODAL_WORKSPACE": str(tmp_path), "SELKIES_MODAL_ACTIVITY_FILE": str(activity),
             "MODAL_TASK_ID": "ta-one", **environment_off},
    )
    assert uncounted.returncode == 0, uncounted.stderr
    # The render, still running, touches it again within its 10 s; wait for it to end first
    deadline = time.monotonic() + 5
    while "running" in job(tmp_path, "ta-one", "status", "render").stdout and time.monotonic() < deadline:
        time.sleep(0.1)
    if activity.exists():
        activity.unlink()
    time.sleep(0.5)
    assert "running" in job(tmp_path, "ta-one", "status", "unreal-editor").stdout
    assert not activity.exists(), "a job started not to count leaves the session's idle timeout to others"
    assert (tmp_path / "jobs" / "unreal-editor" / "counts").read_text().strip() == "no"
    job(tmp_path, "ta-one", "stop", "unreal-editor")


def test_a_job_another_machine_finished_says_so_and_this_machines_own_keeps_its_plain_state(tmp_path: Path) -> None:
    assert job(tmp_path, "ta-first", "start", "render", "--", "true").returncode == 0
    for _ in range(50):
        if (tmp_path / "jobs" / "render" / "exit").exists():
            break
        time.sleep(0.1)
    assert job(tmp_path, "ta-first", "status", "render").stdout.split("\t")[1] == "done"
    assert job(tmp_path, "ta-second", "status", "render").stdout.split("\t")[1] == "done on another machine"


def test_two_projects_machines_over_one_accounts_workspace_keep_jobs_of_the_same_name_apart(tmp_path: Path) -> None:
    def in_project(project: str, *arguments: str) -> subprocess.CompletedProcess:
        environment = {**os.environ, "SELKIES_MODAL_WORKSPACE": str(tmp_path), "SELKIES_MODAL_ACTIVITY_FILE": str(tmp_path / "activity"),
                       "MODAL_TASK_ID": f"ta-{project}", "SELKIES_MODAL_PROJECT": f"projects/{project}", "SELKIES_MODAL_JOB_COUNTS": "no"}
        return subprocess.run(["bash", str(JOB), *arguments], capture_output=True, text=True, env=environment)

    assert in_project("game", "start", "unreal-editor", "--", "sleep", "30").returncode == 0
    try:
        assert in_project("film", "start", "unreal-editor", "--", "sleep", "30").returncode == 0
        assert "\trunning\t" in in_project("game", "status", "unreal-editor").stdout, "the film's editor left the game's record alone"
        assert (tmp_path / "projects" / "game" / ".moody" / "jobs" / "unreal-editor" / "machine").read_text() == "ta-game"
        assert not (tmp_path / "jobs" / "unreal-editor").exists()
        subprocess.run(["bash", str(JOB), "status"], capture_output=True, text=True,
                                env={**os.environ, "SELKIES_MODAL_WORKSPACE": str(tmp_path), "SELKIES_MODAL_PROJECT": "../elsewhere"})
        assert (tmp_path / "jobs").is_dir() and not (tmp_path.parent / "elsewhere").exists(), "a project outside the workspace falls back to its jobs"
    finally:
        for project in ("game", "film"):
            pid = tmp_path / "projects" / project / ".moody" / "jobs" / "unreal-editor" / "pid"
            if pid.exists():
                subprocess.run(["kill", pid.read_text().strip()], capture_output=True)
        time.sleep(0.2)


def test_waiting_on_a_job_returns_as_it_ends_with_its_status_and_a_bounded_wait_says_it_still_runs(tmp_path: Path) -> None:
    assert job(tmp_path, "ta-one", "start", "render", "--", "sleep", "1").returncode == 0
    began = time.monotonic()
    ended = job(tmp_path, "ta-one", "wait", "render", "--timeout", "30")
    assert ended.returncode == 0 and "\tdone\t" in ended.stdout and time.monotonic() - began < 10, "it returns when the job ends"
    assert job(tmp_path, "ta-one", "start", "broken", "--", "sh", "-c", "exit 3").returncode == 0
    assert job(tmp_path, "ta-one", "wait", "broken").returncode == 1
    assert job(tmp_path, "ta-one", "start", "long", "--", "sleep", "30").returncode == 0
    try:
        held = job(tmp_path, "ta-one", "wait", "long", "--timeout", "1")
        assert held.returncode == 124 and "\trunning\t" in held.stdout, "a bounded wait says the job still runs"
        assert job(tmp_path, "ta-two", "wait", "long").returncode == 2, "another machine's job is not waited on"
    finally:
        subprocess.run(["kill", (tmp_path / "jobs" / "long" / "pid").read_text().strip()], capture_output=True)
        time.sleep(0.2)


def test_stop_ends_a_job_that_ignores_sigterm_and_returns_once_it_is_gone(tmp_path: Path) -> None:
    assert job(tmp_path, "ta-one", "start", "unreal-editor", "--", "sh", "-c", "trap '' TERM; sleep 60").returncode == 0
    pid = (tmp_path / "jobs" / "unreal-editor" / "pid").read_text().strip()
    time.sleep(0.5)
    began = time.monotonic()
    stopped = job(tmp_path, "ta-one", "stop", "unreal-editor")
    alive = subprocess.run(["ps", "-o", "stat=", "-g", pid], capture_output=True, text=True).stdout.split()
    assert stopped.returncode == 0 and "stopped unreal-editor" in stopped.stdout
    assert all(state.startswith("Z") for state in alive), "nothing of the job lives on when stop returns"
    assert time.monotonic() - began < 20, "after the grace, it is killed"


def test_a_wait_that_times_out_says_how_long_the_job_ran_and_the_end_of_its_log(tmp_path: Path) -> None:
    assert job(tmp_path, "ta-one", "start", "fetch", "--", "sh", "-c", "echo round 1; echo round 2; sleep 30").returncode == 0
    try:
        held = job(tmp_path, "ta-one", "wait", "fetch", "--timeout", "1")
        lines = held.stdout.splitlines()
        assert held.returncode == 124 and "\trunning\t" in lines[0]
        assert lines[1].startswith("running for ") and lines[1].endswith(" s; the end of its log:") and lines[2:] == ["round 1", "round 2"]
    finally:
        subprocess.run(["kill", "--", "-" + (tmp_path / "jobs" / "fetch" / "pid").read_text().strip()], capture_output=True)
        time.sleep(0.2)


def test_stop_on_a_job_that_has_ended_signals_nothing_and_keeps_its_state(tmp_path: Path) -> None:
    assert job(tmp_path, "ta-one", "start", "unreal-editor", "--", "sh", "-c", "exit 134").returncode == 0
    for _ in range(50):
        if (tmp_path / "jobs" / "unreal-editor" / "exit").exists():
            break
        time.sleep(0.1)
    bystander = subprocess.Popen(["sleep", "30"], start_new_session=True)
    try:
        (tmp_path / "jobs" / "unreal-editor" / "pid").write_text(f"{bystander.pid}\n")
        stopped = job(tmp_path, "ta-one", "stop", "unreal-editor")
        assert stopped.returncode == 0 and "not running" in stopped.stdout
        assert (tmp_path / "jobs" / "unreal-editor" / "state").read_text().strip() == "failed (exit 134)", "the crash is still read"
        assert bystander.poll() is None, "a process that took the ended job's number is not signaled"
    finally:
        bystander.kill()
        bystander.wait()


def test_a_wait_that_times_out_on_a_job_with_no_start_time_makes_none_up(tmp_path: Path) -> None:
    assert job(tmp_path, "ta-one", "start", "fetch", "--", "sleep", "30").returncode == 0
    try:
        (tmp_path / "jobs" / "fetch" / "started").write_text("")
        held = job(tmp_path, "ta-one", "wait", "fetch", "--timeout", "1")
        assert held.returncode == 124 and "running for" not in held.stdout and "the end of its log:" in held.stdout
    finally:
        subprocess.run(["kill", "--", "-" + (tmp_path / "jobs" / "fetch" / "pid").read_text().strip()], capture_output=True)
        time.sleep(0.2)


def test_a_job_starts_again_straight_after_stop_though_nothing_has_collected_its_ended_process(tmp_path: Path) -> None:
    libc = ctypes.CDLL(None)
    assert libc.prctl(PR_SET_CHILD_SUBREAPER, 1, 0, 0, 0) == 0
    try:
        assert job(tmp_path, "ta-one", "start", "render", "--", "sleep", "30").returncode == 0
        assert job(tmp_path, "ta-one", "stop", "render").returncode == 0
        pid = (tmp_path / "jobs" / "render" / "pid").read_text().strip()
        assert Path(f"/proc/{pid}/stat").read_text().rsplit(")", 1)[1].split()[0] == "Z", "ended, and not collected yet"
        again = job(tmp_path, "ta-one", "start", "render", "--", "true")
        assert again.returncode == 0, again.stderr
        assert job(tmp_path, "ta-one", "wait", "render", "--timeout", "10").returncode == 0
    finally:
        libc.prctl(PR_SET_CHILD_SUBREAPER, 0, 0, 0, 0)
        try:
            while os.waitpid(-1, os.WNOHANG) != (0, 0):
                pass
        except ChildProcessError:
            pass
