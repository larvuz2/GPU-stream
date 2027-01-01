# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""The ChatGPT plan adapter, replaying Responses API event streams through a stand-in transport.

The adapter runs over an `httpx.MockTransport` that answers with server-sent
events as the Responses API writes them and records each request it was sent,
which is how a test sees the body and headers the adapter builds. The token
is a counting stand-in for the person's sign-in. No test reaches the network.
"""

from __future__ import annotations

import json
from dataclasses import replace
from typing import Any, Callable

import anyio
import httpx
import pytest

from provider_chatgpt import FORBIDDEN, NAMESPACE, ChatGPTProvider, slug
from providers import Began, Called, Closed, Grew, Message, Opened, ProviderError, ServerAnswered, ServerCalled
from test_providers import asked, ended, failed, model, request, run, tools, written_by_claude, written_by_openrouter

PLAN = model("chatgpt:gpt-6.2-sol", "chatgpt", efforts=("xhigh", "high", "medium", "low", "minimal", "none"))
USAGE = {
    "input_tokens": 1500,
    "input_tokens_details": {"cached_tokens": 1000, "cache_write_tokens": 0},
    "output_tokens": 50,
    "output_tokens_details": {"reasoning_tokens": 20},
    "total_tokens": 1550,
}


def sse(events: list[dict[str, Any]]) -> bytes:
    """Events as the Responses API streams them: each event's type, then its data."""
    return "".join(f"event: {event['type']}\ndata: {json.dumps(event)}\n\n" for event in events).encode()


def created() -> list[dict[str, Any]]:
    """The event that starts a reply."""
    return [{"type": "response.created", "response": {"id": "resp_01", "status": "in_progress", "output": []}}]


def message_item(index: int, *pieces: str, phase: str | None = None, identifier: str = "") -> list[dict[str, Any]]:
    """An assistant message written in pieces, then whole."""
    item_id = identifier or f"msg_{index}"
    whole: dict[str, Any] = {
        "type": "message",
        "id": item_id,
        "role": "assistant",
        "status": "completed",
        "content": [{"type": "output_text", "text": "".join(pieces), "annotations": []}],
    }
    if phase:
        whole["phase"] = phase
    return [
        {"type": "response.output_item.added", "output_index": index, "item": {**whole, "content": [], "status": "in_progress"}},
        *(
            {"type": "response.output_text.delta", "item_id": item_id, "output_index": index, "content_index": 0, "delta": piece, "logprobs": []}
            for piece in pieces
        ),
        {"type": "response.output_item.done", "output_index": index, "item": whole},
    ]


def reasoning_item(index: int, *summaries: str, encrypted: str = "enc-whole") -> list[dict[str, Any]]:
    """A reasoning item: its summary parts as they are written, then whole with its encrypted content."""
    item_id = f"rs_{index}"
    whole = {
        "type": "reasoning",
        "id": item_id,
        "summary": [{"type": "summary_text", "text": text} for text in summaries],
        "encrypted_content": encrypted,
    }
    return [
        {"type": "response.output_item.added", "output_index": index, "item": {**whole, "summary": [], "encrypted_content": "enc-"}},
        *(
            {"type": "response.reasoning_summary_text.delta", "item_id": item_id, "output_index": index, "summary_index": place, "delta": text}
            for place, text in enumerate(summaries)
        ),
        {"type": "response.output_item.done", "output_index": index, "item": whole},
    ]


def call_item(index: int, call_id: str, name: str, *pieces: str, namespace: str | None = NAMESPACE) -> list[dict[str, Any]]:
    """A function call whose arguments are written in pieces, then whole."""
    item_id = f"fc_{index}"
    whole: dict[str, Any] = {"type": "function_call", "id": item_id, "call_id": call_id, "name": name, "arguments": "".join(pieces), "status": "completed"}
    if namespace:
        whole["namespace"] = namespace
    return [
        {"type": "response.output_item.added", "output_index": index, "item": {**whole, "arguments": "", "status": "in_progress"}},
        *(
            {"type": "response.function_call_arguments.delta", "item_id": item_id, "output_index": index, "delta": piece}
            for piece in pieces
        ),
        {"type": "response.function_call_arguments.done", "item_id": item_id, "output_index": index, "arguments": "".join(pieces)},
        {"type": "response.output_item.done", "output_index": index, "item": whole},
    ]


