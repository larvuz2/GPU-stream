# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Frames of a scene: one at a time, as labeled contact sheets, measured by the checks, and as the finished video.

A frame is drawn in five steps: the world as the camera sees it, every
element on screen in drawing order (`Element.visible`), the style's
`overlay` where it has one, the style's grain and specks over all of it,
and a clip to bytes. A `Renderer` keeps the canvas
and a bounded cache of pieces between frames, so a piece is made once and a
long video's memory stays flat.

A render runs `check` first and refuses a scene with any problem before it
starts or writes anything: a style draws a stand-in where its check reports
what it stands in for, so the stand-in never ships unannounced. The full
render then splits the frames into one contiguous range per worker.
Each worker is a process of its own (`python -m motionkit.render`, started
by path rather than by `multiprocessing`, so a render runs the same from the
command, a test, or a notebook, and started in the scripts folder with the
project named by `CUTROOM_HOME`, so the project folder is never on its
import path and a `numpy.py` a project carries is never imported) that
loads the scene from its folder, draws
its range, reports its count in a small file, and pipes raw frames to its
own FFmpeg, which encodes them as one H.264 segment (libx264, yuv420p). The
segments are joined without re-encoding (the concat demuxer) and the sound
is muxed in as `common.encode_sound` made it, with the index at the front (`+faststart`).
Nothing holds more than a frame and the cache, so a video of any length
renders in the same memory. Before the workers start, a few frames are
timed and the minutes it should take are printed, then a progress line
every few seconds.

How many workers run is bounded by what the machine gives this process, not
by its cores (`worker_count`): the CPUs it may run on (its affinity, and a
control group's CPU quota), and the memory free to it (the system's
available memory, and a control group's limit less its use). A worker is
counted at the parent's own peak once it has timed its frames (it loads and
draws the same scene), plus a piece cache filled to its budget and its
encoder (x264 takes about 200 bytes a pixel at 1080x1920: 343 MB with one
thread, 476 MB with its default). The parent lets its world go before they
start (`Scene.drop_world`); the sound and the camera need none.

`directions` draws one scene's frames under several styles, a sheet a style
and one sheet of them all, without a voice: the timing is the scene's own,
else a script beside it made up into one, else its cue words in order
(`made_up_timing`). A style is drawn without the elements whose kind it
lacks and says which; one that cannot draw the scene at all is skipped with
its reason, so one bad candidate never costs the rest.

A worker that fails ends the render at once (`wait_for`): the rest are
stopped, not waited for. The render's cleanup (stop the workers, remove the
work folder) runs on a SIGTERM too, which it turns into `SystemExit` while
it runs; a worker stops by itself once the render that started it is gone,
however it went. The work folder is named for the render's process
(`.render-PID-...`), so a render clears the folders that killed renders of
the same scene left (`clear_stale`).

A glimpse (`glimpse=True`) is the same video at half size (`glimpse_size`)
from the quickest encoder (`common.GLIMPSE_ENCODER`), each even frame drawn
once and shown twice: about a third of the time, for judging before the
real render.

The checks (`check`) read the scene, not the video: every field and cue
resolves, every element ends and draws (each once, alone, at the frame it
settles on), the sound's files are plain media files and its names known
(`sound.problems`), the style's own checks (`Style.problems`) pass, and,
once every element draws, text stays on the frame and inside the safe area
wherever the camera rests (`text_problems`) and no stretch of more than
1.5 s passes with nothing arriving, leaving, or moving.
"""

from __future__ import annotations

import gc
import math
import os
import re
import resource
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path
from typing import Any, Callable, Sequence

import cv2
import numpy as np
from common import GLIMPSE_ENCODER, encode_sound, glimpse_of
from PIL import Image, ImageDraw

from . import camera as cam
from . import core, looks
from .core import View
from .elements import Ctx, Element, busy_of, kinds_for
from .spec import ROOT_VARIABLE, Scene, SpecError, confined, load, problems_of, project_root, reported, where, written

STILL_GAP = 1.5
TILE_WIDTH_VERTICAL = 360
TILE_WIDTH_HORIZONTAL = 480
ENCODER = ["-c:v", "libx264", "-preset", "fast", "-crf", "18", "-pix_fmt", "yuv420p"]
CACHE_BYTES = 320 * 1024 * 1024
ENCODER_BYTES_PER_PIXEL = 200


class RenderError(Exception):
    """An element that failed to draw, named with its frame."""


class Renderer:
    """Draws a scene's frames one at a time, keeping its canvas and pieces between them."""

    def __init__(self, scene: Scene, cache_bytes: int = CACHE_BYTES):
        self.scene = scene
        self.canvas = np.zeros((scene.H, scene.W, 3), np.float32)
        self.cache = core.PieceCache(cache_bytes)
        self.grain = scene.style.make_grain(scene.size)
        self.textures = looks.FrameTextures(scene.style.texture, scene.size) if scene.style.texture else None

    def frame(self, f: int, marks: list | None = None) -> np.ndarray:
        """Frame `f` as `uint8` RGB, `H x W x 3`; `marks` collects what each element covered, for the checks."""
        scene = self.scene
        view = scene.camera.at(f)
        canvas = self.canvas
        scene.world.draw(canvas, view, f)
        ctx = Ctx(scene, canvas, f, view, self.cache, marks)
        for el in scene.elements:
            if el.visible(f):
                try:
                    el.draw(ctx, el)
                except Exception as e:
                    raise RenderError(f'element "{el.id}" ({el.kind}) at frame {f}: {type(e).__name__}: {e}') from e
        if scene.style.overlay is not None:
            try:
                scene.style.overlay(ctx, canvas, f)
            except Exception as e:
                raise RenderError(f"the {scene.style.name} overlay at frame {f}: {type(e).__name__}: {e}") from e
        if self.textures is not None:
            self.textures.apply(canvas)
        self.grain.apply(canvas, f)
        np.clip(canvas, 0, 255, out=canvas)
        return canvas.astype(np.uint8)


# ---------------------------------------------------------------- contact sheets


def label_font(size: int) -> Any:
    """The face a sheet's labels are written in."""
    return core.font("type-bold", size)


