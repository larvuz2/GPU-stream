# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Claude through Anthropic's own API: the neutral request as a Messages request, and its stream as steps.

A request (`AnthropicProvider.body`) is the neutral conversation as Messages
API content blocks, streamed (`stream=True` on the SDK's beta namespace, since
several of the settings below are betas). The SDK's accumulating stream
helper is not used: it parses a tool call's input as it streams and raises
on input that is not JSON, where a call the model wrote badly is to come back
as a call the loop answers with an error. So the raw events are read here
(`Reply`), each block kept as the API gave it.

What a request carries, and why:

- The system prompt as one text block with a cache breakpoint, and automatic
  caching (`cache_control` at the top) for the conversation behind it: the
  tools and the system prompt are a prefix every request of a session shares,
  and the conversation grows only at its end, so each request reads the one
  before it from the cache. The tools are sorted by name, so their order
  never changes the prefix. Both marks keep what they cache for an hour
  (`CACHE_MARK`) rather than the default five minutes, so the first request
  of a turn the person wrote after reading the last answer for a while still
  reads the conversation rather than writing it all again before its first
  token; the two share the one lifetime, as the API requires a longer-lived
  entry to come before a shorter one. A request nothing follows
  (`Request.once`) marks its system prompt alone, which others share: an
  hour's entry costs twice the input it holds.
- Moody's tools, each streaming its input as it is written
  (`eager_input_streaming`) where the client talks to Anthropic itself; the
  API then no longer validates the input, which the loop does
  (`ToolCallPart.raw`). A proxy in front of the API may reject the field, so
  it is left out there, as are the betas below that only Anthropic's own API
  is documented to take.
- Web search and web fetch as Anthropic's server tools, in the version with
  dynamic filtering on the models that take it and the basic one on others. A
  model discovered since the catalog was written (`models.Models.discovered`)
  takes it where Anthropic's list says so, and gets what the current models
  get otherwise: adaptive thinking, `drop_block`, and no refusal fallbacks,
  which a model is given only once it is known to have them.
- The effort nearest the request's that the model accepts, and thinking by
  the model's rules: adaptive (every current model thinks unless told not
  to), its summary shown where the person asked for thinking
  (`display: "summarized"`; the default shows nothing), and never a thinking
  budget, which current models reject. Where the person turned thinking off,
  a model that has an off switch gets it (`THINKING_OFF`), at the efforts it
  takes it at; Claude Fable and Claude Opus 5.5 have none and reject one.
- `drop_block` for thinking blocks whose conversation changed. A thinking
  block is valid only after the system prompt, tools, and messages it was
  written after, and Moody renders the system prompt and the tools from the
  code that runs each turn, so a deploy that changes either would make every
  resumed conversation fail with a 400 that retrying never clears (on Claude
  Fable 5.2 for every account). Dropping the stale blocks costs the model
  that reasoning once and lets the conversation go on.
- Server-side refusal fallbacks (`fallbacks: "default"`) on the models that
  have them (`FALLBACK_MODELS`): a request a safety classifier declines is
  answered by the model Anthropic recommends for that kind of decline, in the
  same call. The answer then names that model, which is the reply's model.
- Compaction on Anthropic's side where the request asks for it and the model
  can, triggered at the request's bound (at least the API's least,
  `COMPACTION_LEAST`), which the answer carries as a `compaction` block.

The reply is kept losslessly for Anthropic. Each `thinking` or
`redacted_thinking` block, signature and all, is the `ThinkingPart.opaque` of
a part that names the model that wrote it, and each server tool block,
compaction block, fallback marker, or block of a kind this module does not
know is a `ProviderPart` holding the block as it came. Thinking is sent back
only to the model that wrote it: another model cannot read it (the API drops
it, unbilled), and a block sent back must sit after exactly the conversation
it was written after, so a request leaves out the same parts for the same
model every time and each model's view of the conversation stays the
prefix its own blocks were written after. Where a fallback model answered
after the requested one had begun, the declined model's thinking and tool
calls before the last fallback marker are not kept, as the API requires of
a conversation sent back: they are the partial work of a model that no
longer answers, and only its text and paired server tool blocks go on.

