# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""`moody-sound film`: each frame of the page is the one of its second, without its Play button, over the film's frame of that second."""

from __future__ import annotations

import importlib.util
import shutil
from fractions import Fraction
from pathlib import Path

import pytest

pytest.importorskip("numpy", reason="the commands work with NumPy")
pytest.importorskip("cv2", reason="pictures are written with OpenCV")

import numpy as np

from moody_sound import cli, media

WIDTH, HEIGHT, FPS, FRAMES = 160, 90, 24, 20
PAGE = """<!doctype html><style>body { margin: 0 }
  #solid { position: fixed; inset: 0 50%% 50%% 0 } #half { position: fixed; inset: 50%% 50%% 0 0; background: rgb(255 255 255 / 0.5) }</style>
<div id="solid"></div><div id="half"></div><button id="play" style="position: fixed; inset: 0; display: block">Play</button>
<script>%s = async (%s) => { await new Promise((done) => setTimeout(done, 5)); solid.style.background = `rgb(${Math.round((%s) * 10)} 0 0)`; };</script>"""

pytestmark = pytest.mark.skipif(
    importlib.util.find_spec("playwright") is None or not any(map(shutil.which, ("google-chrome", "chromium", "chrome"))), reason="needs Chrome and Playwright"
)


def level(n: int) -> int:
    """The gray of the film's frame `n`."""
    return 20 + 8 * n


@pytest.fixture
def film(tmp_path: Path) -> Path:
    """A film of plain grays, one for each frame, with a second of sound."""
    media.write_sound(tmp_path / "tone.wav", np.full((2, media.RATE), 0.1, np.float32))
    with media.VideoWriter(tmp_path / "film.mp4", (WIDTH, HEIGHT), Fraction(FPS), tmp_path / "tone.wav", FRAMES / FPS) as out:
        for n in range(FRAMES):
            out.write(np.full((HEIGHT, WIDTH, 3), level(n), np.uint8))
    return tmp_path / "film.mp4"


@pytest.mark.parametrize("driven", [("window.seek", "t", f"t * {FPS}"), ("window.frame", "n, fps", "n")])
def test_a_page_is_laid_over_the_frame_of_its_own_second(film: Path, driven: tuple[str, str, str]) -> None:
    page = film.with_name("page one.html")
    page.write_text(PAGE % driven)
    out = film.with_name("out.mp4")
    assert cli.main(["film", str(page), str(out), "--over", str(film)]) == 0
    made = media.open_video(out)
    assert (made.width, made.height, made.fps, made.frames, made.sound) == (WIDTH, HEIGHT, FPS, FRAMES, True)
    for n, picture in enumerate(made_frame.astype(int) for made_frame in media.frames_of(made)):
        assert picture[40, 120] == pytest.approx([level(n)] * 3, abs=4), f"the film alone, frame {n}"
        assert picture[20, 40] == pytest.approx([10 * n, 0, 0], abs=12), f"the page's own ground, frame {n}"
        assert picture[70, 40] == pytest.approx([(255 + level(n)) / 2] * 3, abs=4), f"half of each, frame {n}"


def test_pictures_are_taken_at_the_seconds_asked_for(film: Path) -> None:
    page = film.with_name("page.html")
    page.write_text(PAGE % ("window.seek", "t", f"t * {FPS}"))
    assert cli.main(["film", str(page), str(film.with_name("still.png")), "--over", str(film), "--at", "0.25,0.5"]) == 0
    for at in (0.25, 0.5):
        picture = media.read_picture(film.with_name(f"still-{at:.2f}.png")) * 255
        assert picture[40, 120] == pytest.approx([level(round(at * FPS))] * 3, abs=4)
        assert picture[20, 40] == pytest.approx([10 * round(at * FPS), 0, 0], abs=2)


def test_a_page_with_nothing_to_drive_it_by_is_refused(film: Path, capsys: pytest.CaptureFixture[str]) -> None:
    page = film.with_name("page.html")
    page.write_text("<p>still</p><script>(async () => { nothing.there(); })()</script>")
    assert cli.main(["film", str(page), str(film.with_name("out.mp4")), "--over", str(film)]) == 1
    said = capsys.readouterr().err
    assert "window.seek" in said and "nothing is not defined" in said


def test_a_page_that_breaks_while_it_draws_says_on_what_and_when(film: Path, capsys: pytest.CaptureFixture[str]) -> None:
    page = film.with_name("page.html")
    page.write_text("<script>window.seek = async (t) => { if (t > 0.1) nothing.there(); };</script>")
    assert cli.main(["film", str(page), str(film.with_name("out.mp4")), "--over", str(film)]) == 1
    assert "it broke at 0.12 s: ReferenceError: nothing is not defined" in capsys.readouterr().err
