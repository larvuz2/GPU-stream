# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""What Moody's own loop says to a model and hears back, whichever company's model it is.

The Moody loop (`own_loop.py`) runs a turn as a cycle: ask the model, run the
tools it calls, give it their results, ask again. Everything it says to a
model is a `Request` and everything it hears back is a stream of `Step`s, in
the neutral form this module defines; an adapter (`provider_anthropic.py`,
`provider_openrouter.py`) turns one into the wire format of one provider and
back. So the loop, the transcript (`history.py`), and the events the page
draws never see a provider's own types, and a model of another provider is a
new adapter, not a change to the loop.

The conversation is kept in this form too (`Message`), as plain JSON, so a
transcript written while one model answered is read back when another does.
Most of it means the same to every provider: text, pictures, tool calls, and
their results. Two kinds of part do not. A model's reasoning (`ThinkingPart`)
comes with whatever its provider needs to accept it back (a signature, an
encrypted record), and is valid only in a request to the same provider and
model; and a block a provider ran itself (a web search it made, a compaction
of the conversation, a fallback marker: `ProviderPart`) means something only
to that provider. Each carries the provider and model that wrote it, and an
adapter leaves out, unsent, every such part another wrote. The loop never
edits a message once it is kept: a request is the transcript as it stands,
which is what lets a provider's cache of the conversation, and its check that
replayed reasoning belongs to the conversation, hold.

A provider's failure is a `ProviderError` of a `kind` the loop decides by:
what it waits and retries, what it falls back from, and what it tells the
person.
"""

from __future__ import annotations

from dataclasses import dataclass, field, replace
from email.utils import parsedate_to_datetime
from time import time
from typing import Any, AsyncIterator, Literal, NotRequired, Protocol, TypedDict

import anyio

from models import EFFORTS, Model

# The tools a provider may run on its own side, by the name Moody gives each (`turn.BUILT_INS`)
SERVER_TOOLS = ("web_search", "web_fetch")


class TextPart(TypedDict):
    """Words: the person's, a tool result's, or the model's answer."""

    type: Literal["text"]
    text: str


class ImagePart(TypedDict):
    """A picture, as base64 with its media type (`image/jpeg`, `image/png`)."""

    type: Literal["image"]
    media_type: str
    data: str


class ThinkingPart(TypedDict):
    """The model's reasoning, as far as its provider shows it, and what the provider needs to accept it back.

    `text` is what the page shows (a summary on models that give no more).
    `opaque` is the provider's own record of it (Anthropic's signature, an
    OpenRouter `reasoning_details` entry), sent back unchanged, and only to
    the `provider` and `model` that wrote it.
    """

    type: Literal["thinking"]
    text: str
    provider: str
    model: str
    opaque: Any


class ToolCallPart(TypedDict):
    """A call of a tool the model made: its id, the tool's name, and its input.

    `arguments` is the input parsed. Where the model wrote input that is not a
    JSON object, it is `{}` and `raw` holds what was written, so the loop
    answers the call with an error rather than running it.
    """

    type: Literal["tool_call"]
    id: str
    name: str
    arguments: dict[str, Any]
    raw: NotRequired[str]


class ToolResultPart(TypedDict):
    """What a call gave back, by the call's id: words and pictures, and whether it failed."""

    type: Literal["tool_result"]
    id: str
    content: list[TextPart | ImagePart]
    is_error: bool
    # A search's finds, which a provider that holds definitions back is sent as references to them
    references: NotRequired[list[str]]


class ProviderPart(TypedDict):
    """A block only its provider understands, kept so that it can be sent back to that provider.

    A web search or fetch the provider ran, the summary its own compaction
    made of the conversation, a marker of a model it fell back to. `model` is
    empty where the block is valid for any model of the provider.
    """

    type: Literal["provider"]
    provider: str
    model: str
    data: Any


Part = TextPart | ImagePart | ThinkingPart | ToolCallPart | ToolResultPart | ProviderPart


class Message(TypedDict):
    """One message of a conversation, as the transcript keeps it.

    A `user` message holds the person's words, the project's state, the
    results of the calls of the message before it, and notes of the loop's
    own. An `assistant` message holds what the model wrote: text, reasoning,
    calls, and its provider's blocks; `model` names the model that wrote it.
    """

    id: str
    role: Literal["user", "assistant"]
    parts: list[Part]
    model: NotRequired[str]


