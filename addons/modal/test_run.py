# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""`selkies-modal-run` (`run.sh`): a command counts as use of the session while it runs, and never after.

A command that hangs, or that Modal kills at its timeout, must not leave the
machine marked in use: that kept a T4 billed for hours with nobody on it.
"""

from __future__ import annotations

import os
import shutil
import signal
import subprocess
import tempfile
import time
from collections.abc import Iterator
from pathlib import Path

import pytest

RUN = Path(__file__).resolve().parent / "run.sh"


@pytest.fixture
def session() -> Iterator[dict[str, str]]:
    """A session's environment for the wrapper: its written environment, its activity file, and a fast marking interval.

    The wrapper runs its command as the session's user (uid 1000) where it is
    started as root, so the folder is one that user reaches, not root's own.
    """
    folder = Path(tempfile.mkdtemp(prefix="moody-run-", dir="/tmp"))
    folder.chmod(0o777)
    runtime = folder / "runtime"
    runtime.mkdir(mode=0o777)
    (runtime / "container-env").write_text("")
    (runtime / "container-env").chmod(0o644)
    activity = folder / "activity"
    activity.touch()
    activity.chmod(0o666)
    yield {**os.environ, "XDG_RUNTIME_DIR": str(runtime), "SELKIES_MODAL_ACTIVITY_FILE": str(activity),
           "SELKIES_MODAL_ACTIVITY_SECONDS": "0.2"}
    shutil.rmtree(folder, ignore_errors=True)


def marked_within(activity: Path, seconds: float) -> bool:
    """Whether the activity file is marked again within `seconds`."""
    before = activity.stat().st_mtime_ns
    time.sleep(seconds)
    return activity.stat().st_mtime_ns != before


def test_a_command_counts_as_use_while_it_runs_and_not_once_it_ends(session: dict[str, str]) -> None:
    activity = Path(session["SELKIES_MODAL_ACTIVITY_FILE"])
    running = subprocess.Popen(["bash", str(RUN), "sleep", "2"], env=session, start_new_session=True)
    try:
        assert marked_within(activity, 1.0), "a running command marks the session in use"
        assert running.wait(timeout=10) == 0
        time.sleep(0.5)
        assert not marked_within(activity, 1.0), "nothing marks it once the command ended"
    finally:
        running.kill()


def test_a_wrapper_killed_with_its_command_running_leaves_nothing_marking_the_session(session: dict[str, str]) -> None:
    activity = Path(session["SELKIES_MODAL_ACTIVITY_FILE"])
    running = subprocess.Popen(["bash", str(RUN), "sleep", "30"], env=session, start_new_session=True)
    try:
        assert marked_within(activity, 1.0)
        os.kill(running.pid, signal.SIGKILL)  # as Modal ends a command at its timeout
        running.wait(timeout=5)
        time.sleep(0.8)
        assert not marked_within(activity, 1.5), "the counting loop ended with the wrapper it counted for"
    finally:
        subprocess.run(["pkill", "-KILL", "-s", str(running.pid)], capture_output=True)


def test_a_command_counts_no_longer_than_its_bound(session: dict[str, str]) -> None:
    activity = Path(session["SELKIES_MODAL_ACTIVITY_FILE"])
    running = subprocess.Popen(["bash", str(RUN), "sleep", "30"], env={**session, "SELKIES_MODAL_RUN_COUNTS_SECONDS": "1"},
                               start_new_session=True)
    try:
        time.sleep(2.0)
        assert not marked_within(activity, 1.5), "a command still running past its bound no longer keeps the session"
        assert running.poll() is None, "the command itself is left to run"
    finally:
        os.killpg(running.pid, signal.SIGKILL)