A tool call is reported (`Called`) when the reply ends rather than when its
block does: a fallback marker later in the reply voids the calls before it,
and a call from a reply that ends in a refusal is not to run, so it is not
kept either. The SDK's typed errors become a `ProviderError` of the kind the
loop decides by (`failure`), including an error the API sends in the middle
of the stream.

A person may bring their own key, which is checked here before it is kept
(`key_accepted`): one listing of a single model at Anthropic's own address,
the cheapest request that needs a key Anthropic takes, and never at the
deployment's proxy (`Config.anthropic_base_url`), which holds Moody's key and
has no business seeing a person's.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from typing import Any, AsyncIterator, Collection

import anthropic
import httpx2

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
    ProviderPart,
    Request,
    ServerAnswered,
    ServerCalled,
    Step,
    StopReason,
    TextPart,
    ThinkingPart,
    ToolCallPart,
    Usage,
    nearest_effort,
    retry_after,
)

NAME = "anthropic"
# The host of Anthropic's own API, where the features only it is documented to take are asked for
FIRST_PARTY_HOST = "api.anthropic.com"
FIRST_PARTY_URL = f"https://{FIRST_PARTY_HOST}"
# How long the check of a person's own key waits for Anthropic's answer
KEY_CHECK_SECONDS = 20.0
# The most a reply writes where the request names no limit and the model allows more
DEFAULT_MAX_TOKENS = 64000
# A cache breakpoint, held for an hour (the module's docblock)
CACHE_MARK = {"type": "ephemeral", "ttl": "1h"}
# The beta of server-side refusal fallbacks, which also accepts the `fallback` blocks they leave in a conversation
FALLBACK_BETA = "server-side-fallback-2026-07-01"
# The models whose refusals a server-side fallback answers
FALLBACK_MODELS = frozenset(
    {
        "claude-fable-5-2",
        "claude-mythos-5-2",
        "claude-fable-5-1",
        "claude-mythos-5-1",
        "claude-opus-5-6",
        "claude-opus-5-5",
        "claude-opus-5",
        "claude-sonnet-5-6",
        "claude-sonnet-5-5",
    }
)
# The beta of compaction on Anthropic's side, which also accepts the `compaction` blocks it leaves
COMPACTION_BETA = "compact-2026-01-12"
# The least input, in tokens, the API takes as the point a conversation is compacted at
COMPACTION_LEAST = 50_000
# The beta that lets a request say what becomes of a thinking block whose conversation changed
BINDING_BETA = "thinking-binding-controls-2026-08-01"
BINDING = {"prefix_mismatch_behavior": "drop_block"}
# How each model that has one turns thinking off, which it takes only at effort `high` or below
THINKING_OFF: dict[str, dict[str, str]] = {
    "claude-sonnet-5-5": {"type": "between_tools"},
    "claude-haiku-5-5": {"type": "disabled"},
    "claude-opus-5": {"type": "disabled"},
    "claude-sonnet-5": {"type": "disabled"},
    "claude-opus-4-8": {"type": "disabled"},
    "claude-opus-4-7": {"type": "disabled"},
}
OFF_EFFORTS = frozenset({"low", "medium", "high"})
# The starts of the ids of the models whose web tools filter their results with code (`web_search_20260209`)
DYNAMIC_FILTERING = (
    "claude-fable-",
    "claude-mythos-",
    "claude-opus-5",
    "claude-opus-4-8",
    "claude-opus-4-7",
    "claude-opus-4-6",
    "claude-sonnet-5",
    "claude-sonnet-4-6",
)
# Each web tool by the name Moody gives it: its version with dynamic filtering, its basic version, and the capability
WEB_TOOLS = {
    "web_search": ("web_search_20260209", "web_search_20250305", "search"),
    "web_fetch": ("web_fetch_20260209", "web_fetch_20250910", "fetch"),
}
# Why a reply stopped, by its `stop_reason`; a compaction that paused the reply is sent again as it stands
STOPS: dict[str, StopReason] = {
    "end_turn": "end",
    "stop_sequence": "end",
    "tool_use": "tool_use",
    "max_tokens": "max_tokens",
    "pause_turn": "pause",
    "compaction": "pause",
    "refusal": "refusal",
}
# The stop of a reply that filled the model's context window
CONTEXT_STOP = "model_context_window_exceeded"
# Block kinds a fallback marker leaves in the conversation before it, beside paired server tool blocks
KEPT_BEFORE_FALLBACK = frozenset({"text", "fallback", "compaction"})
# Block kinds that mean the same to every Claude model, so they are sent to whichever answers
ANY_MODEL = frozenset({"fallback", "compaction", "server_tool_use"})
# Words of a 400 that says the conversation is longer than the model reads
TOO_LONG = ("prompt is too long", "context window", "context length", "too many tokens")
# What a tool call's id may hold at Anthropic, which a call another provider named can break
ID_CHARACTERS = re.compile(r"[^a-zA-Z0-9_-]")
# What Anthropic bills each web search a request runs, beside its tokens: $10 per 1,000
WEB_SEARCH_USD = 0.01


