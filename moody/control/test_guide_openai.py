# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Exercise the scene contract and the guide planner's account-scoped provider stream."""

from __future__ import annotations

import asyncio
import json
from collections.abc import AsyncIterator
from copy import deepcopy
from dataclasses import replace
from typing import Any

import pytest

import guide_openai
import guide_plan
from agent import deployed_providers
from models import CHATGPT, MOODY, Model, Price
from providers import Began, Called, Ended, Grew, Opened, ProviderError, Request, Step, Usage
from service import Sessions
from test_api import CATALOG, FakeLauncher, FakeStore, InlineJobs, config

ASTRA = Model(guide_openai.MODEL_ID, CHATGPT, "Astra", 256_000, 32_000, Price(0, 0), frozenset(), None, frozenset({MOODY}))


@pytest.fixture
def scene() -> dict[str, Any]:
    return {
        "title": "The last train",
        "fps": 24,
        "aspect_ratio": "9:16",
        "shots": [
            {
                "id": f"s0{number}",
                "frames": 24,
                "action": "A traveler waits for a train.",
                "reveal": "The platform is empty.",
                "movement": "Slow push in",
                "camera": [{"frame": 0, "eye": [0, 1.6, 5], "target": [0, 1, 0], "lens": 32, "roll": 0}],
                "objects": [{
                    "id": "traveler",
                    "shape": "person",
                    "color": "#F2B84B",
                    "size": [0.55, 1.8, 0.35],
                    "keys": [{"frame": 0, "position": [0, 0, 0], "rotation": [0, 50, 0], "pose": "idle", "visible": True}],
                }],
            }
            for number in (1, 2)
        ],
        "references": [{"role": "traveler", "description": "Traveler in a saffron coat", "tag": "@traveler-still"}],
        "style": "Blue hour",
        "continuity": "Same traveler throughout",
        "audio": "",
        "exclusions": "No crowds",
    }


class Stream:
    """Script a provider stream for this account alone."""

    name = CHATGPT

    def __init__(self, value: Any, *, stop: str = "end") -> None:
        self.text = value if isinstance(value, str) else json.dumps(value)
        self.stop = stop
        self.requests: list[Request] = []
        self.closed = False

    async def stream(self, request: Request) -> AsyncIterator[Step]:
        self.requests.append(request)
        yield Began("reply")
        yield Opened(0, "text")
        half = len(self.text) // 2
        yield Grew(0, self.text[:half])
        if self.stop == "network":
            raise ProviderError("auth", "private-token-must-never-be-returned")
        if self.stop == "missing":
            return
        if self.stop == "call":
            yield Called({"type": "tool_call", "id": "command", "name": "run", "arguments": {"cmd": "abc"}})
        yield Grew(0, self.text[half:])
        yield Ended({"id": "reply", "role": "assistant", "parts": [{"type": "text", "text": self.text}]}, self.stop, Usage())

    async def aclose(self) -> None:
        self.closed = True


def connected(provider: Stream, model: Model = ASTRA) -> guide_openai.Connection:
    async def resolve(_: str, __: str) -> tuple[Model, Stream]:
        return model, provider

    return resolve


def test_validate_loads_the_shared_scene_and_checks_requested_duration(scene: dict[str, Any]) -> None:
    assert guide_plan.loads(json.dumps(scene)) == guide_plan.validate(scene, seconds=2, aspect_ratio="9:16")
    assert guide_plan.frame_count(0.0625) == 2
    with pytest.raises(ValueError, match="60"):
        guide_plan.validate(scene, seconds=2.5)
    with pytest.raises(ValueError, match="aspect ratio"):
        guide_plan.validate(scene, aspect_ratio="16:9")


@pytest.mark.parametrize(
    ("path", "value"),
    [
        (("fps",), True),
        (("fps",), 24.0),
        (("title",), "\udc80"),
        (("references", 0, "tag"), "../../escape"),
        (("shots", 0, "frames"), 0),
        (("shots", 0, "camera", 0, "frame"), 1),
        (("shots", 0, "camera", 0, "eye"), [0, 1, 0]),
        (("shots", 0, "camera", 0, "lens"), float("nan")),
        (("shots", 0, "objects", 0, "size"), [1, 0, 1]),
        (("shots", 0, "objects", 0, "keys", 0, "visible"), 1),
    ],
)
def test_reject_invalid_scene_fields(scene: dict[str, Any], path: tuple[str | int, ...], value: Any) -> None:
    part = scene
    for component in path[:-1]:
        part = part[component]
    part[path[-1]] = value
    with pytest.raises(ValueError):
        guide_plan.validate(scene)


def test_reject_unknown_fields_duplicate_ids_and_invalid_tracks(scene: dict[str, Any]) -> None:
    first, second = scene["shots"]
    first["command"] = "bad"
    with pytest.raises(ValueError, match="exactly"):
        guide_plan.validate(scene)
    first.pop("command")
    second["id"] = first["id"]
    with pytest.raises(ValueError, match="unique id"):
        guide_plan.validate(scene)
    second["id"] = "s02"
    first["camera"].append(dict(first["camera"][0], frame=24))
    with pytest.raises(ValueError, match="inside the shot"):
        guide_plan.validate(scene)


@pytest.mark.parametrize("raw", [b"\xff", '{"fps":24,"fps":24}', '{"roll":NaN}', '```json\n{}\n```'])
def test_reject_malformed_json(raw: str | bytes) -> None:
    with pytest.raises(ValueError):
        guide_plan.decode(raw)


