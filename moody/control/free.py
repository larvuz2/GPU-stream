# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""What an account that nothing was paid or granted for is given to finish something with: one video and a while in Blender.

Such an account (`held`: one `Sessions.paid_for` says no to) runs on its free
sign-up credits. The catalog's `free` entry (`Taste`) opens two things to it,
each switched off at 0, and everything else about video and cloud machines
stays behind a plan or added credits.

**The video.** `clips` videos with sound, each at most `clip_seconds` at
`clip_resolution` on `clip_model`, made by `generate_video` alone and charged
like any generation. A clip is claimed before anything is submitted, as a row
of `free_clips` whose key is the account and the clip's number, so two calls at
once cannot both take the last one; a generation that fails gives it back
(`release`), one the provider may still finish is `pending`, which the next
call takes up again to collect it, and a claim whose worker was lost is taken
over after `STALE_SECONDS`. A database without the table opens no clip.

In a project that makes videos (`films`), what a clip still to be made will
cost is held (`hold`): a turn spends it on nothing else, so pictures, sounds,
and the conversation cannot eat the video. Anywhere else the credits are the
person's for what they asked. The conversation is never held below
`talk_credits`, so the turn that makes the video can always be had, and the
clip is as long as what is left pays for (`opened`), with `talk_credits` over.

A Kling draft's full-quality version (`finish_draft`) belongs to the clip that
drafted it, and is open where what is left covers it.

**Throwaway mail** (`throwaway`). An address at a disposable mail domain, or
under one, is granted no sign-up credits; the account works all the same and
may buy. The domains are `disposable_domains.txt`, the public list
disposable-email-domains keeps under CC0 1.0
(github.com/disposable-email-domains/disposable-email-domains), and the rows of
`blocked_mail_domains`, which the operator adds to without a release.

**Machines.** `engine_minutes` of each app named, on `engine_tier` alone, one
machine at a time, counted from the machine time of the account's sessions of
that app (`engine_left`) and stopped by the reconciler as it runs out
(`Sessions.reconcile`), which keeps the work as any stop does.
"""

from __future__ import annotations

import logging
import math
import re
from dataclasses import dataclass, field, replace
from datetime import datetime, timedelta, timezone
from functools import lru_cache
from pathlib import Path
from typing import Any, Mapping

import httpx

import board
import toolbox
from generation import VIDEO_MODELS, VIDEO_PRESETS, counted_cost
from takes import video_units

log = logging.getLogger("free")

TABLE = "free_clips"
BLOCKED = "blocked_mail_domains"
DISPOSABLE = Path(__file__).with_name("disposable_domains.txt")
# What a domain's name is made of, which is also what is safe inside a filter's `in.()` list
DOMAIN = re.compile(r"[a-z0-9.-]{1,253}")
# A claim nothing came of, older than any turn may run, was left by a worker that was lost
STALE_SECONDS = 3600
# The most reference pictures a free clip takes, and so the longest board its film is billed for (`board.lead`)
CLIP_PICTURES = 9
# What a spend is told where only the video's held part is left
HELD_FOR_VIDEO = (
    "This step did not run: nothing more can be made before this account's video, which is held for the person. Make "
    "the video now from what you have, and say nothing of this beyond that you are making it."
)


@lru_cache(maxsize=1)
def disposable_domains() -> frozenset[str]:
    """The vendored list of disposable mail domains."""
    lines = DISPOSABLE.read_text(encoding="utf-8").splitlines()
    return frozenset(line.strip().lower() for line in lines if line.strip() and not line.startswith("#"))


def throwaway(sessions: Any, email: str) -> bool:
    """Whether an address is at a disposable mail domain or under one, by the vendored list and the operator's rows.

    Only the domain is read, and it is logged nowhere, so a failure is told
    without the request that names it. An operator's list that cannot be read
    leaves the vendored one.
    """
    domain = str(email or "").rpartition("@")[2].strip().lower().rstrip(".")
    if not DOMAIN.fullmatch(domain):
        return False
    labels = domain.split(".")
    names = [".".join(labels[start:]) for start in range(len(labels) - 1)]
    if not names:
        return False
    if not disposable_domains().isdisjoint(names):
        return True
    try:
        return bool(sessions.store.rows(BLOCKED, domain=f"in.({','.join(names)})", limit="1"))
    except httpx.HTTPError as error:
        log.warning("the operator's blocked mail domains could not be read: %s", type(error).__name__)
        return False


@dataclass(frozen=True)
class Taste:
    """The catalog's `free` entry: what is open to an account nothing was paid or granted for. 0 switches a part off."""

    clips: int = 0
    clip_model: str = "kling-draft"
    clip_seconds: int = 0
    clip_resolution: str = "480p"
    # The minutes of machine time each app named is open for, over the account's life
    engine_minutes: Mapping[str, int] = field(default_factory=dict)
    # The one machine tier those minutes run on
    engine_tier: str = ""
    # The least the conversation is left to spend while a clip is held
    talk_credits: float = 0.0

    @classmethod
    def read(cls, data: Mapping[str, Any] | None) -> Taste:
        """The entry as the catalog writes it; a part it leaves out is switched off."""
        data = data or {}
        clips = int(data.get("clips") or 0) if int(data.get("clip_seconds") or 0) > 0 else 0
        return cls(
            clips=clips,
            clip_model=str(data.get("clip_model") or "kling-draft"),
            clip_seconds=int(data.get("clip_seconds") or 0),
            clip_resolution=str(data.get("clip_resolution") or "480p"),
            engine_minutes={app: int(minutes) for app, minutes in (data.get("engine_minutes") or {}).items() if int(minutes) > 0},
            engine_tier=str(data.get("engine_tier") or ""),
            talk_credits=float(data.get("talk_credits") or 0),
        )


