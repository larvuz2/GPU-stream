# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""What holds a reply while it streams, and what the page is shown meanwhile, on both loops.

The turns run over `test_own_loop.py`'s service with scripted models, whose
replies stream a piece at a time with a wait between, so the cap, the thinking
limit, and the passing events meet a reply still being written.
"""

from __future__ import annotations

import time
from typing import Any

import pytest

import agent as agent_module
import turn as turn_module
from agent import Turn
from models import CLAUDE_SDK, MOODY
from scripted_loop import Reply
from test_api import auth, events, message, new_project, say, start_engine, use, with_config
from test_own_loop import moody, on  # noqa: F401
from turn import ACT_NOTE, LEAST_REPLY_TOKENS, LOWERED_EFFORT, progress_lines

LOOPS = (MOODY, CLAUDE_SDK)


def thought(tokens: int, delay: float = 0.01) -> Reply:
    """A reply that only thinks, about this many tokens of it, a piece of twenty tokens at a time."""
    return Reply([{"type": "thinking", "thinking": " ".join(["x" * 69] * (tokens // 20)), "signature": "s"}], delay=delay)


def script(studio: Any, loop: str, *replies: Reply) -> Any:
    """Put the person's turns on a loop and give its model the replies."""
    on(studio, loop)
    model = studio.provider if loop == MOODY else studio.model
    model.script(*replies)
    return model


def told(model: Any, loop: str, index: int) -> str:
    """What the request at a place carried as its last message."""
    request = model.requests[index]
    return str(request.messages[-1] if loop == MOODY else request["messages"][-1])


@pytest.mark.parametrize("loop", LOOPS)
def test_a_reply_that_only_thinks_is_ended_and_the_agent_told_to_act_in_the_same_turn(moody, loop):  # noqa: F811
    with_config(moody, agent_think_tokens=200)
    film = new_project(moody.client)
    model = script(moody, loop, thought(20_000), Reply([say("Saving."), use("library_list")]), Reply([say("Done.")]))
    started = time.monotonic()
    message(moody.client, film["id"], "Make a page")
    log = events(moody.client, film["id"])["events"]
    assert time.monotonic() - started < 8, "the whole reply would have taken ten seconds"
    assert ACT_NOTE in told(model, loop, 1)
    assert [e["data"]["title"] for e in log if e["kind"] == "tool_start"] == ["Reading the library"]
    assert not [e for e in log if e["kind"] == "error"]
    assert [e["kind"] for e in log][-1] == "turn_end"


@pytest.mark.parametrize("loop", LOOPS)
def test_after_the_second_reply_that_only_thinks_the_turn_goes_on_at_a_lower_effort(moody, loop):  # noqa: F811
    with_config(moody, agent_think_tokens=200)
    film = new_project(moody.client)
    model = script(moody, loop, thought(20_000), thought(20_000), thought(2_000, delay=0.0))
    model.script(Reply([say("Done.")]))
    message(moody.client, film["id"], "Make a page")
    log = events(moody.client, film["id"])["events"]
    assert not [e for e in log if e["kind"] == "error"]
    if loop == MOODY:
        assert [request.effort for request in model.requests[:3]] == ["high", "high", LOWERED_EFFORT]
        assert len(model.requests) == 3, "a third long thought is left to finish"
    else:
        assert model.clients[-1].effort == LOWERED_EFFORT


@pytest.mark.parametrize("loop", LOOPS)
def test_a_reply_ten_times_past_the_cap_is_cut_at_the_cap(moody, loop):  # noqa: F811
    cap = 0.7
    with_config(moody, agent_think_tokens=10**7, agent_think_seconds=10**6)
    assert moody.client.patch("/v1/me", headers=auth("alice-token"), json={"turn_budget_usd": cap}).status_code == 200
    film = new_project(moody.client)
    model = script(moody, loop, thought(150_000))
    started = time.monotonic()
    message(moody.client, film["id"], "Make a page")
    log = events(moody.client, film["id"])["events"]
    (error,) = [e["data"] for e in log if e["kind"] == "error"]
    (usage,) = [e["data"] for e in log if e["kind"] == "usage"]
    print(f"{loop}: cap ${cap}, charged ${usage['cost_usd']:.4f}, {time.monotonic() - started:.1f}s of a 75 s reply")
    assert error["limit"] == "budget"
    allowed = cap / (1 + moody.sessions.margin("agent") / 100)
    print(f"{loop}: the model may cost ${allowed:.4f}, over by ${usage['cost_usd'] - allowed:.4f}")
    assert usage["cost_usd"] < allowed + 0.04
    assert len(model.requests) == 1
    if loop == MOODY:
        price = model.requests[0].model.price
        assert model.requests[0].max_tokens * price.output / 1e6 < allowed, "the request asked for no more than the cap pays for"