def contact_sheet(images: Sequence[np.ndarray], labels: Sequence[str], out: str | Path, *, columns: int | None = None, tile_width: int | None = None, title: str = "") -> Path:
    """Tile frames into one JPEG, each with its label under it, and an optional title over all of them."""
    if not images:
        raise ValueError("a contact sheet needs at least one frame")
    h0, w0 = images[0].shape[:2]
    vertical = h0 > w0
    tile_w = tile_width or (TILE_WIDTH_VERTICAL if vertical else TILE_WIDTH_HORIZONTAL)
    tile_h = int(round(h0 * tile_w / w0))
    columns = columns or (min(4, len(images)) if vertical else min(3, len(images)))
    rows = math.ceil(len(images) / columns)
    gap, bar = 12, 34
    head = 46 if title else 0
    sheet = Image.new("RGB", (columns * tile_w + (columns + 1) * gap, head + rows * (tile_h + bar + gap) + gap), (34, 34, 36))
    draw = ImageDraw.Draw(sheet)
    if title:
        draw.text((gap, 12), title, fill=(235, 235, 235), font=label_font(24))
    for i, (img, text) in enumerate(zip(images, labels)):
        r, c = divmod(i, columns)
        x = gap + c * (tile_w + gap)
        y = head + gap + r * (tile_h + bar + gap)
        tile = cv2.resize(img, (tile_w, tile_h), interpolation=cv2.INTER_AREA)
        sheet.paste(Image.fromarray(tile), (x, y))
        draw.rectangle([x, y + tile_h, x + tile_w, y + tile_h + bar], fill=(18, 18, 20))
        draw.text((x + 8, y + tile_h + 7), text, fill=(230, 230, 230), font=label_font(17))
    return written(out, lambda temp: sheet.save(temp, quality=88))


def frame_label(scene: Scene, f: int) -> str:
    """A frame's label on a sheet: its number, its second, and its beat."""
    beat = scene.beat_at(f)
    label = f"f{f}  {scene.seconds(f):.2f}s"
    return f"{label}  {beat}"[:40] if beat else label


def pick_frames(scene: Scene, count: int = 12) -> list[int]:
    """Frames worth looking at, `count` of them: each element once it is whole (just before it leaves), then frames spread over the video.

    A frame just before an element leaves shows everything it builds (every
    word of a phrase, every letter, a drawn line whole), which is what a
    sheet is read for; frames spread evenly fill in the moves between. The
    first element to arrive and the last are always among them, so a scene
    of many elements never loses its opening to the spacing, and a frame
    with nothing on it but the field (a backdrop counts as field) is never
    picked while one with something on it is there to pick.
    """
    count = max(1, count)
    shown = [el for el in scene.elements if el.layer > -100] or list(scene.elements)

    def whole(el: Element) -> int:
        return max(0, min(scene.end, max(el.at + 8, min(el.until, scene.frames) - 4)))

    def busy(f: int) -> bool:
        return any(el.visible(f) for el in shown)

    candidates = sorted({whole(el) for el in shown})
    candidates = [f for f in candidates if busy(f)] or candidates
    ends = [whole(min(shown, key=lambda el: (el.at, el.index))), whole(max(shown, key=lambda el: (el.at, el.index)))] if shown else []
    must = sorted({f for f in ends if f in candidates})[:count]
    rest = [f for f in candidates if f not in must]
    room = count - len(must)
    if len(rest) >= room:
        spread = {rest[round(i * (len(rest) - 1) / max(1, room - 1))] for i in range(room)} if room > 0 else set()
        return sorted(set(must) | spread)
    picks = set(candidates)
    k = 0
    while len(picks) < count and k < count * 4:
        k += 1
        n = count - len(candidates) + k
        for c in (round((i + 0.5) * scene.end / n) for i in range(n)):
            if len(picks) >= count:
                break
            if all(abs(c - p) > scene.fps * 0.4 for p in picks) and (busy(c) or not shown):
                picks.add(c)
    return sorted(picks)


def stills(scene: Scene, out: str | Path, frames: Sequence[int] | None = None, count: int = 12, title: str = "", tile_width: int | None = None) -> Path:
    """A labeled contact sheet of a scene's frames: the chosen ones, or `count` picked across it."""
    picks = list(frames) if frames else pick_frames(scene, count)
    renderer = Renderer(scene)
    images = [renderer.frame(max(0, min(scene.end, f))) for f in picks]
    return contact_sheet(images, [frame_label(scene, f) for f in picks], out, tile_width=tile_width, title=title)


def demo_scene(style: Any, horizontal: bool = False) -> Scene:
    """A style's built-in demo as a scene, vertical or horizontal."""
    if style.demo is None:
        raise SpecError([f"the {style.name} style has no demo"])
    data, timing = style.demo()
    data = dict(data)
    data["style"] = style.name
    data["size"] = "1920x1080" if horizontal else "1080x1920"
    data.setdefault("name", f"{style.name}-demo")
    return Scene(data, timing, style=style)


def preview(style: Any, out: str | Path, *, horizontal: bool = False, frames: Sequence[int] | None = None, count: int = 12) -> Path:
    """A style's demo scene as a labeled contact sheet, no voice needed."""
    scene = demo_scene(style, horizontal)
    title = f"{style.title} ({style.name})  {scene.W}x{scene.H}  {scene.frames} frames"
    return stills(scene, out, frames, count, title)


def made_up_timing(folder: Path, data: dict) -> dict:
    """A scene's timing where it has none: `script.txt` beside it made up into one, else its cue words in the order they first land.

    The cue words are each said as often as the scene's `nth` asks (`nth`
    2 needs the word three times), so every cue resolves.
    """
    from .timing import fake_timing

    script = folder / "script.txt"
    if script.is_file():
        return fake_timing(confined(script).read_text(encoding="utf-8"))
    counts: dict[str, int] = {}
    order: list[str] = []

    def visit(value: Any) -> None:
        if isinstance(value, dict):
            if isinstance(value.get("word"), str):
                word = value["word"]
                nth = value.get("nth", 0)
                times = int(nth) + 1 if isinstance(nth, int) and 0 <= nth < 50 else 1
                if word not in counts:
                    order.append(word)
                counts[word] = max(counts.get(word, 0), times)
            for v in value.values():
                visit(v)
        elif isinstance(value, list):
            for v in value:
                visit(v)

    visit(data.get("camera", []))
    visit(data.get("elements", []))
    words = order + [word for word in order for _ in range(counts[word] - 1)]
    return fake_timing(" ".join(words) + ".")


