# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""OpenAI's models on a person's ChatGPT plan: the neutral request as a Responses request, and its stream as steps.

A person who signs in with ChatGPT lends Moody an OAuth access token that
bills their plan rather than an API key's account. The route takes it as a
bearer credential at `POST {base_url}/responses`, OpenAI's public Responses
API, with rules of its own: every request is stateless (`store: false`, the
whole conversation in `input`, never a `previous_response_id`), streamed
(`stream: true`), and free of the fields the route rejects (`FORBIDDEN`, which
no request here ever names). The token is asked for before every request
(`ChatGPTProvider.token`), on a worker thread, since renewing it may wait on
OpenAI's sign-in server and on a lock; a failure there is already a
`ProviderError` and passes through as it is. The token goes in a header and
nowhere else, so no error this module raises can carry it.

A request (`ChatGPTProvider.body`) is the neutral conversation as input
items: the system prompt as a `developer` message, the first item (the route
rejects a `system` message, and no `instructions` is sent), the person's words
and pictures as a `user` message of `input_text` and `input_image` parts (a
picture as a `data:` URL), each tool result as a `function_call_output` naming its call (a string, or a list of
parts where the result holds pictures; an error is said in its words, since
the item has no flag for one), and each model message as the items it came
as. Moody's tools are `function` tools declared inside one `namespace` tool
(`NAMESPACE`), as the route asks of function tools; a call names the tool
and, where the API gives it, the namespace, and the call is reported under
the declared tool's bare name (`resolved`). Web search is OpenAI's own
`web_search` tool; Moody's web fetch has no counterpart here and is never
declared. The reasoning effort is the request's, moved to the nearest one the
model lists, and a summary of the reasoning is asked for where the person
wants to see thinking.

Every request is stateless, so what OpenAI's prompt cache can spare is the
request's beginning, which stays the same from one request of a conversation
to the next. Two things let the route find it, neither documented by OpenAI
and both measured on a plan with a conversation of 107,000 tokens: a
`session-id` header naming the conversation
(`ChatGPTProvider.cache_headers`, from `Request.cache_key`, the same at every
step and turn of one and another for each helper), and the system prompt as a
`developer` item rather than `instructions`. With both, 99% of the input was
reused at each step and the first words came in 2.1 s against 3.9 s; without
the header nothing of Moody's was reused. With the header left out a request
is answered all the same. A change of effort keeps what is reused; a request
whose tools grew reads all of its input again once, so the loop loads tools
in as few steps as it can and keeps their order.

What only OpenAI understands is kept so that it goes back as it came, and in
its place. A reasoning item (its `id`, `summary`, and `encrypted_content`,
asked for with `include`) must precede again the function calls it preceded,
so it is a `ThinkingPart` whose `opaque` is the item from
`response.output_item.done` (the one from `added` may hold a partial
`encrypted_content`), at its place among the message's parts. An assistant
message's `phase` (`commentary` or `final_answer`), which the API asks to
have resent, and the name and namespace a call came with, have no field in
the neutral parts, so each is a `ProviderPart` placed just before the text or
call it belongs to; a `web_search_call` item is a `ProviderPart` too. All of
them name this provider, and the reasoning the model that wrote it, so a
request leaves out every such part another provider or model wrote while
still sending the plain text, calls, and results around them: a conversation
another model began goes on here, and one begun here goes on elsewhere.

The route's support differs by account and workspace, and nothing can be
asked of it in advance, so what a request may declare is detected from the
error it returns. A `400` whose `code` is
`subscription_sharing_unsupported_capability`, or whose `param` names the
tools, is answered once per capability, before the reply has begun: first
web search is left out (`search`), then the function tools are declared at
the top level of `tools` rather than in a namespace (`grouped`), and the
request is sent again each time; a refusal past both is an invalid request.
The provider keeps what it learned for its life, so a turn pays for the
discovery once.

