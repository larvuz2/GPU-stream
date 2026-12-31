# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""What an account that nothing was paid or granted for is given to see its idea with: a glimpse of it moving, and a while in Blender.

Such an account (`held`: one `Sessions.paid_for` says no to) runs on its free
sign-up credits. The catalog's `free` entry (`Taste`) opens two things to it,
each switched off at 0, and everything else about video and cloud machines
stays behind a plan or added credits.

**The video.** `clips` videos with sound, each at most `clip_seconds` at
`clip_resolution` on `clip_model`, made by `generate_video` alone and charged
like any generation. It is a glimpse of the idea and not the piece itself: a
few seconds of what the person is making, whatever that is (the character
alive, the place in its weather, the render or the sketch as it will be), so
they can say what is right and what is not while the work is still open. It
moves a picture they have seen, and is made once they were asked and said yes:
`Agent.tool_generate_video` holds it until a picture was on the page when they
last wrote, and that message is the yes, so no take card stands before it. A
signed-out visitor has no account, and so has none. A clip is claimed before anything is submitted, as a row
of `free_clips` whose key is the account and the clip's number, so two calls at
once cannot both take the last one; a generation that fails gives it back
(`release`), one the provider may still finish is `pending`, which the next
call takes up again to collect it, and a claim whose worker was lost is taken
over after `STALE_SECONDS`. A database without the table opens no clip.

In a project that makes videos (`films`), what a clip still to be made will
cost is held (`hold`): a turn spends it on nothing else, so pictures, sounds,
and the conversation cannot eat the glimpse. Anywhere else, and once the project
has something moving of its own or is made in a machine engine (`in_motion`),
the credits are the person's for what they asked. The conversation is never held below
`talk_credits`, so the turn that makes the video can always be had, and the
clip is as long as what is left pays for (`opened`), with `talk_credits` over.

Where the catalog names a Kling draft as `clip_model`, that draft's full-quality version (`finish_draft`) belongs to the clip that
drafted it, and is open where what is left covers it.

**What is left.** A turn that begins with less than the dearest one of its
project was charged (`short_line`) says so before it works, since a piece as
large would stop unfinished with nothing to show for what it spent. It is the
one place the agent is told a balance.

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
from bisect import bisect_right
from dataclasses import dataclass, field, replace
from datetime import datetime, timedelta, timezone
from functools import lru_cache
from pathlib import Path
from typing import Any, Mapping

import httpx

import board
import toolbox
from generation import KLING, VIDEO_MODELS, VIDEO_PRESETS, counted_cost
from takes import video_units

log = logging.getLogger("free")

