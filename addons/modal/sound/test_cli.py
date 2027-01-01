# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""The command line of `moody-sound`: its list of commands, its refusals, and the contract every command's module keeps."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import pytest

pytest.importorskip("numpy", reason="the commands measure with NumPy")

from moody_sound import cli

HERE = Path(__file__).resolve().parent


@pytest.fixture
def ask(capsys: pytest.CaptureFixture[str]):
    """Runs the command line and gives its status, its output, and its errors."""

    def asked(*words: str) -> tuple[int, str, str]:
        status = cli.main(words)
        said = capsys.readouterr()
        return status, said.out, said.err

    return asked


def test_the_wrapper_runs_from_any_folder(tmp_path: Path) -> None:
    env = {**os.environ, "MOODY_SOUND_PYTHON": sys.executable}
    done = subprocess.run([str(HERE / "moody-sound")], cwd=tmp_path, env=env, capture_output=True, text=True)
    assert done.returncode == 0, done.stderr
    assert done.stdout.startswith("usage: moody-sound COMMAND")


def test_every_command_keeps_the_contract_and_is_listed(ask) -> None:
    known = cli.found()
    status, listed, _ = ask()
    assert status == 0
    for name, module in known.items():
        assert not isinstance(module, Exception), f"{name}: {module}"
        assert "\n" not in module.ABOUT
        assert f"  {name}" in listed
        assert cli.parser_for(name, module).format_help()


def test_an_unknown_command_is_refused_with_the_list(ask) -> None:
    status, _, said = ask("nothing")
    assert status == 2
    assert "no command named nothing" in said
    assert "usage: moody-sound" in said