def completed(usage: dict[str, Any] | None = None) -> list[dict[str, Any]]:
    """The event that ends a reply that is whole."""
    return [{"type": "response.completed", "response": {"id": "resp_01", "status": "completed", "usage": usage or USAGE}}]


def incomplete(reason: str) -> list[dict[str, Any]]:
    """The event that ends a reply cut short."""
    response = {"id": "resp_01", "status": "incomplete", "incomplete_details": {"reason": reason}, "usage": USAGE}
    return [{"type": "response.incomplete", "response": response}]


class ChatGPT:
    """A stand-in for the Responses API that answers each request with the next reply and records what it was sent.

    `tokens` counts the times the adapter asked for a token.
    """

    def __init__(self, *replies: list[dict[str, Any]] | bytes | Callable[[httpx.Request], httpx.Response]) -> None:
        self.replies = list(replies)
        self.requests: list[httpx.Request] = []
        self.bodies: list[dict[str, Any]] = []
        self.tokens = 0

    def __call__(self, sent: httpx.Request) -> httpx.Response:
        self.requests.append(sent)
        self.bodies.append(json.loads(sent.content))
        reply = self.replies.pop(0) if self.replies else [*created(), *message_item(0, "Done."), *completed()]
        if callable(reply):
            return reply(sent)
        content = reply if isinstance(reply, bytes) else sse(reply)
        return httpx.Response(200, headers={"content-type": "text/event-stream"}, content=content)

    def token(self) -> str:
        """A fresh token for each request, as the person's sign-in gives one."""
        self.tokens += 1
        return f"tok-{self.tokens}"

    def provider(self) -> ChatGPTProvider:
        """An adapter whose client talks to this stand-in."""
        client = httpx.AsyncClient(transport=httpx.MockTransport(self))
        return ChatGPTProvider(self.token, "https://api.openai.com/v1/", http=client)


def chatgpt_error(status: int, body: dict[str, Any], **headers: str) -> Callable[[httpx.Request], httpx.Response]:
    """A reply that is a failure before the stream opens."""
    return lambda sent: httpx.Response(status, headers=headers, json=body)


def coded(status: int, code: str | None, message: str = "Refused.", param: str | None = None, **headers: str) -> Callable[[httpx.Request], httpx.Response]:
    """A failure with OpenAI's `error` object."""
    return chatgpt_error(status, {"error": {"message": message, "type": "invalid_request_error", "param": param, "code": code}}, **headers)


def answered_conversation() -> list[Message]:
    """The person's message, a model's two calls, and their results, with more words after them."""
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
                {"type": "tool_result", "id": "call_a", "content": [{"type": "text", "text": "Gone."}], "is_error": True},
                {"type": "tool_result", "id": "call_b", "content": [{"type": "text", "text": "Blue."}], "is_error": False},
                {"type": "text", "text": "Also check the sun."},
            ],
        },
    ]


def test_the_request_for_a_small_conversation_holds_to_the_routes_rules() -> None:
    api = ChatGPT()
    run(api.provider(), request(PLAN, messages=answered_conversation(), tools=tools(), server_tools=frozenset({"web_search", "web_fetch"}), effort="max"))
    sent, body = api.requests[0], api.bodies[0]
    assert str(sent.url) == "https://api.openai.com/v1/responses"
    assert sent.headers["authorization"] == "Bearer tok-1" and api.tokens == 1
    assert sent.headers["accept"] == "text/event-stream" and sent.headers["content-type"] == "application/json"
    assert body["model"] == "gpt-6.2-sol" == slug(PLAN.id)
    assert body["store"] is False and body["stream"] is True and "instructions" not in body and "prompt_cache_key" not in body
    assert not FORBIDDEN & set(body) and "previous_response_id" in FORBIDDEN and "max_output_tokens" in FORBIDDEN
    assert body["reasoning"] == {"effort": "xhigh", "summary": "auto"} and body["include"] == ["reasoning.encrypted_content"]
    assert body["parallel_tool_calls"] is True
    grouped, search = body["tools"]
    assert search == {"type": "web_search"} and grouped["type"] == "namespace" and grouped["name"] == NAMESPACE
    assert [tool["name"] for tool in grouped["tools"]] == ["Agent", "look"]
    assert grouped["tools"][1] == {"type": "function", "name": "look", "description": "Look at something.", "parameters": tools()[0].input_schema, "strict": False}
    assert all(item.get("role") != "system" for item in body["input"])
    assert [item.get("type") for item in body["input"]] == ["message", "message", "function_call", "function_call", "function_call_output", "function_call_output", "message"]
    assert body["input"][0] == {"type": "message", "role": "developer", "content": [{"type": "input_text", "text": "You are Moody."}]}
    assert body["input"][1] == {"type": "message", "role": "user", "content": [{"type": "input_text", "text": "Make the sky purple."}]}
    assert body["input"][2] == {"type": "function_call", "call_id": "call_a", "name": "look", "arguments": '{"at": "sky"}'}
    assert body["input"][4] == {"type": "function_call_output", "call_id": "call_a", "output": "Error: Gone."}
    assert body["input"][6]["content"] == [{"type": "input_text", "text": "Also check the sun."}]