The reply is a stream of server-sent events, each a JSON object named by its
`type` (`Reply.take`): words (`response.output_text.delta`), a refusal's words
(`response.refusal.delta`), reasoning summary (`response.reasoning_summary_text.delta`),
a call's arguments in pieces (`response.function_call_arguments.delta`), each
output item whole (`response.output_item.done`, when a call is reported),
and one terminal event: `response.completed` with the request's `usage`,
`response.incomplete` with why it stopped short, or `response.failed` and
`error` with an error `code`. A stream that ends without a terminal event is
a failure. Failures before the stream opens are an HTTP status with either
OpenAI's `error` object or a bare `detail`; the status and the error's `code`
together decide the failure's kind (`failure`). The plan's usage limit is a
billing failure the loop does not retry, though it comes as a `429`.
"""

from __future__ import annotations

import json
import uuid
from dataclasses import dataclass, field
from typing import Any, AsyncIterator, Callable

import anyio
import httpx

from citations import Marks, cleaned, cleaned_values
from provider_openrouter import decoded, events, too_long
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
    ToolResultPart,
    Usage,
    nearest_effort,
    retry_after,
)

NAME = "chatgpt"
# A Moody model id of this provider is this prefix and the slug OpenAI knows the model by
PREFIX = "chatgpt:"
# The namespace Moody's function tools are declared in
NAMESPACE = "agent"
NAMESPACE_DESCRIPTION = "The tools of the agent working on the person's project."
# The request fields the route rejects; a request never names one
FORBIDDEN = frozenset(
    {
        "background",
        "conversation",
        "max_output_tokens",
        "max_tool_calls",
        "metadata",
        "moderation",
        "multi_agent",
        "prompt",
        "prompt_cache_retention",
        "safety_identifier",
        "temperature",
        "top_logprobs",
        "top_p",
        "truncation",
        "user",
        "previous_response_id",
    }
)
# How long the stream may go without a byte before it counts as lost; a model may reason a long while before it writes
READ_SECONDS = 600.0
# The separators a returned function name may join a namespace and a tool's name with
SEPARATORS = (".", "__", ":", "/")
# The code of a request that declared something the person's plan does not support on this route
UNSUPPORTED_CAPABILITY = "subscription_sharing_unsupported_capability"
# The code of a plan whose usage limit is reached, which waiting out a retry does not clear
USAGE_LIMIT = "subscription_sharing_usage_limit_exceeded"
# The codes of a person the route does not accept: sign-in, eligibility, or permission
AUTH_CODES = frozenset(
    {
        "subscription_sharing_invalid_user",
        "subscription_sharing_user_not_eligible",
        "subscription_sharing_route_not_supported",
        "chatpass_v2_scope_not_authorized",
        "chatpass_v2_invalid_authorization_context",
    }
)
# The HTTP status each error code comes with, for an error that arrives in the stream after a `200`
CODE_STATUSES = {
    "subscription_sharing_invalid_user": 401,
    "subscription_sharing_user_not_eligible": 403,
    "subscription_sharing_route_not_supported": 403,
    "chatpass_v2_scope_not_authorized": 403,
    "chatpass_v2_invalid_authorization_context": 403,
    USAGE_LIMIT: 429,
    "rate_limit_exceeded": 429,
    "subscription_sharing_usage_unavailable": 503,
    "subscription_sharing_user_unavailable": 503,
    "server_error": 500,
    "vector_store_timeout": 500,
}
# Why a reply that ended incomplete stopped, by its `incomplete_details.reason`; any other reason cut it short
INCOMPLETE_STOPS: dict[str, StopReason] = {"max_output_tokens": "max_tokens", "content_filter": "refusal"}


def slug(model_id: str) -> str:
    """The slug OpenAI knows a model by: its Moody id without `PREFIX`."""
    return model_id[len(PREFIX) :] if model_id.startswith(PREFIX) else model_id


def failure(status: int, error: dict[str, Any], headers: httpx.Headers | Any) -> ProviderError:
    """The failure an OpenAI error is, by its `code` where the code says more than the status, and its status where not.

    `status` is the HTTP status, or for an error that came in the stream the
    status its code comes with (`CODE_STATUSES`), else `500`. The plan's usage
    limit is a billing failure, not a rate limit: retrying does not lift it.
    """
    code = str(error.get("code") or "")
    message = str(error.get("message") or f"OpenAI answered {status}")
    wait = retry_after(headers)
    if code == USAGE_LIMIT:
        return ProviderError("billing", message)
    if code in AUTH_CODES or status in (401, 403):
        return ProviderError("auth", message)
    if code == "context_length_exceeded" or status == 413 or (status == 400 and too_long(message)):
        return ProviderError("context", message)
    if status == 429:
        return ProviderError("rate_limit", message, wait)
    if status in (503, 529):
        return ProviderError("overloaded", message, wait)
    if status == 408 or status >= 500:
        return ProviderError("server", message, wait)
    return ProviderError("invalid", message)


def streamed_failure(error: Any) -> ProviderError:
    """The failure an error that came in the stream is: a `response.failed` event's `response.error`, or an `error` event."""
    error = error if isinstance(error, dict) else {}
    code = str(error.get("code") or "")
    status = CODE_STATUSES.get(code, 400 if code.startswith(("invalid_", "image_")) else 500)
    return failure(status, error, {})


