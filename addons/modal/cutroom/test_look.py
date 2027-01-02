# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Tests of `look`, which shows a web page as a laptop and a phone show it.

Each opens a small page in a real Chrome and reads the answer and the picture.
They need a Python with Playwright and a Chrome, and are skipped, saying
which, where a machine has neither. Run with `pytest addons/modal/cutroom`.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest

pytest.importorskip("numpy", reason="listen, whose page this opens, needs NumPy")
Image = pytest.importorskip("PIL.Image", reason="look lays its picture out with Pillow")

from test_listen import chrome_missing  # noqa: E402

SCRIPT = Path(__file__).resolve().parent / "scripts" / "look.py"
PAGE = "<style>body{background:#035;color:#fff}</style><h1>Open water</h1><button id=go>Dive</button>"


@pytest.fixture
def looked(tmp_path: Path) -> Any:
    """Looks at a page made of this markup, and gives how the look ended."""
    if why := chrome_missing():
        pytest.skip(why)

    def opened(markup: str, *args: str, page: str = "page.html") -> subprocess.CompletedProcess[str]:
        (tmp_path / "page.html").write_text(markup, encoding="utf-8")
        return subprocess.run(
            [sys.executable, str(SCRIPT), page, "--after", "0.2", *args], cwd=tmp_path, capture_output=True, text=True, check=False
        )

    return opened


def test_a_page_is_shown_on_a_laptop_and_a_phone_in_one_picture(looked: Any, tmp_path: Path) -> None:
    done = looked(PAGE)
    assert done.returncode == 0 and "OK: no errors" in done.stdout, done.stdout + done.stderr
    with Image.open(tmp_path / "page-look.png") as picture:
        width, height = picture.size
        laptop, phone = picture.getpixel((width // 3, height // 2)), picture.getpixel((width - 60, height // 2))
    assert width > 2 * height and laptop == phone == (0, 51, 85)


def test_each_press_adds_a_picture_of_what_it_opened(looked: Any, tmp_path: Path) -> None:
    done = looked(PAGE + "<script>go.onclick = () => document.body.style.background = '#fff';</script>", "--click", "#go", "--out", "after.png")
    assert done.returncode == 0, done.stdout + done.stderr
    with Image.open(tmp_path / "after.png") as picture:
        middle = [picture.getpixel((at, picture.height // 2)) for at in range(0, picture.width, 40)]
    assert {(0, 51, 85), (255, 255, 255)} <= set(middle)


def test_a_place_in_the_page_can_be_pressed_where_there_is_nothing_to_name(looked: Any) -> None:
    done = looked(PAGE + "<script>onclick = (e) => { if (Math.abs(e.clientX / innerWidth - .5) < .02) throw new Error('pressed the middle'); };</script>", "--click", "0.5,0.5")
    assert done.returncode == 1 and "pressed the middle" in done.stdout


def test_a_page_file_may_carry_a_query_that_the_page_reads(looked: Any, tmp_path: Path) -> None:
    (tmp_path / "asked.html").write_text(PAGE + "<script>document.body.style.background = new URLSearchParams(location.search).get('paint') ?? '#035';</script>", encoding="utf-8")
    done = looked(PAGE, page="asked.html?paint=white&wait=1")
    assert done.returncode == 0, done.stdout + done.stderr
    with Image.open(tmp_path / "asked-look.png") as picture:
        assert picture.getpixel((picture.width // 3, picture.height // 2)) == (255, 255, 255)
    assert "ERROR: absent.html is not there." in looked(PAGE, page="absent.html?paint=white").stderr


def test_an_error_and_a_blank_page_are_not_fit_to_show(looked: Any) -> None:
    broken = looked(PAGE + "<script>tank.fill();</script>")
    assert broken.returncode == 1 and "tank is not defined" in broken.stdout
    blank = looked("<canvas></canvas>")
    assert blank.returncode == 1 and "one flat color on the laptop and the phone" in blank.stdout


def test_what_a_published_page_may_not_load_is_named(looked: Any) -> None:
    done = looked(PAGE + '<img src="https://example.com/fish.png">')
    assert "example.com/fish.png" in done.stdout


def test_what_runs_off_the_phone_is_named(looked: Any) -> None:
    done = looked(PAGE + '<div style="width:900px"><button id=wide style="margin-left:350px">Start the pump</button></div>')
    assert "wider than the screen" in done.stdout and "button#wide" in done.stdout


def test_a_button_that_is_not_there_is_an_error_that_lists_the_ones_that_are(looked: Any) -> None:
    done = looked(PAGE, "--click", "#start")
    assert done.returncode == 1 and 'button#go "Dive"' in done.stdout
