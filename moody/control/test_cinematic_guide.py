# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""The agent's guide workflow with a project workspace and no provider calls."""

from __future__ import annotations

import copy
import hashlib
import json
import shlex
from types import SimpleNamespace
from typing import Any

import pytest
from httpx import AsyncClient, MockTransport

import provider_chatgpt
from agent import Shown
from chatgpt_plan import Listed
from generation import HAPPY_WAN
from provider_chatgpt import FORBIDDEN
from scripted_fal import ScriptedFal
from test_api import (
    ALICE, BOB, connect_plan, ended, events, expiring, fal_catalog, mark_bob, message, new_project, picture_entry, plan,
    plan_tokens, reply, say, studio, tool_results, use,
)
from test_guide_openai import ASTRA, Stream
from test_provider_chatgpt import ChatGPT, coded, completed, created, message_item

__all__ = ["fal_catalog", "studio", "plan"]


def scene() -> dict[str, Any]:
    """Two short shots with one performer and one separate appearance still."""
    def shot(name: str, action: str) -> dict[str, Any]:
        return {
            "id": name, "frames": 48, "action": action, "reveal": "The pier is empty.", "movement": "Slow push in",
            "camera": [{"frame": 0, "eye": [0, 1, 5], "target": [0, 1, 0], "lens": 35, "roll": 0}],
            "objects": [{"id": "person", "shape": "person", "color": "#E8A240", "size": [0.4, 1.8, 0.3],
                         "keys": [{"frame": 0, "position": [0, 0, 0], "rotation": [0, 0, 0], "pose": "stand", "visible": True}]}],
        }

    return {
        "title": "A private title", "fps": 24, "aspect_ratio": "9:16",
        "shots": [shot("s01", "A traveler looks back."), shot("s02", "The traveler walks away.")],
        "references": [{"role": "traveler", "tag": "", "description": "A traveler in a gold coat."}],
        "style": "Wide silhouettes", "continuity": "Same coat", "audio": "Wind", "exclusions": "No signs",
    }


@pytest.fixture
def workspace(monkeypatch: pytest.MonkeyPatch, studio: SimpleNamespace) -> SimpleNamespace:
    """Model the CLI contract and leave preview storage, approval, and library binding to the real agent."""
    revisions: dict[str, dict[str, Any]] = {}
    current: dict[str, str] = {}
    made: set[tuple[str, str, str, str | None]] = set()
    called: list[str] = []
    run_command = studio.launcher.exec

    def exec_command(sandbox: str, command: str, timeout: int, *, stdin: bytes | None = None) -> tuple[int, str]:
        if " cutroom guide " not in command:
            return run_command(sandbox, command, timeout)
        called.append(command)
        _, directory, _, _, action, name, *args = shlex.split(command.split(" && ", 1)[1])
        options = dict(zip(args[::2], args[1::2], strict=True))
        folder = directory.split("=", 1)[1]
        if action == "save":
            assert options == {"--plan-file": "-", "--expect": current.get(name, "none")}
            assert stdin is not None
            revision = hashlib.sha256(stdin).hexdigest()
            revisions[revision] = json.loads(stdin)
            current[name] = revision
        if name not in current:
            return 1, f"cutroom guide: guide '{name}' has no saved revision\n"
        revision = options.get("--revision", current[name])
        if action == "render" and revision != current[name]:
            return 1, f"cutroom guide: stale guide revision, current is {current[name]}\n"
        quality = options.get("--quality", "draft")
        shot = options.get("--shot")
        key = (name, revision, quality, shot)
        stem = f"guides/{name}/{revision}/{quality}" + (f"-{shot}" if shot else "")
        if action == "render":
            made.add(key)
            studio.launcher.files[f"{folder}/{stem}.mp4"] = b"blocking video"
            studio.launcher.files[f"{folder}/{stem}.jpg"] = b"shot sheet"
        return 0, json.dumps({
            "name": name, "revision": revision, "current_revision": current[name], "plan": revisions[revision],
            "quality": quality, "shot": shot, "video": f"{stem}.mp4" if key in made else None,
            "sheet": f"{stem}.jpg" if key in made else None,
            "digests": {field: hashlib.sha256(studio.launcher.files[f"{folder}/{stem}.{ext}"]).hexdigest()
                        for field, ext in (("video", "mp4"), ("sheet", "jpg"))} if key in made else {},
        })

    def prepared(sandbox: str, folder: str, path: str, kind: str, scratch: str, look: bool) -> Shown:
        data = studio.launcher.read_file(sandbox, f"{folder}/{path}", 2048)
        name = path.rsplit("/", 1)[-1]
        return Shown({"kind": kind, "name": name}, data, "video/mp4" if kind == "video" else "image/jpeg", name, {})

    monkeypatch.setattr(studio.launcher, "exec", exec_command)
    monkeypatch.setattr(studio.agent, "prepared", prepared)
    return SimpleNamespace(called=called, current=current)


