# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""The two provider adapters, each replaying streams in its provider's own event format through a stand-in transport.

The Anthropic adapter runs the real SDK client over an `httpx2.MockTransport`
that answers with server-sent events as the Messages API writes them; the
OpenRouter adapter runs over an `httpx.MockTransport` answering with Chat
Completions chunks. Each stand-in records the request it was sent, which is
how a test sees the body an adapter builds. No test reaches the network.
"""

from __future__ import annotations

import json
from dataclasses import replace
from typing import Any, Callable

import anthropic
import anyio
import httpx
import httpx2
import pytest

from models import Model, Price
from provider_anthropic import AnthropicProvider
from provider_openrouter import OpenRouterProvider, nearest_effort
from providers import (
    Began,
    Called,
    Closed,
    Ended,
    Grew,
    Message,
    Opened,
    ProviderError,
    Request,
    ServerAnswered,
    ServerCalled,
    Step,
    ToolDefinition,
    Usage,
    answered,
    priced,
)

EVERYTHING = frozenset({"tools", "parallel_tools", "images", "thinking", "caching", "search", "fetch", "compaction"})
CLAUDE_EFFORTS = ("max", "xhigh", "high", "medium", "low")


def model(
    model_id: str = "claude-fable-5-2",
    provider: str = "anthropic",
    can: frozenset[str] = EVERYTHING,
    efforts: tuple[str, ...] | None = CLAUDE_EFFORTS,
    max_output: int = 128000,
) -> Model:
    """A model of the catalog's shape."""
    return Model(
        id=model_id,
        provider=provider,
        label=model_id,
        context=1_000_000,
        max_output=max_output,
        price=Price(input=8, output=40, cache_read=0.2, cache_write=10),
        can=can,
        efforts=efforts,
        loops=frozenset({"moody"}),
    )


def asked(text: str = "Make the sky purple.", identifier: str = "m-1") -> Message:
    """The person's message."""
    return {"id": identifier, "role": "user", "parts": [{"type": "text", "text": text}]}


def request(chosen: Model | None = None, messages: list[Message] | None = None, **settings: Any) -> Request:
    """A request of one message to a model."""
    return Request(
        model=chosen or model(),
        system="You are Moody.",
        messages=messages if messages is not None else [asked()],
        **settings,
    )


def run(provider: Any, ask: Request) -> list[Step]:
    """Every step of a provider's reply."""

    async def collect() -> list[Step]:
        return [step async for step in provider.stream(ask)]

    return anyio.run(collect)


def failed(provider: Any, ask: Request) -> tuple[list[Step], ProviderError]:
    """The steps a provider yielded before it failed, and how it failed."""
    steps: list[Step] = []

    async def collect() -> None:
        async for step in provider.stream(ask):
            steps.append(step)

    with pytest.raises(ProviderError) as caught:
        anyio.run(collect)
    return steps, caught.value


def ended(steps: list[Step]) -> Ended:
    """The one `Ended` of a reply, which is its last step."""
    ends = [step for step in steps if isinstance(step, Ended)]
    assert len(ends) == 1 and steps[-1] is ends[0]
    return ends[0]


# Anthropic: a stand-in Messages API


def sse(events: list[dict[str, Any]]) -> bytes:
    """Server-sent events as the Messages API writes them: an event's type, then its data."""
    return "".join(f"event: {event['type']}\ndata: {json.dumps(event)}\n\n" for event in events).encode()


def message_start(model_id: str = "claude-fable-5-2", **usage: int) -> list[dict[str, Any]]:
    """The event that starts a reply."""
    counts = {"input_tokens": 12, "output_tokens": 1, "cache_read_input_tokens": 0, "cache_creation_input_tokens": 0}
    counts.update(usage)
    return [
        {
            "type": "message_start",
            "message": {
                "id": "msg_01",
                "type": "message",
                "role": "assistant",
                "model": model_id,
                "content": [],
                "stop_reason": None,
                "stop_sequence": None,
                "usage": counts,
            },
        }
    ]


def text_block(index: int, *pieces: str) -> list[dict[str, Any]]:
    """A text block written in pieces."""
    return [
        {"type": "content_block_start", "index": index, "content_block": {"type": "text", "text": ""}},
        *({"type": "content_block_delta", "index": index, "delta": {"type": "text_delta", "text": piece}} for piece in pieces),
        {"type": "content_block_stop", "index": index},
    ]


def thinking_block(index: int, *pieces: str, signature: str = "sig-1") -> list[dict[str, Any]]:
    """A thinking block: its summary in pieces, then its signature."""
    return [
        {"type": "content_block_start", "index": index, "content_block": {"type": "thinking", "thinking": "", "signature": ""}},
        *(
            {"type": "content_block_delta", "index": index, "delta": {"type": "thinking_delta", "thinking": piece}}
            for piece in pieces
        ),
        {"type": "content_block_delta", "index": index, "delta": {"type": "signature_delta", "signature": signature}},
        {"type": "content_block_stop", "index": index},
    ]


def input_block(index: int, block: dict[str, Any], *pieces: str) -> list[dict[str, Any]]:
    """A block whose input is written in pieces: a call of Moody's tool or of one of Anthropic's."""
    return [
        {"type": "content_block_start", "index": index, "content_block": {**block, "input": {}}},
        *(
            {"type": "content_block_delta", "index": index, "delta": {"type": "input_json_delta", "partial_json": piece}}
            for piece in pieces
        ),
        {"type": "content_block_stop", "index": index},
    ]


def tool_block(index: int, identifier: str, name: str, *pieces: str) -> list[dict[str, Any]]:
    """A call of one of Moody's tools."""
    return input_block(index, {"type": "tool_use", "id": identifier, "name": name}, *pieces)


def whole_block(index: int, block: dict[str, Any]) -> list[dict[str, Any]]:
    """A block that comes whole: a server tool's result, a fallback marker."""
    return [
        {"type": "content_block_start", "index": index, "content_block": block},
        {"type": "content_block_stop", "index": index},
    ]


def message_end(stop: str = "end_turn", **usage: Any) -> list[dict[str, Any]]:
    """The events that end a reply: why it stopped and what it used, then its stop."""
    return [
        {
            "type": "message_delta",
            "delta": {"stop_reason": stop, "stop_sequence": None},
            "usage": {"output_tokens": 40, **usage},
        },
        {"type": "message_stop"},
    ]


