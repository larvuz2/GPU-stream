# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Edits of media already made: media edits, stem separation, shot redos, and dialogue repair."""

from __future__ import annotations

import hashlib
import json
import math
import mimetypes
import re
import shlex
import uuid
from pathlib import PurePosixPath
from typing import TYPE_CHECKING

from fal_queue import QueueError
from generation import asked_units, call_cost, VIDEO_PRESETS, CatalogUnreachable, GenerationStopped, Unfit, checked, fal_url, names_for, reference_name, runnable
import media_edit
import movie
import timeline
from service import LIBRARY_BUCKET, SIGNED_URL_SECONDS, WORKSPACE as WORKSPACE_ID, Refused, media_kind as typed_kind, safe_name, fal_item
from agent_base import (
    MADE_ITEMS, OUTPUT_LIMIT, REDOING_LOCK, RUN_SECONDS, TAKE_FIRST, Result, TurnStopped, added, fal_refusals, folder_path, library_reference, log, priced_first, project_folder, readable_size,
)
from agent_tools import EXEC_SECONDS

if TYPE_CHECKING:
    from typing import Any
    from generation import Endpoint, Generator
    from agent_base import Turn

# What a song is separated into by its players, and the endpoint and model that do it
INSTRUMENT_STEMS = ("vocals", "drums", "bass", "other")
INSTRUMENTS_ENDPOINT = "fal-ai/demucs"
INSTRUMENTS_MODEL = "htdemucs_ft"
# Where a movie tool keeps a sound taken out and the files fetched for it until they are used: outside the project's folder
MOVIE_SCRATCH = "/tmp/moody-movie"
# The folder of the project's storage that files of a machine go through to reach fal, for one call (`Agent.sent_to_fal`)
SENT = "sent"
# The shots of an edit being made again in this process, by project, edit, and shot (`Agent.tool_shot_redo`)
REDOING: set[tuple[str, str, str]] = set()


def fal_file(given: Any) -> str | None:
    """The URL of a file in a fal answer (`{"url": ...}`), where it is on fal's own hosts (`fal_url`); nothing otherwise."""
    url = given.get("url") if isinstance(given, dict) else None
    return url if isinstance(url, str) and fal_url(url) else None