def test_a_turn_that_goes_on_a_long_conversation_is_not_cut_short_for_reading_it_again(moody):  # noqa: F811
    with_config(moody)
    assert moody.client.patch("/v1/me", headers=auth("alice-token"), json={"turn_budget_usd": 0.7}).status_code == 200
    film = new_project(moody.client)
    model = script(moody, MOODY, Reply([say("Read.")]))
    model.script(Reply([say("And again.")]))
    assert message(moody.client, film["id"], "A storm at sea. " * 12_000).status_code == 202
    assert message(moody.client, film["id"], "Go on").status_code == 202
    first, second = model.requests
    assert first.max_tokens == LEAST_REPLY_TOKENS, "the first reading is written to the cache, which takes most of the cap"
    assert second.max_tokens > 5 * LEAST_REPLY_TOKENS


@pytest.mark.parametrize("loop", LOOPS)
def test_a_long_call_being_written_is_shown_at_a_steady_pace_and_leaves_nothing_in_the_log(moody, loop, monkeypatch):  # noqa: F811
    monkeypatch.setattr(turn_module, "WRITING_SECONDS", 0.2)
    shown: list[tuple[float, dict[str, Any]]] = []
    written = Turn.event

    def event(self: Turn, kind: str, data: dict[str, Any]) -> None:
        if data.get("now") == "writing":
            shown.append((time.monotonic(), data))
        written(self, kind, data)

    monkeypatch.setattr(Turn, "event", event)
    film = new_project(moody.client)
    long = {"type": "tool_use", "id": "toolu_long", "name": "mcp__studio__library_list", "input": {"note": " ".join(["yyyyyyyyy"] * 400)}}
    script(moody, loop, Reply([long], delay=0.01 if loop == MOODY else 0.05), Reply([say("Done.")]))
    message(moody.client, film["id"], "Make a page")
    texts = [data["text"] for _, data in shown if data["text"]]
    gaps = [later[0] - earlier[0] for earlier, later in zip(shown, shown[1:]) if later[1]["text"]]
    assert texts and all(text.endswith("characters so far") for text in texts)
    assert all(gap >= 0.19 for gap in gaps), gaps
    assert shown[-1][1]["text"] == ""
    assert not [e for e in events(moody.client, film["id"])["events"] if e["data"].get("now") == "writing" and e["data"]["text"]]


def test_the_sdk_loop_starts_the_program_with_the_most_one_reply_may_write_under_the_cap(moody):  # noqa: F811
    assert moody.client.patch("/v1/me", headers=auth("alice-token"), json={"turn_budget_usd": 0.15}).status_code == 200
    film = new_project(moody.client)
    model = script(moody, CLAUDE_SDK, Reply([say("Done.")]))
    message(moody.client, film["id"], "Hello")
    assert 2048 <= int(model.requests[0]["options"].env["CLAUDE_CODE_MAX_OUTPUT_TOKENS"]) < 7_000


def test_what_a_stopped_turn_says_is_saved_and_left():
    facts = {"last_step": "Writing the page", "files": [f"{n}.html" for n in range(6)], "done": [], "left": ["The fish"]}
    assert progress_lines(facts) == ["Saved: 0.html, 1.html, 2.html, 3.html, and 2 more.", "Next: The fish."]
    assert progress_lines({"last_step": None, "files": [], "done": [], "left": []}) == []


@pytest.mark.parametrize("loop", LOOPS)
def test_a_running_commands_last_line_is_shown_and_leaves_nothing_in_the_log(moody, loop, monkeypatch):  # noqa: F811
    monkeypatch.setattr(agent_module, "PROGRESS_SECONDS", 0.0)
    shown: list[dict[str, Any]] = []
    written = Turn.event

    def event(self: Turn, kind: str, data: dict[str, Any]) -> None:
        if data.get("now") == "running":
            shown.append(data)
        written(self, kind, data)

    monkeypatch.setattr(Turn, "event", event)

    def run(sandbox_id: str, command: str, timeout: int, env: Any = None, progress: Any = None, **_: Any) -> tuple[int, str]:
        progress("Rendering frame 1\nRendering frame 2\n")
        return 0, "done"

    monkeypatch.setattr(moody.launcher, "exec", run)
    film = new_project(moody.client)
    engine = start_engine(moody, film["id"])["id"]
    script(moody, loop, Reply([use("engine_exec", engine_id=engine, command="render")]), Reply([say("Done.")]), *([Reply([say("Open.")])] if loop == MOODY else []))
    message(moody.client, film["id"], "Render it")
    assert [data["text"] for data in shown] == ["Rendering frame 2"]
    assert not [e for e in events(moody.client, film["id"])["events"] if e["data"].get("now") == "running"]
