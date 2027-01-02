# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Video generation, drafts, takes, and a scene's look."""

from __future__ import annotations

import json
import re
import uuid
from dataclasses import replace
from typing import TYPE_CHECKING

import free
from generation import (
    ENLARGE_PACE, KLING_FINISH, KLING_FINISH_PACE, VIDEO_LONGEST, VIDEO_SHORTEST, asked_units, boarded, call_cost, counted_cost, VIDEO_FRAME, VIDEO_MODELS, VIDEO_PRESETS, VIDEO_REFERENCES,
    VIDEO_RESOLUTIONS, TooLarge, video_arguments, video_preset,
)
import approval
import board
import genui
import looks
import media_edit
import media_models
import soundtrack
import styles
import takes as takes_module
from looking import NoPicture
from service import LIBRARY_BUCKET, SIGNED_URL_SECONDS, PlanNeeded, Refused, normal_tag
import video_look
from agent_base import LOOK_SOURCE_BYTES, OUTPUT_LIMIT, REDOING_LOCK, SILENCE_HELD, VIDEO_SECONDS, Result, fal_refusals, file_of, log, past_its_hour, priced_first
from agent_prompt import CLIP_STANDARD, TAKE_STANDARD
from gates import LOOK_HELD, look_row, reference_media

if TYPE_CHECKING:
    from typing import Any, Callable, Mapping, Sequence
    from generation import Generator
    from service import Sessions
    from agent_base import Turn

# Why an approved take is not made once its scene's light or colors are others than the ones its card showed
LOOK_CHANGED = (
    "The look of {scene} is no longer the one the person approved the take {take} in: show it again with show_take, "
    "which puts it in the new one by itself."
)
# What the agent is told where a card shows a take at a lower resolution than it gave (`Agent.unasked_resolution`)
RESOLUTION_LOWERED = (
    f"Shown at {takes_module.USUAL_RESOLUTION}, not at the resolution you gave, named here for each take: there it takes far longer "
    "to make, and nothing the person wrote asks for a sharper one. They can raise it on the card."
)
# What the agent does with a video that was just made: the person waited for it, and sees it as this is read. Repairs nobody
# asked for cost them longer than the flaws do, and are theirs to choose
TAKE_MADE = (
    "Hand it over now: the person sees it already, so say it is ready. Where something in it is worth fixing, name at most one flaw, "
    "in one line with an offer to fix it, and then repair, trim, or make again only what they ask for. What is left of the work they "
    "approved goes on: the other takes, the edit that joins them, and the sound it lacks."
)
# What follows `TAKE_MADE` for a Kling draft, `named` being what `finish_draft` is given: said in the same message, and
# held back by no flaw, since the provider holds a draft for an hour
DRAFT_MADE = (
    "It is a 480p draft: in that same short message, say once that it can be made in full quality for the next hour. Once "
    'they like it, call finish_draft(draft="{named}") at once, waiting on no flaw: within the hour that makes this very film '
    "in 1080p, and after it the draft can only be enlarged."
)
# What follows `TAKE_MADE` for a draft whose full quality the account's credits do not reach
FREE_DRAFT = "It is a 480p draft, and full quality is not open to this account, whatever is said above: do not offer it."
# The media a video generation takes of a reference's entry, the first kind it has
VIDEO_REFERENCE_KINDS = ("image", "video", "audio")
# The references whose frame a video on standard, fast, or draft follows where the call names none: a person's wide
# picture or clip, animated, keeps its frame rather than being cropped to `VIDEO_FRAME`
FRAMED_KINDS = ("image", "video")
# The drafts being made in full quality in this process, by project and the call that drafted each (`Agent.tool_finish_draft`)
FINISHING: set[tuple[str, str]] = set()


def take_card(
    sessions: Sessions,
    generator: Generator,
    project: dict[str, Any],
    title: str,
    proposed: list[takes_module.Take],
    save_to: dict[str, Any],
    offers: Sequence[Mapping[str, Any]] = (),
    look: Mapping[str, str] | None = None,
) -> tuple[dict[str, Any], list[takes_module.Take], list[str]]:
    """The `ui` event of a take card, as `Agent.tool_show_take` and a visit to someone away (`away.py`) write it.

    Film takes are held to the cinematic route's rules, every take to what its
    model takes (`takes.model_refusal`), each take's references are put in the
    library's order of standing, each take is priced and timed
    (`Sessions.take_said`), and every reference's picture is in the card's
    `media`, a scene's look by the frame that is sent for it
    (`looks.sent_as`). Returns the event's data, the takes as ordered, and the
    tags of rejected references. `offers` are what the takes' models take where
    they are no presets (`settled_takes`), listed on the card with the presets
    each take may be switched to. `look` is the card's one row of how the video
    looks (`look_row`); where none is given, the project's art style is.

    Raises:
        Refused: 409 for a film take or card the route refuses and for a take its model does not take; as
            `Sessions.assets_by_tags` and `file_of` do for a reference.
    """
    catalog = genui.catalog()
    tags = list(dict.fromkeys(tag for take in proposed for tag in take.tags()))
    rows = {row["tag"]: row for row in sessions.assets_by_tags(project, tags)}
    statuses = {tag: approval.settled_metadata(row.get("metadata") or {}).get(approval.STATUS) for tag, row in rows.items()}
    proposed = [takes_module.approved_first(take, statuses) for take in proposed]
    refused = takes_module.card_refusal(proposed, offers)
    looked = any(tag.startswith(looks.TAG) for tag in tags)
    library = sessions.project_assets(project) if looked or any(take.film for take in proposed) else []
    for take in proposed:
        refused = refused or takes_module.cinematic_refusal(take, library)
    if refused:
        raise Refused(409, refused)
    rejected = [tag for tag in tags if approval.normal_status(statuses.get(tag)) == approval.STATUSES[2]]
    entries = {**rows, **(looks.sent_as(library) if looked else {})}
    files = [file_of(entries[tag], catalog, genui.MediaRequest(name=tag, tag=tag)) for tag in tags]
    names = {tag: str(row.get("name") or tag) for tag, row in rows.items()}
    shown = []
    for take in proposed:
        sheets = takes_module.film_stand_ins(take.film, take.model, take.tags(), library)
        sent = [sheets.get(tag) or rows[tag] for tag in take.tags()]
        pictures, clips, sounds = takes_module.reference_counts(sent)
        unfit = takes_module.model_refusal(take, sent, offers)
        if unfit:
            raise Refused(409, f"Take {take.take_id} cannot be shown as it is. {unfit}")
        shown.append({
            **take.as_data(),
            "references": [
                {
                    **reference_data,
                    "name": names[reference_data["tag"]],
                    "section": rows[reference_data["tag"]].get("section"),
                    "status": approval.normal_status(statuses.get(reference_data["tag"])),
                    **({"sends": sheets[reference_data["tag"]]["tag"]} if reference_data["tag"] in sheets else {}),
                }
                for reference_data in take.as_data()["references"]
            ],
            "models": takes_module.models_offered(take.model, pictures, clips, sounds, offers),
            **sessions.take_said(generator, take, rows, sent),
            **({"save_to": save_to[take.take_id]} if take.take_id in save_to else {}),
            **({"scene": take.scene, "look_key": take.look_key} if take.scene else {}),
            **({"film": True} if take.film else {}),
        })
    data = {
        "ui_id": uuid.uuid4().hex[:12],
        "title": title.strip()[:takes_module.TITLE_CHARACTERS] or "The video",
        "kind": takes_module.CARD_KIND,
        "takes": shown,
        "standing": [{"key": key, "label": label, "default": default} for key, label, default in takes_module.STANDING],
        "roles": list(takes_module.ROLES),
        "aspects": list(takes_module.VIDEO_ASPECT_RATIOS),
        "submit": "Generate",
        "waits": True,
        "media": files,
    }
    saved = look_row(str(project.get("video_style") or ""), "saved")
    if look is None and saved["id"]:
        look = saved
    if look is not None:
        data["look"] = {**look, "scene": "person" if any(r.role == "character" for take in proposed for r in take.references) else "place"}
    return data, proposed, rejected