SHARED_ROLES = ("paper", "ink", "accent", "sheet", "on-sheet")
# The most frames a direction's row holds: a sheet of more is too small to read
MAX_DIRECTION_FRAMES = 12


def stand_in_roles(roles: Sequence[str], own: Any, style: Any) -> dict[str, str]:
    """For each color role a candidate style lacks, the shared role it is drawn as: the one nearest it in the scene's own style.

    A scene written for one style names that style's roles (`cream`,
    `glow`); under another style each is drawn as whichever of the shared
    roles (`SHARED_ROLES`) its color sat closest to in the scene's own
    palette, so a light role stays light and an accent stays the accent,
    rather than every unknown role turning to ink. Without the scene's own
    style to compare against, a role is drawn as `ink`.
    """
    out = {}
    for role in roles:
        if own is not None and role in own.palette:
            color = np.array(own.palette[role], np.float32)
            out[role] = min(SHARED_ROLES, key=lambda r: float(np.sum((np.array(own.palette.get(r), np.float32) - color) ** 2)))
        else:
            out[role] = "ink"
    return out


def letterboxed(img: np.ndarray, shape: Sequence[int]) -> np.ndarray:
    """A frame fitted inside a tile of another frame's shape, centered on the sheet's gray, so scenes of two sizes share a sheet."""
    if img.shape == tuple(shape):
        return img
    h, w = int(shape[0]), int(shape[1])
    k = min(w / img.shape[1], h / img.shape[0])
    fit = cv2.resize(img, (max(1, round(img.shape[1] * k)), max(1, round(img.shape[0] * k))), interpolation=cv2.INTER_AREA)
    out = np.full((h, w, 3), 34, np.uint8)
    y, x = (h - fit.shape[0]) // 2, (w - fit.shape[1]) // 2
    out[y : y + fit.shape[0], x : x + fit.shape[1]] = fit
    return out


def _direction_source(folder: Path) -> tuple[dict, dict]:
    """A scene folder's scene data and its timing, made up where it has none; `SpecError` with a sentence where either does not read."""
    from .spec import read_json

    scene_file = folder / "scene.json"
    if not scene_file.is_file():
        raise SpecError([f"{scene_file}: no scene file; make one with `cutroom motion new STYLE --name NAME`"])
    data = read_json(scene_file)
    if not isinstance(data, dict):
        raise SpecError([f"{scene_file}: not an object; a scene is {{\"style\": ..., \"elements\": [...]}}"])
    name = data.get("timing") or "timing.json"
    if not isinstance(name, str):
        raise SpecError([f"{scene_file}: timing: {name!r} is not a file name, such as \"timing.json\""])
    timing_file = confined(name, folder)
    return data, read_json(timing_file) if timing_file.is_file() else made_up_timing(folder, data)