class Anthropic:
    """A stand-in for the Messages API that answers each request with the next reply and records what it was sent."""

    def __init__(self, *replies: list[dict[str, Any]] | Callable[[httpx2.Request], httpx2.Response]) -> None:
        self.replies = list(replies)
        self.bodies: list[dict[str, Any]] = []
        self.headers: list[httpx2.Headers] = []

    def __call__(self, sent: httpx2.Request) -> httpx2.Response:
        self.bodies.append(json.loads(sent.content))
        self.headers.append(sent.headers)
        reply = self.replies.pop(0) if self.replies else message_start() + text_block(0, "Done.") + message_end()
        if callable(reply):
            return reply(sent)
        return httpx2.Response(200, headers={"content-type": "text/event-stream"}, content=sse(reply))

    def provider(self, base_url: str = "") -> AnthropicProvider:
        """An adapter whose client talks to this stand-in."""
        client = anthropic.AsyncAnthropic(
            api_key="sk-ant-test",
            base_url=base_url or "https://api.anthropic.com",
            max_retries=0,
            http_client=anthropic.DefaultAsyncHttpxClient(transport=httpx2.MockTransport(self)),
        )
        return AnthropicProvider("sk-ant-test", base_url, client=client)


def anthropic_error(status: int, kind: str, message: str, **headers: str) -> Callable[[httpx2.Request], httpx2.Response]:
    """A reply that is an error of the API's shape."""
    body = {"type": "error", "error": {"type": kind, "message": message}}
    return lambda sent: httpx2.Response(status, headers=headers, json=body)


def test_an_anthropic_reply_streams_its_thinking_and_its_words_and_keeps_both_to_send_back() -> None:
    api = Anthropic(message_start() + thinking_block(0, "Purple is ", "a hue.") + text_block(1, "Done", ", it is purple.") + message_end())
    steps = run(api.provider(), request())
    assert isinstance(steps[0], Began)
    shown = [step for step in steps if isinstance(step, (Opened, Grew, Closed))]
    assert shown == [
        Opened(0, "thinking"),
        Grew(0, "Purple is "),
        Grew(0, "a hue."),
        Closed(0),
        Opened(1, "text"),
        Grew(1, "Done"),
        Grew(1, ", it is purple."),
        Closed(1),
    ]
    end = ended(steps)
    assert end.stop == "end" and end.message["model"] == "claude-fable-5-2" and end.message["id"] == steps[0].message_id
    thinking, text = end.message["parts"]
    assert thinking["type"] == "thinking" and thinking["text"] == "Purple is a hue."
    assert thinking["opaque"] == {"type": "thinking", "thinking": "Purple is a hue.", "signature": "sig-1"}
    assert (thinking["provider"], thinking["model"]) == ("anthropic", "claude-fable-5-2")
    assert text == {"type": "text", "text": "Done, it is purple."}


def test_a_thinking_block_with_no_summary_shows_nothing_but_is_kept_to_send_back() -> None:
    api = Anthropic(message_start() + thinking_block(0) + text_block(1, "Done.") + message_end())
    steps = run(api.provider(), request(thinking=False))
    assert not any(isinstance(step, Opened) and step.kind == "thinking" for step in steps)
    thinking = ended(steps).message["parts"][0]
    assert thinking["type"] == "thinking" and thinking["text"] == "" and thinking["opaque"]["signature"] == "sig-1"


def test_an_anthropic_call_written_in_many_pieces_is_called_once_whole() -> None:
    api = Anthropic(
        message_start()
        + tool_block(0, "toolu_1", "paint", '{"wha', 't": "sk', 'y", "col', 'or": "purple", "size": 3}')
        + message_end("tool_use")
    )
    steps = run(api.provider(), request())
    calls = [step for step in steps if isinstance(step, Called)]
    assert len(calls) == 1 and steps.index(calls[0]) < steps.index(ended(steps))
    assert calls[0].call == {
        "type": "tool_call",
        "id": "toolu_1",
        "name": "paint",
        "arguments": {"what": "sky", "color": "purple", "size": 3},
    }
    assert ended(steps).stop == "tool_use" and ended(steps).message["parts"] == [calls[0].call]


def test_two_parallel_anthropic_calls_are_both_called_in_the_order_written() -> None:
    api = Anthropic(
        message_start()
        + tool_block(0, "toolu_b", "look", '{"at": "sky"}')
        + tool_block(1, "toolu_a", "look", '{"at": "sea"}')
        + message_end("tool_use")
    )
    calls = [step.call for step in run(api.provider(), request()) if isinstance(step, Called)]
    assert [call["id"] for call in calls] == ["toolu_b", "toolu_a"]
    assert [call["arguments"]["at"] for call in calls] == ["sky", "sea"]


@pytest.mark.parametrize("written", ['{"at": tru', "[1, 2]", '"sky"'])
def test_an_anthropic_call_whose_input_is_not_a_json_object_comes_with_no_arguments_and_what_was_written(
    written: str,
) -> None:
    api = Anthropic(message_start() + tool_block(0, "toolu_1", "look", written[:3], written[3:]) + message_end("tool_use"))
    (call,) = [step.call for step in run(api.provider(), request()) if isinstance(step, Called)]
    assert call["arguments"] == {} and call["raw"] == written


SEARCH_RESULT = {
    "type": "web_search_tool_result",
    "tool_use_id": "srvtoolu_1",
    "content": [
        {"type": "web_search_result", "url": "https://moody.example/a", "title": "Moody skies", "encrypted_content": "enc-a"},
        {"type": "web_search_result", "url": "https://moody.example/b", "title": "Purple hues", "encrypted_content": "enc-b"},
    ],
}


def test_an_anthropic_web_search_is_reported_and_kept_to_send_back() -> None:
    api = Anthropic(
        message_start()
        + text_block(0, "Let me look.")
        + input_block(1, {"type": "server_tool_use", "id": "srvtoolu_1", "name": "web_search"}, '{"query": "purple ', 'sky"}')
        + whole_block(2, SEARCH_RESULT)
        + text_block(3, "Found it.")
        + message_end(),
        message_start() + text_block(0, "Done.") + message_end(),
    )
    provider = api.provider()
    steps = run(provider, request(server_tools=frozenset({"web_search"})))
    started = [step for step in steps if isinstance(step, ServerCalled)]
    over = [step for step in steps if isinstance(step, ServerAnswered)]
    assert started == [ServerCalled("srvtoolu_1", "web_search", {"query": "purple sky"})]
    assert len(over) == 1 and over[0].id == "srvtoolu_1" and over[0].ok and "Moody skies" in over[0].summary
    assert steps.index(started[0]) < steps.index(over[0])
    message = ended(steps).message
    kept = [part for part in message["parts"] if part["type"] == "provider"]
    assert [part["data"]["type"] for part in kept] == ["server_tool_use", "web_search_tool_result"]
    assert kept[0]["data"]["input"] == {"query": "purple sky"} and kept[1]["data"] == SEARCH_RESULT
    run(provider, request(messages=[asked(), message, asked("Thanks.", "m-3")], server_tools=frozenset({"web_search"})))
    sent = api.bodies[1]["messages"][1]["content"]
    assert [block["type"] for block in sent] == ["text", "server_tool_use", "web_search_tool_result", "text"]
    assert sent[2] == SEARCH_RESULT


