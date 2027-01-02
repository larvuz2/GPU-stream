# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Any tool-capable model on OpenRouter: the neutral request as a Chat Completions request, and its stream as steps.

OpenRouter serves hundreds of models behind one OpenAI-compatible endpoint,
`POST {base_url}/chat/completions`. A request (`OpenRouterProvider.body`) is
the neutral conversation in that form: the system prompt first, the person's
words and pictures as `content` parts (a picture as a `data:` URL), each
model message back as an `assistant` message with its `content`, its
`tool_calls`, and the reasoning it wrote, and each tool result as a `tool`
message answering its call, in the order of the calls. A `tool` message
carries text on every upstream provider and pictures on few, so the pictures
of a round's results follow its tool messages as one user message, each
introduced by the call it came from.

Moody's tools are `function` tools; web search and web fetch are OpenRouter's
own server tools (`openrouter:web_search`, `openrouter:web_fetch`), which it
runs on its side, through the model's provider where that has its own. The
reasoning effort is the request's, moved to the nearest one the model lists
(`nearest_effort`), and turning reasoning off (`effort: "none"`) is asked only
of a model that lists `none`: OpenRouter's model list leaves `none` out for a
model whose reasoning is mandatory, which rejects it. Reasoning is never
excluded from the reply, because what comes back with it is what the model
needs to go on: `reasoning_details` hold the signatures and encrypted records
of OpenAI, Anthropic, and Gemini models (Gemini rejects a function call
replayed without its thought signature), and the record of each server tool
OpenRouter ran. They are kept whole as the reply's `ThinkingPart.opaque` and
sent back in the same order, only to the model that wrote them, since a
provider checks that a sequence of reasoning blocks is the one its model
produced. Where the person turned thinking off, they are still kept, but
nothing of them is shown.

OpenRouter caches a repeated prefix of a conversation on its own for most
models. Anthropic and Gemini models take explicit breakpoints
(`cache_control`), so for them the system prompt carries one, and an
Anthropic model also gets automatic caching of the growing conversation
(`cache_control` at the top), but for a request nothing follows
(`Request.once`). A request's `session_id` is the conversation's
first message, which keeps every request of the conversation on the same
upstream provider, and so on its cache, from the first request on.

The reply is a stream of server-sent events, each a `chat.completion.chunk`
(`Reply`): text and reasoning in pieces, tool calls by index in pieces (an
id and a name, then the arguments), a `finish_reason`, and a last chunk with
the request's `usage`, including what it cost (`cost`, in dollars of
OpenRouter credit), before `[DONE]`. Comment lines (`: OPENROUTER
PROCESSING`) keep the connection open and are skipped. A failure before the
stream is committed is an HTTP status with a JSON body; one after it is a
chunk with a top-level `error`. Both carry OpenRouter's typed `error_type`
where it has one, which decides the failure's kind (`failure`) before the
status does. A policy decline (`refusal`, `content_policy_violation`) is the
model declining, so it ends the reply as a refusal rather than failing it.
"""

from __future__ import annotations

import json
import uuid
from dataclasses import dataclass, field
from typing import Any, AsyncIterator

import httpx

from citations import Marks, cleaned, cleaned_values
from providers import (
    Began,
    Called,
    Closed,
    Drafting,
    Ended,
    Grew,
    ImagePart,
    Message,
    Opened,
    ProviderError,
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

NAME = "openrouter"
# The most a reply writes where the request names no limit and the model allows more
DEFAULT_MAX_TOKENS = 64000
# OpenRouter's server tools, by the name Moody gives each (`providers.SERVER_TOOLS`)
SERVER_TOOLS = {"web_search": "openrouter:web_search", "web_fetch": "openrouter:web_fetch"}
# What each server tool needs the model to be able to do (`models.CAN`)
SERVER_CAPABILITIES = {"web_search": "search", "web_fetch": "fetch"}
# The model families whose prompt caching needs a breakpoint in the request, by the start of their ids
EXPLICIT_CACHING = ("anthropic/", "google/gemini")
# The families of those that also take automatic caching of the growing conversation
AUTOMATIC_CACHING = ("anthropic/",)
CACHE_MARK = {"type": "ephemeral"}
# How long the stream may go without a byte before it counts as lost; OpenRouter sends comments while a model thinks
READ_SECONDS = 600.0
# Why a reply stopped, by its `finish_reason`
STOPS: dict[str, StopReason] = {
    "stop": "end",
    "tool_calls": "tool_use",
    "length": "max_tokens",
    "content_filter": "refusal",
}
# OpenRouter's error types for a request the model or a filter around it declined
DECLINES = frozenset({"refusal", "content_policy_violation"})
# The limit sources of a 403 that a spent budget answers
BUDGETS = frozenset({"openrouter_guardrail_budget", "openrouter_workspace_budget", "openrouter_key_limit"})
# The limit source of a 402 that clears once requests already running settle
IN_FLIGHT_BUDGET = "openrouter_in_flight_budget"
# Words of a 400 that says the conversation is longer than the model reads
TOO_LONG = ("context length", "context window", "maximum context", "too many tokens", "prompt is too long")


def too_long(message: str) -> bool:
    """Whether an invalid request's message says the conversation is longer than the model reads."""
    lowered = message.lower()
    return any(words in lowered for words in TOO_LONG)