def directions(
    folders: str | Path | Sequence[str | Path],
    style_names: Sequence[str] | None = None,
    out: str | Path | None = None,
    frames: Sequence[int] | None = None,
    count: int = 4,
    log: Any = print,
) -> list[Path]:
    """Candidate looks side by side: a row a direction on one combined sheet, and a sheet of each row beside it.

    Two forms. One scene and several styles draws that scene's frames in
    each style (the scene's own `style` set aside), so the directions differ
    in palette, type, texture, and motion; several scene folders draw each
    in its own style (or in each of `style_names`, where given), so they can
    differ in composition too. With no `timing.json` a scene's timing is
    made up (`made_up_timing`), so no voice is needed. The rows of one scene
    draw the same frames: the ones asked for, else `count` picked from its
    first row (`pick_frames`); each scene of several picks its own. A row of
    several scenes is named `SCENE-STYLE`, or the scene's name alone where
    the style has the same one.

    Where a style lacks a kind the scene uses, those elements are left out
    and the row's line in the log says which; a color role it lacks is drawn
    as the nearest shared role (`stand_in_roles`) and said too. A style that
    does not load, or cannot draw the scene at all (a map with no region, a
    draw that raises), is said and skipped, so one candidate never stops the
    others. The combined sheet is named for its rows
    (`directions-words-board.jpg`), so a later round never overwrites the
    sheet a choice was made from. Returns the sheets written, the combined
    one last; `SpecError` where nothing could be drawn or an argument is out
    of range.
    """
    import dataclasses
    import hashlib

    from .spec import COLOR_KEYS, Timing
    from .styles import get_style

    many = [folders] if isinstance(folders, (str, Path)) else list(folders)
    if not many:
        raise SpecError(["directions needs a scene folder"])
    if not 1 <= count <= MAX_DIRECTION_FRAMES:
        raise SpecError([f"--count {count}: a direction shows 1 to {MAX_DIRECTION_FRAMES} frames"])
    if len(many) == 1 and not style_names:
        raise SpecError(["--styles names the styles to draw one scene in, such as --styles words,board (or give several scene folders)"])
    scenes = [confined(f) for f in many]
    sources = [_direction_source(f) for f in scenes]
    target = confined(out) if out else (scenes[0] / "directions" if len(scenes) == 1 else scenes[0].parent / "directions")
    sheets: list[Path] = []
    drawn: list[tuple[str, list[np.ndarray], list[str]]] = []
    for folder, (data, timing) in zip(scenes, sources):
        own_name = data.get("style")
        try:
            own = get_style(str(own_name)) if isinstance(own_name, str) else None
        except KeyError:
            own = None
        names = list(style_names) if style_names else [str(own_name)]
        picks = list(frames) if frames else None
        for name in names:
            row = name if len(scenes) == 1 or folder.name == name else f"{folder.name}-{name}"
            try:
                style = get_style(name)
            except KeyError as e:
                log(f"{row}: the style does not load, skipped: {str(e.args[0]).strip().splitlines()[-1]}")
                continue
            raw = [d for d in data.get("elements", []) if isinstance(d, dict)] if isinstance(data.get("elements"), list) else []
            elements_ = [{**style.defaults.get(str(d.get("kind")), {}), **d} for d in raw]
            kinds = kinds_for(style)
            lacking = sorted({str(d.get("kind")) for d in elements_ if d.get("kind") not in kinds})
            named = [d.get(key) for d in elements_ for key in COLOR_KEYS] + [r for d in elements_ for key in ("gradient", "duotone") if isinstance(d.get(key), list) for r in d[key]]
            missing = sorted({r for r in named if isinstance(r, str) and r not in style.palette and r != "on-sheet"})
            stand_ins = stand_in_roles(missing, own, style)
            if stand_ins:
                style = dataclasses.replace(style, palette=style.palette.extend(**{r: style.palette.hex(s) if s in style.palette else style.palette.hex("ink") for r, s in stand_ins.items()}))
            notes = [f"lacks the kinds {', '.join(lacking)} (left out)"] if lacking else []
            notes += [f"lacks the color roles {', '.join(f'{r} (drawn as {s})' for r, s in stand_ins.items())}"] if stand_ins else []
            try:
                scene = Scene({**data, "style": style.name}, Timing(timing), style=style, folder=folder, strict=False)
                chosen = picks if picks is not None else pick_frames(scene, count)
                renderer = Renderer(scene)
                images = [renderer.frame(max(0, min(scene.end, f))) for f in chosen]
            except Exception as e:  # a candidate style is code of its own; one that fails is skipped with its reason
                reason = e.args[0] if isinstance(e, KeyError) and e.args else e
                log(f"{row}: cannot draw this scene, skipped: {type(e).__name__}: {reason}")
                continue
            picks = chosen
            log(f"{row}: {'; '.join(notes) if notes else 'draws every element'}")
            title = f"{style.title} ({style.name})  {folder.name}  {scene.W}x{scene.H}"
            sheets.append(contact_sheet(images, [frame_label(scene, f) for f in chosen], target / f"{row}.jpg", columns=len(images), title=title))
            drawn.append((row, images, [f"{row}  f{f}" for f in chosen]))
    if not drawn:
        raise SpecError(["no direction could be drawn; see the lines above"])
    rows = [row for row, _, _ in drawn]
    columns = max(len(images) for _, images, _ in drawn)
    shape = drawn[0][1][0].shape
    tiles: list[np.ndarray] = []
    labels: list[str] = []
    for _, images, names in drawn:
        tiles += [letterboxed(img, shape) for img in images] + [np.full(shape, 34, np.uint8)] * (columns - len(images))
        labels += names + [""] * (columns - len(images))
    vertical = tiles[0].shape[0] > tiles[0].shape[1]
    width = (TILE_WIDTH_VERTICAL if vertical else TILE_WIDTH_HORIZONTAL) * 2 // 3
    name = "directions-" + "-".join(rows)
    if len(name) > 96:
        name = name[:80] + "-" + hashlib.sha1(name.encode()).hexdigest()[:8]
    title = f"{scenes[0].name}: {', '.join(rows)}" if len(scenes) == 1 else ", ".join(rows)
    sheets.append(contact_sheet(tiles, labels, target / f"{name}.jpg", columns=columns, tile_width=width, title=title))
    return sheets


# ---------------------------------------------------------------- checks


def unsafe_reason(box: core.Box, size: Sequence[int], give: Sequence[float] = (0.0, 0.0)) -> str | None:
    """What is wrong with where text sits, or nothing: off the frame, inside the margin (`core.safe_margin`), or in a vertical frame's unsafe bands.

    `give` is how far into the margin text may come, across and down: the
    part of a drifting camera's breath the margin absorbs
    (`core.breath_split`). Leaving the frame is never given.
    """
    w, h = size
    slack = 2
    if box.x0 < -slack or box.y0 < -slack or box.x1 > w + slack or box.y1 > h + slack:
        return f"runs off the frame (x {box.x0:.0f} to {box.x1:.0f}, y {box.y0:.0f} to {box.y1:.0f} of {w}x{h})"
    safe = core.safe_box(size)
    margin = core.safe_margin(size)
    safe = core.Box(safe.x0 - give[0], safe.y0 - give[1], safe.x1 + give[0], safe.y1 + give[1])
    if box.x0 < safe.x0 - slack or box.x1 > safe.x1 + slack:
        return f"comes within {margin:.0f} px of a side (x {box.x0:.0f} to {box.x1:.0f}, keep within {safe.x0:.0f} to {safe.x1:.0f})"
    vertical = core.is_vertical(size)
    if box.y0 < safe.y0 - slack:
        if vertical:
            return f"reaches into the top tenth, where the platform's buttons sit (top at y {box.y0:.0f}, keep below {safe.y0:.0f})"
        return f"comes within {margin:.0f} px of the top (top at y {box.y0:.0f}, keep below {safe.y0:.0f})"
    if box.y1 > safe.y1 + slack:
        if vertical:
            return f"reaches into the bottom fifth, where captions and buttons sit (bottom at y {box.y1:.0f}, keep above {safe.y1:.0f})"
        return f"comes within {margin:.0f} px of the bottom (bottom at y {box.y1:.0f}, keep above {safe.y1:.0f})"
    return None


def still_stretches(scene: Scene, gap: float = STILL_GAP) -> list[tuple[int, int]]:
    """Stretches of more than `gap` seconds in which nothing arrives, leaves, or moves, as `(first, last)` frames."""
    if getattr(scene.world, "moves", False):
        return []
    spans: list[tuple[int, int]] = []
    for el in scene.elements:
        spans.extend(busy_of(el, scene))
    spans.extend(scene.camera.moving())
    spans.sort()
    limit = int(round(gap * scene.fps))
    out = []
    reach = 0
    for start, end in spans:
        if start - reach > limit:
            out.append((reach, start))
        reach = max(reach, end)
    if scene.end - reach > limit:
        out.append((reach, scene.end))
    return out