def test_a_web_fetch_that_failed_is_reported_as_failed() -> None:
    api = Anthropic(
        message_start()
        + input_block(0, {"type": "server_tool_use", "id": "srvtoolu_2", "name": "web_fetch"}, '{"url": "https://x.example"}')
        + whole_block(
            1,
            {
                "type": "web_fetch_tool_result",
                "tool_use_id": "srvtoolu_2",
                "content": {"type": "web_fetch_tool_result_error", "error_code": "url_not_accessible"},
            },
        )
        + text_block(2, "It would not open.")
        + message_end()
    )
    steps = run(api.provider(), request(server_tools=frozenset({"web_fetch"})))
    (over,) = [step for step in steps if isinstance(step, ServerAnswered)]
    assert not over.ok and over.summary == "url_not_accessible"


def written_by_claude(model_id: str = "claude-fable-5-2") -> list[Message]:
    """A conversation in which a Claude model thought, ran a block of its own, wrote, and called a tool."""
    return [
        asked(),
        {
            "id": "m-2",
            "role": "assistant",
            "model": model_id,
            "parts": [
                {
                    "type": "thinking",
                    "text": "Paint it.",
                    "provider": "anthropic",
                    "model": model_id,
                    "opaque": {"type": "thinking", "thinking": "Paint it.", "signature": "sig-claude"},
                },
                {"type": "provider", "provider": "anthropic", "model": model_id, "data": {"type": "mystery_block", "x": 1}},
                {"type": "provider", "provider": "anthropic", "model": "", "data": {"type": "fallback", "to": {"model": model_id}}},
                {"type": "text", "text": "Painting."},
                {"type": "tool_call", "id": "toolu_1", "name": "paint", "arguments": {"color": "purple"}},
            ],
        },
        {
            "id": "m-3",
            "role": "user",
            "parts": [{"type": "tool_result", "id": "toolu_1", "content": [{"type": "text", "text": "Painted."}], "is_error": False}],
        },
    ]


def written_by_openrouter(model_id: str = "openai/gpt-5.6") -> list[Message]:
    """A conversation in which a model on OpenRouter reasoned, wrote, and called a tool."""
    return [
        asked(),
        {
            "id": "m-2",
            "role": "assistant",
            "model": model_id,
            "parts": [
                {
                    "type": "thinking",
                    "text": "Paint it.",
                    "provider": "openrouter",
                    "model": model_id,
                    "opaque": {"reasoning_details": [{"type": "reasoning.encrypted", "data": "enc-1", "format": "openai-responses-v1"}]},
                },
                {"type": "text", "text": "Painting."},
                {"type": "tool_call", "id": "call_1", "name": "paint", "arguments": {"color": "purple"}},
            ],
        },
        {
            "id": "m-3",
            "role": "user",
            "parts": [{"type": "tool_result", "id": "call_1", "content": [{"type": "text", "text": "Painted."}], "is_error": False}],
        },
    ]


def test_anthropic_thinking_goes_back_only_to_the_model_that_wrote_it() -> None:
    api = Anthropic()
    provider = api.provider()
    conversation = written_by_claude()
    conversation[1]["parts"].insert(0, written_by_openrouter()[1]["parts"][0])
    run(provider, request(messages=conversation))
    run(provider, request(model("claude-opus-5-5"), messages=conversation))
    same, other = (body["messages"][1]["content"] for body in api.bodies)
    assert [block["type"] for block in same] == ["thinking", "mystery_block", "fallback", "text", "tool_use"]
    assert same[0] == {"type": "thinking", "thinking": "Paint it.", "signature": "sig-claude"}
    assert [block["type"] for block in other] == ["fallback", "text", "tool_use"]
    assert api.bodies[0]["messages"][2]["content"][0]["tool_use_id"] == same[-1]["id"]


def test_a_picture_a_tool_returned_reaches_anthropic_as_an_image_block_in_its_result() -> None:
    api = Anthropic()
    conversation = written_by_claude()
    conversation[2]["parts"][0]["content"].append({"type": "image", "media_type": "image/png", "data": "iVBORw0K"})
    conversation[2]["parts"].append({"type": "text", "text": "And look at this."})
    run(api.provider(), request(messages=conversation))
    result, words = api.bodies[0]["messages"][2]["content"]
    assert result["type"] == "tool_result" and words == {"type": "text", "text": "And look at this."}
    assert result["content"][1] == {"type": "image", "source": {"type": "base64", "media_type": "image/png", "data": "iVBORw0K"}}


def test_anthropic_usage_counts_the_caches_reads_and_writes_and_the_compaction_it_ran() -> None:
    compaction = {"type": "compaction", "input_tokens": 4000, "output_tokens": 500, "cache_read_input_tokens": 0, "cache_creation_input_tokens": 0}
    answer = {"type": "message", "input_tokens": 50, "output_tokens": 300, "cache_read_input_tokens": 1000, "cache_creation_input_tokens": 200}
    api = Anthropic(
        message_start(input_tokens=50, cache_read_input_tokens=1000, cache_creation_input_tokens=200)
        + text_block(0, "Done.")
        + message_end(output_tokens=300, iterations=[compaction, answer])
    )
    usage = ended(run(api.provider(), request())).usage
    assert usage.input_tokens == 50 + 4000 and usage.output_tokens == 300 + 500
    assert (usage.cache_read_tokens, usage.cache_write_tokens) == (1000, 200) and usage.cost_usd is None
    assert priced(model(), usage) > priced(model(), type(usage)(input_tokens=50, output_tokens=300))


def test_an_anthropic_reply_that_ran_two_web_searches_costs_its_tokens_and_a_cent_for_each_search() -> None:
    api = Anthropic(
        message_start(input_tokens=1000)
        + text_block(0, "Found it.")
        + message_end(output_tokens=200, server_tool_use={"web_search_requests": 2, "web_fetch_requests": 1})
    )
    usage = ended(run(api.provider(), request())).usage
    tokens = priced(model(), type(usage)(input_tokens=1000, output_tokens=200))
    assert priced(model(), usage) == pytest.approx(tokens + 0.02), "two searches at $0.01 each, the fetch at its tokens alone"


def test_a_prompt_over_a_models_threshold_costs_more_in_every_kind_of_token_its_cached_ones_counted():
    one_price = Price(input=0.1, output=0.5, cache_read=0.01, cache_write=0.2)
    by_length = replace(model(), price=replace(one_price, long_over=100_000, long_times=5))
    at_the_line = Usage(input_tokens=10_000, output_tokens=100, cache_read_tokens=80_000, cache_write_tokens=10_000)
    over_it = replace(at_the_line, cache_read_tokens=80_001)
    flat = replace(model(), price=one_price)
    assert priced(by_length, at_the_line) == priced(flat, at_the_line)
    assert priced(by_length, over_it) == pytest.approx(5 * priced(flat, over_it))