def failure(status: int, error: dict[str, Any], headers: httpx.Headers | Any) -> ProviderError | None:
    """The failure an OpenRouter error is, or nothing where it is the model declining the request.

    `status` is the HTTP status, or the error's own `code` for one that came
    in the stream after a `200`. OpenRouter's typed `error_type` is read
    first, since it names the cause the same way on every path; the status
    decides where there is none.
    """
    metadata = error.get("metadata") if isinstance(error.get("metadata"), dict) else {}
    kind = metadata.get("error_type")
    message = str(error.get("message") or f"OpenRouter answered {status}")
    wait = retry_after(headers)
    if kind in DECLINES:
        return None
    if kind == "context_length_exceeded" or kind == "payload_too_large" or status == 413:
        return ProviderError("context", message)
    if status == 400 and too_long(message):
        return ProviderError("context", message)
    if status == 402 or kind == "payment_required":
        if metadata.get("limit_source") == IN_FLIGHT_BUDGET and wait is not None:
            return ProviderError("rate_limit", message, wait)
        return ProviderError("billing", message)
    if status == 403 and metadata.get("limit_source") in BUDGETS:
        return ProviderError("billing", message)
    if kind in ("authentication", "permission_denied") or status in (401, 403):
        return ProviderError("auth", message)
    if kind == "rate_limit_exceeded" or status == 429:
        return ProviderError("rate_limit", message, wait)
    if kind == "provider_overloaded" or status == 503:
        return ProviderError("overloaded", message, wait)
    if kind in ("provider_unavailable", "timeout", "server", "unmapped") or status == 408 or status >= 500:
        return ProviderError("server", message, wait)
    return ProviderError("invalid", message)


def decoded(text: str) -> Any:
    """A JSON value, or nothing where the text is not one."""
    try:
        return json.loads(text)
    except ValueError:
        return None


@dataclass
class Call:
    """A tool call being streamed: its id and name as they arrive, and its arguments in pieces."""

    id: str = ""
    name: str = ""
    arguments: str = ""

    def part(self) -> ToolCallPart:
        """The whole call, with an id of its own where the provider sent none.

        Arguments that are not a JSON object are kept as written (`raw`), with
        none parsed, so the loop answers the call with an error.
        """
        call: ToolCallPart = {
            "type": "tool_call",
            "id": self.id or f"call_{uuid.uuid4().hex[:24]}",
            "name": self.name,
            "arguments": {},
        }
        written = self.arguments.strip()
        parsed = decoded(written) if written else {}
        if isinstance(parsed, dict):
            call["arguments"] = cleaned_values(parsed)
        else:
            call["raw"] = self.arguments
        return call