def test_the_conversations_key_is_the_session_id_header_and_nothing_is_sent_without_one() -> None:
    api = ChatGPT()
    provider = api.provider()
    run(provider, replace(request(PLAN), cache_key="abc123"))
    run(provider, request(PLAN))
    assert api.requests[0].headers["session-id"] == "abc123" and "session-id" not in api.requests[1].headers
    assert api.bodies[0] == api.bodies[1], "the key only helps the cache: it asks for nothing else"


def test_web_search_is_declared_only_when_asked_and_no_summary_when_thinking_is_off() -> None:
    api = ChatGPT()
    run(api.provider(), request(PLAN, tools=tools(), server_tools=frozenset({"web_fetch"}), thinking=False, effort="low"))
    body = api.bodies[0]
    assert [tool["type"] for tool in body["tools"]] == ["namespace"]
    assert body["reasoning"] == {"effort": "low"}


def test_words_stream_in_pieces_and_end_the_reply() -> None:
    api = ChatGPT([*created(), *message_item(0, "Done", ", it is purple."), *completed()])
    steps = run(api.provider(), request(PLAN))
    assert steps[0] == Began("resp_01")
    assert [step for step in steps if isinstance(step, (Opened, Grew, Closed))] == [
        Opened(0, "text"),
        Grew(0, "Done"),
        Grew(0, ", it is purple."),
        Closed(0),
    ]
    end = ended(steps)
    assert end.stop == "end" and end.message["id"] == "resp_01" and end.message["model"] == PLAN.id
    assert end.message["parts"] == [{"type": "text", "text": "Done, it is purple."}]


def test_a_reasoning_summary_is_shown_and_its_item_goes_back_verbatim_before_the_call_it_preceded() -> None:
    api = ChatGPT(
        [
            *created(),
            *reasoning_item(0, "Purple is ", "a hue."),
            *message_item(1, "Painting.", phase="commentary"),
            *call_item(2, "call_1", "paint", '{"color": "purple"}'),
            *completed(),
        ]
    )
    provider = api.provider()
    steps = run(provider, request(PLAN))
    assert [step for step in steps if isinstance(step, (Opened, Grew, Closed))][:5] == [
        Opened(0, "thinking"),
        Grew(0, "Purple is"),
        Grew(0, " \n\na hue."),
        Closed(0),
        Opened(1, "text"),
    ]
    end = ended(steps)
    assert end.stop == "tool_use"
    thinking = end.message["parts"][0]
    assert thinking["text"] == "Purple is \n\na hue." and (thinking["provider"], thinking["model"]) == ("chatgpt", PLAN.id)
    assert thinking["opaque"]["encrypted_content"] == "enc-whole"
    result: Message = {"id": "m-3", "role": "user", "parts": [{"type": "tool_result", "id": "call_1", "content": [{"type": "text", "text": "Painted."}], "is_error": False}]}
    run(provider, request(PLAN, messages=[asked(), end.message, result]))
    replayed = api.bodies[1]["input"]
    assert [item["type"] for item in replayed] == ["message", "message", "reasoning", "message", "function_call", "function_call_output"]
    assert replayed[2] == {"type": "reasoning", "id": "rs_0", "summary": [{"type": "summary_text", "text": "Purple is "}, {"type": "summary_text", "text": "a hue."}], "encrypted_content": "enc-whole"}
    assert replayed[3] == {"type": "message", "role": "assistant", "content": "Painting.", "phase": "commentary"}
    assert replayed[4] == {"type": "function_call", "call_id": "call_1", "name": "paint", "arguments": '{"color": "purple"}', "namespace": NAMESPACE}
    assert api.tokens == 2


