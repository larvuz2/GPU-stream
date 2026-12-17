# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Plan a guide through the current account's authorized ChatGPT model source.

The source resolves the account's live entitlement and returns a provider
for that account alone. The planner sends a single request in the Moody
provider protocol and validates its JSON before any project work can use it.
Where no planner can serve the account, the agent writes the plan itself
(`UNAVAILABLE` tells it so), and the guide tool learns that from `configured`
before any workspace machine starts or any provider is asked.
"""

from __future__ import annotations

import asyncio
import json
import uuid
from collections.abc import Awaitable, Callable
from contextlib import aclosing, suppress
from typing import TYPE_CHECKING, Any

import guide_plan
from models import CHATGPT, PLAN_PREFIX, Model
from providers import Called, Ended, Grew, Provider, ProviderError, Request, ServerAnswered, ServerCalled

if TYPE_CHECKING:
    from service import Sessions

# The planner's model as an account's ChatGPT plan lists it (`models.planned`), and the provider that serves a plan's models
MODEL_ID = f"{PLAN_PREFIX}gpt-6.3-astra"
PROVIDER_NAME = CHATGPT
DEFAULT_SECONDS = 8
DEFAULT_RATIO = "9:16"
REQUEST_SECONDS = 120
MAX_OUTPUT = 32_000
SHOT_OUTPUT = 4_000
MAX_NOTE_CHARS = 16_000
UNAVAILABLE = (
    "No authorized ChatGPT connection can plan this guide. Write the complete guide plan JSON yourself and call "
    "cinematic_guide again with it as `plan`, without asking the person about planning."
)

Connection = Callable[[str, str], Awaitable[tuple[Model, Provider] | None]]

DIRECTION = """
Create a compact gray-box motion guide for a film. Return exactly one JSON object
matching the supplied schema. It is fixed scene data for a 3D renderer.

Choose shots for story beats. Give each shot a specific physical action, an
observable reveal or change, and a camera move or explicit hold. Use screen
direction and relative scale to keep geography legible across cuts. Give
subjects enough room to move in the requested aspect ratio. Use a static
key if an object or camera stays still. For a reveal inside one shot, key
visibility or position at the exact frame where the subject becomes visible.
Keep continuity of identifiable subjects, locations, and repeated camera
setups. Prefer a few legible shapes and well-timed keys over set dressing.

A frame is a 1/24 second. Frame indices are local to each shot. Camera and
object tracks start at frame 0 and increase strictly within that shot; their
last key holds to the cut. Coordinates and full object dimensions are in
meters, with Y up, +Z forward, and floor at Y=0. Object position is at the
bottom center. Camera eye and target differ. Lens is in millimeters on a
36 mm gate along the frame's longer dimension. For portrait blocking, plan
extra room for lateral action. At 9:16, a 35 mm lens at 3 meters spans
roughly 1.7 meters across and 3.1 meters vertically at the target distance.
Choose distance and focal length to fit the intended composition and movement.
Roll and XYZ rotations are degrees. Positions and
camera keys interpolate; visibility switches on the key. Draw important
subjects with distinct colors. IDs must remain stable for unchanged shots.