@dataclass
class Reply:
    """A reply as its chunks come: its text, its reasoning, its calls, why it stopped, and what it used.

    `shown` is whether the reasoning is shown as it is written; where the
    person turned thinking off it is kept for the model and nothing of it is
    shown. The steps of the page are numbered blocks: a block of reasoning or
    of text opens when the other kind was being written, so their order on
    the page is the order the model wrote them in.
    """

    model: str
    shown: bool
    id: str = ""
    text: str = ""
    reasoning: str = ""
    details: list[dict[str, Any]] = field(default_factory=list)
    calls: dict[int, Call] = field(default_factory=dict)
    finish: str | None = None
    usage: dict[str, Any] = field(default_factory=dict)
    block: int = -1
    writing: str | None = None
    marks: Marks = field(default_factory=Marks)
    thoughts: Marks = field(default_factory=Marks)

    def began(self, chunk: dict[str, Any]) -> Began | None:
        """The reply's start, on its first chunk; nothing on the others."""
        if self.id:
            return None
        self.id = str(chunk.get("id") or uuid.uuid4().hex)
        return Began(self.id)

    def write(self, kind: str, words: str) -> list[Step]:
        """The steps of some words of text or reasoning: a block opens where the other kind was being written."""
        steps: list[Step] = []
        if self.writing != kind:
            if self.writing is not None:
                steps.append(Closed(self.block))
            self.block += 1
            self.writing = kind
            steps.append(Opened(self.block, "thinking" if kind == "thinking" else "text"))
        steps.append(Grew(self.block, words))
        return steps

    def say(self, kind: str, words: str) -> list[Step]:
        """The steps of some words as the model wrote them, its source marks taken out (`citations`)."""
        shown = (self.thoughts if kind == "thinking" else self.marks).feed(words)
        return self.shown_words(kind, shown)

    def shown_words(self, kind: str, words: str) -> list[Step]:
        """Keep cleaned words with the reply, and give their steps where this kind is shown."""
        if not words:
            return []
        if kind == "text":
            self.text += words
        else:
            self.reasoning += words
            if not self.shown:
                return []
        return self.write(kind, words)

    def reason(self, entry: dict[str, Any]) -> list[Step]:
        """Take one `reasoning_details` piece: merged with the entry it continues, shown, or reported as a server tool.

        Pieces of one entry share its `index` (`continues`); their texts are
        joined and any other field takes the latest value given. A server tool
        OpenRouter ran comes whole, as a `reasoning.server_tool_call` record.
        """
        steps: list[Step] = []
        last = self.details[-1] if self.details else None
        if last is not None and continues(last, entry):
            for key, value in entry.items():
                if key in ("text", "summary", "data") and isinstance(value, str) and isinstance(last.get(key), str):
                    last[key] += value
                elif value is not None:
                    last[key] = value
        else:
            self.details.append(dict(entry))
        if entry.get("type") == "reasoning.server_tool_call":
            steps.extend(server_tool(entry))
            return steps
        words = entry.get("text") if entry.get("type") == "reasoning.text" else entry.get("summary")
        if isinstance(words, str) and words:
            steps.extend(self.say("thinking", words))
        return steps

    def take(self, chunk: dict[str, Any]) -> list[Step]:
        """The steps one chunk makes."""
        steps: list[Step] = []
        start = self.began(chunk)
        if start is not None:
            steps.append(start)
        if isinstance(chunk.get("usage"), dict):
            self.usage = chunk["usage"]
        for choice in chunk.get("choices") or []:
            if choice.get("finish_reason"):
                self.finish = choice["finish_reason"]
            delta = choice.get("delta") or {}
            details = delta.get("reasoning_details")
            if isinstance(details, list) and details:
                for entry in details:
                    if isinstance(entry, dict):
                        steps.extend(self.reason(entry))
            elif isinstance(delta.get("reasoning"), str) and delta["reasoning"]:
                steps.extend(self.say("thinking", delta["reasoning"]))
            for annotation in [*(delta.get("annotations") or []), *((choice.get("message") or {}).get("annotations") or [])]:
                self.marks.source(annotation)
            for key in ("content", "refusal"):
                words = delta.get(key)
                if isinstance(words, str) and words:
                    steps.extend(self.say("text", words))
            for piece in delta.get("tool_calls") or []:
                call = self.calls.setdefault(int(piece.get("index") or 0), Call())
                call.id = call.id or str(piece.get("id") or "")
                function = piece.get("function") or {}
                call.name = call.name or str(function.get("name") or "")
                if isinstance(function.get("arguments"), str):
                    call.arguments += function["arguments"]
                    steps.append(Drafting(int(piece.get("index") or 0), function["arguments"]))
        return steps

    def counted(self) -> Usage:
        """What the request used and cost, from the last chunk's `usage`.

        `prompt_tokens` counts the cache's reads and writes too, which `Usage`
        counts apart.
        """
        usage = self.usage
        details = usage.get("prompt_tokens_details") or {}
        read = int(details.get("cached_tokens") or 0)
        written = int(details.get("cache_write_tokens") or 0)
        cost = usage.get("cost")
        return Usage(
            input_tokens=max(int(usage.get("prompt_tokens") or 0) - read - written, 0),
            output_tokens=int(usage.get("completion_tokens") or 0),
            cache_read_tokens=read,
            cache_write_tokens=written,
            cost_usd=float(cost) if isinstance(cost, (int, float)) else None,
        )

    def end(self, stop: StopReason | None = None) -> list[Step]:
        """The reply's last steps: its open block closed, each call it made, and the message to keep.

        `stop` is given where something other than the `finish_reason` ended
        the reply (a decline that came as an error). A call is not kept from a
        reply that was declined, since none of them is to run. A model that
        made calls and said only that it stopped stopped for them.
        """
        steps: list[Step] = []
        steps.extend(self.shown_words("thinking", self.thoughts.flush()))
        steps.extend(self.shown_words("text", self.marks.flush()))
        self.text, self.reasoning = cleaned(self.text), cleaned(self.reasoning)
        if self.writing is not None:
            steps.append(Closed(self.block))
            self.writing = None
        if stop is None:
            stop = STOPS.get(self.finish or "", "end")
            if self.calls and stop == "end":
                stop = "tool_use"
        parts: list[Any] = []
        if self.details or self.reasoning:
            opaque: dict[str, Any] = (
                {"reasoning_details": self.details} if self.details else {"reasoning": self.reasoning}
            )
            thinking: ThinkingPart = {
                "type": "thinking",
                "text": self.reasoning if self.shown else "",
                "provider": NAME,
                "model": self.model,
                "opaque": opaque,
            }
            parts.append(thinking)
        if self.text:
            text: TextPart = {"type": "text", "text": self.text}
            parts.append(text)
        if stop != "refusal":
            for index in sorted(self.calls):
                call = self.calls[index].part()
                parts.append(call)
                steps.append(Called(call))
        message: Message = {
            "id": self.id or uuid.uuid4().hex,
            "role": "assistant",
            "parts": parts,
            "model": self.model,
        }
        steps.append(Ended(message, stop, self.counted()))
        return steps