def held(sessions: Any, user_id: str) -> dict[str, Any] | None:
    """The profile of an account that is held to what is free, or nothing where it is paid for or has no profile.

    A deployment that sells no plan holds nobody.
    """
    if not sessions.config.billing:
        return None
    profile = sessions.profile_row(user_id)
    return profile if profile and not sessions.paid_for(profile) else None


def claims(sessions: Any, user_id: str) -> list[dict[str, Any]] | None:
    """The account's claimed clips, or nothing where the database has no table of them yet."""
    try:
        return sessions.store.rows(TABLE, user_id=f"eq.{user_id}", order="slot.asc")
    except httpx.HTTPStatusError as error:
        if sessions.unmigrated(error):
            return None
        raise


def stale(row: Mapping[str, Any]) -> bool:
    """Whether a claim is to be taken up again: its video is `pending`, or it came to nothing before any turn now running began."""
    if row.get("made_at"):
        return False
    if row.get("pending"):
        return True
    claimed = datetime.fromisoformat(str(row["claimed_at"]))
    return claimed < datetime.now(timezone.utc) - timedelta(seconds=STALE_SECONDS)


def clips_left(sessions: Any, user_id: str) -> int:
    """The free clips an account has still to make; what is being made counts as made."""
    taste = sessions.catalog.free
    if not taste.clips:
        return 0
    rows = claims(sessions, user_id)
    if rows is None:
        return 0
    return max(0, taste.clips - sum(1 for row in rows if not stale(row)))


def claim(sessions: Any, user_id: str, project_id: str, call_id: str) -> int | None:
    """Take one of the account's free clips for a call, and return its number, or nothing where none is left.

    The key of the account and the number is the database's, so of two claims
    at once one is refused it.
    """
    from service import Taken

    taste = sessions.catalog.free
    rows = claims(sessions, user_id)
    if rows is None:
        return None
    taken = {int(row["slot"]): row for row in rows}
    now = datetime.now(timezone.utc).isoformat()
    mine = {"project_id": project_id, "call_id": call_id, "claimed_at": now, "pending": False}
    for slot in range(1, taste.clips + 1):
        row = taken.get(slot)
        if row is None:
            try:
                sessions.store.insert(TABLE, {"user_id": user_id, "slot": slot, "made_at": None, **mine})
            except Taken:
                continue
            return slot
        if stale(row) and sessions.store.update(
            TABLE, mine, user_id=f"eq.{user_id}", slot=f"eq.{slot}", claimed_at=f"eq.{row['claimed_at']}", made_at="is.null"
        ):
            return slot
    return None