@pytest.mark.parametrize(
    ("status", "kind", "message", "headers", "expected", "wait"),
    [
        (429, "rate_limit_error", "Slow down.", {"retry-after": "7"}, "rate_limit", 7.0),
        (529, "overloaded_error", "Overloaded.", {}, "overloaded", None),
        (500, "api_error", "Internal error.", {}, "server", None),
        (503, "api_error", "Unavailable.", {}, "server", None),
        (401, "authentication_error", "Invalid key.", {}, "auth", None),
        (403, "permission_error", "Not allowed.", {}, "billing", None),
        (402, "billing_error", "Add credit.", {}, "billing", None),
        (400, "invalid_request_error", "prompt is too long: 1200000 tokens > 1000000 maximum", {}, "context", None),
        (413, "request_too_large", "Request exceeds the maximum size.", {}, "context", None),
        (400, "invalid_request_error", "messages: roles must alternate", {}, "invalid", None),
        (404, "not_found_error", "model: claude-nope", {}, "invalid", None),
    ],
)
def test_each_anthropic_failure_becomes_the_kind_the_loop_decides_by(
    status: int, kind: str, message: str, headers: dict[str, str], expected: str, wait: float | None
) -> None:
    api = Anthropic(anthropic_error(status, kind, message, **headers))
    steps, problem = failed(api.provider(), request())
    assert steps == [] and problem.kind == expected and problem.retry_after == wait
    assert message in str(problem)


def test_a_spend_limit_is_a_billing_failure_though_it_comes_as_a_rate_limit() -> None:
    body = {"type": "error", "error": {"type": "rate_limit_error", "message": "Spend limit reached.", "details": {"error_code": "enforced_spend_limit_reached"}}}
    api = Anthropic(lambda sent: httpx2.Response(429, json=body))
    assert failed(api.provider(), request())[1].kind == "billing"


def test_an_error_in_the_middle_of_an_anthropic_stream_fails_the_reply_by_its_type() -> None:
    overloaded = {"type": "error", "error": {"type": "overloaded_error", "message": "Overloaded"}}
    events = sse(message_start() + text_block(0, "Half")[:2])
    events += f"event: error\ndata: {json.dumps(overloaded)}\n\n".encode()
    api = Anthropic(lambda sent: httpx2.Response(200, headers={"content-type": "text/event-stream"}, content=events))
    steps, problem = failed(api.provider(), request())
    assert isinstance(steps[0], Began) and Grew(0, "Half") in steps and problem.kind == "overloaded"


def test_anthropic_out_of_reach_is_a_network_failure() -> None:
    def refuse(sent: httpx2.Request) -> httpx2.Response:
        raise httpx2.ConnectError("connection refused", request=sent)

    assert failed(Anthropic(refuse).provider(), request())[1].kind == "network"


def test_an_anthropic_reply_cut_off_before_it_says_why_it_stopped_is_a_network_failure() -> None:
    api = Anthropic(message_start() + text_block(0, "Half"))
    steps, problem = failed(api.provider(), request())
    assert Grew(0, "Half") in steps and problem.kind == "network"


def test_an_anthropic_reply_that_fills_the_context_window_is_a_context_failure() -> None:
    api = Anthropic(message_start() + text_block(0, "Half") + message_end("model_context_window_exceeded"))
    assert failed(api.provider(), request())[1].kind == "context"


@pytest.mark.parametrize(
    ("stop", "expected"),
    [
        ("end_turn", "end"),
        ("stop_sequence", "end"),
        ("max_tokens", "max_tokens"),
        ("pause_turn", "pause"),
        ("compaction", "pause"),
        ("refusal", "refusal"),
    ],
)
def test_each_anthropic_stop_becomes_the_loops(stop: str, expected: str) -> None:
    api = Anthropic(message_start() + text_block(0, "Some words.") + message_end(stop))
    assert ended(run(api.provider(), request())).stop == expected


def test_a_paused_search_is_kept_with_its_call_open_so_the_provider_can_go_on() -> None:
    api = Anthropic(
        message_start()
        + input_block(0, {"type": "server_tool_use", "id": "srvtoolu_9", "name": "web_search"}, '{"query": "sky"}')
        + message_end("pause_turn")
    )
    end = ended(run(api.provider(), request(server_tools=frozenset({"web_search"}))))
    assert end.stop == "pause" and end.message["parts"][-1]["data"]["type"] == "server_tool_use"


def test_a_declined_anthropic_reply_keeps_no_call_and_calls_nothing() -> None:
    api = Anthropic(message_start() + text_block(0, "I will ") + tool_block(1, "toolu_1", "paint", '{"col') + message_end("refusal"))
    steps = run(api.provider(), request())
    assert not any(isinstance(step, Called) for step in steps)
    end = ended(steps)
    assert end.stop == "refusal" and [part["type"] for part in end.message["parts"]] == ["text"]


def test_a_server_side_fallback_names_the_model_that_answered_and_keeps_none_of_the_declined_models_work() -> None:
    fallback = {"type": "fallback", "from": {"model": "claude-fable-5-2"}, "to": {"model": "claude-opus-4-8"}, "trigger": {"type": "refusal"}}
    api = Anthropic(
        message_start()
        + thinking_block(0, "Fable thinks.", signature="sig-fable")
        + text_block(1, "Partial. ")
        + tool_block(2, "toolu_x", "paint", '{"color": "red"}')
        + whole_block(3, fallback)
        + thinking_block(4, "Opus thinks.", signature="sig-opus")
        + text_block(5, "Answer.")
        + message_end()
    )
    provider = api.provider()
    steps = run(provider, request())
    assert not any(isinstance(step, Called) for step in steps)
    message = ended(steps).message
    assert message["model"] == "claude-opus-4-8"
    kinds = [part["data"]["type"] if part["type"] == "provider" else part["type"] for part in message["parts"]]
    assert kinds == ["text", "fallback", "thinking", "text"]
    assert message["parts"][2]["model"] == "claude-opus-4-8" and message["parts"][2]["opaque"]["signature"] == "sig-opus"
    run(provider, request(messages=[asked(), message, asked("Go on.", "m-3")]))
    sent = api.bodies[1]["messages"][1]["content"]
    assert [block["type"] for block in sent] == ["text", "fallback", "text"]
    assert "server-side-fallback-2026-07-01" in api.headers[1]["anthropic-beta"]


def tools() -> list[ToolDefinition]:
    """Two of Moody's tools, given out of order."""
    schema = {"type": "object", "properties": {"at": {"type": "string"}}, "required": ["at"]}
    return [ToolDefinition("look", "Look at something.", schema), ToolDefinition("Agent", "Hand a job to a subagent.", schema)]


def answered_conversation() -> list[Message]:
    """The person's message, a model's two calls, and their results, given in the other order, with more words."""
    return [
        asked(),
        {
            "id": "m-2",
            "role": "assistant",
            "parts": [
                {"type": "tool_call", "id": "call_a", "name": "look", "arguments": {"at": "sky"}},
                {"type": "tool_call", "id": "call_b", "name": "look", "arguments": {"at": "sea"}},
            ],
        },
        {
            "id": "m-3",
            "role": "user",
            "parts": [
                {"type": "text", "text": "Also check the sun."},
                {"type": "tool_result", "id": "call_b", "content": [{"type": "text", "text": "Blue."}], "is_error": False},
                {"type": "tool_result", "id": "call_a", "content": [{"type": "text", "text": "Gone."}], "is_error": True},
            ],
        },
    ]