def continues(last: dict[str, Any], entry: dict[str, Any]) -> bool:
    """Whether a piece of `reasoning_details` goes on with the entry before it rather than starting one.

    A piece names the entry it belongs to by `index`; one without an index
    goes on with a text or summary of the same id, since those are the kinds
    that stream in pieces.
    """
    if last.get("type") != entry.get("type"):
        return False
    if entry.get("index") is not None:
        return last.get("index") == entry.get("index")
    return entry.get("type") in ("reasoning.text", "reasoning.summary") and last.get("id") == entry.get("id")


def server_tool(entry: dict[str, Any]) -> list[Step]:
    """The steps of one server tool OpenRouter ran, from its record: its start with its input, and its end.

    Only web search and web fetch are reported, by the names Moody gives
    them; the record of any other stays in the reasoning, sent back as it is.
    """
    names = {wire: name for name, wire in SERVER_TOOLS.items()}
    tool = names.get(str(entry.get("tool_name") or ""))
    if tool is None:
        return []
    identifier = str(entry.get("tool_call_id") or entry.get("id") or uuid.uuid4().hex)
    arguments = decoded(str(entry.get("arguments") or ""))
    result = decoded(str(entry.get("result") or ""))
    failed = isinstance(result, dict) and (result.get("status") == "failed" or bool(result.get("error")))
    return [
        ServerCalled(identifier, tool, arguments if isinstance(arguments, dict) else {}),
        ServerAnswered(identifier, not failed, found(result)),
    ]


def found(result: Any) -> str:
    """A line on what a server tool found: the pages' titles, the fetched page's, or the error it gave."""
    if isinstance(result, dict):
        if result.get("error"):
            return str(result["error"])
        if result.get("title") or result.get("url"):
            return str(result.get("title") or result.get("url"))
        result = result.get("results")
    if isinstance(result, list):
        titles = [str(item.get("title") or item.get("url")) for item in result if isinstance(item, dict)]
        return " · ".join(title for title in titles[:3] if title)
    return ""


def is_family(model_id: str, families: tuple[str, ...]) -> bool:
    """Whether a model belongs to one of some families, by the start of its id (an alias's `~` aside)."""
    return model_id.lstrip("~").startswith(families)


def image_url(part: ImagePart) -> dict[str, Any]:
    """A picture as a Chat Completions content part: a `data:` URL of its bytes."""
    return {"type": "image_url", "image_url": {"url": f"data:{part['media_type']};base64,{part['data']}"}}


def tool_content(result: dict[str, Any]) -> str:
    """The text a tool message carries for one result, saying where a picture of it went."""
    words = "\n".join(piece["text"] for piece in result["content"] if piece["type"] == "text" and piece["text"])
    if result.get("is_error"):
        words = f"Error: {words}" if words else "Error"
    if any(piece["type"] == "image" for piece in result["content"]):
        note = "The images this call returned are in the next message."
        words = f"{words}\n{note}" if words else note
    return words or "(no output)"


