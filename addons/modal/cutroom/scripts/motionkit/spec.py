# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""The scene file: read it, fill its defaults, check it with errors that say where, and resolve its cues to frames.

A scene (`motion/NAME/scene.json`) names its style, its frame size, the voice
and its timing, the camera keys, the beats, and the elements. Everything that
happens is on a cue, and a cue becomes a frame here:

- `{"word": "harbor", "nth": 0, "off": -2}`: the `nth` time the word is
  spoken (0 the first), `off` frames from its start (`"edge": "end"` for
  its end). A word of several (`"New York"`) matches them in a row.
- `{"frame": 120}`, `{"time": 4.5}` (seconds of the voice), `"start"`, `"end"`.

A word spoken at `t` seconds is frame `round(t * fps) + voice_start`: the
voice starts `voice_start` frames into the video. `"end"` is the last frame,
the last word's end plus `tail` seconds, so a video is exactly as long as
its voice, however long that is. A scene with no timing gives `length` in
seconds instead.

Words are compared normalized (`norm`): lowercase, curly apostrophes made
straight, punctuation at either end dropped. A word the timing does not have
is reported with the nearest it does have.

Validation never stops at the first problem: `Scene(..., strict=False)`
collects every one in `problems` with the path of the field it is about,
such as `elements[3] (id "big13").until`, which `cutroom motion check` prints.
`load` and `Scene` with `strict` raise `SpecError` with all of them instead.

Every file a scene or a command reads or writes stays inside the project
folder (`CUTROOM_HOME` where it is set, else the working directory, which
`run.sh` makes the project folder). One function, `confined`, is the gate:
the path is canonicalized with symbolic links followed (`os.path.realpath`)
and then checked to lie under the canonical project folder, so neither an
absolute path, a `..`, nor a link inside the folder that points out of it
reaches another file. A scene naming such a file (its voice, timing, music,
sound folder, or an element's `file`) is reported as a problem of that field.
Every file they write goes through `written`: the target passes `confined`,
the content goes to a temporary file in the target's folder, and
`os.replace` puts it in place, so a link planted at the target is replaced
rather than written through, and no reader sees half a file.

A number in a scene is a JSON number, finite and within its field's bounds
(`number`): a frame of at most `MAX_SIDE` px a side (`core.parse_size`),
at most `MAX_FPS` frames a second, a camera's punch above 0. One that is not
is a problem at its field, never a traceback later.

A kind's hooks (its sound events, camera impulses, and busy spans) are run
once an element and guarded: one that fails is a problem at its element
(`Scene.hook_problems`), never a traceback in the checks or the render.

A style's defaults for a kind (`Style.defaults`, a project style's
`"kinds"`) are laid under each element of that kind before anything is
checked, so the element's own fields win and a default is checked as if the
scene had written it. A camera key takes only `CAMERA_KEYS`, and type on a
plate must read on it (`PLATE_CONTRAST`); either is a problem at its field
rather than a key that silently does nothing or a word nobody can read.