class EditingTools:
    """Changes to media already made: edits, stems, shot redos, and dialogue."""

    def tool_media_edit(
        self,
        turn: Turn,
        operation: str,
        media: dict[str, str | list[str]],
        prompt: str | None = None,
        input: dict[str, Any] | None = None,
        endpoint: str | None = None,
        preflight: bool = False,
        confirmed: bool = False,
        save_to: dict[str, Any] | None = None,
        take: str | None = None,
    ) -> Result:
        """Validate a specialized edit and run its selected FAL endpoint through the ordinary spending path.

        An edit that makes a video waits for a take the person approved, as
        `tool_generate_video` does: with `take`, the approved prompt is sent
        in place of `prompt` and the `tool_end` records the take and the
        approval it used; without it, where the person asks first, it is
        refused before anything is spent, a preflight excepted. A video it
        made is handed over as `tool_generate_video`'s is (`TAKE_MADE`).

        Raises:
            Refused: 409 for a video without an approved take where the person asks first, and as
                `approved_take` does.
        """
        approval = self.approved_take(turn, take) if take is not None else None
        if approval is not None:
            prompt = approval["prompt"]
        try:
            requested = media_edit.request(operation, media, prompt, input, endpoint)
            if not isinstance(preflight, bool) or not isinstance(confirmed, bool):
                raise media_edit.EditError("invalid_settings", "preflight and confirmed take boolean values.")
            needs_consent = requested.operation.consent and (not confirmed or self.made_on_default(turn))
            if needs_consent and not preflight:
                raise media_edit.EditError(
                    "consent_required", "Ask the person to confirm permission to use the voice and likeness needed for this edit.",
                )
            generator = self.require_generator()
            if save_to:
                try:
                    self.saved_entry(turn, save_to)
                except Refused as error:
                    raise media_edit.EditError("invalid_save_target", error.message) from error
            candidate, found, arguments, sent, rejected = self.media_edit_candidate(turn, generator, requested)
        except media_edit.EditError as error:
            data = {"operation": operation, "error": error.code, "message": error.message, "rejected": error.rejected}
            recorded = {"error": error.code}
            if isinstance(operation, str) and operation in media_edit.OPERATIONS:
                recorded["operation"] = operation
            return Result(json.dumps(data), error.message, ok=False, record={"media_edit": recorded})
        needs_plan = candidate.makes == "video" or fal_item(found.category) == "videos"
        recorded = {
            "operation": operation,
            "endpoint": found.id,
            "makes": candidate.makes,
            "plan_required": needs_plan,
            "consent_pending": needs_consent,
            "bindings": {role: candidate.fields[role] for role in requested.media},
            "rejected": [{"endpoint": one["endpoint"], "code": one["code"]} for one in rejected],
            "checks": list(requested.operation.checks),
        }
        plan = {
            **recorded,
            "bindings": {
                role: {"field": candidate.fields[role], "tags": tags} for role, tags in requested.media.items()
            },
            "rejected": rejected,
        }
        if preflight:
            status = {"status": "validated", "preflight": True}
            return Result(
                json.dumps({**plan, **status}), f"Validated {operation.replace('_', ' ')}",
                record={"media_edit": {**recorded, **status}},
            )
        if needs_plan and approval is None and self.asks_before_video(turn):
            raise Refused(409, TAKE_FIRST)
        if needs_plan:
            self.sessions.paid_needed(turn.user)
        self.reserve(turn, found.id, fal_item(found.category), asked_units(arguments, found.category.rsplit("-to-", 1)[-1]))
        result = self.fal_result(turn, found, arguments, sent, save_to)
        if approval is not None:
            result.record.update({"take": take, "approval": approval["approval"]})
        if not any(item["kind"] == candidate.makes for item in result.media):
            result.ok = False
            status = {"status": "output_missing", "error": "expected_media_missing"}
        else:
            status = {"status": "output_saved", "checks_status": "unverified"}
        result.content = f"{json.dumps({**plan, **status})}\n{result.content}"
        result.record["media_edit"] = {**recorded, **status}
        return self.handed_over(result) if result.ok and (needs_plan or "draft" in result.record) else result

    def media_edit_candidate(
        self, turn: Turn, generator: Generator, requested: media_edit.EditRequest,
    ) -> tuple[media_edit.Candidate, Endpoint, dict[str, Any], list[str], list[dict[str, str]]]:
        """Choose the first active, compatible, priced candidate before reserving credits."""
        rejected: list[dict[str, str]] = []
        for candidate in requested.candidates:
            try:
                found = generator.endpoint(candidate.endpoint)
                if found is None or found.status != "active":
                    raise media_edit.EditError("endpoint_unavailable", f"{candidate.endpoint} is unavailable in the live catalog.")
                schema = generator.schema(found.id)
                if schema.unusable:
                    raise media_edit.EditError("endpoint_unavailable", f"{candidate.endpoint} cannot run here: {schema.unusable}.")
                settings, references = media_edit.bind(requested, candidate, schema)
                arguments, sent = self.fal_payload(turn, schema, settings, references)
                signed = turn.actor.signed or {}
                lengths = {}
                for role in requested.media:
                    value = arguments[candidate.fields[role]]
                    urls = value if isinstance(value, list) else [value]
                    lengths[role] = [signed.get(url, {}).get("seconds") for url in urls]
                media_edit.check_source_lengths(requested, candidate, lengths)
                try:
                    priced_first(generator, found.id)
                except Refused as error:
                    raise media_edit.EditError("price_unavailable", error.message) from error
                return candidate, found, arguments, sent, rejected
            except CatalogUnreachable as error:
                raise media_edit.EditError("catalog_unavailable", f"The fal catalog could not be reached: {error}.") from error
            except media_edit.EditError as error:
                code, message = error.code, error.message
            except Unfit as error:
                code, message = "incompatible_schema", str(error)
            except Refused as error:
                if error.status in (404, 409):
                    raise media_edit.EditError("invalid_reference", error.message) from error
                code, message = "invalid_input", error.message
            rejected.append({"endpoint": candidate.endpoint, "code": code, "message": message})
        if len(rejected) == 1:
            raise media_edit.EditError(rejected[0]["code"], rejected[0]["message"], rejected)
        raise media_edit.EditError("no_eligible_endpoint", "No curated endpoint can run this edit with the given settings.", rejected)

    # A movie: a sound's stems, and one shot made again (`movie.py`)

    def sent_to_fal(self, turn: Turn, sandbox: str, path: str, sent: list[str]) -> str:
        """A file of a machine where fal can fetch it: read whole, stored under the project's `sent/` folder, and signed.

        fal reads its inputs by URL and a machine has none to give, so the file
        goes through the library bucket under the project (deleting the project
        takes it), for as long as the call needs it: its stored path is added to
        `sent`, which the caller removes once fal has answered (`sent_away`).
        It is held to `Config.library_file_limit_bytes`, as a file kept is,
        and stored as a kept file is (`Sessions.fitted`, `Sessions.put_file`).
        The record of what the call sent fal names it by its path on the
        machine and by its picture, made now and stored beside it
        (`Sessions.thumbnailed`), which outlives it: removing the file leaves
        the picture, under the project's folder, gone with the project.

        Raises:
            Refused: 413 for a file over the limit; `NotKept` as `Sessions.fitted` and `Sessions.put_file` raise it.
        """
        limit = self.sessions.config.library_file_limit_bytes
        name = PurePosixPath(path).name
        try:
            data = self.sessions.launcher.read_file(sandbox, path, limit)
        except ValueError:
            raise Refused(413, f"{name} is larger than the {readable_size(limit)} a model may be sent.") from None
        fitted = self.sessions.fitted(data, mimetypes.guess_type(name)[0] or "application/octet-stream", name)
        data, content_type = fitted.data, fitted.content_type
        stored = f"{turn.project['user_id']}/{turn.project_id}/{SENT}/{uuid.uuid4().hex[:12]}-{safe_name(fitted.name)}"
        self.sessions.put_file(stored, fitted)
        sent.append(stored)
        url = self.store.sign(LIBRARY_BUCKET, [stored], SIGNED_URL_SECONDS)[stored]
        if getattr(turn.actor, "signed", None) is not None:
            self.signed_for(turn, url, self.machine_reference(turn, path, stored, typed_kind(content_type), data))
        if getattr(turn.actor, "fal_digests", None) is not None:
            turn.actor.fal_digests[url] = hashlib.sha256(data).hexdigest()
        return url

    def machine_reference(self, turn: Turn, path: str, stored: str, kind: str, data: bytes) -> dict[str, Any]:
        """A machine file sent to fal as the record names it: its path from the project's folder, its kind, and its picture's path where one was made."""
        folder = project_folder(turn.project_id)
        shown = path[len(folder) + 1 :] if path.startswith(folder + "/") else PurePosixPath(path).name
        reference: dict[str, Any] = {"source": "machine", "kind": kind, "name": shown[:200]}
        try:
            thumb = self.sessions.thumbnailed({"kind": kind, "path": stored}, data).get("thumb")
        except Exception:
            log.warning("the picture of %s, sent to fal, could not be made", shown, exc_info=True)
            thumb = None
        if thumb:
            reference["thumb"] = thumb
        return reference

    def sent_away(self, sent: list[str], turn: Turn | None = None) -> None:
        """Remove temporary inputs when fal no longer needs to fetch them."""
        if not sent or (turn is not None and getattr(turn.actor, "fal_pending", False)):
            return
        try:
            self.store.remove(LIBRARY_BUCKET, sent)
        except Exception:
            log.warning("files sent to fal could not be removed: %s", ", ".join(sent), exc_info=True)
        sent.clear()

    def fal_settled(self, endpoint: str, arguments: dict[str, Any]) -> dict[str, Any]:
        """A movie tool's input for one of its endpoints, held to the endpoint's schema, of an endpoint fal runs and prices.

        Raises:
            Refused: 400 for an endpoint fal does not run or an input that does not fit it, 503 where fal's
                catalog cannot be read or gives no price.
        """
        generator = self.require_generator()
        with fal_refusals():
            _, schema = runnable(generator, endpoint)
            settled = checked(schema, arguments)
        priced_first(generator, endpoint)
        return settled

    def fal_charged(
        self, turn: Turn, endpoint: str, made: str, arguments: dict[str, Any], units: dict[str, float], wait: float, part: str | None = None
    ) -> tuple[dict[str, Any], float | None]:
        """Run one call of a movie tool on fal and charge it at once: fal's answer, and what it cost in credits.

        The call reserves its estimate first (`reserve`), runs on fal's queue
        for `wait` seconds at most, canceled with the turn, and is charged what
        fal billed for it (`call_cost`), else `units`, the moment it answers
        and before anything of it is fetched, so a later step that fails
        cannot leave it unpaid. A tool that runs several calls charges its
        first under the call's own reference and each later one under `part`
        beside it, so each is charged once and the call's `tool_end` carries
        their sum (`Turn.noted`).

        Raises:
            Refused: 402 as `reserve` does.
            GenerationStopped: The turn was stopped; fal's request was canceled and nothing was charged.
            RuntimeError: as `Fal.run` does; nothing was charged.
        """
        generator = self.require_generator()
        reference = None if part is None else f"{turn.call_reference()}:{part}"
        self.reserve(turn, endpoint, made, units, reference=reference)
        output, billed = self.submitted(turn, endpoint, arguments, wait, part)
        credits = turn.charged(MADE_ITEMS[made], call_cost(generator, endpoint, billed, units), reference, endpoint=endpoint, units=units)
        return output, credits

    def separated(
        self, turn: Turn, url: str, seconds: float, size: int, music: bool, part: str | None
    ) -> tuple[dict[str, list[str]], str, str | None, float | None]:
        """A sound's stems on fal, by lane, as fal's URLs: from Seed Audio, else SAM Audio (`movie` module docblock).

        Seed Audio is passed over for a sound outside its length or size, an
        answer of the catalog's against it (not there, no price, an input it
        refuses), a run that fails, or an answer with no stems; SAM Audio is
        then asked, and why is returned. A run stopped with the turn stops
        this. Only files on fal's own hosts are taken (`fal_url`).

        Returns:
            The URLs by lane, the endpoint that separated it, why Seed Audio did not where it did not, and the
            credits all of it cost.

        Raises:
            Refused: as `fal_settled` and `fal_charged` do, for SAM Audio.
            RuntimeError: SAM Audio failed too.
        """
        units = {"second": seconds, "minute": seconds / 60}
        why = None
        if not movie.STEMS_SECONDS[0] <= seconds <= movie.STEMS_SECONDS[1]:
            why = f"Seed Audio separates {movie.STEMS_SECONDS[0]:g} to {movie.STEMS_SECONDS[1]:g} seconds, and this is {seconds:.1f}"
        elif size > movie.STEMS_BYTES:
            why = f"Seed Audio takes at most {readable_size(movie.STEMS_BYTES)}, and this is {readable_size(size)}"
        credits: float | None = None
        if why is None:
            asked = {"audio_url": url, "prompt": movie.STEMS_PROMPTS[music], "output_format": "wav", "sample_rate": movie.SAMPLE_RATE}
            try:
                arguments = self.fal_settled(movie.STEMS_ENDPOINT, asked)
                output, credits = self.fal_charged(turn, movie.STEMS_ENDPOINT, "audio", arguments, units, RUN_SECONDS, part)
            except Refused as refused:
                if refused.status == 402:
                    raise
                why = refused.message
            except RuntimeError as error:
                if isinstance(error, QueueError) and not error.can_fallback:
                    raise
                why = f"Seed Audio failed: {str(error)[:200]}"
            else:
                lanes = {lane: [one for one in urls if fal_url(one)] for lane, urls in movie.seed_stems(output, music).items()}
                if any(lanes.values()):
                    return lanes, movie.STEMS_ENDPOINT, None, credits
                why = "Seed Audio answered no stems"
        lanes, spent = self.sam_separated(turn, url, units, music, part)
        return lanes, movie.STEMS_FALLBACK, why, added(credits, spent)

    def instruments_separated(
        self, turn: Turn, url: str, seconds: float, part: str | None
    ) -> tuple[dict[str, list[str]], str, None, float | None]:
        """A song's vocals, drums, bass, and everything else on Demucs, each as fal's URL, in the shape `separated` answers.

        Raises:
            Refused: as `fal_settled` and `fal_charged` do.
            RuntimeError: Demucs failed or answered none of them.
        """
        asked = {"audio_url": url, "stems": list(INSTRUMENT_STEMS), "model": INSTRUMENTS_MODEL, "output_format": "wav"}
        arguments = self.fal_settled(INSTRUMENTS_ENDPOINT, asked)
        units = {"second": seconds}
        output, credits = self.fal_charged(turn, INSTRUMENTS_ENDPOINT, "audio", arguments, units, RUN_SECONDS, part)
        lanes = {}
        for stem in INSTRUMENT_STEMS:
            link = str((output.get(stem) or {}).get("url") or "")
            lanes[stem] = [link] if fal_url(link) else []
        if not any(lanes.values()):
            raise RuntimeError("Demucs answered no stems.")
        return lanes, INSTRUMENTS_ENDPOINT, None, credits

    def sam_separated(
        self, turn: Turn, url: str, units: dict[str, float], music: bool, part: str | None
    ) -> tuple[dict[str, list[str]], float | None]:
        """A sound's stems from SAM Audio: speech taken out as the dialogue, then music out of the rest where asked for.

        A second call that fails leaves the music with the effects, as it is
        where music was not asked for, since the dialogue and the effects it
        has are whole.

        Raises:
            Refused: as `fal_settled` and `fal_charged` do.
            RuntimeError: the first call failed.
        """
        lanes: dict[str, list[str]] = {}
        spent: float | None = None
        source = url
        for lane, prompt in movie.FALLBACK_PROMPTS.items():
            if lane == "music" and not music:
                break
            arguments = self.fal_settled(movie.STEMS_FALLBACK, {"audio_url": source, "prompt": prompt, "output_format": "wav"})
            try:
                output, credits = self.fal_charged(
                    turn, movie.STEMS_FALLBACK, "audio", arguments, units, RUN_SECONDS, "-".join(filter(None, (part, lane)))
                )
            except RuntimeError as error:
                if lane == "dialogue" or (isinstance(error, QueueError) and not error.can_fallback):
                    raise
                log.warning("SAM Audio could not take the music out of a sound", exc_info=True)
                break
            spent = added(spent, credits)
            target, residual = fal_file(output.get("target")), fal_file(output.get("residual"))
            lanes[lane] = [target] if target else []
            lanes["effects"] = [residual] if residual else []
            if residual is None:
                break
            source = residual
        return lanes, spent

    def stems_of(
        self, turn: Turn, sandbox: str, folder: str, source: str, base: str, music: bool, part: str | None, link: str | None = None,
        instruments: bool = False,
    ) -> dict[str, Any]:
        """Separate the sound of a file into stems written in the project's folder (`movie.stem_paths`).

        `source` is the file's path from the folder; with `link`, the file is
        first fetched from there to the machine, and `source` only names it.
        Its sound is taken out on the machine (`movie.extract_lines`) and only
        that is sent (`sent_to_fal`), separated (`separated`), and written back
        by the machine from fal's hosts (`movie.save_command`). The scratch
        files and what was sent are removed whatever happened. With
        `instruments` the sound is a song's, separated into `INSTRUMENT_STEMS`
        (`instruments_separated`) in place of the movie's lanes.

        Returns:
            The stems written by lane, the lanes the model found nothing for, the sound's length, the model,
            why the fallback ran where it did, and the credits, which are for the page line alone.

        Raises:
            Refused: 422 for a file with no sound; and as `sent_to_fal` and `separated` do.
            RuntimeError: the machine could not take the sound out or write the stems.
        """
        launcher = self.sessions.launcher
        scratch = f"{MOVIE_SCRATCH}/{uuid.uuid4().hex[:12]}"
        sound = f"{scratch}/sound.wav"
        sent: list[str] = []
        try:
            lines = ["set -e", f"cd {shlex.quote(folder)}"]
            given = f"./{source}"
            if link is not None:
                given = f"{scratch}/source{PurePosixPath(source).suffix[:8]}"
                lines += movie.fetch_lines(link, given)
            status, output = launcher.exec(sandbox, "\n".join(lines + movie.extract_lines(given, sound)), EXEC_SECONDS)
            if status == movie.NO_SOUND:
                raise Refused(422, f"{source} has no sound to separate.")
            if status != 0:
                raise RuntimeError(f"the sound of {source} could not be taken out (status {status}): {output.strip()[-300:]}")
            seconds, size = movie.measured(output)
            url = self.sent_to_fal(turn, sandbox, sound, sent)
            if instruments:
                lanes, model, why, credits = self.instruments_separated(turn, url, seconds, part)
                paths = {stem: f"{movie.STEMS_FOLDER}/{base}-{stem}.wav" for stem in INSTRUMENT_STEMS}
            else:
                lanes, model, why, credits = self.separated(turn, url, seconds, size, music, part)
                paths = movie.stem_paths(base, music)
            status, output = launcher.exec(sandbox, movie.save_command(folder, scratch, lanes, paths), EXEC_SECONDS)
            if status != 0:
                raise RuntimeError(f"the stems could not be written (status {status}): {output.strip()[-300:]}")
        finally:
            self.sent_away(sent, turn)
            launcher.exec(sandbox, f"rm -rf {shlex.quote(scratch)}", EXEC_SECONDS)
        written = {lane: path for lane, path in paths.items() if lanes.get(lane)}
        found: dict[str, Any] = {
            "stems": written,
            "missing": [lane for lane in paths if lane not in written],
            "seconds": round(seconds, 3),
            "model": model,
            "credits": credits,
        }
        if why:
            found["fell_back"] = why
        return found

    def tool_audio_stems(
        self, turn: Turn, path: str | None = None, tag: str | None = None, music: bool = False, engine_id: str = WORKSPACE_ID,
        instruments: bool = False,
    ) -> Result:
        """Separate a video's or a sound's sound into dialogue and effects, and music where asked, or a song's into its instruments.

        The stems are wav files in the project's folder (`stems_of`).

        The file is a path of the project's folder on the machine, held to
        being a file there before anything is spent (`file_on_engine`), or a
        library entry's newest video or sound, which the machine fetches by a
        signed link, as `engine_import` does. It runs on the workspace unless
        an engine is named, so it needs no engine of the person's.

        Raises:
            Refused: 400 for neither or both of `path` and `tag`, 409 for an entry with no video or sound; and as
                `engine_sandbox`, `file_on_engine`, `assets_by_tags`, and `stems_of` do.
        """
        self.require_generator()
        if (path is None) == (tag is None):
            raise Refused(400, "Give path, a video or sound in the project's folder, or tag, a library entry: one of them.")
        _, sandbox = self.engine_sandbox(turn, engine_id)
        folder = project_folder(turn.project_id)
        link = None
        if path is not None:
            source = folder_path(path, folder)
            self.file_on_engine(sandbox, folder, source, [], "name a video or sound in it")
            base = movie.stem_base(source)
        else:
            (row,) = self.sessions.assets_by_tags(turn.project, [tag or ""])
            item = next((one for one in row["media"] if one["kind"] in ("video", "audio")), None)
            if item is None:
                raise Refused(409, f"{row['tag']} has no video or sound to separate.")
            link = self.store.sign(LIBRARY_BUCKET, [item["path"]], SIGNED_URL_SECONDS)[item["path"]]
            self.signed_for(turn, link, library_reference(row, item))
            source, base = item["name"], movie.stem_base(row["tag"])
        found = self.stems_of(turn, sandbox, folder, source, base, music, None, link, instruments)
        credits = found.pop("credits")
        if instruments:
            found["next"] = "cutroom chop voice, loop, or hits takes these files; cutroom score lays them on tracks."
        else:
            lanes = " ".join(f"--{lane} {stem}" for lane, stem in found["stems"].items())
            found["next"] = f"cutroom edit NAME stems --chunk LABEL {lanes}"
        written = ", ".join(found["stems"]) or "no stems"
        text = f"Separated the sound of {source} into {written}, written in the project's folder.\n{json.dumps(found)}"
        return Result(text, self.costed(f"{written} of {PurePosixPath(source).name}", credits))

    def edit_shown(self, sandbox: str, folder: str, name: str) -> dict[str, Any]:
        """An edit's timeline as the editor prints it (`movie.show_command`), which changes nothing.

        Raises:
            Refused: 404 for an edit the editor refuses to show, with its sentence.
            RuntimeError: it printed no timeline.
        """
        status, output = self.sessions.launcher.exec(sandbox, movie.show_command(folder, name), EXEC_SECONDS)
        if status == 1:
            raise Refused(404, f"Reading {name} failed: {movie.refusal(output)}")
        found = movie.printed(output) if status == 0 else None
        if found is None or not isinstance(found.get("shots"), list):
            raise RuntimeError(f"the editor printed no timeline of {name} (status {status}): {output.strip()[-300:]}")
        return found

    @staticmethod
    def shot_on(cut: dict[str, Any], shot: str) -> dict[str, Any] | None:
        """The entry of shot `shot` on an edit's timeline, where it has a place to act on, or nothing."""
        entry = next((one for one in cut["shots"] if isinstance(one, dict) and one.get("id") == shot), None)
        n = entry.get("n") if entry else None
        return entry if isinstance(n, int) and not isinstance(n, bool) and n > 0 else None

    def tool_shot_redo(
        self,
        turn: Turn,
        edit: str,
        how: str,
        prompt: str,
        at: float | None = None,
        shot: str | None = None,
        seconds: int | None = None,
        references: list[str] | None = None,
        keep_dialogue: bool = False,
        engine_id: str = WORKSPACE_ID,
    ) -> Result:
        """Make one shot of a Cut Room edit again on fal and swap it in, keeping the old take (`movie` module docblock).

        Everything that can be refused is, before anything is spent: the
        arguments, the edit, the shot (by the editor's `at` for a time, else by
        its id on the timeline), and whether it has what `how` and
        `keep_dialogue` need. Two calls of one step may redo different shots
        of one edit: each changing verb of the editor holds the edit for its
        own run (`held` in edit.py), and the shot is found again by its id
        just before the swap, so a swap beside it cannot move it under this
        one. The same shot twice at once is refused here (`REDOING`), within
        this process, since the later swap would put the earlier take aside
        unseen. The work is `redone`.

        Raises:
            Refused: 400 for arguments that do not fit `how`, 404 for an edit or a shot there is not, 409 for a
                shot made again already or one missing what `how` needs; and as `redone` does.
        """
        self.require_generator()
        try:
            name = movie.edit_name(edit)
        except ValueError as wrong:
            raise Refused(400, str(wrong)) from None
        if how not in movie.HOWS:
            raise Refused(400, f"how is {', '.join(movie.HOWS[:-1])}, or {movie.HOWS[-1]}.")
        if (at is None) == (shot is None):
            raise Refused(400, "Name the shot by at, a time on the edit in seconds, or by shot, its id: one of them.")
        if at is not None and (isinstance(at, bool) or not math.isfinite(at) or at < 0):
            raise Refused(400, "at is a time on the edit in seconds, from 0.")
        if shot is not None and not timeline.SHOT_ID.fullmatch(shot):
            raise Refused(400, f"{shot!r} is no shot's id; the timeline names each shot's, like c7.")
        if how == "extend" and (seconds is None or not movie.TAKE_SECONDS[0] <= seconds <= movie.TAKE_SECONDS[1]):
            raise Refused(400, f"extend adds seconds: {movie.TAKE_SECONDS[0]} to {movie.TAKE_SECONDS[1]}.")
        if how != "extend" and seconds is not None:
            raise Refused(400, "seconds is for extend; every other way keeps the shot's length.")
        if references and how not in movie.REFERENCED:
            raise Refused(400, f"references are for {' and '.join(movie.REFERENCED)}; {how} works from the shot's own frames.")
        if not prompt.strip():
            raise Refused(400, "Say in prompt what to change, or what the shot should be.")
        _, sandbox = self.engine_sandbox(turn, engine_id)
        folder = project_folder(turn.project_id)
        cut = self.edit_shown(sandbox, folder, name)
        if at is not None:
            status, output = self.sessions.launcher.exec(sandbox, movie.at_command(folder, name, at), EXEC_SECONDS)
            found = movie.printed(output) if status == 0 else None
            if found is None or not isinstance(found.get("shot"), dict):
                raise Refused(400 if status == 1 else 502, f"Finding the shot at {timeline.clock(at)} failed: {movie.refusal(output)}")
            shot = str(found["shot"].get("id"))
        entry = self.shot_on(cut, shot or "")
        if entry is None or not timeline.SHOT_ID.fullmatch(shot or ""):
            raise Refused(404, f"{name} has no shot {shot}; its timeline names the shots it has.")
        if keep_dialogue and not (entry.get("stems") or {}).get("dialogue"):
            raise Refused(409, f"Shot {shot} has no dialogue stem to keep; leave keep_dialogue out and the new take brings its own.")
        if how == "between" and not 1 < entry["n"] < len(cut["shots"]):
            raise Refused(409, f"between runs from the shot before {shot} to the one after it, and it is at an end of {name}; use new.")
        held = (turn.project_id, name, shot)
        with REDOING_LOCK:
            if held in REDOING:
                raise Refused(409, f"Shot {shot} of {name} is being made again by another call; wait for it, then look.")
            REDOING.add(held)
        try:
            return self.redone(turn, engine_id, sandbox, folder, name, cut, entry, how, prompt, seconds, references or [], keep_dialogue)
        finally:
            with REDOING_LOCK:
                REDOING.discard(held)

    def redone(
        self,
        turn: Turn,
        engine_id: str,
        sandbox: str,
        folder: str,
        name: str,
        cut: dict[str, Any],
        entry: dict[str, Any],
        how: str,
        prompt: str,
        seconds: int | None,
        references: list[str],
        keep_dialogue: bool,
    ) -> Result:
        """Make the shot again and swap it in: cut out, made, fetched, separated, swapped, and glimpsed, in that order.

        No step before the swap changes the edit, so a failure there leaves it
        as it was, and each is told in one sentence naming the step and what to
        do; one after the model answered names the take on the machine and
        the editor's line that swaps it in by hand, and so does a stop of the
        turn while its sound is separated (`TurnStopped.kept`), so the take
        made is not lost with the turn. The take is asked for at
        the tier of the shot's own source, so it is as sharp as the shots beside
        it, and the edit's shape (`movie.tier`, `movie.shape`), waited for as
        a cinematic take is (`CatalogPreset.wait_seconds`), and charged as fal
        bills it: where fal does not say, the seconds it makes and, for
        `change` and `extend`, the seconds of the clip it was sent, which
        Happy Wan bills too (`CatalogPreset.billed_seconds`). The take's
        stems are separated even with `keep_dialogue`, since a take with stems
        is heard only through them: its effects come with it. The glimpse is
        then shown as a preview, which carries the timeline (`edit_timeline`).

        Raises:
            Refused: 409 or 502 for a step that failed, as told; and as `references`, `sent_to_fal`,
                `fal_settled`, `fal_charged`, and `stems_of` do.
        """
        generator, launcher = self.require_generator(), self.sessions.launcher
        shot, endpoint = entry["id"], movie.REDO_ENDPOINTS[how]
        scratch = f"{MOVIE_SCRATCH}/{uuid.uuid4().hex[:12]}"
        sent: list[str] = []
        try:
            status, output = launcher.exec(
                sandbox, movie.shot_command(folder, name, entry["n"], movie.CHANGE_PAD if how == "change" else 0.0), EXEC_SECONDS
            )
            cutout = movie.printed(output) if status == 0 else None
            if cutout is None or cutout.get("shot") != shot:
                raise Refused(409 if status == 1 else 502, f"Cutting shot {shot} out of {name} failed: {movie.refusal(output)}. The edit is unchanged.")
            there = f"{folder}/{timeline.EDITS}/{name}/shots/{shot}"
            slot, starts_at = float(cutout["seconds"]), float(cutout.get("starts_at") or 0.0)
            sent_seconds = float(cutout["source_seconds"]) + sum(float(one) for one in cutout.get("pad") or ())
            resolution, aspect = movie.tier(cutout.get("size") or cut.get("size")), movie.shape(cut.get("aspect"))
            chosen = self.references(turn, references, movie.REFERENCE_KINDS)
            text, urls = self.labeled(prompt, chosen, names_for(endpoint))
            given: dict[str, Any] = {"prompt": text, "resolution": resolution}
            if how in ("change", "extend"):
                given["video_url"] = self.sent_to_fal(turn, sandbox, f"{there}/clip.mp4", sent)
            if how == "change":
                made = sent_seconds
            elif how == "extend":
                made = float(seconds or 0)
                given["duration"] = seconds
            elif how == "between":
                if not (cutout.get("previous") and cutout.get("next")):
                    raise Refused(409, f"Shot {shot} has no picture on one side of it to run from or to; use new. The edit is unchanged.")
                made = float(movie.made_seconds(how, slot))
                given.update(
                    start_image_url=self.sent_to_fal(turn, sandbox, f"{there}/previous.png", sent),
                    end_image_url=self.sent_to_fal(turn, sandbox, f"{there}/next.png", sent),
                    duration=int(made),
                    aspect_ratio=aspect,
                )
            else:
                made = float(movie.made_seconds(how, slot))
                frames = [("first", "the shot's first frame as it was")]
                frames += [(side, f"the {'last' if side == 'previous' else 'first'} frame of the shot {'before' if side == 'previous' else 'after'} it") for side in ("previous", "next") if cutout.get(side)]
                names = names_for(endpoint)
                for picture, said in frames:
                    urls["image"].append(self.sent_to_fal(turn, sandbox, f"{there}/{picture}.png", sent))
                    text += f" {reference_name(names, 'image', len(urls['image']))} is {said}."
                given.update(prompt=text, duration=int(made), aspect_ratio=aspect)
            if how in movie.REFERENCED:
                given.update({f"reference_{kind}_urls": urls[kind] for kind in movie.REFERENCE_KINDS if urls[kind]})
            arguments = self.fal_settled(endpoint, given)
            preset = VIDEO_PRESETS["happy-wan"]
            billed = preset.billed_seconds(made, sent_seconds if how in ("change", "extend") else 0.0, resolution, generator.price(endpoint))
            try:
                wait = self.take_wait(turn, preset, made, resolution)
                output, credits = self.fal_charged(turn, endpoint, "video", arguments, {"video": 1.0, "second": billed}, wait)
            except RuntimeError as error:
                if isinstance(error, QueueError):
                    raise
                raise Refused(502, f"Making the shot on {endpoint} failed: {str(error)[:300]}. The edit is unchanged; try again.") from None
            finally:
                self.sent_away(sent, turn)
            video = output.get("video") if isinstance(output, dict) else None
            url = video.get("url") if isinstance(video, dict) else None
            if not isinstance(url, str) or not fal_url(url):
                raise Refused(502, f"{endpoint} answered no video from fal's hosts, so nothing was kept. The edit is unchanged; try again.")
            mark = uuid.uuid4().hex[:6]
            take = f"{timeline.EDITS}/{name}/shots/{shot}/take-{mark}.mp4"
            if how == "extend":
                script = movie.extended_command(
                    folder, url, f"{scratch}/segment.mp4", f"{timeline.EDITS}/{name}/shots/{shot}/clip.mp4", take, cutout["size"], str(cutout["fps"])
                )
            else:
                script = movie.take_command(folder, url, take)
            status, output = launcher.exec(sandbox, script, EXEC_SECONDS)
            try:
                length = movie.length_of(output) if status == 0 else None
            except ValueError:
                length = None
            if length is None:
                raise Refused(
                    502,
                    f"Bringing the new take onto the machine failed: {movie.refusal(output)}. The edit is unchanged; make it "
                    "again, since the take that was made could not be kept.",
                )
            span = (0.0, round(length, 3)) if how == "extend" else movie.trimmed(how, length, slot, starts_at)
            by_hand = movie.replace_line(name, entry["n"], take, span)
            try:
                stems = self.stems_of(turn, sandbox, folder, take, f"{name}-{shot}-{mark}", False, "stems")
            except (GenerationStopped, TurnStopped):
                raise TurnStopped(f"The edit is unchanged; the new take is {take}, swapped in by `{by_hand}`.") from None
            except Refused as refused:
                if refused.status != 422:
                    raise Refused(refused.status, f"Separating the new take's sound failed: {refused.message} The edit is unchanged; the take is {take}, swapped in by `{by_hand}`.") from None
                stems = {"stems": {}, "missing": [], "credits": None}
            except RuntimeError as error:
                raise Refused(502, f"Separating the new take's sound failed: {str(error)[:300]}. The edit is unchanged; the take is {take}, swapped in by `{by_hand}`.") from None
            lanes = {lane: path for lane, path in stems["stems"].items() if not (keep_dialogue and lane == "dialogue")}
            now = self.shot_on(self.edit_shown(sandbox, folder, name), shot)
            if now is None:
                raise Refused(409, f"Shot {shot} is no longer in {name}, so the new take was not swapped in; it is {take}.")
            token = cutout.get("token")
            expected = (shot, token) if isinstance(token, str) else None
            status, output = launcher.exec(
                sandbox, movie.replace_command(folder, name, now["n"], take, span, movie.redo_note(how, prompt), keep_dialogue, lanes, expected), EXEC_SECONDS
            )
            if status != 0:
                why = movie.refusal(output)
                if expected and status == 1 and "target shot changed" in why.lower():
                    raise Refused(409, f"{why} The new take is available at {take}.")
                raise Refused(
                    409 if status == 1 else 502,
                    f"Swapping in the new take failed: {why}. The edit is unchanged; the take is {take}, "
                    f"swapped in by `{movie.replace_line(name, now['n'], take, span)}`.",
                )
            said = next((line.strip() for line in output.splitlines() if line.strip()), "")
        finally:
            self.sent_away(sent, turn)
            launcher.exec(sandbox, f"rm -rf {shlex.quote(scratch)}", EXEC_SECONDS)
        answer: dict[str, Any] = {"edit": name, "how": how}
        glimpse = f"{timeline.EDITS}/{name}{timeline.GLIMPSE}.mp4"
        status, output = launcher.exec(sandbox, movie.glimpse_command(folder, name), EXEC_SECONDS)
        shown = None
        if status != 0:
            shown = f"Making the glimpse failed: {movie.refusal(output)}"
        else:
            try:
                self.tool_preview(turn, engine_id, f"{name}: shot {shot} made again ({how})", path=glimpse)
            except (Refused, RuntimeError) as error:
                shown = f"Showing the glimpse failed: {getattr(error, 'message', None) or error}"
        try:
            after = self.edit_shown(sandbox, folder, name)
            placed = self.shot_on(after, shot) or now
            answer["shot"] = timeline.shot_of(placed, timeline.whole(after.get("frames"), 0, 2**31))
        except (Refused, RuntimeError, timeline.Malformed):
            # The swap is done; a timeline that cannot be read now leaves the answer the shot's place alone
            answer["shot"] = {"id": shot, "n": now["n"]}
        total = added(credits, stems.get("credits"))
        answer.update(
            take=answer["shot"].get("active"),
            file=take,
            stems=lanes,
            kept_dialogue=keep_dialogue,
            model=endpoint,
            said=said[:300],
        )
        if shown is None:
            answer["glimpse"] = glimpse
        else:
            answer["glimpse_not_shown"] = shown
        text = f"Made shot {shot} of {name} again ({how}) and swapped it in; the old take is kept.\n{json.dumps(answer)}"
        return Result(text[:OUTPUT_LIMIT], self.costed(f"Shot {shot} of {name} made again ({how})", total))

    def tool_shot_dialogue(
        self,
        turn: Turn,
        edit: str,
        audio: str,
        confirmed: bool = False,
        at: float | None = None,
        shot: str | None = None,
        offset: float = 0.0,
        engine_id: str = WORKSPACE_ID,
    ) -> Result:
        """Repair one shot's line, sharing the same-clip exclusion with shot redo."""
        if confirmed is not True or self.made_on_default(turn):
            raise Refused(400, "Confirm permission to use the recording, voice and likeness for this dialogue repair.")
        self.require_generator()
        try:
            name = movie.edit_name(edit)
        except ValueError as wrong:
            raise Refused(400, str(wrong)) from None
        if (at is None) == (shot is None):
            raise Refused(400, "Give either the shot id or the time on the edit in seconds.")
        for label, value in (("at", at), ("offset", offset)):
            if value is not None and (isinstance(value, bool) or not math.isfinite(value) or value < 0):
                raise Refused(400, f"{label} must be a nonnegative number of seconds.")
        if not audio.startswith("@"):
            raise Refused(400, "Give the library tag of the approved recording of the new line, like @new-line.")
        _, sandbox = self.engine_sandbox(turn, engine_id)
        folder = project_folder(turn.project_id)
        if at is not None:
            status, output = self.sessions.launcher.exec(sandbox, movie.cutroom(folder, name, "at", str(at)), EXEC_SECONDS)
            found = movie.printed(output) if status == 0 else None
            if found is None or not isinstance(found.get("shot"), dict):
                raise Refused(400 if status == 1 else 502, f"Finding the shot at {at:g} seconds failed. {movie.refusal(output)}")
            shot = str(found["shot"].get("id"))
        if shot is None or not timeline.SHOT_ID.fullmatch(shot):
            raise Refused(400, "Give the shot id from the timeline, like c7.")
        # A replay by id and a replay by time must claim the same shot's queue job.
        turn.actor.given = {**(getattr(turn.actor, "given", None) or {}), "edit": name, "shot": shot, "engine_id": engine_id}
        held = (turn.project_id, name, shot)
        with REDOING_LOCK:
            if held in REDOING:
                raise Refused(409, f"Shot {shot} of {name} is already being revised. Review it when that edit finishes.")
            REDOING.add(held)
        try:
            return self.dialogue_repaired(turn, engine_id, sandbox, folder, name, shot, at, audio, offset)
        finally:
            with REDOING_LOCK:
                REDOING.discard(held)

    def dialogue_repaired(
        self, turn: Turn, engine_id: str, sandbox: str, folder: str, name: str, shot: str,
        at: float | None, audio: str, offset: float,
    ) -> Result:
        """Prepare the inputs, charge for the lip sync, and commit the take with Cut Room's compare-and-swap."""
        from fractions import Fraction

        import shot_dialogue

        endpoint, launcher = shot_dialogue.ENDPOINT, self.sessions.launcher
        ((entry, item, link),) = self.references(turn, [audio], ("audio",))
        mark = uuid.uuid4().hex[:12]
        scratch = f"{MOVIE_SCRATCH}/{mark}"
        clip = f"{scratch}/shot.mp4"
        decoded = f"{scratch}/line.wav"
        saved = f"{timeline.EDITS}/{name}/shots/{shot}/line-{mark}"
        dialogue, take = f"{saved}/dialogue.wav", f"{saved}/take.mp4"
        sent: list[str] = []
        keep = False
        try:
            status, output = launcher.exec(sandbox, shot_dialogue.input_command(folder, name, shot, clip, at), EXEC_SECONDS)
            exported = movie.printed(output) if status == 0 else None
            if exported is None:
                raise Refused(409 if status == 1 else 502, f"Preparing shot {shot} for dialogue repair failed. {movie.refusal(output)}")
            try:
                frames = exported["frames"]
                fps = Fraction(exported["fps"])
                token = exported["token"]
                if (exported["shot"] != shot or type(frames) is not int or frames <= 0 or fps <= 0
                        or not isinstance(token, str) or not re.fullmatch(r"[0-9a-f]{64}", token)):
                    raise ValueError
            except (KeyError, TypeError, ValueError, ZeroDivisionError):
                raise Refused(502, "Cut Room returned no valid dialogue repair slot.") from None
            status, output = launcher.exec(sandbox, shot_dialogue.audio_command(folder, link, f"{scratch}/source", decoded), EXEC_SECONDS)
            try:
                line, _ = movie.measured(output) if status == 0 else (0.0, 0)
            except ValueError:
                line = 0.0
            if line <= 0:
                raise Refused(422, f"The recording {entry['tag']} could not be decoded as audio.")
            slot = float(frames / fps)
            if offset >= slot or round(offset * movie.SAMPLE_RATE) + round(line * movie.SAMPLE_RATE) > round(frames * movie.SAMPLE_RATE / fps):
                raise Refused(422, f"The {line:.2f}-second recording at offset {offset:g} does not fit the {slot:.2f}-second shot. Use a shorter recording or an earlier offset.")
            status, output = launcher.exec(sandbox, shot_dialogue.padded_audio(folder, decoded, dialogue, frames, fps, offset), EXEC_SECONDS)
            if status != 0:
                raise Refused(502, f"Preparing the dialogue stem failed. {movie.refusal(output)}")
            clip_url = self.sent_to_fal(turn, sandbox, clip, sent)
            audio_url = self.sent_to_fal(turn, sandbox, f"{folder}/{dialogue}", sent)
            self.signed_for(turn, audio_url, library_reference(entry, item))
            arguments = self.fal_settled(endpoint, {"video_url": clip_url, "audio_url": audio_url, "sync_mode": "cut_off"})
            try:
                answer, credits = self.fal_charged(turn, endpoint, "video", arguments, {"video": 1.0, "second": slot, "minute": slot / 60}, RUN_SECONDS)
            except QueueError:
                raise
            except RuntimeError as error:
                raise Refused(502, f"Lip sync failed. {str(error)[:300]}") from None
            self.sent_away(sent, turn)
            video = answer.get("video") if isinstance(answer, dict) else None
            url = video.get("url") if isinstance(video, dict) else None
            if not isinstance(url, str) or not fal_url(url):
                raise Refused(502, "Lip sync returned no video from fal's hosts.")
            status, output = launcher.exec(sandbox, shot_dialogue.take_command(folder, url, f"{scratch}/result.mp4", take), EXEC_SECONDS)
            if status != 0:
                raise Refused(502, f"The lip-sync take could not be saved. {movie.refusal(output)}")
            keep = True
            if not turn.alive():
                raise TurnStopped(f"The lip-sync take is available at {take}, with its dialogue at {dialogue}.")
            status, output = launcher.exec(sandbox, shot_dialogue.replace_command(folder, name, shot, take, dialogue, token), EXEC_SECONDS)
            placed = movie.printed(output) if status == 0 else None
            if placed is None or placed.get("shot") != shot:
                raise Refused(409 if status == 1 else 502, f"Installing the lip-sync take failed. {movie.refusal(output)}. The take is available at {take}; check the timeline before retrying.")
        finally:
            self.sent_away(sent, turn)
            cleanup = [scratch] if keep else [scratch, f"{folder}/{saved}"]
            try:
                launcher.exec(sandbox, shlex.join(["rm", "-rf", "--", *cleanup]), EXEC_SECONDS)
            except Exception:
                log.warning("Temporary dialogue repair files could not be removed for %s", shot, exc_info=True)
        glimpse = f"{timeline.EDITS}/{name}{timeline.GLIMPSE}.mp4"
        result = {**placed, "file": take, "dialogue": dialogue, "audio": entry["tag"], "offset": offset, "model": endpoint}
        try:
            status, output = launcher.exec(sandbox, movie.glimpse_command(folder, name), EXEC_SECONDS)
            if status != 0:
                result["glimpse_not_shown"] = movie.refusal(output)
            else:
                self.tool_preview(turn, engine_id, f"{name}: new dialogue in shot {shot}", path=glimpse)
                result["glimpse"] = glimpse
        except (Refused, RuntimeError) as error:
            result["glimpse_not_shown"] = str(getattr(error, "message", None) or error)
        text = f"Replaced the dialogue in shot {shot} of {name} and kept the previous take. Review the mouth and line in the glimpse.\n{json.dumps(result)}"
        return Result(text[:OUTPUT_LIMIT], self.costed(f"New dialogue in shot {shot} of {name}", credits))
