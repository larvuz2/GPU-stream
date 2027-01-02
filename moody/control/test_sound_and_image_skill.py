# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""The `sound-and-image` skill, and what every other text says of its tools.

An agent runs a command as a text writes it, so each `moody-sound` command in
a text of ours is held to the command line of the program itself, and each
name it gives (a look, a target, a library, a sound or a chain of the Score
Room) to the file that has it. The sources are read, not run: the program's
own libraries are on the machines alone.
"""

from __future__ import annotations

import json
import re
import shlex
from collections.abc import Iterator
from functools import lru_cache
from pathlib import Path

import pytest

from agent import TOOLS
from definitions import UNLISTED_GUIDES, deployed_skills, read_agents, read_skills, agents_directory, skills_directory
from test_api import PRICE_TALK, assert_cutroom_commands_exist
from test_scoreroom import PROGRAM_COMMANDS, named_in, page_commands
from test_sound_standard import our_texts

REPOSITORY = Path(__file__).resolve().parents[2]
FOLDER = skills_directory() / "sound-and-image"
REFERENCES = sorted((FOLDER / "references").glob("*.md"))
OURS = {path.name: path.read_text() for path in [FOLDER / "SKILL.md", *REFERENCES]}
PROGRAM = REPOSITORY / "addons" / "modal" / "sound" / "moody_sound"
KIT = REPOSITORY / "moody" / "web" / "src" / "soundmap"
ROOM = REPOSITORY / "moody" / "web" / "src" / "engines" / "scoreroom"
# The skills that make a picture or a sound, and say where the two meet
POINTING = (
    "blender", "cinematic", "code-film", "cutroom", "filmcraft", "games", "hyperframes", "motion", "scoreroom", "shaders", "soundcraft",
    "studio", "unreal", "video",
)
POINTING_AGENTS = ("builder", "composer", "maker")


def looks() -> set[str]:
    """The names of the ready-made looks: the kit's, and those of `react` alone."""
    own = (PROGRAM / "react.py").read_text().split("\nLOOKS", 1)[1].split("\n}", 1)[0]
    return {look["name"] for look in json.loads((KIT / "presets.json").read_text())["looks"]} | set(re.findall(r'^    "([a-z-]+)": \{', own, re.MULTILINE))


@lru_cache
def film_sounds(recorded: bool = True) -> set[str]:
    """The identifiers of the Score Room's cinematic sounds: those it makes itself, and the `recorded` ones of its bank."""
    families = {family["id"] for family in json.loads((ROOM / "sounds" / "families.json").read_text())}
    read = [json.loads(path.read_text()) for path in (ROOM / "sounds").glob("*.json") if recorded or path.name != "bank.json"]
    return {entry["id"] for entries in read if isinstance(entries, list) for entry in entries if entry.get("family") in families}


def chains() -> set[str]:
    """The identifiers of the Score Room's chains of effects."""
    return {chain["id"] for chain in json.loads((ROOM / "chains.json").read_text())}


@lru_cache
def options_of(command: str) -> frozenset[str] | None:
    """The options a `moody-sound` command takes, as its source adds them, or None for a command there is not."""
    source = PROGRAM / "commands" / f"{command}.py"
    if command.startswith("_") or not source.is_file():
        return None
    # What several commands take is added by one helper (`moody_sound.libraries.words`), which each of them calls
    shared = (PROGRAM / "libraries" / "words.py").read_text() if "automat" in source.read_text() else ""
    return frozenset(re.findall(r'add_argument\(\s*"(--[a-z-]+)"', source.read_text() + shared)) | {"--help"}


def commands_in(text: str) -> Iterator[list[str]]:
    """Each `moody-sound` command line a text writes, in a block or in a sentence, as words."""
    blocks = re.findall(r"```[a-z]*\n(.*?)```", text, re.DOTALL)
    spans = re.findall(r"`([^`]+)`", re.sub(r"```.*?```", "", text, flags=re.DOTALL))
    lines = [line for block in blocks for line in block.replace("\\\n", " ").splitlines()]
    for line in [*lines, *(" ".join(span.split()) for span in spans)]:
        if sent := re.search(r'command="((?:\\.|[^"\\])*)"', line):
            line = sent[1].replace('\\"', '"')
        for start in re.finditer(r"(?<![\w/-])moody-sound (?=[a-z])", line):
            lexer = shlex.shlex(line[start.end():], posix=True, punctuation_chars="|&;<>")
            lexer.whitespace_split = True
            words: list[str] = []
            for word in lexer:
                if set(word) <= set("|&;<>"):
                    break
                words.append(word)
            yield words


def every_command() -> list[tuple[str, list[str]]]:
    """Each `moody-sound` command of every text of ours, with the text's path."""
    return [(name, words) for name, text in our_texts().items() for words in commands_in(text)]


def after(words: list[str], option: str) -> list[str]:
    """What a command line gives an option."""
    return [words[place + 1] for place, word in enumerate(words[:-1]) if word == option]


def test_the_skill_is_offered_and_listed_in_every_discipline():
    skill = next(skill for skill in deployed_skills() if skill.name == "sound-and-image")
    assert skill.disciplines == {"all"}
    assert "sound-and-image" not in UNLISTED_GUIDES


def test_every_reference_is_linked_where_it_says_when_to_open_it():
    body = OURS["SKILL.md"]
    for reference in REFERENCES:
        assert re.search(rf"^\| \[[^\]]+\]\(references/{re.escape(reference.name)}\) \| .{{20,}}\|$", body, re.MULTILINE), reference.name


