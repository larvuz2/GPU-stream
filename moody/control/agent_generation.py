# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""The path every generation takes, from the hold on the balance to the file kept in the library, for pictures, sound, and fal's endpoints.

The same holds for what the agent generates and for the library: a
generation's result is its facts, and `look` on `generate_image` and
`generate_video`, or `library_look` for entries already in the library, hands
the model the same small picture of each file (`Agent.pictured`). No engine
holds those files, so the turn's own worker makes the pictures
(`looking.py`).

Sound is generated like pictures (`generate_audio`): a song or an
instrumental, a sound effect, or a spoken line, by `kind`, each on the model
`generation.py` names for it. A call of those models makes one file, so
`count` takes are that many calls, run at once, and a take that failed does
not cost the person the ones that did not. The results are stored and shown
as an image's are, as files the page plays.

Beside its presets, each generation tool runs any endpoint of fal's catalog
that makes what it makes, named in `model`, and `fal_run` runs every other
(3D, upscaling, lip sync); `fal_models` searches the catalog and `fal_model`
reads an endpoint's inputs. The catalog is read live and checked before
anything is spent (`generation.py`): an endpoint fal does not run is refused
with its closest, and an input its schema refuses never reaches the queue.
References and `save_to` work as they do with a preset, and every file an
endpoint answers with on fal's own hosts is kept (`Agent.fetched`). The
presets that are endpoints of the catalog (`storyboard` for pictures,
`cinematic` for video: `generation.CatalogPreset`) run on that same path,
with their own defaults, the form their prompt names references in, and the
limits of their reference clips and sounds (`Agent.endpoint_call`). A video
or a sound is kept with its length (`Agent.keep`), so a voice made with
`generate_audio` is a reference of known length.
"""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
import json
import math
import mimetypes
import re
import uuid
from dataclasses import replace
from pathlib import PurePosixPath
from urllib.parse import urlsplit
from typing import TYPE_CHECKING

import fal_jobs
from fal_queue import QueueError
from generation import (
    AUDIO_KINDS, AUDIO_MODELS, AUDIO_SECONDS, DEFAULT_VIDEO_MODEL, ENLARGE_PACE, KLING_FINISH_PACE, MADE_CATEGORIES, REFERENCE_NAMES, SOUND_PROMPT_CHARACTERS, asked_units, audio_arguments,
    audio_units, boarded, call_cost, counted_cost, IMAGE_MODELS, IMAGE_PRESETS, IMAGE_REFERENCES, IMAGE_RESOLUTION, IMAGE_RESOLUTIONS, VIDEO_PRESETS, CatalogUnreachable, Fal, GenerationStopped,
    TooLarge, Unfit, checked, closest, endpoint_input, fal_url, file_fields, fitted, image_arguments, is_endpoint, made_units, names_for, output_files, preset_named, reference_name,
    reference_refusal, runnable, video_preset,
)
import board
import looks
import made_with
import media_models
import merged
import media_route
import media_outcomes
import reading
import sketching
import takes as takes_module
from service import LIBRARY_BUCKET, MEGABYTE, SIGNED_URL_SECONDS, NotKept, Refused, media_kind as typed_kind, normal_tag, fal_item
import voices
from treg import NotFetched, TooLarge as TregTooLarge
from agent_base import (
    CATEGORY_TOOLS, MADE_ITEMS, OUTPUT_LIMIT, RUN_SECONDS, TAKE_FIRST, VIDEO_SECONDS, Result, added, credits_said, entry_metadata, fal_refusals, library_reference, log, made_with_mark,
    past_its_hour, priced_first, sounds_of,
)
from gates import reference_media

if TYPE_CHECKING:
    from typing import Any, Callable, Collection
    from generation import CatalogPreset, Endpoint, Generator, Made, Schema
    from agent_base import Turn

IMAGE_SECONDS = 300
VIDEO_WAIT_CEILING = 2700
AUDIO_WAIT_SECONDS = 600
# The library media a reference of each kind of file field is taken from, the first kind its entry has
FIELD_MEDIA = {"image": ("image",), "video": ("video",), "audio": ("audio",)}
ANY_MEDIA = ("file", "image", "video", "audio")
# What a generated sound is called, by its kind, where the page and the model are told how many were made
AUDIO_NOUNS = {"music": "song", "sound": "sound", "speech": "spoken line", "loop": "loop", "song": "song"}
INSTRUMENTAL_NOUN = "instrumental"
# Who may be asked to sing on the model `song`, and what its input calls them
SINGERS = {"man": "male", "male": "male", "woman": "female", "female": "female"}


def without_draft(output: Any) -> Any:
    """A provider's answer less the private id of the draft it can be finished from, as the model may read it."""
    if not isinstance(output, dict):
        return output
    return {key: value for key, value in output.items() if key not in ("draft_id", "draft_expires_at")}


def file_free(answer: Any, sent: Collection[str]) -> Any:
    """An endpoint's answer as the model reads it: each file in it (`generation.output_files`) written `<file>`.

    The files are kept, and the model is told where; what is left is what
    the endpoint said beside them. A URL the call sent (a reference's signed
    link, repeated in the answer) is written `<reference>`.
    """
    if isinstance(answer, dict):
        if isinstance(answer.get("url"), str):
            return "<file>"
        return {key: file_free(value, sent) for key, value in answer.items()}
    if isinstance(answer, list):
        return [file_free(value, sent) for value in answer]
    return "<reference>" if isinstance(answer, str) and answer in sent else answer


# What the agent is told of a voice it would make on an answer the page may have sent by itself (`made_on_default`)
VOICE_ON_DEFAULT = (
    "No voice is made on an answer the page could have sent by itself: the question or card counted down to it. Ask "
    "again so it waits for the person (a question with no recommended, a card with a slot to fill), and make the voice "
    "only once they choose."
)


def replace_tags(prompt: str, labels: dict[str, str]) -> str:
    """A prompt with each tag written in it replaced by its label, longest tags first so `@mara-young` is not `@mara`."""
    for tag in sorted(labels, key=len, reverse=True):
        prompt = re.sub(re.escape(tag) + r"(?![A-Za-z0-9_-])", labels[tag], prompt, flags=re.IGNORECASE)
    return prompt


# What a fal endpoint makes, by the last word of its category, that is media rather than words (`answers_in_words`)
MEDIA_MADE = frozenset({"image", "video", "audio", "speech", "3d"})


def answers_in_words(category: str) -> bool:
    """Whether a fal endpoint of this category answers in words, which `fal_run` hands the model as outside text.

    A category names what an endpoint makes after its last `-to-`
    (`image-to-video`); one that makes no media of `MEDIA_MADE` (`speech-to-text`,
    `vision`, `llm`, or a category fal adds later) is taken to answer in words,
    since a transcription or a description can carry text written by anyone.
    """
    return category.rsplit("-to-", 1)[-1] not in MEDIA_MADE