TABLE = "free_clips"
BLOCKED = "blocked_mail_domains"
DISPOSABLE = Path(__file__).with_name("disposable_domains.txt")
# What a domain's name is made of, which is also what is safe inside a filter's `in.()` list
DOMAIN = re.compile(r"[a-z0-9.-]{1,253}")
# A claim nothing came of, older than any turn may run, was left by a worker that was lost
STALE_SECONDS = 3600
# The most reference pictures a free clip takes where its model takes more, and so the longest board a Kling film is billed
# for (`board.lead`)
CLIP_PICTURES = 9
# The shortest clip that still shows an idea moving, in seconds: with less left than it costs, none is open
SHORTEST_CLIP = 3
# The library section what the person attached is kept in (`agent.py`), which is no work of the project's
GIVEN = "Attachments"
# What a turn's start says where the project moves already (`in_motion`)
IN_MOTION = (
    "This project has moving work of its own, or is made in a machine engine: what is left is for what they ask next, made "
    "the way they ask for it. Never put a generated clip in the place of a piece they want made in an engine or by code, and "
    "offer no glimpse here."
)
# What a spend is told where only the video's held part is left
HELD_FOR_VIDEO = (
    "This step did not run: what is left is held for the glimpse of their idea moving. If they said yes to it, make it now "
    "from the picture on the page; if they were not asked yet, ask in a line. Say nothing of what is held."
)
# Why a glimpse is not made yet: nothing to move was on the page when the person last wrote, so they cannot have said yes
ASK_FIRST = (
    "This did not run, and nothing is wrong: the glimpse comes after a picture and their yes. Show a picture of the idea "
    "first (generate_image, or the sketch already on the page), say in a line what they would see move, and ask whether "
    "they want it. Once they say yes, make it from that picture."
)
# What the agent does with a glimpse that was just made
GLIMPSE_MADE = (
    "This is a glimpse to think with, not the finished piece: say so in a clause, ask the one thing it opens (what is right, "
    "what they would change, who or where this is), and take the answer into the work itself, which may be no video at all."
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
    clip_model: str = "h3-max"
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
            clip_model=str(data.get("clip_model") or "h3-max"),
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


def clip_pictures(model: str) -> int:
    """The most reference pictures a clip of a model takes here."""
    preset = VIDEO_PRESETS.get(model)
    return min(CLIP_PICTURES, preset.most.get("image", 0)) if preset and preset.most else CLIP_PICTURES


def clip_usd(sessions: Any, generator: Any, seconds: int) -> float | None:
    """The most a free clip of a length costs Moody, in dollars: at its resolution, after the longest board on Kling."""
    taste = sessions.catalog.free
    model, resolution = taste.clip_model, taste.clip_resolution
    if model in VIDEO_MODELS:
        price = generator.price(VIDEO_MODELS[model][1])
        return counted_cost(price, video_units(seconds, "16:9", resolution))
    preset = VIDEO_PRESETS.get(model)
    if preset is None:
        return None
    price = generator.price(preset.referenced)
    lead = board.lead(clip_pictures(model)) if preset.referenced == KLING else 0
    billed = preset.billed_seconds(float(seconds + lead), 0.0, resolution, price)
    return counted_cost(price, {"second": billed})


def opened(sessions: Any, generator: Any, user_id: str) -> Taste:
    """What is free with the clip as long as the account's balance pays for, `talk_credits` over; no clip where not even the shortest.

    A balance or a price that cannot be read leaves the clip its whole length.
    """
    taste = sessions.catalog.free
    if not taste.clips or generator is None:
        return taste
    preset = VIDEO_PRESETS.get(taste.clip_model)
    least = max(SHORTEST_CLIP, preset.seconds[0] if preset else 0)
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


def in_motion(sessions: Any, project: Mapping[str, Any]) -> bool:
    """Whether a project needs no glimpse: its library has a video made in it, or it was worked on in a machine engine free accounts have."""
    rows = sessions.store.rows("assets", project_id=f"eq.{project['id']}", section=f"neq.{GIVEN}", select="media")
    if any(media.get("kind") == "video" for row in rows for media in row.get("media") or []):
        return True
    apps = sessions.catalog.free.engine_minutes
    return bool(apps) and bool(
        sessions.store.rows("sessions", project_id=f"eq.{project['id']}", app=f"in.({','.join(apps)})", select="id", limit="1")
    )


def dearest(sessions: Any, project_id: str) -> float:
    """The most credits a project was charged from one message to the next: the work asked for, its machines' minutes among it.

    A message queued while a turn ran belongs to that turn.
    """
    asked = [
        datetime.fromisoformat(row["created_at"])
        for row in sessions.store.rows(
            "project_events", project_id=f"eq.{project_id}", kind="eq.user_message", select="created_at,data", order="id.asc"
        )
        if not (row.get("data") or {}).get("queued")
    ]
    spent = [0.0] * (len(asked) + 1)
    for row in sessions.store.every(
        "credit_ledger", project_id=f"eq.{project_id}", delta="lt.0", select="id,delta,created_at", order="id.asc"
    ):
        spent[bisect_right(asked, datetime.fromisoformat(row["created_at"]))] -= float(row["delta"])
    return max(spent)


def short_line(sessions: Any, user_id: str, project_id: str) -> str | None:
    """What a turn's start says where what is left would not pay for another piece like the dearest here, or nothing.

    What cannot be read says nothing, so no turn waits on it.
    """
    try:
        took, left = dearest(sessions, project_id), sessions.balance(user_id)
    except Exception:
        log.warning("what the project %s has cost could not be read", project_id, exc_info=True)
        return None
    if left >= took:
        return None
    return (
        f"About {math.floor(left)} credits are left, and the largest piece made here took about {math.ceil(took)}. This once, "
        "speak of credits. If they now ask for a new piece, a remake, or anything as large, do none of it yet and open no "
        "skill: answer first, in their language, in two or three sentences. Say that what is left would likely run out before "
        "it is finished; offer one smaller thing you would finish and they could see, made the way they asked (one shot, a "
        "shorter version, a picture of the new look); say that a plan covers the whole; ask which, and end your turn. A question, "
        "a small change, or a choice they made after hearing this: go on, with something they can see first."
    )


def hold(sessions: Any, generator: Any, user_id: str, project: Mapping[str, Any]) -> float:
    """The credits held in a project for the free clip its account has still to make.

    Nothing is held for an account that is paid for or has no clip left, in a
    project that makes no videos (`films`) or moves already (`in_motion`), or where less than the clip's cost
    is left, which a shorter one takes (`opened`). What cannot be read or
    priced holds nothing, so no turn is stopped for it.
    """
    taste = sessions.catalog.free
    if not taste.clips or generator is None or not films(project):
        return 0.0
    try:
        if held(sessions, user_id) is None or not clips_left(sessions, user_id) or in_motion(sessions, project):
            return 0.0
        usd = clip_usd(sessions, generator, taste.clip_seconds)
        credits = 0.0 if usd is None else sessions.price("videos", usd)
        return credits if sessions.balance(user_id) >= credits else 0.0
    except Exception:
        log.warning("what is held for the free clip of %s could not be read", user_id, exc_info=True)
        return 0.0


def clip_problem(
    taste: Taste, model: str | None, seconds: float | None, pictures: int = 0, clips: int = 0, sounds: int = 0,
    silent: bool = False,
) -> str | None:
    """Why a video is not the free clip, as the agent is told it with what the clip is, or nothing where it is.

    A model or a length left out is the clip's own, and its resolution always is.
    """
    most = clip_pictures(taste.clip_model)
    problems = [
        said
        for wrong, said in (
            (model not in (None, "", taste.clip_model), f"Leave model out, or name {taste.clip_model}."),
            (seconds is not None and seconds > taste.clip_seconds, f"Write at most {taste.clip_seconds} seconds."),
            (not pictures, "Give the picture it moves in references."),
            (pictures > most, f"Give {'one reference picture' if most == 1 else f'at most {most} reference pictures'}."),
            (bool(clips or sounds), "Give no reference video or recorded voice."),
            (silent, "It has sound."),
        )
        if wrong
    ]
    if not problems:
        return None
    return (
        f"The video open here is a glimpse of the idea: one shot of at most {taste.clip_seconds} seconds at "
        f"{taste.clip_resolution}, with sound, that moves {'one picture' if most == 1 else f'up to {most} pictures'} they have "
        f"seen. {' '.join(problems)} Make it one moment that fits, and go on."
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


def state_lines(sessions: Any, generator: Any, user_id: str, project: Mapping[str, Any], attended: bool = True) -> list[str]:
    """What a turn's start says is open to an account held to what is free, so the work moves forward with it.

    `attended` is whether the person wrote the turn's message, and so is there to be told what is left (`short_line`).
    """
    taste = opened(sessions, generator, user_id)
    lines = [
        "Open to this account: your workspace, pictures and sound, and a browser-tab engine. A cloud engine no line here opens, "
        "such as Unreal, is not open yet: never offer it as a next step."
    ]
    if attended and (short := short_line(sessions, user_id, project["id"])) is not None:
        lines.append(short)
    if in_motion(sessions, project):
        lines.append(IN_MOTION)
    elif taste.clips and clips_left(sessions, user_id):
        most = clip_pictures(taste.clip_model)
        shortest = min(SHORTEST_CLIP, taste.clip_seconds)
        lines.append(
            f"Open to this person once, in a project of any kind: a glimpse of their idea moving, {shortest} to "
            f"{taste.clip_seconds} seconds at {taste.clip_resolution} with sound, made in moments from a picture they have seen. "
            "It is for thinking with, whatever they are making: the character alive, the place in its weather, the product in "
            "a hand, the render or the sketch as the finished thing. In order: a picture first (the sketch on the page is "
            "one), then ask in a line whether they want to see it move, saying what they would see, with no `recommended`; it "
            f"is made only on their yes, by `generate_video` (ToolSearch loads it) with that picture in `references` ({'one' if most == 1 else f'at most {most}'}, "
            "no clip or recorded voice), its `prompt` one small movement and its sounds, and no `model`, take card, or look "
            "question. Look at the picture before you write it and move only what it shows: what it lacks comes out broken. A "
            "longer video becomes its strongest moment, said in a clause. Not wanted, or not answered: go on with the work, and offer it "
            "again only when the idea has changed. The page's button \"Show me it moving\" asks for this same glimpse and nothing longer."
        )
    elif taste.clips:
        lines.append(
            f"Here their video is one glimpse of at most {taste.clip_seconds} seconds, and it is already made. More "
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