def test_the_anthropic_request_for_a_small_conversation() -> None:
    api = Anthropic()
    run(
        api.provider(),
        request(messages=answered_conversation(), tools=tools(), server_tools=frozenset({"web_search", "web_fetch"}), effort="xhigh"),
    )
    body, headers = api.bodies[0], api.headers[0]
    # The prompt and the conversation are cached for an hour, so a turn written after a pause reads them
    held = {"type": "ephemeral", "ttl": "1h"}
    assert body["system"] == [{"type": "text", "text": "You are Moody.", "cache_control": held}]
    assert body["cache_control"] == held and body["stream"] is True
    assert [tool.get("name") for tool in body["tools"]] == ["Agent", "look", "web_search", "web_fetch"]
    assert all(tool["eager_input_streaming"] for tool in body["tools"][:2])
    assert [tool.get("type") for tool in body["tools"][2:]] == ["web_search_20260209", "web_fetch_20260209"]
    assert body["output_config"] == {"effort": "xhigh"} and body["max_tokens"] <= model().max_output
    assert body["thinking"] == {"type": "adaptive", "display": "summarized", "block_binding": {"prefix_mismatch_behavior": "drop_block"}}
    assert body["fallbacks"] == "default" and "budget_tokens" not in json.dumps(body)
    betas = headers["anthropic-beta"].split(",")
    assert {"server-side-fallback-2026-07-01", "thinking-binding-controls-2026-08-01"} <= set(betas)
    assert headers["authorization"] == "Bearer sk-ant-test"
    user = body["messages"][2]["content"]
    assert [block["type"] for block in user] == ["tool_result", "tool_result", "text"]
    assert [block["tool_use_id"] for block in user[:2]] == ["call_b", "call_a"] and user[1]["is_error"]
    assert [message["role"] for message in body["messages"]] == ["user", "assistant", "user"]


def test_the_effort_sent_to_anthropic_is_the_nearest_the_model_accepts() -> None:
    api = Anthropic()
    run(api.provider(), request(model("claude-opus-4-6", efforts=("max", "high", "medium", "low")), effort="xhigh"))
    run(api.provider(), request(model("claude-older", efforts=None), effort="high"))
    assert api.bodies[0]["output_config"] == {"effort": "high"} and "output_config" not in api.bodies[1]


def test_haiku_takes_the_basic_web_tools_and_no_fallback() -> None:
    api = Anthropic()
    run(api.provider(), request(model("claude-haiku-5-5"), server_tools=frozenset({"web_search", "web_fetch"})))
    body = api.bodies[0]
    assert [tool["type"] for tool in body["tools"]] == ["web_search_20250305", "web_fetch_20250910"]
    assert "fallbacks" not in body and "server-side-fallback" not in api.headers[0].get("anthropic-beta", "")


@pytest.mark.parametrize("filters", [True, False])
def test_a_discovered_model_gets_the_current_familys_request_and_the_web_tools_its_listing_says(filters: bool) -> None:
    api = Anthropic()
    newer = replace(model("claude-haiku-6"), discovered=True, filters=filters)
    run(api.provider(), request(newer, server_tools=frozenset({"web_search"}), thinking=False))
    body = api.bodies[0]
    assert body["thinking"]["type"] == "adaptive" and "block_binding" in body["thinking"] and "fallbacks" not in body
    assert body["tools"][0]["type"] == ("web_search_20260209" if filters else "web_search_20250305")


def test_away_from_anthropics_own_api_a_request_asks_for_none_of_its_betas() -> None:
    api = Anthropic()
    run(api.provider("http://proxy.example:9"), request(tools=tools()))
    body = api.bodies[0]
    assert "fallbacks" not in body and "block_binding" not in body["thinking"]
    assert not any("eager_input_streaming" in tool for tool in body["tools"])
    assert "anthropic-beta" not in api.headers[0]


@pytest.mark.parametrize(
    ("model_id", "effort", "expected"),
    [
        ("claude-sonnet-5-5", "high", {"type": "between_tools"}),
        ("claude-haiku-5-5", "low", {"type": "disabled"}),
        ("claude-sonnet-5-5", "max", {"type": "adaptive"}),
        ("claude-fable-5-2", "low", {"type": "adaptive"}),
        ("claude-opus-5-5", "medium", {"type": "adaptive"}),
    ],
)
def test_thinking_turned_off_uses_the_models_own_switch_and_never_one_the_model_rejects(
    model_id: str, effort: str, expected: dict[str, str]
) -> None:
    api = Anthropic()
    run(api.provider("http://proxy.example:9"), request(model(model_id), thinking=False, effort=effort))
    assert api.bodies[0]["thinking"] == expected


def test_compaction_is_asked_for_at_the_requests_bound_where_the_model_can_and_its_block_goes_back_as_it_came() -> None:
    api = Anthropic(
        message_start()
        + [
            {"type": "content_block_start", "index": 0, "content_block": {"type": "compaction", "content": None}},
            {"type": "content_block_delta", "index": 0, "delta": {"type": "compaction_delta", "content": "We painted the sky.", "encrypted_content": "enc-c"}},
            {"type": "content_block_stop", "index": 0},
        ]
        + text_block(1, "Done.")
        + message_end()
    )
    provider = api.provider()
    message = ended(run(provider, request(compact=120_000))).message
    run(provider, request(messages=[asked(), message, asked("More.", "m-3")]))
    run(provider, request(model(can=EVERYTHING - {"compaction"}), compact=120_000))
    run(provider, request(compact=1_000))
    asking, replaying, unable, tiny = api.bodies
    assert asking["context_management"] == {
        "edits": [{"type": "compact_20260112", "trigger": {"type": "input_tokens", "value": 120_000}}]
    }
    assert tiny["context_management"]["edits"][0]["trigger"]["value"] >= 50_000, "never under the least the API takes"
    assert "compact-2026-01-12" in api.headers[0]["anthropic-beta"]
    compaction = message["parts"][0]
    assert compaction["type"] == "provider" and compaction["data"] == {"type": "compaction", "content": "We painted the sky.", "encrypted_content": "enc-c"}
    assert replaying["messages"][1]["content"][0] == compaction["data"] and "context_management" not in replaying
    assert "compact-2026-01-12" in api.headers[1]["anthropic-beta"]
    assert "context_management" not in unable


# OpenRouter: a stand-in Chat Completions endpoint


def chunk(delta: dict[str, Any] | None = None, finish: str | None = None, **extra: Any) -> dict[str, Any]:
    """One Chat Completions chunk."""
    return {
        "id": "gen-01",
        "object": "chat.completion.chunk",
        "created": 1795705284,
        "model": "openai/gpt-5.6",
        "choices": [{"index": 0, "delta": delta or {}, "finish_reason": finish}],
        **extra,
    }


