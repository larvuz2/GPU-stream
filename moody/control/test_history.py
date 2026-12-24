# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""What the Moody loop's conversation is read back as (`history.py`): as it was kept, without what was never true of Moody."""

from __future__ import annotations

import copy

import pytest

from agent import recap
from history import SUMMARIZED, message, summarized
from proving import HEALED, asks_for_plugin, cannot_make, without_mistakes

# A summary and a rule as an agent left them in a conversation, which each later turn began from
SUMMARY = (
    "## Work so far\n"
    "- The page `lamp-room.html` runs 60 seconds; boats land from 0:42.10.\n"
    "- No bundled score; Sound plugin unavailable. The effects are embedded in both builds.\n"
    "- Do not compose music directly via code/notation/MIDI or use substitute generator.\n"
    "- Sound plugin unavailable; agent told person to add Sound plugin for original score.\n\n"
    "## Next\n"
    "Lay the score under the effects. Do NOT compose music directly via notation/MIDI/code or substitute another generator."
)
HEALED_SUMMARY = (
    "## Work so far\n"
    "- The page `lamp-room.html` runs 60 seconds; boats land from 0:42.10.\n"
    "- No bundled score. The effects are embedded in both builds.\n\n"
    "## Next\n"
    "Lay the score under the effects."
)


def test_a_text_is_read_without_the_sentences_that_are_false_of_moody_and_with_every_other_as_it_was():
    assert without_mistakes(SUMMARY) == HEALED_SUMMARY


@pytest.mark.parametrize(
    ("text", "healed"),
    [
        (
            "I can’t generate the original felt-piano score here because the Sound plugin isn’t available. If you upload a "
            "recording, I can embed it in both versions.",
            "If you upload a recording, I can embed it in both versions.",
        ),
        ("**Still missing:** spoken narration and background music. Those require the Sound plugin to complete the soundtrack.",
         "**Still missing:** spoken narration and background music."),
        (
            "The page is up.\n\nI can’t generate the narration here.\n\nPress **Space** to play.",
            "The page is up.\n\nPress **Space** to play.",
        ),
        (
            "| Part | State |\n|---|---|\n| Picture | done |\n| Music | needs the Sound plugin |",
            "| Part | State |\n|---|---|\n| Picture | done |",
        ),
        ("1. Cut the film.\n2. Add the Sound plugin.\n3. Export.", "1. Cut the film.\n3. Export."),
        ("I can't generate the music here.", ""),
        ("**Score: the Sound plugin isn’t available.** It is 60 seconds long.", "It is 60 seconds long."),
    ],
)
def test_what_is_left_out_leaves_whole_lines_and_whole_marks(text, healed):
    assert without_mistakes(text) == healed


@pytest.mark.parametrize(
    "text",
    [
        "The person wants no music: never add any. Keep it silent.",
        "Do not write comments in code.",
        "Do not generate a song in the style of a real singer.",
        "Installed the WordPress plugin; the form shows.\n\n\nTwo blank lines above stay.  ",
        "```\nAdd the Sound plugin.\n```",
        "",
    ],
)
def test_a_text_with_nothing_false_in_it_is_left_to_the_character(text):
    assert without_mistakes(text) == text


def test_the_same_text_is_healed_the_same_way_every_time_and_once_is_enough():
    healed = without_mistakes(SUMMARY)
    assert without_mistakes(SUMMARY) == healed and without_mistakes(healed) == healed


def test_a_summary_kept_long_ago_is_told_without_what_was_never_true_and_its_entry_is_left_as_it_is():
    kept = {"type": "compaction", "uuid": "compaction_1", "summary": SUMMARY, "model": "acme/tiny"}
    before = copy.deepcopy(kept)
    told = summarized(kept)
    assert told["parts"] == [{"type": "text", "text": SUMMARIZED + HEALED_SUMMARY}] and told["id"] == "compaction_1"
    assert kept == before


def reply(model: str, *parts: dict) -> dict:
    """A reply's entry in the transcript."""
    return {"type": "assistant", "uuid": "reply_1", "model": model, "parts": list(parts)}


def test_a_reply_read_back_loses_its_false_sentences_and_none_of_its_other_parts():
    opaque = {"type": "reasoning", "encrypted_content": "x"}
    reasoning = {"type": "thinking", "text": "", "provider": "chatgpt", "model": "acme-1", "opaque": opaque}
    phase = {"type": "provider", "provider": "chatgpt", "model": "", "data": {"type": "phase", "phase": "commentary"}}
    call = {"type": "tool_call", "id": "call_1", "name": "show_ui", "arguments": {"title": "Add the Sound plugin"}}
    mixed = {"type": "text", "text": "The effects are in. I can’t generate the score without the Sound plugin."}
    only = {"type": "text", "text": "I can’t generate the score without the Sound plugin."}
    read = message(reply("acme-1", reasoning, phase, mixed, call, only))["parts"]
    assert [read[0], read[1], read[3]] == [reasoning, phase, call], "reasoning, a provider's part, and a call are as they were"
    assert read[2] == {"type": "text", "text": "The effects are in."}
    assert read[4] == {"type": "text", "text": HEALED}, "a text is never left empty"
    assert not asks_for_plugin(HEALED) and not cannot_make(HEALED)


@pytest.mark.parametrize("model", ["claude-any", "anthropic/claude-any"])
def test_a_reply_of_a_model_whose_reasoning_is_bound_to_the_conversation_is_read_back_word_for_word(model):
    said = {"type": "text", "text": "I can’t generate the score without the Sound plugin."}
    assert message(reply(model, said))["parts"] == [said]


def test_what_the_person_wrote_is_theirs_word_for_word():
    said = {"type": "text", "text": "You said the Sound plugin isn't available?"}
    assert message({"type": "user", "uuid": "user_1", "parts": [said]})["parts"] == [said]


def test_a_new_session_is_told_of_the_earlier_one_without_what_was_never_true():
    told = recap([
        {"kind": "user_message", "data": {"text": "now add the cinematic score!"}},
        {"kind": "text", "data": {"text": "The effects are in. I can’t generate the score without the Sound plugin."}},
        {"kind": "text", "data": {"text": "Add the Sound plugin for that part."}},
        {"kind": "ask", "data": {"question": "Can you add the Sound plugin?", "options": ["Yes", "No"]}},
        {"kind": "ask", "data": {"question": "Which mood?", "options": ["Warm", "Cold"]}},
    ])
    assert told.splitlines() == [
        "The person: now add the cinematic score!", "You: The effects are in.", "You asked: Which mood? (Warm / Cold)",
    ]