def wire_id(identifier: str) -> str:
    """A tool call's id as Anthropic takes it: letters, digits, `_`, and `-`, the same for a call and its result."""
    return ID_CHARACTERS.sub("_", identifier) or "call"


def replayable_anywhere(kind: str) -> bool:
    """Whether a provider block means the same to every Claude model: a server tool's call or result, or a marker."""
    return kind in ANY_MODEL or kind.endswith("_tool_result")


def failure(error: anthropic.APIError) -> ProviderError:
    """The failure an SDK error is, by the error's type where the API names one and by its status where not.

    An error the API sends in the middle of a stream comes after a `200`, so
    its type is all there is to go by.
    """
    if isinstance(error, anthropic.APIConnectionError):
        return ProviderError("network", f"Anthropic could not be reached: {error}")
    if not isinstance(error, anthropic.APIStatusError):
        return ProviderError("invalid", str(error))
    status = error.status_code
    kind = error.type or ""
    code = error.error_code or ""
    message = error.api_message or str(error)
    wait = retry_after(error.response.headers)
    if kind == "overloaded_error" or status == 529:
        return ProviderError("overloaded", message, wait)
    if code.endswith("spend_limit_reached"):
        return ProviderError("billing", message)
    if kind == "rate_limit_error" or status == 429:
        return ProviderError("rate_limit", message, wait)
    if kind == "authentication_error" or status == 401:
        return ProviderError("auth", message)
    if kind in ("billing_error", "permission_error") or status in (402, 403):
        return ProviderError("billing", message)
    if kind == "request_too_large" or status == 413:
        return ProviderError("context", message)
    if kind == "invalid_request_error" or status == 400:
        lowered = message.lower()
        too_long = any(words in lowered for words in TOO_LONG)
        return ProviderError("context" if too_long else "invalid", message)
    if kind in ("api_error", "timeout_error") or status in (408, 409) or status >= 500:
        return ProviderError("server", message, wait)
    return ProviderError("invalid", message)


class KeyUnchecked(Exception):
    """Anthropic could not say whether a key is good: it was not reached, or failed to answer on its side."""


def key_accepted(key: str, http_client: httpx2.Client | None = None) -> bool:
    """Whether Anthropic accepts a key, by listing one model with it at Anthropic's own address.

    The models listing (`GET /v1/models?limit=1`) is authenticated like a
    model's request but costs nothing, so a key it accepts runs Claude, and
    one it answers with `401` or `403` does not (unknown, revoked, or kept
    from the API). `http_client` is where a test stands in for the API.

    Raises:
        KeyUnchecked: Anthropic was not reached, or answered with a failure that says nothing of the key.
    """
    client = anthropic.Anthropic(
        api_key=key, base_url=FIRST_PARTY_URL, max_retries=0, timeout=KEY_CHECK_SECONDS, http_client=http_client
    )
    try:
        client.models.list(limit=1)
    except (anthropic.AuthenticationError, anthropic.PermissionDeniedError):
        return False
    except anthropic.APIError as error:
        raise KeyUnchecked(type(error).__name__) from error
    finally:
        client.close()
    return True