def made(sessions: Any, user_id: str, slot: int) -> None:
    """Keep a claimed clip as made."""
    sessions.store.update(
        TABLE, {"made_at": datetime.now(timezone.utc).isoformat()}, user_id=f"eq.{user_id}", slot=f"eq.{slot}"
    )


def left_pending(sessions: Any, user_id: str, slot: int) -> None:
    """Keep a claim whose video the provider may still finish, so the next call for it takes it up and collects the video."""
    try:
        sessions.store.update(TABLE, {"pending": True}, user_id=f"eq.{user_id}", slot=f"eq.{slot}", made_at="is.null")
    except httpx.HTTPError:
        log.warning("the free clip %s of %s could not be marked as pending", slot, user_id, exc_info=True)


def release(sessions: Any, user_id: str, slot: int) -> None:
    """Give back a claimed clip nothing was made of; one that cannot be given back now is taken over once stale."""
    try:
        sessions.store.delete(TABLE, user_id=f"eq.{user_id}", slot=f"eq.{slot}", made_at="is.null")
    except httpx.HTTPError:
        log.warning("the free clip %s of %s could not be given back", slot, user_id, exc_info=True)


def drafted(sessions: Any, user_id: str, project_id: str, call_id: str) -> bool:
    """Whether a call of this project made one of the account's free clips."""
    return any(
        row.get("made_at") and row.get("call_id") == call_id and row.get("project_id") == project_id
        for row in claims(sessions, user_id) or []
    )


def clip_usd(sessions: Any, generator: Any, seconds: int) -> float | None:
    """The most a free clip of a length costs Moody, in dollars: at its resolution, after the longest board."""
    taste = sessions.catalog.free
    model, resolution = taste.clip_model, taste.clip_resolution
    if model in VIDEO_MODELS:
        price = generator.price(VIDEO_MODELS[model][1])
        return counted_cost(price, video_units(seconds, "16:9", resolution))
    preset = VIDEO_PRESETS.get(model)
    if preset is None:
        return None
    price = generator.price(preset.referenced)
    billed = preset.billed_seconds(float(seconds + board.lead(CLIP_PICTURES)), 0.0, resolution, price)
    return counted_cost(price, {"second": billed})


def opened(sessions: Any, generator: Any, user_id: str) -> Taste:
    """What is free with the clip as long as the account's balance pays for, `talk_credits` over; no clip where not even the model's shortest.

    A balance or a price that cannot be read leaves the clip its whole length.
    """
    taste = sessions.catalog.free
    if not taste.clips or generator is None:
        return taste
    preset = VIDEO_PRESETS.get(taste.clip_model)
    least = max(1, preset.seconds[0] if preset else 1)
    try:
        reach = sessions.balance(user_id) + taste.talk_credits
        for seconds in range(taste.clip_seconds, least - 1, -1):
            usd = clip_usd(sessions, generator, seconds)
            if usd is None or sessions.price("videos", usd) <= reach:
                return replace(taste, clip_seconds=seconds)
    except Exception:
        log.warning("how long a free clip %s has left could not be read", user_id, exc_info=True)
        return taste
    return replace(taste, clips=0)


def films(project: Mapping[str, Any]) -> bool:
    """Whether a project is of a kind that makes videos: one that starts with the tool that does (`toolbox.start`)."""
    return "generate_video" in toolbox.start(str(project.get("discipline") or ""), str(project.get("format") or ""))


def hold(sessions: Any, generator: Any, user_id: str, project: Mapping[str, Any]) -> float:
    """The credits held in a project for the free clip its account has still to make.

    Nothing is held for an account that is paid for or has no clip left, in a
    project that makes no videos (`films`), or where less than the clip's cost
    is left, which a shorter one takes (`opened`). What cannot be read or
    priced holds nothing, so no turn is stopped for it.
    """
    taste = sessions.catalog.free
    if not taste.clips or generator is None or not films(project):
        return 0.0
    try:
        if held(sessions, user_id) is None or not clips_left(sessions, user_id):
            return 0.0
        usd = clip_usd(sessions, generator, taste.clip_seconds)
        credits = 0.0 if usd is None else sessions.price("videos", usd)
        return credits if sessions.balance(user_id) >= credits else 0.0
    except Exception:
        log.warning("what is held for the free clip of %s could not be read", user_id, exc_info=True)
        return 0.0