def error_of(response: httpx.Response) -> dict[str, Any]:
    """The error a failed answer carries: OpenAI's `error` object, a `detail` as its message, or the body's text."""
    body = decoded(response.text)
    if isinstance(body, dict) and isinstance(body.get("error"), dict):
        return body["error"]
    if isinstance(body, dict) and body.get("detail"):
        return {"message": str(body["detail"])}
    return {"message": response.text[:500]} if response.text else {}


def capability_refused(status: int, error: dict[str, Any]) -> bool:
    """Whether an error says the request declared a capability the plan does not support on this route."""
    return status == 400 and (error.get("code") == UNSUPPORTED_CAPABILITY or str(error.get("param") or "").startswith("tools"))


def resolved(name: str, declared: list[str]) -> str:
    """A returned function name as the declared tool's bare name.

    The API may name a call with its namespace joined on. An exact match wins;
    else a declared name the returned one ends with after a separator
    (`SEPARATORS`); else the name as given, which the loop answers as a tool it
    does not have.
    """
    if name in declared:
        return name
    for tool in declared:
        if any(name.endswith(f"{separator}{tool}") for separator in SEPARATORS):
            return tool
    return name


def data_url(part: ImagePart) -> str:
    """A picture as a `data:` URL of its bytes."""
    return f"data:{part['media_type']};base64,{part['data']}"


def call_part(item: dict[str, Any], written: str, declared: list[str]) -> ToolCallPart:
    """A whole `function_call` item as a call: its arguments parsed, or kept as written where they are not a JSON object."""
    call: ToolCallPart = {
        "type": "tool_call",
        "id": str(item.get("call_id") or item.get("id") or f"call_{uuid.uuid4().hex[:24]}"),
        "name": resolved(str(item.get("name") or ""), declared),
        "arguments": {},
    }
    stripped = written.strip()
    parsed = decoded(stripped) if stripped else {}
    if isinstance(parsed, dict):
        call["arguments"] = cleaned_values(parsed)
    else:
        call["raw"] = written
    return call


def searched(item: dict[str, Any]) -> list[Step]:
    """The steps of one web search OpenAI ran, from its whole `web_search_call` item: its start, and its end.

    A search is reported with its query; opening a page or finding in one, the
    other actions of the same tool, is reported as a fetch of that page.
    """
    identifier = str(item.get("id") or uuid.uuid4().hex)
    action = item.get("action") if isinstance(item.get("action"), dict) else {}
    if action.get("type") in ("open_page", "find_in_page"):
        tool, arguments = "web_fetch", {"url": str(action.get("url") or "")}
    else:
        queries = action.get("queries") if isinstance(action.get("queries"), list) else []
        query = action.get("query") or (queries[0] if queries else "")
        tool, arguments = "web_search", {"query": str(query)}
    sources = action.get("sources") if isinstance(action.get("sources"), list) else []
    found = [str(source.get("url")) for source in sources if isinstance(source, dict) and source.get("url")]
    ok = item.get("status") == "completed"
    summary = " · ".join(found[:3]) if ok else str(item.get("status") or "")
    return [ServerCalled(identifier, tool, arguments), ServerAnswered(identifier, ok, summary)]


def said(item: dict[str, Any]) -> str:
    """The words of a `message` item: its `output_text` parts, their source marks resolved, and a refusal's explanation."""
    words = []
    for piece in item.get("content") or []:
        if isinstance(piece, dict):
            if piece.get("type") == "output_text":
                words.append(cleaned(str(piece.get("text") or ""), piece.get("annotations")))
            else:
                words.append(str(piece.get("refusal") or ""))
    return "".join(words)


def summary_of(item: dict[str, Any]) -> str:
    """The words of a reasoning item's summary, its parts a paragraph each."""
    parts = item.get("summary") if isinstance(item.get("summary"), list) else []
    return "\n\n".join(cleaned(str(part.get("text") or "")) for part in parts if isinstance(part, dict) and part.get("text"))