def content_of(parts: list[Part], model_id: str, deferred: Collection[str] = ()) -> list[dict[str, Any]]:
    """The content blocks of a message's parts for a model: everything of Anthropic's that model may be sent.

    Tool results come first, as the API requires of the message after a
    model's calls; words with no text in them are left out, since the API
    rejects an empty text block. A search's result whose finds are all among
    the request's `deferred` tools is sent as references to them, which the
    API answers for with their definitions; else it is sent as its words, since
    the API refuses a reference to a tool the request does not name.
    """
    blocks: list[dict[str, Any]] = []
    results: list[dict[str, Any]] = []
    for part in parts:
        if part["type"] == "text":
            if part["text"]:
                blocks.append({"type": "text", "text": part["text"]})
        elif part["type"] == "image":
            blocks.append(image_block(part))
        elif part["type"] == "tool_call":
            blocks.append(
                {"type": "tool_use", "id": wire_id(part["id"]), "name": part["name"], "input": part["arguments"]}
            )
        elif part["type"] == "tool_result":
            result: dict[str, Any] = {"type": "tool_result", "tool_use_id": wire_id(part["id"])}
            content = [
                {"type": "text", "text": piece["text"]} if piece["type"] == "text" else image_block(piece)
                for piece in part["content"]
                if piece["type"] != "text" or piece["text"]
            ]
            references = part.get("references")
            if references and all(name in deferred for name in references):
                content = [{"type": "tool_reference", "tool_name": name} for name in references]
            if content:
                result["content"] = content
            if part["is_error"]:
                result["is_error"] = True
            results.append(result)
        elif part["type"] == "thinking":
            if part["provider"] == NAME and part["model"] == model_id and isinstance(part["opaque"], dict):
                blocks.append(part["opaque"])
        elif part["type"] == "provider":
            if part["provider"] == NAME and part["model"] in ("", model_id) and isinstance(part["data"], dict):
                blocks.append(part["data"])
    return [*results, *blocks]


def image_block(part: dict[str, Any]) -> dict[str, Any]:
    """A picture as an image block of its bytes."""
    return {"type": "image", "source": {"type": "base64", "media_type": part["media_type"], "data": part["data"]}}


@dataclass
class Block:
    """One content block of a reply as it streams: the block as the API gives it, and what is still being written.

    `writer` is the model that wrote it, which a fallback marker before it
    changes. `opened` is whether the page was told of it (`Opened`).
    """

    data: dict[str, Any]
    writer: str
    json: str = ""
    opened: bool = False


