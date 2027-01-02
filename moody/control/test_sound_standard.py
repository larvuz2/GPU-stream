# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Everything the agent makes that moves is planned, made, and checked with its sound, as its skills and subagents say.

The rule is written once, in the `studio` skill and its `references/sound.md`,
and each skill whose work moves names it in a line. The agent does what these
texts say, so what is held here is the text: that the rule is reachable from
every such skill, that it leads with the tool every model may use
(`generate_audio`) and not with writing notes, that its calls and commands are
ones the agent has, and that no text of ours lets a silent file pass as
finished or puts the sound on the person. Text taken from upstream is theirs
and is not read here.
"""

from __future__ import annotations

import re
from collections.abc import Iterator

import pytest

import toolbox
from definitions import agents_directory, read_agents, read_skills, skills_directory
from generation import AUDIO_MODELS
from proving import asks_for_plugin
from test_api import PRICE_TALK, assert_calls_fit_the_tools, assert_cutroom_commands_exist

SKILLS = {skill.name: skill for skill in read_skills(skills_directory())}
AGENTS = {agent.name: agent for agent in read_agents(agents_directory())}
# The skills whose work moves or is heard, but for `studio`, which holds the rule
MOVING = (
    "ads", "animated-short", "blender", "blood", "bloodshot", "cards", "cinematic", "code-film", "cutroom", "filmcraft", "games", "hyperframes",
    "motion", "movie", "retina", "shaders", "sound-and-image", "soundcraft", "storytelling", "unreal", "v2", "video", "walkable-worlds",
)
STANDARD = "`studio` skill's `references/sound.md`"
# How the texts ask for a video with no sound: the tools' parameter, and the checks for a missing stream
MUTED = re.compile(r"`?\baudio\b`?\"?\s*[:=]?\s*false\b|--audio absent|--no-audio", re.IGNORECASE)
# The two reasons a video may have for it: the person's words, or a recording it is cut to
REASON = re.compile(r"\basks? for silence\b|\basked for (?:silence|no sound)\b|\bcut to\b|silent_because", re.IGNORECASE)
TUNE = r"(?:tracks?|music|score|songs?)"
# A sentence that has the person bring the music
BROUGHT = re.compile(
    rf"\b{TUNE}\b[^.|]{{0,60}}?\b(?:the person|they) (?:suppl\w+|upload\w*|bring\w*|provide\w*)\b|"
    rf"\b(?:suppl\w+ by the person|\"type\": \"upload\")[^.|]{{0,60}}?\b{TUNE}\b",
    re.IGNORECASE,
)
# What the same passage says instead, for a person who has none
MADE_HERE = re.compile(r"generate_audio|\bmake (?:one|it|a song|something) with (?:me|them)\b", re.IGNORECASE)


def flat(text: str) -> str:
    """A text on one line, so that a phrase is found wherever its lines break."""
    return " ".join(text.split())


def passages(text: str) -> Iterator[str]:
    """A Markdown text's paragraphs, list items, table rows, and blocks of code, each on one line.

    A reason stands beside what it explains: one elsewhere in the file does not
    reach an agent that acts on the one line it read.
    """
    for block in re.split(r"\n\s*\n", text):
        fenced = "```" in block or block.startswith(("{", " "))
        for passage in [block] if fenced else re.split(r"\n(?=\s*(?:[-*]|\d+\.|\|)\s)", block):
            yield flat(passage)


def our_texts() -> dict[str, str]:
    """Every text of ours an agent reads, by its path: each skill with its references, and each subagent's definition."""
    skills = {
        str(path.relative_to(skills_directory())): path.read_text()
        for path in sorted(skills_directory().glob("*/**/*.md"))
        if "upstream" not in path.parts
    }
    definitions = [path for path in sorted(agents_directory().glob("*.md")) if path.name != "README.md"]
    return skills | {f"agents/{path.name}": path.read_text() for path in definitions}


def standard() -> str:
    """The reference that holds the rule in full."""
    return (SKILLS["studio"].directory / "references" / "sound.md").read_text()


@pytest.mark.parametrize("name", MOVING)
def test_every_skill_whose_work_moves_names_the_sound_standard(name):
    home, moved = toolbox.MOVED.get(name, (name, ""))
    text = (SKILLS[home].directory / moved).read_text() if moved else SKILLS[home].body
    assert STANDARD in flat(text)


