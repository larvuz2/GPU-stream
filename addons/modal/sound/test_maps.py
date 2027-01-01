# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""`moody-sound maps`: a mapping is found by its number, its name, and a word, and the kit's own file reads as it is."""

from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

pytest.importorskip("numpy", reason="the commands measure with NumPy")

import twin
from moody_sound import cli, lanes
from moody_sound.operations import OPERATIONS

FAMILIES = [{"slug": "time", "title": "Time", "first": 1, "last": 2}, {"slug": "space", "title": "Space", "first": 3, "last": 3}]


def row(number: int, slug: str, sound: str, picture: str, family: str = "time") -> dict:
    """A mapping of the kit's shape."""
    return {
        "id": number, "slug": slug, "family": family, "sound": sound, "picture": picture, "match": "same", "axis": "time",
        "soundDoes": f"What {sound} does.", "pictureDoes": f"What {picture} does.", "formula": "y = x", "when": "Often.", "breaks": "At the edge.",
        "knobs": [{"name": "amount", "typical": "0.5", "does": "How much."}], "use": {"js": "SoundMap.maps.x()"}, "fn": "x",
    }


ROWS = [row(1, "feedback-echo", "delay with feedback", "ghost frames"), row(2, "gate", "noise gate", "black level"), row(3, "reverb", "reverb", "bloom, an echo of light", "space")]
LOOK = {"name": "pulse", "title": "Pulse", "about": "The title swells.", "suits": "Any beat.", "needs": ["kick"], "flashes": False, "lanes": [{"drives": "scale", "about": "the title", "map": {"from": "kick", "to": [1, 1.1]}}]}


@pytest.fixture
def ask(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]):
    """Asks the command, with three mappings and a look in the kit."""
    (tmp_path / "mappings.json").write_text(json.dumps({"format": "moody.mappings/1", "families": FAMILIES, "mappings": ROWS}), encoding="utf-8")
    (tmp_path / "presets.json").write_text(json.dumps({"format": "moody.looks/1", "looks": [LOOK]}), encoding="utf-8")
    monkeypatch.setenv("MOODY_SOUND_WEB", str(tmp_path))

    def run(*words: str, status: int = 0) -> str:
        assert cli.main(["maps", *words]) == status
        said = capsys.readouterr()
        return said.out if status == 0 else said.err

    return run


def test_a_number_and_a_name_give_the_whole_of_one(ask) -> None:
    for word in ("1", "feedback-echo"):
        said = ask(word)
        for part in ("1 feedback-echo", "y = x", "amount: 0.5", "At the edge.", "SoundMap.maps.x()"):
            assert part in said


def test_a_word_ranks_a_name_over_a_mention(ask) -> None:
    said = ask("echo")
    assert said.index("feedback-echo") < said.index("3 reverb")
    assert "gate" not in said


def test_a_family_and_the_look_are_listed(ask) -> None:
    assert re.findall(r"^ ?(\d)", ask("--family", "time"), flags=re.MULTILINE) == ["1", "2"]
    assert "pulse: The title swells. For any beat. Drives scale; needs kick" in ask("--looks")
    assert json.loads(ask("bloom", "--json"))["mappings"][0]["id"] == 3


def test_a_sentence_is_read_for_the_words_that_say_something(ask) -> None:
    assert ask("make it bloom with the echoes").startswith(" 3 reverb")
    assert ask("some ghostly frames").startswith(" 1 feedback-echo")


def test_what_is_nowhere_is_refused_with_where_to_look(ask) -> None:
    assert "lists the families" in ask("zither", status=1)
    assert "there are time, space" in ask("--family", "taste", status=1)


def test_the_kits_own_mappings_and_looks_are_whole() -> None:
    kept = json.loads((twin.KIT / "mappings.json").read_text(encoding="utf-8"))
    if not kept["mappings"]:
        pytest.skip("the kit's mappings are not written")
    assert [made["id"] for made in kept["mappings"]] == list(range(1, 79))
    spans = {made["slug"]: range(made["first"], made["last"] + 1) for made in kept["families"]}
    assert all(made["id"] in spans[made["family"]] for made in kept["mappings"])
    known = {made["id"] for made in kept["mappings"]}
    assert set(OPERATIONS) <= known
    for look in json.loads((twin.KIT / "presets.json").read_text(encoding="utf-8"))["looks"]:
        assert lanes.parsed(look)
