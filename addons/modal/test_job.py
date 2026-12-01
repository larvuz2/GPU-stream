# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""`selkies-modal-job` (`job.sh`): a job runs only on the machine that started it, whatever its process number does."""

from __future__ import annotations

import os
import subprocess
import time
from pathlib import Path

JOB = Path(__file__).resolve().parent / "job.sh"


def job(workspace: Path, machine: str, *arguments: str) -> subprocess.CompletedProcess:
    """Run the job helper as a machine named `machine` would, over a shared workspace."""
    environment = {
        **os.environ,
        "SELKIES_MODAL_WORKSPACE": str(workspace),
        "SELKIES_MODAL_ACTIVITY_FILE": str(workspace / "activity"),
        "MODAL_TASK_ID": machine,
    }
    return subprocess.run(["bash", str(JOB), *arguments], capture_output=True, text=True, env=environment)


def test_a_job_of_a_machine_that_ended_is_lost_on_the_next_even_where_its_process_number_lives(tmp_path: Path) -> None:
    started = job(tmp_path, "ta-first", "start", "unreal-editor", "--", "sleep", "30")
    assert started.returncode == 0, started.stderr
    try:
        assert "running" in job(tmp_path, "ta-first", "status", "unreal-editor").stdout
        again = job(tmp_path, "ta-first", "start", "unreal-editor", "--", "sleep", "30")
        assert again.returncode == 1 and "already running" in again.stderr, "on its own machine it is running"

        # The workspace outlives the machine; the next machine finds the record, its old pid still a live process
        assert "lost" in job(tmp_path, "ta-second", "status", "unreal-editor").stdout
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