@dataclass
class Reply:
    """A reply as its events come: its output items by place, the calls made of them, why it stopped, and what it used.

    `shown` is whether reasoning summaries are shown as they are written.
    `declared` is the names of the request's tools, which a call is reported
    under. The page's blocks are numbered: a block opens on the first words of
    an output item, or where the item's kind of words changes, and closes when
    the item is whole.
    """

    model: str
    shown: bool
    declared: list[str]
    id: str = ""
    items: dict[int, dict[str, Any]] = field(default_factory=dict)
    calls: dict[int, ToolCallPart] = field(default_factory=dict)
    arguments: dict[str, str] = field(default_factory=dict)
    summaries: dict[str, int] = field(default_factory=dict)
    status: str | None = None
    response: dict[str, Any] = field(default_factory=dict)
    refused: bool = False
    block: int = -1
    writing: tuple[str, str] | None = None
    marks: dict[tuple[str, str, int], Marks] = field(default_factory=dict)

    def began(self, event: dict[str, Any]) -> list[Step]:
        """The reply's start, on its first event; nothing on the others."""
        if self.id:
            return []
        response = event.get("response") if isinstance(event.get("response"), dict) else {}
        self.id = str(response.get("id") or uuid.uuid4().hex)
        return [Began(self.id)]

    def write(self, kind: str, item: str, words: str) -> list[Step]:
        """The steps of some words of one item: a block opens where another item or kind was being written."""
        steps: list[Step] = []
        if self.writing != (kind, item):
            if self.writing is not None:
                steps.append(Closed(self.block))
            self.block += 1
            self.writing = (kind, item)
            steps.append(Opened(self.block, "thinking" if kind == "thinking" else "text"))
        steps.append(Grew(self.block, words))
        return steps

    def marked(self, kind: str, item: str, index: int = 0) -> Marks:
        """The source marks of one text of an item (`citations`), its annotations counted from that text's start."""
        return self.marks.setdefault((kind, item, index), Marks())

    def say(self, kind: str, item: str, words: str, index: int = 0) -> list[Step]:
        """The steps of some words as the model wrote them, its source marks taken out; none while all are held."""
        shown = self.marked(kind, item, index).feed(words)
        return self.write(kind, item, shown) if shown else []

    def close(self, item: str | None = None) -> list[Step]:
        """Close the block being written, or only where it is of the given item, giving out what its marks held."""
        steps: list[Step] = []
        for key in [key for key in self.marks if item is None or key[1] == item]:
            rest = self.marks.pop(key).flush()
            if rest:
                steps.extend(self.write(key[0], key[1], rest))
        if self.writing is None or (item is not None and self.writing[1] != item):
            return steps
        self.writing = None
        return [*steps, Closed(self.block)]

    def reason(self, event: dict[str, Any]) -> list[Step]:
        """Some words of a reasoning summary, shown where the person wants to see thinking, a new summary part a new paragraph."""
        words = str(event.get("delta") or "")
        if not self.shown or not words:
            return []
        item = str(event.get("item_id") or "")
        index = int(event.get("summary_index") or 0)
        last = self.summaries.get(item)
        self.summaries[item] = index
        if last is not None and index != last and self.writing == ("thinking", item):
            words = f"\n\n{words}"
        return self.say("thinking", item, words)

    def whole(self, event: dict[str, Any]) -> list[Step]:
        """An output item is whole: its block closed, a call reported, a search reported."""
        item = event.get("item")
        if not isinstance(item, dict):
            return []
        index = int(event.get("output_index") or 0)
        self.items[index] = item
        identifier = str(item.get("id") or "")
        steps = self.close(identifier)
        kind = item.get("type")
        if kind == "function_call":
            written = item.get("arguments") if isinstance(item.get("arguments"), str) else ""
            call = call_part(item, written or self.arguments.get(identifier, ""), self.declared)
            self.calls[index] = call
            steps.append(Called(call))
        elif kind == "web_search_call":
            steps.extend(searched(item))
        elif kind == "message":
            self.refused = self.refused or any(
                isinstance(piece, dict) and piece.get("type") == "refusal" for piece in item.get("content") or []
            )
        return steps

    def take(self, event: dict[str, Any]) -> list[Step]:
        """The steps one event makes.

        Raises:
            ProviderError: The event is `response.failed` or `error`.
        """
        kind = event.get("type")
        steps = self.began(event)
        item = str(event.get("item_id") or "")
        if kind == "response.output_text.delta" and event.get("delta"):
            steps.extend(self.say("text", item, str(event["delta"]), int(event.get("content_index") or 0)))
        elif kind == "response.output_text.annotation.added":
            self.marked("text", item, int(event.get("content_index") or 0)).source(event.get("annotation"))
        elif kind == "response.refusal.delta" and event.get("delta"):
            self.refused = True
            steps.extend(self.write("text", item, str(event["delta"])))
        elif kind == "response.reasoning_summary_text.delta":
            steps.extend(self.reason(event))
        elif kind == "response.function_call_arguments.delta":
            self.arguments[item] = self.arguments.get(item, "") + str(event.get("delta") or "")
            steps.append(Drafting(int(event.get("output_index") or 0), str(event.get("delta") or "")))
        elif kind == "response.function_call_arguments.done" and isinstance(event.get("arguments"), str):
            self.arguments[item] = event["arguments"]
        elif kind == "response.output_item.done":
            steps.extend(self.whole(event))
        elif kind in ("response.completed", "response.incomplete"):
            self.status = "completed" if kind == "response.completed" else "incomplete"
            self.response = event.get("response") if isinstance(event.get("response"), dict) else {}
        elif kind == "response.failed":
            response = event.get("response") if isinstance(event.get("response"), dict) else {}
            raise streamed_failure(response.get("error"))
        elif kind == "error":
            raise streamed_failure(event)
        return steps

    def counted(self) -> Usage:
        """What the request used, from the terminal event's `usage`.

        `input_tokens` counts the cache's reads and writes too, which `Usage`
        counts apart. The plan bills no figure per request, so none is given.
        """
        usage = self.response.get("usage") if isinstance(self.response.get("usage"), dict) else {}
        details = usage.get("input_tokens_details") if isinstance(usage.get("input_tokens_details"), dict) else {}
        read = int(details.get("cached_tokens") or 0)
        written = int(details.get("cache_write_tokens") or 0)
        return Usage(
            input_tokens=max(int(usage.get("input_tokens") or 0) - read - written, 0),
            output_tokens=int(usage.get("output_tokens") or 0),
            cache_read_tokens=read,
            cache_write_tokens=written,
        )

    def stop(self) -> StopReason:
        """Why the reply stopped: declined, cut short, for its calls, or at its end."""
        if self.refused:
            return "refusal"
        if self.status == "incomplete":
            details = self.response.get("incomplete_details")
            reason = details.get("reason") if isinstance(details, dict) else None
            return INCOMPLETE_STOPS.get(str(reason), "max_tokens")
        return "tool_use" if self.calls else "end"

    def parts(self, stop: StopReason) -> list[Part]:
        """The parts to keep of the reply, in the order of its output items (the module's docblock).

        Where no item came whole in the stream, the terminal event's `output`
        stands in. A call is not kept from a reply that was declined.
        """
        items = self.items
        if not items and isinstance(self.response.get("output"), list):
            items = {index: item for index, item in enumerate(self.response["output"]) if isinstance(item, dict)}
        parts: list[Part] = []
        for index in sorted(items):
            item = items[index]
            kind = item.get("type")
            if kind == "reasoning":
                thinking: ThinkingPart = {
                    "type": "thinking",
                    "text": summary_of(item) if self.shown else "",
                    "provider": NAME,
                    "model": self.model,
                    "opaque": item,
                }
                parts.append(thinking)
            elif kind == "message":
                words = said(item)
                if not words:
                    continue
                if item.get("phase"):
                    parts.append(kept({"type": "phase", "phase": item["phase"]}))
                text: TextPart = {"type": "text", "text": words}
                parts.append(text)
            elif kind == "function_call":
                if stop == "refusal":
                    continue
                call = self.calls.get(index) or call_part(item, str(item.get("arguments") or ""), self.declared)
                named = {"type": "call_name", "call_id": call["id"], "name": item.get("name")}
                if item.get("namespace"):
                    named["namespace"] = item["namespace"]
                parts.append(kept(named))
                parts.append(call)
            elif kind == "web_search_call":
                parts.append(kept(item))
            else:
                parts.append(kept(item, self.model))
        return parts

    def end(self) -> list[Step]:
        """The reply's last steps: its open block closed, and the message to keep, why it stopped, and what it used."""
        steps = self.close()
        stop = self.stop()
        message: Message = {
            "id": self.id or uuid.uuid4().hex,
            "role": "assistant",
            "parts": self.parts(stop),
            "model": self.model,
        }
        steps.append(Ended(message, stop, self.counted()))
        return steps


