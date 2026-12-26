# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""What the control plane's test modules share that pytest hands out by name."""

from __future__ import annotations

import shutil
import subprocess

import httpx
import pytest

import board
import models


@pytest.fixture(autouse=True)
def uncut_films(request: pytest.FixtureRequest, monkeypatch: pytest.MonkeyPatch) -> None:
    """`board.trimmed` hands a film back as it came, since a test's downloads are not films ffmpeg can cut.

    A test of the cut itself, or one whose downloads are real films, asks for
    the real one with `@pytest.mark.real_trim`.
    """
    if request.node.get_closest_marker("real_trim") is None:
        monkeypatch.setattr(board, "trimmed", lambda data, pictures: (data, 0.0))


def pytest_configure(config: pytest.Config) -> None:
    """Name the mark that asks for the real `board.trimmed` (`uncut_films`)."""
    config.addinivalue_line("markers", "real_trim: the test wants board.trimmed to really cut")


@pytest.fixture(autouse=True)
def no_anthropic_listing(monkeypatch: pytest.MonkeyPatch) -> None:
    """Anthropic's list of models cannot be read, so no test's made-up key reaches Anthropic.

    A registry made with a `fetch_claude` of its own reads that instead.
    """

    def unreachable(key: str) -> None:
        raise httpx.ConnectError("no test reaches Anthropic's list of models")

    monkeypatch.setattr(models, "fetch_anthropic", unreachable)


@pytest.fixture(scope="session")
def media(tmp_path_factory: pytest.TempPathFactory) -> dict[str, bytes]:
    """A picture, a video, and a sound that are what they say, by suffix: what fal or a person's upload hands a worker.

    ffmpeg makes them, so a test that asks for them is one that needs ffmpeg
    and says so (`looks` in `test_api.py`).
    """
    ffmpeg = shutil.which("ffmpeg")
    assert ffmpeg is not None, (
        "a test that takes real media is marked as needing ffmpeg"
    )
    folder = tmp_path_factory.mktemp("media")
    sources = {
        ".png": [
            "-f",
            "lavfi",
            "-i",
            "testsrc=size=1920x1080:rate=1",
            "-frames:v",
            "1",
        ],
        ".mp4": [
            "-f",
            "lavfi",
            "-i",
            "testsrc=size=640x360:rate=10",
            "-t",
            "2",
            "-pix_fmt",
            "yuv420p",
        ],
        ".wav": ["-f", "lavfi", "-i", "sine=frequency=440:duration=1"],
    }
    made = {}
    for suffix, arguments in sources.items():
        subprocess.run(
            [
                ffmpeg,
                "-nostdin",
                "-loglevel",
                "error",
                "-y",
                *arguments,
                str(folder / f"made{suffix}"),
            ],
            check=True,
        )
        made[suffix] = (folder / f"made{suffix}").read_bytes()
    return made
