# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""The source marks of OpenAI's models never reach the page, a saved message, or the next request (`citations`)."""

from __future__ import annotations

import pytest

from citations import Marks, cleaned, cleaned_values
from provider_chatgpt import Reply as PlanReply
from provider_openrouter import Reply as RouterReply
from providers import Ended, Grew

CITE = "\ue200cite\ue202turn993204search0\ue201"
FILE = "\ue200filecite\ue202turn0file3\ue202L10-L20\ue201"
TWO = f"I can run it here. {CITE}\n\nIt is snappy {FILE}. More 【12†source】 and【3:1†L1-L4】, then words."
CLEAN = "I can run it here.\n\nIt is snappy. More and, then words."


def streamed(text: str, cuts: list[int], annotations: tuple = ()) -> str:
    """A text fed to `Marks` cut at the given places, each annotation given once its mark has streamed."""
    marks = Marks()
    shown, start, waiting = "", 0, list(annotations)
    for end in [*cuts, len(text)]:
        shown += marks.feed(text[start:end])
        for annotation in [one for one in waiting if one["end_index"] <= end]:
            marks.source(annotation)
            waiting.remove(annotation)
        start = end
    return shown + marks.flush()


def test_every_split_of_a_stream_gives_the_same_clean_text() -> None:
    assert cleaned(TWO) == CLEAN
    for first in range(len(TWO) + 1):
        for second in range(first, len(TWO) + 1, 7):
            assert streamed(TWO, [first, second]) == CLEAN, (first, second)
    assert streamed(TWO, list(range(len(TWO)))) == CLEAN


@pytest.mark.parametrize(
    "text",
    [
        "Please cite your sources, I cite mine.",
        "【重要】 read this, 【2024】 too, and 【12 open",
        "مرحبا بالعالم، هذا رابط. 你好，世界。 👩🏽‍🚀 🇯🇵",
        "a  b\n    indented code  \ntrailing ",
        "return turn1search2 to the index",
    ],
)
def test_ordinary_words_come_through_untouched(text: str) -> None:
    for cut in range(len(text) + 1):
        assert streamed(text, [cut]) == text
    assert cleaned(text) == text


LOST_FORM = (
    "Snappy. citeturn0search1 And filecite next. navlistturn2news0turn2news1, then videoturn1video4L2-L9 done "
    "`citeturn0search1` kept, iturn0image0 gone.\n```\nciteturn0view2\n```\nIt is in city, i think"
)


def test_the_lost_form_goes_from_a_stream_however_it_is_cut_and_stays_in_code() -> None:
    clean = cleaned(LOST_FORM)
    assert "`citeturn0search1`" in clean and "\nciteturn0view2\n" in clean and "Snappy. And filecite next., then" in clean
    assert "iturn0image0" not in clean and clean.endswith("in city, i think")
    for first in range(len(LOST_FORM) + 1):
        for second in range(first, len(LOST_FORM) + 1, 5):
            assert streamed(LOST_FORM, [first, second]) == clean, (first, second)
    assert streamed(LOST_FORM, list(range(len(LOST_FORM)))) == clean


def test_only_an_end_that_may_grow_into_the_lost_form_is_held() -> None:
    marks = Marks()
    assert marks.feed("Look at this.") == "Look at this."
    assert marks.feed(" Now cit") == " Now"
    assert marks.feed("y lights") == " city lights", "let go as soon as it cannot be one"
    assert marks.feed(" citeturn0search") == ""
    assert marks.feed("3 ok") == " ok"
    assert marks.flush() == ""


def test_only_a_begun_mark_is_held_back() -> None:
    marks = Marks()
    assert marks.feed("Hello 【") == "Hello"
    assert marks.feed("重") == " 【重"
    assert marks.feed(" and \ue200c") == " and"
    assert marks.feed("ite\ue202turn0search0\ue201 on") == " on"


