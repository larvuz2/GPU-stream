# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Size limits on what the agent reads before it does anything, so that it cannot grow back unnoticed.

A turn carries the system prompt and every listed guide's description, and most
projects open the studio guide, so each has a ceiling a little above its size.
Raising one is a decision to make the agent read more on every turn.
"""

from __future__ import annotations

from agent import system_prompt
from definitions import deployed_skills, skills_directory
from test_api import CATALOG

# The system prompt of each discipline, without memory
PROMPT_CHARACTERS = 7000
# What the account's memory adds to it
MEMORY_CHARACTERS = 2200
# The studio guide's body
STUDIO_CHARACTERS = 15000
# One listed guide's description, and all of them together
DESCRIPTION_CHARACTERS = 350
LISTING_CHARACTERS = 9000
# The guides of Moody's own that are listed; upstream's are overlaid, not written here
LISTED_GUIDES = 25


def prompt(discipline: str, remembers: bool = False) -> str:
    """A discipline's system prompt as a turn builds it, with every guide offered and both machine tiers."""
    project = {"id": "p", "discipline": discipline, "format": ""}
    names = [skill.name for skill in deployed_skills()]
    return system_prompt(CATALOG, project, frozenset({"cpu", "gpu"}), names, remembers=remembers)


def test_the_system_prompt_of_every_discipline_stays_within_its_budget():
    for discipline in ("", *CATALOG.disciplines):
        alone = len(prompt(discipline))
        assert alone <= PROMPT_CHARACTERS, discipline
        assert len(prompt(discipline, remembers=True)) - alone <= MEMORY_CHARACTERS, discipline


def test_the_studio_guide_stays_within_its_budget():
    (studio,) = (skill for skill in deployed_skills() if skill.name == "studio")
    assert len(studio.body) <= STUDIO_CHARACTERS


def test_the_listed_guides_stay_few_and_their_descriptions_short():
    listed = [skill for skill in deployed_skills() if skill.listed]
    for skill in listed:
        assert len(skill.description) <= DESCRIPTION_CHARACTERS, skill.name
    assert sum(len(skill.description) for skill in listed) <= LISTING_CHARACTERS
    assert len([skill for skill in listed if skill.directory.parent == skills_directory()]) <= LISTED_GUIDES