def folded(problems: Sequence[str], least: int = 3) -> list[str]:
    """Problems with one line for each sentence that repeats across elements or frames, saying how many more there are.

    Two problems are the same where they differ only in which element they
    name (`elements[3] (id "rain3")`, or a quoted id); `least` of them
    or more become the first, with "(and N more like it)", so 150 copies of
    one mistake read as one line.
    """
    pattern = re.compile(r'elements\[\d+\](?: \(id "[^"]*"\))?|"[^"]*"')
    groups: dict[str, list[str]] = {}
    for p in problems:
        groups.setdefault(pattern.sub("#", p), []).append(p)
    out = []
    for p in problems:
        same = groups.get(pattern.sub("#", p))
        if same is None:
            continue
        if len(same) >= least:
            out.append(f"{same[0]} (and {len(same) - 1} more like it)")
            groups.pop(pattern.sub("#", p))
        else:
            out.append(p)
    return out


def check(folder: str | Path) -> list[str]:
    """Every problem with a scene folder, one sentence each, a sentence that repeats folded into one (`folded`); an empty list when it is ready to render."""
    return folded(_check(folder))


def _check(folder: str | Path) -> list[str]:
    """Every problem with a scene folder, one sentence each."""
    from . import sound

    try:
        scene = load(folder, strict=False)
    except SpecError as e:
        return e.problems
    folder = scene.folder
    problems = problems_of(scene)
    if scene.data.get("voice") and scene.voice is None and not any(p.startswith("voice:") for p in problems):
        problems.append(f"voice: {scene.data.get('voice')} is not in {folder}")
    if not scene.timing.words and scene.data.get("length") is None:
        problems.append("timing: no words; run `cutroom motion time` first")
    if any(p for p in problems if "unknown kind" in p or p.startswith("style")):
        return problems
    problems += sound.problems(scene)
    if scene.style.problems is not None:
        try:
            problems += scene.style.problems(scene)
        except Exception as e:
            problems.append(f"the {scene.style.name} style's own check failed: {type(e).__name__}: {e}")
    broken = draw_failures(scene)
    problems += [line for el, line in broken if not named(problems, el)]
    if broken:
        return problems
    problems += text_problems(scene)
    for first, last in still_stretches(scene):
        problems.append(
            f"frames {first} to {last} ({scene.seconds(first):.1f} s to {scene.seconds(last):.1f} s): "
            f"{(last - first) / scene.fps:.1f} s where nothing arrives, leaves, or moves; land something or move the camera"
        )
    return problems


def named(problems: Sequence[str], el: Element) -> bool:
    """Whether a problem names an element already: at its field path, or opening with its quoted id, as a style's own sentences do."""
    return reported(problems, where(f"elements[{el.index}]", el.data)) or any(p.startswith(f'"{el.id}"') for p in problems)


def draw_failures(scene: Scene) -> list[tuple[Element, str]]:
    """Every element that fails to draw, each drawn once and alone at the frame it settles on, with a sentence naming it and why."""
    renderer = Renderer(scene)
    out = []
    for el in scene.elements:
        f = settled(scene, el)
        try:
            el.draw(Ctx(scene, renderer.canvas, f, scene.camera.at(f), renderer.cache), el)
        except Exception as e:
            out.append((el, f"{where(f'elements[{el.index}]', el.data)}: the {el.kind} does not draw at frame {f}: {type(e).__name__}: {e}"))
    return out


def settled(scene: Scene, el: Any) -> int:
    """The first frame an element has finished arriving: after its last arrival or nested cue, or 14 frames in; never past its end."""
    arrivals = [end for _, end in busy_of(el, scene) if end < el.until]
    return min(max(el.at, el.until - 1, 0), max([el.at + 14, *arrivals]))


def rests(scene: Scene) -> list[tuple[int, int]]:
    """The stretches in which the camera rests (`Camera.resting`), as `(first, past)` frames."""
    out: list[tuple[int, int]] = []
    start = None
    for f in range(scene.frames):
        if scene.camera.resting(f, scene.size):
            if start is None:
                start = f
        elif start is not None:
            out.append((start, f))
            start = None
    if start is not None:
        out.append((start, scene.frames))
    return out


def rest_frames(scene: Scene, el: Any, stretches: Sequence[tuple[int, int]] | None = None) -> list[int]:
    """One frame of every stretch in which the camera rests while an element is shown, settled: each stretch's first from then on."""
    first = settled(scene, el)
    past = max(first + 1, min(el.until, scene.frames))
    return [max(a, first) for a, b in (rests(scene) if stretches is None else stretches) if a < past and b > first]


def checked_frame(scene: Scene, el: Any, stretches: Sequence[tuple[int, int]] | None = None) -> int | None:
    """The frame an element's text is read on: the first, once it has settled, at which the camera rests.

    None when the camera moves the whole time from then until the element
    leaves: text a pan carries past the edge is the pan, not a mistake.
    """
    frames = rest_frames(scene, el, stretches)
    return frames[0] if frames else None


def projected(scene: Scene, el: Any, box: core.Box, measured: View, view: View) -> core.Box:
    """Where an element's text, measured on screen under one view, sits under another, found without drawing.

    The element's own rules say how it rides the camera (`Ctx.screen`,
    `Ctx.scale_of`): one that scales with the zoom lives on the world, so
    its box goes through world pixels; a fixed one keeps its size and
    follows its `place` through the camera, or stays where it is on screen
    when it has none.
    """
    size = scene.size
    if not el.fixed:
        x0, y0 = cam.to_screen(view, cam.to_world(measured, (box.x0, box.y0), size), size)
        x1, y1 = cam.to_screen(view, cam.to_world(measured, (box.x1, box.y1), size), size)
        return core.Box(x0, y0, x1, y1)
    if el.get("place") is None:
        return box
    anchor = scene.place(el.get("place"))
    (ax, ay), (bx, by) = cam.to_screen(measured, anchor, size), cam.to_screen(view, anchor, size)
    return core.Box(box.x0 + bx - ax, box.y0 + by - ay, box.x1 + bx - ax, box.y1 + by - ay)


def in_view(box: core.Box, size: Sequence[int], slack: float = 2) -> bool:
    """Whether any of a box shows on the frame (beyond `slack` px)."""
    w, h = size
    return box.x1 > slack and box.y1 > slack and box.x0 < w - slack and box.y0 < h - slack