def stream_body(chunks: list[dict[str, Any]], done: bool = True) -> bytes:
    """Chunks as OpenRouter streams them, with its keep-alive comments between them."""
    lines = [": OPENROUTER PROCESSING\n\n"]
    for one in chunks:
        lines.append(f"data: {json.dumps(one)}\n\n")
        lines.append(": OPENROUTER PROCESSING\n\n")
    if done:
        lines.append("data: [DONE]\n\n")
    return "".join(lines).encode()


USAGE = {"prompt_tokens": 1500, "completion_tokens": 50, "total_tokens": 1550, "cost": 0.0123, "prompt_tokens_details": {"cached_tokens": 1000, "cache_write_tokens": 200}}


def finished(reason: str = "stop", usage: dict[str, Any] | None = None) -> list[dict[str, Any]]:
    """The chunks that end a reply: the finish, then the usage chunk that repeats it."""
    return [chunk(finish=reason), chunk({"content": "", "role": "assistant"}, reason, usage=usage or USAGE)]


class OpenRouter:
    """A stand-in for OpenRouter's Chat Completions that answers each request with the next reply and records it."""

    def __init__(self, *replies: list[dict[str, Any]] | bytes | Callable[[httpx.Request], httpx.Response]) -> None:
        self.replies = list(replies)
        self.requests: list[httpx.Request] = []
        self.bodies: list[dict[str, Any]] = []

    def __call__(self, sent: httpx.Request) -> httpx.Response:
        self.requests.append(sent)
        self.bodies.append(json.loads(sent.content))
        reply = self.replies.pop(0) if self.replies else [chunk({"content": "Done."}), *finished()]
        if callable(reply):
            return reply(sent)
        content = reply if isinstance(reply, bytes) else stream_body(reply)
        return httpx.Response(200, headers={"content-type": "text/event-stream"}, content=content)

    def provider(self) -> OpenRouterProvider:
        """An adapter whose client talks to this stand-in."""
        return OpenRouterProvider(
            "sk-or-test",
            "https://openrouter.ai/api/v1/",
            site_url="https://moody.example",
            transport=httpx.MockTransport(self),
        )


GPT = model("openai/gpt-5.6", "openrouter", efforts=("xhigh", "high", "medium", "low", "minimal", "none"))


def test_an_openrouter_reply_streams_reasoning_and_words_and_keeps_its_reasoning_details() -> None:
    api = OpenRouter(
        [
            chunk({"role": "assistant", "content": ""}),
            chunk({"reasoning": "Purple ", "reasoning_details": [{"type": "reasoning.text", "text": "Purple ", "index": 0, "format": "anthropic-claude-v1"}]}),
            chunk({"reasoning": "is a hue.", "reasoning_details": [{"type": "reasoning.text", "text": "is a hue.", "index": 0}]}),
            chunk({"reasoning_details": [{"type": "reasoning.text", "text": "", "signature": "sig-or", "index": 0}]}),
            chunk({"content": "Done"}),
            chunk({"content": ", it is purple."}),
            *finished(),
        ]
    )
    steps = run(api.provider(), request(GPT))
    assert isinstance(steps[0], Began) and steps[0].message_id == "gen-01"
    shown = [step for step in steps if isinstance(step, (Opened, Grew, Closed))]
    assert shown == [
        Opened(0, "thinking"),
        Grew(0, "Purple "),
        Grew(0, "is a hue."),
        Closed(0),
        Opened(1, "text"),
        Grew(1, "Done"),
        Grew(1, ", it is purple."),
        Closed(1),
    ]
    end = ended(steps)
    thinking, text = end.message["parts"]
    assert end.stop == "end" and end.message["model"] == GPT.id and text["text"] == "Done, it is purple."
    assert (thinking["provider"], thinking["model"], thinking["text"]) == ("openrouter", GPT.id, "Purple is a hue.")
    assert thinking["opaque"] == {
        "reasoning_details": [
            {"type": "reasoning.text", "text": "Purple is a hue.", "index": 0, "format": "anthropic-claude-v1", "signature": "sig-or"}
        ]
    }


def test_an_openrouter_call_written_in_many_pieces_is_called_once_whole() -> None:
    pieces = ['{"wh', 'at": "s', 'ky", "size"', ": 3}"]
    api = OpenRouter(
        [
            chunk({"tool_calls": [{"index": 0, "id": "call_1", "type": "function", "function": {"name": "paint", "arguments": ""}}]}),
            *(chunk({"tool_calls": [{"index": 0, "function": {"arguments": piece}}]}) for piece in pieces),
            *finished("tool_calls"),
        ]
    )
    steps = run(api.provider(), request(GPT))
    (call,) = [step.call for step in steps if isinstance(step, Called)]
    assert call == {"type": "tool_call", "id": "call_1", "name": "paint", "arguments": {"what": "sky", "size": 3}}
    assert ended(steps).stop == "tool_use"


def test_two_parallel_openrouter_calls_are_called_in_the_order_of_their_index() -> None:
    api = OpenRouter(
        [
            chunk({"tool_calls": [{"index": 1, "id": "call_b", "function": {"name": "look", "arguments": '{"at": '}}]}),
            chunk({"tool_calls": [{"index": 0, "id": "call_a", "function": {"name": "look", "arguments": '{"at": "sky"}'}}]}),
            chunk({"tool_calls": [{"index": 1, "function": {"arguments": '"sea"}'}}]}),
            *finished("tool_calls"),
        ]
    )
    calls = [step.call for step in run(api.provider(), request(GPT)) if isinstance(step, Called)]
    assert [(call["id"], call["arguments"]["at"]) for call in calls] == [("call_a", "sky"), ("call_b", "sea")]


def test_an_openrouter_call_without_an_id_gets_one_and_one_not_json_is_kept_as_written() -> None:
    api = OpenRouter(
        [
            chunk({"tool_calls": [{"index": 0, "function": {"name": "look", "arguments": '{"at": sky}'}}]}),
            chunk({"tool_calls": [{"index": 1, "function": {"name": "look", "arguments": ""}}]}),
            *finished("stop"),
        ]
    )
    steps = run(api.provider(), request(GPT))
    first, second = [step.call for step in steps if isinstance(step, Called)]
    assert first["id"] and first["id"] != second["id"]
    assert first["arguments"] == {} and first["raw"] == '{"at": sky}'
    assert second["arguments"] == {} and "raw" not in second
    assert ended(steps).stop == "tool_use"


