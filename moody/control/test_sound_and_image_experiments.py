# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""The sound-and-image skill's experiments: pages the agent copies, each standing on the same bench.

The folder travels to the machine with every turn of the agent, so its size is held, and its README is what the agent
picks from, so what it says of each page is held against the page.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

MOODY = Path(__file__).resolve().parent.parent
FOLDER = MOODY / "skills" / "sound-and-image" / "experiments"
BENCH = (FOLDER / "bench.html").read_text()
PAGES = sorted(path for path in FOLDER.glob("*.html") if path.name not in ("bench.html", "starter.html"))
ROWS = {row[0]: row for row in re.findall(r"^\| `([a-z-]+\.html)` \| (.+?) \| ([\d, ]+) \| (.+) \|$", (FOLDER / "README.md").read_text(), re.MULTILINE)}


def own(page: Path) -> str:
    """A page without the bench every page carries."""
    return page.read_text().replace(BENCH, "")


def test_the_readme_has_a_row_for_every_page_and_for_no_other():
    assert len(PAGES) >= 12
    assert set(ROWS) == {page.name for page in PAGES}


@pytest.mark.parametrize("page", PAGES, ids=lambda page: page.stem)
def test_a_page_carries_the_bench_as_it_stands_in_its_file(page: Path):
    assert page.read_text().count(BENCH) == 1


@pytest.mark.parametrize("page", PAGES, ids=lambda page: page.stem)
def test_the_mappings_of_a_row_are_those_the_page_names_and_are_among_the_kits(page: Path):
    told = {int(number) for number in ROWS[page.name][2].split(",")}
    summary = re.search(r"/\*\*\n \* Mappings? [^:.]*[:.]", page.read_text())
    assert summary is not None
    assert {int(number) for number in re.findall(r"(?<![\d.-])\d+(?![\d.]\d)", summary.group())} == told
    known = json.loads((MOODY / "web" / "src" / "soundmap" / "mappings.json").read_text())
    assert told <= {mapping["id"] for mapping in known["mappings"]}


@pytest.mark.parametrize("page", [*PAGES, FOLDER / "starter.html"], ids=lambda page: page.stem)
def test_a_page_asks_only_for_what_the_packer_can_put_inside_it(page: Path):
    asked = re.findall(r"(?:https?:)?//[a-z][\w.-]+\.[a-z]+/[^\s'\")]*", own(page))
    assert all(address.startswith(("https://cdn.jsdelivr.net/npm/", "https://mozilla.org/MPL/")) for address in asked), asked


@pytest.mark.parametrize("page", PAGES, ids=lambda page: page.stem)
def test_a_page_has_a_name_words_for_its_picture_knobs_and_checks(page: Path):
    text = own(page)
    assert re.search(r"<title>[^<]+</title>", text)
    assert re.search(r'<canvas role="(?:img|application)"[^>]* aria-label="[^"]{20,}">', text)
    assert 1 <= len(re.findall(r"\{ label: '", text)) <= 4
    assert "checks(" in text


def test_the_button_is_play_and_all_is_ready_before_it_is_pressed():
    starter = (FOLDER / "starter.html").read_text()
    assert "id: 'play'" in BENCH
    assert '<button id="play"' in starter
    for text in (BENCH, starter):
        assert "const context = new AudioContext();" in text
        pressed = re.search(r"(?:const start = |button\.onclick = )async \(\) => \{.*?\};", text, re.DOTALL)
        assert pressed is not None
        assert "open(" not in pressed.group()
        assert "AudioContext" not in pressed.group()


@pytest.mark.parametrize("page", PAGES, ids=lambda page: page.stem)
def test_a_page_opens_no_speakers_of_its_own_which_seeing_only_would_not_mute(page: Path):
    assert "new AudioContext" not in own(page)


def test_the_readme_names_the_senses_and_the_command_that_saves_a_sound():
    readme = (FOLDER / "README.md").read_text()
    senses = re.search(r"\['(Hear and see)', '(Hear only)', '(See only)'\]", BENCH)
    assert senses is not None
    assert all(f"**{name}**" in readme for name in senses.groups())
    assert "python wav.py page.html sound.wav" in readme


def test_the_starter_is_short_and_stands_on_the_kit_alone():
    text = (FOLDER / "starter.html").read_text()
    assert len(text.splitlines()) < 80
    assert "bench" not in text
    assert 'src="soundmap.js"' in text
    assert "window.seek" in text


def test_the_folder_is_small_enough_to_travel_with_every_turn():
    assert sum(path.stat().st_size for path in FOLDER.rglob("*") if path.is_file()) < 430_000