def replayed(part: dict[str, Any], model_id: str) -> bool:
    """Whether a part of reasoning is one this provider's model wrote, and so is sent back to it."""
    return part.get("provider") == NAME and part.get("model") == model_id


def assistant_message(message: Message, model_id: str) -> dict[str, Any] | None:
    """A model's message as an `assistant` message: its words, its calls, and its reasoning where it is this model's.

    Nothing comes of a message with nothing to send to this model.
    """
    words = "".join(part["text"] for part in message["parts"] if part["type"] == "text")
    calls = [
        {
            "id": part["id"],
            "type": "function",
            "function": {
                "name": part["name"],
                "arguments": part["raw"] if "raw" in part else json.dumps(part["arguments"], ensure_ascii=False),
            },
        }
        for part in message["parts"]
        if part["type"] == "tool_call"
    ]
    reasoning: dict[str, Any] = {}
    for part in message["parts"]:
        if part["type"] != "thinking" or not replayed(part, model_id) or not isinstance(part["opaque"], dict):
            continue
        for key, value in part["opaque"].items():
            if key == "reasoning_details" and isinstance(value, list):
                reasoning.setdefault(key, []).extend(value)
            elif key == "reasoning" and isinstance(value, str):
                reasoning[key] = reasoning.get(key, "") + value
    if not words and not calls and not reasoning:
        return None
    wire: dict[str, Any] = {"role": "assistant", "content": words if words or not calls else None}
    if calls:
        wire["tool_calls"] = calls
    wire.update(reasoning)
    return wire


def user_messages(message: Message, called: list[str]) -> list[dict[str, Any]]:
    """A user message as Chat Completions messages: a `tool` message for each result, then the rest.

    `called` is the ids of the calls of the message before, in their order,
    which the results are put in. The pictures of the results follow them as
    one user message, before the person's own words and pictures.
    """
    results = [part for part in message["parts"] if part["type"] == "tool_result"]
    place = {identifier: order for order, identifier in enumerate(called)}
    results.sort(key=lambda part: place.get(part["id"], len(place)))
    wire: list[dict[str, Any]] = [
        {"role": "tool", "tool_call_id": part["id"], "content": tool_content(part)} for part in results
    ]
    content: list[dict[str, Any]] = []
    for part in results:
        images = [piece for piece in part["content"] if piece["type"] == "image"]
        if images:
            content.append({"type": "text", "text": f"Images returned by tool call {part['id']}:"})
            content.extend(image_url(piece) for piece in images)
    for part in message["parts"]:
        if part["type"] == "text" and part["text"]:
            content.append({"type": "text", "text": part["text"]})
        elif part["type"] == "image":
            content.append(image_url(part))
    if content:
        wire.append({"role": "user", "content": content})
    return wire


