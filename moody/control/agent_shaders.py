# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""The shader tools (`shaders.py`)."""

from __future__ import annotations

import json
import re
from typing import TYPE_CHECKING

import genui
import reading
import shader_inputs
import shaders
from service import LIBRARY_BUCKET, MEGABYTE, Refused
from agent_base import ARTIFACT_MARK, Result, readable_size, sounds_of
from agent_tools import ARTIFACT_BYTES, public_words

if TYPE_CHECKING:
    from typing import Any
    from agent_base import Turn


class ShaderTools:
    """Shader clips: checked, shown, and rendered."""

    @staticmethod
    def checked_shader(source: str, common: str = "", passes: list[dict[str, Any]] | None = None,
                       channels: dict[str, Any] | None = None, sound: str | None = None) -> shaders.Checked:
        """A shader bundled, linted, and compiled with its passes (`shaders.check`), or why not, in the words the model fixes it by.

        Raises:
            Refused: 422 with each problem on a line of its own, 503 where this machine cannot compile now.
        """
        try:
            return shaders.check(str(source), str(common or ""), passes, channels, str(sound or ""))
        except shaders.Broken as broken:
            raise Refused(422, "The shader did not compile. Fix these and check it again:\n" + "\n".join(f"- {one}" for one in broken.problems)) from None
        except shaders.Unavailable as reason:
            raise Refused(503, f"No shader can be checked on the machine this turn runs on now: {reason}.") from None

    def shader_file(self, turn: Turn, tag: str, kinds: tuple[str, ...], said: str) -> tuple[str, bytes]:
        """The newest file of one of `kinds` (`genui.stored_kind`) of the turn's own project's entry `tag`: its kind and bytes.

        Raises:
            Refused: 404 for a tag no entry of the project has; 409 for an entry with no such file; 413
                for a file over `shader_inputs.INPUT_BYTES`.
        """
        catalog = genui.catalog()
        (row,) = self.sessions.assets_by_tags(turn.project, [tag])
        found = next(((kind, item) for kind, item in ((genui.stored_kind(catalog, item), item) for item in row["media"]) if kind in kinds), None)
        if found is None:
            raise Refused(409, f"{row['tag']} has no {said} yet. Generate or upload one first, or read another entry.")
        try:
            return found[0], self.store.download(LIBRARY_BUCKET, found[1]["path"], shader_inputs.INPUT_BYTES)
        except ValueError:
            raise Refused(413, f"{row['tag']}'s {said} is over the {shader_inputs.INPUT_BYTES // MEGABYTE} MB a shader reads.") from None

    def shader_files(self, turn: Turn, checked: shaders.Checked) -> tuple[shaders.Inputs, list[dict[str, Any]]]:
        """The library files a shader reads, in hand, and as a page names them: its inputs and the page's `media`.

        Each tag a channel reads is its entry's newest picture or video, and
        the sound its entry's newest sound (`shader_file`), the files
        `published_page` then names the same way (`library_file`): the page
        refers to them as `moody-media://input-<k>` and `moody-media://sound`.
        Everything is read from the turn's own project, so a page names
        nothing its owner could not already open.

        Raises:
            Refused: as `shader_file` does; 422 for a sound that is none.
        """
        media: dict[str, tuple[str, bytes]] = {}
        listed: list[dict[str, Any]] = []
        for number, tag in enumerate(checked.tags):
            kind, data = self.shader_file(turn, tag, ("image", "video"), "picture or video")
            media[tag] = ("video" if kind == "video" else "picture", data)
            listed.append({"name": f"input-{number}", "tag": tag, "kind": kind})
        sound = self.shader_file(turn, checked.sound, ("audio",), "sound")[1] if checked.sound else None
        if checked.sound:
            listed.append({"name": "sound", "tag": checked.sound, "kind": "audio"})
        try:
            return shaders.read_inputs(checked, media, sound), listed
        except shaders.Broken as broken:
            raise Refused(422, "\n".join(broken.problems)) from None
        except shaders.Unavailable as reason:
            raise Refused(503, f"No shader's files can be read on the machine this turn runs on now: {reason}.") from None

    def tool_shader_check(
        self, turn: Turn, source: str, show: bool = False, title: str | None = None, name: str | None = None, bundled: bool = False,
        common: str = "", passes: list[dict[str, Any]] | None = None, channels: dict[str, Any] | None = None, sound: str | None = None,
    ) -> Result:
        """Check a shader, and where `show` asks, publish it as a page the person watches run (`shader_check`).

        The check is `shaders.check`'s, of the image's source and its passes,
        channels, and sound. A shader shown is the player page filled with it
        (`shaders.player_page`), published as any artifact is
        (`published_page`), so it is kept in the library under Artifacts, and
        `name` updates a page shown before. The files it reads are the
        project's own (`shader_files`) and go on the page as its media, so the
        studio's frame gives the page their addresses and nothing else. Its
        first frame is drawn here with them (`shaders.poster`): the page shows
        it where a browser cannot run the shader, and the model is handed it,
        so it sees what the person sees before saying anything of it. A
        shader that compiles but that the renderer refuses is not published;
        a machine that cannot draw it publishes the page with no first frame,
        and says so. It spends nothing.

        Raises:
            Refused: as `checked_shader`, `shader_files`, and `published_page` do; 400 for show without a
                title, 422 for a shader the renderer refused.
        """
        checked = self.checked_shader(source, common, passes, channels, sound)
        answer: dict[str, Any] = {"compiled": True, "library": list(checked.functions), "lines": len(checked.bundled.splitlines())}
        if checked.passes:
            answer["passes"] = [one.name for one in checked.passes]
        if checked.warnings:
            answer["warnings"] = list(checked.warnings)
        if bundled:
            answer["bundled"] = checked.bundled
        compiled = f"The shader compiles, with {len(checked.functions)} library function{'s' if len(checked.functions) != 1 else ''}"
        if not show:
            answer["note"] = "show: true runs it live for the person; shader.render makes a still or a clip of it."
            return Result(json.dumps(answer), compiled)
        if not (title or "").strip():
            raise Refused(400, "Give a title with show: what the shader is, in a few words, like Glass jellyfish.")
        inputs, media = self.shader_files(turn, checked)
        try:
            first: bytes | None = shaders.poster(checked, inputs)
            drawn = "Its first frame, as drawn here:"
        except shaders.Broken as broken:
            raise Refused(422, "It compiles, but the renderer refused it, so it was not shown:\n" + "\n".join(f"- {one}" for one in broken.problems)) from None
        except shaders.Unavailable as reason:
            first, drawn = None, f"No first frame could be drawn on this machine now ({reason}), so look at nothing of it yet."
        addresses = {item["tag"]: (f"moody-media://{item['name']}", "sound" if item["kind"] == "audio" else "video" if item["kind"] == "video" else "picture")
                     for item in media}
        page = shaders.player_page(checked, " ".join(str(title).split()), first, addresses, inputs.analysis)
        title, name, tag, created, link = self.published_page(turn, str(title), page, name, media)
        answer |= {
            "shown" if created else "updated": title,
            "name": name,
            "tag": tag,
            "note": "The person sees a card for it in the conversation, and it runs live beside the chat. Say in a line what "
            "it is and what to watch for; do not paste its code. Offer a still or a clip of it (shader.render "
            "with this name). To change it, check it again with show and this name.",
            **public_words(link),
        }
        blocks: list[dict[str, Any]] = [{"type": "text", "text": drawn}]
        if first is not None:
            blocks.append(self.picture_block(first))
        blocks.append({"type": "text", "text": json.dumps(answer)})
        return Result(blocks, f"{'Showing' if created else 'Updated'} {title}"[:200])

    def shader_track(self, turn: Turn, track: str | None) -> tuple[bytes, shader_inputs.Analysis] | None:
        """The sound a clip carries in place of its shader's own, read and analyzed, or nothing where none is given.

        Raises:
            Refused: as `shader_file` does.
            ValueError: It is not a sound ffmpeg reads.
        """
        if not track:
            return None
        data = self.shader_file(turn, track, ("audio",), "sound")[1]
        return data, shader_inputs.analyzed(data)

    def shown_shader(self, turn: Turn, name: str) -> dict[str, Any]:
        """The shader a page `shader_check` showed, as `shaders.check` takes it, read back from the newest file of its artifact.

        Raises:
            Refused: 404 for a name no entry has, 409 for an entry that is not a shown shader, 413 for a
                page larger than an artifact may be.
        """
        tag = name if name.startswith("@") else f"@{name}"
        (row,) = self.sessions.assets_by_tags(turn.project, [tag])
        pages = [item for item in row["media"] if item.get("content_type") == "text/html"]
        if not row["metadata"].get(ARTIFACT_MARK) or not pages:
            raise Refused(409, f"{row['tag']} is not a shown shader. Give the shader's source, or show it with shader.check first.")
        try:
            page = self.store.download(LIBRARY_BUCKET, pages[0]["path"], ARTIFACT_BYTES).decode(errors="replace")
        except ValueError:
            raise Refused(413, f"{row['tag']}'s page is larger than an artifact may be.") from None
        piece = shaders.published_piece(page)
        if piece is None:
            raise Refused(409, f"{row['tag']} is a page, not a shown shader. Give the shader's source, or show it with shader.check first.")
        return piece

    def described_shader(self, turn: Turn, given: dict[str, Any], where: str) -> shaders.Checked:
        """A shader given by a shown page's name or by its source and pieces, checked: what one render or one scene draws.

        Raises:
            Refused: 400 for both forms or neither, and as `shown_shader` and `checked_shader` do.
        """
        name, source = given.get("name"), given.get("source")
        if bool(name) == bool(source):
            raise Refused(400, f"Give {where} by name (one shader.check showed) or by its source, not both.")
        if name:
            return self.checked_shader(**self.shown_shader(turn, str(name)))
        return self.checked_shader(str(source), str(given.get("common") or ""), given.get("passes"), given.get("channels"), given.get("sound"))

    def shader_fan_out(self) -> tuple[shaders.FanOut | None, int]:
        """Where a clip's segments are drawn: on containers of their own where the deployment offers them, else here.

        The deployment's jobs offer `shader_segments` and `shader_lanes` where
        it can start renderers (`app.ModalJobs`); without them, as in a local
        run, the frames are drawn on this machine (`shaders.local_fan_out`).
        """
        jobs = getattr(self.sessions, "jobs", None)
        drawn = getattr(jobs, "shader_segments", None)
        lanes = getattr(jobs, "shader_lanes", 0)
        return (drawn, int(lanes)) if callable(drawn) and lanes else (None, 0)

    def tool_shader_render(
        self,
        turn: Turn,
        save_to: dict[str, Any],
        name: str | None = None,
        source: str | None = None,
        kind: str = "still",
        at: float = 0.0,
        seconds: float = shaders.CLIP_DEFAULTS[0],
        fps: int = shaders.CLIP_DEFAULTS[1],
        width: int = shaders.SIZE[0],
        height: int = shaders.SIZE[1],
        loop: bool = False,
        common: str = "",
        passes: list[dict[str, Any]] | None = None,
        channels: dict[str, Any] | None = None,
        sound: str | None = None,
        scenes: list[dict[str, Any]] | None = None,
        transition_seconds: float = shaders.SCENE_FADE_SECONDS,
        track: str | None = None,
    ) -> Result:
        """Render a shader, or a timeline of them, to a PNG still or an MP4 clip, kept as the newest file of a library entry (`shader_render`).

        A shader is a shown one, read back from its page (`shown_shader`), or
        a source with its pieces, and either is checked again
        (`checked_shader`), so what is drawn is what compiles now; its files
        are read from the project's library (`shader_files`). `scenes` makes
        a clip of several, each its own shader, time, and length, joined by
        crossfades or cuts (`shaders.render_scenes`), with `track` under it.
        The entry is held to being one before anything is drawn
        (`keeping_in`), and the render is `shaders`'s, drawn across the
        containers the deployment offers (`shader_fan_out`), which refuses
        bounds it does not meet and a clip too slow to draw before it draws
        it. The file is stored as `video_frame` stores its frame, so a clip's
        tile is drawn from its opening as every video's is; the model is
        handed the small picture `look` hands it (the still, or four frames
        of the clip), told how long a frame took, and told where the opening
        is black. It spends nothing.

        Raises:
            Refused: 400 for both forms or neither; as `keeping_in`, `described_shader`,
                `shader_files`, and `shader_track` do; 422 for a render out of bounds, refused,
                or too slow, in `shaders.Broken`'s words; 503 where this machine cannot render now.
        """
        if scenes and (name or source):
            raise Refused(400, "Give scenes, or one shader by name or source, not both.")
        clip = kind == "clip" or bool(scenes)
        if scenes and not isinstance(scenes, list):
            raise Refused(400, "scenes is a list of scenes, each a shader by name or source with its seconds.")
        entry = self.keeping_in(turn, save_to)
        fan_out, lanes = self.shader_fan_out()
        try:
            if scenes:
                shots = []
                for number, scene in enumerate(scenes, 1):
                    if not isinstance(scene, dict):
                        raise Refused(400, f"Scene {number} is not a scene: give its name or source, and its seconds.")
                    checked = self.described_shader(turn, scene, f"scene {number}'s shader")
                    inputs, _ = self.shader_files(turn, checked)
                    shots.append(shaders.Shot(checked, inputs, float(scene.get("at") or 0.0), float(scene.get("seconds") or 0.0),
                                              scene.get("transition") != "cut"))
                heard = self.shader_track(turn, track)
                made = shaders.render_scenes(shots, int(fps), int(width), int(height), False, float(transition_seconds), heard, fan_out, lanes)
            else:
                checked = self.described_shader(turn, {"name": name, "source": source, "common": common, "passes": passes,
                                                       "channels": channels, "sound": sound}, "the shader")
                inputs, _ = self.shader_files(turn, checked)
                if clip:
                    heard = self.shader_track(turn, track)
                    shot = shaders.Shot(checked, inputs, float(at), float(seconds))
                    made = shaders.render_scenes([shot], int(fps), int(width), int(height), bool(loop), shaders.SCENE_FADE_SECONDS, heard,
                                                 fan_out, lanes)
                else:
                    made = shaders.render_still(checked, float(at), int(width), int(height), inputs)
        except ValueError as reason:
            raise Refused(422, f"The track could not be read as a sound: {reason}.") from None
        except shaders.Broken as broken:
            raise Refused(422, "It was not rendered:\n" + "\n".join(f"- {one}" for one in broken.problems)) from None
        except shaders.Unavailable as reason:
            raise Refused(503, f"No shader can be rendered on the machine this turn runs on now: {reason}.") from None
        stem = re.sub(r"[^a-z0-9]+", "-", str(name or ("timeline" if scenes else "shader")).lower()).strip("-")[:60] or "shader"
        played_seconds = made.frames / fps
        filename = f"{stem}-{played_seconds:g}s.mp4" if clip else f"{stem}-{at:g}s.png"
        content_type = "video/mp4" if clip else "image/png"
        facts = {**reading.facts(made.data, filename, content_type, "video"), "seconds": round(played_seconds, 2)} if clip else {}
        row = self.sessions.store_media(turn.project, self.written_entry(turn, save_to, entry), made.data, content_type, filename, facts)
        turn.event("library", {"asset": self.sessions.kept_asset(row)})
        answer: dict[str, Any] = {
            "tag": row["tag"],
            "section": row["section"],
            "kept": {"name": row["media"][0]["name"], "kind": "video" if clip else "image", "size": readable_size(len(made.data)),
                     **sounds_of([facts])},
            "seconds_per_frame": made.seconds_per_frame,
        }
        if clip:
            answer["renderers"] = made.segments
            if not loop:
                self.note_sound(turn, "video", facts.get("sound"))
        if made.opens_black:
            answer["warning"] = "It opens black. Start it later (at) or light its opening, so its tile and first look are not black."
        scenes_said = f" in {len(scenes)} scenes" if scenes else ""
        drawn = (f"{made.frames} frames at {fps} fps, {played_seconds:g} s{scenes_said}{', looping' if loop else ''}, four of them" if clip
                 else f"The frame at {at:g} s")
        return Result(
            [{"type": "text", "text": f"{drawn}:"}, self.picture_block(made.look), {"type": "text", "text": json.dumps(answer)}],
            f"Rendered {'a clip' if clip else 'a still'} into {row['tag'] or row['name']}"[:200],
        )