@dataclass(frozen=True)
class ToolDefinition:
    """A tool as the model is told of it: its name, what it does, and its input as JSON Schema."""

    name: str
    description: str
    input_schema: dict[str, Any]
    # Kept out of what the model reads until a search names it, by a provider that can (`Provider.defers`)
    deferred: bool = False
    # When the tool was loaded, after those the request began with: the order it is sent in, so the beginning stays
    late: int = 0


@dataclass
class Request:
    """One request of the loop to a model.

    `server_tools` names the tools of `SERVER_TOOLS` the provider is to run on
    its own side, offered beside `tools`. `effort` is one of `low`, `medium`,
    `high`, `xhigh`, `max`; an adapter takes the nearest its model accepts.
    `max_tokens` of `None` is the most the adapter's model writes. `compact`
    asks the provider to compact the conversation on its own side, where the
    model can (`can` holds `compaction`), once a request's input reaches that
    many tokens; its answer then carries the summary as a `ProviderPart`.
    Zero asks for none. `once` says that no request follows this one, so its
    conversation is not kept in the provider's cache, which is billed above
    plain input and which nothing would read. `cache_key` names the
    conversation, the same at every request of it and different for every
    other, for a provider that routes its cache by one; it says nothing of who
    or what the conversation is.
    """

    model: Model
    system: str
    messages: list[Message]
    tools: list[ToolDefinition] = field(default_factory=list)
    server_tools: frozenset[str] = frozenset()
    effort: str = "high"
    thinking: bool = True
    max_tokens: int | None = None
    compact: int = 0
    once: bool = False
    cache_key: str = ""


@dataclass(frozen=True)
class Usage:
    """What one request used, and what it cost where the provider says so.

    `input_tokens` counts only what was neither read from nor written to the
    cache. `cost_usd` is the provider's own figure, or `None` where it gives
    none and the loop prices the tokens itself (`priced`). `fees_usd` is what
    the provider bills the request beside its tokens, in dollars (Anthropic's
    web searches), which `priced` adds to the tokens' cost; a provider's own
    figure already holds it.
    """

    input_tokens: int = 0
    output_tokens: int = 0
    cache_read_tokens: int = 0
    cache_write_tokens: int = 0
    cost_usd: float | None = None
    fees_usd: float = 0.0


StopReason = Literal["end", "tool_use", "max_tokens", "refusal", "pause", "context"]


@dataclass(frozen=True)
class Began:
    """A reply began; `message_id` names it, and the blocks of the page's answer after it."""

    message_id: str


@dataclass(frozen=True)
class Opened:
    """A block of words or reasoning began at a place of the reply."""

    index: int
    kind: Literal["text", "thinking"]


@dataclass(frozen=True)
class Grew:
    """A block went on by some text."""

    index: int
    text: str


@dataclass(frozen=True)
class Closed:
    """A block is whole."""

    index: int


@dataclass(frozen=True)
class Drafting:
    """The input of the call at a place of the reply went on by some text, as the model writes it; empty as it begins.

    The place is the call's own among the reply's calls, apart from the places
    of its blocks of words and reasoning.
    """

    index: int
    text: str


@dataclass(frozen=True)
class Called:
    """A call of one of the loop's tools, whole: its input is all written."""

    call: ToolCallPart


@dataclass(frozen=True)
class ServerCalled:
    """The provider started one of its own tools (`SERVER_TOOLS`), with the input the model gave it."""

    id: str
    tool: str
    arguments: dict[str, Any]


@dataclass(frozen=True)
class ServerAnswered:
    """One of the provider's own tools ended: whether it worked, and a line on what it found."""

    id: str
    ok: bool
    summary: str


@dataclass(frozen=True)
class Ended:
    """The reply is over: the whole message to keep, why it stopped, and what it used.

    `stop` is `tool_use` where the loop is to run `Called` calls, `pause`
    where the provider stopped a long turn of its own tools and is to be sent
    the conversation again as it stands, `context` where the conversation no
    longer fits the model. `compacted` says the provider compacted the
    conversation on its own side in this reply: what came before its
    compaction block is not read by the model again.
    """

    message: Message
    stop: StopReason
    usage: Usage
    compacted: bool = False


Step = Began | Opened | Grew | Closed | Drafting | Called | ServerCalled | ServerAnswered | Ended

FailureKind = Literal["rate_limit", "overloaded", "auth", "billing", "invalid", "context", "server", "network"]


