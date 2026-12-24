# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""The previs-film skill is offered to every project and names only what exists."""

from __future__ import annotations

import re
from pathlib import Path

import guide_plan
from agent import TOOLS
from definitions import read_skills, skills_directory, skills_for
from test_api import CATALOG

SKILLS = Path(__file__).resolve().parent.parent / "skills"
FOLDER = SKILLS / "previs-film"
SCRIPTS = SKILLS.parents[1] / "addons" / "modal" / "cutroom" / "scripts"
TEXT = "\n".join(path.read_text(encoding="utf-8") for path in sorted(FOLDER.rglob("*.md")))


def test_the_skill_is_read_for_every_discipline_and_says_when_it_applies() -> None:
    skills = read_skills(skills_directory())
    skill = next(one for one in skills if one.name == "previs-film")
    for words in ("30-second film scene", "control of the camera", "previs", "animatic", "block it out first"):
        assert words in skill.description
    assert all("previs-film" in [one.name for one in skills_for(skills, CATALOG, discipline)]
               for discipline in CATALOG.disciplines)


def test_every_tool_and_command_it_names_exists_and_every_link_stays_in_its_folder() -> None:
    names = {tool["name"] for tool in TOOLS}
    called = set(re.findall(r"`([a-z]+(?:_[a-z]+)+)\(", TEXT))
    assert called and called <= names
    assert {"cinematic_guide", "show_take", "scene_look", "generate_image", "generate_video"} <= names
    assert all((SCRIPTS / f"{command}.py").is_file() for command in re.findall(r"`?cutroom ([a-z]+) ", TEXT) if command != "guide")
    for path in FOLDER.rglob("*.md"):
        for link in re.findall(r"\]\((?!https?://)([^)]+)\)", path.read_text(encoding="utf-8")):
            assert (path.parent / link).resolve().is_relative_to(FOLDER) and (path.parent / link).is_file(), link


def test_the_plan_it_shows_is_one_the_renderer_takes_and_its_lists_are_the_whole_lists() -> None:
    draft = (FOLDER / "references" / "draft.md").read_text(encoding="utf-8")
    (example,) = re.findall(r"```json\n(.*?)```", draft, re.S)
    assert guide_plan.loads(example)["shots"]
    for field, words in (("shape", guide_plan.SHAPES), ("pose", guide_plan.POSES)):
        (listed,) = re.findall(rf"`{field}` is ([^.`]+)\.", draft)
        assert set(re.findall(r"\w+", listed)) - {"or"} == set(words)


def test_it_credits_its_source_and_never_talks_about_money() -> None:
    credits = (FOLDER / "CREDITS.md").read_text(encoding="utf-8")
    assert "8DVWyRjdcXA" in credits and "LABS" in credits and "2026-12-23" in credits
    assert not re.search(r"\b(cost|price|credits? (?:go|balance)|budget|cheap)", (FOLDER / "SKILL.md").read_text(encoding="utf-8"), re.I)
