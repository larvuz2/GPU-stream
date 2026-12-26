# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""A stand-in for a model's provider, for tests: the `providers.Provider` protocol answered from a script.

`ScriptedProvider` takes the place of the adapters (`provider_anthropic.py`,
`provider_openrouter.py`) for the Moody loop, as `scripted_loop.ScriptedLoop`
takes the place of the Claude Agent SDK for the other: each request takes the
next scripted reply, or the reply a step makes of the request, and is
recorded as the loop made it. A reply is written as the SDK's stand-in's are,
the Messages API's content blocks (`scripted_loop.Reply`, or this module's
`Reply`, which adds what only this loop meets), so one script runs on either
loop and a test can hold the two to the same events.

A reply becomes the steps an adapter yields: it begins, each block of words
or reasoning opens, grows a word at a time (`Reply.delay` apart), and
closes, each call is whole, and it ends with the message to keep, why it
stopped, and what it used. A call is translated by the name the SDK's loop
gives its tool: one of Moody's (`mcp__moody__<name>`) is a call by Moody's
own name, `WebSearch` and `WebFetch` are server tools the provider runs (a
start, an answer, and a block of the provider's own in the message), and the
rest (`Skill`, `Read`, `Agent`) keep their names. A reply whose only calls
were server tools stops as a paused one does, so the loop asks again, which
is where the SDK's loop would have sent the server tool's result. A block may
carry `raw` in place of an input, the text a model wrote that is not JSON. A
`compaction` block is the provider compacting the conversation on its own
side: kept as its block, and the reply's end says it compacted.

A failure (`Reply.error`) is a `ProviderError` of the kind it names, in the
SDK's spelling or the provider's, raised before the reply or after `after`
of its blocks. Subagents and the summary of a compaction are scripted apart,
by a piece of the system prompt their requests carry (`script_agent`). So is
the line a turn writes at once for a message sent while it works
(`replying.py`, by `REPLY_MARK`), which a turn asks for beside its own
requests: where a test scripts none, the request fails as a provider that
does not answer and is not recorded, so the turn writes no line and the
agent's own script is not touched.
"""

from __future__ import annotations

import copy
import itertools
import json
from dataclasses import dataclass, replace
from typing import Any, AsyncIterator, Callable

import anyio

import scripted_loop
from replying import REPLY_SYSTEM
from providers import (
    Began,
    Called,
    Closed,
    Drafting,
    Ended,
    Grew,
    Message,
    Opened,
    Part,
    ProviderError,
    Request,
    ServerAnswered,
    ServerCalled,
    Step,
    ToolCallPart,
    Usage,
)

# The prefix the SDK's loop puts before Moody's tools, which a script's calls are written with
PREFIX = "mcp__moody__"
# The SDK's names for the server tools, by Moody's
SERVER_NAMES = {"WebSearch": "web_search", "WebFetch": "web_fetch"}
# A failure's kind as the SDK's stand-in names it, by the kind a provider's failure has
KINDS = {
    "rate_limit": "rate_limit",
    "server_error": "server",
    "authentication_failed": "auth",
    "billing_error": "billing",
    "invalid_request": "invalid",
}
# Why a reply stopped as the Messages API says it, by the neutral reason
STOPS = {
    "end_turn": "end",
    "tool_use": "tool_use",
    "max_tokens": "max_tokens",
    "refusal": "refusal",
    "pause_turn": "pause",
    "model_context_window_exceeded": "context",
}
# What one request of the scripted model uses where its reply says nothing, as `scripted_loop` counts one
REQUEST_USAGE = Usage(input_tokens=100, output_tokens=20)


@dataclass
class Reply:
    """One answer of the scripted model, as `scripted_loop.Reply` and then some.

    `usage` is what the request used (the provider's `usage` where it is
    not given). `error` makes it a failure of that kind instead, with
    `retry_after`, raised after `after` of its blocks were streamed where
    that is given, else before the reply begins.
    """

    content: list[dict[str, Any]]
    stop_reason: str | None = None
    error: str | None = None
    delay: float = 0.0
    usage: Usage | None = None
    retry_after: float | None = None
    after: int | None = None


Scripted = Reply | scripted_loop.Reply | Callable[[Request], "Reply | scripted_loop.Reply"]


def reply(*blocks: dict[str, Any], stop: str | None = None, **more: Any) -> Reply:
    """A reply of these blocks."""
    return Reply(content=list(blocks), stop_reason=stop, **more)


def failing(kind: str, retry_after: float | None = None, after: int | None = None) -> Reply:
    """A request the provider does not answer, of a kind, where it says how long to wait."""
    return Reply(content=[], error=kind, retry_after=retry_after, after=after)


# A piece of the system prompt every request for a reply at once carries (`replying.REPLY_SYSTEM`)
REPLY_MARK = REPLY_SYSTEM.split("{brand}")[1].split(".")[0]


class ScriptedProvider:
    """A provider whose model is a script: the factory's answer for every model, recording what each request was."""

    name = "scripted"

    def __init__(self) -> None:
        self.steps: list[Scripted] = []
        # Replies for the requests whose system prompt holds a piece of text: a subagent's, or a summary's
        self.agent_steps: dict[str, list[Scripted]] = {}
        self.requests: list[Request] = []
        self.ids = itertools.count(1)
        self.closed = 0
        # What a request uses where its reply says nothing: a test that holds both loops to one cost gives the SDK
        # stand-in's own figure
        self.usage = REQUEST_USAGE
        # The requests the script had no reply for, which breaks a turn; a test that means it to says so
        self.ran_dry: list[Request] = []

    def script(self, *steps: Scripted) -> None:
        """Add replies for the agent's own next requests."""
        self.steps.extend(steps)

    def script_agent(self, marker: str, *steps: Scripted) -> None:
        """Add replies for the next requests whose system prompt holds `marker`."""
        self.agent_steps.setdefault(marker, []).extend(steps)

    def asked(self, marker: str | None = None) -> list[Request]:
        """The requests made, or those whose system prompt holds `marker`."""
        return [request for request in self.requests if marker is None or marker in request.system]

    def queue(self, request: Request) -> list[Scripted]:
        """The replies a request takes the next of: a marked queue its system prompt matches, else the agent's own."""
        for marker, steps in self.agent_steps.items():
            if marker in request.system:
                return steps
        return self.steps

    async def aclose(self) -> None:
        self.closed += 1

    async def stream(self, request: Request) -> AsyncIterator[Step]:
        """Answer a request with the next scripted reply, as an adapter's steps.

        Raises:
            ProviderError: The reply is scripted as a failure.
            RuntimeError: The script has no reply left for the request.
        """
        if REPLY_MARK in request.system and not self.agent_steps.get(REPLY_MARK):
            raise ProviderError("overloaded", "no reply at once is scripted")
        self.requests.append(replace(request, messages=copy.deepcopy(request.messages)))
        steps = self.queue(request)
        if not steps:
            self.ran_dry.append(request)
            raise RuntimeError("the script has no reply left for this request")
        step = steps.pop(0)
        scripted = step(request) if callable(step) else step
        given = scripted if isinstance(scripted, Reply) else converted(scripted)
        failure = (
            ProviderError(KINDS.get(given.error, given.error), f"scripted {given.error}", given.retry_after)
            if given.error
            else None
        )
        if failure is not None and given.after is None:
            raise failure
        message_id = f"msg_{next(self.ids):04d}"
        model = request.model.id
        parts: list[Part] = []
        calls = served = 0
        compacted = False
        yield Began(message_id)
        for index, block in enumerate(given.content):
            if failure is not None and index >= (given.after or 0):
                raise failure
            kind = block["type"]
            if kind in ("text", "thinking"):
                words = block.get("text", block.get("thinking", ""))
                yield Opened(index, kind)
                for piece in pieces(words):
                    if given.delay:
                        await anyio.sleep(given.delay)
                    yield Grew(index, piece)
                yield Closed(index)
                parts.append(
                    {"type": "text", "text": words}
                    if kind == "text"
                    else {
                        "type": "thinking",
                        "text": words,
                        "provider": self.name,
                        "model": model,
                        "opaque": block.get("signature", ""),
                    }
                )
            elif kind == "compaction":
                compacted = True
                parts.append({"type": "provider", "provider": self.name, "model": "", "data": block})
            elif kind == "tool_use" and block["name"] in SERVER_NAMES:
                served += 1
                tool = SERVER_NAMES[block["name"]]
                yield ServerCalled(block["id"], tool, block["input"])
                yield ServerAnswered(block["id"], True, f"(scripted {tool}: {block['input']})")
                parts.append({"type": "provider", "provider": self.name, "model": "", "data": {"server_tool": block}})
            elif kind == "tool_use":
                calls += 1
                call: ToolCallPart = {
                    "type": "tool_call",
                    "id": block["id"],
                    "name": block["name"].removeprefix(PREFIX),
                    "arguments": {} if "raw" in block else block["input"],
                }
                if "raw" in block:
                    call["raw"] = block["raw"]
                for piece in pieces(block.get("raw") or json.dumps(call["arguments"])):
                    if given.delay:
                        await anyio.sleep(given.delay)
                    yield Drafting(index, piece)
                yield Called(call)
                parts.append(call)
        if failure is not None:
            raise failure
        stop = STOPS.get(given.stop_reason or "", given.stop_reason) or (
            "tool_use" if calls else "pause" if served else "end"
        )
        kept: Message = {"id": message_id, "role": "assistant", "parts": parts, "model": model}
        yield Ended(kept, stop, given.usage or self.usage, compacted)


def converted(given: scripted_loop.Reply) -> Reply:
    """A reply written for the SDK's stand-in, as this one takes it."""
    return Reply(content=given.content, stop_reason=given.stop_reason, error=given.error, delay=given.delay)


def pieces(text: str) -> list[str]:
    """Text as a stream gives it: a word at a time, with the spaces kept."""
    found = [word + " " for word in text.split(" ")]
    if found:
        found[-1] = found[-1][:-1]
    return [piece for piece in found if piece]