def test_stream_uses_only_the_account_connection_with_live_model_access(scene: dict[str, Any]) -> None:
    alice = Stream(scene)
    bob_scene = {**scene, "title": "Other project"}
    bob = Stream(bob_scene)
    looked_up = []

    async def resolve(user: str, model: str) -> tuple[Model, Stream] | None:
        looked_up.append((user, model))
        streams = {"alice": alice, "bob": bob}
        return (ASTRA, streams[user]) if user in streams else None

    sessions = Sessions(config(), CATALOG, FakeStore(), FakeLauncher(), InlineJobs(), guide_openai_connection=resolve)
    connection = guide_openai.connection_for(sessions, "alice", deployed_providers(sessions))
    assert connection is resolve
    assert guide_openai.plan(connection, "alice", "Quiet train", seconds=2) == scene
    assert guide_openai.plan(connection, "bob", "Other train", seconds=2) == bob_scene
    with pytest.raises(guide_openai.GuideError, match="authorized ChatGPT"):
        guide_openai.plan(connection, "carol", "A train", seconds=2)
    assert looked_up == [(user, "chatgpt:gpt-6.3-astra") for user in ("alice", "bob", "carol")]
    one, two = alice.requests[0], bob.requests[0]
    assert one.model == two.model == ASTRA
    assert one.tools == [] and one.server_tools == frozenset()
    assert one.max_tokens == guide_openai.MAX_OUTPUT
    assert one.messages[0]["id"] != two.messages[0]["id"]
    assert "Quiet train" in str(one.messages) and "Quiet train" not in str(two.messages)
    assert "JSON Schema" in one.system and alice.closed and bob.closed


def test_unavailable_guide_does_not_call_a_fallback(scene: dict[str, Any]) -> None:
    sessions = Sessions(config(), CATALOG, FakeStore(), FakeLauncher(), InlineJobs())
    connection = guide_openai.connection_for(sessions, "owner", deployed_providers(sessions))
    assert connection is None
    with pytest.raises(guide_openai.GuideError, match="authorized ChatGPT"):
        guide_openai.plan(connection, "owner", "A train")
    for model in (replace(ASTRA, id="gpt-other"), replace(ASTRA, provider="openrouter")):
        stream = Stream(scene)
        with pytest.raises(guide_openai.GuideError, match="authorized ChatGPT"):
            guide_openai.plan(connected(stream, model), "owner", "A train", seconds=2)
        assert stream.requests == [] and stream.closed


def test_one_shot_revision_merges_only_that_shot(scene: dict[str, Any]) -> None:
    prior = deepcopy(scene)
    revised = deepcopy(scene["shots"][1])
    revised["camera"][0]["lens"] = 85
    stream = Stream(revised)
    result = guide_openai.plan(connected(stream), "owner", None, previous=scene, shot="s02", feedback="Tighter lens")
    assert result == {**prior, "shots": [prior["shots"][0], revised]}
    assert scene == prior
    assert stream.requests[0].max_tokens == guide_openai.SHOT_OUTPUT
    for unauthorized in ({**revised, "id": "s01"}, {**revised, "frames": 25}):
        with pytest.raises(guide_openai.GuideError, match="original shot ID and frame count"):
            guide_openai.plan(connected(Stream(unauthorized)), "owner", None, previous=scene, shot="s02", feedback="Tighter lens")
    unused = Stream(revised)
    with pytest.raises(guide_openai.GuideError, match="keep the guide's duration"):
        guide_openai.plan(connected(unused), "owner", None, previous=scene, shot="s02", seconds=4, feedback="Tighter lens")
    assert unused.requests == []


@pytest.mark.parametrize(
    ("stop", "expected"),
    [
        ("refusal", "declined"),
        ("max_tokens", "did not finish"),
        ("missing", "ended before"),
        ("network", "authorized ChatGPT"),
        ("call", "attempted a tool call"),
    ],
)
def test_incomplete_streams_fail_closed(scene: dict[str, Any], stop: str, expected: str) -> None:
    stream = Stream(scene, stop=stop)
    with pytest.raises(guide_openai.GuideError, match=expected) as failed:
        guide_openai.plan(connected(stream), "owner", "A train", seconds=2)
    assert "private-token" not in str(failed.value)
    assert stream.closed


def test_malformed_or_wrong_duration_does_not_become_a_guide(scene: dict[str, Any]) -> None:
    with pytest.raises(guide_openai.GuideError, match="valid guide JSON"):
        guide_openai.plan(connected(Stream('{"title":"one","title":"two"}')), "owner", "A train")
    with pytest.raises(guide_openai.GuideError, match="192"):
        guide_openai.plan(connected(Stream(scene)), "owner", "A train")


def test_timeout_and_turn_cancellation_close_the_stream(monkeypatch: pytest.MonkeyPatch) -> None:
    class Slow(Stream):
        async def stream(self, request: Request) -> AsyncIterator[Step]:
            self.requests.append(request)
            yield Began("reply")
            await asyncio.Event().wait()

    timed = Slow("")
    with monkeypatch.context() as settings:
        settings.setattr(guide_openai, "REQUEST_SECONDS", 0.01)
        with pytest.raises(guide_openai.GuideError, match="timed out"):
            guide_openai.plan(connected(timed), "owner", "A train", alive=lambda: True)
    canceled = Slow("")
    with pytest.raises(guide_openai.GuideError, match="turn stopped"):
        guide_openai.plan(connected(canceled), "owner", "A train", alive=lambda: not canceled.requests)
    assert timed.closed and canceled.closed
