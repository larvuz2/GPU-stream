# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""The beat-sampling page: reached from every project, naming only what exists, and crediting the method it restates.

The page (`moody/skills/soundcraft/references/beat-sampling.md` and its folder) is written over `cutroom chop`,
`cutroom score`, and the generation tools. What is held here is that every tool
and `cutroom` verb its text names is one the agent and the scripts have, that
its links lead to files of the folder, that the tutorial it restates is
credited with its creator and link, that its JSON examples parse, and that it
never speaks of money.
"""

from __future__ import annotations

import ast
import json
import re
from pathlib import Path

from agent_tools import TOOL_NAMES
from definitions import moved_skills, read_skills, skills_directory, skills_for
from service import Catalog

CATALOG = Catalog(Path(__file__).resolve().parent.parent / "catalog.json")
SCRIPTS = Path(__file__).resolve().parents[2] / "addons" / "modal" / "cutroom" / "scripts"
CREDIT = ("Nobody & The Computer", "https://www.youtube.com/watch?v=6a_1vLkNc7g")


def page() -> Path:
    """The page soundcraft keeps the method on; its folder of the same name holds the rest."""
    return skills_directory() / "soundcraft" / "references" / "beat-sampling.md"


def texts() -> dict[Path, str]:
    """The method's Markdown files, by path."""
    return {path: path.read_text() for path in [page(), *sorted(page().with_suffix("").rglob("*.md"))]}


def test_the_old_name_opens_the_page_for_every_discipline():
    skills = read_skills(skills_directory())
    for discipline in CATALOG.disciplines:
        offered = skills_for(skills, CATALOG, discipline)
        assert "beat-sampling" in [one.name for one in moved_skills(offered)], discipline


def test_every_tool_the_skill_calls_is_one_the_agent_has():
    named = {name for text in texts().values() for name in re.findall(r"\b([a-z]+(?:_[a-z]+)+)\(", text)}
    assert {"generate_audio", "audio_stems", "engine_import", "show_ui"} <= named
    assert named <= set(TOOL_NAMES), named - set(TOOL_NAMES)


def test_every_cutroom_command_the_skill_names_is_one_the_scripts_have():
    manual = ast.get_docstring(ast.parse((SCRIPTS / "chop.py").read_text()))
    assert manual
    verbs = set(re.findall(r"cutroom chop (\w+)", manual))
    used = set()
    for text in texts().values():
        used |= set(re.findall(r"cutroom chop (\w+)", text))
        for command in re.findall(r"cutroom (\w+)", text):
            assert (SCRIPTS / f"{command}.py").is_file(), command
    assert used == verbs, used ^ verbs


def test_every_link_leads_to_a_file_of_the_folder_and_the_json_parses():
    for path, text in texts().items():
        for linked in re.findall(r"\]\(((?!https?:)[\w./-]+)(?:#[\w-]*)?\)", text):
            assert (path.parent / linked).is_file(), f"{path.name} links {linked}"
        for block in re.findall(r"```json\n(.*?)```", text, re.S):
            json.loads(block)


def test_the_method_is_credited_and_the_skill_never_speaks_of_money():
    credits = (page().with_suffix("") / "CREDITS.md").read_text()
    for part in CREDIT:
        assert part in credits and part in page().read_text()
    for path, text in texts().items():
        assert not re.search(r"\b(costs?|price[ds]?|budgets?|credits? balance|dollars?)\b|\$\d", text, re.I), path.name