class OpenRouterProvider:
    """OpenRouter's models behind the neutral form (`providers.Provider`), over one HTTP connection pool.

    `site_url` and `title` attribute the requests to the app in OpenRouter's
    rankings and analytics (`HTTP-Referer`, `X-OpenRouter-Title`); a page
    without a URL is not created there, so the title alone attributes
    nothing. `transport` is where a test stands in for OpenRouter.
    """

    name = NAME

    def __init__(
        self,
        key: str,
        base_url: str,
        site_url: str = "",
        title: str = "Moody",
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        headers = {"Authorization": f"Bearer {key}"}
        if site_url:
            headers["HTTP-Referer"] = site_url
        if title:
            headers["X-OpenRouter-Title"] = title
        self.url = f"{base_url.rstrip('/')}/chat/completions"
        self.client = httpx.AsyncClient(
            headers=headers,
            transport=transport,
            timeout=httpx.Timeout(READ_SECONDS, connect=15.0),
        )

    def body(self, request: Request) -> dict[str, Any]:
        """The Chat Completions request for a neutral one."""
        model = request.model
        messages: list[dict[str, Any]] = []
        explicit = is_family(model.id, EXPLICIT_CACHING)
        if request.system:
            marked = [{"type": "text", "text": request.system, "cache_control": CACHE_MARK}]
            messages.append({"role": "system", "content": marked if explicit else request.system})
        called: list[str] = []
        for message in request.messages:
            if message["role"] == "assistant":
                wire = assistant_message(message, model.id)
                called = [part["id"] for part in message["parts"] if part["type"] == "tool_call"]
                if wire is not None:
                    messages.append(wire)
            else:
                messages.extend(user_messages(message, called))
                called = []
        body: dict[str, Any] = {"model": model.id, "messages": messages, "stream": True}
        limit = request.max_tokens or (min(model.max_output, DEFAULT_MAX_TOKENS) if model.max_output > 0 else None)
        if limit:
            body["max_tokens"] = limit
        tools: list[dict[str, Any]] = [
            {
                "type": "function",
                "function": {
                    "name": tool.name,
                    "description": tool.description,
                    "parameters": tool.input_schema,
                },
            }
            for tool in sorted(request.tools, key=lambda tool: (tool.late, tool.name))
        ]
        tools.extend(
            {"type": wire}
            for name, wire in SERVER_TOOLS.items()
            if name in request.server_tools and SERVER_CAPABILITIES[name] in model.can
        )
        if tools:
            body["tools"] = tools
            if request.tools and "parallel_tools" in model.can:
                body["parallel_tool_calls"] = True
        reasoning = self.reasoning(request)
        if reasoning is not None:
            body["reasoning"] = reasoning
        if is_family(model.id, AUTOMATIC_CACHING) and not request.once:
            body["cache_control"] = CACHE_MARK
        if request.messages:
            body["session_id"] = request.messages[0]["id"][:256]
        return body

    @staticmethod
    def reasoning(request: Request) -> dict[str, Any] | None:
        """How much the model reasons: the nearest effort it lists, off where the person turned it off and it can be.

        A model that lists no efforts reasons by its own default, and is told
        to reason where the person asked for thinking.
        """
        model = request.model
        if "thinking" not in model.can:
            return None
        if not model.efforts:
            return {"enabled": True} if request.thinking else None
        if not request.thinking and "none" in model.efforts:
            return {"effort": "none"}
        effort = nearest_effort(request.effort, model.efforts)
        return {"effort": effort} if effort else {"enabled": True}

    async def stream(self, request: Request) -> AsyncIterator[Step]:
        """Ask the model and yield its reply as it comes, ending with one `Ended`.

        Raises:
            ProviderError: OpenRouter did not answer, before or during the reply.
        """
        reply = Reply(model=request.model.id, shown=request.thinking)
        try:
            async with self.client.stream("POST", self.url, json=self.body(request)) as response:
                if response.status_code != 200:
                    await response.aread()
                    error = error_of(decoded(response.text)) or {"message": response.text[:500]}
                    problem = failure(response.status_code, error, response.headers)
                    if problem is not None:
                        raise problem
                    for step in [*reply.take({}), *reply.end("refusal")]:
                        yield step
                    return
                done = False
                async for chunk in events(response):
                    if chunk is None:
                        done = True
                        break
                    error = error_of(chunk)
                    if error is not None:
                        status = error.get("code") if isinstance(error.get("code"), int) else 500
                        problem = failure(status, error, response.headers)
                        if problem is not None:
                            raise problem
                        for step in [*reply.take(chunk), *reply.end("refusal")]:
                            yield step
                        return
                    for step in reply.take(chunk):
                        yield step
        except httpx.RequestError as error:
            raise ProviderError("network", f"OpenRouter could not be reached: {error}") from error
        if not done and reply.finish is None:
            raise ProviderError("network", "The reply from OpenRouter ended before it was whole.")
        for step in reply.end():
            yield step

    async def aclose(self) -> None:
        """Let go of the connections the provider holds."""
        await self.client.aclose()


def error_of(body: Any) -> dict[str, Any] | None:
    """The `error` object of a body or a chunk, where it carries one."""
    if isinstance(body, dict) and isinstance(body.get("error"), dict):
        return body["error"]
    return None


async def events(response: httpx.Response) -> AsyncIterator[dict[str, Any] | None]:
    """The JSON chunks of a server-sent event stream, then `None` at `[DONE]`.

    Comment lines are skipped, the `data` lines of one event are joined, and
    data that is not JSON is passed over, as the stream's documentation says
    to.
    """
    data: list[str] = []
    async for line in response.aiter_lines():
        if line.startswith(":"):
            continue
        if line.startswith("data:"):
            data.append(line[5:].removeprefix(" "))
            continue
        if line or not data:
            continue
        payload, data = "\n".join(data), []
        if payload == "[DONE]":
            yield None
            return
        chunk = decoded(payload)
        if isinstance(chunk, dict):
            yield chunk
    if data:
        payload = "\n".join(data)
        if payload == "[DONE]":
            yield None
            return
        chunk = decoded(payload)
        if isinstance(chunk, dict):
            yield chunk