def kept(data: dict[str, Any], model_id: str = "") -> ProviderPart:
    """A block of this provider's, for any of its models unless one is named."""
    return {"type": "provider", "provider": NAME, "model": model_id, "data": data}


def ours(part: dict[str, Any], model_id: str) -> bool:
    """Whether a reasoning or provider part was written by this provider, for the model a request goes to."""
    written_for = part.get("model")
    return part.get("provider") == NAME and (written_for == model_id or (part["type"] == "provider" and written_for == ""))


def assistant_items(message: Message, model_id: str) -> list[dict[str, Any]]:
    """A model's message as input items: its reasoning, words, calls, and searches, in the order it wrote them.

    Reasoning and blocks go only where this provider wrote them, and reasoning
    only to the model that wrote it. A phase or a call's name and namespace,
    each kept just before the text or call it belongs to, is set on that item.
    """
    items: list[dict[str, Any]] = []
    phase: str | None = None
    names: dict[str, dict[str, Any]] = {}
    for part in message["parts"]:
        if part["type"] == "thinking":
            if ours(part, model_id) and isinstance(part["opaque"], dict):
                items.append(part["opaque"])
        elif part["type"] == "provider":
            if not ours(part, model_id) or not isinstance(part["data"], dict):
                continue
            data = part["data"]
            if data.get("type") == "phase":
                phase = str(data.get("phase") or "") or None
            elif data.get("type") == "call_name":
                names[str(data.get("call_id"))] = data
            else:
                items.append(data)
        elif part["type"] == "text":
            if part["text"]:
                said: dict[str, Any] = {"type": "message", "role": "assistant", "content": part["text"]}
                if phase:
                    said["phase"] = phase
                items.append(said)
            phase = None
        elif part["type"] == "tool_call":
            named = names.get(part["id"], {})
            call: dict[str, Any] = {
                "type": "function_call",
                "call_id": part["id"],
                "name": str(named.get("name") or part["name"]),
                "arguments": part["raw"] if "raw" in part else json.dumps(part["arguments"], ensure_ascii=False),
            }
            if named.get("namespace"):
                call["namespace"] = named["namespace"]
            items.append(call)
    return items