def settled_takes(
    sessions: Sessions, generator: Generator, project: dict[str, Any], own: str, raw: Any,
    liked: Mapping[str, tuple[str, bool]] | None = None, models: Mapping[str, str] | None = None,
    kept: dict[str, dict[str, Any]] | None = None,
) -> tuple[Any, list[dict[str, Any]], list[str]]:
    """Takes as written, each with its model settled, what those models take, and the lines the agent must tell.

    A take that names no model, or names the film route (`cinematic`), is given
    the model that makes it (`media_models.settle`): that of the take it is like
    (`liked`, by its id, with whether its resolution came from that take too;
    `models`, of the takes not on this card), else the person's (`own`), else
    what takes what it gives. A resolution that came from another take holds
    only on that take's model. A take is a film's where it says so (`film`) or
    names the route. Its frame left out is `VIDEO_FRAME` or the first its model
    makes, and a resolution its model lacks is the model's own. A take that
    names a model keeps it. What is not a list of takes is returned as given,
    for `takes.read_takes` to refuse.

    A length its model does not make is not changed here, since only who wrote
    the beats can retime them. Nor does a film of up to 45 seconds leave Kling
    for its length alone: it is retimed to Kling's 43 (`KLING_SECONDS`). Each
    settled take is put in `kept`, by its id, before that refusal.

    Raises:
        Refused: 400 for a take no model can make, 409 for one whose length its model does not make, 503 where the
            catalog of models cannot be read.
    """
    if not isinstance(raw, list):
        return raw, [], []
    liked, models = liked or {}, dict(models or {})
    library: list[dict[str, Any]] | None = None
    settled_items: list[Any] = []
    offers: list[dict[str, Any]] = []
    lines: list[str] = []
    mistimed: list[str] = []
    for item in raw:
        if not isinstance(item, dict):
            settled_items.append(item)
            continue
        take_id = str(item.get("take_id"))
        model = item.get("model")
        film = item.get("film") is True or model == takes_module.CINEMATIC
        if model not in (None, "", takes_module.CINEMATIC):
            settled_items.append({**item, "film": film})
            if isinstance(model, str):
                models[take_id] = model
                if media_models.preset_offer(model) is None:
                    described = media_models.described(generator, "video", model)
                    if described is not None:
                        offers.append(described.as_data())
        else:
            if library is None:
                library = sessions.project_assets(project)
            tags = [normal_tag(reference.get("tag")) for reference in item.get("references") or [] if isinstance(reference, dict)]
            pictures, clips, sounds = takes_module.reference_counts(sent_rows(library, tags, film))
            seconds, shape, resolution = item.get("duration_seconds"), item.get("aspect_ratio"), item.get("resolution")
            need = media_models.Need(
                "video", film=film,
                seconds=int(seconds) if isinstance(seconds, (int, float)) and not isinstance(seconds, bool) else None,
                shape=shape if isinstance(shape, str) and shape else None,
                pictures=pictures, clips=clips, sounds=sounds, silent=item.get("audio") is False,
            )
            like, carried = liked.get(take_id, (take_id, False))
            before = models.get(like)
            preferred = before or own
            with fal_refusals():
                # The model first, without the length, so that a few seconds too many do not take a film off Kling
                found = media_models.settle(generator, preferred, replace(need, seconds=None))
                longer = takes_module.seconds_for("happy-wan")[1]
                over_kling = (
                    film and found.offer.id in KLING_PRESETS and need.seconds is not None
                    and found.offer.seconds[1] < need.seconds <= longer
                )
                if over_kling:
                    need = replace(need, seconds=None)
                # A resolution never changes the model, and one carried over from another model is left behind
                if isinstance(resolution, str) and resolution and (not carried or found.offer.id == before):
                    need = replace(need, resolution=resolution)
                settled = media_models.settle(generator, preferred, need)
            offer = settled.offer
            frame = VIDEO_FRAME if not offer.shapes or VIDEO_FRAME in offer.shapes else offer.shapes[0]
            settled_items.append({
                **item, "model": offer.id, "resolution": settled.resolution or "", "aspect_ratio": shape or frame, "film": film,
            })
            models[take_id] = offer.id
            offers.append(offer.as_data())
            if over_kling:
                longest = offer.seconds[1]
                mistimed.append(
                    f"{offer.label} makes at most {longest} seconds. {TAKE_RETIMED.format(take=take_id, seconds=longest)} Tell "
                    f"the person in one line that it is {longest} seconds. Only where they need every one of the {seconds} "
                    "seconds, name model happy-wan and film true instead, and give only that."
                )
            elif need.seconds is not None and settled.seconds not in (None, need.seconds):
                mistimed.append(f"{settled.line} {TAKE_RETIMED.format(take=take_id, seconds=settled.seconds)}")
            elif settled.line:
                lines.append(settled.line)
        if kept is not None and isinstance(item.get("take_id"), str):
            kept[take_id] = settled_items[-1]
    if mistimed:
        raise Refused(409, " ".join(mistimed))
    return settled_items, offers, list(dict.fromkeys(lines))


def saved_in(take: Mapping[str, Any] | None) -> dict[str, Any]:
    """The `save_to` of a take as data, as a field to carry into its revision, or nothing where it names none."""
    target = (take or {}).get("save_to")
    return {"save_to": target} if target else {}


def sent_rows(library: list[dict[str, Any]], tags: list[str], film: bool, model: str = "") -> list[dict[str, Any]]:
    """The entries a call with these reference tags sends, each once: in a film a character's sheet in its place.

    A tag the library has no entry for is left out; reading the references refuses it.
    """
    rows = {row["tag"]: row for row in library}
    sheets = takes_module.film_stand_ins(film, model, tags, library)
    return list({row["id"]: row for tag in tags if (row := sheets.get(tag) or rows.get(tag)) is not None}.values())


# A card's id as the store is asked for it: one that is not so written names no card
ID_OF_CARD = re.compile(r"[A-Za-z0-9_-]{1,64}")


def first_reference(row: dict[str, Any]) -> str:
    """The path of the file an entry is sent as where a call names it (`Agent.references`), empty where it has none."""
    item = reference_media(row, ("image", "video", "audio"))
    return str(item["path"]) if item else ""


# What the agent is told of takes it wrote thin (`takes.thin`), with what each lacks, and the summary the refusal leaves
TAKE_THIN = (
    "This was not shown: it is written too thin to film well. {}\nWrite all of it, in one rewrite, and show the takes again "
    "with the same take_ids, giving only what changes: the rest is kept from these. {}"
)
# How full a film's paragraphs are, after the standard of its takes in a refusal
FILM_HOW = " How full each paragraph is, is in the `cinematic` skill's `references/shot-writing.md`."
DETAIL_HELD = "Every shot is written in full"
# The presets a film of a few seconds too many stays on, to be retimed (`settled_takes`)
KLING_PRESETS = ("kling-draft", "kling")
# What a refusal of a take as written ends with: how to mend it in a small call, since what was given is kept for this turn
TAKE_MENDED = "Show it again with the same take_id, giving only what changes: the rest is kept."
# The same for a take whose length its model does not make, with the length it does
TAKE_RETIMED = (
    "Time the beats of take {take} to {seconds} seconds and show it again with the same take_id, duration_seconds {seconds}, and "
    "only the beats that change: the rest is kept, and the beats that begin at or after {seconds} seconds are dropped."
)