def inks_of(scene: Scene, element_id: str) -> list[core.Color]:
    """The colors an element's letters are drawn in straight over the frame (`KindInfo.inks`), for the contrast check."""
    el = scene.element(element_id)
    if el is None or el.info.inks is None:
        return []
    try:
        roles = el.info.inks(el)
    except Exception:  # a kind's own declaration; one that cannot be read leaves nothing to check
        return []
    palette = scene.style.palette
    return [palette.get(r) for r in roles if isinstance(r, str) and (r in palette or r == "on-sheet")]


# The contrast measured text needs on what is behind it: WCAG 2's 3:1 for large type, less the slack of reading
# "behind" as the median of a ring that a vignette, a gradient, or a neighbor shifts by a few tenths
TEXT_CONTRAST = 2.5


def text_contrast(img: np.ndarray, box: core.Box, colors: Sequence[core.Color]) -> float | None:
    """How well letters of the given colors read in a drawn frame: the lowest contrast of any of them on what is just around their box.

    What lies behind text is read from a ring a few pixels outside its box
    (the field, a backdrop, a picture, a gradient), as its median color, so
    a light word on a light backdrop is caught however the frame got there.
    A box mostly off the frame, or no colors, gives nothing.
    """
    if not colors:
        return None
    h, w = img.shape[:2]
    pad = max(4, int(round(min(box.x1 - box.x0, box.y1 - box.y0) * 0.15)))
    x0, y0, x1, y1 = (int(round(v)) for v in (box.x0, box.y0, box.x1, box.y1))
    ox0, oy0, ox1, oy1 = max(0, x0 - pad), max(0, y0 - pad), min(w, x1 + pad), min(h, y1 + pad)
    ix0, iy0, ix1, iy1 = max(ox0, x0), max(oy0, y0), min(ox1, x1), min(oy1, y1)
    if ix1 - ix0 < 4 or iy1 - iy0 < 4:
        return None
    ring_mask = np.ones((oy1 - oy0, ox1 - ox0), bool)
    ring_mask[iy0 - oy0 : iy1 - oy0, ix0 - ox0 : ix1 - ox0] = False
    ring = img[oy0:oy1, ox0:ox1][ring_mask]
    if len(ring) < 16:
        return None
    behind = tuple(float(v) for v in np.median(ring, axis=0))
    return min(core.contrast(color, behind) for color in colors)


def text_problems(scene: Scene) -> list[str]:
    """Text that leaves the frame or the safe area where the camera rests: whole at its first rest, and never cut at a later one.

    Each text element is drawn once, at the first frame where it has
    settled and the camera rests (`checked_frame`), and there its text must
    be on the frame and inside the safe area (`unsafe_reason`). Text another
    kind marks (a route's tags) is read in the first of those frames it
    shows in. Every later stretch in which the camera rests while the
    element is shown is read from that measure through the stretch's view
    (`projected`), one frame per stretch, without drawing: text the camera
    has left wholly out of frame is fine there, but text partly in view
    must be whole and inside the safe area too, so a resting shot on a
    second subject does not slice the first one's title at the edge. A kind
    may lay its text out against the frame (a map label takes the side with
    room), which the projection cannot know, so a rest the projection finds
    cut is drawn and judged by what is really there before it is reported.
    """
    renderer = Renderer(scene)
    stretches = rests(scene)
    drawn: dict[int, dict[str, core.Box]] = {}
    reads: dict[int, dict[str, float]] = {}
    problems: list[str] = []

    def text_at(f: int) -> dict[str, core.Box]:
        """What each element's text covers at frame `f`, drawing the frame the first time it is asked for, and how well each reads there."""
        if f not in drawn:
            marks: list = []
            img = None
            try:
                img = renderer.frame(f, marks)
            except Exception as e:
                problems.append(f"frame {f}: {e}")
                marks = []
            boxes: dict[str, core.Box] = {}
            for element_id, box, is_text in marks:
                if is_text:
                    boxes[element_id] = box.union(boxes.get(element_id))
            drawn[f] = boxes
            reads[f] = {i: text_contrast(img, b, inks_of(scene, i)) for i, b in boxes.items()} if img is not None else {}
        return drawn[f]

    give, _ = core.breath_split(scene.camera.breath(scene.size), scene.size)
    measured: dict[str, int] = {}
    for el in sorted((el for el in scene.elements if el.info.text), key=lambda e: e.at):
        f = checked_frame(scene, el, stretches)
        if f is not None and el.id in text_at(f):
            measured[el.id] = f
    for f in sorted(drawn):
        for element_id in drawn[f]:
            other = scene.element(element_id)
            if other is not None and settled(scene, other) <= f < other.until:
                measured.setdefault(element_id, f)
    for element_id, first in sorted(measured.items(), key=lambda item: item[1]):
        el = scene.element(element_id)
        box, view = drawn[first][element_id], scene.camera.at(first)
        reason = unsafe_reason(box, scene.size, give)
        if reason:
            problems.append(f'frame {first} ({scene.seconds(first):.1f} s): the text of "{element_id}" {reason}')
        ratio = reads[first].get(element_id)
        if ratio is not None and ratio < TEXT_CONTRAST:
            problems.append(
                f'frame {first} ({scene.seconds(first):.1f} s): the text of "{element_id}" reads at {ratio:.1f}:1 on what is behind it; '
                f"it wants {TEXT_CONTRAST:g}:1 or more (another color role, a plate, or a shadow); type under 3:1 is hard to read on a phone"
            )
        cut = []
        for f in rest_frames(scene, el, stretches):
            seen = projected(scene, el, box, view, scene.camera.at(f))
            if f <= first or not in_view(seen, scene.size) or not unsafe_reason(seen, scene.size, give):
                continue
            real = text_at(f).get(element_id)
            reason = unsafe_reason(real, scene.size, give) if real is not None and in_view(real, scene.size) else None
            if reason:
                cut.append((f, reason))
        if cut:
            f, reason = cut[0]
            more = f" (and at {len(cut) - 1} more rests)" if len(cut) > 1 else ""
            problems.append(f'frame {f} ({scene.seconds(f):.1f} s): the camera rests with the text of "{element_id}" partly in view; it {reason}{more}')
    return problems


