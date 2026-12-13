# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""The shaders skill's studies: every one a shader the check takes as it stands, each listed once, each carrying its notice.

The studies (`moody/skills/shaders/studies`) are adapted from an MIT-licensed
collection by `studies/adapt.py`; the agent finds them through
`references/studies.md` and starts a shader from one. A change to the skill's
library or to the check's rules can break a study the agent would start from,
so every study is checked here against the real skill, as the agent's
`shader_check` would.
"""

from __future__ import annotations

import re
import shutil

import pytest

import shaders
from definitions import skills_directory

STUDIES = skills_directory() / "shaders" / "studies"
CATALOG = skills_directory() / "shaders" / "references" / "studies.md"


def study_files() -> list[str]:
    """Every study's path under `studies/`, as the catalog names it."""
    return sorted(path.relative_to(STUDIES).as_posix() for path in STUDIES.glob("*/*.glsl"))


def test_the_catalog_lists_every_study_once_and_each_study_keeps_its_notice():
    files = study_files()
    listed = re.findall(r"`studies/([\w/.-]+\.glsl)`", CATALOG.read_text())
    assert files, "the skill carries studies"
    assert sorted(listed) == files, "the catalog lists each study in the folder once, and nothing else"
    assert (STUDIES / "LICENSE").read_text().startswith("MIT License")
    for name in files:
        head = (STUDIES / name).read_text().split("\n", 3)
        assert "gokayfem/glsl-studies at commit" in head[1] and "MIT License" in head[2], f"{name} names its source and license"


@pytest.mark.skipif(shutil.which("glslangValidator") is None, reason="glslang, which compiles a shader, is not installed here")
@pytest.mark.parametrize("name", study_files())
def test_a_study_passes_the_check_as_it_stands(name: str):
    checked = shaders.check((STUDIES / name).read_text())
    assert len(re.findall(r"\bvoid\s+mainImage\s*\(", checked.bundled)) == 1