def test_an_openrouter_web_search_record_is_reported_and_kept_in_the_reasoning() -> None:
    record = {
        "type": "reasoning.server_tool_call",
        "tool_name": "openrouter:web_search",
        "tool_call_id": "call_s",
        "arguments": '{"query": "purple sky"}',
        "result": '{"results": [{"title": "Moody skies", "url": "https://moody.example/a"}]}',
        "index": 0,
    }
    api = OpenRouter([chunk({"reasoning_details": [record]}), chunk({"content": "Found it."}), *finished()])
    provider = api.provider()
    steps = run(provider, request(GPT, server_tools=frozenset({"web_search"})))
    assert ServerCalled("call_s", "web_search", {"query": "purple sky"}) in steps
    (over,) = [step for step in steps if isinstance(step, ServerAnswered)]
    assert over.ok and over.summary == "Moody skies"
    message = ended(steps).message
    assert message["parts"][0]["opaque"] == {"reasoning_details": [record]}
    run(provider, request(GPT, messages=[asked(), message, asked("Thanks.", "m-3")]))
    assert api.bodies[1]["messages"][2]["reasoning_details"] == [record]
    assert {"type": "openrouter:web_search"} in api.bodies[0]["tools"]


def test_openrouter_reasoning_goes_back_only_to_the_model_that_wrote_it() -> None:
    api = OpenRouter()
    provider = api.provider()
    conversation = written_by_openrouter()
    conversation[1]["parts"].insert(0, written_by_claude()[1]["parts"][0])
    run(provider, request(GPT, messages=conversation))
    run(provider, request(model("moonshotai/kimi-k3.1-pro", "openrouter"), messages=conversation))
    same, other = (body["messages"][2] for body in api.bodies)
    assert same["reasoning_details"] == conversation[1]["parts"][1]["opaque"]["reasoning_details"]
    assert "reasoning_details" not in other and "reasoning" not in other
    assert other["content"] == same["content"] == "Painting." and other["tool_calls"] == same["tool_calls"]


def test_a_picture_a_tool_returned_follows_the_tool_messages_as_a_user_message() -> None:
    api = OpenRouter()
    conversation = answered_conversation()
    conversation[2]["parts"][1]["content"].append({"type": "image", "media_type": "image/png", "data": "iVBORw0K"})
    run(api.provider(), request(GPT, messages=conversation))
    messages = api.bodies[0]["messages"]
    assert [message["role"] for message in messages] == ["system", "user", "assistant", "tool", "tool", "user"]
    assert [message["tool_call_id"] for message in messages[3:5]] == ["call_a", "call_b"]
    assert messages[3]["content"].startswith("Error") and "next message" in messages[4]["content"]
    pictures = messages[5]["content"]
    image = next(part for part in pictures if part["type"] == "image_url")
    assert image["image_url"]["url"] == "data:image/png;base64,iVBORw0K"
    assert "call_b" in pictures[0]["text"] and pictures.index(image) < pictures.index({"type": "text", "text": "Also check the sun."})


def test_openrouter_usage_counts_the_caches_reads_and_writes_apart_and_its_cost() -> None:
    usage = ended(run(OpenRouter().provider(), request(GPT))).usage
    assert (usage.input_tokens, usage.cache_read_tokens, usage.cache_write_tokens, usage.output_tokens) == (300, 1000, 200, 50)
    assert usage.cost_usd == 0.0123 and priced(GPT, usage) == 0.0123


def openrouter_error(status: int, message: str, **extra: Any) -> Callable[[httpx.Request], httpx.Response]:
    """A reply that is an error of OpenRouter's shape, before the stream is committed."""
    headers = extra.pop("headers", {})
    body = {"error": {"code": status, "message": message, **extra}}
    return lambda sent: httpx.Response(status, headers=headers, json=body)


@pytest.mark.parametrize(
    ("reply", "expected", "wait"),
    [
        (openrouter_error(429, "Rate limited.", headers={"Retry-After": "30"}), "rate_limit", 30.0),
        (openrouter_error(402, "Insufficient credits."), "billing", None),
        (openrouter_error(402, "Too much in flight.", metadata={"limit_source": "openrouter_in_flight_budget"}, headers={"Retry-After": "5"}), "rate_limit", 5.0),
        (openrouter_error(401, "No auth credentials found."), "auth", None),
        (openrouter_error(403, "Request blocked: prompt injection patterns detected"), "auth", None),
        (openrouter_error(403, "Budget limit exceeded.", metadata={"limit_source": "openrouter_key_limit"}), "billing", None),
        (openrouter_error(408, "Timed out."), "server", None),
        (openrouter_error(502, "Provider returned error."), "server", None),
        (openrouter_error(503, "No available provider.", headers={"Retry-After": "2"}), "overloaded", 2.0),
        (openrouter_error(524, "Edge timeout."), "server", None),
        (openrouter_error(400, "Too long.", metadata={"error_type": "context_length_exceeded"}), "context", None),
        (openrouter_error(400, "This endpoint's maximum context length is 131072 tokens."), "context", None),
        (openrouter_error(400, "Invalid model specified."), "invalid", None),
        (openrouter_error(404, "No such model."), "invalid", None),
    ],
)
def test_each_openrouter_failure_becomes_the_kind_the_loop_decides_by(
    reply: Callable[[httpx.Request], httpx.Response], expected: str, wait: float | None
) -> None:
    steps, problem = failed(OpenRouter(reply).provider(), request(GPT))
    assert steps == [] and problem.kind == expected and problem.retry_after == wait


@pytest.mark.parametrize(
    ("error", "expected"),
    [
        ({"code": 502, "message": "Provider disconnected unexpectedly", "metadata": {"error_type": "provider_unavailable"}}, "server"),
        ({"code": 429, "message": "Rate limit exceeded", "metadata": {"error_type": "rate_limit_exceeded"}}, "rate_limit"),
        ({"code": 503, "message": "Overloaded", "metadata": {"error_type": "provider_overloaded"}}, "overloaded"),
    ],
)
def test_an_error_chunk_in_the_middle_of_an_openrouter_stream_fails_the_reply(error: dict[str, Any], expected: str) -> None:
    api = OpenRouter([chunk({"content": "Half"}), chunk({"content": ""}, "error", error=error)])
    steps, problem = failed(api.provider(), request(GPT))
    assert isinstance(steps[0], Began) and Grew(0, "Half") in steps and problem.kind == expected


def test_a_policy_decline_from_openrouter_ends_the_reply_as_a_refusal() -> None:
    decline = {"code": 403, "message": "The provider refused.", "metadata": {"error_type": "refusal"}}
    api = OpenRouter(
        [chunk({"content": "I will "}), chunk({"tool_calls": [{"index": 0, "id": "c", "function": {"name": "look", "arguments": "{}"}}]}), chunk({}, "error", error=decline)],
        openrouter_error(403, "Flagged.", metadata={"error_type": "content_policy_violation"}),
    )
    provider = api.provider()
    during = run(provider, request(GPT))
    before = run(provider, request(GPT))
    assert ended(during).stop == ended(before).stop == "refusal"
    assert not any(isinstance(step, Called) for step in during)
    assert [part["type"] for part in ended(during).message["parts"]] == ["text"] and ended(before).message["parts"] == []


@pytest.mark.parametrize(
    ("reason", "expected"),
    [("stop", "end"), ("length", "max_tokens"), ("content_filter", "refusal"), ("tool_calls", "tool_use")],
)
def test_each_openrouter_finish_becomes_the_loops_stop(reason: str, expected: str) -> None:
    api = OpenRouter([chunk({"content": "Some words."}), *finished(reason)])
    assert ended(run(api.provider(), request(GPT))).stop == expected


