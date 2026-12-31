# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""The code-film skill: read for every project, small, naming only what exists, and upstream's text kept as taken.

The skill (`moody/skills/code-film`) is Moody's text over a library taken
from petergpt/cpp-3d-styles (MIT). The library itself is heavy (51 MB of
sources, stills, and an index) and lives only on the workspace, put there by
the Cut Room's image (`addons/modal/cutroom/install.sh codefilm`), because a
turn copies every offered skill's folder: what is held here is that the
folder stays small enough to copy, that every tool and `cutroom codefilm`
verb the text names is one the agent and the script have, that every link
of Moody's own text leads to a file of the folder, that the four upstream
references are byte for byte the ones taken, and that the license goes with
them.
"""

from __future__ import annotations

import ast
import hashlib
import re
from pathlib import Path

from agent_tools import TOOL_NAMES
from definitions import read_skills, skills_directory, skills_for
from service import Catalog

CATALOG = Catalog(Path(__file__).resolve().parent.parent / "catalog.json")
CUTROOM_SCRIPT = Path(__file__).resolve().parents[2] / "addons" / "modal" / "cutroom" / "scripts" / "codefilm.py"
# The catalog's lookup tool, which the styles catalog adds beside this skill (`moody/control/styles.py`)
CATALOG_TOOL = "video_styles"
# The upstream references as taken at commit 839fc738a85513fc7bd14fb36076029e3d6ac89f, by SHA-256
UPSTREAM = {
    "atlas.md": "7cc36e3408cc83bae5bfe2357bbb106d1bbdc15faaacaf53db120552754f7530",
    "motion.md": "c62356db3792020083f0a37affd85953efba52d7eafaa76eb18cd678e7944d44",
    "performance.md": "afabda7b8f0dd2a72478eb4117c79ad2b6c2588e13f78845c5307bb1643c2e6c",
    "printing.md": "6f9a03b1d259decb780c07d6445558755f5601cb99f1a383896c192d030138d6",
}
LICENSE_SHA256 = "a83f1e703e5aeb569f5007e82a9e0d1cbe546911ae983b3b42a5bf20ce06b351"
# What a turn copies of the folder, at most: the text, never the library
FOLDER_BYTES = 200_000


def skill():
    """The code-film skill as the loader reads it."""
    return next(one for one in read_skills(skills_directory()) if one.name == "code-film")


def own_text(folder: Path) -> dict[Path, str]:
    """Moody's own Markdown in the skill's folder, by path: everything but upstream's references."""
    return {
        path: path.read_text()
        for path in sorted(folder.rglob("*.md"))
        if "upstream" not in path.relative_to(folder).parts
    }


def test_the_code_film_skill_is_read_for_every_project():
    skills = read_skills(skills_directory())
    for discipline in CATALOG.disciplines:
        assert "code-film" in [one.name for one in skills_for(skills, CATALOG, discipline)], discipline


def test_the_skill_names_only_tools_the_agent_has_and_the_ones_its_loop_needs():
    body = skill().body
    named = set(re.findall(r"`([a-z]+_[a-z_]+)[`(]", body)) | set(re.findall(r"\b([a-z]+(?:_[a-z]+)*)\(", body))
    tools = set(TOOL_NAMES) | {CATALOG_TOOL}
    used = {"workspace", "ask_user", "update_plan", "preview", "library_keep", "engine_import", "generate_audio"}
    assert used | {CATALOG_TOOL} <= named, (used | {CATALOG_TOOL}) - named
    snake = {name for name in named if "_" in name}
    assert snake <= tools, snake - tools


def test_every_cutroom_codefilm_verb_the_skill_names_is_one_the_script_has():
    manual = ast.get_docstring(ast.parse(CUTROOM_SCRIPT.read_text()))
    verbs = set(re.findall(r"cutroom codefilm (\w+)", manual))
    assert {"find", "show", "code", "extract", "proof", "render"} <= verbs
    folder = skill().directory
    for path, text in own_text(folder).items():
        for verb in re.findall(r"cutroom codefilm (\w+)", text):
            assert verb in verbs, f"{path.name} names `cutroom codefilm {verb}`, which the script does not have"


def test_every_link_of_moodys_own_text_leads_to_a_file_of_the_folder():
    folder = skill().directory
    for path, text in own_text(folder).items():
        for linked in re.findall(r"\]\(((?!https?:)[\w./-]+)(?:#[\w-]*)?\)", text):
            assert (path.parent / linked).is_file(), f"{path.name} links {linked}, which the skill does not carry"


def test_the_upstream_references_and_license_are_upstreams_to_the_byte():
    folder = skill().directory
    taken = {path.name: hashlib.sha256(path.read_bytes()).hexdigest() for path in (folder / "references" / "upstream").iterdir()}
    assert taken == UPSTREAM, "a reference differs from upstream's: take it again, never edit it"
    license_text = (folder / "LICENSE").read_bytes()
    assert hashlib.sha256(license_text).hexdigest() == LICENSE_SHA256
    assert b"MIT License" in license_text and b"petergpt and contributors" in license_text
    header = skill().body.split("-->")[0]
    assert "839fc738a85513fc7bd14fb36076029e3d6ac89f" in header and "films/parkour" in header and "Left out" in header
    assert (folder / "CREDITS.md").is_file()


def test_the_folder_a_turn_copies_holds_the_text_and_never_the_library():
    folder = skill().directory
    files = [path for path in folder.rglob("*") if path.is_file()]
    assert sum(path.stat().st_size for path in files) <= FOLDER_BYTES
    assert {path.suffix for path in files} <= {".md", ""}, "only text: the sources, stills, and index are the workspace's"


def test_the_skill_never_speaks_of_money_and_hands_review_to_no_outside_model():
    flat = " ".join(skill().body.split()).lower().replace("credits.md", "")
    assert not any(word in flat for word in ("credit", "price", "cost", "$")), "a skill never speaks of money"
    assert "gpt-6" not in flat and "astra" not in flat
    assert "never black" in flat and "without captions" in flat