def test_reasoning_goes_back_only_to_the_model_that_wrote_it() -> None:
    api = ChatGPT([*created(), *reasoning_item(0, "Hmm."), *message_item(1, "Done."), *completed()])
    provider = api.provider()
    message = ended(run(provider, request(PLAN))).message
    other = model("chatgpt:gpt-6.1-sol", "chatgpt")
    run(provider, request(other, messages=[asked(), message, asked("Thanks.", "m-3")]))
    assert [item["type"] for item in api.bodies[1]["input"]] == ["message", "message", "message", "message"]


def test_one_call_written_in_many_pieces_is_called_once_whole_under_its_bare_name() -> None:
    pieces = ['{"wh', 'at": "s', 'ky", "size"', ": 3}"]
    api = ChatGPT([*created(), *call_item(0, "call_1", "agent.look", *pieces, namespace=None), *completed()])
    steps = run(api.provider(), request(PLAN, tools=tools()))
    (call,) = [step.call for step in steps if isinstance(step, Called)]
    assert call == {"type": "tool_call", "id": "call_1", "name": "look", "arguments": {"what": "sky", "size": 3}}
    assert ended(steps).stop == "tool_use" and call in ended(steps).message["parts"]


def test_two_parallel_calls_are_called_in_the_order_written() -> None:
    api = ChatGPT([*created(), *call_item(0, "call_a", "look", '{"at": "sky"}'), *call_item(1, "call_b", "look", '{"at": "sea"}'), *completed()])
    calls = [step.call for step in run(api.provider(), request(PLAN, tools=tools())) if isinstance(step, Called)]
    assert [(call["id"], call["name"], call["arguments"]["at"]) for call in calls] == [("call_a", "look", "sky"), ("call_b", "look", "sea")]


def test_a_call_whose_arguments_are_not_a_json_object_comes_with_none_and_what_was_written() -> None:
    api = ChatGPT([*created(), *call_item(0, "call_1", "look", '{"at": sky}'), *call_item(1, "call_2", "look", "[1]"), *completed()])
    first, second = [step.call for step in run(api.provider(), request(PLAN, tools=tools())) if isinstance(step, Called)]
    assert first["arguments"] == {} and first["raw"] == '{"at": sky}'
    assert second["arguments"] == {} and second["raw"] == "[1]"


def test_a_picture_a_tool_returned_goes_back_in_its_output_as_parts() -> None:
    api = ChatGPT()
    conversation = answered_conversation()
    conversation[2]["parts"][1]["content"].append({"type": "image", "media_type": "image/png", "data": "iVBORw0K"})
    conversation[0]["parts"].append({"type": "image", "media_type": "image/jpeg", "data": "/9j/"})
    run(api.provider(), request(PLAN, messages=conversation))
    items = api.bodies[0]["input"]
    assert items[5]["output"] == [{"type": "input_text", "text": "Blue."}, {"type": "input_image", "image_url": "data:image/png;base64,iVBORw0K"}]
    assert items[1]["content"][1] == {"type": "input_image", "image_url": "data:image/jpeg;base64,/9j/", "detail": "auto"}


def test_a_web_search_is_reported_with_its_query_and_kept_to_send_back() -> None:
    search = {
        "type": "web_search_call",
        "id": "ws_1",
        "status": "completed",
        "action": {"type": "search", "query": "purple sky", "sources": [{"type": "url", "url": "https://moody.example/a"}]},
    }
    api = ChatGPT(
        [
            *created(),
            {"type": "response.output_item.added", "output_index": 0, "item": {**search, "status": "in_progress"}},
            {"type": "response.output_item.done", "output_index": 0, "item": search},
            *message_item(1, "Found it."),
            *completed(),
        ]
    )
    provider = api.provider()
    steps = run(provider, request(PLAN, server_tools=frozenset({"web_search"})))
    assert ServerCalled("ws_1", "web_search", {"query": "purple sky"}) in steps
    assert ServerAnswered("ws_1", True, "https://moody.example/a") in steps
    message = ended(steps).message
    run(provider, request(PLAN, messages=[asked(), message, asked("Thanks.", "m-3")]))
    assert api.bodies[1]["input"][2] == search