# ---------------------------------------------------------------- the full render


def estimate(scene: Scene, samples: int = 3) -> float:
    """Seconds one frame takes to draw here, timed over a few frames spread through the scene."""
    renderer = Renderer(scene)
    picks = [round(scene.end * (i + 1) / (samples + 1)) for i in range(samples)]
    renderer.frame(picks[0])
    start = time.perf_counter()
    for f in picks:
        renderer.frame(f)
    return (time.perf_counter() - start) / len(picks)


def glimpse_size(size: Sequence[int]) -> tuple[int, int]:
    """A glimpse's frame: half of each side, rounded to the even number H.264's 4:2:0 needs."""
    w, h = (2 * max(1, round(side / 4)) for side in size)
    return w, h


def _worker(folder: str, first: int, last: int, out: str, glimpse: bool, progress: str, parent: int) -> None:
    """One worker: draw frames `first` to `last - 1` of the scene in `folder` into the segment `out`, its count in `progress`; it stops once `parent`, the render, is gone."""
    cv2.setNumThreads(1)
    scene = load(folder)
    renderer = Renderer(scene)
    w, h = glimpse_size(scene.size) if glimpse else scene.size
    cmd = [
        "ffmpeg", "-v", "error", "-y",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}", "-r", str(scene.fps), "-i", "-",
        *(GLIMPSE_ENCODER if glimpse else ENCODER), "-r", str(scene.fps), out,
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    assert proc.stdin is not None
    held: bytes | None = None
    count = Path(progress)
    try:
        for f in range(first, last):
            if os.getppid() != parent:
                raise SystemExit(f"the render that started this worker is gone; stopped at frame {f}")
            if glimpse and f % 2 and held is not None:
                proc.stdin.write(held)
            else:
                img = renderer.frame(f)
                if glimpse:
                    img = cv2.resize(img, (w, h), interpolation=cv2.INTER_AREA)
                held = img.tobytes()
                proc.stdin.write(held)
            if (f - first) % 10 == 9 or f == last - 1:
                count.write_text(str(f - first + 1), encoding="utf-8")
    finally:
        proc.stdin.close()
        code = proc.wait()
    if code != 0:
        raise RuntimeError(f"ffmpeg failed on frames {first} to {last}")


def _done(files: Sequence[Path]) -> int:
    """Frames the workers have drawn so far, from their progress files."""
    total = 0
    for p in files:
        try:
            total += int(p.read_text(encoding="utf-8") or 0)
        except (OSError, ValueError):
            pass
    return total


def ranges(frames: int, workers: int) -> list[tuple[int, int]]:
    """Contiguous ranges of frames, one per worker, as even as they come."""
    workers = max(1, min(workers, frames))
    step = frames / workers
    bounds = [round(i * step) for i in range(workers + 1)]
    return [(bounds[i], bounds[i + 1]) for i in range(workers) if bounds[i + 1] > bounds[i]]


def usable_cpus() -> int:
    """The CPUs this process may run on: its affinity, narrowed by a control group's CPU quota (version 1 or 2) where one is set."""
    count = len(os.sched_getaffinity(0)) if hasattr(os, "sched_getaffinity") else os.cpu_count() or 1
    for here, unified in _cgroups("cpu"):
        try:
            quota, period = (here / "cpu.max").read_text().split() if unified else ((here / name).read_text() for name in ("cpu.cfs_quota_us", "cpu.cfs_period_us"))
            if quota.strip() not in ("max", "-1"):
                count = min(count, math.ceil(int(quota) / int(period)))
        except (OSError, ValueError):
            continue
    return max(1, count)


def free_memory() -> int | None:
    """Bytes this process may still take: the system's available memory, less where a control group's limit (version 1 or 2) leaves less; nothing where neither can be read."""
    free = None
    try:
        for line in Path("/proc/meminfo").read_text().splitlines():
            if line.startswith("MemAvailable:"):
                free = int(line.split()[1]) * 1024
    except (OSError, ValueError, IndexError):
        pass
    for here, unified in _cgroups("memory"):
        try:
            limit, used = ((here / name).read_text().strip() for name in (("memory.max", "memory.current") if unified else ("memory.limit_in_bytes", "memory.usage_in_bytes")))
            if limit != "max":
                left = int(limit) - int(used)
                free = left if free is None else min(free, left)
        except (OSError, ValueError):
            continue
    return free


def _cgroups(controller: str) -> list[tuple[Path, bool]]:
    """The control-group folders this process is under for a controller (`cpu`, `memory`), innermost first, each with whether it is version 2 (unified)."""
    out: list[tuple[Path, bool]] = []
    try:
        lines = Path("/proc/self/cgroup").read_text().splitlines()
    except OSError:
        return out
    for line in lines:
        _, names, path = line.split(":", 2)
        unified = names == ""
        if not unified and controller not in names.split(","):
            continue
        root = Path("/sys/fs/cgroup") if unified else Path("/sys/fs/cgroup") / controller
        here = root / path.lstrip("/")
        while True:
            out.append((here, unified))
            if here == root or root not in here.parents:
                break
            here = here.parent
    return out


def worker_count(asked: int | None, frames: int, need: int) -> int:
    """How many workers a render runs: as many as asked (the usable CPUs by default), but no more than the usable CPUs, the frames, or the free memory holds at `need` bytes each; at least one."""
    cpus = usable_cpus()
    free = free_memory()
    room = cpus if free is None else free // max(1, need)
    return max(1, min(asked or cpus, cpus, frames, room))


def clear_stale(folder: Path) -> None:
    """Remove the work folders killed renders of this scene left: each is named for its render's process (`.render-PID-...`), stale once that process is gone."""
    for old in folder.glob(".render-*"):
        pid = old.name.split("-")[1] if old.name.count("-") >= 2 else ""
        if not (pid.isdigit() and _alive(int(pid))):
            shutil.rmtree(old, ignore_errors=True)


def _alive(pid: int) -> bool:
    """Whether a process is running."""
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


