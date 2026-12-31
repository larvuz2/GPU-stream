# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Which skill a film opens, and how a video for a feed finds its hook.

The film skills are told apart by what they say of themselves and by the length
at which `media_route` hands one to the next, so the words and the number are
held to each other. The reads of what is trending are written out twice, in the
page an opening reads alone and in the reference every other road reads, and
are the same calls, each one the tool takes. Every skill that makes a video from
an idea points at them, holds the tool that makes them, and opens its worked
examples on something that happens.
"""

from __future__ import annotations

import re
from typing import Any

import jsonschema
import pytest

import approaches
import toolbox
from agent import SPECS
from agent_base import OUTPUT_LIMIT
from definitions import read_skills, skills_directory
from media_route import GUIDE_SECONDS, resolve
from test_cinematic_opening import PAGE, whole_calls
from test_api import unmerged

SKILLS = skills_directory()
RADAR = SKILLS / "video" / "references" / "radar.md"
# The most one read of what is trending may spend, in dollars
READ_MOST = 0.01
# The skills that make a video for a feed under rules of their own, and those whose openings read for them
FEED_SKILLS = ("animated-short", "motion")
TREND_SKILLS = ("video", "cinematic", *FEED_SKILLS)
MOTION_STYLES = ("words", "map", "board", "sketch", "chart", "theater", "shadow")
# The latest second an animated short's first beat may end on
FIRST_BEAT_MOST = 5


def description(name: str) -> str:
    """What a skill says of itself, which is all the agent sees of it before it opens one."""
    return next(skill.description for skill in read_skills(SKILLS) if skill.name == name)


def reads(text: str) -> list[dict[str, Any]]:
    """The reads of what is trending a page writes out: the treg calls of its first block that has any."""
    blocks = (whole_calls(block) for block in re.findall(r"```text\n.*?```", unmerged(text), re.S))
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


def page(name: str, reference: str = "") -> str:
    """A skill's body, or one of its references, on one line, so a sentence is found however it wraps.

    A skill that is now a page of another is read where it went.
    """
    home, moved = toolbox.MOVED.get(name, (name, ""))
    inside = f"references/{name}/{reference}.md" if moved else f"references/{reference}.md"
    path = SKILLS / home / (inside if reference else moved or "SKILL.md")
    return " ".join(path.read_text(encoding="utf-8").split())


@pytest.mark.parametrize("name", TREND_SKILLS)
def test_a_skill_told_to_read_what_is_trending_loads_the_tool_that_reads_it(name):
    assert "treg_call" in toolbox.wanted_by("Skill", {"skill": name})


@pytest.mark.parametrize("name", FEED_SKILLS)
def test_an_animation_for_a_feed_pays_at_once_and_takes_its_hook_from_a_trend_it_read(name):
    body = page(name)
    said = page("video") if name in toolbox.MOVED else description(name)
    assert "first three seconds" in said.lower() and "trending" in said
    section = body[body.index("## Made for a feed"):body.index(" ## ", body.index("## Made for a feed") + 1)]
    for target, heading in (("first-seconds.md", "The payoff comes at once"), ("radar.md", "What is trending now, for a hook")):
        assert f"]({target if name in toolbox.MOVED else '../video/references/' + target})" in section and heading in section
        assert f"## {heading}" in (SKILLS / "video" / "references" / target).read_text(encoding="utf-8")
    assert "never say something trends that you did not read" in section
    assert "do not make them again" in section, "one job reads once"
    assert "What is theirs stays theirs" in section and "makes no reads" in section


@pytest.mark.parametrize("way, skill", [("animated-story", "animated-short"), ("motion-graphics", "motion")])
def test_the_ways_to_an_animation_start_from_what_is_trending(way, skill):
    found = next(entry for entry in approaches.approaches() if entry["id"] == way)
    assert found["skill"] == skill and "treg_call" in found["tools"]
    assert "trending" in found["steps"][0] and "own" in found["steps"][0], "and leaves the person's own story alone"


@pytest.mark.parametrize("look", ["painted", "character", "one-take", "action", "ads"])
def test_an_animated_shorts_worked_take_opens_on_a_beat_short_enough_to_pay(look):
    beats = re.findall(r"(?:^| )(\d+)-(\d+) s: ", page("animated-short", look).split("```text")[-1])
    assert beats[0][0] == "0" and int(beats[0][1]) <= FIRST_BEAT_MOST


@pytest.mark.parametrize("style", MOTION_STYLES)
def test_a_motion_styles_story_starts_with_what_its_first_three_seconds_show(style):
    text = page("motion", style)
    first = text[text.index(" 1. **"):text.index(" 2. **")]
    assert "first 3 seconds" in first or "by second 3" in first


@pytest.mark.parametrize("style", ["theater", "shadow"])
def test_a_paper_story_does_not_open_on_the_page_its_first_setting_would_turn(style):
    assert '"transition": "cut"' in page("motion", style).split(" 2. **")[0]