def run(studio: SimpleNamespace, project: str, words: str, **args: Any) -> dict[str, Any]:
    call = use("cinematic_guide", name="train", **args)
    studio.model.script(reply(call), reply(say("I worked on the motion guide.")))
    response = message(studio.client, project, words)
    assert response.status_code == 202, response.text
    return tool_results(studio.model.requests[-1])[call["id"]]


def test_guide_preview_revision_and_explicit_handoff(
    studio: SimpleNamespace, workspace: SimpleNamespace, fal_catalog: ScriptedFal,
) -> None:
    project = new_project(studio.client)["id"]
    studio.store.profiles[ALICE.id]["credits"] = 100_000
    picture_entry(studio, project, "@traveler", "Traveler look")
    source = scene()
    new_shot = copy.deepcopy(source["shots"][1])
    new_shot["camera"][0]["lens"] = 50
    streams = [Stream(source), Stream(new_shot)]
    opened = []

    async def connect(user: str, model: str) -> tuple[Any, Stream]:
        assert (user, model) == (ALICE.id, ASTRA.id)
        stream = streams[len(opened)]
        opened.append(stream)
        return ASTRA, stream

    studio.sessions.guide_openai_connection = connect
    planned = json.loads(run(studio, project, "Plan a preview.", action="plan", brief="A traveler waits on a pier.", seconds=4)["content"])
    original = planned["revision"]
    assert [(shot["id"], shot["start_seconds"], shot["end_seconds"]) for shot in planned["shots"]] == [
        ("s01", 0, 2), ("s02", 2, 4),
    ]
    assert not any(" render " in line or "A private title" in line for line in workspace.called)
    run(studio, project, "Show it.", action="render", revision=original)
    changed = json.loads(run(
        studio, project, "Use a longer lens in shot s02.", action="revise", revision=original, shot="s02", feedback="50 mm for shot s02",
    )["content"])["revision"]
    assert original != changed
    prior = json.loads(run(studio, project, "Show the earlier version.", action="review", revision=original)["content"])
    assert prior["revision"] == original and prior["current_revision"] == changed
    stale = run(studio, project, "Try the old guide.", action="handoff", revision=original)
    assert "requires the current" in stale["content"]
    run(studio, project, "Show the adjusted shot.", action="render", revision=changed, shot="s02")
    not_ready = run(studio, project, "Handoff now.", action="handoff", revision=changed)
    assert "complete current guide preview" in not_ready["content"]
    run(studio, project, "Show the complete sequence.", action="render", revision=changed)
    handoff = json.loads(run(studio, project, "Approve the guide", action="handoff", revision=changed, approved=True,
                             reference_tags={"traveler": "@traveler"})["content"])
    assert handoff["revision"] == changed
    assert handoff["draft"]["arguments"]["references"] == [handoff["guide_video"], "@traveler"]
    history = events(studio.client, project)["events"]
    previews = [item["data"] for item in history if item["kind"] == "preview"]
    assert [item["kind"] for item in previews[-1]["items"]] == ["video", "image"]
    assert any(item["kind"] == "library" and item["data"]["asset"]["tag"] == handoff["guide_sheet"] for item in history)
    (motion,) = [row for row in studio.store.tables["assets"].values() if row["tag"] == handoff["guide_video"]]
    assert motion["media"][0]["seconds"] == 4 and motion["media"][0]["guide_revision"] == changed
    assert opened == streams and all(stream.closed and len(stream.requests) == 1 for stream in streams)
    assert not fal_catalog.runs
    studio.model.script(reply(use(handoff["draft"]["tool"], **handoff["draft"]["arguments"])), reply(say("I made the 480p take.")))
    assert message(studio.client, project, "Generate the approved 480p test.").status_code == 202
    assert ended(studio.client, project)[-1]["ok"]
    (endpoint, sent), = fal_catalog.runs
    assert endpoint == HAPPY_WAN and sent["duration"] == 4 and sent["resolution"] == "480p"
    assert len(sent["reference_video_urls"]) == len(sent["reference_image_urls"]) == 1
    assert "Video 1" in sent["prompt"] and "Image 1" in sent["prompt"]


def test_guide_unavailable_and_invalid_local_plan_never_start_workspace(studio: SimpleNamespace, workspace: SimpleNamespace) -> None:
    project = new_project(studio.client)["id"]
    unavailable = run(studio, project, "Plan it with ChatGPT.", action="plan", brief="A traveler waits.")
    assert "ChatGPT Astra is unavailable" in unavailable["content"]
    malformed = run(studio, project, "Use this plan locally.", action="plan", plan={"code": "do anything"})
    assert "exactly these fields" in malformed["content"]
    assert not workspace.called and not studio.launcher.started and not studio.fal.calls