def result_output(result: ToolResultPart) -> str | list[dict[str, Any]]:
    """What a `function_call_output` carries for one result: its words, or its words and pictures as parts.

    The item has no flag for a failed call, so a failure is said in its words.
    """
    words = "\n".join(piece["text"] for piece in result["content"] if piece["type"] == "text" and piece["text"])
    if result["is_error"]:
        words = f"Error: {words}" if words else "Error"
    images = [piece for piece in result["content"] if piece["type"] == "image"]
    if not images:
        return words or "(no output)"
    output: list[dict[str, Any]] = [{"type": "input_text", "text": words}] if words else []
    output.extend({"type": "input_image", "image_url": data_url(piece)} for piece in images)
    return output


def user_items(message: Message) -> list[dict[str, Any]]:
    """A user message as input items: a `function_call_output` for each result, then the person's words and pictures."""
    items: list[dict[str, Any]] = [
        {"type": "function_call_output", "call_id": part["id"], "output": result_output(part)}
        for part in message["parts"]
        if part["type"] == "tool_result"
    ]
    content: list[dict[str, Any]] = []
    for part in message["parts"]:
        if part["type"] == "text" and part["text"]:
            content.append({"type": "input_text", "text": part["text"]})
        elif part["type"] == "image":
            content.append({"type": "input_image", "image_url": data_url(part), "detail": "auto"})
    if content:
        items.append({"type": "message", "role": "user", "content": content})
    return items