class ProviderError(Exception):
    """A request a provider did not answer.

    `kind` is what the loop decides by: `rate_limit`, `overloaded`, `server`,
    and `network` are waited out and retried (`retry_after` seconds where the
    provider says how long), then fallen back from; `context` is a
    conversation too long for the model, compacted and sent again; the
    others end the turn with what the person is told.
    """

    def __init__(self, kind: FailureKind, message: str, retry_after: float | None = None) -> None:
        super().__init__(message)
        self.kind = kind
        self.retry_after = retry_after


class Provider(Protocol):
    """One company's models behind the neutral form: a request in, its reply as steps out."""

    name: str
    # Whether a request may name a tool the model does not read yet (`ToolDefinition.deferred`)
    defers: bool = False

    def stream(self, request: Request) -> AsyncIterator[Step]:
        """Ask the model and yield its reply as it comes, ending with one `Ended`.

        Raises:
            ProviderError: The provider did not answer, before or during the reply.
        """

    async def aclose(self) -> None:
        """Let go of the connections the provider holds."""


async def answer(provider: Provider, request: Request) -> str:
    """The words a model answers one request with, the provider let go of after.

    For a question asked beside a turn rather than in one, which keeps no
    conversation and runs no tool: a project's name (`naming.py`), a line for
    a message sent while the agent works (`replying.py`).

    Raises:
        ProviderError: The provider did not answer.
    """
    return (await answered(provider, request))[0]


async def answered(provider: Provider, request: Request) -> tuple[str, Usage]:
    """The words a model answers one request with and what the request used, the provider let go of after.

    `answer`, for a question whose model use is charged: the reading of a
    picture a person posts (`seeing.py`). Nothing follows it, so it is asked
    as the one request it is (`Request.once`).

    Raises:
        ProviderError: The provider did not answer.
    """
    try:
        async for step in provider.stream(replace(request, once=True)):
            if isinstance(step, Ended):
                words = "".join(part["text"] for part in step.message["parts"] if part["type"] == "text")
                return words, step.usage
    finally:
        # A request given up on (a reading past its time) still lets go of its connections
        with anyio.CancelScope(shield=True):
            await provider.aclose()
    return "", Usage()


def priced(model: Model, usage: Usage) -> float:
    """What a request cost in dollars: the provider's own figure, else its tokens at the model's prices and its fees (`Usage.fees_usd`)."""
    if usage.cost_usd is not None:
        return usage.cost_usd
    price = model.price
    prompt = usage.input_tokens + usage.cache_read_tokens + usage.cache_write_tokens
    times = price.long_times if price.long_over and prompt > price.long_over else 1.0
    return times * (
        usage.input_tokens * price.input
        + usage.output_tokens * price.output
        + usage.cache_read_tokens * price.cache_read
        + usage.cache_write_tokens * price.cache_write
    ) / 1_000_000 + usage.fees_usd


def nearest_effort(effort: str, accepted: tuple[str, ...] | None) -> str | None:
    """The reasoning effort a model accepts that is nearest the one asked for, the lower of two as near.

    `accepted` is the model's efforts (`Model.efforts`), or `None` where it
    names none, in which case no effort is sent. `none` turns reasoning off,
    so it is never chosen as the nearest to a level that reasons.
    """
    if not accepted:
        return None
    if effort in accepted:
        return effort
    ranks = {name: place for place, name in enumerate(reversed(EFFORTS))}
    wanted = ranks.get(effort, ranks["high"])
    choices = [name for name in accepted if name in ranks and name != "none"]
    if not choices:
        return None
    return min(choices, key=lambda name: (abs(ranks[name] - wanted), ranks[name]))


def retry_after(headers: Any) -> float | None:
    """How long a provider asks to be left before the next request, in seconds, from its `retry-after-ms` or `Retry-After` header.

    `headers` is a response's headers, of whichever HTTP client the adapter uses.
    """
    milliseconds = headers.get("retry-after-ms")
    if milliseconds:
        try:
            return max(float(milliseconds) / 1000, 0.0)
        except ValueError:
            pass
    value = headers.get("retry-after")
    if not value:
        return None
    try:
        return max(float(value), 0.0)
    except ValueError:
        pass
    try:
        return max(parsedate_to_datetime(value).timestamp() - time(), 0.0)
    except (TypeError, ValueError):
        return None