def test_countdown_cannot_approve_handoff(studio: SimpleNamespace, workspace: SimpleNamespace, monkeypatch: pytest.MonkeyPatch) -> None:
    project = new_project(studio.client)["id"]
    planned = json.loads(run(studio, project, "Use this plan locally.", action="plan", plan=scene())["content"])
    run(studio, project, "Show it.", action="render", revision=planned["revision"])
    monkeypatch.setattr(studio.agent, "made_on_default", lambda turn: True)
    confirmations = []

    def decline(*arguments: Any) -> tuple[bool, str]:
        confirmations.append(arguments)
        return False, "The person declined."

    monkeypatch.setattr(studio.agent, "wait_for_approval", decline)
    result = run(studio, project, "Approve the guide", action="handoff", revision=planned["revision"], approved=True)
    assert "declined" in result["content"]
    assert len(confirmations) == 1 and confirmations[0][-1] is False
    assert not studio.fal.calls


def test_handoff_refuses_a_video_changed_after_preview(studio: SimpleNamespace, workspace: SimpleNamespace) -> None:
    project = new_project(studio.client)["id"]
    planned = json.loads(run(studio, project, "Use this plan locally.", action="plan", plan=scene())["content"])
    run(studio, project, "Show it.", action="render", revision=planned["revision"])
    video = next(path for path in studio.launcher.files if path.endswith("draft.mp4"))
    studio.launcher.files[video] = b"changed after preview"
    denied = run(studio, project, "Approve the guide", action="handoff", revision=planned["revision"], approved=True)
    assert "changed since it was shown" in denied["content"]
    assert not studio.fal.calls


def test_connected_plan_streams_the_owners_astra_guide(plan, workspace, monkeypatch):
    """Use the normal Settings, model-list, refresh and Responses paths with only the network replaced."""
    project = new_project(plan.client)["id"]
    plan.chatgpt.listing.append(Listed("gpt-6.3-astra", "GPT-6.3 Astra", 0, True, ("medium",)))
    assert connect_plan(plan).status_code == 200
    before = plan_tokens(plan)
    expiring(plan)
    replies = ChatGPT(
        [*created(), *message_item(0, json.dumps(scene())), *completed()],
        coded(429, "subscription_sharing_usage_limit_exceeded", "private details"),
    )
    clients = []

    def client(**kwargs):
        clients.append(AsyncClient(transport=MockTransport(replies), **kwargs))
        return clients[-1]

    monkeypatch.setattr(provider_chatgpt.httpx, "AsyncClient", client)
    result = run(plan, project, "Plan it.", action="plan", brief="A traveler waits.", seconds=4)
    assert not result.get("is_error"), result["content"]
    assert json.loads(result["content"])["shots"][0]["id"] == "s01"
    sent, = replies.requests
    assert str(sent.url) == "https://api.openai.com/v1/responses"
    assert plan.chatgpt.refreshes == [before["refresh"]]
    assert sent.headers["Authorization"] == f"Bearer {plan_tokens(plan)['access']}"
    body, = replies.bodies
    assert body["model"] == "gpt-6.3-astra" and body["store"] is False
    assert not (body.keys() & (FORBIDDEN | {"tools"}))
    assert "A traveler waits." in json.dumps(body["input"])
    assert clients[0].is_closed and not plan.fal.calls
    assert plan.sessions.guide_openai_connection is None

    revision = json.loads(result["content"])["revision"]
    limited = run(plan, project, "Move closer.", action="revise", shot="s01", revision=revision, feedback="Move closer.")
    assert limited["is_error"] and "usage limit" in limited["content"] and "private details" not in limited["content"]
    assert workspace.current["train"] == revision and not plan.fal.calls
    assert len(replies.requests) == 2 and all(client.is_closed for client in clients)


def test_another_accounts_astra_model_cannot_be_used_for_a_guide(plan, workspace):
    project = new_project(plan.client)["id"]
    assert connect_plan(plan).status_code == 200
    mark_bob(plan)
    plan.chatgpt.listing.append(Listed("gpt-6.3-astra", "GPT-6.3 Astra", 0, True, ()))
    assert connect_plan(plan, "bob-token", "mallory").status_code == 200
    assert "chatgpt:gpt-6.3-astra" in plan.sessions.plan_models(BOB.id)
    result = run(plan, project, "Plan it.", action="plan", brief="A traveler waits.")
    assert "ChatGPT Astra is unavailable" in result["content"]
    assert not workspace.called and not plan.launcher.started and not plan.fal.calls
