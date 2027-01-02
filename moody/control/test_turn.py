# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""What a turn decides of a message sent while it works, whichever loop runs it (`turn.BaseTurn`)."""

from __future__ import annotations

import threading
from types import SimpleNamespace
from typing import Any

import anyio

from controls import AS_SHIPPED
from turn import ANSWER_FIRST, BaseTurn, Queued


def a_turn(line: str | None) -> tuple[BaseTurn, list[tuple[str, dict[str, Any]]]]:
    """A turn on no loop whose events are kept in a list, and whose host writes `line` for a message that arrives."""
    written: list[tuple[str, dict[str, Any]]] = []
    nets: list[str] = []
    world = SimpleNamespace(
        event=lambda kind, data: written.append((kind, data)), stopped=threading.Event(), unseen=0.0, controls=AS_SHIPPED,
        nets=nets, netted=nets.append,
    )
    host: Any = SimpleNamespace(quick_reply=lambda turn, words, before, running: line, generates=lambda: True)
    return BaseTurn(host, world, [], {}, turn_limit=10, budget_usd=1.0), written


def test_the_line_for_a_message_is_written_until_the_agents_own_words_answer_it_and_never_after():
    turn, written = a_turn("Got it.")
    first, second = Queued(7, "Make her older", "next"), Queued(9, "And taller", "next")

    async def play() -> None:
        await turn.acknowledge([first])
        await turn.record_read(first)
        await turn.emit("text", {"text": "Thinking about", "block": "m:0", "partial": True})
        await turn.acknowledge([first])
        await turn.emit("text", {"text": "A subagent's words", "agent_id": "a1"})
        await turn.acknowledge([second])

    anyio.run(play)
    assert [data for kind, data in written if kind == "text" and "reply_to" in data] == [
        {"text": "Got it.", "reply_to": 7}, {"text": "Got it.", "reply_to": 9}], (
        "none for the message the agent had begun to answer; one for the message it has not read")
    assert turn.first_text is not None and turn.first_event is not None


def test_the_line_written_in_the_agents_name_is_not_its_first_words_nor_an_answer():
    turn, written = a_turn("Got it.")
    queued = Queued(7, "Make her older", "next")

    async def play() -> None:
        await turn.acknowledge([queued])
        await turn.record_read(queued)

    anyio.run(play)
    assert turn.first_event is None and turn.first_text is None and turn.hold(1) == ANSWER_FIRST


def test_no_line_is_written_where_the_host_has_none_or_fails():
    for line in (None, ""):
        turn, written = a_turn(line)
        anyio.run(turn.acknowledge, [Queued(7, "Make her older", "next")])
        assert written == []
    turn, written = a_turn(None)
    turn.host.quick_reply = lambda *_: 1 / 0
    anyio.run(turn.acknowledge, [Queued(7, "Make her older", "next")])
    assert written == []


def test_the_calls_of_one_request_are_held_for_a_message_read_and_not_answered_and_those_of_the_next_run_counted_once():
    turn, _ = a_turn(None)
    assert turn.hold(1) is None, "nothing is owed before a message is read"
    anyio.run(turn.record_read, Queued(7, "Why is it slow?", "next"))
    assert turn.hold(2) == turn.hold(2) == ANSWER_FIRST, "every call of the request is held"
    assert turn.hold(3) is None and turn.hold(3) is None, "once: a model that will not answer still works"
    assert turn.turn.nets == ["answer_first"], "one firing, however many of the request's calls it held"
    anyio.run(turn.record_read, Queued(9, "And now?", "next"))
    anyio.run(turn.emit, "text", {"text": "It is the first save."})
    assert turn.hold(4) is None, "words written since the message was read are its answer"
