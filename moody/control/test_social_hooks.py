# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Which skill a film opens, and how a video for a feed finds its hook.

The film skills are told apart by what they say of themselves and by the length
at which `media_route` hands one to the next, so the words and the number are
held to each other. The reads of what is trending are written out twice, in the
page an opening reads alone and in the reference every other road reads, and
are the same calls, each one the tool takes.
"""

from __future__ import annotations

import re
from typing import Any

import jsonschema
import pytest

import approaches
from agent import OUTPUT_LIMIT, SPECS
from definitions import read_skills, skills_directory
from media_route import GUIDE_SECONDS, resolve
from test_cinematic_opening import PAGE, whole_calls

SKILLS = skills_directory()
RADAR = SKILLS / "video" / "references" / "radar.md"
# The most one read of what is trending may spend, in dollars
READ_MOST = 0.01


def description(name: str) -> str:
    """What a skill says of itself, which is all the agent sees of it before it opens one."""
    return next(skill.description for skill in read_skills(SKILLS) if skill.name == name)


def reads(text: str) -> list[dict[str, Any]]:
    """The reads of what is trending a page writes out: the treg calls of its first block that has any."""
    blocks = (whole_calls(block) for block in re.findall(r"```text\n.*?```", text, re.S))
    return next([arguments for _, arguments in calls] for calls in blocks if any(tool == "treg_call" for tool, _ in calls))


def test_three_minutes_divide_the_film_skills_in_their_words_and_in_the_router():
    assert GUIDE_SECONDS == 180
    assert "a film over three minutes" in description("movie") and "over a minute" not in description("movie")
    assert "up to three minutes" in description("cinematic")
    assert resolve("film", seconds=150, on_camera=True, developed=True)["skill"] == "cinematic"
    assert resolve("film", seconds=200, on_camera=True, developed=True)["skill"] == "movie"


def test_the_3d_draft_opens_only_for_someone_who_asks_for_the_camera_or_a_draft():
    said = description("previs-film")
    assert "Open it only when" in said and "30-second film scene" not in said
    assert approaches.answer("make me a 30-second film scene like that film I love")["approach"]["skill"] == "cinematic"


def test_the_reads_of_what_is_trending_are_the_same_calls_on_both_pages_and_the_tool_takes_them():
    opening, radar = (reads(path.read_text(encoding="utf-8")) for path in (PAGE, RADAR))
    assert opening == radar and len(opening) == 2
    schema = SPECS["treg_call"]["input_schema"]
    for call in opening:
        jsonschema.Draft202012Validator(schema).validate(call)
        assert call["max_usd"] <= READ_MOST and "save_to" not in call
    (search,) = (call["input"] for call in opening if "query" in call["input"])
    assert search["datePosted"] <= 7 and search["max_items"] * 1000 < OUTPUT_LIMIT, "recent, and read whole"
    assert {"views", "createdUtc"} <= set(search["fields"].split(",")), "enough to rank by views an hour"


def test_an_opening_reads_what_is_trending_before_its_cards_and_never_invents_a_trend():
    text = " ".join(PAGE.read_text(encoding="utf-8").split())
    assert text.index("What is trending comes first") < text.index("**The brief card**")
    assert "never say that something trends unless you read it" in text
    assert "read what is trending" in resolve("film", seconds=45)["check"]


@pytest.mark.parametrize("request_words, way", [
    ("make me a social media video about coffee", "social-story"),
    ("a TikTok about my bakery", "social-story"),
    ("haz un video para redes sobre mi panadería", "social-story"),
    ("an instagram ad for my coffee", "commercial"),
    ("a tiktok ad for my coffee", "commercial"),
    ("make clips for TikTok from my stream", "vertical-clips"),
    ("a soap for TikTok with the same characters", "vertical-episodes"),
])
def test_a_post_is_a_story_an_ad_is_an_ad_and_footage_is_cut(request_words, way):
    assert approaches.answer(request_words)["approach"]["id"] == way