@dataclass
class Reply:
    """A reply as its events come: its blocks in order, the model writing it, why it stopped, and what it used."""

    model: str
    id: str = ""
    blocks: dict[int, Block] = field(default_factory=dict)
    stop: str | None = None
    usage: dict[str, Any] = field(default_factory=dict)

    def take(self, event: Any) -> list[Step]:
        """The steps one event of the stream makes."""
        kind = event.type
        if kind == "message_start":
            message = event.message
            self.id = message.id
            self.model = message.model or self.model
            self.usage = message.usage.to_dict(mode="json", warnings=False) if message.usage else {}
            return [Began(self.id)]
        if kind == "content_block_start":
            return self.started(event.index, event.content_block.to_dict(mode="json", warnings=False))
        if kind == "content_block_delta":
            return self.grew(event.index, event.delta.to_dict(mode="json", warnings=False))
        if kind == "content_block_stop":
            return self.stopped(event.index)
        if kind == "message_delta":
            self.stop = event.delta.stop_reason or self.stop
            delta = event.usage.to_dict(mode="json", warnings=False) if event.usage else {}
            self.usage.update({key: value for key, value in delta.items() if value is not None})
        return []

    def started(self, index: int, data: dict[str, Any]) -> list[Step]:
        """A block began; a fallback marker hands the rest of the reply to the model it names."""
        kind = data.get("type")
        if kind == "fallback":
            self.model = str((data.get("to") or {}).get("model") or self.model)
        block = Block(data, self.model)
        self.blocks[index] = block
        if kind == "text":
            block.opened = True
            steps: list[Step] = [Opened(index, "text")]
            if data.get("text"):
                steps.append(Grew(index, data["text"]))
            return steps
        if kind == "thinking" and data.get("thinking"):
            block.opened = True
            return [Opened(index, "thinking"), Grew(index, data["thinking"])]
        if kind == "tool_use":
            return [Drafting(index, "")]
        if kind in ("web_search_tool_result", "web_fetch_tool_result"):
            return [answered(data)]
        return []

    def grew(self, index: int, delta: dict[str, Any]) -> list[Step]:
        """A block went on: words shown as they come, a call's input gathered, a signature or summary set."""
        block = self.blocks.get(index)
        if block is None:
            return []
        data = block.data
        kind = delta.get("type")
        if kind == "text_delta":
            data["text"] = data.get("text", "") + delta.get("text", "")
            return [Grew(index, delta["text"])] if delta.get("text") else []
        if kind == "thinking_delta":
            words = delta.get("thinking", "")
            data["thinking"] = data.get("thinking", "") + words
            if not words:
                return []
            steps: list[Step] = [] if block.opened else [Opened(index, "thinking")]
            block.opened = True
            return [*steps, Grew(index, words)]
        if kind == "signature_delta":
            data["signature"] = delta.get("signature", "")
        elif kind == "input_json_delta":
            block.json += delta.get("partial_json", "")
            if data.get("type") == "tool_use":
                return [Drafting(index, delta.get("partial_json", ""))]
        elif kind == "compaction_delta":
            data["content"] = delta.get("content")
            if delta.get("encrypted_content") is not None:
                data["encrypted_content"] = delta["encrypted_content"]
        return []

    def stopped(self, index: int) -> list[Step]:
        """A block is whole: its input parsed, and a server tool's start reported."""
        block = self.blocks.get(index)
        if block is None:
            return []
        data = block.data
        if block.json:
            parsed = decoded(block.json)
            if isinstance(parsed, dict):
                data["input"] = parsed
            elif data.get("type") != "tool_use":
                data["input"] = {}
        steps: list[Step] = [Closed(index)] if block.opened else []
        if data.get("type") == "server_tool_use" and data.get("name") in WEB_TOOLS:
            arguments = data.get("input") if isinstance(data.get("input"), dict) else {}
            steps.append(ServerCalled(str(data.get("id")), str(data["name"]), arguments))
        return steps

    def counted(self) -> Usage:
        """What the request used: the answer's tokens, those of a compaction it ran, which the totals leave out, and its searches.

        Anthropic bills each web search a request ran beside its tokens
        (`WEB_SEARCH_USD`), counted in the usage the last `message_delta`
        carries (`server_tool_use.web_search_requests`), which is the
        request's whole count; a web fetch costs its tokens alone.
        """
        usage = self.usage
        compactions = [
            entry for entry in usage.get("iterations") or [] if isinstance(entry, dict) and entry.get("type") == "compaction"
        ]

        def total(key: str) -> int:
            return int(usage.get(key) or 0) + sum(int(entry.get(key) or 0) for entry in compactions)

        server = usage.get("server_tool_use")
        searches = int((server or {}).get("web_search_requests") or 0) if isinstance(server, dict) else 0
        return Usage(
            input_tokens=total("input_tokens"),
            output_tokens=total("output_tokens"),
            cache_read_tokens=total("cache_read_input_tokens"),
            cache_write_tokens=total("cache_creation_input_tokens"),
            fees_usd=searches * WEB_SEARCH_USD,
        )

    def parts(self, stop: StopReason) -> list[Part]:
        """The parts to keep of the reply, in the order the model wrote them.

        Before the last fallback marker, only text, markers, compaction, and
        server tool blocks with their results are kept; a call is not kept
        from a reply that was declined.
        """
        order = sorted(self.blocks)
        boundary = max((index for index in order if self.blocks[index].data.get("type") == "fallback"), default=-1)
        answered_ids = {block.data.get("tool_use_id") for block in self.blocks.values() if "tool_use_id" in block.data}
        parts: list[Part] = []
        for index in order:
            block = self.blocks[index]
            data = block.data
            kind = str(data.get("type"))
            if index < boundary and not (
                kind in KEPT_BEFORE_FALLBACK
                or kind.endswith("_tool_result")
                or (kind == "server_tool_use" and data.get("id") in answered_ids)
            ):
                continue
            if kind == "text":
                if data.get("text"):
                    text: TextPart = {"type": "text", "text": data["text"]}
                    parts.append(text)
            elif kind in ("thinking", "redacted_thinking"):
                thinking: ThinkingPart = {
                    "type": "thinking",
                    "text": str(data.get("thinking") or ""),
                    "provider": NAME,
                    "model": block.writer,
                    "opaque": data,
                }
                parts.append(thinking)
            elif kind == "tool_use":
                if stop != "refusal":
                    parts.append(tool_call(data, block.json))
            else:
                kept: ProviderPart = {
                    "type": "provider",
                    "provider": NAME,
                    "model": "" if replayable_anywhere(kind) else block.writer,
                    "data": data,
                }
                parts.append(kept)
        return parts

    def end(self) -> list[Step]:
        """The reply's last steps: each call it made, then the message to keep, why it stopped, and what it used.

        Raises:
            ProviderError: The reply filled the model's context window, or the
                stream ended before the API said why the reply stopped.
        """
        if self.stop == CONTEXT_STOP:
            raise ProviderError("context", "The conversation no longer fits the model's context window.")
        if self.stop is None:
            raise ProviderError("network", "The reply from Anthropic ended before it was whole.")
        stop = STOPS.get(self.stop, "end")
        parts = self.parts(stop)
        message: Message = {"id": self.id, "role": "assistant", "parts": parts, "model": self.model}
        calls: list[Step] = [Called(part) for part in parts if part["type"] == "tool_call"]
        compacted = any(part["type"] == "provider" and part["data"].get("type") == "compaction" for part in parts)
        return [*calls, Ended(message, stop, self.counted(), compacted)]