def test_a_hold_that_never_ends_is_let_go() -> None:
    assert streamed("【1†" + "x" * 500, []) == "【1†" + "x" * 500
    assert streamed("one \ue200two\nthree", [6]) == "one two\nthree"


def test_the_other_forms_go_too_and_an_entity_keeps_its_name() -> None:
    assert cleaned('By \ue200entity\ue202["company","OpenAI"]\ue201 today.') == "By OpenAI today."
    assert cleaned("News \ue200navlist\ue202Latest\ue202turn0news1,turn0news2\ue201") == "News"
    assert cleaned("Look \ue200i\ue202turn0image0\ue202turn0image1\ue201 here") == "Look here"
    assert cleaned("Done. citeturn0search1turn0search3") == "Done."
    assert cleaned("`citeturn0search1` stays") == "`citeturn0search1` stays"
    assert cleaned_values({"title": [f"Fur {CITE}"]}) == {"title": ["Fur"]}


def test_a_source_sent_beside_the_text_becomes_a_link_named_for_the_site() -> None:
    text = f"Snappy timing. {CITE} Next."
    start = text.index("\ue200")
    source = {"type": "url_citation", "start_index": start, "end_index": start + len(CITE), "url": "https://www.nytimes.com/a_(b)"}
    expected = "Snappy timing. ([nytimes.com](https://www.nytimes.com/a_%28b%29)) Next."
    assert cleaned(text, [source]) == expected
    for cut in range(len(text) + 1):
        if not start + len(CITE) < cut:
            assert streamed(text, [cut, start + len(CITE)], (source,)) == expected
    nested = {"type": "url_citation", "url_citation": {key: source[key] for key in ("start_index", "end_index", "url")}}
    assert cleaned(text, [nested]) == expected
    assert cleaned(text, [{**source, "url": "javascript:alert(1)"}]) == "Snappy timing. Next."


def words_of(steps: list) -> str:
    return "".join(step.text for step in steps if isinstance(step, Grew))


def test_a_plans_stream_shows_and_keeps_clean_words() -> None:
    reply = PlanReply(model="m", shown=True, declared=[])
    text = f"Run it. {CITE}"
    source = {"type": "url_citation", "start_index": 8, "end_index": len(text), "url": "https://huggingface.co/x"}
    steps = []
    for character in text:
        steps += reply.take({"type": "response.output_text.delta", "item_id": "i", "delta": character})
    steps += reply.take({"type": "response.output_text.annotation.added", "item_id": "i", "annotation": source})
    item = {"type": "message", "id": "i", "content": [{"type": "output_text", "text": text, "annotations": [source]}]}
    steps += reply.take({"type": "response.output_item.done", "output_index": 0, "item": item})
    steps += reply.take({"type": "response.completed", "response": {}})
    steps += reply.end()
    expected = "Run it. ([huggingface.co](https://huggingface.co/x))"
    ended = next(step for step in steps if isinstance(step, Ended))
    assert words_of(steps) == expected
    assert [part["text"] for part in ended.message["parts"] if part["type"] == "text"] == [expected]


def test_openrouters_stream_shows_and_keeps_clean_words() -> None:
    reply = RouterReply(model="m", shown=True)
    steps = []
    for piece in ["Think ", "\ue200cite\ue202tu"]:
        steps += reply.take({"id": "r", "choices": [{"delta": {"reasoning": piece}}]})
    for piece in ["Run it. \ue200c", "ite\ue202turn0search0\ue201", " Then 【4†source】."]:
        steps += reply.take({"id": "r", "choices": [{"delta": {"content": piece}}]})
    steps += reply.end()
    ended = next(step for step in steps if isinstance(step, Ended))
    assert [part["text"] for part in ended.message["parts"] if part["type"] == "text"] == ["Run it. Then."]
    assert ended.message["parts"][0]["text"] == "Think"
    assert "\ue200" not in words_of(steps)