class GenerationTools:
    """Pictures, sound, voices, and fal's endpoints: reserved, sent, waited for, and kept."""

    def endpoint_default(self, endpoint: str, role: str) -> Any:
        """What an endpoint sets for an argument's `role` where a call leaves it out, by its schema's default, or nothing where it has none."""
        if self.generator is None:
            return None
        try:
            field = self.generator.schema(endpoint).role(role)
        except (Unfit, CatalogUnreachable):
            return None
        return field.summary.get("default") if field is not None else None

    def default_seconds(self, endpoint: str) -> float | None:
        """How long a video an endpoint makes where no length is asked for, or nothing where its schema gives none."""
        default = self.endpoint_default(endpoint, "duration_seconds")
        return float(default) if isinstance(default, (int, float)) and not isinstance(default, bool) else None

    def expected_seconds(self, turn: Turn, name: str, arguments: dict[str, Any]) -> int | None:
        """How long a call usually takes, for its `tool_start`, where a pace was measured; nothing where none was.

        Only a video on a preset whose pace was measured, named as the preset
        or by its endpoint (`video_preset`), has one: the length and
        resolution are the ones `tool_generate_video` waits on, read the same
        way (the length asked for, else the endpoint's default; the
        resolution asked for, else the preset's, or the endpoint's own where
        the endpoint was named), and the figure is the one its wait is a
        multiple of (`CatalogPreset.expected_seconds`). A call that makes an
        approved take names the take alone, so its length, resolution, and
        model are read from the take as it stands (`Sessions.take_history`). A
        call that names no model, or the film route, is expected as the
        person's own model or Moody's, and `finish_draft` by its draft's
        length (`KLING_FINISH_PACE`, or `ENLARGE_PACE` past its hour). A length that cannot be read gives nothing
        rather than a guess.
        """
        if name == "finish_draft":
            drafted = self.found_draft(turn, str(arguments.get("draft") or ""))
            if drafted is None:
                return None
            start, each = ENLARGE_PACE if past_its_hour(drafted["draft"]) else KLING_FINISH_PACE
            return round(start + each * float(drafted["draft"].get("seconds") or 0))
        if name != "generate_video":
            return None
        if isinstance(take_id := arguments.get("take"), str):
            try:
                history = self.sessions.take_history(turn.project, take_id)
            except Exception:
                log.warning("the take %s of project %s could not be read for how long it takes", take_id, turn.project_id, exc_info=True)
                return None
            expected = takes_module.expected_seconds(history.take) if history is not None else None
            return None if expected is None else round(expected)
        model = str(arguments.get("model") or "")
        if model in ("", takes_module.CINEMATIC):
            model = str(turn.settings.get(media_models.SETTINGS["video"]) or DEFAULT_VIDEO_MODEL)
        preset = video_preset(model)
        if preset is None or preset.pace is None:
            return None
        endpoint = preset.endpoint(bool(arguments.get("references")))
        asked = arguments.get("duration_seconds")
        if isinstance(asked, (int, float)) and not isinstance(asked, bool) and asked > 0:
            seconds: float | None = float(asked)
        else:
            seconds = self.default_seconds(endpoint)
        left_out = preset.defaults.get("resolution") if model in VIDEO_PRESETS else self.endpoint_default(endpoint, "resolution")
        resolution = str(arguments.get("resolution") or left_out or "")
        expected = preset.expected_seconds(seconds, resolution) if seconds else None
        return None if expected is None else round(expected)

    # Generation

    def generates(self) -> bool:
        """Whether this deployment makes pictures, video, and sound, which a turn weighs the agent's refusals by (`turn.Host`)."""
        return self.generator is not None

    def require_generator(self) -> Generator:
        if self.generator is None:
            raise Refused(503, "Image and video generation is not configured on this deployment.")
        return self.generator

    def reserve(
        self, turn: Turn, endpoint: str, made: str, units: dict[str, float], times: int = 1, reference: str | None = None,
    ) -> None:
        """Reserve what `times` calls of an endpoint, each making `units`, are expected to cost, and hold perk room for them.

        The estimate is the endpoint's price times the units it counts
        (`generation.counted_cost`), which asks fal nothing past the price
        the call was just held to (`priced_first`), so a call waits on no
        request of fal's to reserve; one whose units its price does not count
        has no estimate. It is charged under the item the call is
        (`MADE_ITEMS`, or a margin item given as `made`), under `reference`
        (by default the call's own), before anything is kept or submitted.
        Where a perk covers the endpoint, the database first holds room for
        the calls under that reference (`Sessions.perk_hold`), by every unit
        they ask for and their estimate, so room is taken before the call
        runs, across every turn and session of the account; `Turn.reserve`
        then lets a call the hold covers past a balance of nothing and holds
        one it covers in part to the rest of its estimate.

        Raises:
            Refused: 402 as `Turn.reserve` does.
            Exception: The offers or the database could not be read for the hold; the call does not run.
        """
        estimated = counted_cost(self.require_generator().price(endpoint), units)
        cost = None if estimated is None else round(estimated * times, 6)
        reference = reference or turn.call_reference()
        asked = {unit: float(count) * times for unit, count in units.items()}
        hold = self.sessions.perk_hold(turn.user.id, endpoint, asked, cost, reference)
        turn.reserve(MADE_ITEMS.get(made, made), cost, hold, reference)

    def save_target(self, turn: Turn, save_to: dict[str, Any] | None) -> dict[str, Any] | None:
        """The library entry results go to: by its tag, or made from a section and name; nothing for nothing.

        It is found before anything is generated, so a wrong `save_to` costs
        no generation. It is found or made under the project's lock of the
        library (`Sessions.library_lock`), so calls of one step that run at
        once and name the same new entry make it once and share it.

        Raises:
            Refused: as `saved_entry` does.
        """
        if not save_to:
            return None
        with self.sessions.library_lock(f"project:{turn.project_id}"):
            return self.written_entry(turn, save_to, self.saved_entry(turn, save_to))

    def saved_entry(self, turn: Turn, save_to: dict[str, Any]) -> dict[str, Any] | None:
        """The existing entry a `save_to` names by its tag, or nothing where it gives a section and a name for a new one.

        Nothing is written, so a tool can hold its `save_to` to naming an
        entry before the work that costs time or money, and make a new entry
        (`written_entry`) only once there is something to keep in it.

        Raises:
            Refused: 400 for a tag that is no tag, or a `save_to` that names no entry and gives no section and
                name; 404 for a tag no entry has, where no section and name are given to make it.
        """
        given = save_to.get("tag")
        tag = normal_tag(given)
        if tag:
            tagged = [row for row in self.sessions.project_assets(turn.project) if row["tag"] == tag]
            if tagged:
                return tagged[0]
        if save_to.get("section") and save_to.get("name"):
            return None
        if tag:
            raise Refused(404, f"No library entry is tagged {given}; give a section and a name to make it.")
        raise Refused(400, "save_to names an entry by its tag, or gives a section and a name for a new one.")

    def written_entry(self, turn: Turn, save_to: dict[str, Any], entry: dict[str, Any] | None) -> dict[str, Any]:
        """The entry a `save_to` keeps results in, with what it says of it written: the `entry` it names, or a new one of its section and name.

        Its description, status, and metadata are written as `library_upsert`
        writes them (`Sessions.upsert_asset`, `entry_metadata`), so an entry
        needs no other call before or after the one that fills it. An entry
        that is there keeps its section and its name.
        """
        metadata = entry_metadata(save_to.get("metadata"), save_to.get("status"))
        if entry is not None and metadata is None and save_to.get("description") is None:
            return entry
        section, name, tag = (entry[field] for field in ("section", "name", "tag")) if entry else (
            save_to["section"], save_to["name"], save_to.get("tag")
        )
        return self.sessions.upsert_asset(turn.project, section, name, tag, save_to.get("description"), metadata)[0]

    def references(
        self, turn: Turn, tags: list[str], kinds: tuple[str, ...], stand_ins: dict[str, dict[str, Any]] | None = None,
    ) -> list[tuple[dict[str, Any], dict[str, Any], str]]:
        """Each tag's entry, the media of it that serves as its reference (the first of `kinds` it has), and a signed link to it.

        A tag in `stand_ins` sends that entry's media in its place, a
        character's sheet for the character (`takes.stand_ins`): the entry is
        the stand-in's, so the record of what was sent names the file sent,
        under the character's tag and name, which the prompt names it by. The
        entry of a scene's look sends that look's first frame the same way
        (`call_look`), and the look's pictures the call does not name follow.

        Raises:
            Refused: 404 for a tag no entry has, 409 for an entry with no media of those kinds.
        """
        rows = sketching.tagged(self.sessions, turn.project, tags)
        in_place = {**getattr(turn.actor, "look_entries", {}), **(stand_ins or {})}
        rows = [{**in_place[row["tag"]], "tag": row["tag"], "name": row["name"]} if row["tag"] in in_place else row for row in rows]
        chosen = []
        for row in rows:
            item = reference_media(row, kinds)
            if item is None:
                raise Refused(409, f"{row['tag']} has no {' or '.join(kinds)} to use as a reference yet.")
            chosen.append((row, item))
        sent = getattr(turn.actor, "look_pictures", ())
        if sent and "image" in kinds:
            library = turn.actor.look_library
            for picture in sent:
                row = library[picture.tag]
                item = next(item for item in row["media"] if item["path"] == picture.path)
                chosen.append(({**row, "look_line": picture.line}, item))
        links = self.store.sign(LIBRARY_BUCKET, [item["path"] for _, item in chosen], SIGNED_URL_SECONDS) if chosen else {}
        for row, item in chosen:
            self.signed_for(turn, links[item["path"]], library_reference(row, item))
        return [(row, item, links[item["path"]]) for row, item in chosen]

    # What was sent to fal for each generated file (`made_with`)

    @staticmethod
    def signed_for(turn: Turn, url: str, reference: dict[str, Any]) -> None:
        """Note what a URL signed for fal stands for, so the record of the call running on this thread names it and not the link."""
        signed = getattr(turn.actor, "signed", None)
        if isinstance(signed, dict):
            signed[url] = reference

    def submitted(
        self, turn: Turn, endpoint: str, arguments: dict[str, Any], wait: float, part: str | None = None,
    ) -> tuple[dict[str, Any], float | None]:
        """Run one call on fal (`Generator.run`) for `wait` seconds at most, keeping the record of what it was sent.

        Every run of a tool goes through here, so every file a call keeps or
        shows can say what made it (`made_with`): the record is made from the
        final input before the run (`recorded`) and kept once fal has
        answered (`kept_record`). Neither fails nor holds back the run: a
        record that cannot be made or kept is logged, and the call's files
        then carry none.

        Raises:
            GenerationStopped: The turn was stopped; fal's request was canceled.
            RuntimeError: as `Fal.run` does.
        """
        record = self.recorded(turn, endpoint, arguments)
        generator = self.require_generator()
        if isinstance(generator, Fal) and getattr(turn.actor, "call_id", None):
            (job,) = self.claim_fal(turn, endpoint, arguments, part=part)
            reference = turn.call_reference() if part is None else f"{turn.call_reference()}:{part}"
            turn.actor.fal_references[reference] = job.reference
            try:
                output, billed = job.run(generator, endpoint, arguments, lambda: self.fal_alive(turn), min(wait, turn.time_left()))
            except QueueError as error:
                turn.actor.fal_pending |= error.state in ("acknowledged", "uncertain", "sending", "canceling")
                raise
            except GenerationStopped:
                # Stopped while another worker held the request, which may still be running on what it was sent
                turn.actor.fal_pending |= job.state == "canceling" or not job.owned
                raise
        else:
            output, billed = generator.run(endpoint, arguments, turn.alive, wait)
        self.kept_record(turn, record, output)
        return output, billed

    def claim_fal(
        self, turn: Turn, endpoint: str, arguments: dict[str, Any], count: int = 1, part: str | None = None,
    ) -> list[fal_jobs.Job]:
        """Claim the project job before a paid POST and register its lease for release after the tool ends."""
        reference = turn.call_reference() if part is None else f"{turn.call_reference()}:{part}"
        signed = dict(turn.actor.signed or {})
        for url, digest in turn.actor.fal_digests.items():
            signed[url] = {"source": "machine", "digest": digest}
        given = turn.actor.given or {}
        target_fields = ("save_to", "engine_id", "edit", "shot", "at", "how", "keep_dialogue", "image", "name", "path", "tag")
        target = {key: given[key] for key in target_fields if key in given}
        key = fal_jobs.fingerprint(endpoint, arguments, turn.actor.tool, part, count, signed, target)
        jobs = fal_jobs.claim(self.store, turn.project_id, turn.turn_id, reference, key, count)
        turn.actor.fal_jobs.extend(jobs)
        return jobs

    @staticmethod
    def fal_alive(turn: Turn) -> bool:
        """Whether the person still wants the request. A worker's own deadline only ends its wait."""
        return turn.alive() or turn.timed_out

    @staticmethod
    def take_wait(turn: Turn, preset: CatalogPreset, seconds: float, resolution: str) -> float:
        """How long a take of `seconds` at `resolution` is waited for (`CatalogPreset.wait_seconds`), within the time the turn has left.

        A take that usually takes longer than the turn has left
        (`Turn.time_left`) is not started: the turn's end would cancel it
        unfinished, so the turn is better ended with the person told why,
        and their next message starts one with the time to make it. What it
        usually takes counts no further than `VIDEO_WAIT_CEILING`, the most
        any turn waits for it: a take expected to take longer than that (45 s
        at 1080p, by `CatalogPreset.expected_seconds`) gains nothing from
        another turn, so it is held to that wait alone.

        Raises:
            Refused: 409 for a take the turn has no time left to make.
        """
        left = turn.time_left()
        expected = preset.expected_seconds(seconds, resolution)
        if expected is not None and min(expected, VIDEO_WAIT_CEILING) > left:
            raise Refused(
                409,
                f"A {seconds:g} s take at {resolution} usually takes about {math.ceil(expected / 60)} minutes, more than this "
                "turn has left, so it was not started. End the turn telling the person their next message makes it.",
            )
        return min(preset.wait_seconds(seconds, resolution, VIDEO_SECONDS, VIDEO_WAIT_CEILING), left)

    def taken(
        self, turn: Turn, endpoint: str, arguments: dict[str, Any], count: int
    ) -> tuple[list[tuple[dict[str, Any], float | None]], list[Exception]]:
        """`count` takes of one input (`takes`), with one record of what they were sent, kept once any came back, as `submitted` keeps one."""
        record = self.recorded(turn, endpoint, arguments)
        generator = self.require_generator()
        if isinstance(generator, Fal) and getattr(turn.actor, "call_id", None):
            jobs = self.claim_fal(turn, endpoint, arguments, count)
            wait = min(AUDIO_WAIT_SECONDS, turn.time_left())
            with ThreadPoolExecutor(max_workers=count) as pool:
                running = [
                    pool.submit(job.run, generator, endpoint, arguments, lambda: self.fal_alive(turn), wait) for job in jobs
                ]
            runs, failed = [], []
            for index, (job, take) in enumerate(zip(jobs, running)):
                error = take.exception()
                if isinstance(error, Exception):
                    if job.state != "delivered":
                        failed.append(error)
                    continue
                suffix = f":fal-take:{index}" if count > 1 else ""
                reference = f"{turn.call_reference()}{suffix}"
                turn.actor.fal_references[reference] = f"{job.reference}{suffix}"
                turn.actor.fal_take_references.append(reference)
                runs.append(take.result())
            if not runs:
                raise failed[0] if failed else jobs[0].error()
        else:
            runs, failed = self.takes(generator, endpoint, arguments, count, turn.alive)
        if runs:
            self.kept_record(turn, record, runs[0][0] if len(runs) == 1 else None)
        return runs, failed

    def recorded(self, turn: Turn, endpoint: str, arguments: Any, catalog: bool = True) -> dict[str, Any] | None:
        """The record of a run about to go to fal (`made_with.record`), or nothing where it cannot be made, which is logged.

        The tool, what the agent gave it, and the URLs it signed are the call's
        on this thread (`Turn.actor`); a run outside a call is not recorded.
        An endpoint the tools do not name themselves is named as fal's catalog
        names it, as the catalog was read to settle the call (`catalog`);
        a catalog that cannot be read leaves the id.
        """
        if getattr(turn.actor, "signed", None) is None or not isinstance(arguments, dict):
            return None
        try:
            found = None
            if catalog and endpoint not in made_with.MAKERS:
                try:
                    found = self.require_generator().endpoint(endpoint)
                except Exception:
                    log.info("fal's catalog did not name %s for the record of its run", endpoint, exc_info=True)
            record = made_with.record(
                turn.actor.tool, endpoint, arguments, turn.actor.given or {}, dict(turn.actor.signed),
                found.name if found else None, found.category if found else None, turn.redact,
            )
            observed = media_outcomes.attempt(turn.actor.tool, turn.actor.given or {}, record)
            if observed is not None:
                turn.actor.media_attempt = observed
            return record
        except Exception:
            log.warning("the record of a run of %s could not be made", endpoint, exc_info=True)
            return None

    def kept_record(self, turn: Turn, record: dict[str, Any] | None, output: Any) -> None:
        """Keep a run's record once fal has answered, with the seed it answered with, and mark the call's files with it.

        A call that runs fal more than once (a shot made again, then its
        stems) marks its files with its first run's record. A record that
        cannot be kept is logged, and the call's files carry none.
        """
        call_id = getattr(turn.actor, "call_id", None)
        if record is None or not call_id:
            return
        seed = output.get("seed") if isinstance(output, dict) else None
        if isinstance(seed, int) and not isinstance(seed, bool):
            record = {**record, "seed_out": seed}
        jobs = getattr(turn.actor, "fal_jobs", ())
        linked = {}
        if getattr(turn.actor, "media_attempt", None) is not None and len(jobs) == 1:
            linked["media_job_id"] = jobs[0].row["id"]
        try:
            kept = self.sessions.keep_made_with(turn.project_id, turn.turn_id, call_id, record, **linked)
        except Exception:
            log.warning("the record of call %s of turn %s could not be kept", call_id, turn.turn_id, exc_info=True)
            return
        if getattr(turn.actor, "made_with", None) is None:
            turn.actor.made_with = kept

    def keep(
        self,
        turn: Turn,
        urls: list[str],
        target: dict[str, Any] | None,
        stem: str,
        left: list[str] | None = None,
        fetch: Callable[[str, int], tuple[bytes, str]] | None = None,
        silent: bool = False,
        board_pictures: int = 0,
        notes: list[str] | None = None,
    ) -> tuple[dict[str, Any] | None, list[dict[str, Any]], list[tuple[str, str, bytes]]]:
        """Store generated files in the library bucket: in the target entry where there is one, else beside the project.

        Returns the entry as changed, the files as the log keeps them under
        the call (each by its path and its picture's, which are signed when
        the log is read, `Sessions.shown_events`, and by the name the library
        calls it: the entry's, or the file's own beside the project), and the files themselves, each with a label
        and its kind, for `look` (`pictured`). The worker holds each file
        whole while it stores it, so none is fetched larger than any file it
        keeps may be (`Config.library_file_limit_bytes`): where `left` is
        given, such a file is named there and the rest are kept, and
        otherwise it fails the call. Files are fetched from fal's storage
        unless `fetch` says how (treg's results, `treg.Treg.download`).
        Each file carries the id of the record of what the call sent fal
        (`made_with`), where the call ran on fal and its record was kept
        (`submitted`).

        Storage keeps a file over its cap made smaller (`Sessions.fitted`).
        One it does not keep (`NotKept`) is named in `left` like a file too
        large to fetch, but where nothing of the call could be kept the call
        fails, in plain words and with no storage address (`unkept`): the
        generation is done, so it must not read as made, and a call that
        fails leaves its approved take unspent, and its finished fal job
        fetched again rather than made again by the same call repeated.

        A video's sound is noted (`note_sound`) but where `silent` says it was
        made with none for a reason that held: a clip cut to a recording is
        mute by itself, and the cut made of it is what is listened for.

        A video that opens on a board of `board_pictures` reference pictures
        (`generation.boarded`) is cut where the board ends before it is
        measured or stored (`board.trimmed`). `notes` is told where the board
        ran over, so the film is shorter than asked, and what a film that
        cannot be cut, which is kept as it came, opens on.

        Raises:
            Refused: 413 for a file over the limit, where no `left` is given; as `unkept` says.
        """
        fetch = fetch or self.require_generator().download
        limit = self.sessions.config.library_file_limit_bytes
        project = turn.project
        made = made_with_mark(turn)
        scene = getattr(turn.actor, "look_scene", None)
        if scene:
            made = {**made, looks.MADE_IN: scene, looks.KEY_MARK: getattr(turn.actor, "look_key", "")}
        kept: list[dict[str, Any]] = []
        files = []
        unstored: list[str] = []
        for place, url in enumerate(urls, start=1):
            try:
                data, content_type = fetch(url, limit)
            except (TooLarge, TregTooLarge) as large:
                said = f"{large} is larger than the {limit // MEGABYTE} MB a library file can be, so it was not kept"
                if left is None:
                    raise Refused(413, f"{said}.") from large
                left.append(said)
                continue
            except NotFetched as missed:
                if left is None:
                    raise Refused(502, f"{missed}, so it was not kept.") from missed
                left.append(f"{missed}, so it was not kept")
                continue
            if board_pictures and content_type.startswith("video/"):
                try:
                    data, over = board.trimmed(data, board_pictures)
                    if over >= 0.5 and notes is not None:
                        about = f"{round(over * 2) / 2:g}"
                        notes.append(
                            f"The film came about {about} second{'' if about == '1' else 's'} shorter than asked: the model "
                            "held its opening too long, and that part is cut. Say so in one short line."
                        )
                except board.Uncut as reason:
                    log.warning("A film's board could not be cut: %s", reason)
                    if notes is not None:
                        notes.append("The film could not be cut where it starts, so its first second shows the reference pictures.")
            files.append((f"{content_type.split('/')[0]} {place} of {len(urls)}", content_type.split("/")[0], data))
            extension = PurePosixPath(url.split("?")[0]).suffix[:6] or mimetypes.guess_extension(content_type) or ".bin"
            name = f"{stem}-{uuid.uuid4().hex[:6]}{extension}"
            kind = typed_kind(content_type)
            observed = getattr(turn.actor, "media_attempt", None) is not None and len(urls) == 1
            facts = {}
            if kind == "video" or kind == "audio" and (observed or target is not None):
                try:
                    facts = reading.facts(data, name, content_type, kind)
                except Exception:
                    log.warning("Generated media could not be measured", exc_info=True)
            sounds = {"sound": facts["sound"]} if "sound" in facts else {}
            if observed:
                turn.actor.media_duration = facts.get("seconds")
            try:
                if target is not None:
                    target = self.sessions.store_media(project, target, data, content_type, name, {**facts, **made})
                    newest = target["media"][0]
                    told = ("kind", "path", "thumb", "made_with", "sound")
                    kept.append({"name": target["name"], **{key: newest[key] for key in told if key in newest}})
                else:
                    fitted = self.sessions.fitted(data, content_type, name)
                    path = f"{project['user_id']}/{project['id']}/generations/{uuid.uuid4().hex[:12]}-{fitted.name}"
                    self.sessions.put_file(path, fitted)
                    item = {"kind": typed_kind(fitted.content_type), "path": path, "name": fitted.name, **sounds, **made}
                    kept.append(self.sessions.thumbnailed(item, fitted.data))
            except NotKept as missed:
                if left is None:
                    raise self.unkept(turn, [missed.message]) from None
                left.append(missed.message.rstrip("."))
                unstored.append(missed.message)
            else:
                if not silent:
                    self.note_sound(turn, kind, facts.get("sound"))
        if urls and not kept and unstored:
            raise self.unkept(turn, unstored)
        if target is not None:
            turn.event("library", {"asset": self.sessions.kept_asset(target)})
        turn.actor.made_files = files
        return target, kept, files

    @staticmethod
    def unkept(turn: Turn, why: list[str]) -> Refused:
        """The refusal of a call whose files were made and none of them kept, in plain words.

        It says the result exists and why storage did not keep it. Where the
        call ran as a durable fal job that holds its result, the same call
        made again fetches that result rather than making it again, so the
        agent is told to repeat it unchanged; elsewhere it is told the result
        is lost.
        """
        jobs = getattr(turn.actor, "fal_jobs", ())
        again = (
            " The finished result is still held: call the tool again with the same arguments, and it is fetched again, "
            "not made again."
            if jobs and all(job.state == "result" for job in jobs)
            else " It cannot be fetched again."
        )
        return NotKept(502, "It was made, but it could not be saved to the library. " + " ".join(why) + again)

    @staticmethod
    def take_answer(value: Any, card: dict[str, Any]) -> takes_module.Answer | None:
        """A take card's answer as a turn reads it (`takes.read_answer`), or nothing where it does not read as one."""
        try:
            return takes_module.read_answer(value, card)
        except takes_module.Invalid:
            return None

    @staticmethod
    def labeled(
        prompt: str, chosen: list[tuple[dict[str, Any], dict[str, Any], str]], names: str = REFERENCE_NAMES
    ) -> tuple[str, dict[str, list[str]]]:
        """A prompt with each reference's tag written as its place among its kind (`@Image1`), and the URLs in that order.

        The models name references only by position, in the form `names`
        gives, which is the model's (`generation.names_for`): `@Image1`, or
        `Image 1`. The entry's name is added after the prompt so the model
        also knows what each one is, or for a picture of a scene's look the
        line that says what to take from it, where the prompt does not say it
        yet (a take's own list does).
        """
        urls: dict[str, list[str]] = {"image": [], "video": [], "audio": []}
        labels: dict[str, str] = {}
        for row, item, url in chosen:
            urls[item["kind"]].append(url)
            labels.setdefault(row["tag"], reference_name(names, item["kind"], len(urls[item["kind"]])))
        text = replace_tags(prompt, labels)
        if chosen:
            numbered = dict.fromkeys(("image", "video", "audio"), 0)
            lines = []
            for row, item, _ in chosen:
                numbered[item["kind"]] += 1
                label = reference_name(names, item["kind"], numbered[item["kind"]])
                line = row.get("look_line")
                lines.append(f"{label}: {line}" if line and line not in prompt else f"{labels[row['tag']]} is {row['name']}.")
            text += "\n\n" + " ".join(lines)
        return text, urls

    @staticmethod
    def costed(summary: str, credits: float | None) -> str:
        """A spending tool's line for the page, ending with what it cost the person (`about 14 credits`) where that is known."""
        return summary + ("" if credits is None else f", {credits_said(credits)}")

    @classmethod
    def generated(
        cls,
        noun: str,
        endpoint: str,
        media: list[dict[str, Any]],
        target: dict[str, Any] | None,
        seed: Any,
        credits: float | None,
        looked: tuple[list[dict[str, Any]], dict[str, str]] | None,
        told: list[str] | None = None,
    ) -> Result:
        """What a generation tool gives back: where the results went, for the model, and a line for the page.

        `credits` is what the generation cost the person (`Turn.charged`),
        which only the page line says, in credits and never in dollars: a
        model told what each step costs sizes the work to it, so the model's
        facts carry no money (`tool_credits` answers when the person asks).

        `looked` is what `pictured` made of the results where the model asked
        to look: the pictures, which lead the result, and why any is missing.
        `told` are lines the model reads beside the facts: that an endpoint's
        sibling ran in its place, or what of its answer was not kept.
        """
        made = f"{len(media)} {noun}{'s' if len(media) != 1 else ''}"
        if target is None:
            kept = "Not saved to the library; generate again with save_to to keep a result."
        else:
            kept = f"Saved to {target['tag'] or target['name']} ({target['section']}) as its newest media."
        facts = {"model": endpoint, "saved_to": target and (target["tag"] or target["name"]), "seed": seed, **sounds_of(media)}
        summary = made + (f" saved to {target['tag'] or target['name']}" if target else "")
        pictures, missing = looked or ([], {})
        if looked is not None:
            facts["look"] = "The pictures above are yours to judge by, each after the line that names it."
            if missing:
                facts["no_picture"] = missing
        text = f"Generated {made}. {kept} The person sees the results in the conversation.\n{json.dumps(facts)}"
        text += "".join(f"\n{line}" for line in told or ())
        return Result([*pictures, {"type": "text", "text": text}] if pictures else text, cls.costed(summary, credits), media=media)

    def endpoint_call(
        self,
        turn: Turn,
        made: str,
        model: str,
        presets: str,
        prompt: str,
        references: list[str],
        kinds: tuple[str, ...],
        given: dict[str, Any],
        extra: dict[str, Any] | None,
        preset: CatalogPreset | None = None,
        stand_ins: dict[str, dict[str, Any]] | None = None,
    ) -> tuple[str, dict[str, Any], list[str], list[tuple[dict[str, Any], dict[str, Any], str]]]:
        """What a generation tool's call of a fal endpoint sends: the endpoint, its input, what to tell the model, the references.

        The references are the library's as a preset's are (`references`,
        `labeled`), so they reach the endpoint in their order and the prompt
        names them by position, in the form the endpoint's model entry gives
        (`names_for`); the endpoint is the one `fitted` finds for them, and
        each argument goes to its field (`endpoint_input`). A preset that is
        an endpoint of the catalog (`preset`) names its endpoint by whether
        references are given, sets its defaults where the call leaves them
        out, holds its references to its limits (`reference_refusal`), and
        sends no aspect ratio beside a picture its video opens on.
        All of it is settled before anything is spent. The references come
        back as `references` gives them, each entry, its media, and its link,
        a tag in `stand_ins` sending its stand-in's.

        Raises:
            Refused: 400 for a model that is neither a preset nor an endpoint fal runs for this tool, an input
                that does not fit it, or references past a preset's limits, 503 where fal's catalog cannot be
                read; and as `references` does.
        """
        generator = self.require_generator()
        with fal_refusals():
            if preset is None and not is_endpoint(model):
                raise Unfit(
                    f"model is {presets}, or a fal endpoint id like openai/gpt-image-2.5/flare/edit; {model!r} is "
                    f"neither. fal's closest: {closest(generator, model, MADE_CATEGORIES[made])}."
                )
            chosen = self.references(turn, references, kinds, stand_ins)
            wanted = model
            if preset is not None:
                refused = reference_refusal(
                    preset, model, ((row["tag"], item["kind"], item.get("seconds"), item.get("size")) for row, item, _ in chosen)
                )
                if refused:
                    raise Unfit(refused)
                wanted = preset.endpoint(bool(chosen))
                given = {**given, **{role: value for role, value in preset.defaults.items() if given.get(role) is None}}
                if preset.opens and chosen:
                    given["aspect_ratio"] = "auto"
            endpoint, schema, swapped = fitted(generator, wanted, made, {item["kind"] for _, item, _ in chosen})
            if swapped and any(item.get("guide_revision") for _, item, _ in chosen):
                raise Unfit(f"{wanted} no longer accepts these guide references. Check its live schema before choosing a model.")
            text, urls = self.labeled(prompt, chosen, names_for(endpoint.id))
            arguments = endpoint_input(schema, text, urls, given, extra)
        return endpoint.id, arguments, [swapped] if swapped else [], chosen

    def fetched(self, output: Any, sent: list[str], made: str | None) -> tuple[list[Made], list[str]]:
        """The files of an endpoint's answer to keep, and what of it is not kept, with why.

        A file on a host that is not fal's is never fetched (`fal_url`). A
        generation tool keeps the files of the kind it makes, where the
        answer holds any, and every file otherwise, saying so where it holds
        none; `fal_run` (no `made`) keeps every file.
        """
        files = output_files(output, sent)
        left = [f"{one.where}: at {urlsplit(one.url).hostname or 'an address inline'}, not fal's, so not fetched" for one in files if not fal_url(one.url)]
        files = [one for one in files if fal_url(one.url)]
        if made is not None:
            files = [one for one in files if one.kind == made] or files
        if made is not None and not files:
            left.append(f"fal's answer held no file: {json.dumps(file_free(without_draft(output), sent))[:OUTPUT_LIMIT // 10]}")
        return files, left

    def endpoint_generated(
        self,
        turn: Turn,
        made: str,
        endpoint: str,
        runs: list[tuple[dict[str, Any], float | None]],
        sent: list[str],
        target: dict[str, Any] | None,
        told: list[str],
        looks: bool,
        known: dict[str, float],
        noun: str | None = None,
        billed_as: Callable[[dict[str, float]], dict[str, float]] | None = None,
        silent: bool = False,
        board_pictures: int = 0,
    ) -> Result:
        """What a generation tool gives back for an endpoint's runs, each its answer and its billed units: their files kept as a preset's are, and their charge.

        The cost of each call is what fal billed for it (`call_cost`), else
        what its answer says it made (`made_units`) with what the call knew
        beside it (`known`: a sound's characters, the length it asked for),
        as the endpoint bills those (`billed_as`, where it bills more than it
        makes: Happy Wan's reference videos); the sum is charged under
        the item of what the tool makes (`MADE_ITEMS`). `silent` and
        `board_pictures` are `keep`'s.
        """
        generator = self.require_generator()
        outputs = [output for output, _ in runs]
        kept: list[list[Made]] = []
        for output in outputs:
            files, left = self.fetched(output, sent, made)
            kept.append(files)
            told = [*told, *left]
        counted = [{**known, **made_units(output, files)} for output, files in zip(outputs, kept)]
        costs = [
            call_cost(generator, endpoint, billed, billed_as(units) if billed_as else units)
            for (_, billed), units in zip(runs, counted)
        ]
        cost = round(sum(costs), 6) if all(one is not None for one in costs) else None
        totals: dict[str, float] = {}
        for units in counted:
            for unit, count in units.items():
                totals[unit] = totals.get(unit, 0.0) + float(count)
        references = getattr(turn.actor, "fal_take_references", [])
        if references:
            credits = None
            for reference, one, units in zip(references, costs, counted):
                credits = added(credits, turn.charged(MADE_ITEMS[made], one, reference, endpoint=endpoint, units=units))
        else:
            credits = turn.charged(MADE_ITEMS[made], cost, endpoint=endpoint, units=totals)
        stem = ((target or {}).get("tag") or noun or made).replace(" ", "-").lstrip("@")
        target, media, pictures = self.keep(
            turn, [one.url for files in kept for one in files], target, stem, told, silent=silent,
            board_pictures=board_pictures, notes=told,
        )
        seeds = [output["seed"] for output in outputs if isinstance(output, dict) and output.get("seed") is not None]
        seed = seeds[0] if len(seeds) == 1 else seeds or None
        return self.generated(noun or made, endpoint, media, target, seed, credits, self.pictured(pictures) if looks else None, told)

    def tool_generate_image(
        self,
        turn: Turn,
        prompt: str,
        references: list[str] | None = None,
        aspect_ratio: str = "auto",
        count: int = 1,
        model: str | None = None,
        input: dict[str, Any] | None = None,
        save_to: dict[str, Any] | None = None,
        look: bool = False,
        resolution: str | None = None,
        scene: str | None = None,
    ) -> Result:
        """Generate images on a preset (`image_arguments`), on one that is an endpoint of fal's catalog, or on any fal endpoint that makes them (`endpoint_call`).

        A preset named as it was called before (`preset_named`) runs as the
        one it is called now, since an earlier project's conversation still
        shows the agent calls that name it. A call that names no model is made
        with the person's image model or what takes what it gives
        (`media_models.settle`), and the answer says why where that is another.
        Where the operator switched quick pictures off (`draft_pictures`), a
        film project's call of that kind that asks for `1K` is made at the
        model's usual size.

        `scene` names the scene whose look the picture is made in (`call_look`):
        the look's sentences end the prompt, its pictures follow the call's own
        references where the model has room for them, and what comes back is
        measured against it (`look_checked`).

        Raises:
            Refused: 400 for more references than a preset takes, a resolution it does not make, or an `input`
                given with one built here; and as `call_look`, `endpoint_call`, and `save_target` do.
        """
        generator = self.require_generator()
        in_look, sent, _ = self.call_look(turn, scene, references or [])
        prompt = looks.said_in(prompt, in_look)
        line = None
        if model is None:
            if resolution == "1K" and not turn.controls.holds("draft_pictures") and (turn.developing or self.cinematic(turn)):
                resolution = None
            need = media_models.Need(
                "image", shape=None if aspect_ratio == "auto" else aspect_ratio, resolution=resolution,
                pictures=len(set(references or [])) + len(sent),
            )
            with fal_refusals():
                settled = media_models.settle(generator, str(turn.settings.get(media_models.SETTINGS["image"]) or ""), need)
            model, line = settled.offer.id, settled.line or None
            resolution = settled.resolution if resolution else None
        model = preset_named(model)
        if model not in IMAGE_MODELS:
            given = {"count": count, "aspect_ratio": aspect_ratio, "resolution": resolution}
            endpoint, arguments, told, chosen = self.with_look_pictures(turn, sent, references or [], lambda: self.endpoint_call(
                turn, "image", model, "nano-banana-2, best, quick, or storyboard", prompt, references or [], ("image",), given, input,
                IMAGE_PRESETS.get(model),
            ))
            priced_first(generator, endpoint)
            self.reserve(turn, endpoint, "image", asked_units(arguments, "image"))
            target = self.save_target(turn, save_to)
            ran = self.submitted(turn, endpoint, arguments, IMAGE_SECONDS)
            result = self.endpoint_generated(turn, "image", endpoint, [ran], [url for _, _, url in chosen], target, told, look, {})
            result = self.noted(self.look_checked(turn, in_look, result), line)
            return self.noted(result, self.style_reminder(turn, references or [], save_to))
        if input:
            raise Refused(400, "input is for a fal endpoint id in model; a preset takes the arguments above.")
        if len(references or []) > IMAGE_REFERENCES[model]:
            raise Refused(400, f"That model takes at most {IMAGE_REFERENCES[model]} references.")
        if model == "quick" and resolution:
            raise Refused(400, "The quick model takes no resolution: its size follows the aspect ratio, so leave resolution out.")
        if resolution and resolution.upper() not in IMAGE_RESOLUTIONS:
            raise Refused(400, f"The {model} model makes {', '.join(IMAGE_RESOLUTIONS)}; storyboard also makes 8K.")
        turn.actor.look_pictures = sent[: IMAGE_REFERENCES[model] - len(references or [])]
        chosen = self.references(turn, references or [], ("image",))
        text, urls = self.labeled(prompt, chosen)
        endpoint, arguments = image_arguments(model, text, urls["image"], aspect_ratio, count, (resolution or IMAGE_RESOLUTION).upper())
        priced_first(generator, endpoint)
        self.reserve(turn, endpoint, "image", {"image": float(count), "unit": float(count)})
        target = self.save_target(turn, save_to)
        output, billed = self.submitted(turn, endpoint, arguments, IMAGE_SECONDS)
        made = len(output.get("images") or [])
        made_now = {"image": float(made), "unit": float(made)}
        credits = turn.charged("images", call_cost(generator, endpoint, billed, made_now), endpoint=endpoint, units=made_now)
        stem = ((target or {}).get("tag") or "image").lstrip("@")
        target, media, files = self.keep(turn, [image["url"] for image in output["images"]], target, stem)
        result = self.generated("image", endpoint, media, target, output.get("seed"), credits, self.pictured(files) if look else None)
        result = self.noted(self.look_checked(turn, in_look, result), line)
        return self.noted(result, self.style_reminder(turn, references or [], save_to))

    def style_reminder(self, turn: Turn, references: list[str], save_to: dict[str, Any] | None) -> str | None:
        """The line that ends an image's result where the project's style picture was left out of its references.

        A picture of a production fits the film it is for only with a double
        reference to its art style: the style picture (`media_route.STYLE_TAG`)
        attached and its look said in the prompt. The agent is reminded after
        the image is made, never refused, and nothing is attached for it, so
        what is generated and charged is the call's own. No line is due where
        the style picture is among the references or is the entry being saved,
        or where the project has no entry so tagged, which one count of the
        library tells without reading a row. The count only advises: where it
        fails, that is logged and the result goes without the line.
        """
        style = media_route.STYLE_TAG
        if style in {normal_tag(tag) for tag in references} or normal_tag((save_to or {}).get("tag")) == style:
            return None
        try:
            held = self.store.count("assets", project_id=f"eq.{turn.project_id}", tag=f"eq.{style}")
        except Exception:
            log.warning("Whether the project has a style picture could not be read", exc_info=True)
            return None
        if not held:
            return None
        return (f"This project's style picture is {style} and it was not among the references: attach it and say the "
                "look in the prompt so the picture matches the film.")

    @staticmethod
    def noted(result: Result, line: str | None) -> Result:
        """A tool's result with `line` ending the text the model reads, where there is a line; its pictures and page line as they were."""
        if line is None:
            return result
        if isinstance(result.content, str):
            return replace(result, content=f"{result.content}\n{line}")
        *pictures, words = result.content
        return replace(result, content=[*pictures, {**words, "text": f"{words['text']}\n{line}"}])

    def tool_generate_audio(
        self,
        turn: Turn,
        prompt: str,
        kind: str,
        lyrics: str | None = None,
        instrumental: bool = False,
        voice: str | None = None,
        style: str | None = None,
        seconds: float | None = None,
        count: int = 1,
        model: str | None = None,
        input: dict[str, Any] | None = None,
        save_to: dict[str, Any] | None = None,
    ) -> Result:
        """Generate a song or an instrumental, a sound effect, or a spoken line, and show each take with a player.

        Without a `model`, the kind's own model makes it, and what the kind
        does not take is refused, in words the model can act on, before
        anything is paid for. With an endpoint id, each argument goes to the
        endpoint's field for it (`endpoint_call`), and its schema is what
        refuses. The takes are that many calls, run at once (`takes`); the
        ones that came back are kept and shown, and one that did not is told
        with why. A spoken line in a voice that is not a stock one is in the
        person's own voice, spoken at Fish Audio (`voices.speak`).

        Raises:
            Refused: 400 for a piece of music that is given neither lyrics nor `instrumental` or both, for
                what belongs to another kind, a description or a length its model does not take, or an
                `input` without an endpoint; and as `endpoint_call`, `save_target`, `require_generator`, and
                `voices.speak` do.
        """
        if kind == "speech" and not voices.is_stock(voice):
            if model is not None or input:
                raise Refused(400, "The person's own voice speaks on its own model: leave model and input out.")
            if seconds is not None or lyrics or instrumental:
                raise Refused(400, "A spoken line is its words alone: leave seconds, lyrics, and instrumental out.")
            said = voices.speak(self, turn, prompt, str(voice), style, count, save_to)
            return Result(said.content, said.summary, media=said.media)
        if kind not in AUDIO_KINDS:
            raise Refused(400, f"kind is one of {', '.join(AUDIO_KINDS)}; loop and song are models of kind music.")
        generator = self.require_generator()
        noun = INSTRUMENTAL_NOUN if instrumental else AUDIO_NOUNS[kind]
        named = model if model in AUDIO_MODELS and model not in AUDIO_KINDS else None
        if named:
            noun = INSTRUMENTAL_NOUN if named == "song" and instrumental else AUDIO_NOUNS[named]
        if model is not None and not named:
            given = {"lyrics": lyrics, "instrumental": instrumental, "voice": voice, "style": style, "duration_seconds": seconds}
            endpoint, arguments, told, _ = self.endpoint_call(turn, "audio", model, "left out for the kind's own", prompt, [], (), given, input)
            priced_first(generator, endpoint)
            known = {"1000 character": len(prompt) / 1000, **({"second": float(seconds), "minute": seconds / 60} if seconds else {})}
            self.reserve_takes(turn, generator, endpoint, known, count)
            target = self.save_target(turn, save_to)
            runs, failed = self.taken(turn, endpoint, arguments, count)
            result = self.endpoint_generated(turn, "audio", endpoint, runs, [], target, told, False, known, noun)
            return self.with_failed_takes(result, failed, count)
        if input:
            raise Refused(400, "input is for a fal endpoint id in model; the kind's own model takes the arguments above.")
        sung = bool(lyrics and lyrics.strip())
        if named:
            if kind != "music":
                raise Refused(400, f"The model {named} makes music: give kind music.")
            if style:
                raise Refused(400, "style is for kind speech. Say how the music sounds in prompt.")
            if named == "loop" and (sung or voice):
                raise Refused(400, "A loop is instrumental: leave lyrics and voice out, or give model song to have it sung.")
            if named == "song" and seconds is not None:
                raise Refused(400, "A song sets its own length: leave seconds out, and write more or fewer lines.")
            if named == "song":
                if sung == bool(instrumental):
                    raise Refused(400, "A song is sung or it is instrumental: give lyrics or instrumental: true, and not both.")
                if voice and not sung:
                    raise Refused(400, "voice is who sings: leave it out of an instrumental.")
                if voice and voice.lower() not in SINGERS:
                    raise Refused(400, "For a song, voice is man or woman.")
                voice = SINGERS[voice.lower()] if voice else None
            kind = named
        if kind == "music" and sung == bool(instrumental):
            raise Refused(
                400,
                "A piece of music is sung or it is instrumental: give lyrics, each structure tag such as [verse] or "
                "[chorus] on a line of its own, or instrumental: true, and not both.",
            )
        if kind not in ("music", "song", "loop") and (sung or instrumental):
            raise Refused(400, "lyrics and instrumental are for kind music.")
        if kind not in ("speech", "song") and (voice or style):
            raise Refused(400, f"voice and style are for kind speech. Say how a {AUDIO_NOUNS[kind]} sounds in prompt.")
        if kind == "speech" and seconds is not None:
            raise Refused(400, "A spoken line is as long as its words: leave seconds out, and set the pace in style.")
        if kind == "sound" and len(prompt) > SOUND_PROMPT_CHARACTERS:
            raise Refused(400, f"A sound's description is at most {SOUND_PROMPT_CHARACTERS} characters; this one is {len(prompt)}.")
        if seconds is not None and not AUDIO_SECONDS[kind][0] <= seconds <= AUDIO_SECONDS[kind][1]:
            raise Refused(400, f"seconds is from {AUDIO_SECONDS[kind][0]:g} to {AUDIO_SECONDS[kind][1]:g} for kind {kind}.")
        endpoint, arguments = audio_arguments(kind, prompt, lyrics if sung else None, voice, style, seconds)
        priced_first(generator, endpoint)
        self.reserve_takes(turn, generator, endpoint, audio_units(kind, prompt, seconds), count)
        target = self.save_target(turn, save_to)
        runs, failed = self.taken(turn, endpoint, arguments, count)
        outputs = [output for output, _ in runs]
        costs = [call_cost(generator, endpoint, billed, audio_units(kind, prompt, output.get("duration") or seconds)) for output, billed in runs]
        references = getattr(turn.actor, "fal_take_references", [])
        if references:
            credits = None
            for reference, cost in zip(references, costs):
                credits = added(credits, turn.charged("sound", cost, reference))
        else:
            credits = turn.charged("sound", round(sum(costs), 6) if all(one is not None for one in costs) else None)
        stem = ((target or {}).get("tag") or noun.replace(" ", "-")).lstrip("@")
        target, media, _ = self.keep(turn, [output["audio"]["url"] for output in outputs], target, stem)
        if turn.actor.media_duration is None:
            lengths = (output.get("duration") for output in outputs)
            turn.actor.media_duration = next((length for length in lengths if isinstance(length, (int, float))), None)
        seeds = [output["seed"] for output in outputs if output.get("seed") is not None]
        seed = seeds[0] if len(seeds) == 1 else seeds or None
        result = self.generated(noun, endpoint, media, target, seed, credits, None)
        return self.with_failed_takes(result, failed, count)

    @staticmethod
    def with_failed_takes(result: Result, failed: list[Exception], count: int) -> Result:
        """A sound's result with the takes that did not come back told, where any did not."""
        if not failed:
            return result
        told = f"{len(failed)} of {count} takes did not come back, and nothing was kept of them: {failed[0]}"
        recovery = [one.recovery for one in failed if isinstance(one, QueueError)]
        if recovery:
            told += f"\n{json.dumps({'recovery': recovery})}"
        return Result(
            f"{result.content}\n{told}", f"{result.summary}; {len(failed)} failed", media=result.media,
            record={**result.record, **({"recovery": recovery} if recovery else {})},
        )

    def reserve_takes(self, turn: Turn, generator: Generator, endpoint: str, units: dict[str, float], count: int) -> None:
        """Hold each durable batch member under its own eventual settlement reference."""
        if count == 1 or not isinstance(generator, Fal) or not getattr(turn.actor, "call_id", None):
            self.reserve(turn, endpoint, "audio", units, count)
            return
        for index in range(count):
            self.reserve(turn, endpoint, "audio", units, reference=f"{turn.call_reference()}:fal-take:{index}")

    def tool_voice_clone(
        self,
        turn: Turn,
        name: str,
        samples: list[str],
        script: list[str] | None = None,
        confirmed: bool = False,
        language: str | None = None,
    ) -> Result:
        """Learn the person's own voice from their recordings (`voices.clone`), only ever on their own word.

        A voice is never made on an answer the page may have sent by itself
        at a countdown's end (`made_on_default`): the call is sent back
        (`VOICE_ON_DEFAULT`) to ask again with no recommendation, which waits
        for the person, so the next answer is theirs.

        Raises:
            Refused: 409 after an answer a countdown could have sent; and as `voices.clone` does.
        """
        if self.made_on_default(turn):
            raise Refused(409, VOICE_ON_DEFAULT)
        said = voices.clone(self, turn, name, samples, script, confirmed, language)
        return Result(said.content, said.summary, media=said.media)

    def tool_voice_delete(self, turn: Turn, voice: str) -> Result:
        """Delete one of the person's own voices, at the provider and in the library (`voices.delete`)."""
        said = voices.delete(self, turn, voice)
        return Result(said.content, said.summary)

    def in_credits(self, item: str, cost_usd: float | None) -> float | None:
        """What a cost to Moody would cost the person, in credits (`Sessions.price`), or nothing where the cost is not known."""
        return None if cost_usd is None else self.sessions.price(item, cost_usd)

    @staticmethod
    def listed_endpoint(endpoint: Endpoint) -> dict[str, Any]:
        """An endpoint of fal's catalog as the fal tools give it: its id, name, category, line, status, and tool."""
        listed: dict[str, Any] = {
            "endpoint": endpoint.id,
            "name": endpoint.name,
            "category": endpoint.category,
            "description": endpoint.description,
            "status": endpoint.status,
            "tool": CATEGORY_TOOLS.get(endpoint.category, merged.said("fal_run")),
        }
        if endpoint.retires:
            listed["retires"] = endpoint.retires
        return listed

    def fal_input(
        self, turn: Turn, endpoint: str, input: dict[str, Any], references: dict[str, list[str]] | None
    ) -> tuple[Endpoint, dict[str, Any], list[str]]:
        """What a call of any endpoint of fal's catalog sends, all settled before anything is spent: the endpoint, its input, and the URLs of the library files in it.

        The endpoint must be the catalog's, active, and one a call here can
        give what it needs (`runnable`). Each referenced field is given each
        tag's newest media of the kind it takes (`FIELD_MEDIA`, any media for
        a field of another kind), signed as a generation's references are
        (`file_fields`), and the whole input is held to the schema
        (`checked`). An endpoint fal gives no price for is not run
        (`priced_first`). The call then reserves what its whole input asks
        for (`generation.asked_units`, `reserve`), its perk room held before
        anything is kept or run, so a balance that cannot pay it refuses it
        here. `fal_run`, `game_character`, and `game_prop` settle their call
        here and run it with `fal_ran`, so they reach fal one way.

        Raises:
            Refused: 400 for an endpoint fal does not run or an input that does not fit it, 503 where fal's
                catalog cannot be read or gives no price, 402 as `reserve` refuses; and as `references` and
                `require_generator` do.
        """
        generator = self.require_generator()
        with fal_refusals():
            found, schema = runnable(generator, endpoint)
        arguments, sent = self.fal_payload(turn, schema, input, references or {})
        priced_first(generator, found.id)
        self.reserve(turn, found.id, fal_item(found.category), asked_units(arguments, found.category.rsplit("-to-", 1)[-1]))
        return found, arguments, sent

    def fal_payload(
        self, turn: Turn, schema: Schema, input: dict[str, Any], references: dict[str, list[str]],
    ) -> tuple[dict[str, Any], list[str]]:
        """Place project references by field and check the full provider payload without reserving credits."""
        with fal_refusals():
            fields = file_fields(schema, references, input)
        placed: dict[str, Any] = {}
        sent: list[str] = []
        for name, taking in fields.items():
            urls = [url for _, _, url in self.references(turn, references[name], FIELD_MEDIA.get(taking.takes or "", ANY_MEDIA))]
            placed[name] = urls if taking.many else urls[0]
            sent += urls
        with fal_refusals():
            arguments = checked(schema, {**input, **placed})
        return arguments, sent

    def fal_ran(
        self, turn: Turn, found: Endpoint, arguments: dict[str, Any], sent: list[str]
    ) -> tuple[Any, list[Made], list[str], float | None]:
        """Run a call `fal_input` settled, and charge the person for it: fal's answer, its files, what of it is not kept and why, and the credits.

        It runs on fal's queue as a generation does, so a stopped turn cancels
        it, for `RUN_SECONDS` at most. What fal billed for it (`call_cost`),
        else what its answer says it made with what its input asked for where
        the answer does not say (`generation.asked_units`), is
        charged under the item of what the endpoint makes (`fal_item`) as
        soon as it answers, before any of its files is kept. Every file of the
        answer on fal's own hosts is offered (`fetched`); which of them is
        kept is the caller's.

        Raises:
            GenerationStopped: The turn was stopped; fal's request was canceled and nothing was charged.
            RuntimeError: as `Fal.run` does.
        """
        generator = self.require_generator()
        output, billed = self.submitted(turn, found.id, arguments, RUN_SECONDS)
        files, left = self.fetched(output, sent, None)
        counted = {**asked_units(arguments, found.category.rsplit("-to-", 1)[-1]), **made_units(output, files)}
        credits = turn.charged(fal_item(found.category), call_cost(generator, found.id, billed, counted), endpoint=found.id, units=counted)
        return output, files, left, credits

    def tool_fal_run(
        self,
        turn: Turn,
        endpoint: str,
        input: dict[str, Any],
        references: dict[str, list[str]] | None = None,
        save_to: dict[str, Any] | None = None,
    ) -> Result:
        """Run any endpoint of fal's catalog, keep every file it makes in the library, and give back what else it answered.

        The call is settled (`fal_input`), then the entry `save_to` names is
        found, and only then is it run and charged (`fal_ran`), so a wrong
        input or entry costs nothing.

        An endpoint that makes video is refused where the person approves
        videos first (`asks_before_video`): it runs as `generate_video`'s
        model, from an approved take, and the refusal names the preset that
        runs the endpoint where one does, so the take is made by the preset's
        rules and settings.

        Raises:
            Refused: 409 for a video endpoint where the person asks first; as `fal_input`, `save_target`, and
                `require_generator` do.
        """
        found, arguments, sent = self.fal_input(turn, endpoint, input, references)
        if fal_item(found.category) == "videos":
            if self.asks_before_video(turn):
                preset = made_with.PRESETS["generate_video"].get(found.id, found.id)
                raise Refused(409, f"{TAKE_FIRST} A video endpoint runs as generate_video's model, so give the take model {preset}.")
            self.sessions.paid_needed(turn.user)
        return self.fal_result(turn, found, arguments, sent, save_to)

    def fal_result(
        self, turn: Turn, found: Endpoint, arguments: dict[str, Any], sent: list[str], save_to: dict[str, Any] | None,
    ) -> Result:
        """Run a reserved call, charge for the provider's work, and keep the resulting media.

        An endpoint that answers in words has the project marked as having
        taken in outside content before it runs (`Turn.took_in`), so a mark
        that cannot be written costs nothing and reads nothing.

        Raises:
            Unmarked: The project's mark could not be written.
        """
        target = self.save_target(turn, save_to)
        if answers_in_words(found.category):
            turn.took_in(found.id)
        output, files, left, credits = self.fal_ran(turn, found, arguments, sent)
        stem = ((target or {}).get("tag") or found.id.rsplit("/", 1)[-1]).lstrip("@")
        pictures, notes = boarded(found.id, arguments), []
        target, media, _ = self.keep(turn, [one.url for one in files], target, stem, left, board_pictures=pictures, notes=notes)
        if target is None:
            kept = "Not saved to the library; run it again with save_to to keep a result."
        else:
            kept = f"Saved to {target['tag'] or target['name']} ({target['section']}) as its newest media."
        facts = {
            "model": found.id,
            "saved_to": target and (target["tag"] or target["name"]),
            "kept": [item["kind"] for item in media],
            **sounds_of(media),
            "not_kept": left,
            "answer": file_free(without_draft(output), sent),
            **({"note": " ".join(notes)} if notes else {}),
        }
        made = f"{len(media)} file{'s' if len(media) != 1 else ''}"
        text = f"Ran {found.id}: {made}. {kept} The person sees the files in the conversation.\n{json.dumps(facts)}"
        summary = f"{made} from {media_models.name_of(found.id)}" + (f" saved to {target['tag'] or target['name']}" if target else "")
        result = Result(text[:OUTPUT_LIMIT], self.costed(summary, credits), media=media)
        result = self.noted_draft(result, found.id, arguments, output, target, pictures)
        return self.handed_over(result) if "draft" in result.record else result

    @staticmethod
    def takes(
        generator: Generator, endpoint: str, arguments: dict[str, Any], count: int, alive: Callable[[], bool]
    ) -> tuple[list[tuple[dict[str, Any], float | None]], list[Exception]]:
        """Run `count` generations of one input at once: fal's results with the units it billed each, and why any take did not come back.

        Each call of a sound model makes one file, so several takes are
        several calls, and waiting for them one after another would multiply
        the wait. A take that fails does not fail the ones that came back,
        which are paid for.

        Raises:
            GenerationStopped: The turn was stopped; every take was canceled.
            Exception: What the first take raised, where none came back.
        """
        with ThreadPoolExecutor(max_workers=count) as pool:
            running = [pool.submit(generator.run, endpoint, arguments, alive, AUDIO_WAIT_SECONDS) for _ in range(count)]
        outputs, failed = [], []
        for take in running:
            error = take.exception()
            if isinstance(error, GenerationStopped):
                raise error
            if error is None:
                outputs.append(take.result())
            elif isinstance(error, Exception):
                failed.append(error)
            else:
                raise error
        if not outputs:
            raise failed[0]
        return outputs, failed