A kind says which of its fields are places (`KindInfo.places`): each is read
through the world here, so an unknown place is reported at its field; a
field that is not a place for that kind (a counter's `to` is its value) is
left to the kind.
"""

from __future__ import annotations

import copy
import difflib
import json
import math
import os
import re
import tempfile
from pathlib import Path
from typing import Any, Callable, Sequence

from . import camera as cam
from . import core, looks
from .elements import CUE_KEYS, Element, busy_of, events_of, impulses_of, info_of, is_cue, kinds_for

DEFAULTS: dict[str, Any] = {
    "size": "1080x1920",
    "fps": 30,
    "voice": "voice.wav",
    "timing": "timing.json",
    "voice_start": 4,
    "tail": 1.3,
    "music": None,
    "sounds": "synth",
    "world": {},
    "cast": {},
    "camera": [],
    "beats": [],
    "elements": [],
}
COLOR_KEYS = ("color", "paper", "fill", "stroke", "background", "plate", "border", "tint")
# The contrast type on a plate needs to read (WCAG 2's ratio for large type, which motion type always is)
PLATE_CONTRAST = 3.0
MOVE_FRAMES = 30
# What a camera key may say; any other key is a problem rather than silently doing nothing
CAMERA_KEYS = ("at", "view", "dur", "ease", "arc", "punch", "shake")
ROOT_VARIABLE = "CUTROOM_HOME"
MAX_FPS = 60
# A day: no voice runs longer, and it keeps a frame count finite
MAX_SECONDS = 86400
# Bounds of an element's own numbers read outside its draw: `(low, high, whole)`
ELEMENT_NUMBERS = {"layer": (-1000, 1000, True), "punch": (0.1, 10, False), "shake": (0, 500, False)}


class SpecError(Exception):
    """A scene that cannot be drawn, with every problem found in it."""

    def __init__(self, problems: Sequence[str]):
        super().__init__("\n".join(problems))
        self.problems = list(problems)


class OutsideProject(SpecError):
    """A path that leads outside the project folder, refused before anything is read or written there."""


def project_root() -> Path:
    """The canonical project folder: `CUTROOM_HOME` where it is set, else the working directory."""
    return Path(os.path.realpath(os.environ.get(ROOT_VARIABLE) or os.getcwd()))


def confined(path: str | Path, base: str | Path | None = None) -> Path:
    """A path canonicalized and checked to lie inside the project folder; the one gate every file the motion tools touch passes.

    A relative `path` is read from `base` (default the project folder); an
    absolute one stands as it is. Raises `OutsideProject` naming the path
    where the canonical result is not under `project_root`.
    """
    root = project_root()
    start = Path(base) if base is not None else root
    real = Path(os.path.realpath(start / path))
    if not real.is_relative_to(root):
        raise OutsideProject([f"{path}: outside the project folder {root}; the motion tools read and write only files inside it (set CUTROOM_HOME to work in another folder)"])
    return real


def written(path: str | Path, write: Callable[[Path], Any]) -> Path:
    """Write a file inside the project folder: `write` fills a temporary file beside it, which then replaces it.

    The target passes `confined` first. `write` is handed a new empty file
    in the target's folder with the target's suffix (a writer that reads
    the format from the name keeps it), and `os.replace` renames it over
    the target, which replaces a link standing there instead of following
    it. The temporary file goes if `write` fails. Returns the target.
    """
    target = confined(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    handle, name = tempfile.mkstemp(prefix=f".{target.stem}-", suffix=target.suffix, dir=target.parent)
    os.close(handle)
    temp = Path(name)
    try:
        write(temp)
        temp.chmod(0o644)
        os.replace(temp, target)
    finally:
        temp.unlink(missing_ok=True)
    return target


def number(value: Any, low: float, high: float, whole: bool = False) -> Any:
    """A scene's number checked: a finite JSON number from `low` to `high`, whole where `whole`; `ValueError` says what is wrong with it."""
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError(f"{value!r} is not a number")
    if whole and value != int(value):
        raise ValueError(f"{value!r} is not a whole number")
    if not low <= value <= high:
        raise ValueError(f"{value!r} is not from {low:g} to {high:g}")
    return int(value) if whole else value


def norm(word: str) -> str:
    """A word as cues and the timing compare it: lowercase, apostrophes straight, no punctuation at its ends."""
    w = str(word).lower().replace("’", "'").replace("‘", "'")
    return re.sub(r"^[^\w']+|[^\w']+$", "", w).strip("'")


def tokens(text: str) -> list[str]:
    """A text's words as written, split at spaces, dashes between words, and slashes; pure punctuation dropped."""
    parts = re.split(r"[\s/]+|(?<=\w)[—–](?=\w)|\s[-—–]\s", str(text))
    return [p for p in parts if p and norm(p)]


class Timing:
    """The words of a voice with their seconds: what `cutroom motion time` writes, or a bare `cutroom words` list.

    Each word is `{"w", "s", "e"}` (the word as written, start and end
    seconds), and `heard` where the speech model heard something else.
    """

    def __init__(self, data: dict | list | None = None):
        if data is None:
            data = {}
        if isinstance(data, list):
            data = {"words": data}
        self.data = data
        self.words: list[dict[str, Any]] = [w for w in data.get("words", []) if norm(w.get("w", ""))]
        self.norms = [norm(w["w"]) for w in self.words]
        self.index: dict[str, list[int]] = {}
        for i, n in enumerate(self.norms):
            self.index.setdefault(n, []).append(i)

    def __len__(self) -> int:
        return len(self.words)

    @property
    def last_end(self) -> float | None:
        """The second the last word ends, or nothing with no words."""
        return float(self.words[-1]["e"]) if self.words else None

    def hits(self, word: str) -> list[int]:
        """The index of every time a word (or a run of words) is said."""
        parts = [p for p in (norm(x) for x in str(word).split()) if p]
        if not parts:
            return []
        return [i for i in self.index.get(parts[0], []) if self.norms[i : i + len(parts)] == parts]

    def find(self, word: str, nth: int = 0) -> int | None:
        """The index of the `nth` time a word (or a run of words) is said, or nothing."""
        hits = self.hits(word)
        return hits[nth] if 0 <= nth < len(hits) else None

    def count(self, word: str) -> int:
        """How many times a word (or run of words) is said."""
        return len(self.hits(word))

    def nearest(self, word: str, n: int = 3) -> list[str]:
        """The words said that are spelled most like one that is not."""
        return difflib.get_close_matches(norm(word), list(self.index), n=n, cutoff=0.6)


def frame_of(seconds: float, fps: int, voice_start: int) -> int:
    """The frame a second of the voice falls on."""
    return int(round(seconds * fps)) + voice_start


def where(path: str, data: dict | None = None) -> str:
    """A field's path for a message, with the element's id where it has one."""
    if data is not None and isinstance(data, dict) and data.get("id") is not None:
        return f'{path} (id "{data["id"]}")'
    return path


def reported(problems: Sequence[str], here: str) -> bool:
    """Whether a problem names the field path `here` (an element's, such as `elements[2] (id "x")`) or a field under it."""
    return any(p.startswith((f"{here}.", f"{here}:")) for p in problems)


class Scene:
    """A scene ready to draw: its fields with defaults, its timing, its elements and camera with every cue a frame.

    `size`, `W`, `H`, `fps`, `voice_start`, `tail`; `frames` (how many there
    are) and `end` (the last); `elements` (`Element`s in drawing order);
    `beats` (`(frame, title)`); `camera` and `world` (made on first use, since
    a world can be large); `problems` (with `strict` false).
    """

    def __init__(
        self,
        data: dict,
        timing: Timing | dict | list | None = None,
        *,
        style: Any = None,
        folder: str | Path | None = None,
        strict: bool = True,
    ):
        from .styles import builtin_styles, get_style

        self.problems: list[str] = []
        self.data = {**copy.deepcopy(DEFAULTS), **copy.deepcopy(data)}
        if isinstance(self.data["music"], str):
            self.data["music"] = {"file": self.data["music"]}
        self.folder = Path(folder) if folder is not None else None
        self.name = self.folder.name if self.folder is not None else str(self.data.get("name", "demo"))
        self.timing = timing if isinstance(timing, Timing) else Timing(timing)
        if style is None:
            try:
                style = get_style(str(self.data.get("style", "")))
            except KeyError as e:
                self.problems.append(f"style: {e.args[0]}")
                style = builtin_styles()["words"]
        self.style = style
        try:
            self.size = core.parse_size(self.data["size"])
        except ValueError as e:
            self.problems.append(f"size: {e}")
            self.size = core.VERTICAL
        self.W, self.H = self.size
        self.fps = self._number("fps", DEFAULTS["fps"], 1, MAX_FPS, whole=True)
        self.voice_start = self._number("voice_start", DEFAULTS["voice_start"], 0, MAX_SECONDS * MAX_FPS, whole=True)
        self.tail = self._number("tail", DEFAULTS["tail"], 0, MAX_SECONDS)
        self._check_files()
        self.frames = self._length()
        self.end = self.frames - 1
        self.kinds = kinds_for(self.style)
        self._world: core.World | None = None
        self._camera: cam.Camera | None = None
        self._places: dict[str, Any] = {}
        self.elements = self._elements()
        self.beats = self._beats()
        if strict and self.problems:
            raise SpecError(self.problems)

    # ---- fields

    def _number(self, key: str, default: Any, low: float, high: float, whole: bool = False) -> Any:
        """A top-level number checked by `number`; its default, and a problem at its key, where it is not one."""
        try:
            return number(self.data.get(key, default), low, high, whole)
        except ValueError as e:
            self.problems.append(f"{key}: {e}")
            return default

    def _length(self) -> int:
        """How many frames the video has: to the last word's end plus the tail, or `length` seconds."""
        last = self.timing.last_end
        if self.data.get("length") is not None:
            try:
                return max(1, int(round(number(self.data["length"], 0, MAX_SECONDS) * self.fps)))
            except ValueError as e:
                self.problems.append(f"length: {e}; it is the video's seconds")
        if last is not None:
            return max(1, frame_of(last + self.tail, self.fps, self.voice_start) + 1)
        self.problems.append("timing: there are no words and no `length`; run `cutroom motion time` or give `length` in seconds")
        return max(1, int(round(10 * self.fps)))

    def path(self, name: str | None) -> Path | None:
        """A file named in the scene, relative to its folder, through `confined`: one outside the project folder raises `OutsideProject`."""
        if not name:
            return None
        return confined(name, self.folder)

    def _check_files(self) -> None:
        """Report every file the scene names that leads outside the project folder, at the field that names it."""
        named: list[tuple[str, Any]] = [("voice", self.data.get("voice")), ("timing", self.data.get("timing"))]
        music, sounds = self.data.get("music"), self.data.get("sounds")
        if isinstance(music, dict):
            named.append(("music.file", music.get("file")))
        if isinstance(sounds, dict):
            named.append(("sounds.folder", sounds.get("folder")))
        for i, el in enumerate(self.data.get("elements") or []):
            if isinstance(el, dict):
                # What a style's kind defaults lay under the element is checked as if the scene had written it
                el = {**self.style.defaults.get(str(el.get("kind")), {}), **el}
            if isinstance(el, dict) and el.get("file"):
                named.append((f"{where(f'elements[{i}]', el)}.file", el.get("file")))
        for field, name in named:
            if name and isinstance(name, (str, Path)):
                try:
                    self.path(name)
                except OutsideProject as e:
                    self.problems.append(f"{field}: {e.problems[0]}")

    @property
    def voice(self) -> Path | None:
        """The voice file, where the scene has one that exists inside the project folder."""
        try:
            p = self.path(self.data.get("voice"))
        except OutsideProject:
            return None
        return p if p is not None and p.exists() else None

    # ---- cues

    def cue(self, value: Any, path: str = "cue", until: bool = False) -> int:
        """A cue's frame; raises `KeyError` with a sentence saying what is wrong with it."""
        if isinstance(value, bool):
            raise KeyError(f"{path}: {value!r} is not a cue")
        if isinstance(value, (int, float)):
            return self._clamp(int(round(_frames(value, path))), until)
        if isinstance(value, str):
            if value == "start":
                return 0
            if value == "end":
                return self.frames if until else self.end
            raise KeyError(f'{path}: {value!r} is not a cue; a cue is "start", "end", {{"word": ...}}, {{"frame": n}}, or {{"time": s}}')
        if not isinstance(value, dict):
            raise KeyError(f"{path}: {value!r} is not a cue")
        off = int(_frames(value.get("off", 0), f"{path}.off"))
        if "frame" in value:
            return self._clamp(int(round(_frames(value["frame"], f"{path}.frame"))) + off, until)
        if "time" in value:
            return self._clamp(frame_of(_frames(value["time"], f"{path}.time"), self.fps, self.voice_start) + off, until)
        if "word" in value:
            word = str(value["word"])
            nth = value.get("nth", 0)
            if not isinstance(nth, int) or nth < 0:
                raise KeyError(f"{path}.nth: {nth!r} is not a count from 0")
            i = self.timing.find(word, nth)
            if i is None:
                said = self.timing.count(word)
                if said:
                    raise KeyError(f'{path}.nth: "{word}" is said {said} time{"s" * (said != 1)}; nth {nth} asks for the {_ordinal(nth + 1)}')
                near = self.timing.nearest(word)
                hint = f"; did you mean {' or '.join(repr(n) for n in near)}?" if near else ""
                raise KeyError(f'{path}.word: "{word}" is not in the timing{hint}')
            parts = [p for p in str(word).split() if norm(p)]
            if value.get("edge") == "end":
                seconds = float(self.timing.words[i + len(parts) - 1]["e"])
            else:
                seconds = float(self.timing.words[i]["s"])
            return self._clamp(frame_of(seconds, self.fps, self.voice_start) + off, until)
        raise KeyError(f"{path}: {value!r} is not a cue (no word, frame, or time)")

    def _clamp(self, f: int, until: bool) -> int:
        return max(0, min(self.frames if until else self.end, f))

    def word_frame(self, index: int, edge: str = "start") -> int:
        """The frame of the timing's word at `index`."""
        w = self.timing.words[index]
        return frame_of(float(w["e"] if edge == "end" else w["s"]), self.fps, self.voice_start)

    def seconds(self, f: int) -> float:
        """A frame's second in the video."""
        return f / self.fps

    # ---- elements, beats, places

    def _elements(self) -> list[Element]:
        out: list[Element] = []
        seen: set[str] = set()
        items = self.data.get("elements", [])
        if not isinstance(items, list):
            self.problems.append("elements: not a list")
            return out
        for i, data in enumerate(items):
            path = f"elements[{i}]"
            if not isinstance(data, dict):
                self.problems.append(f"{path}: not an object")
                continue
            here = where(path, data)
            if not data.get("id"):
                self.problems.append(f"{here}: no id; every element needs a unique `id`")
            elif str(data["id"]) in seen:
                self.problems.append(f'{here}: the id "{data["id"]}" is used twice')
            seen.add(str(data.get("id")))
            kind_name = data.get("kind")
            if kind_name not in self.kinds:
                self.problems.append(f"{here}.kind: unknown kind {kind_name!r}; the {self.style.name} style takes {', '.join(sorted(self.kinds))}")
                continue
            laid = self.style.defaults.get(kind_name)
            if laid:
                data = {**laid, **data}
            if self._bad_numbers(data, here):
                continue
            draw = self.kinds[kind_name]
            info = info_of(draw)
            for field_name in info.required:
                value = data.get(field_name)
                if value is None:
                    self.problems.append(f"{here}.{field_name}: missing; a {kind_name} needs it")
                elif isinstance(value, str) and not value.strip():
                    self.problems.append(f"{here}.{field_name}: blank; a {kind_name} needs it written out")
            if "at" not in data:
                self.problems.append(f"{here}.at: missing; every element starts on a cue")
                at = 0
            else:
                at = self._try_cue(data["at"], f"{here}.at")
            if "until" not in data:
                self.problems.append(f'{here}.until: missing; every element needs an end (a cue, or "end")')
                until = self.frames
            else:
                until = self._try_cue(data["until"], f"{here}.until", until=True)
                if until <= at:
                    self.problems.append(f"{here}.until: frame {until} is not after its at, frame {at}")
            self._check_colors(data, here)
            self._check_nested(data, here, (*CUE_KEYS, *info.cues))
            for key in info.cues:
                if key in data and data[key] is not None and not is_cue(data[key]):
                    self._try_cue(data[key], f"{here}.{key}")
            self._check_looks(data, here)
            out.append(Element(data, i, at, until, draw, self))
            self._check_fills(out[-1], here)
        stagger = self._number("stagger", self.style.stagger, 0, MAX_FPS * 10, whole=True)
        if stagger:
            moving = [el for el in out if el.layer > -100]
            for el, at in zip(moving, looks.staggered([el.at for el in moving], [el.until for el in moving], stagger)):
                el.at = at
        out.sort(key=lambda e: (e.layer, e.index))
        return out

    def _check_looks(self, data: dict, here: str) -> None:
        """The look fields an element sets (`looks`) read as they should: one sentence each where they do not."""
        for key in ("wobble", "rough"):
            value = data.get(key)
            if value is not None and value is not False and (isinstance(value, bool) or not isinstance(value, (int, float)) or not 0 <= value <= 80):
                self.problems.append(f"{here}.{key}: px from 0 to 80")
        texture = data.get("texture")
        if texture is not None and data.get("kind") == "shape" and texture not in looks.FILL_TEXTURES:
            self.problems.append(f"{here}.texture: {texture!r} is not a fill; the fills are {', '.join(looks.FILL_TEXTURES)}")
        ease = data.get("arrive_ease")
        if ease is not None and ease not in looks.EASE_NAMES:
            self.problems.append(f"{here}.arrive_ease: {ease!r}; the easings are {', '.join(looks.EASE_NAMES)}")
        if data.get("idle"):
            try:
                looks.idle_spec(data["idle"])
            except (ValueError, TypeError) as e:
                self.problems.append(f"{here}.idle: {e}")
        palette = self.style.palette
        for key in ("glow", "misprint", "torn"):
            value = data.get(key)
            role = value.get("color") if isinstance(value, dict) else value
            if key == "torn" and data.get("kind") != "shape":
                continue
            if isinstance(role, str) and role not in palette and role != "on-sheet":
                self.problems.append(f"{here}.{key}: {role!r} is not a color role of the {self.style.name} palette ({', '.join(palette.roles)})")

    def _bad_numbers(self, data: dict, here: str) -> bool:
        """Report each number of an element's that is read outside its draw (`ELEMENT_NUMBERS`) and is not one; whether any was not.

        `punch` and `shake` may also be `true` (the kind's own amount) or
        `false` and 0 (none).
        """
        bad = False
        for key, (low, high, whole) in ELEMENT_NUMBERS.items():
            value = data.get(key)
            if value is None or (key != "layer" and (isinstance(value, bool) or value == 0)):
                continue
            try:
                number(value, low, high, whole)
            except ValueError as e:
                self.problems.append(f"{here}.{key}: {e}")
                bad = True
        return bad

    def hook_problems(self, known: Sequence[str] = ()) -> list[str]:
        """Run every element's sound, camera, and motion hooks, and say which failed: one sentence an element, unless `known` names it already.

        A hook runs once an element (`elements.hooked`) and a failed one
        gives nothing, so the camera, the sound, and the checks never meet
        its error. The hooks run here, not when the scene is read, since
        some need the world, which is made on first use. An element whose
        own fields are reported already is not reported again for a hook
        its bad field broke.
        """
        out = []
        for el in self.elements:
            for hook in (events_of, impulses_of, busy_of):
                hook(el, self)
            here = where(f"elements[{el.index}]", el.data)
            if el.failures and not reported(known, here):
                out.append(f"{here}: {'; '.join(el.failures)}")
        return out

    def _try_cue(self, value: Any, path: str, until: bool = False) -> int:
        try:
            return self.cue(value, path, until)
        except (KeyError, ValueError, TypeError) as e:
            self.problems.append(e.args[0] if isinstance(e, KeyError) else f"{path}: {e}")
            return 0 if not until else self.frames

    def _check_colors(self, data: dict, here: str) -> None:
        """Every color an element names is a role of the style's palette."""
        palette = self.style.palette
        for key in COLOR_KEYS:
            value = data.get(key)
            # `on-sheet` falls back to `ink` in every palette (`core.Palette`), so a scene of shared kinds names it under any style
            if isinstance(value, str) and value not in palette and value != "on-sheet":
                self.problems.append(f"{here}.{key}: {value!r} is not a color role of the {self.style.name} palette ({', '.join(palette.roles)})")
        for key in ("gradient", "duotone"):
            roles = data.get(key)
            for j, value in enumerate(roles if isinstance(roles, list) else []):
                if not isinstance(value, str) or (value not in palette and value != "on-sheet"):
                    self.problems.append(f"{here}.{key}[{j}]: {value!r} is not a color role of the {self.style.name} palette ({', '.join(palette.roles)})")

    def _check_fills(self, el: Element, here: str) -> None:
        """Letters on a fill of their element's own (a plate, a tag; `KindInfo.fills`) read on it in the palette (`PLATE_CONTRAST`)."""
        palette = self.style.palette
        try:
            pairs = el.info.fills(el) if el.info.fills is not None else []
        except Exception:  # a kind's own declaration; one that cannot be read leaves nothing to check
            pairs = []
        for letters, fill in pairs:
            if not all(r in palette or r == "on-sheet" for r in (letters, fill)):
                continue
            ratio = core.contrast(palette.get(letters), palette.get(fill))
            if ratio < PLATE_CONTRAST:
                self.problems.append(
                    f"{here}: {letters} type on {fill} reads at {ratio:.1f}:1 in the {self.style.name} palette; "
                    f"it wants {PLATE_CONTRAST:g}:1 or more (on-sheet is the type color for a sheet plate)"
                )

    def _check_nested(self, data: Any, here: str, keys: Sequence[str] = CUE_KEYS, top: bool = True) -> None:
        """Every cue under one of `keys` resolves (a card line's `at`, a mover's `end`, a kind's declared cue fields); the element's own `at` and `until` are resolved already.

        A top-level field the kind declares a cue that is not shaped like
        one is reported by the caller, as `at` and `until` are.
        """
        if isinstance(data, dict):
            for k, v in data.items():
                if top and k in ("at", "until"):
                    continue
                if k in keys and is_cue(v):
                    self._try_cue(v, f"{here}.{k}")
                elif isinstance(v, (dict, list)):
                    self._check_nested(v, f"{here}.{k}", keys, False)
        elif isinstance(data, list):
            for j, v in enumerate(data):
                self._check_nested(v, f"{here}[{j}]", keys, False)

    def _beats(self) -> list[tuple[int, str]]:
        out: list[tuple[int, str]] = []
        beats = self.data.get("beats") or []
        if not isinstance(beats, list):
            self.problems.append(f"beats: {beats!r} is not a list of beats")
            return out
        for i, beat in enumerate(beats):
            if not isinstance(beat, dict):
                self.problems.append(f"beats[{i}]: not an object")
                continue
            f = self._try_cue(beat.get("at", "start"), f"beats[{i}].at")
            out.append((f, str(beat.get("title", f"beat {i + 1}"))))
        return sorted(out)

    def beat_at(self, f: int) -> str:
        """The title of the beat a frame is in."""
        title = ""
        for start, name in self.beats:
            if start <= f:
                title = name
            else:
                break
        return title

    def element(self, element_id: str) -> Element | None:
        """An element by its id."""
        for el in self.elements:
            if el.id == element_id:
                return el
        return None

    def place_given(self, place: Any) -> Any:
        """A place as the world reads it: an element's id followed to the place that element stands at (its `place`, else its path's last point)."""
        for _ in range(8):
            el = self.element(place) if isinstance(place, str) else None
            if el is None:
                break
            target = el.get("place")
            if target is None and el.get("path"):
                target = el.get("path")[-1]
            if target is None:
                raise KeyError(f'the element "{place}" has no place of its own to point at')
            place = target
        return place

    def place(self, place: Any) -> tuple[float, float]:
        """A place as world pixels: an element's id means that element's place."""
        if isinstance(place, str) and place in self._places:
            return self._places[place]
        p = self.world.to_world(self.place_given(place))
        if isinstance(place, str) and self.element(place) is not None:
            self._places[place] = p
        return p

    def active(self, f: int) -> list[Element]:
        """The elements drawn at frame `f`, in drawing order."""
        return [el for el in self.elements if el.visible(f)]

    # ---- world and camera

    @property
    def world(self) -> core.World:
        """The style's world for this scene, made on first use."""
        if self._world is None:
            try:
                self._world = self.style.world(self.data, self.size)
            except Exception as e:  # a style's world is its own code or data; a failure is a problem, never a traceback in check
                self.problems.append(f"world: the {self.style.name} style could not build its world: {type(e).__name__}: {e}")
                self._world = core.PlainWorld(self.size, self.style.palette.get("paper"))
        return self._world

    @property
    def camera(self) -> cam.Camera:
        """The camera, its keys resolved, made on first use (it needs the world's views)."""
        if self._camera is None:
            self._camera = self._make_camera()
        return self._camera

    def view_of(self, spec: Any) -> core.View:
        """A camera key's view: a named view, or `{"at": place, "zoom": z}` where `at` may be an element's id.

        An element's id is swapped for the place that element stands at and
        the world reads the view as it reads any other, so its own rules
        hold however the place is named (the theater frames the figures at a
        named place and never pulls out past zoom 1).
        """
        if isinstance(spec, dict) and isinstance(spec.get("at"), str) and self.element(spec["at"]) is not None:
            spec = {**spec, "at": self.place_given(spec["at"])}
        view = self.world.view(spec)
        if not (all(math.isfinite(v) for v in view) and view.zoom > 0):
            raise ValueError(f"zoom {view.zoom:g} at ({view.cx:g}, {view.cy:g}) is no view; a zoom is above 0")
        return view

    def _make_camera(self) -> cam.Camera:
        home = self.world.home()
        moves: list[cam.Move] = []
        punches: list[cam.Impulse] = []
        shakes: list[cam.Impulse] = []
        for i, key in enumerate(self.data.get("camera", []) or []):
            path = f"camera[{i}]"
            if not isinstance(key, dict):
                self.problems.append(f"{path}: not an object")
                continue
            unknown = [k for k in key if k not in CAMERA_KEYS and not str(k).startswith("_")]
            if unknown:
                self.problems.append(f"{path}: not a camera key: {', '.join(map(repr, unknown))}; a key takes {', '.join(CAMERA_KEYS)} (a zoom goes in `view`)")
            f = self._try_cue(key.get("at", "start"), f"{path}.at")
            dur = self._key_number(key, path, "dur", 0 if f == 0 and "view" in key and i == 0 else MOVE_FRAMES, 0, MAX_SECONDS * MAX_FPS)
            arc = self._key_number(key, path, "arc", 0.0, 0, 1)
            if dur is None or arc is None:
                continue
            if "view" in key:
                try:
                    view = self.view_of(key["view"])
                except (KeyError, ValueError, TypeError) as e:
                    self.problems.append(f"{path}.view: {e.args[0] if e.args else e}")
                    continue
                if f == 0 and dur == 0:
                    home = view
                else:
                    moves.append(cam.Move(f, int(dur), view, str(key.get("ease", "smooth")), arc))
            for name, low, high, last, impulses in (("punch", 0.1, 10, 18, punches), ("shake", 0, 500, 10, shakes)):
                amount = self._key_number(key, path, name, None, low, high) if name in key else None
                if amount is not None:
                    impulses.append(cam.Impulse(f, int(key.get("dur", last)), amount))
        for el in self.elements:
            for imp in impulses_of(el, self):
                target = punches if imp.what == "punch" else shakes
                target.append(cam.Impulse(imp.frame, imp.dur, imp.amount))
        drift = self._number("drift", self.style.drift, 0, 0.2)
        return cam.Camera(home, moves, punches, shakes, drift=drift, seed=cam.fly_seed(self.name), fps=self.fps)

    def _key_number(self, key: dict, path: str, name: str, default: Any, low: float, high: float) -> Any:
        """One of a camera key's numbers checked by `number`; nothing, and a problem at it, where it is not one."""
        try:
            return number(key.get(name, default), low, high)
        except ValueError as e:
            self.problems.append(f"{path}.{name}: {e}")
            return None

    def drop_world(self) -> None:
        """Let the world go until its next use: a render's parent keeps only the camera and the sound once its workers draw."""
        self._world = None


ORDINALS = ("first", "second", "third", "fourth", "fifth", "sixth", "seventh", "eighth", "ninth", "tenth")


def _frames(value: Any, path: str) -> float:
    """A cue's number (a frame, a second, an offset) checked finite; a `KeyError` at its path where it is not."""
    try:
        return number(value, -math.inf, math.inf)
    except ValueError as e:
        raise KeyError(f"{path}: {e}") from None


def _ordinal(n: int) -> str:
    """A count from 1 as an ordinal for a message: `first` to `tenth`, then `time number 11` and on."""
    return ORDINALS[n - 1] if 1 <= n <= len(ORDINALS) else f"time number {n}"


def read_json(path: Path) -> Any:
    """A JSON file, or a `SpecError` naming the file and the line its syntax breaks on."""
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        raise SpecError([f"{path.name}: line {e.lineno}, column {e.colno}: {e.msg}"]) from None


def load(folder: str | Path, strict: bool = True) -> Scene:
    """A scene folder's `scene.json` and its timing, as a `Scene`."""
    folder = confined(folder)
    scene_file = folder / "scene.json" if folder.is_dir() else folder
    if scene_file.name != "scene.json" or not scene_file.exists():
        raise SpecError([f"{scene_file}: no scene file; make one with `cutroom motion new STYLE --name NAME`"])
    folder = scene_file.parent
    data = read_json(scene_file)
    if not isinstance(data, dict):
        raise SpecError(["scene.json: not an object"])
    timing_name = data.get("timing", DEFAULTS["timing"])
    try:
        timing_path = confined(timing_name, folder) if timing_name else None
    except OutsideProject:
        timing_path = None
    timing = read_json(timing_path) if timing_path is not None and timing_path.exists() else None
    return Scene(data, timing, folder=folder, strict=strict)


def validate(data: dict, timing: Any = None, style: Any = None, folder: str | Path | None = None) -> list[str]:
    """Every problem with a scene, each a line saying where; none for a scene that draws."""
    return problems_of(Scene(data, timing, style=style, folder=folder, strict=False))


def problems_of(scene: Scene) -> list[str]:
    """Every problem with a scene read without `strict`: its fields', its camera's, and each place its elements name.

    A place field (`KindInfo.places`) holds one place, or a list of them
    where its items are not all numbers (`[x, y]` is one place).
    """
    _ = scene.camera
    problems = list(scene.problems)
    problems += scene.hook_problems(problems)
    for el in scene.elements:
        here = where(f"elements[{el.index}]", el.data)
        for key in el.info.places:
            value = el.get(key)
            many = isinstance(value, list) and not all(isinstance(v, (int, float)) for v in value)
            for path, place in [(f"{key}[{j}]", p) for j, p in enumerate(value)] if many else [(key, value)]:
                if place is None:
                    continue
                try:
                    scene.place(place)
                except (KeyError, ValueError, TypeError) as e:
                    problems.append(f"{here}.{path}: {e.args[0] if e.args else e}")
    return problems
