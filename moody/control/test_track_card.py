# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""The `track` component: a piece of music on a card, what the check asks of it, and the files it hands over.

A track is refused where the page could not place or play what it says: a
marker past the end or with no length to place it by, a part that is the mix
itself or another part's file, a MIDI file where a sound has to play. Each
case is a card with one mistake and the words its refusal has to carry, since
the agent fixes the card from them. The rest holds the way a MIDI file, a
SoundCraft session, and a zip reach the person: each is a file to take away,
from the library and from an engine alike, never a sound no browser plays.
Run with `pytest moody/control/test_track_card.py`.
"""

from __future__ import annotations

import copy
import json
from typing import Any

import pytest

from agent import media_kind as preview_kind
from genui import Check, Invalid, card, catalog
from service import Refused, media_kind
from test_genui import cards, library_entry, stage, turn_of
from test_api import new_project, probe, start_engine

# The fixture this module takes from the cards' tests
__all__ = ["stage"]

CATALOG = catalog()
MEDIA = {
    "mix": "audio",
    "master": "audio",
    "piano": "audio",
    "bass": "audio",
    "notes": "file",
    "session": "file",
    "all": "file",
    "cover": "image",
}
TRACK: dict[str, Any] = {
    "type": "track",
    "title": "Low Tide",
    "src": "mix",
    "facts": ["84 BPM", "D minor"],
    "length": 64,
    "markers": [{"name": "Whale", "at": 18.5}, {"name": "Drop", "at": 34.3}],
    "stems": [{"name": "Piano", "src": "piano"}, {"name": "Bass", "src": "bass"}],
    "files": ["master", {"src": "notes"}, "session", {"src": "all", "label": "Everything"}],
}


def problems(spec: dict[str, Any]) -> list[str]:
    """What the check finds wrong with a track."""
    try:
        Check(CATALOG, MEDIA).run(spec)
    except Invalid as invalid:
        return invalid.problems
    return []


def without(*props: str, **given: Any) -> dict[str, Any]:
    """The track with some properties left out and others given in place of its own."""
    return {**{prop: value for prop, value in copy.deepcopy(TRACK).items() if prop not in props}, **given}


def test_a_track_shows_and_asks_nothing():
    data, inputs = card(CATALOG, "ui-track", "Low Tide", TRACK, None, None, False, None, MEDIA)
    assert inputs == {} and data["submit"] is None and data["spec"] == TRACK
    with pytest.raises(Invalid, match="no input"):
        card(CATALOG, "ui-track", "Low Tide", TRACK, None, "Use this mix", True, None, MEDIA)


def test_a_track_needs_only_its_title_and_its_mix():
    assert problems({"type": "track", "title": "Low Tide", "src": "mix"}) == []
    assert problems({"type": "track", "src": "mix"}) == [
        "components (track) is missing \"title\": The piece's name, which its downloads carry too."
    ]
    assert problems({"type": "track", "title": "Low Tide"}) == [
        'components (track) is missing "src": The mix, which plays.'
    ]


MISTAKES = [
    # What is wrong, the track, and what the one problem has to say
    (
        "a marker past the end",
        without(markers=[{"name": "Whale", "at": 18.5}, {"name": "Outro", "at": 70}]),
        "components (track).markers[1].at should be inside the piece, before its length of 64 seconds; it is 70.",
    ),
    (
        "a marker at the very end",
        without(markers=[{"name": "End", "at": 64}]),
        "before its length of 64 seconds; it is 64",
    ),
    (
        "a marker before the start",
        without(markers=[{"name": "Whale", "at": -1}]),
        ".markers[0].at should be from 0 to any; it is -1",
    ),
    (
        "markers with no length to place them by",
        without("length"),
        'components (track): markers need "length", how long the mix is in seconds',
    ),
    (
        "two markers at one moment",
        without(markers=[{"name": "Whale", "at": 18}, {"name": "Drop", "at": 18}]),
        "marker times should each be different; 18 is there more than once",
    ),
    (
        "a marker with no name",
        without(markers=[{"at": 18}]),
        '.markers[0] (marker) is missing "name"',
    ),
    (
        "a marker named in a sentence",
        without(markers=[{"name": "Where the whale comes in", "at": 18}, {"name": "And here the drums do too", "at": 20}]),
        ".markers[1].name is 25 characters; keep it under 24",
    ),
    (
        "one part alone",
        without(stems=[{"name": "Piano", "src": "piano"}]),
        ".stems should have from 2 to 12 items; it has 1",
    ),
    (
        "the mix as one of its own parts",
        without(stems=[{"name": "Piano", "src": "piano"}, {"name": "Everything", "src": "mix"}]),
        '.stems names the mix itself, "mix", as a part. Give each part\'s own file, or leave stems out.',
    ),
    (
        "one file for two parts",
        without(stems=[{"name": "Piano", "src": "piano"}, {"name": "Keys", "src": "piano"}]),
        'stem files should each be different; "piano" is there more than once',
    ),
    (
        "two parts of one name",
        without(stems=[{"name": "Piano", "src": "piano"}, {"name": "Piano", "src": "bass"}]),
        'stem names should each be different; "Piano" is there more than once',
    ),
    (
        "a MIDI file as the mix",
        without(src="notes"),
        '(track).src needs an audio, but the media "notes" is a file',
    ),
    (
        "a MIDI file as a part",
        without(stems=[{"name": "Piano", "src": "piano"}, {"name": "Notes", "src": "notes"}]),
        '.stems[1].src needs an audio, but the media "notes" is a file',
    ),
    (
        "a picture among the files",
        without(files=["cover"]),
        '.files[0].src needs an audio or file, but the media "cover" is an image',
    ),
    (
        "a file the card does not carry",
        without(files=["note"]),
        '.files[0].src names the media "note", which this card does not carry. Did you mean "notes"?',
    ),
    (
        "facts written as one line",
        without(facts="84 BPM, D minor"),
        "(track).facts should be a list",
    ),
]


@pytest.mark.parametrize(("spec", "said"), [mistake[1:] for mistake in MISTAKES], ids=[mistake[0] for mistake in MISTAKES])
def test_a_mistake_is_one_problem_that_says_what_to_fix(spec: dict[str, Any], said: str):
    found = problems(spec)
    assert len(found) == 1, found
    assert said in found[0]


def test_a_length_of_the_wrong_type_is_reported_once_and_its_markers_are_left_be():
    assert problems(without(length="1:04")) == ['components (track).length should be a number; it is "1:04".']
    assert problems(without(length=True)) == ["components (track).length should be a number; it is true."]


def test_the_fullest_track_fits_the_files_a_card_may_carry():
    props = CATALOG.components["track"]["props"]
    assert 1 + props["stems"]["max_items"] + props["files"]["max_items"] <= CATALOG.limits["media"]


def test_the_tools_reference_teaches_the_track_and_its_items():
    reference = CATALOG.reference()
    assert "- track(title*, src*, facts, length, markers, stems, files): A piece of music you made" in reference
    for item in ("- marker {name*, at*}:", "- stem {name*, src*}:", "- track_file {src*, label}:"):
        assert item in reference


@pytest.mark.parametrize("content_type", ["audio/midi", "audio/x-midi", "audio/sp-midi", "audio/mid", "audio/x-mid"])
def test_a_midi_file_is_a_file_to_take_away_whatever_its_type_is_called(content_type: str):
    assert media_kind(content_type) == "file"


def test_what_a_piece_of_music_leaves_behind_is_told_by_its_ending():
    names = ("mix.wav", "mix.mp3", "notes.mid", "notes.midi", "project.scraft", "stems.zip")
    assert [CATALOG.kind_of(name) for name in names] == ["audio", "audio", "file", "file", "file", "file"]
    assert [preview_kind(name) for name in names] == ["audio", "audio", "file", "file", "file", "file"]
    assert media_kind("audio/mpeg") == media_kind("audio/x-wav") == "audio"


def test_a_track_from_the_library_carries_every_file_under_a_signed_link(stage):
    film = new_project(stage.client)
    library_entry(
        stage,
        film["id"],
        "low-tide",
        [
            ("mix.wav", b"RIFF mix", "audio/wav"),
            ("piano.wav", b"RIFF piano", "audio/wav"),
            ("bass.wav", b"RIFF bass", "audio/wav"),
            ("notes.mid", b"MThd", "audio/midi"),
            ("project.scraft", b"{}", "application/octet-stream"),
            ("stems.zip", b"PK", "application/zip"),
        ],
    )
    spec = without("markers", stems=TRACK["stems"], files=["notes", "session", "stems"])
    result = stage.agent.tool_show_ui(
        turn_of(stage, film["id"]),
        title="Low Tide",
        components=spec,
        media=[
            *({"tag": "@low-tide", "file": name} for name in ("mix.wav", "piano.wav", "bass.wav", "notes.mid", "stems.zip")),
            {"tag": "@low-tide", "file": "project.scraft", "name": "session"},
        ],
    )
    assert json.loads(result.content)["files"] == ["mix", "piano", "bass", "notes", "stems", "session"]
    (shown,) = cards(stage, film["id"])
    assert {file["name"]: file["kind"] for file in shown["media"]} == {
        "mix": "audio", "piano": "audio", "bass": "audio", "notes": "file", "stems": "file", "session": "file",
    }
    # The page names a download by the ending of the address it is signed at
    endings = {file["name"]: file["url"].partition("?")[0].rpartition(".")[2] for file in shown["media"]}
    assert endings == {"mix": "wav", "piano": "wav", "bass": "wav", "notes": "mid", "stems": "zip", "session": "scraft"}


def test_a_track_from_an_engine_carries_its_midi_and_a_master_over_the_size_of_a_preview_as_they_are(stage):
    film = new_project(stage.client)
    engine = start_engine(stage, film["id"])
    heard = {"streams": [{"codec_type": "audio", "codec_name": "mp3"}], "format": {"duration": "64.0"}}
    heavy = stage.sessions.config.preview_original_bytes + 1
    for path, size, answer in (
        ("masters/low-tide.mp3", 1_500_000, heard),
        ("masters/low-tide.wav", heavy, heard),
        ("midi/low-tide.mid", 2_000, {}),
    ):
        stage.launcher.answers.append(probe(path, size, answer))
    here = {"engine_id": engine["id"]}
    result = stage.agent.tool_show_ui(
        turn_of(stage, film["id"]),
        title="Low Tide",
        components={"type": "track", "title": "Low Tide", "src": "mix", "files": ["master", "notes"]},
        media=[
            {"name": "mix", **here, "path": "masters/low-tide.mp3"},
            {"name": "master", **here, "path": "masters/low-tide.wav", "kind": "file"},
            {"name": "notes", **here, "path": "midi/low-tide.mid"},
        ],
    )
    assert result.ok
    (shown,) = cards(stage, film["id"])
    assert [(file["name"], file["kind"]) for file in shown["media"]] == [("mix", "audio"), ("master", "file"), ("notes", "file")]
    assert [file["url"].partition("?")[0].rpartition("-")[2] for file in shown["media"]] == ["tide.mp3", "tide.wav", "tide.mid"]
    assert not any("-c:a aac" in command for _, command in stage.launcher.commands), (
        "no file to take away is encoded again"
    )


def test_a_track_whose_mix_is_no_sound_costs_no_read_of_any_file(stage):
    film = new_project(stage.client)
    engine = start_engine(stage, film["id"])
    with pytest.raises(Refused, match='needs an audio, but the media "mix" is a file'):
        stage.agent.tool_show_ui(
            turn_of(stage, film["id"]),
            title="Low Tide",
            components={"type": "track", "title": "Low Tide", "src": "mix"},
            media=[{"name": "mix", "engine_id": engine["id"], "path": "midi/low-tide.mid"}],
        )
    assert stage.launcher.reads == []