def test_usage_counts_the_caches_reads_apart_and_no_cost() -> None:
    usage = ended(run(ChatGPT().provider(), request(PLAN))).usage
    assert (usage.input_tokens, usage.cache_read_tokens, usage.cache_write_tokens, usage.output_tokens) == (500, 1000, 0, 50)
    assert usage.cost_usd is None


def test_another_providers_reasoning_and_blocks_are_dropped_while_its_words_and_calls_go_on() -> None:
    for conversation in (written_by_claude(), written_by_openrouter()):
        api = ChatGPT()
        run(api.provider(), request(PLAN, messages=conversation))
        items = api.bodies[0]["input"]
        assert [item["type"] for item in items] == ["message", "message", "message", "function_call", "function_call_output"]
        assert items[2] == {"type": "message", "role": "assistant", "content": "Painting."}
        assert items[3]["call_id"] == items[4]["call_id"] and items[3]["name"] == "paint" and "namespace" not in items[3]
        assert json.loads(items[3]["arguments"]) == {"color": "purple"} and items[4]["output"] == "Painted."


@pytest.mark.parametrize(
    ("reply", "expected", "wait"),
    [
        (chatgpt_error(401, {"detail": "Missing direct permission."}), "auth", None),
        (coded(401, "subscription_sharing_invalid_user"), "auth", None),
        (coded(403, "subscription_sharing_user_not_eligible"), "auth", None),
        (coded(403, "subscription_sharing_route_not_supported"), "auth", None),
        (coded(403, "chatpass_v2_scope_not_authorized"), "auth", None),
        (coded(403, "chatpass_v2_invalid_authorization_context"), "auth", None),
        (chatgpt_error(403, {"detail": "Region not permitted."}), "auth", None),
        (coded(429, "subscription_sharing_usage_limit_exceeded", **{"Retry-After": "30"}), "billing", None),
        (coded(429, "rate_limit_exceeded", **{"Retry-After": "30"}), "rate_limit", 30.0),
        (chatgpt_error(503, {"detail": "Direct routing unavailable."}), "overloaded", None),
        (coded(503, "subscription_sharing_usage_unavailable", **{"retry-after-ms": "1500"}), "overloaded", 1.5),
        (coded(503, "subscription_sharing_user_unavailable"), "overloaded", None),
        (coded(500, "server_error"), "server", None),
        (coded(502, None, "Bad gateway."), "server", None),
        (coded(400, "context_length_exceeded", "Too long."), "context", None),
        (coded(400, None, "Your input exceeds the context window of this model."), "context", None),
        (coded(400, "invalid_value", "Invalid value for 'reasoning.effort'.", "reasoning.effort"), "invalid", None),
    ],
)
def test_each_failure_becomes_the_kind_the_loop_decides_by(reply: Callable[[httpx.Request], httpx.Response], expected: str, wait: float | None) -> None:
    steps, problem = failed(ChatGPT(reply).provider(), request(PLAN))
    assert steps == [] and problem.kind == expected and problem.retry_after == wait


def test_the_plans_usage_limit_in_the_middle_of_a_stream_is_a_billing_failure() -> None:
    error = {"code": "subscription_sharing_usage_limit_exceeded", "message": "You have hit your ChatGPT usage limit."}
    api = ChatGPT([*created(), *message_item(0, "Half"), {"type": "response.failed", "response": {"id": "resp_01", "status": "failed", "error": error}}])
    steps, problem = failed(api.provider(), request(PLAN))
    assert Grew(0, "Half") in steps and problem.kind == "billing" and "usage limit" in str(problem)


@pytest.mark.parametrize(
    ("code", "expected"),
    [("server_error", "server"), ("rate_limit_exceeded", "rate_limit"), ("subscription_sharing_usage_unavailable", "overloaded"), ("invalid_prompt", "invalid")],
)
def test_an_error_event_in_the_stream_fails_the_reply_by_its_code(code: str, expected: str) -> None:
    api = ChatGPT([*created(), {"type": "error", "code": code, "message": "Something went wrong.", "param": None}])
    assert failed(api.provider(), request(PLAN))[1].kind == expected