def test_an_openrouter_reply_cut_off_before_it_finished_is_a_network_failure() -> None:
    api = OpenRouter(stream_body([chunk({"content": "Half"})], done=False))
    steps, problem = failed(api.provider(), request(GPT))
    assert Grew(0, "Half") in steps and problem.kind == "network"


def test_openrouter_out_of_reach_is_a_network_failure() -> None:
    def refuse(sent: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("connection refused", request=sent)

    assert failed(OpenRouter(refuse).provider(), request(GPT))[1].kind == "network"


def test_the_openrouter_request_for_a_small_conversation() -> None:
    api = OpenRouter()
    chosen = model("openai/gpt-5.6", "openrouter", efforts=("high", "medium", "low"), max_output=200_000)
    run(
        api.provider(),
        request(chosen, messages=answered_conversation(), tools=tools(), server_tools=frozenset({"web_search", "web_fetch"}), effort="xhigh"),
    )
    sent, body = api.requests[0], api.bodies[0]
    assert sent.url == "https://openrouter.ai/api/v1/chat/completions"
    assert sent.headers["authorization"] == "Bearer sk-or-test"
    assert sent.headers["http-referer"] == "https://moody.example" and sent.headers["x-openrouter-title"] == "Moody"
    assert body["model"] == chosen.id and body["stream"] is True and body["max_tokens"] <= chosen.max_output
    assert body["messages"][0] == {"role": "system", "content": "You are Moody."}
    assert [tool.get("type") for tool in body["tools"]] == ["function", "function", "openrouter:web_search", "openrouter:web_fetch"]
    assert [tool["function"]["name"] for tool in body["tools"][:2]] == ["Agent", "look"]
    assert body["tools"][1]["function"]["parameters"] == tools()[0].input_schema
    assert body["parallel_tool_calls"] is True and body["reasoning"] == {"effort": "high"}
    assert body["session_id"] == "m-1" and "cache_control" not in json.dumps(body)
    assistant = body["messages"][2]
    assert assistant["content"] is None and [call["id"] for call in assistant["tool_calls"]] == ["call_a", "call_b"]
    assert json.loads(assistant["tool_calls"][0]["function"]["arguments"]) == {"at": "sky"}
    assert [message.get("tool_call_id") for message in body["messages"][3:5]] == ["call_a", "call_b"]


@pytest.mark.parametrize(
    ("model_id", "system_marked", "conversation_marked"),
    [("anthropic/claude-sonnet-5.5", True, True), ("google/gemini-3.5-flash", True, False), ("deepseek/deepseek-v4", False, False)],
)
def test_openrouter_marks_the_cache_only_for_the_families_that_need_it(model_id: str, system_marked: bool, conversation_marked: bool) -> None:
    api = OpenRouter()
    run(api.provider(), request(model(model_id, "openrouter")))
    body = api.bodies[0]
    system = body["messages"][0]["content"]
    assert (isinstance(system, list) and system[0]["cache_control"] == {"type": "ephemeral"}) == system_marked
    assert ("cache_control" in body) == conversation_marked


@pytest.mark.parametrize("asked_of", [(Anthropic, model()), (OpenRouter, model("anthropic/claude-sonnet-5.5", "openrouter"))])
def test_a_question_asked_by_itself_does_not_pay_for_a_cache_nothing_reads(asked_of: tuple[Any, Model]) -> None:
    api = asked_of[0]()
    anyio.run(answered, api.provider(), request(asked_of[1]))
    assert "cache_control" not in api.bodies[0], "the conversation"
    assert "cache_control" in json.dumps(api.bodies[0]), "the prompt every such question shares"


def test_reasoning_is_turned_off_only_on_a_model_that_lists_none_and_is_kept_unshown_either_way() -> None:
    reasoned = [chunk({"reasoning_details": [{"type": "reasoning.encrypted", "data": "enc-1", "index": 0}]}), chunk({"reasoning": "Hidden."}), chunk({"content": "Done."}), *finished()]
    api = OpenRouter(reasoned, list(reasoned))
    mandatory = model("google/gemini-3.5-flash", "openrouter", efforts=("high", "medium", "low", "minimal"))
    optional = run(api.provider(), request(GPT, thinking=False))
    required = run(api.provider(), request(mandatory, thinking=False, effort="low"))
    assert api.bodies[0]["reasoning"] == {"effort": "none"} and api.bodies[1]["reasoning"] == {"effort": "low"}
    for steps in (optional, required):
        assert not any(isinstance(step, Opened) and step.kind == "thinking" for step in steps)
        thinking = ended(steps).message["parts"][0]
        assert thinking["text"] == "" and thinking["opaque"]["reasoning_details"][0]["data"] == "enc-1"


def test_the_nearest_effort_is_the_lower_of_two_as_near_and_never_none() -> None:
    assert nearest_effort("high", ("max", "high", "low")) == "high"
    assert nearest_effort("xhigh", ("max", "high", "low")) == "high"
    assert nearest_effort("max", ("high", "medium", "low")) == "high"
    assert nearest_effort("low", ("high", "minimal", "none")) == "minimal"
    assert nearest_effort("low", ("none",)) is None and nearest_effort("low", None) is None


def test_a_conversation_one_provider_wrote_reaches_the_other_without_its_reasoning_or_blocks() -> None:
    to_openrouter, to_anthropic = OpenRouter(), Anthropic()
    run(to_openrouter.provider(), request(GPT, messages=written_by_claude()))
    run(to_anthropic.provider(), request(messages=written_by_openrouter()))
    assistant = to_openrouter.bodies[0]["messages"][2]
    assert assistant["content"] == "Painting." and assistant["tool_calls"][0]["id"] == "toolu_1"
    assert "reasoning_details" not in assistant and "reasoning" not in assistant
    assert [block["type"] for block in to_anthropic.bodies[0]["messages"][1]["content"]] == ["text", "tool_use"]


def test_a_call_another_provider_named_with_characters_anthropic_refuses_keeps_its_pairing() -> None:
    conversation = written_by_openrouter()
    conversation[1]["parts"][2]["id"] = "functions.paint:0"
    conversation[2]["parts"][0]["id"] = "functions.paint:0"
    api = Anthropic()
    run(api.provider(), request(messages=conversation))
    call = api.bodies[0]["messages"][1]["content"][-1]
    result = api.bodies[0]["messages"][2]["content"][0]
    assert call["id"] == result["tool_use_id"] and ":" not in call["id"] and "." not in call["id"]


def test_each_adapter_lets_go_of_its_connections() -> None:
    async def close() -> tuple[bool, bool]:
        openrouter = OpenRouter().provider()
        own = AnthropicProvider("sk-ant-test")
        await openrouter.aclose()
        await own.aclose()
        return openrouter.client.is_closed, own.client.is_closed()

    assert anyio.run(close) == (True, True)
