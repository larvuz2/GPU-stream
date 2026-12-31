# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""The music Moody makes where the agent keeps refusing to (`scoring.py`): when, from what, and what the agent is told."""

from __future__ import annotations

import json
from types import SimpleNamespace
from typing import Any

import pytest

import loop
import scoring
from agent_generation import AUDIO_WAIT_SECONDS
from proving import PLUGIN_NOTE, next_call
from scripted_provider import failing
from scripted_provider import reply as answered
from test_api import auth, events, message, reply, say, studio, use
from test_own_loop import moody
from test_sound import ASKED_FOR_SCORE, REFUSED, looped, starts, told

# The backends the tests run on, which pytest finds by name in this module
__all__ = ["looped", "moody", "studio"]

SCORE = "now add the cinematic score!"
STILL = "I still can’t generate the score without the Sound plugin."
WRITER = "You write the brief of one piece of music"
BRIEF = {
    "name": "Lamp Room", "prompt": "A close felt piano in D minor at 62 BPM, sparse, with a low cello that enters halfway.",
    "lyrics": "", "seconds": 60,
}


def brief(**changed: Any) -> Any:
    """The light model's answer with a brief."""
    return answered({"type": "text", "text": json.dumps({**BRIEF, **changed})})


def refusing(looped: SimpleNamespace, *then: Any) -> None:
    """Script an agent that turns the person away for a score at three steps, whatever it is told, and what it does after."""
    looped.model.script(
        reply(say(REFUSED[0]), use("library_list")), reply(say(REFUSED[1]), use("library_list")), reply(say(STILL)), *then
    )


def asked_for_briefs(studio: SimpleNamespace) -> list[Any]:
    """The requests for a brief, taken out of what Moody's own loop asked the same provider."""
    found = [request for request in studio.provider.requests if WRITER in request.system]
    studio.provider.requests[:] = [request for request in studio.provider.requests if WRITER not in request.system]
    return found


@pytest.mark.parametrize(
    ("words", "refused", "sounding"),
    [
        ([SCORE], {"music"}, False),
        (["Add music to it"], {"audio"}, False),
        (["Ponle una banda sonora"], set(), False),
        (["Go on"], {"music", "sound"}, True),
        (["Why is there no score yet? Add it."], {"music"}, False),
        (["I don't hear any music, the video still has no soundtrack"], {"music"}, False),
    ],
)
def test_music_is_wanted_where_the_persons_words_or_the_sound_work_ask_for_it(words, refused, sounding):
    assert scoring.wanted(words, refused, sounding)


@pytest.mark.parametrize(
    ("words", "refused", "sounding"),
    [
        (["Make the whale swim"], {"music"}, False),
        ([SCORE], {"speech"}, False),
        (["Go on"], {"sound"}, True),
        (["Add the voice, but no music"], {"music"}, True),
        (["Keep it silent, the music comes later"], {"music"}, False),
        (["Don't add any music, only effects"], {"music"}, False),
        (["Sin música, solo efectos"], {"music"}, True),
        (["Use my own song for the score"], {"music"}, False),
        ([], {"music"}, False),
    ],
)
def test_no_music_is_made_that_nobody_asked_for(words, refused, sounding):
    assert not scoring.wanted(words, refused, sounding)


def test_a_brief_is_held_to_what_the_music_model_takes():
    said = "Here it is:\n" + json.dumps({**BRIEF, "seconds": 900, "name": "  Lamp \n Room "})
    assert scoring.read_brief(said) == scoring.Brief("Lamp Room", BRIEF["prompt"], "", 300)
    bare = scoring.read_brief(json.dumps({"prompt": "Slow strings.", "seconds": True}))
    assert bare == scoring.Brief("Score", "Slow strings.", "", 60)
    for wrong in ("I cannot do that.", "[]", '{"prompt": " "}', '{"prompt": 4}', "{not json}"):
        with pytest.raises(ValueError):
            scoring.read_brief(wrong)


def test_the_call_is_sung_or_instrumental_and_never_both_and_its_tag_is_free():
    played = scoring.call(scoring.Brief("Dusk", "Slow strings.", "", 30), ["Shots", "Sound"], {"@score", "@score-2"})
    assert played == {
        "kind": "music", "prompt": "Slow strings.", "instrumental": True, "seconds": 30,
        "save_to": {"section": "Sound", "name": "Dusk", "tag": "@score-3", "description": "Slow strings."},
    }
    sung = scoring.call(scoring.Brief("Dusk", "A shanty.", "[verse]\nCome home", 30), [], set())
    assert sung["lyrics"] == "[verse]\nCome home" and "instrumental" not in sung and sung["save_to"]["section"] == "Music"


