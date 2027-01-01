# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""The tools that say how to make something: `media_route`, the cinematic guide, and fal's catalog."""

from __future__ import annotations

import hashlib
import json
import re
import shlex
import uuid
from pathlib import PurePosixPath
from typing import TYPE_CHECKING

from definitions import prose
from generation import Unfit, closest, is_endpoint
import guide_plan
import media_models
import merged
import media_route
import media_outcomes
import soundtrack
from looking import NoPicture, picture_of
from service import WORKSPACE as WORKSPACE_ID, Refused
from agent_base import CATEGORY_TOOLS, PREVIEW_SCRATCH, SILENCE_HELD, Result, TurnStopped, fal_refusals, project_folder
from agent_prompt import CLIP_REFERENCE
from agent_tools import EXEC_SECONDS, FAL_MODELS_LISTED
from gates import reference_media

if TYPE_CHECKING:
    from typing import Any
    from agent_base import Turn


class GuideTools:
    """How something is best made: the routes, the cinematic guide, and fal's catalog."""

    def tool_media_route(self, turn: Turn, intent: str, preference: str = "quality", **brief: Any) -> Result:
        """Check the requested output and library roles without signing files, starting an engine or submitting jobs.

        A plan for a video whose look is the person's to choose first
        (`media_route.asks_look`), in a project where nothing has settled it
        (`look_unsettled`, the plan's media among what may), says where it is chosen
        (`media_route.look_first`), and its trace says the look was open.
        Where a video waits for an approved take (`asks_before_video`), the step
        that makes one is the take's card, not `generate_video`.
        A `catalog` call answers the workflows, or what its `approach` asked for.
        One asked for with no sound is planned only for a reason that holds
        (`silence_refused`). The plan of one clip carries the page that says
        how it is made (`CLIP_REFERENCE`), so a clip waits on no guide.
        """
        try:
            if preference not in ("quality", "price", "speed") or brief.keys() - media_route.PROPERTIES.keys():
                raise ValueError("Use media_route's listed fields and a preference of quality, price or speed.")
            plan = media_route.resolve(intent, **brief, tuned=turn.controls.tuning(self.sessions.config))
        except ValueError as error:
            raise Refused(400, str(error)) from error
        if intent == "catalog":
            return Result(json.dumps(plan), "Ways of making" if "approach" in brief else "Media workflows")
        if brief.get("audio") is False and (silent := self.silence_refused(turn, brief.get(soundtrack.REASON))):
            raise Refused(409, silent, SILENCE_HELD)
        media = plan["media"]
        files = media_route.bindings(media)
        if files:
            entries = self.sessions.assets_by_tags(turn.project, [tag for _, tag in files])
            for (role, tag), row in zip(files, entries, strict=True):
                kind = media_route.ROLES[role]
                if reference_media(row, (kind,)) is None:
                    raise Refused(409, f"{role} needs {kind} media. Check {tag} before proceeding.")
        if intent == "resume":
            try:
                plan.update(media_route.outstanding(self.store, turn.project_id))
            except Exception as error:
                raise Refused(503, "Cannot verify outstanding requests. Reconcile existing work before submitting again.") from error
        ranking = {}
        if plan["route"] in ("image", "clip", "specialist") and not brief.get("model"):
            task = plan.get("operation", "video" if intent == "clip" else intent)
            options = (dict.fromkeys(plan["endpoints"]) if "endpoints" in plan else
                       media_route.candidates(intent, media, brief.get("seconds"), brief.get("resolution")))
            selection = media_outcomes.recommend(
                self.store, turn.project_id, task, list(options),
                reference_mix=sorted({media_route.ROLES[role] for role in media}), preference=preference,
            )
            # A person who chose a model keeps it: the measured order picks only among Moody's own choices
            chosen = turn.settings.get(media_models.SETTINGS["image" if plan["route"] == "image" else "video"])
            pilot = not (chosen and plan["route"] != "specialist") and media_outcomes.use_measured_order(
                turn.project_id, turn.config.media_ranking_percent
            )
            if len(options) > 1:
                ranking = {"pilot": pilot, "default": next(iter(options)), "recommended": selection.endpoint,
                           "reason": selection.reason, "preference": preference}
            if pilot and selection.endpoint in options:
                plan["selection"] = selection.reason
                if "endpoints" in plan:
                    plan["endpoints"].sort(key=lambda endpoint: endpoint != selection.endpoint)
                else:
                    plan["model"] = options[selection.endpoint]
        if plan["next"] == "generate_video" and self.asks_before_video(turn):
            # The person sees and approves the take first, which is how a video is made here
            plan["next"] = "show_take"
        look_open = turn.controls.holds("look_first") and media_route.asks_look(plan) and self.look_unsettled(turn, files)
        if look_open:
            plan = media_route.look_first(plan)
        trace = {key: plan[key] for key in ("intent", "route", "next", "then", "operation", "selection", "rejected") if key in plan}
        trace.update(roles=sorted(media), pinned=bool(brief.get("model")))
        if look_open:
            trace["look"] = "open"
        if ranking:
            trace["ranking"] = ranking
        if plan["route"] == "clip" and (video := next((skill for skill in self.skills if skill.name == "video"), None)):
            plan["recipe"] = prose((video.directory / CLIP_REFERENCE).read_text())
        return Result(json.dumps(merged.written(plan)), f"Media plan · {plan['route'].replace('_', ' ')}", record={"media_route": trace})

    def tool_cinematic_guide(
        self, turn: Turn, action: str, name: str, brief: str | None = None, seconds: float | None = None,
        aspect_ratio: str | None = None, revision: str | None = None, feedback: str | None = None,
        shot: str | None = None, plan: dict[str, Any] | None = None, quality: str = "draft",
        approved: bool = False, reference_tags: dict[str, str] | None = None,
        model: str | None = None, audio: bool | None = None, motion: str | None = None,
    ) -> Result:
        """Keep guide revisions in the project workspace and publish review media to the conversation."""
        import guide_openai

        writing = action in ("plan", "revise")
        if action not in ("plan", "revise", "review", "render", "handoff"):
            raise Refused(400, "Choose plan, revise, review, render, or handoff.")
        if not re.fullmatch(guide_plan.ID_PATTERN, name) or (shot is not None and not re.fullmatch(guide_plan.ID_PATTERN, shot)):
            raise Refused(400, "Use a lowercase guide name and shot ID like last-train and s01.")
        if revision is not None and not re.fullmatch(r"[a-f0-9]{64}", revision):
            raise Refused(400, "Use the full saved revision ID.")
        if action in ("revise", "render", "handoff") and revision is None:
            raise Refused(400, f"Name the exact saved revision to {action}.")
        if action in ("handoff", "plan") and shot is not None:
            raise Refused(400, f"{action} takes the complete guide.")
        if action == "plan" and revision is not None:
            raise Refused(400, "Use revise with the current revision to change an existing guide.")
        if not writing and any(value is not None for value in (brief, seconds, aspect_ratio, feedback, plan)):
            raise Refused(400, "Planning inputs belong to plan or revise.")
        if quality not in ("draft", "full") or (writing and quality != "draft"):
            raise Refused(400, "Choose draft or full quality for render, review, or handoff.")
        if action != "handoff" and (approved or any(value is not None for value in (reference_tags, model, audio, motion))):
            raise Refused(400, "Handoff options belong to handoff.")
        if writing:
            try:
                if seconds is not None:
                    guide_plan.frame_count(seconds)
                if aspect_ratio is not None and aspect_ratio not in guide_plan.ASPECT_RATIOS:
                    raise ValueError("Choose a supported guide aspect ratio.")
                if plan is not None:
                    plan = guide_plan.validate(plan, seconds=seconds, aspect_ratio=aspect_ratio)
            except ValueError as error:
                raise Refused(400, str(error)) from None
            if plan is None:
                direction = brief if action == "plan" else feedback or brief
                if not direction or not direction.strip():
                    raise Refused(400, "Provide the brief or revision feedback, or supply a complete local plan.")
                if not guide_openai.configured(self.sessions, turn.user.id):
                    raise Refused(409, guide_openai.UNAVAILABLE)

        _, sandbox = self.engine_sandbox(turn, WORKSPACE_ID)
        folder = project_folder(turn.project_id)
        if writing:
            try:
                current = self.guide_command(turn, sandbox, folder, name, "review", revision=revision)
            except Refused as refused:
                if action == "revise" or refused.status != 404:
                    raise
                current = None
            if action == "plan" and current is not None:
                raise Refused(409, f"{name} already has a guide. Revise {current['current_revision']} or use another name.")
            if current is not None and current["current_revision"] != revision:
                raise Refused(409, f"The current revision is {current['current_revision']}. Review it before revising.")
            previous = current["plan"] if current else None
            if shot and (previous is None or shot not in {item["id"] for item in previous["shots"]}):
                raise Refused(404, f"There is no shot {shot} in this revision.")
            if plan is None:
                try:
                    plan = guide_openai.plan(
                        self.sessions, turn.user.id, brief or "", seconds=seconds, aspect_ratio=aspect_ratio,
                        previous=previous, feedback=feedback, shot=shot, alive=turn.alive,
                    )
                except guide_openai.GuideError as error:
                    if not turn.alive():
                        raise TurnStopped() from None
                    raise Refused(409, str(error)) from None
                if not turn.alive():
                    raise TurnStopped()
                _, sandbox = self.engine_sandbox(turn, WORKSPACE_ID)
            if shot and previous is not None:
                original = next(item for item in previous["shots"] if item["id"] == shot)
                revised = next((item for item in plan["shots"] if item["id"] == shot), None)
                expected = {**previous, "shots": [revised if item["id"] == shot else item for item in previous["shots"]]}
                if revised is None or revised["frames"] != original["frames"] or plan != expected:
                    raise Refused(400, "A single-shot revision must keep its ID and duration and change only that shot.")
            current = self.guide_command(turn, sandbox, folder, name, "save", plan=plan, expect=revision or "none")
            return self.guide_summary(current, action, edited_shot=shot)

        current = self.guide_command(
            turn, sandbox, folder, name, "render" if action == "render" else "review",
            revision=revision, quality=quality, shot=shot,
        )
        if action == "handoff":
            return self.guide_handoff(turn, sandbox, folder, current, approved, reference_tags, model, audio, motion or "clip")
        picture = self.guide_preview(turn, sandbox, folder, current) if current.get("video") and current.get("sheet") else None
        return self.guide_summary(current, action, picture=picture)

    def guide_command(
        self, turn: Turn, sandbox: str, folder: str, name: str, action: str, *, revision: str | None = None,
        quality: str = "draft", shot: str | None = None, plan: dict[str, Any] | None = None, expect: str = "none",
    ) -> dict[str, Any]:
        """Run Cut Room with fixed arguments and pass the plan on stdin as data."""
        if not turn.alive():
            raise TurnStopped()
        args = ["cutroom", "guide", action, name]
        data = {}
        if plan is not None:
            args.extend(["--plan-file", "-", "--expect", expect])
            data["stdin"] = json.dumps(plan, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
        else:
            args.extend(["--quality", quality])
            if revision:
                args.extend(["--revision", revision])
            if shot:
                args.extend(["--shot", shot])
        seconds = self.sessions.config.workspace_command_seconds if action == "render" else EXEC_SECONDS
        target = shlex.quote(folder)
        command = f"mkdir -p {target} && CUTROOM_LOG=/dev/null CUTROOM_HOME={target} {shlex.join(args)}"
        status, output = self.sessions.launcher.exec(sandbox, command, turn.within(seconds), **data)
        if not turn.alive():
            raise TurnStopped()
        if status != 0:
            errors = [line.removeprefix("cutroom guide: ")[:300] for line in output.splitlines() if line.startswith("cutroom guide: ")]
            problem = errors[-1] if errors else "Cut Room could not complete the guide command."
            if problem == f"guide '{name}' has no saved revision":
                raise Refused(404, problem)
            raise Refused(409 if errors else 502, problem)
        try:
            answer = json.loads(output.rstrip().rsplit("\n", 1)[-1])
            if answer["name"] != name or not all(re.fullmatch(r"[a-f0-9]{64}", answer[key]) for key in ("revision", "current_revision")):
                raise ValueError
            if (revision is not None and answer["revision"] != revision) or answer["quality"] != quality or answer["shot"] != shot:
                raise ValueError
            guide_plan.validate(answer["plan"])
            suffix = f"-{shot}" if shot else ""
            stem = f"guides/{name}/{answer['revision']}/{quality}{suffix}"
            if answer.get("video") not in (None, f"{stem}.mp4") or answer.get("sheet") not in (None, f"{stem}.jpg"):
                raise ValueError
            if answer.get("video") or answer.get("sheet"):
                if not all(answer.get(key) and re.fullmatch(r"[a-f0-9]{64}", answer["digests"][key]) for key in ("video", "sheet")):
                    raise ValueError
        except (ValueError, KeyError, TypeError, IndexError):
            raise Refused(502, "Cut Room returned an invalid guide result.") from None
        return answer

    @staticmethod
    def guide_summary(
        current: dict[str, Any], action: str, *, edited_shot: str | None = None, picture: dict[str, Any] | None = None,
    ) -> Result:
        """Summarize the exact cut, camera setups, and appearance references without returning the full scene."""
        plan = current["plan"]
        fps = plan["fps"]
        frame = 0
        shots = []
        for shot in plan["shots"]:
            end = frame + shot["frames"]
            camera = shot["camera"]
            shots.append({
                "id": shot["id"], "frames": shot["frames"], "start_frame": frame, "end_frame_exclusive": end,
                "start_seconds": round(frame / fps, 3), "end_seconds": round(end / fps, 3),
                "lenses_mm": list(dict.fromkeys(key["lens"] for key in camera)), "camera_start": camera[0], "camera_end": camera[-1],
                **{key: shot[key][:160] for key in ("action", "reveal", "movement")},
            })
            frame = end
        report = {key: current.get(key) for key in ("name", "revision", "current_revision", "quality", "shot", "video", "sheet")}
        report.update(title=plan["title"], fps=fps, frames=frame, seconds=frame / fps, aspect_ratio=plan["aspect_ratio"], shots=shots,
                      references=[{**item, "description": item["description"][:160]} for item in plan["references"]])
        if edited_shot:
            report["edited_shot"] = edited_shot
        if action in ("plan", "revise"):
            report["next"] = ("Show the shot list and timing and invite the person's direction. Render this revision now if they "
                              "delegated planning or asked for a preview.")
        elif current.get("video") and current.get("sheet"):
            report["next"] = "The person sees the guide and shot sheet in the chat. Invite their direction for the next revision."
        else:
            report["next"] = "This selection has no preview. Render the current revision to show it in the chat."
        for key in ("rendered_shots", "reused_shots"):
            if key in current:
                report[key] = current[key]
        summary = f"{action.title()} · {current['name']} · {current['revision'][:12]}"
        report_json = json.dumps(report)
        content = [picture, {"type": "text", "text": report_json}] if picture else report_json
        return Result(content, summary, record={"guide": {"action": action, "revision": current["revision"]}})

    def guide_preview(self, turn: Turn, sandbox: str, folder: str, current: dict[str, Any]) -> dict[str, Any] | None:
        """Publish the matching shot sheet and blocking video as one review card."""
        scratch = f"{PREVIEW_SCRATCH}/{uuid.uuid4().hex[:12]}"
        try:
            files = [self.prepared(sandbox, folder, current[key], kind, f"{scratch}/{key}", False)
                     for key, kind in (("video", "video"), ("sheet", "image"))]
        finally:
            self.sessions.launcher.exec(sandbox, f"rm -rf {shlex.quote(scratch)}", EXEC_SECONDS)
        scope = f" · {current['shot']}" if current["shot"] else ""
        revision = current["revision"]
        label = f"{current['name']} {revision[:12]}{scope}"
        digests = current["digests"]
        for key, shown in zip(("video", "sheet"), files, strict=True):
            if "shown_as" not in shown.facts and hashlib.sha256(shown.data).hexdigest() != digests[key]:
                raise Refused(409, "The guide media changed during preview. Render the revision again.")
        if any("shown_as" in shown.facts for shown in files):
            verified = self.guide_command(
                turn, sandbox, folder, current["name"], "review", revision=revision, quality=current["quality"], shot=current["shot"],
            )
            if verified["digests"] != digests:
                raise Refused(409, "The guide media changed during preview. Render the revision again.")
        self.show_preview(turn, WORKSPACE_ID, f"Camera rehearsal · {label}", files, compare=False, version=label,
                          guide={"guide_key": f"{current['name']}/{revision}/{current['quality']}{scope}", "guide_digests": digests})
        try:
            return self.picture_block(picture_of(files[-1].data, "image"))
        except NoPicture:
            return None

    def guide_handoff(
        self, turn: Turn, sandbox: str, folder: str, current: dict[str, Any], approved: bool,
        reference_tags: dict[str, str] | None, model: str | None, audio: bool | None, motion: str,
    ) -> Result:
        """Bind the current reviewed revision to library assets and a provider-neutral handoff record.

        The person is asked to approve a guide whose gray video goes on to the
        video model (`clip`), unless they just wrote that they do. A written
        camera (`written`) reaches the model only as words on the take card,
        which is where the person says yes, so its handoff asks nothing.
        """
        import guide_handoff

        name, revision, quality = current["name"], current["revision"], current["quality"]
        if revision != current["current_revision"]:
            raise Refused(409, "Handoff requires the current guide revision.")
        key = f"{name}/{revision}/{quality}"
        previews = self.store.rows(
            "project_events", project_id=f"eq.{turn.project_id}", kind="eq.preview",
            **{"data->>guide_key": "not.is.null"}, order="id.desc", limit="1",
        )
        latest = previews[0] if previews else None
        if not current.get("video") or not current.get("sheet") or latest is None or latest["data"].get("guide_key") != key:
            raise Refused(409, "Show the complete current guide preview for approval before handing it off.")
        digests = latest["data"].get("guide_digests")
        if digests != current["digests"]:
            raise Refused(409, "The guide media changed since it was shown. Show the current preview before handing it off.")
        motion_tag = f"@guide-{name[:8]}-{revision[:20]}-{quality}"
        try:
            package = guide_handoff.package(current["plan"], motion_tag, reference_tags, model=model, audio=audio, motion=motion)
        except ValueError as error:
            raise Refused(400, str(error)) from None
        tags = dict.fromkeys([tag for tag in (reference_tags or {}).values()] +
                             [item["tag"] for item in current["plan"]["references"] if item["tag"] and item["role"] not in (reference_tags or {})])
        for row in self.sessions.assets_by_tags(turn.project, list(tags)) if tags else []:
            if reference_media(row, ("image",)) is None:
                raise Refused(409, f"{row['tag']} does not have a still image.")
        opening = self.store.rows(
            "project_events", project_id=f"eq.{turn.project_id}", turn_id=f"eq.{turn.turn_id}",
            kind="eq.user_message", order="id.asc", limit="1",
        )
        message = opening[0]["data"] if opening and opening[0]["id"] > latest["id"] else {}
        typed = not (message.keys() & {"linked", "ui", "messages", "queued", "scheduled"})
        said = " ".join(re.findall(r"[a-z0-9]+", str(message.get("text", "")).lower())) if typed else ""
        agreed = motion == "written" or (approved and not self.made_on_default(turn) and said in (
            "approved", "i approve", "i approve the guide", "i approve this guide", "approve the guide", "approve this guide",
            "use this guide", "use the guide", "go ahead with this guide", "yes approve the guide", "approve the motion guide",
            f"approve {revision[:12]}", f"approve {revision}",
        ))
        if not agreed:
            allowed, told = self.wait_for_approval(
                turn, "cinematic_guide", {"action": "handoff"}, None,
                f"Keep the {quality} camera rehearsal and shot sheet for {name}, revision {revision[:12]}, and prepare the handoff.", False,
            )
            if not allowed:
                raise Refused(409, told)
            if not turn.alive():
                raise TurnStopped()
            _, sandbox = self.engine_sandbox(turn, WORKSPACE_ID)
        current = self.guide_command(turn, sandbox, folder, name, "review", revision=revision, quality=quality)
        if current["current_revision"] != revision or current.get("digests") != digests:
            raise Refused(409, "The guide changed during approval. Show the current preview before handing it off.")
        sheet_tag = f"{motion_tag}-sheet"
        media = []
        for tag, key, kind in ((motion_tag, "video", "video"), (sheet_tag, "sheet", "image")):
            try:
                data = self.sessions.launcher.read_file(sandbox, f"{folder}/{current[key]}", self.sessions.config.library_file_limit_bytes)
            except (ValueError, RuntimeError):
                raise Refused(409, "Could not read the approved guide media within the library size limit.") from None
            if hashlib.sha256(data).hexdigest() != digests[key]:
                raise Refused(409, "The guide media changed during handoff. Show the current preview before handing it off.")
            media.append((current[key], tag, kind, data, digests[key]))
        for inside, tag, kind, data, digest in media:
            self.keep_guide_file(turn, inside, tag, revision, kind, data, digest, package["seconds"])
        package.update(revision=revision, guide_video=motion_tag, guide_sheet=sheet_tag)
        return Result(json.dumps(merged.written(package)), f"Prepared guide handoff · {name} · {revision[:12]}",
                      record={"guide": {"action": "handoff", "revision": revision}})

    def keep_guide_file(
        self, turn: Turn, inside: str, tag: str, revision: str, kind: str, data: bytes, digest: str, seconds: float,
    ) -> None:
        """Keep a revision-specific handoff file once, and preserve a conflicting library entry."""
        if not turn.alive():
            raise TurnStopped()
        target = {"section": "Cinematic guides", "name": f"{PurePosixPath(inside).parts[1]} · {revision[:12]} · {kind}", "tag": tag}
        entry = self.saved_entry(turn, target)
        if entry and entry["media"]:
            newest = reference_media(entry, (kind,))
            same_kind = all(item["kind"] == kind for item in entry["media"])
            if same_kind and newest and newest.get("guide_revision") == revision and newest.get("guide_digest") == digest:
                return
            raise Refused(409, f"{tag} already names different media.")
        content_type = "video/mp4" if kind == "video" else "image/jpeg"
        entry = entry or self.save_target(turn, target)
        filename = f"{PurePosixPath(inside).parts[1]}-{revision[:12]}-{PurePosixPath(inside).name}"
        facts: dict[str, Any] = {"guide_revision": revision, "guide_digest": digest}
        if kind == "video":
            facts["seconds"] = seconds
        row = self.sessions.store_media(turn.project, entry, data, content_type, filename, facts)
        turn.event("library", {"asset": self.sessions.kept_asset(row)})

    def tool_fal_models(self, turn: Turn, query: str | None = None, category: str | None = None, limit: int = FAL_MODELS_LISTED) -> Result:
        """Search fal's live catalog, with the tool that runs each match.

        No match carries its price: the agent is told no money (`generated`).

        Raises:
            Refused: 503 where fal's catalog cannot be read, which says the presets still work.
        """
        generator = self.require_generator()
        with fal_refusals():
            found = generator.models(query, category, limit)
        listed = [self.listed_endpoint(endpoint) for endpoint in found]
        searched = " ".join(part for part in (query, f"in {category}" if category else "") if part) or "all"
        if not listed:
            return Result(
                f"fal has nothing for {searched}. Search again with other words (the maker, the version alone, the job), "
                "or without a category.",
                f"No models for {searched}",
            )
        return Result(json.dumps({"models": listed}), f"{len(listed)} model{'s' if len(listed) != 1 else ''} for {searched}")

    def tool_fal_model(self, turn: Turn, endpoint: str) -> Result:
        """Read one fal endpoint: its inputs and their limits, what it makes, and the tool that runs it.

        Its price is not read: the agent is told no money (`generated`), and a
        call is held to there being a price when it runs (`priced_first`).
        An endpoint fal no longer runs is read all the same, with its status.

        Raises:
            Refused: 400 for an endpoint fal does not have, with its closest; 503 where fal cannot be read.
        """
        generator = self.require_generator()
        with fal_refusals():
            found = generator.endpoint(endpoint) if is_endpoint(endpoint) else None
            if found is None:
                raise Unfit(f"fal has no endpoint {endpoint!r}. Its closest: {closest(generator, endpoint, None)}.")
            schema = generator.schema(found.id)
        prompted = schema.prompt() is not None and found.category in CATEGORY_TOOLS
        read = {
            **self.listed_endpoint(found),
            "tool": None if schema.unusable else CATEGORY_TOOLS[found.category] if prompted else merged.said("fal_run"),
            "inputs": [field.summary for field in schema.fields.values()],
            "outputs": schema.outputs,
            "makes": list(schema.makes) or ["text"],
            "generate_arguments": schema.roles() if prompted else None,
        }
        if schema.unusable:
            read["cannot_run"] = f"It cannot run here: {schema.unusable}."
        return Result(json.dumps(read), f"{found.name}: {len(schema.fields)} inputs")