def wait_for(procs: Sequence[subprocess.Popen[bytes]], tick: Callable[[], Any]) -> None:
    """Wait for every worker, calling `tick` twice a second; the first that fails raises `RenderError` at once, not after the rest finish."""
    while True:
        codes = [p.poll() for p in procs]
        if any(code not in (None, 0) for code in codes):
            raise RenderError("a render worker failed; its error is above")
        if None not in codes:
            return
        time.sleep(0.5)
        tick()


def _ended(signum: int, _frame: Any) -> None:
    """A SIGTERM as `SystemExit`, so a render's cleanup runs."""
    raise SystemExit(128 + signum)


def render(folder: str | Path, *, glimpse: bool = False, workers: int | None = None, out: str | Path | None = None, log: Any = print) -> Path:
    """Render a scene folder to `NAME.mp4` beside it (`NAME-glimpse.mp4` for a glimpse), with its voice and sound.

    `workers` asks for that many workers; `worker_count` may run fewer. It
    logs its estimated minutes first, and a glimpse the full render's too,
    so the person can be told what the full video will take.
    Before anything starts or is written, a target leading outside the
    project folder is refused (`OutsideProject`), and so is a scene with
    any problem `check` finds (`SpecError` with them all): a style draws a
    stand-in where its check reports what it stands in for, and a render
    never ships one unannounced.
    """
    from . import sound

    folder = confined(folder)
    whole = folder / f"{folder.name}.mp4"
    target = confined(out if out else glimpse_of(whole) if glimpse else whole)
    problems = check(folder)
    if problems:
        raise SpecError(problems)
    clear_stale(folder)
    scene = load(folder)
    per = estimate(scene)
    scene.drop_world()
    gc.collect()
    w, h = glimpse_size(scene.size) if glimpse else scene.size
    # ru_maxrss is in KiB on Linux
    held = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * 1024 + CACHE_BYTES
    asked = workers
    workers = worker_count(asked, scene.frames, held + ENCODER_BYTES_PER_PIXEL * w * h)

    def minutes(share: float, count: int) -> float:
        """The minutes a render drawing `share` of the frames' work on `count` workers takes, the mix and the encode's tail included."""
        return max(0.1, (scene.frames * share * per / count + scene.frames / scene.fps * 0.05 + 5) / 60)

    log(f"estimate: about {minutes(0.5 if glimpse else 1.0, workers):.1f} min ({scene.frames} frames, {per * 1000:.0f} ms a frame, {workers} workers)")
    if glimpse:
        full = worker_count(asked, scene.frames, held + ENCODER_BYTES_PER_PIXEL * scene.W * scene.H)
        log(f"the full render: about {minutes(1.0, full):.1f} min")
    tmp = Path(tempfile.mkdtemp(prefix=f".render-{os.getpid()}-", dir=folder))
    procs: list[subprocess.Popen[bytes]] = []
    main = threading.current_thread() is threading.main_thread()
    before = signal.signal(signal.SIGTERM, _ended) if main else None
    try:
        env = dict(os.environ)
        here = str(Path(__file__).resolve().parent.parent)
        env["PYTHONPATH"] = os.pathsep.join([here, *filter(None, [env.get("PYTHONPATH")])])
        env[ROOT_VARIABLE] = str(project_root())
        tmp = tmp.resolve()
        segments = []
        counts = []
        for i, (first, last) in enumerate(ranges(scene.frames, workers)):
            seg = tmp / f"seg{i:03d}.mp4"
            segments.append(seg)
            counts.append(tmp / f"seg{i:03d}.count")
            args = [str(confined(folder)), str(first), str(last), str(seg), "glimpse" if glimpse else "full", str(counts[-1]), str(os.getpid())]
            # Started in the scripts folder, never the project's, so a module the project carries cannot stand in for one it imports
            procs.append(subprocess.Popen([sys.executable, "-m", "motionkit.render", *args], env=env, cwd=here))
        audio = tmp / "mix.wav"
        try:
            sound.mix(scene, audio, log)
            encoded = encode_sound(audio, tmp / "sound.m4a")
        except RuntimeError as e:
            raise RenderError(str(e)) from e
        started = time.perf_counter()
        printed = 0.0

        def progress() -> None:
            """A progress line every five seconds."""
            nonlocal printed
            now = time.perf_counter() - started
            if now - printed >= 5:
                printed = now
                done = _done(counts)
                left = (scene.frames - done) * now / max(1, done) / 60
                log(f"frames {done}/{scene.frames} ({100 * done / scene.frames:.0f}%), about {left:.1f} min left")

        wait_for(procs, progress)
        listing = tmp / "segments.txt"
        listing.write_text("".join(f"file '{s.name}'\n" for s in segments), encoding="utf-8")
        joined = tmp / "joined.mp4"
        _ffmpeg(["-f", "concat", "-safe", "0", "-i", str(listing), "-c", "copy", str(joined)])
        mux = ["-i", str(joined), "-i", str(encoded), "-map", "0:v", "-map", "1:a", "-c", "copy"]
        written(target, lambda temp: _ffmpeg([*mux, "-t", f"{scene.frames / scene.fps:.3f}", "-movflags", "+faststart", str(temp)]))
        log(f"frames {scene.frames}/{scene.frames} (100%) in {(time.perf_counter() - started) / 60:.1f} min")
        return target
    finally:
        for p in procs:
            if p.poll() is None:
                p.terminate()
                p.wait()
        shutil.rmtree(tmp, ignore_errors=True)
        if main:
            signal.signal(signal.SIGTERM, before if before is not None else signal.SIG_DFL)


def _ffmpeg(args: list[str]) -> None:
    """Run FFmpeg quietly; a failure raises `RenderError` with its last words."""
    done = subprocess.run(["ffmpeg", "-v", "error", "-y", *args], capture_output=True, text=True, errors="replace")
    if done.returncode != 0:
        raise RenderError(f"ffmpeg failed: {done.stderr.strip()[-800:]}")


if __name__ == "__main__":
    _f, _a, _b, _out, _mode, _progress, _parent = sys.argv[1:8]
    _worker(_f, int(_a), int(_b), _out, _mode == "glimpse", _progress, int(_parent))