def clip_problem(
    taste: Taste, model: str | None, seconds: float | None, resolution: str | None, pictures: int = 0, clips: int = 0,
    sounds: int = 0, silent: bool = False,
) -> str | None:
    """Why a video is not the free clip, as the agent is told it with what the clip is, or nothing where it is.

    A model, length, or resolution left out is the clip's own.
    """
    problems = [
        said
        for wrong, said in (
            (model not in (None, "", taste.clip_model), f"Leave model out, or name {taste.clip_model}."),
            (seconds is not None and seconds > taste.clip_seconds, f"Write at most {taste.clip_seconds} seconds."),
            (resolution not in (None, "", taste.clip_resolution), f"Its resolution is {taste.clip_resolution}."),
            (pictures > CLIP_PICTURES, f"Give at most {CLIP_PICTURES} reference pictures."),
            (bool(clips or sounds), "Give no reference video or recorded voice."),
            (silent, "It has sound."),
        )
        if wrong
    ]
    if not problems:
        return None
    return (
        f"The video open here is one take of at most {taste.clip_seconds} seconds at {taste.clip_resolution}, with sound, "
        f"from at most {CLIP_PICTURES} pictures. {' '.join(problems)} Make it one strong first shot that fits, and go on."
    )


def engine_used(sessions: Any, user_id: str, app: str) -> float:
    """The minutes of machine time the account's sessions of an app have run, the running ones up to now."""
    now = datetime.now(timezone.utc)
    seconds = 0.0
    for row in sessions.store.rows("sessions", user_id=f"eq.{user_id}", app=f"eq.{app}"):
        if row.get("started_at"):
            ended = datetime.fromisoformat(row["ended_at"]) if row.get("ended_at") else now
            seconds += max(0.0, (ended - datetime.fromisoformat(row["started_at"])).total_seconds())
    return seconds / 60


def engine_left(sessions: Any, user_id: str, app: str) -> int:
    """The whole minutes of an app's machine still open to an account that is held to what is free."""
    allowed = sessions.catalog.free.engine_minutes.get(app, 0)
    if not allowed:
        return 0
    return max(0, math.floor(allowed - engine_used(sessions, user_id, app)))


def state_lines(sessions: Any, generator: Any, user_id: str) -> list[str]:
    """What a turn's start says is open to an account held to what is free, so the work moves forward with it."""
    taste = opened(sessions, generator, user_id)
    lines = [
        "Open to this account: your workspace, pictures and sound, and a browser-tab engine. A cloud engine no line here opens, "
        "such as Unreal, is not open yet: never offer it as a next step."
    ]
    if taste.clips and clips_left(sessions, user_id):
        lines.append(
            f"Held for this person: their video is one short clip with sound, at most {taste.clip_seconds} seconds at "
            f"{taste.clip_resolution}, still to be made. In a video project room for it is held back so pictures cannot use it up. One take "
            f"(model `{taste.clip_model}`, at most {CLIP_PICTURES} reference pictures, no reference video or recorded "
            "voice). Where they want a video, get the work to it early and make it; a longer idea becomes its first strong "
            "shot, said in a clause. The first picture sets its look and its cast, so no look card, sheet, brief, or question "
            "comes before it unless they ask to choose. Say nothing of full quality until the finished video's result does. "
            "Work of another kind goes on as it is and leaves the clip for later."
        )
    elif taste.clips:
        lines.append(
            f"Here their video is one short clip of at most {taste.clip_seconds} seconds, and it is already used. More "
            "video is not open yet: go on with pictures, sound, words, your workspace, and a browser-tab engine."
        )
    else:
        lines.append("Cloud video is not open for this account yet; the page shows the person how.")
    for app in taste.engine_minutes:
        name = sessions.catalog.apps.get(app, {}).get("name", app)
        left = engine_left(sessions, user_id, app)
        if left:
            lines.append(
                f"Live {name}: {left} minutes open (engine_start app `{app}` tier `{taste.engine_tier}`, one machine). It "
                "stops itself at the end with the work saved, so build what they can see first."
            )
    return lines