@pytest.mark.parametrize(("reason", "expected"), [("max_output_tokens", "max_tokens"), ("content_filter", "refusal")])
def test_an_incomplete_reply_stops_the_way_the_loop_reads(reason: str, expected: str) -> None:
    api = ChatGPT([*created(), *message_item(0, "Some words."), *incomplete(reason)])
    assert ended(run(api.provider(), request(PLAN))).stop == expected


def test_a_refusal_is_a_declined_reply_that_keeps_no_call() -> None:
    refusal = {"type": "message", "id": "msg_0", "role": "assistant", "status": "completed", "content": [{"type": "refusal", "refusal": "I can't help with that."}]}
    api = ChatGPT(
        [
            *created(),
            {"type": "response.refusal.delta", "item_id": "msg_0", "output_index": 0, "content_index": 0, "delta": "I can't help with that."},
            {"type": "response.output_item.done", "output_index": 0, "item": refusal},
            *call_item(1, "call_1", "look", "{}"),
            *completed(),
        ]
    )
    end = ended(run(api.provider(), request(PLAN)))
    assert end.stop == "refusal" and end.message["parts"] == [{"type": "text", "text": "I can't help with that."}]


def test_a_stream_that_ends_before_the_reply_is_whole_is_a_network_failure() -> None:
    api = ChatGPT([*created(), *message_item(0, "Half")])
    steps, problem = failed(api.provider(), request(PLAN))
    assert Grew(0, "Half") in steps and problem.kind == "network"


def test_openai_out_of_reach_is_a_network_failure() -> None:
    def refuse(sent: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("connection refused", request=sent)

    assert failed(ChatGPT(refuse).provider(), request(PLAN))[1].kind == "network"


def test_an_unsupported_capability_drops_web_search_then_ungroups_the_tools_and_is_remembered() -> None:
    api = ChatGPT(
        coded(400, "subscription_sharing_unsupported_capability", "Web search is not available.", "tools[1]"),
        coded(400, None, "Namespaces are not supported.", "tools[0].type"),
    )
    provider = api.provider()
    ask = request(PLAN, tools=tools(), server_tools=frozenset({"web_search"}))
    assert ended(run(provider, ask)).stop == "end"
    assert [[tool["type"] for tool in body["tools"]] for body in api.bodies] == [["namespace", "web_search"], ["namespace"], ["function", "function"]]
    assert api.tokens == 3
    run(provider, ask)
    assert len(api.bodies) == 4 and [tool["type"] for tool in api.bodies[3]["tools"]] == ["function", "function"]
    assert (provider.search, provider.grouped) == (False, False)


def test_an_unsupported_capability_with_nothing_left_to_drop_is_an_invalid_request() -> None:
    refused = coded(400, "subscription_sharing_unsupported_capability", "Not on this plan.", "tools")
    api = ChatGPT(refused, refused, refused)
    steps, problem = failed(api.provider(), request(PLAN, tools=tools(), server_tools=frozenset({"web_search"})))
    assert steps == [] and problem.kind == "invalid" and len(api.bodies) == 3


def test_a_failure_to_get_a_token_passes_through_and_nothing_is_sent() -> None:
    api = ChatGPT()

    def signed_out() -> str:
        raise ProviderError("auth", "Sign in with ChatGPT again.")

    provider = ChatGPTProvider(signed_out, "https://api.openai.com/v1", http=httpx.AsyncClient(transport=httpx.MockTransport(api)))
    steps, problem = failed(provider, request(PLAN))
    assert steps == [] and problem.kind == "auth" and str(problem) == "Sign in with ChatGPT again." and api.bodies == []


def test_the_adapter_lets_go_of_its_own_connections_but_not_of_a_client_it_was_given() -> None:
    async def close() -> tuple[bool, bool]:
        own = ChatGPTProvider(lambda: "tok", "https://api.openai.com/v1")
        given = ChatGPT().provider()
        await own.aclose()
        await given.aclose()
        return own.client.is_closed, given.client.is_closed

    assert anyio.run(close) == (True, False)