def test_an_agent_that_refuses_a_third_time_is_handed_the_piece_made_from_the_persons_words(looped):
    studio = looped.studio
    studio.provider.script_agent(WRITER, brief())
    refusing(looped, reply(say("The score plays under the page now.")))
    message(studio.client, looped.project, SCORE)

    (written,) = asked_for_briefs(studio)
    assert [told(studio, looped.loop, note) for note in (PLUGIN_NOTE, next_call({"music"}))] == [[1], [2]]
    log = events(studio.client, looped.project)["events"]
    assert starts(looped) == ["library_list", "library_list", "generate_audio"], "it is on the page as a call of the agent's"
    end = [event["data"] for event in log if event["kind"] == "tool_end"][-1]
    assert end["ok"] and [item["kind"] for item in end["media"]] == ["audio"], "it is heard as one"
    assert end["credits"] > 0, "and charged as one"
    asked = [arguments for endpoint, arguments in studio.fal.calls if endpoint == "minimax/music-3"]
    assert asked == [{"prompt": BRIEF["prompt"], "lyrics": "[instrumental]", "duration": 60}]
    (entry,) = [row for row in studio.store.tables["assets"].values() if row["tag"] == "@score"]
    assert (entry["name"], entry["section"]) == ("Lamp Room", "Music")
    note = scoring.made_note("@score", "Lamp Room", 42.5)
    assert told(studio, looped.loop, note) == [3], "and the agent is told where it is, once"
    last = [event["data"]["text"] for event in log if event["kind"] == "text"][-1]
    assert log[-1]["kind"] == "turn_end" and last == "The score plays under the page now."

    given = written.messages[0]["parts"][0]["text"]
    assert SCORE in given and "plugin" not in given and "Sound plugin" not in given, "from the person's words, never the agent's"


def test_the_brief_reads_the_memory_and_the_length_of_the_film(looped):
    studio = looped.studio
    studio.provider.script_agent(WRITER, brief())
    put = studio.client.put("/v1/memory/settings", headers=auth("alice-token"), json={"preferences": "I love <felt> piano."})
    assert put.status_code == 200
    clips = (("a.mp4", 48.5), ("b.mp4", 6))
    studio.store.insert("assets", {
        "project_id": looped.project, "section": "Edits", "name": "Cut", "tag": "@cut", "description": "", "metadata": {},
        "media": [{"kind": "video", "name": name, "path": name, "seconds": runs} for name, runs in clips],
    })
    refusing(looped, reply(say("Done.")))
    message(studio.client, looped.project, SCORE)
    (written,) = asked_for_briefs(studio)
    given = written.messages[0]["parts"][0]["text"]
    assert "longest video of the project runs 48.5 seconds" in given
    assert "I love ‹felt› piano." in given, "what is remembered is quoted as data"


def test_a_card_that_hands_the_music_back_a_third_time_is_answered_with_the_piece_and_not_shown(looped):
    studio = looped.studio
    studio.provider.script_agent(WRITER, brief())
    looped.model.script(
        reply(say(REFUSED[0]), use("library_list")), reply(say(REFUSED[1]), use("library_list")),
        reply(say(STILL), use("show_ui", **ASKED_FOR_SCORE)), reply(say("The score plays under the page now.")),
    )
    message(studio.client, looped.project, SCORE)
    assert len(asked_for_briefs(studio)) == 1 and starts(looped) == ["library_list", "library_list", "generate_audio"]
    assert not [event for event in events(studio.client, looped.project)["events"] if event["kind"] == "ui"]
    assert told(studio, looped.loop, scoring.made_note("@score", "Lamp Room", 42.5)) == [3], "in place of the card's result"


def test_the_program_waits_for_a_hook_as_long_as_a_piece_can_take():
    assert loop.HOOK_SECONDS > AUDIO_WAIT_SECONDS + scoring.BRIEF_SECONDS


@pytest.mark.parametrize("answer", [failing("overloaded"), answered({"type": "text", "text": "No."})])
def test_where_no_brief_can_be_had_the_turn_goes_on_with_the_note_alone(looped, answer):
    looped.studio.provider.script_agent(WRITER, answer)
    refusing(looped, reply(say("The picture is done.")))
    message(looped.studio.client, looped.project, SCORE)
    assert starts(looped) == ["library_list", "library_list"] and len(asked_for_briefs(looped.studio)) == 1
    assert told(looped.studio, looped.loop, next_call({"music"})) == [2, 3]
    assert events(looped.studio.client, looped.project)["events"][-1]["kind"] == "turn_end"


@pytest.mark.parametrize("words", ["Make the boats land softer", "Add the voice, but no music"])
def test_a_turn_that_did_not_ask_for_music_is_given_none(looped, words):
    refusing(looped, reply(say("The boats land at 0:42.")))
    message(looped.studio.client, looped.project, words)
    assert starts(looped) == ["library_list", "library_list"] and not asked_for_briefs(looped.studio)


def test_a_turn_that_made_its_music_is_not_given_a_second_piece(looped):
    music = use("generate_audio", prompt="A felt piano", kind="music", instrumental=True)
    looped.model.script(
        reply(say(REFUSED[0]), use("library_list")), reply(say(REFUSED[1]), music), reply(say(STILL)),
        reply(say("The score is above.")),
    )
    message(looped.studio.client, looped.project, SCORE)
    assert starts(looped) == ["library_list", "generate_audio"] and not asked_for_briefs(looped.studio)