def decoded(text: str) -> Any:
    """A JSON value, or nothing where the text is not one."""
    try:
        return json.loads(text)
    except ValueError:
        return None


def tool_call(data: dict[str, Any], written: str) -> ToolCallPart:
    """A whole `tool_use` block as a call: its input parsed, or kept as written where it is not a JSON object."""
    call: ToolCallPart = {"type": "tool_call", "id": str(data["id"]), "name": str(data["name"]), "arguments": {}}
    if not written:
        start = data.get("input")
        call["arguments"] = start if isinstance(start, dict) else {}
        return call
    parsed = decoded(written)
    if isinstance(parsed, dict):
        call["arguments"] = parsed
    else:
        call["raw"] = written
    return call


def answered(data: dict[str, Any]) -> ServerAnswered:
    """The end of a web search or fetch from its result block: whether it worked, and the pages it found.

    A search that worked holds a list of results and one that failed an
    error object; a fetch holds its page or an error object.
    """
    content = data.get("content")
    identifier = str(data.get("tool_use_id"))
    if isinstance(content, list):
        titles = [str(item.get("title") or item.get("url")) for item in content if isinstance(item, dict)]
        return ServerAnswered(identifier, True, " · ".join(title for title in titles[:3] if title))
    if isinstance(content, dict) and content.get("type") == "web_fetch_result":
        document = content.get("content") if isinstance(content.get("content"), dict) else {}
        return ServerAnswered(identifier, True, str(document.get("title") or content.get("url") or ""))
    code = content.get("error_code") if isinstance(content, dict) else None
    return ServerAnswered(identifier, False, str(code or ""))