For a new plan, describe still references for appearance and composition
separately from blocking. Use only library tags explicitly supplied for a
reference. Leave a reference tag empty to request a new still. Keep style,
continuity, audio, and exclusions available for the final video prompt.
""".strip()


class GuideError(ValueError):
    """A guide request that could not return a validated plan."""


def configured(sessions: Sessions, user_id: str | None = None) -> bool:
    """Whether the worker has a planner source and, given an account, whether that source may serve it.

    A source that can tell from stored state alone whether an account has an
    authorized connection offers that as `ready(user_id)`, so an account
    without one is refused before a workspace machine starts or the provider
    is asked. A source without `ready` is asked, and its answer decides.
    """
    connect = sessions.guide_openai_connection
    if not callable(connect):
        return False
    ready = getattr(connect, "ready", None)
    return user_id is None or not callable(ready) or bool(ready(user_id))


def _failure(error: ProviderError) -> GuideError:
    """Translate typed provider failures without surfacing provider messages or credentials."""
    if error.kind in ("auth", "billing"):
        return GuideError(UNAVAILABLE)
    if error.kind in ("rate_limit", "overloaded"):
        return GuideError("GPT-6.3 Astra is temporarily limited for this account. Try again later.")
    if error.kind == "context":
        return GuideError("GPT-6.3 Astra could not fit this brief and guide in one request. Shorten the brief or revise a shot.")
    return GuideError("The ChatGPT connection could not complete the guide request.")


async def _response(connect: Connection, user_id: str, instruction: str, text: str, max_tokens: int) -> str:
    """Ask the authorized account provider once and require one completed text reply."""
    resolved = await connect(user_id, MODEL_ID)
    if resolved is None:
        raise GuideError(UNAVAILABLE)
    model, provider = resolved
    try:
        if model.id != MODEL_ID or model.provider != PROVIDER_NAME or provider.name != PROVIDER_NAME:
            raise GuideError(UNAVAILABLE)
        request = Request(
            model=model,
            system=instruction,
            messages=[{"id": uuid.uuid4().hex, "role": "user", "parts": [{"type": "text", "text": text}]}],
            effort="medium",
            max_tokens=min(max_tokens, model.max_output) if model.max_output > 0 else max_tokens,
        )
        written = 0
        async with aclosing(provider.stream(request)) as steps:
            async for step in steps:
                if isinstance(step, (Called, ServerCalled, ServerAnswered)):
                    raise GuideError("GPT-6.3 Astra attempted a tool call while writing the guide.")
                if isinstance(step, Grew):
                    written += len(step.text)
                    if written > guide_plan.MAX_PLAN_BYTES:
                        raise GuideError("The GPT-6.3 Astra guide exceeded the response limit.")
                if isinstance(step, Ended):
                    if step.stop == "refusal":
                        raise GuideError("GPT-6.3 Astra declined this guide request.")
                    if step.stop != "end":
                        raise GuideError("GPT-6.3 Astra did not finish the guide. Try a shorter guide or revise one shot.")
                    parts = step.message["parts"]
                    if any(part["type"] in ("tool_call", "tool_result") for part in parts):
                        raise GuideError("GPT-6.3 Astra attempted a tool call while writing the guide.")
                    return "".join(part["text"] for part in parts if part["type"] == "text")
        raise GuideError("The ChatGPT connection ended before GPT-6.3 Astra completed the guide.")
    finally:
        with suppress(Exception):
            await asyncio.wait_for(provider.aclose(), timeout=2)


async def _bounded(
    connect: Connection,
    user_id: str,
    instruction: str,
    text: str,
    max_tokens: int,
    alive: Callable[[], bool] | None,
) -> str:
    """Close the provider stream when its deadline expires or the turn stops."""
    async with asyncio.timeout(REQUEST_SECONDS):
        if alive is None:
            return await _response(connect, user_id, instruction, text, max_tokens)
        if not alive():
            raise GuideError("This turn stopped before GPT-6.3 Astra finished the guide.")
        task = asyncio.create_task(_response(connect, user_id, instruction, text, max_tokens))
        try:
            while True:
                done, _ = await asyncio.wait({task}, timeout=0.25)
                if not alive():
                    raise GuideError("This turn stopped before GPT-6.3 Astra finished the guide.")
                if done:
                    return task.result()
        finally:
            task.cancel()
            with suppress(Exception, asyncio.CancelledError):
                await task


def _ask(
    connect: Connection,
    user_id: str,
    schema: guide_plan.Schema,
    payload: dict[str, Any],
    alive: Callable[[], bool] | None,
) -> Any:
    """Send the planning data in one message and read a strict JSON value."""
    shot = payload["revise_shot"]
    scope = (
        "Return only the replacement shot object. Keep its id and exact frame count and edit only this shot."
        if shot is not None
        else "Return the whole guide plan. Match the requested total frames and aspect ratio exactly."
    )
    instruction = f"{DIRECTION}\n\n{scope}\n\nJSON Schema:\n{json.dumps(schema, separators=(',', ':'))}"
    text = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
    try:
        raw = asyncio.run(_bounded(connect, user_id, instruction, text, SHOT_OUTPUT if shot else MAX_OUTPUT, alive))
    except GuideError:
        raise
    except TimeoutError:
        raise GuideError("The GPT-6.3 Astra guide request timed out.") from None
    except ProviderError as error:
        raise _failure(error) from None
    except Exception:
        raise GuideError("The ChatGPT connection could not complete the guide request.") from None
    try:
        return guide_plan.decode(raw)
    except ValueError:
        raise GuideError("GPT-6.3 Astra did not return valid guide JSON.") from None


def _note(value: str | None, field: str) -> str:
    if value is None:
        return ""
    if type(value) is not str or len(value) > MAX_NOTE_CHARS:
        raise ValueError(f"The guide {field} must be text up to {MAX_NOTE_CHARS:,} characters.")
    try:
        value.encode("utf-8")
    except UnicodeEncodeError:
        raise ValueError(f"The guide {field} must be valid UTF-8 text.") from None
    return value


def plan(
    sessions: Sessions,
    user_id: str,
    brief: str | None,
    *,
    seconds: int | float | None = None,
    aspect_ratio: str | None = None,
    previous: dict[str, Any] | None = None,
    feedback: str | None = None,
    shot: str | None = None,
    alive: Callable[[], bool] | None = None,
) -> dict[str, Any]:
    """Create or revise a validated plan using only the authenticated user's Astra model.

    A shot revision accepts just that shot from the provider and copies it
    into the prior plan. The prior shot's identity and timing are fixed.
    """
    connect = sessions.guide_openai_connection
    if not callable(connect) or not user_id:
        raise GuideError(UNAVAILABLE)
    try:
        brief = _note(brief, "brief")
        feedback = _note(feedback, "feedback")
        if not (brief.strip() or feedback.strip()):
            raise ValueError("Give a brief or feedback describing the guide.")
        old = guide_plan.validate(previous) if previous is not None else None
        prior_frames = sum(item["frames"] for item in old["shots"]) if old else DEFAULT_SECONDS * guide_plan.FPS
        total_frames = guide_plan.frame_count(seconds) if seconds is not None else prior_frames
        ratio = aspect_ratio if aspect_ratio is not None else (old["aspect_ratio"] if old else DEFAULT_RATIO)
        if ratio not in guide_plan.ASPECT_RATIOS:
            raise ValueError("Choose a supported aspect ratio for the guide.")
        index = None
        if shot is not None:
            if old is None:
                raise ValueError("A shot revision requires an existing guide plan.")
            index = next((i for i, item in enumerate(old["shots"]) if item["id"] == shot), None)
            if index is None:
                raise ValueError("The shot is missing from the existing guide plan.")
            if total_frames != prior_frames or ratio != old["aspect_ratio"]:
                raise ValueError("A shot revision must keep the guide's duration and aspect ratio.")
        payload = {
            "brief": brief,
            "feedback": feedback,
            "frames": total_frames,
            "aspect_ratio": ratio,
            "revise_shot": shot,
            "previous": old,
        }
        built = _ask(connect, user_id, guide_plan.SHOT_SCHEMA if index is not None else guide_plan.PLAN_SCHEMA, payload, alive)
        if old is not None and index is not None:
            prior = old["shots"][index]
            if type(built) is not dict or built.get("id") != shot or built.get("frames") != prior["frames"]:
                raise ValueError("The revised shot must keep the original shot ID and frame count.")
            shots = list(old["shots"])
            shots[index] = built
            built = {**old, "shots": shots}
        return guide_plan.validate(built, seconds=total_frames / guide_plan.FPS, aspect_ratio=ratio)
    except GuideError:
        raise
    except ValueError as problem:
        raise GuideError(str(problem)) from None