class ChatGPTProvider:
    """OpenAI's models on a person's ChatGPT plan behind the neutral form (`providers.Provider`).

    `token` gives a bearer access token good for the next request, and may
    block while it renews one (the module's docblock). `http` is a client to
    use rather than one of the provider's own, which a test stands in for
    OpenAI with and which the provider then leaves open. `search` and
    `grouped` are what the person's plan has been found to support (the
    module's docblock).
    """

    name = NAME

    def __init__(self, token: Callable[[], str], base_url: str, http: httpx.AsyncClient | None = None) -> None:
        self.token = token
        self.url = f"{base_url.rstrip('/')}/responses"
        self.owned = http is None
        self.client = http or httpx.AsyncClient(timeout=httpx.Timeout(READ_SECONDS, connect=15.0))
        self.search = True
        self.grouped = True

    def tools(self, request: Request) -> list[dict[str, Any]]:
        """The tools a request declares: Moody's in one namespace or at the top level, and web search where asked and allowed."""
        functions = [
            {
                "type": "function",
                "name": tool.name,
                "description": tool.description,
                "parameters": tool.input_schema,
                "strict": False,
            }
            for tool in sorted(request.tools, key=lambda tool: (tool.late, tool.name))
        ]
        tools: list[dict[str, Any]] = []
        if functions and self.grouped:
            tools.append({"type": "namespace", "name": NAMESPACE, "description": NAMESPACE_DESCRIPTION, "tools": functions})
        else:
            tools.extend(functions)
        if "web_search" in request.server_tools and self.search:
            tools.append({"type": "web_search"})
        return tools

    def cache_headers(self, request: Request) -> dict[str, str]:
        """The headers that only help the prompt cache find a conversation, none of which changes what is asked for.

        `session-id` is measured, not documented by OpenAI (the module's docblock).
        """
        return {"session-id": request.cache_key} if request.cache_key else {}

    def body(self, request: Request) -> dict[str, Any]:
        """The Responses request for a neutral one."""
        model = request.model
        items: list[dict[str, Any]] = []
        for message in request.messages:
            if message["role"] == "assistant":
                items.extend(assistant_items(message, model.id))
            else:
                items.extend(user_items(message))
        effort = (nearest_effort(request.effort, model.efforts) if model.efforts else None) or request.effort
        reasoning: dict[str, Any] = {"effort": effort}
        if request.thinking:
            reasoning["summary"] = "auto"
        body: dict[str, Any] = {
            "model": slug(model.id),
            "input": items,
            "store": False,
            "stream": True,
            "reasoning": reasoning,
            "include": ["reasoning.encrypted_content"],
        }
        if request.system:
            said = {"type": "input_text", "text": request.system}
            items.insert(0, {"type": "message", "role": "developer", "content": [said]})
        tools = self.tools(request)
        if tools:
            body["tools"] = tools
            body["parallel_tool_calls"] = True
        return body

    def narrowed(self, status: int, error: dict[str, Any], body: dict[str, Any]) -> bool:
        """Leave out the next capability a refused request declared, and say whether there was one to leave out.

        Web search goes first, then the namespace; the provider keeps both
        choices for its life.
        """
        if not capability_refused(status, error):
            return False
        declared = {tool.get("type") for tool in body.get("tools") or []}
        if "web_search" in declared and self.search:
            self.search = False
            return True
        if "namespace" in declared and self.grouped:
            self.grouped = False
            return True
        return False

    async def stream(self, request: Request) -> AsyncIterator[Step]:
        """Ask the model and yield its reply as it comes, ending with one `Ended`.

        Raises:
            ProviderError: The token could not be had, or OpenAI did not answer, before or during the reply.
        """
        reply = Reply(model=request.model.id, shown=request.thinking, declared=[tool.name for tool in request.tools])
        while True:
            body = self.body(request)
            token = await anyio.to_thread.run_sync(self.token)
            headers = {
                "Authorization": f"Bearer {token}", "Content-Type": "application/json", "Accept": "text/event-stream",
                **self.cache_headers(request),
            }
            narrowed = False
            try:
                async with self.client.stream("POST", self.url, json=body, headers=headers) as response:
                    if response.status_code != 200:
                        await response.aread()
                        error = error_of(response)
                        narrowed = self.narrowed(response.status_code, error, body)
                        if not narrowed and capability_refused(response.status_code, error):
                            raise ProviderError("invalid", str(error.get("message") or "OpenAI refused a capability."))
                        if not narrowed:
                            raise failure(response.status_code, error, response.headers)
                    else:
                        async for event in events(response):
                            if event is None:
                                break
                            for step in reply.take(event):
                                yield step
                            if reply.status is not None:
                                break
            except httpx.RequestError as error:
                raise ProviderError("network", f"OpenAI could not be reached: {error}") from error
            if not narrowed:
                break
        if reply.status is None:
            raise ProviderError("network", "The reply from OpenAI ended before it was whole.")
        for step in reply.end():
            yield step

    async def aclose(self) -> None:
        """Let go of the connections the provider holds, where it made its own client."""
        if self.owned:
            await self.client.aclose()