def test_every_link_of_the_skill_leads_to_a_file_or_a_heading_of_its_own():
    for name, text in OURS.items():
        home = FOLDER if name == "SKILL.md" else FOLDER / "references"
        for target, heading in re.findall(r"\]\((?!https?:)([^)#]*)(?:#([^)]*))?\)", text):
            file = (home / target).resolve() if target else home / name
            assert file.is_relative_to(FOLDER) and file.exists(), (name, target)
            headings = {re.sub(r"[^a-z0-9 -]", "", line.lower()).strip().replace(" ", "-") for line in re.findall(r"^#+ (.+)$", OURS.get(file.name, ""), re.MULTILINE)}
            assert not heading or heading in headings, (name, target, heading)


def test_every_command_of_the_program_a_text_names_exists_with_the_options_it_is_given():
    written = every_command()
    assert len(written) > 60, "the check reads the texts"
    for name, words in written:
        options = options_of(words[0]) if words else None
        assert options is not None, f"{name}: moody-sound {' '.join(words)}"
        given = {word.split("=")[0] for word in words if re.match(r"--[a-z]", word)}
        # `apply` takes a mapping's own knobs besides, under names its source makes
        if words[0] != "apply":
            assert given <= options, f"{name}: moody-sound {words[0]} has not {sorted(given - options)}"


def test_every_look_and_target_a_command_names_is_there():
    named, targets = looks(), {path.stem for path in (PROGRAM / "bake").glob("[a-z]*.py")}
    for name, words in every_command():
        wrong = [look for look in after(words, "--preset") if look not in named and look.isascii() and look.islower()]
        assert not wrong, (name, wrong)
        if words[0] == "bake":
            assert all(target in targets for target in after(words, "--to") if target.islower()), (name, words)


def test_every_library_a_command_asks_for_is_there():
    known = set(re.findall(r'^    Library\(\n        "([a-z0-9-]+)"', (PROGRAM / "libraries" / "catalog.py").read_text(), re.MULTILINE))
    asked = {words[1] for _, words in every_command() if words[0] == "libraries" and len(words) > 1 and words[1].islower()}
    assert known and asked <= known
    told = set(re.findall(r"^\| `([a-z0-9-]+)`", OURS["libraries.md"].split("\n## ")[1], re.MULTILINE))
    assert told == known, "the page has a row for each library, and for no other"


@pytest.mark.parametrize("folder", ("sound-and-image", "scoreroom"))
def test_every_sound_chain_and_command_of_the_score_room_is_there(folder: str):
    for path in sorted((skills_directory() / folder).rglob("*.md")):
        text = path.read_text()
        assert named_in(text) <= PROGRAM_COMMANDS | page_commands(), path.name
        calls = re.findall(r'engine_call\(\w+, "([a-z_.]+)"', text, re.IGNORECASE)
        assert set(calls) <= PROGRAM_COMMANDS | page_commands(), path.name
        for call, name in re.findall(r'(sound\.add|chain\.add)"?,? \{"id": "([^"]+)"', text):
            assert name in (film_sounds() if call == "sound.add" else chains()), (path.name, name)


def test_the_sets_of_sounds_and_the_numbers_said_are_those_there_are():
    said = re.search(r"There are (\d+) sounds and (\d+) palettes", OURS["sounds.md"])
    palettes = {palette["id"] for palette in json.loads((ROOM / "sounds" / "palettes.json").read_text())}
    assert said and (int(said[1]), int(said[2])) == (len(film_sounds(recorded=False)), len(palettes))
    folder = skills_directory() / "scoreroom" / "references"
    guide = (folder / "palettes.md").read_text()
    assert set(re.findall(r"`([a-z-]+)`", guide.split("The sets:")[1].split("Take four")[0])) == palettes
    commands = (folder / "commands.md").read_text()
    assert f"{len(film_sounds(recorded=False))} sounds" in commands and f"{len(chains())} chains" in commands


def test_every_experiment_the_skill_names_is_a_page_of_its_folder():
    pages = {path.name for path in (FOLDER / "experiments").glob("*.html")}
    named = {page for text in OURS.values() for page in re.findall(r"experiments/([a-z-]+\.html)", text)}
    assert named and named <= pages


@pytest.mark.parametrize("name", OURS)
def test_a_text_of_the_skill_says_no_prices_and_calls_only_tools_there_are(name: str):
    text = OURS[name]
    assert not re.search(PRICE_TALK, text, re.IGNORECASE)
    tools = {tool["name"] for tool in TOOLS}
    for block in re.findall(r"```text\n(.*?)```", text, re.DOTALL):
        assert set(re.findall(r"^([a-z_]+)\(", block, re.MULTILINE)) <= tools, name
    assert_cutroom_commands_exist(text)


@pytest.mark.parametrize("name", POINTING)
def test_a_skill_that_makes_sound_or_picture_says_where_the_two_meet(name: str):
    texts = [path.read_text() for path in (skills_directory() / name).rglob("*.md")]
    assert any("`sound-and-image`" in " ".join(text.split()) for text in texts)


def test_the_subagents_that_make_sound_or_picture_have_the_skill():
    agents = {agent.name: agent for agent in read_agents(agents_directory())}
    offered = {skill.name for skill in read_skills(skills_directory())}
    for name in POINTING_AGENTS:
        assert "sound-and-image" in agents[name].skills and set(agents[name].skills) <= offered, name