class VideoTools:
    """Video, its drafts, the takes it is approved as, and the looks a scene is offered."""

    # A scene's look (`looks.py`)

    def scene_looks(self, turn: Turn) -> tuple[dict[str, looks.Look], list[dict[str, Any]]]:
        """The project's fixed looks by scene, once every pick the person locked on a card is among them, and the library.

        A pick on a look picker is its scene's look (`genui.look_answer`), fixed
        here the first time anything asks for the looks, so it is never lost to
        an agent that went straight to a picture, nor to a store that failed:
        the turn counts the answers as read once every look they give is kept.
        A pick newer than what its scene's look has taken in replaces the parts
        it gives and keeps the others (`looks.picked`). Only answers newer than
        the newest one any look holds, or the turn has read, are asked for,
        without those of the take cards, which are long and hold no look; and
        only the cards of those that may be a look's (`genui.may_hold_look`)
        and that no look has taken in before (`pick_taken`), so a look the
        person deleted or rejected stays gone until they pick again.
        The library is read once, and comes back as it then stands.
        """
        with turn.look_lock:
            rows = self.sessions.project_assets(turn.project)
            held = looks.fixed(rows)
            since = max([turn.look_seen, *(look.picked for look in held.values())])
            answers = [
                (event["id"], event["data"]["ui"]) for event in self.store.every(
                    "project_events", project_id=f"eq.{turn.project_id}", kind="eq.user_message", id=f"gt.{since}",
                    order="id.asc", **{"data->>ui": "not.is.null", "data->ui->value->>action": "is.null"},
                )
            ]
            if not answers:
                return held, rows
            locks = [(event_id, locked) for event_id, locked in answers if genui.may_hold_look(locked.get("value"))]
            taken = self.pick_taken(turn, locks[0][0]) if locks else 0
            locks = [(event_id, locked) for event_id, locked in locks if event_id > taken]
            named = ",".join(sorted({f'"{locked.get("ui_id")}"' for _, locked in locks if ID_OF_CARD.fullmatch(str(locked.get("ui_id")))}))
            cards = {
                event["data"].get("ui_id"): event["data"] for event in self.store.every(
                    "project_events", project_id=f"eq.{turn.project_id}", kind="eq.ui", **{"data->>ui_id": f"in.({named})", "data->>kind": f"eq.{genui.KINDS[0]}"},
                )
            } if named else {}
            new: dict[str, looks.Look] = {}
            for event_id, locked in locks:
                card = cards.get(locked.get("ui_id"))
                answer = genui.look_answer(card, locked.get("value")) if card else None
                if answer is None:
                    continue
                scene = answer.get("for", looks.FILM)
                before = new.get(scene) or held.get(scene) or looks.Look(scene)
                if event_id > before.picked:
                    new[scene] = looks.picked(before, answer, event_id)
            # Oldest first, so a failure part way leaves the newer picks to be read again
            for look in sorted(new.values(), key=lambda look: look.picked):
                held[look.scene], rows = look, self.keep_look(turn, look, rows)
            turn.look_seen = answers[-1][0]
            return held, rows

    def pick_taken(self, turn: Turn, since: int) -> int:
        """The newest card pick a look of the project has taken in, of those from the event `since` on, or 0.

        A look says so itself (`looks.Look.picked`), but an entry the person
        deleted or rejected no longer speaks, so it is read of the project's
        log, where each look was recorded as it was kept (`keep_look`).
        """
        kept = self.store.every(
            "project_events", project_id=f"eq.{turn.project_id}", kind="eq.library", id=f"gt.{since}", order="id.asc",
            **{f"data->asset->metadata->{looks.RECORD}->>picked": "not.is.null"},
        )
        picks = (event["data"]["asset"]["metadata"][looks.RECORD]["picked"] for event in kept)
        return max((pick for pick in picks if isinstance(pick, int)), default=0)

    def keep_look(
        self, turn: Turn, look: looks.Look, rows: list[dict[str, Any]], like: tuple[str, dict[str, Any]] | None = None
    ) -> list[dict[str, Any]]:
        """Keep a scene's look as its library entry, with its pictures, the one that stands for it newest.

        `like` is the tag and the image of the entry the look is made like,
        copied into the look's own entry. A frame's picture is stored once and
        put first again where the entry holds it already. The record is written
        last, so an entry never says a look whose pictures it does not have.
        Returns the library `rows` with the entry as it now is.
        """
        name = f"{'Film' if look.scene == looks.FILM else look.scene.replace('-', ' ').capitalize()} look"
        row, _ = self.sessions.upsert_asset(turn.project, looks.SECTION, name, look.tag, None, None)
        wanted = [(looks.FRAME_MARK, one) for one in (look.color, look.light) if one]
        if look.like:
            wanted = [(looks.LIKE_MARK, look.like)]
        for mark, value in wanted:
            held = next((item for item in row["media"] if item.get(mark) == value), None)
            if held is not None:
                row = self.first_media(turn, row, held)
            elif mark == looks.FRAME_MARK:
                row = self.sessions.store_media(
                    turn.project, row, looks.picture(value), "image/webp", f"{value}.webp", {mark: value}
                )
            elif like is not None:
                row = self.sessions.copy_media(turn.project, row, {**like[1], mark: value})
        metadata = approval.with_status({**row["metadata"], looks.RECORD: look.record()}, "approved")
        row = self.sessions.change_asset(turn.project, row, {"description": look.described(), "metadata": metadata})
        turn.event("library", {"asset": self.sessions.kept_asset(row)})
        return [*(other for other in rows if other["id"] != row["id"]), row]

    def first_media(self, turn: Turn, row: dict[str, Any], item: dict[str, Any]) -> dict[str, Any]:
        """The entry with one of its files put first, under the lock its files are written under."""
        with self.sessions.library_lock(f"entry:{row['id']}"):
            current = self.store.rows("assets", id=f"eq.{row['id']}")[0]["media"]
            media = sorted(current, key=lambda other: other["path"] != item["path"])
            return self.store.update("assets", {"media": media}, id=f"eq.{row['id']}")[0]

    def call_look(
        self, turn: Turn, scene: str | None, references: Sequence[str]
    ) -> tuple[looks.Look | None, tuple[looks.Picture, ...], list[dict[str, Any]] | None]:
        """The look a call is made in, the pictures it sends for it, and the library read for them.

        Nothing of the three for a call outside every look, which reads
        nothing. The files the call makes are marked with the scene and the look
        (`looks.Look.key`), so one the person approves can stand for the scene
        afterwards. Naming a look's entry sends the first frame of that look
        (`looks.sent_as`), and a picture the call sends by naming its entry is
        not sent twice.

        Raises:
            Refused: 409 for a call naming no scene while a scene has a look of its own, or a scene none covers.
        """
        if str(scene or "").strip().lower() == looks.OUTSIDE:
            return None, (), None
        held, rows = self.scene_looks(turn)
        try:
            look = looks.resolved(held, scene)
        except looks.NotFixed as why:
            raise Refused(409, str(why)) from None
        if look is None:
            return None, (), rows
        turn.actor.look_scene, turn.actor.look_key = look.scene, look.key()
        turn.actor.look_library = {row["tag"]: row for row in rows}
        turn.actor.look_entries = looks.sent_as(rows)
        entries = {**turn.actor.look_library, **turn.actor.look_entries}
        named = {first_reference(entries[tag]) for tag in map(normal_tag, references) if tag in entries}
        return look, tuple(picture for picture in looks.pictures(look, rows) if picture.path not in named), rows

    def with_look_pictures(
        self, turn: Turn, pictures: Sequence[looks.Picture], references: Sequence[str],
        call: Callable[[], tuple[str, dict[str, Any], list[str], list[tuple[dict[str, Any], dict[str, Any], str]]]],
    ) -> tuple[str, dict[str, Any], list[str], list[tuple[dict[str, Any], dict[str, Any], str]]]:
        """An endpoint call (`endpoint_call`) with as many of a look's pictures as the endpoint takes, which may be none.

        The look never pushes out what the call names itself, such as a
        character's sheet: its pictures are dropped, last first, until the
        endpoint accepts the rest. An endpoint that takes no references is not
        swapped for one that does on the look's account, and one whose field
        takes a single picture is sent none for the look, since that picture is
        what the video starts from or what is edited: both get the sentences
        alone.

        Raises:
            Refused: as `endpoint_call` does for the call without the look.
        """
        for room in range(len(pictures), -1, -1):
            turn.actor.look_pictures = tuple(pictures[:room])
            try:
                made = call()
            except Refused:
                if not room:
                    raise
                continue
            _, arguments, told, chosen = made
            alone = any("look_line" in row and url in arguments.values() for row, _, url in chosen)
            # `told` holds the line for a sibling endpoint run in place of the one asked
            if not room or not (alone or (told and not references)):
                break
        return made

    def look_checked(self, turn: Turn, look: looks.Look | None, result: Result) -> Result:
        """A generation's result with the line that says how what it made measures against its look (`looks.drift`).

        It advises and never refuses: a file that cannot be read gets no line.
        The files are let go here, so a long turn does not hold what it made.
        """
        made = [(kind, data) for _, kind, data in getattr(turn.actor, "made_files", ()) if kind in ("image", "video")]
        turn.actor.made_files = ()
        if look is None:
            return result
        lines = []
        for place, (kind, data) in enumerate(made[: looks.CHECKED], 1):
            try:
                line = looks.drift(looks.reading_of(data, kind), look)
            except (NoPicture, ValueError, OSError):
                log.warning("A picture could not be measured against its look", exc_info=True)
                continue
            if line:
                lines.append(line if len(made) == 1 else f"{kind.capitalize()} {place}. {line}")
        return self.noted(result, "\n".join(lines) or None)

    def takes_in_look(self, turn: Turn, proposed: list[takes_module.Take]) -> list[takes_module.Take]:
        """A card's takes, each made in the look of the scene it names (`takes.in_look`), which reads nothing for takes outside every look.

        Raises:
            Refused: 409 as `call_look` does.
        """
        outside = all(take.scene.lower() == looks.OUTSIDE for take in proposed)
        held, rows = ({}, []) if outside else self.scene_looks(turn)
        made = []
        for take in proposed:
            try:
                made.append(takes_module.in_look(take, held, rows))
            except looks.NotFixed as why:
                raise Refused(409, f"Take {take.take_id}: {why}") from None
        return made

    def tool_scene_look(
        self,
        turn: Turn,
        action: str,
        scene: str | None = None,
        words: str | None = None,
        color: str | None = None,
        aspect: str | None = None,
        style: str | None = None,
        light: str | None = None,
        like: str | None = None,
        palette: list[str] | None = None,
    ) -> Result:
        """Find a look in the library, fix one for a scene or the whole film, or read what is fixed (`looks.py`).

        Raises:
            Refused: 400 for a search or a fix that names nothing there is, 404 for a `like` no entry has,
                409 for a `like` with no picture to read.
        """
        if action == "find":
            try:
                found = looks.search(words or "", color, aspect, limit=styles.MOST)
            except ValueError as error:
                raise Refused(400, str(error)) from None
            listed = [
                {"id": one.id, "name": one.name, "line": one.line, "aspect": one.aspect, "tags": dict(one.tags),
                 "palette": [swatch.hex for swatch in one.reading.palette]}
                for one in found
            ]
            names = ", ".join(one.name for one in found) or "none"
            return Result(json.dumps({"frames": listed})[:OUTPUT_LIMIT], f"Looks: {names}")
        if action == "read":
            held, _ = self.scene_looks(turn)
            said = [{**one.said(), "sentences": one.over(held.get(looks.FILM)).sentences()} for one in held.values()]
            return Result(json.dumps({"looks": said}), f"{len(said)} fixed looks" if len(said) != 1 else "The fixed look")
        try:
            name = looks.scene_name(scene)
        except looks.NotFixed as why:
            raise Refused(400, str(why)) from None
        # A part left out is kept, and an empty one is cleared (`looks.changed`)
        given: dict[str, Any] = {}
        for part, value, aspect_of in (("light", light, looks.LIGHT), ("color", color, looks.COLOR)):
            if value:
                frame = looks.frame(value) or looks.frame(f"{value}-place")
                if frame is None or frame.aspect != aspect_of:
                    raise Refused(400, f"{value!r} is no {part} of the library: find one with action find.")
                given[part] = frame.id
            elif value is not None:
                given[part] = ""
        if style and styles.by_id(style) is None:
            raise Refused(400, f"{style!r} is no style of the library: find one with video_styles.")
        if style is not None:
            given["style"] = style
        if words is not None:
            given["words"] = looks.bounded(words)
        if palette is not None:
            kept = looks.colors(palette)
            if len(kept) < min(len(palette), looks.MOST_COLORS):
                raise Refused(400, "Write each color of the palette as #rrggbb, like #1a6b7a.")
            given["palette"] = kept
        source = None
        if like:
            (row,) = self.sessions.assets_by_tags(turn.project, [like])
            item = reference_media(row, ("image",))
            if item is None:
                raise Refused(409, f"{row['tag']} has no picture to make a look like.")
            try:
                data = self.store.download(LIBRARY_BUCKET, item["path"], LOOK_SOURCE_BYTES)
                reading = looks.reading_of(data, "image")
            except (NoPicture, TooLarge) as why:
                raise Refused(409, f"The picture of {row['tag']} could not be read: {why}.") from None
            given.update(like=row["tag"], like_reading=reading)
            source = (row["tag"], item)
        elif like is not None:
            given["like"] = ""
        if not given:
            raise Refused(400, "fix takes at least one of style, light, color, like, words, and palette.")
        with turn.look_lock:
            held, rows = self.scene_looks(turn)
            before = held.get(name)
            # Taken in up to the newest answer read, so no pick made before this replaces what is fixed here
            seen = max([turn.look_seen, *(look.picked for look in held.values())])
            fixed = replace(looks.changed(before or looks.Look(name), given), picked=seen)
            self.keep_look(turn, fixed, rows, source)
        merged = fixed.over(held.get(looks.FILM))
        answer = {"fixed": merged.said(), "sentences": merged.sentences()}
        if chosen := styles.by_id(merged.style):
            answer["style_line"] = chosen.get("look", "")
        if before:
            answer["was"] = before.said()
        return Result(json.dumps(answer), f"Fixed the look of {'the film' if name == looks.FILM else name.replace('-', ' ')}")

    def tool_generate_video(
        self,
        turn: Turn,
        prompt: str | None = None,
        references: list[str] | None = None,
        duration_seconds: int | None = None,
        aspect_ratio: str | None = None,
        resolution: str | None = None,
        model: str | None = None,
        input: dict[str, Any] | None = None,
        save_to: dict[str, Any] | None = None,
        look: bool = False,
        audio: bool | None = None,
        take: str | None = None,
        scene: str | None = None,
        silent_because: str | None = None,
    ) -> Result:
        """Generate a video on a preset (`video_arguments`), on one that is an endpoint of fal's catalog, or on any fal endpoint that makes video (`endpoint_call`).

        Unless the person turned asking off (`asks_before_video`), a video is
        made only from a take they approved (`take`, `approved_take`), or as a
        free account's glimpse once a picture was on the page when they last
        wrote (`picture_answered`, `free.py`). A take is theirs: its
        prompt is assembled from what they approved (`takes.assemble`) and its
        references, length, frame, resolution, sound, and model are theirs, so
        none of those may be given beside it, and its `tool_end` records the
        take and the approval it used, which no second call spends again. A
        film take is held again, as it is made, to the
        cinematic route's rules against the library as it stands
        (`takes.cinematic_refusal`), so a sheet deleted after the card was
        shown is not made up for by the face.

        One made without a take has sound unless `silent_because` says why it
        has none of its own (`silence_refused`), whether `audio` turns it off
        or an endpoint's own field in `input`. An approved take is made as it
        was approved.

        A call that names no model, or names the film route (`cinematic`), is
        made with the person's video model or what takes what it gives
        (`media_models.settle`), at the length that model makes for the one
        asked, and the answer says why where either is another. In a film every
        reference that has a character sheet is sent as the sheet
        (`takes.stand_ins`), with or without a take.

        A model settled that way is given `VIDEO_FRAME`, or the first frame it
        makes, where the call gives none, except that a clip given a picture or
        a clip follows its frame (`auto`) where the model can, so a wide picture
        animated stays wide; a film's references are a cast to act, not a frame
        to keep, and neither are a look's pictures. A preset named in the call
        keeps its own defaults, standard, fast, and draft following a picture or
        a clip (`FRAMED_KINDS`) the same way, and an endpoint named runs at its
        own, so one that follows its first frame's shape keeps it. A video is
        waited for `VIDEO_SECONDS`, and one on a catalog preset's endpoints,
        named as the preset or by an endpoint's id (`video_preset`), longer
        where its length and resolution need it
        (`CatalogPreset.wait_seconds`), up to `VIDEO_WAIT_CEILING`. It is
        charged as billed: where the provider does not say what it billed, the
        seconds it made, those of a Kling film's board (`generation.boarded`),
        and Happy Wan's reference videos, at its resolution
        (`CatalogPreset.billed_seconds`). A Kling draft at 480p leaves in its
        record what `finish_draft` makes it in 1080p from.

        A video made without a take carries its `scene`'s look as an image does
        (`tool_generate_image`); a film is sent its sentences and
        no picture, since it is sent no picture but its cast, places, props,
        and the frame it continues from. An approved take holds its look
        already (`takes.in_look`), so it is made only while its scene's look is
        still the one its card showed; the look's second frame, which a card
        lists with the first under one tag, follows, and so does the check of
        what comes back.

        What the agent does with it is the last line of the result
        (`TAKE_MADE`), after any the look's check adds: it is handed over as it
        is, and what is repaired is the person's to choose.

        Raises:
            Refused: 400 for what a preset does not make (a length, a resolution), more references than it
                takes, or an `input` given with one built here; 409 for a take the turn has no time left to make
                (`take_wait`), a video asked for without an approved take where the person asks first, one with no
                sound for no reason that holds, a take approved in a look its scene no longer has, a cinematic take
                the library no longer makes as the route asks, and as `approved_take` does; and as `endpoint_call`
                and `save_target` do.
        """
        generator = self.require_generator()
        approval: dict[str, Any] | None = None
        film, line = model == takes_module.CINEMATIC, None
        if take is not None:
            given = {"prompt": prompt, "references": references, "duration_seconds": duration_seconds,
                     "aspect_ratio": aspect_ratio, "resolution": resolution, "audio": audio, "input": input,
                     soundtrack.REASON: silent_because}
            extra = [name for name, value in given.items() if value is not None]
            if extra or model is not None:
                raise Refused(400, f"A take carries its own {', '.join(extra or ['model'])}: give take, and only save_to and look beside it.")
            approval = self.approved_take(turn, take)
            approved: takes_module.Take = approval["take"]
            prompt, references, duration_seconds = approval["prompt"], approved.tags(), approved.duration_seconds
            aspect_ratio, resolution, audio = approved.aspect_ratio, approved.resolution or None, approved.audio
            model, film = approved.model, approved.film
            save_to = save_to or approval["save_to"]
            in_look, sent, rows = self.call_look(turn, approved.scene or looks.OUTSIDE, approved.tags())
            refused = takes_module.cinematic_refusal(approved, rows or self.sessions.project_assets(turn.project))
            if refused:
                raise Refused(409, refused)
            if approved.scene and (in_look is None or in_look.key() != approved.look_key):
                turn.netted("look_hold")
                raise Refused(409, LOOK_CHANGED.format(take=take, scene=approved.scene))
            # What the card lists with another under one tag: the second frame of a look the take sends
            listed = not approved.film and any(tag.startswith(looks.TAG) for tag in approved.tags())
            sent = tuple(one for one in sent if one.line != looks.APPROVED) if listed else ()
        elif self.asks_before_video(turn):
            if not self.clip_waits(turn):
                raise Refused(409, self.take_first(turn))
            if not self.picture_answered(turn):
                raise Refused(409, free.ASK_FIRST)
        elif soundtrack.switched_off(audio, input) and (silent := self.silence_refused(turn, silent_because)):
            raise Refused(409, silent, SILENCE_HELD)
        if not prompt:
            raise Refused(400, "Write the prompt, or give the take the person approved.")
        if approval is None:
            in_look, sent, _ = self.call_look(turn, scene, references or [])
            prompt = looks.said_in(prompt, in_look)
            if film:
                sent = ()
            elif self.clip_waits(turn):
                sent = sent[: max(0, free.clip_pictures(self.sessions.catalog.free.clip_model) - len(references or []))]
            if model is None or film:
                tags = [normal_tag(tag) for tag in references or []]
                library = self.sessions.project_assets(turn.project) if tags else []
                pictures, clips, sounds = takes_module.reference_counts(sent_rows(library, tags, film))
                need = media_models.Need(
                    "video", film=film, seconds=duration_seconds, shape=aspect_ratio, resolution=resolution,
                    pictures=pictures + len(sent), clips=clips, sounds=sounds, silent=soundtrack.switched_off(audio, input),
                )
                with fal_refusals():
                    settled = media_models.settle(generator, self.video_choice(turn), need)
                model, line = settled.offer.id, settled.line or None
                duration_seconds = settled.seconds or duration_seconds
                resolution = settled.resolution if resolution else None
                shapes = settled.offer.shapes
                if aspect_ratio is None:
                    framed = not film and pictures + clips > 0 and "auto" in shapes
                    aspect_ratio = "auto" if framed else VIDEO_FRAME if not shapes or VIDEO_FRAME in shapes else shapes[0]
        model = model or "standard"
        room = min(VIDEO_REFERENCES, takes_module.offer_of(model).pictures)
        turn.actor.look_pictures = sent[: max(0, room - len(references or []))]
        slot = None
        if free.held(self.sessions, turn.user.id) is not None:
            slot, duration_seconds, resolution = self.claimed_clip(
                turn, model, film, references or [], duration_seconds, input, soundtrack.switched_off(audio, input)
            )
        try:
            result = self.video_made(
                turn, generator, prompt, references, duration_seconds, aspect_ratio, resolution, model, film, input, save_to,
                look, audio, take,
            )
        except BaseException:
            if slot is not None:
                self.clip_failed(turn, slot)
            raise
        if slot is not None:
            if any(item["kind"] == "video" for item in result.media):
                free.made(self.sessions, turn.user.id, slot)
            else:
                self.clip_failed(turn, slot)
        result = self.noted(self.look_checked(turn, in_look, result), line)
        if approval is not None:
            result.record.update({"take": take, "approval": approval["approval"]})
        result = self.handed_over(result, turn)
        return result if slot is None else self.noted(result, free.GLIMPSE_MADE)

    def video_choice(self, turn: Turn) -> str:
        """The video model a call that names none is settled by: the person's, or the free clip's while one is to be made.

        In a scheduled run of a person who chose none it is the one pass of `media_models.SCHEDULED_DEFAULTS`.
        """
        taste = self.sessions.catalog.free
        if free.held(self.sessions, turn.user.id) is not None and free.clips_left(self.sessions, turn.user.id):
            return taste.clip_model
        own = str(turn.settings.get(media_models.SETTINGS["video"]) or "")
        return own or ("" if turn.scheduled is None else media_models.SCHEDULED_DEFAULTS["video"])

    def claimed_clip(
        self, turn: Turn, model: str, film: bool, references: list[str], seconds: int | None, input: dict[str, Any] | None,
        silent: bool,
    ) -> tuple[int, int, str]:
        """Claim a free account's clip for a video about to be made (`free.py`): its number, and its length and resolution.

        Raises:
            Refused: 409 for a video that is not the free clip, said so the agent makes it fit (`free.clip_problem`).
            PlanNeeded: No free clip is left, or no credits to make one with.
        """
        if not free.clips_left(self.sessions, turn.user.id):
            raise PlanNeeded()
        taste = free.opened(self.sessions, self.generator, turn.user.id)
        if not taste.clips:
            raise PlanNeeded()
        tags = [normal_tag(tag) for tag in references]
        library = self.sessions.project_assets(turn.project) if tags else []
        pictures, clips, sounds = takes_module.reference_counts(sent_rows(library, tags, film))
        pictures += len(turn.actor.look_pictures)
        problem = free.clip_problem(taste, model, seconds, pictures, clips, sounds, silent)
        if input or problem:
            raise Refused(409, problem or "Give no input: the video open here takes the arguments above.")
        slot = free.claim(self.sessions, turn.user.id, turn.project_id, str(getattr(turn.actor, "call_id", None)))
        if slot is None:
            raise PlanNeeded()
        return slot, seconds or taste.clip_seconds, taste.clip_resolution

    def clip_failed(self, turn: Turn, slot: int) -> None:
        """Give back a free clip nothing was made of.

        One that was charged was made. One the provider may still make keeps
        its claim as pending, for the next call to collect it (`free.left_pending`).
        """
        if turn.actor.charge:
            free.made(self.sessions, turn.user.id, slot)
        elif turn.actor.fal_pending:
            free.left_pending(self.sessions, turn.user.id, slot)
        else:
            free.release(self.sessions, turn.user.id, slot)

    def finish_fits(self, turn: Turn, note: Mapping[str, Any]) -> bool:
        """Whether what an account has left covers its draft's full-quality version (`finish_draft`)."""
        generator = self.require_generator()
        seconds = float(note.get("seconds") or 0) + board.lead(int(note.get("board") or 0))
        usd = counted_cost(generator.price(KLING_FINISH), {"second": seconds})
        if usd is None:
            return False
        with turn.spending:
            return self.sessions.price("videos", usd) <= turn.left()

    def handed_over(self, result: Result, turn: Turn | None = None) -> Result:
        """A new video's result ending with what the agent does with it (`TAKE_MADE`), and for a draft with `DRAFT_MADE`.

        A draft is what `noted_draft` recorded; the line names it by its
        entry's tag, else the take the call was made from, else `last`, since a
        clip saved nowhere has no other name.
        """
        result = self.noted(result, TAKE_MADE)
        note = result.record.get("draft")
        if note is None:
            return result
        if turn is not None and free.held(self.sessions, turn.user.id) is not None and not self.finish_fits(turn, note):
            return self.noted(result, FREE_DRAFT)
        return self.noted(result, DRAFT_MADE.format(named=note["entry"].get("tag") or result.record.get("take") or "last"))

    def video_made(
        self,
        turn: Turn,
        generator: Generator,
        prompt: str,
        references: list[str] | None,
        duration_seconds: int | None,
        aspect_ratio: str | None,
        resolution: str | None,
        model: str,
        film: bool,
        input: dict[str, Any] | None,
        save_to: dict[str, Any] | None,
        look: bool,
        audio: bool | None,
        take: str | None,
    ) -> Result:
        """Make the video `tool_generate_video` settled on, from its prompt and settings, and keep it (that tool's docblock)."""
        silent = soundtrack.switched_off(audio, input)
        if model not in VIDEO_MODELS:
            preset = VIDEO_PRESETS.get(model)
            given = {"duration_seconds": duration_seconds, "aspect_ratio": aspect_ratio, "resolution": resolution, "audio": audio}
            sheets = None
            if film and references:
                library = self.sessions.project_assets(turn.project)
                sheets = takes_module.film_stand_ins(film, model, references, library)
            endpoint, arguments, told, chosen = self.with_look_pictures(
                turn, turn.actor.look_pictures, references or [], lambda: self.endpoint_call(
                    turn, "video", model, "standard, fast, draft, kling-draft, kling, happy-wan, long, or h3-max", prompt, references or [],
                    VIDEO_REFERENCE_KINDS, given, input, preset, sheets,
                )
            )
            priced_first(generator, endpoint)
            made_at, wait = str(arguments.get("resolution", "")), VIDEO_SECONDS
            pictures = boarded(endpoint, arguments)
            lead = board.lead(pictures)
            paced = video_preset(endpoint, made_at or None)
            if paced is not None:
                made_at = made_at or str(self.endpoint_default(endpoint, "resolution") or "")
                made_seconds = float(duration_seconds or self.default_seconds(endpoint) or 0)
                wait = self.take_wait(turn, paced, made_seconds + lead, made_at)
            seconds = duration_seconds or (self.default_seconds(endpoint) if lead else None)
            known = {"second": float(seconds) + lead} if seconds else {}
            billed_as = None
            # A Kling endpoint named by its id is billed by resolution as its preset is
            preset = preset or (paced if endpoint in takes_module.KLING_ENDPOINTS else None)
            if preset is not None:
                clips = sum(float(item.get("seconds") or 0) for _, item, _ in chosen if item["kind"] == "video")
                price = generator.price(endpoint)

                def billed_as(units: dict[str, float]) -> dict[str, float]:
                    if "second" not in units:
                        return units
                    return {**units, "second": preset.billed_seconds(units["second"], clips, made_at, price)}

            asked = {**asked_units(arguments, "video"), **known}
            self.reserve(turn, endpoint, "video", billed_as(asked) if billed_as else asked)
            target = self.save_target(turn, save_to)
            ran = self.submitted(turn, endpoint, arguments, wait)
            sent = [url for _, _, url in chosen]
            result = self.endpoint_generated(
                turn, "video", endpoint, [ran], sent, target, told, look, known, billed_as=billed_as, silent=silent,
                board_pictures=pictures,
            )
            return self.noted_draft(result, endpoint, arguments, ran[0], target, pictures)
        if input:
            raise Refused(400, "input is for a fal endpoint id in model; a preset takes the arguments above.")
        resolution = resolution or "720p"
        if len(references or []) > VIDEO_REFERENCES:
            raise Refused(400, f"A video takes at most {VIDEO_REFERENCES} references; happy-wan takes more.")
        if model == "draft":
            resolution = "480p"
        if duration_seconds and duration_seconds > VIDEO_LONGEST[model]:
            raise Refused(
                400, f"The {model} model makes clips of at most {VIDEO_LONGEST[model]} seconds; happy-wan makes them up to 45."
            )
        if duration_seconds and duration_seconds < VIDEO_SHORTEST:
            raise Refused(400, f"The {model} model makes clips of at least {VIDEO_SHORTEST} seconds; happy-wan makes them from 2.")
        if resolution not in VIDEO_RESOLUTIONS[model]:
            raise Refused(400, f"The {model} model makes {' or '.join(VIDEO_RESOLUTIONS[model])}; use standard for {resolution}.")
        chosen = self.references(turn, references or [], VIDEO_REFERENCE_KINDS)
        if aspect_ratio is None:
            framed = any(item["kind"] in FRAMED_KINDS for row, item, _ in chosen if "look_line" not in row)
            aspect_ratio = "auto" if framed else VIDEO_FRAME
        text, urls = self.labeled(prompt, chosen)
        endpoint, arguments = video_arguments(model, text, urls, duration_seconds, aspect_ratio, resolution, audio)
        units = takes_module.video_units(duration_seconds, aspect_ratio, resolution) if duration_seconds else {"video": 1.0}
        priced_first(generator, endpoint)
        self.reserve(turn, endpoint, "video", units)
        target = self.save_target(turn, save_to)
        output, billed = self.submitted(turn, endpoint, arguments, VIDEO_SECONDS)
        turn.charged("videos", call_cost(generator, endpoint, billed, units), endpoint=endpoint, units=units)
        stem = ((target or {}).get("tag") or "video").lstrip("@")
        target, media, files = self.keep(turn, [output["video"]["url"]], target, stem, silent=silent)
        return self.generated("video", endpoint, media, target, output.get("seed"), self.pictured(files) if look else None)

    def noted_draft(
        self, result: Result, endpoint: str, arguments: dict[str, Any], output: Any, target: dict[str, Any] | None, pictures: int,
    ) -> Result:
        """A Kling result made at 480p, with what `finish_draft` makes it in 1080p from in its record.

        The provider's draft id is private: it goes in the call's record, which
        the page is never sent (`Sessions.shown_events`), and in no text the
        agent reads. `handed_over` says what to do with a draft.
        """
        draft_id = output.get("draft_id") if isinstance(output, dict) else None
        if endpoint not in takes_module.KLING_ENDPOINTS or not result.media or not isinstance(draft_id, str) or not draft_id:
            return result
        if str(arguments.get("resolution") or self.endpoint_default(endpoint, "resolution") or "") != "480p":
            return result
        entry = {key: target[key] for key in ("tag", "section", "name") if target and target.get(key)}
        result.record["draft"] = {
            "id": draft_id, "expires_at": output.get("draft_expires_at"), "saved_to": entry.get("tag") or entry.get("name"),
            "entry": entry, "board": pictures,
            "seconds": asked_units(arguments, "video").get("second") or self.default_seconds(endpoint) or 0,
        }
        return result

    def found_draft(self, turn: Turn, draft: str) -> dict[str, Any] | None:
        """The finished call that made the project's newest draft of this name, or nothing.

        `draft` is the tag it was saved under, the take it was made from, or
        `last`. Returns the data of the call's `tool_end`, whose `draft` is
        what `noted_draft` recorded.
        """
        wanted, tag = draft.strip(), normal_tag(draft)
        rows = self.store.rows(
            "project_events", project_id=f"eq.{turn.project_id}", kind="eq.tool_end", order="id.desc",
            **{"data->>draft": "not.is.null", "data->>ok": "eq.true"},
        ) if wanted else []
        for row in rows:
            data = row["data"]
            saved = data["draft"].get("saved_to")
            if wanted == "last" or wanted in (data.get("take"), saved) or tag and tag == normal_tag(saved):
                return data
        return None

    def tool_finish_draft(self, turn: Turn, draft: str, look: bool = False) -> Result:
        """Make a Kling draft in 1080p and keep it as the newest media of the draft's entry.

        The draft is the newest one of this project's log that `draft` names
        (`found_draft`). Within the hour the provider holds it, its id goes to
        the finishing endpoint, which makes the same film in full quality, and
        a board the draft opened on is cut from it the same way. After that the
        draft's kept file is enlarged by the upscaler `media_edit` uses, whose
        board was cut already, and the agent is told the result is softer.
        Neither needs a card: the person approved and likes that very film. It
        is charged as a video is, and its record names the drafting call, so
        one draft is finished once.

        Raises:
            Refused: 404 for no such draft or, past the hour, one whose file is not kept, 409 for one finished
                already or being finished; and as `fal_settled`, `reserve`, and `save_target` do.
        """
        generator = self.require_generator()
        drafted = self.found_draft(turn, draft)
        if drafted is None:
            raise Refused(404, f"No 480p Kling draft of this project is saved as, or was made from a take called, {draft!r}.")
        call_id, note = str(drafted.get("call_id")), drafted["draft"]
        held_back = free.held(self.sessions, turn.user.id) is not None
        if held_back and not (free.drafted(self.sessions, turn.user.id, turn.project_id, call_id) and self.finish_fits(turn, note)):
            raise PlanNeeded()
        done = self.store.rows(
            "project_events", project_id=f"eq.{turn.project_id}", kind="eq.tool_end", limit="1",
            **{"data->>finished": f"eq.{call_id}", "data->>ok": "eq.true"},
        )
        if done:
            where = f": it is the newest media of {note['saved_to']}" if note.get("saved_to") else ""
            raise Refused(409, f"That draft was made in 1080p already{where}.")
        held = (turn.project_id, call_id)
        with REDOING_LOCK:
            if held in FINISHING:
                raise Refused(409, "That draft is being made in 1080p by another call; wait for it.")
            FINISHING.add(held)
        try:
            seconds = float(note.get("seconds") or 0)
            told: list[str] = []
            if past_its_hour(note):
                endpoint, pictures = media_edit.OPERATIONS["upscale"].candidates[0].endpoint, 0
                given = {"video_url": self.draft_link(turn, drafted), "upscale_factor": 1080 / 480, "H264_output": True}
                start, each = ENLARGE_PACE
                told.append(
                    "The draft was more than an hour old, so this is the same film enlarged to 1080p, a little softer "
                    "than full quality. Say so in one short line; for full quality, make the take again on kling."
                )
            else:
                endpoint, pictures = KLING_FINISH, int(note.get("board") or 0)
                given = {"draft_id": note["id"]}
                start, each = KLING_FINISH_PACE
            arguments = self.fal_settled(endpoint, given)
            units = {"video": 1.0, "second": seconds + board.lead(pictures)}
            self.reserve(turn, endpoint, "video", units)
            target = self.save_target(turn, note["entry"]) if note.get("entry") else None
            wait = max(600.0, 2 * (start + each * seconds))
            output, billed = self.submitted(turn, endpoint, arguments, min(wait, turn.time_left()))
            turn.charged("videos", call_cost(generator, endpoint, billed, units), endpoint=endpoint, units=units)
            stem = ((target or {}).get("tag") or "video").lstrip("@")
            target, media, files = self.keep(turn, [output["video"]["url"]], target, stem, board_pictures=pictures, notes=told)
            looked = self.pictured(files) if look else None
            result = self.generated("video", endpoint, media, target, None, looked, told)
            result.record["finished"] = call_id
            return result
        finally:
            with REDOING_LOCK:
                FINISHING.discard(held)

    def draft_link(self, turn: Turn, drafted: Mapping[str, Any]) -> str:
        """A link to the file a drafting call kept, for the upscaler, noted as that library file in the call's record.

        Raises:
            Refused: 404 where the file is no longer kept.
        """
        path = next((item.get("path") for item in drafted.get("media") or [] if item.get("kind") == "video"), None)
        url = self.store.sign(LIBRARY_BUCKET, [path], SIGNED_URL_SECONDS).get(path) if path else None
        if url is None:
            raise Refused(404, "The draft's file is no longer kept. Make the take again on kling.")
        named = {key: value for key, value in (drafted["draft"].get("entry") or {}).items() if key in ("tag", "name")}
        self.signed_for(turn, url, {"source": "library", "kind": "video", "path": path, **named})
        return url

    def tool_show_take(
        self, turn: Turn, title: str, takes: list[dict[str, Any]], look: str = "", style: str = "",
    ) -> Result:
        """Show the takes of one video or one sequence on a card the person edits and approves, and end the turn on it.

        The card is a `ui` event of kind `takes.CARD_KIND`, so it arrives, is signed,
        and is locked in by the routes every card uses; the page draws its own
        editor of `takes` (`TakeCard.tsx`). Each take is checked whole
        (`takes.read_takes`) and its references found in the library before
        anything is shown, and each is shown with what makes it in plain words
        (`takes.headline`) and the prompt it would be sent as
        (`takes.assemble`), so the person approves the words that are sent and
        the wait they are in for; no amount is on it. A sharper resolution that makes a take long to make and that
        they never asked for (`unasked_resolution`) is shown at the usual one,
        with a line of the answer that says so (`RESOLUTION_LOWERED`), and not
        refused: it is one value of a card they can raise it on. Every reference's
        newest picture (or else its file) is in the card's `media` under its
        tag, which the reading of the log signs. The card is the one question
        of its turn, and ends it.

        The card shows the video's look in one row and the person changes it
        there, so no take is held back for a look nobody was asked about: its
        look is the person's words (`look`, a quote of theirs found in a
        message, `video_look.unheard`, and kept on the card), the project's
        style, a reference they gave, else the art style the agent recommends
        and wrote the take in (`style`, `take_look`), and Generate settles it.
        The look line of a named art style heads every take's look paragraph
        (`takes.in_art_look`), so what is sent says what the card shows. A take
        for which no look can be named is refused while it is open
        (`look_unsettled`, the takes' references among what may settle it).
        Work made while the person is away writes its card without this tool
        (`away.make_take`), and is not held.

        A take is shown with sound (`soundtrack.py`). One whose `audio` is
        false is refused unless its `silent_because` holds
        (`silence_refused`), and so is one with sound that says what is heard in
        no beat and no music paragraph. That is a refusal and not a line of the answer, since
        showing the card ends the turn: the agent would read the line after
        the person had approved sound that nobody wrote. Sound the person took
        out of every beat on the card stays out (`takes.Standing.hushed`).

        A take need say only what is new: what it leaves out comes from the
        take its `like` names, or its own id's where it was shown before
        (`completed`, `takes.filled`), and so does the model it is settled on.
        What a call gave is kept for the turn even where it is refused, so a
        refusal is mended by giving only what changes, and says so
        (`TAKE_MENDED`, `TAKE_RETIMED`): a full take is about 20,000
        characters, which are not written twice.

        A take written thin (`takes.thin`) is refused with all that it lacks, so
        one rewrite fixes it, and only once in a turn for each take: shown
        again, it is shown as given. A take whose shots stand as the person
        last saw or left them is not judged (`unchanged`).

        A take's references are put in the library's order of standing
        (`takes.approved_first`), approved entries first, and each carries the
        `status` its entry's metadata settles to (`approval.settled_metadata`),
        so the card and the prompt lead with what the project is built from; a
        rejected entry is kept, last, and named in the answer, since the person
        can name one on purpose.

        A take that names no model is given one first (`settled_takes`), and
        the answer says why where it is not the one the person would expect.

        Film takes are held to the cinematic route's rules before
        anything is shown (`takes.card_refusal`, `takes.cinematic_refusal`),
        so the person is never asked to approve a take the video model would be
        sent a face, a storyboard panel, or no place for, nor several takes
        where one generation makes the piece. A character's row shows the
        character and names, in `sends`, the sheet sent for it.

        Raises:
            Refused: 409 for a second question or card in one turn, for a take whose look is not chosen or that has
                no sound for no reason that holds, or for a cinematic take or card the route refuses; 400 for a take
                that is not one; and as `Sessions.assets_by_tags` and `library_file` do for a reference.
        """
        if turn.asked:
            raise Refused(409, "Ask one question at a time; show the takes after the person answers.")
        generator = self.require_generator()
        own = self.video_choice(turn)
        ids = [
            item[key] for item in takes if isinstance(item, dict) for key in ("take_id", "like") if isinstance(item.get(key), str)
        ] if isinstance(takes, list) else []
        histories = self.sessions.take_histories(turn.project, ids)
        for item in takes if isinstance(takes, list) else []:
            # Before anything is kept of the call, so that silence filled in from a draft was asked about when it was written
            if isinstance(item, dict) and item.get("audio") is False:
                if silent := self.silence_refused(turn, item.get(soundtrack.REASON)):
                    raise Refused(409, silent, SILENCE_HELD)
        completed, liked, models = self.completed(turn, takes, histories)
        written, offers, model_lines = settled_takes(
            self.sessions, generator, turn.project, own, completed, liked, models, turn.drafts
        )
        try:
            proposed = takes_module.read_takes(written, offers)
        except takes_module.WrongLength as wrong:
            raise Refused(400, f"{wrong.message} {TAKE_RETIMED.format(take=wrong.take_id, seconds=wrong.seconds)}") from None
        except takes_module.Invalid as invalid:
            raise Refused(400, f"{invalid.message} {TAKE_MENDED}") from None
        proposed = self.fitted_takes(turn, proposed)
        references = [(reference.role, reference.tag) for take in proposed for reference in take.references]
        problem = video_look.unheard(look, self.persons_words(turn) if look.strip() else [])
        words = " ".join(look.split()) if problem is None else ""
        if style and ((named := styles.by_id(style)) is None or not styles.is_art(named)):
            raise Refused(400, f"style is one of the art styles: {styles.looks_line()}.")
        shown_look = self.take_look(turn, references, words, style)
        if shown_look is None and turn.controls.holds("look_first") and self.look_unsettled(turn, references):
            raise Refused(409, video_look.refusal(problem or ""), LOOK_HELD)
        settled_by = {video_look.WORDS_KEY: words} if words else {}
        turn.drafts.update({
            take.take_id: {**take.as_data(), "scene": take.scene, "film": take.film, **saved_in(turn.drafts.get(take.take_id))}
            for take in proposed
        })
        # A take with sound says what is heard, unless the person took the sound out of its beats on a card
        unwritten = [
            take.take_id for take in proposed
            if take.audio is not False and not take.says_sound()
            and not ((history := histories.get(take.take_id)) is not None and history.hushed)
        ]
        if unwritten and turn.controls.holds("sound_always"):
            raise Refused(409, soundtrack.unwritten(unwritten), SILENCE_HELD)
        said = self.persons_words(turn) if self.takes_in_full else []
        lacking = {
            take.take_id: problem for take in proposed
            if self.takes_in_full and take.take_id not in turn.thinned and (problem := takes_module.thin(take, said))
            # One whose shots stand as they last did in the log, shown or as the person left them, is not judged
            and not ((history := histories.get(take.take_id)) is not None and history.take.beats == take.beats)
        }
        if lacking:
            turn.thinned.update(lacking)
            staged = any(takes_module.staged(take) for take in proposed if take.take_id in lacking)
            standard = TAKE_STANDARD + FILM_HOW if staged else CLIP_STANDARD
            raise Refused(409, TAKE_THIN.format(" ".join(lacking.values()), standard), DETAIL_HELD)
        if shown_look is not None and shown_look["id"]:
            try:
                proposed = [takes_module.in_art_look(take, shown_look["id"], offers) for take in proposed]
            except takes_module.Invalid as invalid:
                raise Refused(400, f"{invalid.message} {TAKE_MENDED}") from None
        proposed = self.takes_in_look(turn, proposed)
        lowered = {
            take.take_id: take.resolution for take in proposed if self.unasked_resolution(turn, take, histories.get(take.take_id))
        }
        proposed = [replace(take, resolution=takes_module.USUAL_RESOLUTION) if take.take_id in lowered else take for take in proposed]
        save_to = {
            str(item.get("take_id")): item.get("save_to") for item in completed if isinstance(item, dict) and item.get("save_to")
        }
        for target in save_to.values():
            self.saved_entry(turn, target)
        data, proposed, rejected = take_card(
            self.sessions, generator, turn.project, title, proposed, save_to, offers, shown_look,
        )
        turn.asked = True
        turn.event("ui", {**data, **settled_by})
        expected = {take.take_id: said for take in proposed if (said := takes_module.expected_time(take))}
        answer = {
            "shown": data["title"], "ui_id": data["ui_id"], "takes": [take.take_id for take in proposed],
            **({"expected_time": expected} if expected else {}),
            **({"lowered": lowered, "lowered_note": RESOLUTION_LOWERED} if lowered else {}),
            **({"models": " ".join(model_lines)} if model_lines else {}),
            "note": "The person sees the takes. Your turn ends here: their next message says which takes they approved, "
            "with their edits, or what they want changed. For each approved take call generate_video with its take_id, "
            "all in one step; for changes, show the takes again with the same take_ids, giving only what changes."
            + (" expected_time is how long each takes to make once it is sent." if expected else ""),
            **({"rejected": rejected, "rejected_note": "These references are library entries the person rejected; "
                "the card shows them last. Use one only where the person asked for it, and say so after they answer."}
               if rejected else {}),
        }
        return Result(json.dumps(answer), f"Showed {data['title']}"[:200], ends_turn=True)

    def fitted_takes(self, turn: Turn, proposed: list[takes_module.Take]) -> list[takes_module.Take]:
        """The takes a card shows a free account while its clip is to be made: one take that is that clip.

        Its resolution is the clip's, whatever was written. A take that is
        longer, on another model, or sent what the clip does not take is
        refused with what fits, so the agent writes one that does.

        Raises:
            Refused: 409 for more than one take, or one that is not the free clip (`free.clip_problem`).
        """
        if not self.clip_waits(turn):
            return proposed
        taste = free.opened(self.sessions, self.generator, turn.user.id)
        if len(proposed) > 1:
            raise Refused(409, f"One video is open here: show one take of at most {taste.clip_seconds} seconds.")
        library = self.sessions.project_assets(turn.project)
        for take in proposed:
            pictures, clips, sounds = takes_module.reference_counts(sent_rows(library, take.tags(), take.film))
            problem = free.clip_problem(
                taste, take.model, take.duration_seconds, pictures, clips, sounds, take.audio is False
            )
            if problem:
                raise Refused(409, problem)
        return [replace(take, resolution=taste.clip_resolution) for take in proposed]

    def completed(
        self, turn: Turn, given: Any, histories: Mapping[str, takes_module.Standing | None],
    ) -> tuple[Any, dict[str, tuple[str, bool]], dict[str, str]]:
        """A card's takes as given, each with what it leaves out filled from the take it is like (`takes.filled`).

        That is the take its `like` names: an earlier one on this card or, for
        its own id, one this turn's calls or the project's log holds (`histories`,
        by id). A take without `like` is like itself where its id is known, and
        is new otherwise. A revision keeps where its take is saved.

        Returns the takes and what `settled_takes` settles their models by: for
        each take that is like one, that one's id and whether the resolution
        came from it, and the model of each of those that is not on this card.

        Raises:
            Refused: 404 for a `like` no card showed and no earlier take on this card has.
        """
        if not isinstance(given, list):
            return given, {}, {}
        made: list[Any] = []
        card: dict[str, Any] = {}
        liked: dict[str, tuple[str, bool]] = {}
        models: dict[str, str] = {}
        for raw in given:
            if isinstance(raw, dict):
                own, like = str(raw.get("take_id")), str(raw.get("like") or "")
                source = like or own
                earlier = card.get(source) if source != own else None
                if earlier is None:
                    earlier = self.shown_take(turn, source, histories.get(source))
                    if earlier is not None and earlier.get("model"):
                        models[source] = str(earlier["model"])
                if like and earlier is None:
                    raise Refused(404, f"There is no take {like!r} to take the rest from: no card showed it, and no earlier take "
                                  "on this card has that id. Write the take in full.")
                filled = takes_module.filled(raw, earlier)
                if earlier is not None:
                    liked[own] = (source, raw.get("resolution") is None)
                    if source == own:
                        filled = {**saved_in(earlier), **filled}
                card[own] = raw = filled
            made.append(raw)
        return made, liked, models

    def shown_take(self, turn: Turn, take_id: str, history: takes_module.Standing | None) -> dict[str, Any] | None:
        """A take as data, as this turn's last call to show it left it, else as the project's log does (`history`), or nothing."""
        if take_id in turn.drafts:
            return turn.drafts[take_id]
        if history is None:
            return None
        take = history.take
        return {**take.as_data(), "scene": take.scene, "film": take.film, **saved_in({"save_to": history.save_to})}

    def unasked_resolution(self, turn: Turn, take: takes_module.Take, history: takes_module.Standing | None) -> bool:
        """Whether a take is long to make for a sharper resolution (`takes.long_for_sharpness`) that the person never asked for.

        They ask for one in their words, anywhere in the project
        (`takes.asks_sharper`), or by raising it on a card. A take that stands
        in the log (`history`) at that resolution and long to make for it was raised, since
        no card is written so without their asking.
        """
        if not takes_module.long_for_sharpness(take) or takes_module.asks_sharper(self.persons_words(turn)):
            return False
        raised = history is not None and history.take.resolution == take.resolution and takes_module.long_for_sharpness(history.take)
        return not raised