def test_the_studio_skill_sends_to_its_video_page_which_makes_sound_part_of_the_work_from_the_first_plan():
    studio = SKILLS["studio"]
    assert "(references/sound.md)" in studio.description, "the description says when the standard is read"
    assert "(references/video.md)" in studio.body
    video = flat((studio.directory / "references" / "video.md").read_text())
    assert "**Sound is part of the work from the first plan.**" in video and "[sound.md](sound.md)" in video
    assert "silent only where the person asks for silence in their own words, or as a loop behind something else" in video
    assert "captions go with a voice, never in its place" in video
    assert "never answer with a bare no" in flat(standard()) and "Nothing here waits on the person" in flat(standard())


def test_the_standard_plans_makes_lays_and_measures_every_kind_of_sound_with_what_the_agent_has():
    text = standard()
    for kind in ("Voice", "Music", "Effects", "Ambience"):
        assert f"| **{kind}** |" in text, kind
    assert "never in place of it" in flat(text), "captions go with a voice"
    assert_calls_fit_the_tools(text, {"generate_audio", "workspace"})
    assert_cutroom_commands_exist(text, {"inspect", "listen", "levels", "edit", "sounds"})
    assert "--audio required" in text, "a delivery without a sound stream fails its check"
    assert not re.search(PRICE_TALK, text, re.IGNORECASE)


def test_music_is_described_to_a_model_before_it_is_ever_written_as_notes():
    """The order of the table is the order the agent tries, and some models may not write notes at all."""
    text = standard()
    ways = text[text.index("## Make each part") : text.index("## Lay it and mix it")]
    assert ways.index('`kind: "music"`') < ways.index("note by note"), "the model every agent may use comes first"
    named = AUDIO_MODELS["music"]
    assert named.rpartition("/")[2] == "music-3" and "MiniMax Music 3" in ways, "the model it names is the tool's own"
    soundcraft = SKILLS["soundcraft"].body
    table = soundcraft[soundcraft.index("## Which way to make it") :]
    assert table.index("generate_audio") < table.index("cutroom score")
    assert "Where you may not, describe the same plan to `generate_audio`" in flat(soundcraft)


def test_a_composer_that_may_not_write_notes_still_brings_back_a_piece():
    composer = AGENTS["composer"]
    prompt = flat(composer.prompt)
    assert "generate_audio" in composer.tools and "engine_import" in composer.tools
    assert "## Where you may not write the notes" in composer.prompt and 'kind="music"' in prompt
    assert "Never report back without a piece" in prompt and "It is never the piece itself" not in prompt
    assert "always brings a piece back" in composer.description, "the agent that hands out the work knows it"
    assert "You describe it and the music model makes it" in flat(AGENTS["sound"].prompt)


@pytest.mark.parametrize("path", sorted(our_texts()))
def test_a_text_that_takes_a_videos_sound_away_says_beside_it_what_allows_that(path):
    for passage in passages(our_texts()[path]):
        assert not MUTED.search(passage) or REASON.search(passage), passage


@pytest.mark.parametrize("path", sorted(our_texts()))
def test_no_text_puts_the_sound_on_the_person(path):
    """Nothing waits for a plug-in or a connector of ours, and a track of theirs is an offer beside one we make."""
    text = our_texts()[path]
    assert not asks_for_plugin(text)
    for passage in passages(text):
        assert not BROUGHT.search(passage) or MADE_HERE.search(passage), passage


@pytest.mark.parametrize(
    ("name", "check"),
    [
        ("cinematic", "--audio required"),
        ("cutroom", "--audio required"),
        ("code-film", "never delivered so"),
        ("motion", "`cutroom listen`"),
        ("hyperframes", "it is not finished"),
        ("video", "Deliver the finished video, heard"),
        ("animated-short", "finished once its score is under it"),
        ("movie", "the film is delivered with its score"),
        ("storytelling", "| Feel | Sound |"),
    ],
)
def test_sound_is_among_the_checks_before_a_delivery(name, check):
    home, moved = toolbox.MOVED.get(name, (name, ""))
    assert check in flat((SKILLS[home].directory / moved).read_text() if moved else SKILLS[home].body)


def test_the_review_agent_holds_a_cut_that_lost_its_sound():
    prompt = flat(AGENTS["review"].prompt)
    assert "A cut with no audio stream, a silent one, or captions in place of a planned voice blocks" in prompt