class AnthropicProvider:
    """Claude behind the neutral form (`providers.Provider`), through the official SDK with no retries of its own.

    The loop retries, so the SDK's own retries would only multiply its
    waits. `client` is where a test stands in for the API.
    """

    name = NAME

    def __init__(self, key: str, base_url: str = "", client: anthropic.AsyncAnthropic | None = None) -> None:
        self.owned = client is None
        self.client = client or anthropic.AsyncAnthropic(
            api_key=key,
            base_url=base_url or FIRST_PARTY_URL,
            max_retries=0,
        )
        self.first_party = self.client.base_url.host == FIRST_PARTY_HOST
        self.defers = self.first_party

    def thinking(self, request: Request, effort: str | None) -> dict[str, Any] | None:
        """How the model thinks: adaptively, shown or not, or off where the person turned it off and the model can be."""
        model = request.model
        if "thinking" not in model.can:
            return None
        if not request.thinking and model.id in THINKING_OFF and (effort is None or effort in OFF_EFFORTS):
            return dict(THINKING_OFF[model.id])
        config: dict[str, Any] = {"type": "adaptive"}
        if request.thinking:
            config["display"] = "summarized"
        if self.first_party:
            config["block_binding"] = BINDING
        return config

    def body(self, request: Request) -> tuple[dict[str, Any], list[str]]:
        """The Messages request for a neutral one, and the betas it needs."""
        model = request.model
        messages = []
        deferred = {tool.name for tool in request.tools if tool.deferred} if self.first_party else set()
        for message in request.messages:
            content = content_of(message["parts"], model.id, deferred)
            if content:
                messages.append({"role": message["role"], "content": content})
        params: dict[str, Any] = {
            "model": model.id,
            "max_tokens": request.max_tokens or min(model.max_output, DEFAULT_MAX_TOKENS),
            "messages": messages,
        }
        if not request.once:
            params["cache_control"] = CACHE_MARK
        if request.system:
            params["system"] = [{"type": "text", "text": request.system, "cache_control": CACHE_MARK}]
        tools: list[dict[str, Any]] = []
        for tool in sorted(request.tools, key=lambda tool: (tool.late, tool.name)):
            definition: dict[str, Any] = {
                "name": tool.name,
                "description": tool.description,
                "input_schema": tool.input_schema,
            }
            if self.first_party:
                definition["eager_input_streaming"] = True
            if tool.name in deferred:
                definition["defer_loading"] = True
            tools.append(definition)
        dynamic = model.filters if model.discovered else model.id.startswith(DYNAMIC_FILTERING)
        for name, (filtering, basic, capability) in WEB_TOOLS.items():
            if name in request.server_tools and capability in model.can:
                tools.append({"type": filtering if dynamic else basic, "name": name})
        if tools:
            params["tools"] = tools
        effort = nearest_effort(request.effort, model.efforts)
        if effort:
            params["output_config"] = {"effort": effort}
        thinking = self.thinking(request, effort)
        if thinking:
            params["thinking"] = thinking
        sent = {block.get("type") for message in messages for block in message["content"]}
        betas = []
        if self.first_party and model.id in FALLBACK_MODELS:
            params["fallbacks"] = "default"
            betas.append(FALLBACK_BETA)
        elif "fallback" in sent:
            betas.append(FALLBACK_BETA)
        if request.compact and "compaction" in model.can:
            trigger = {"type": "input_tokens", "value": max(request.compact, COMPACTION_LEAST)}
            params["context_management"] = {"edits": [{"type": "compact_20260112", "trigger": trigger}]}
            betas.append(COMPACTION_BETA)
        elif "compaction" in sent:
            betas.append(COMPACTION_BETA)
        if thinking and "block_binding" in thinking:
            betas.append(BINDING_BETA)
        return params, betas

    async def stream(self, request: Request) -> AsyncIterator[Step]:
        """Ask the model and yield its reply as it comes, ending with one `Ended`.

        Raises:
            ProviderError: Anthropic did not answer, before or during the reply.
        """
        params, betas = self.body(request)
        if betas:
            params["betas"] = betas
        reply = Reply(model=request.model.id)
        try:
            events = await self.client.beta.messages.create(**params, stream=True)
            async with events:
                async for event in events:
                    for step in reply.take(event):
                        yield step
        except anthropic.APIError as error:
            raise failure(error) from error
        except httpx2.HTTPError as error:
            raise ProviderError("network", f"The reply from Anthropic was cut off: {error}") from error
        for step in reply.end():
            yield step

    async def aclose(self) -> None:
        """Let go of the connections the provider holds, where it made its own client."""
        if self.owned:
            await self.client.close()
