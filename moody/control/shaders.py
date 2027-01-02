# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Shader art: a Shadertoy-style shader checked, shown live in the conversation, and rendered to a still or a video.

The agent writes a fragment shader the way the `shaders` skill teaches: a
`mainImage(out vec4 fragColor, in vec2 fragCoord)` that calls the skill's GLSL
library by name (`sdRoundBox`, `fbm`, `tonemapAgX`) without pasting it. The
library and its bundler and linter are the skill's own (`glsl_tools.py`, read
from the skill's folder, `tools`), so the code the agent is taught by is the
code its shaders are checked with.

A shader is its image pass and, optionally, the passes that run before it
(`Pass`): each a `mainImage` of its own that draws into a floating-point
target (RGBA32F `f32` or RGBA16F `f16`) of the frame's size or a fixed one,
once when the shader starts (`once`, a bake, run `steps` times with `iFrame`
0, 1, ...) or on every frame (`steps` times a frame, or on a fixed clock of
`step` seconds), and with what each of its four channels reads (`Channel`):
a pass's latest result (itself: its own last step, which is feedback), the
result before a pass's latest (`previous`), a picture or a video of the
project's library by its tag, or the sound's 512 by 2 spectrum and waveform
texture. `common` is code put in every pass, after the pass's own leading
comments and directives. A shader may have a sound (`sound`, a library tag):
the live page plays it, the uniforms `iBass`, `iMid`, `iTreble`, `iLevel`,
and `iBeat` follow it (`shader_inputs.Analysis`), and a clip carries it.

`check` bundles each pass (each library function it calls, and what those
call, inlined before it), lints it with the skill's rules, and compiles it,
the WebGL2 prelude that declares Shadertoy's uniforms included (`prelude`),
with glslang as GLSL ES 3.00: the language the person's browser runs. A
problem is said with the pass and the line of the agent's own source it is
on, or the library function it is in (`Places`), so the next attempt fixes
the right line. glslang runs as `looking.py` runs ffmpeg: as another user
where the worker is root, with an empty environment, on a file in a
directory made for it, for `COMPILE_SECONDS` at most, over a source of
`SOURCE_BYTES` at most.

`player_page` fills the one player page (`shader_player.html`) with a checked
shader: a self-contained WebGL2 canvas that the artifact frame runs as any
published page. The page carries the shader as data (`layout`, the same
description the renderer is given), so a published page is also where the
shader is kept: `published_piece` reads it back for a render or a change.
Its library files are named in it as `moody-media://<name>` addresses, which
only the studio's frame turns into the files' signed addresses
(`Agent.published_page`).

A render draws the shader on the worker's CPU, or on more containers where
the caller hands over a way to reach them (`FanOut`): OpenGL ES 3 on Mesa's
llvmpipe through a surfaceless EGL display (`shader_raster.py`), so the
programs compiled are the GLSL ES 3.00 ones the browser compiles, drawn by a
JIT that uses every core. The renderer is a child process, since Mesa
compiles code a model wrote: it runs as another user where the worker is
root, with an environment that names its platform and nothing else, no
network to reach, and is killed whole once its time has passed. On this
machine several renderers draw side by side (`local_lanes`), each given its
share of the cores the process's quota allows (`cores`), which a container's
`os.cpu_count` does not say.

A clip is planned as parts (`plan`): runs of frames of one scene, each
encoded on its own as H.264 in MPEG-TS, then joined in order with no new
encode (`assemble`). A scene with no passes draws each frame from its time
alone, so its frames are split into segments drawn side by side (`Segment`,
`draw_segment`); a scene with passes simulates from frame 0 (a clip from a
later time draws its earlier frames without keeping them), so feedback is
the same in every render, and draws as one segment. A crossfade, between two
scenes of a timeline or from a looping clip's end into its opening, is the
one stretch encoded again: ffmpeg's `xfade` of the outgoing scene's frames
past its end over the incoming one's first frames. The looping clip is
drawn `LOOP_FADE_SECONDS` longer, and its opening is that extra stretch
fading into its first frames, so its last frame runs on into its first. A
sound is analyzed once and its bytes go to every segment, so each frame
reads the same levels wherever it is drawn, and it is muxed under the
finished clip, looped at its period. A render's cost is measured on its own
first frames before anything else is drawn, and a render that would not fit
in `RENDER_SECONDS` is refused in a sentence that says how long a frame
takes and what to change (`Slow`).

Failures are told apart as the thumbnails tell them: `Broken` is the
shader's own (it does not compile, it is too large, it is too slow to
render, a file it names cannot be read), in words for the model;
`thumbs.Unavailable` is the machine's (no glslang, no OpenGL ES, no ffmpeg,
no account to run them as).
"""

from __future__ import annotations

import base64
import functools
import html
import importlib.util
import json
import math
import os
import re
import select
import shutil
import signal
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack, contextmanager
from dataclasses import dataclass, field, replace
from pathlib import Path
from types import ModuleType
from typing import Any, Callable, Iterable, Iterator

import shader_inputs
from definitions import skills_directory
from looking import NoPicture, look_arguments, picture_of, unprivileged
from shader_inputs import Analysis
from thumbs import BLACK_LEVEL, Unavailable

HERE = Path(__file__).resolve().parent
# The skill whose library, rules, and bundler a shader is checked with, and its tool within that skill's folder
SKILL = "shaders"
TOOLS_PATH = ("scripts", "glsl_tools.py")
TOOLS_MODULE = "shaders_glsl_tools"
# The player page a checked shader is filled into
PLAYER = "shader_player.html"
# The largest source the agent may hand over, and the largest shader a bundle may grow it to
SOURCE_BYTES = 256 * 1024
BUNDLE_BYTES = 768 * 1024
# How long glslang may take over one pass
COMPILE_SECONDS = 30
# How many problems a failed check reports: the first ones are the ones to fix
PROBLEMS_SHOWN = 12
# The sizes a render may be, in pixels, and its default
SIDE_PIXELS = (16, 1920)
MOST_PIXELS = 1920 * 1080
SIZE = (1280, 720)
# A clip's length in seconds and its frame rate: the bounds and the defaults
CLIP_SECONDS = (0.5, 60.0)
CLIP_RATES = (1, 60)
CLIP_DEFAULTS = (4.0, 30)
# How long a still may be from the shader's start, in seconds
LATEST_STILL = 3600.0
# The longest a clip's crossfade into its own opening runs, and the share of the clip it may take at most
LOOP_FADE_SECONDS = 1.0
LOOP_FADE_SHARE = 0.25
# A timeline: how many scenes, and the crossfade between two by default and at most as a share of the shorter
MOST_SCENES = 12
SCENE_FADE_SECONDS = 0.5
SCENE_FADE_SHARE = 0.5
# How long one render may run, from the first draw to the file
RENDER_SECONDS = 300
# The picture the player shows where a browser cannot run the shader, and the model looks at: the first frame
POSTER_SIZE = (640, 360)
# ffmpeg's quality for a clip (lower is better; 18 is near transparent), for the frames a crossfade encodes again,
# and for the poster's JPEG (2 best to 31)
CLIP_CRF = "18"
FADE_CRF = "10"
POSTER_QUALITY = "4"
# The passes a shader may have besides its image, the names they take, and what each may be
MOST_PASSES = 8
PASS_NAME = re.compile(r"[A-Za-z][A-Za-z0-9_]{0,15}")
CHANNELS = ("iChannel0", "iChannel1", "iChannel2", "iChannel3")
FORMATS = ("f32", "f16")
FILTERS = ("nearest", "linear", "mipmap")
WRAPS = ("clamp", "repeat", "mirror")
PASS_SIDE = (1, 4096)
PASS_PIXELS = 2048 * 2048
MOST_STEPS = 16
MOST_ITERATIONS = 64
# The uniforms a shader may read besides Shadertoy's: the sound's levels (`shader_inputs.SCALARS`)
LEVEL_UNIFORMS = shader_inputs.SCALARS
# The renderer, run as a child process, the statuses it ends with, and the environment it is given
RASTER = "shader_raster.py"
NOT_COMPILED = 3
RASTER_ENVIRONMENT = {"EGL_PLATFORM": "surfaceless", "LIBGL_ALWAYS_SOFTWARE": "1", "GALLIUM_DRIVER": "llvmpipe",
                      "MESA_SHADER_CACHE_DISABLE": "true"}
# How many segments a clip's frames are split into where they are drawn side by side, and the fewest frames one takes
SEGMENTS = 8
SEGMENT_FRAMES = 12
# How much of a drawn segment leaves its renderer at once (`sent`): under the 2 MiB a Modal container hands back
# without storage on the internet, which a renderer cannot reach
PIECE_BYTES = 1024 * 1024
# The element of a player page the shader is kept in, as data
CONFIG_ELEMENT = re.compile(r'<script type="application/json" id="moody-shader">(.*?)</script>', re.S)
# A line glslang reports a problem on: `ERROR: 0:12: 'x' : undeclared identifier`
GLSLANG_LINE = re.compile(r"^(ERROR|WARNING): (?:[^:\n]*:)?(\d+): (.*)$", re.M)
# What glslang adds after the first error it stops at, which says nothing of the shader
GLSLANG_ENDED = "'' : compilation terminated"
# The line the bundler writes between the library and the agent's own code
SHADER_MARK = "// ---- shader ----"
# A function's first line, which names the library function a line of a bundle belongs to
FUNCTION_LINE = re.compile(r"^\s*(?:(?:highp|mediump|lowp)\s+)?\w+\s+(\w+)\s*\(")
# A line at the top of a pass that stays above the common code: blank, a comment, or a directive
LEADING_LINE = re.compile(r"^\s*(?:$|//|#)")


class Broken(Exception):
    """Why a shader cannot be shown or rendered, as lines for the model: its own fault, each fixable in its source."""

    def __init__(self, problems: list[str]) -> None:
        super().__init__("\n".join(problems))
        self.problems = problems

    def __reduce__(self) -> tuple[Any, tuple[list[str]]]:
        """Pickled with its problems as they are, so one raised on another container arrives as raised."""
        return type(self), (self.problems,)


class Slow(Broken):
    """A render that would take longer than a render may, said with how long a frame takes and what to change."""


@dataclass(frozen=True)
class Channel:
    """What one `iChannel` of a pass reads: a pass's result, a library file by its tag, or the sound's texture."""

    kind: str
    """`pass`, `media`, or `sound`."""
    source: str = ""
    """The pass's name, or the library file's tag."""
    previous: bool = False
    """For a pass: the result before its latest."""
    filter: str = "linear"
    wrap: str = "clamp"

    def described(self) -> dict[str, Any]:
        """The channel as the model writes it, which `check` reads back."""
        said: dict[str, Any] = {"pass": self.source} if self.kind == "pass" else {"tag": self.source} if self.kind == "media" else {"sound": True}
        if self.previous:
            said["previous"] = True
        return said | {"filter": self.filter, "wrap": self.wrap}


@dataclass(frozen=True)
class Pass:
    """A pass that runs before the image: its source, its bundle, its target, when it runs, and what it reads."""

    name: str
    source: str
    bundled: str
    channels: tuple[Channel | None, ...]
    size: tuple[int, int] | None = None
    """Its target's size; nothing for the frame's."""
    format: str = "f32"
    once: bool = False
    steps: int = 1
    """Runs a frame, or a bake's iterations; with `step`, the most runs one frame catches up."""
    step: float = 0.0
    """A fixed clock in seconds: the pass runs until its count reaches the time's, `iTime` its count times this."""

    def described(self) -> dict[str, Any]:
        """The pass as the model writes it, with its bundle as its source, which `check` reads back."""
        said: dict[str, Any] = {"name": self.name, "source": self.bundled, "format": self.format, "run": "once" if self.once else "frame",
                                "steps": self.steps, "channels": described_channels(self.channels)}
        if self.size:
            said["size"] = list(self.size)
        if self.step:
            said["step"] = self.step
        return said


@dataclass(frozen=True)
class Checked:
    """A shader that compiled: the image's source and paste-ready bundle, its passes, its channels, and its sound."""

    source: str
    bundled: str
    """The image pass as one file for a Shadertoy-style host: the library functions it uses, then the source."""
    functions: tuple[str, ...]
    """The library functions inlined in any pass, by name, in the order they are declared."""
    warnings: tuple[str, ...]
    """What the linter and the compiler said that does not stop the shader, located as problems are."""
    channels: tuple[Channel | None, ...] = ()
    passes: tuple[Pass, ...] = ()
    sound: str = ""
    """The library tag of the sound the shader plays and reacts to."""

    @property
    def program(self) -> str:
        """The image's whole fragment shader a WebGL2 context compiles: the prelude, the bundle, and the `main` that calls it."""
        return prelude() + self.bundled + tools().MAIN_COMPLETE

    @property
    def stateful(self) -> bool:
        """Whether a frame depends on the frames before it, so a render simulates from the first frame."""
        return any(not one.once for one in self.passes)

    @property
    def tags(self) -> tuple[str, ...]:
        """The library files its channels read, by tag, once each in the order they are first read."""
        every = [channel.source for one in (*(p.channels for p in self.passes), self.channels) for channel in one
                 if channel is not None and channel.kind == "media"]
        return tuple(dict.fromkeys(every))

    def described(self) -> dict[str, Any]:
        """The whole shader as `check` takes it, every pass's source its bundle: what a page keeps and a render reads back."""
        return {"source": self.bundled, "passes": [one.described() for one in self.passes],
                "channels": described_channels(self.channels), "sound": self.sound}


@dataclass(frozen=True)
class Inputs:
    """The library files a render reads, in hand: each picture or video by its tag, and the sound and its analysis."""

    media: tuple[tuple[str, str, bytes], ...] = ()
    """Each file as its tag, its kind (`picture` or `video`), and its bytes."""
    sound: bytes | None = None
    analysis: Analysis | None = None

    def kinds(self) -> dict[str, str]:
        """Each file's kind by its tag."""
        return {tag: kind for tag, kind, _ in self.media}


def read_inputs(checked: Checked, media: dict[str, tuple[str, bytes]], sound: bytes | None) -> Inputs:
    """The files a shader reads, in hand: each of its tags' picture or video, and its sound analyzed (`shader_inputs.analyzed`).

    `media` is each tag's kind (`picture` or `video`) and bytes; `sound` is
    the bytes of the shader's sound, where it has one.

    Raises:
        Broken: A file the shader names is not given, or its sound could not be read as one.
        Unavailable: The machine has no ffmpeg.
    """
    missing = [tag for tag in checked.tags if tag not in media]
    if missing:
        raise Broken([f"{tag} has no picture or video for a channel to read." for tag in missing])
    analysis = None
    if checked.sound and sound is not None:
        try:
            analysis = shader_inputs.analyzed(sound)
        except ValueError as reason:
            raise Broken([f"{checked.sound} could not be read as a sound: {reason}."]) from None
    return Inputs(tuple((tag, *media[tag]) for tag in checked.tags), sound if analysis else None, analysis)


@dataclass(frozen=True)
class Rendered:
    """What a render made: the file, the small picture the model looks at, and what it cost."""

    data: bytes
    """A PNG for a still, an MP4 for a clip."""
    look: bytes
    """The small JPEG `look` hands the model: the still itself, or four frames of the clip on one sheet."""
    frames: int
    seconds_per_frame: float
    """How long one frame took to draw, measured on the render's own frames."""
    brightness: float
    """The mean brightness of the first frame, 0 to 255, which says whether it opens black."""
    segments: int = 1
    """How many segments the frames were drawn in."""

    @property
    def opens_black(self) -> bool:
        """Whether the first frame is black by the thumbnails' test (`thumbs.BLACK_LEVEL`), so no tile is drawn of it."""
        return self.brightness < BLACK_LEVEL


def described_channels(channels: tuple[Channel | None, ...]) -> dict[str, Any]:
    """Channels as the model writes them, by `iChannel` name, the unbound left out."""
    return {CHANNELS[unit]: channel.described() for unit, channel in enumerate(channels) if channel is not None}


@functools.cache
def tools() -> ModuleType:
    """The skill's own GLSL tool (`glsl_tools.py`): its library, linter, bundler, and the prelude a host declares.

    It is read from the skill's folder, where the agent is taught by it, and
    loaded once per process; its library is parsed by `library`.

    Raises:
        Unavailable: The skill's folder has no tool, which a deployment without the skill would be.
    """
    path = skills_directory().joinpath(SKILL, *TOOLS_PATH)
    if not path.is_file():
        raise Unavailable(f"the {SKILL} skill's tool is not on the machine this turn runs on")
    spec = importlib.util.spec_from_file_location(TOOLS_MODULE, path)
    if spec is None or spec.loader is None:
        raise Unavailable(f"the {SKILL} skill's tool could not be loaded")
    module = importlib.util.module_from_spec(spec)
    # Its dataclasses look their module up by name while they are made
    sys.modules[TOOLS_MODULE] = module
    spec.loader.exec_module(module)
    return module


@functools.cache
def library() -> Any:
    """The skill's GLSL library, parsed once per process: every module of its `glsl/` folder."""
    return tools().Library()


@functools.cache
def prelude() -> str:
    """What every pass is compiled after: the skill's prelude, with high-precision samplers, and the sound's levels.

    The samplers are the skill's viewer's (`VIEWER_PRELUDE`), since a pass
    reads floating-point targets a low-precision sampler would round. A
    level the skill's prelude already declares is not declared again.
    """
    glsl = tools()
    base = getattr(glsl, "VIEWER_PRELUDE", glsl.SHADERTOY_PRELUDE)
    missing = [name for name in LEVEL_UNIFORMS if not re.search(rf"\buniform\s+float\s+{name}\b", base)]
    return base + "".join(f"uniform float {name};\n" for name in missing)


def glslang() -> str:
    """Where glslang's validator is.

    Raises:
        Unavailable: The machine has none.
    """
    found = shutil.which("glslangValidator")
    if found is None:
        raise Unavailable("the machine this turn runs on has no glslangValidator, which compiles a shader")
    return found


def check(
    source: str,
    common: str = "",
    passes: list[dict[str, Any]] | None = None,
    channels: dict[str, Any] | None = None,
    sound: str = "",
) -> Checked:
    """Bundle, lint, and compile a shader with its passes, or say what is wrong with it, pass by pass and line by line.

    `passes`, `channels` (the image's), and `sound` are as the model writes
    them (`Pass.described`, `Channel.described`); `common` goes into every
    pass. A shader of one pass with no common code has its problems said as
    `Line 8: ...`; any other names the pass (`Image, line 8: ...`).

    Raises:
        Broken: The description is not one, a source is empty or over `SOURCE_BYTES`, a bundle is over
            `BUNDLE_BYTES`, the linter found an error, or glslang did not compile a pass.
        Unavailable: The machine has no glslang or no account to run it as, or the skill is missing.
    """
    raw = passes or []
    problems: list[str] = []
    if not isinstance(raw, list) or len(raw) > MOST_PASSES:
        raise Broken([f"passes is a list of up to {MOST_PASSES} passes."])
    names = [str(one.get("name", "")) if isinstance(one, dict) else "" for one in raw]
    for name in names:
        if not PASS_NAME.fullmatch(name) or name == "Image":
            problems.append(f"A pass's name is a letter, then letters, digits, or _, up to 16, and not Image; {json.dumps(name)} is not one.")
    if len(set(names)) != len(names):
        problems.append("Two passes have one name: give each its own.")
    formats = {name: (one.get("format") or "f32") for name, one in zip(names, raw) if isinstance(one, dict)}
    if sound and not str(sound).startswith("@"):
        problems.append(f"sound is a library tag, like @rain; {json.dumps(sound)} is not one.")
    image_channels = channels_of(channels, "the image", formats, bool(sound), problems)
    settings = [pass_settings(one, name, formats, bool(sound), problems) for one, name in zip(raw, names) if isinstance(one, dict)]
    if problems:
        raise Broken(problems[:PROBLEMS_SHOWN])
    labeled = bool(raw) or bool(common.strip())
    made: list[Pass] = []
    warnings: list[str] = []
    functions: list[str] = []
    for one, (name, size, kind, once, steps, step, read) in zip(raw, settings):
        bundled, found, said = checked_pass(str(one.get("source", "")), common, f"Pass {name}", True, buffer=True)
        problems += said[0]
        warnings += said[1]
        functions += found
        made.append(Pass(name=name, source=str(one.get("source", "")), bundled=bundled, channels=read, size=size, format=kind,
                         once=once, steps=steps, step=step))
    bundled, found, said = checked_pass(source, common, "Image" if labeled else "", labeled, buffer=False)
    problems = said[0] + problems
    warnings = said[1] + warnings
    functions = found + functions
    if problems:
        shown = problems[:PROBLEMS_SHOWN]
        more = len(problems) - len(shown)
        raise Broken(shown + ([f"... and {more} more."] if more else []))
    return Checked(source=source, bundled=bundled, functions=tuple(dict.fromkeys(functions)), warnings=tuple(dict.fromkeys(warnings)),
                   channels=image_channels, passes=tuple(made), sound=str(sound or ""))


def pass_settings(
    raw: dict[str, Any], name: str, formats: dict[str, str], sound: bool, problems: list[str]
) -> tuple[str, tuple[int, int] | None, str, bool, int, float, tuple[Channel | None, ...]]:
    """A pass's name, size, format, whether it runs once, its steps, its clock, and its channels, with what is wrong added to `problems`."""
    where = f"Pass {name}"
    size = raw.get("size")
    sized_to: tuple[int, int] | None = None
    if size is not None:
        low, high = PASS_SIDE
        if (not isinstance(size, list) or len(size) != 2 or not all(isinstance(side, int) and low <= side <= high for side in size)
                or size[0] * size[1] > PASS_PIXELS):
            problems.append(f"{where}: size is [width, height], {low} to {high} pixels a side and {PASS_PIXELS:,} in all, like [320, 180]; "
                            "leave it out for the frame's size.")
        else:
            sized_to = (size[0], size[1])
    kind = raw.get("format") or "f32"
    if kind not in FORMATS:
        problems.append(f"{where}: format is f32 (RGBA32F) or f16 (RGBA16F).")
    run = raw.get("run") or "frame"
    if run not in ("frame", "once"):
        problems.append(f"{where}: run is frame (every frame) or once (a bake when the shader starts).")
    once = run == "once"
    steps = raw.get("steps", 1)
    most = MOST_ITERATIONS if once else MOST_STEPS
    if not isinstance(steps, int) or isinstance(steps, bool) or not 1 <= steps <= most:
        problems.append(f"{where}: steps is 1 to {most}: " + ("the bake's iterations." if once else "the runs a frame, or the most a frame catches up with step."))
        steps = 1
    step = raw.get("step", 0) or 0
    if not isinstance(step, (int, float)) or isinstance(step, bool) or not 0 <= step <= 1 or (step and once):
        problems.append(f"{where}: step is a fixed clock of up to 1 second a run, like 0.008, for a pass that runs every frame.")
        step = 0
    if not str(raw.get("source", "")).strip():
        problems.append(f"{where}: give its source, with its mainImage.")
    read = channels_of(raw.get("channels"), where, formats, sound, problems, own=name)
    return name, sized_to, kind, once, steps, float(step), read


def channels_of(
    raw: Any, where: str, formats: dict[str, str], sound: bool, problems: list[str], own: str = ""
) -> tuple[Channel | None, ...]:
    """The four channels a pass reads, from the model's `{"iChannel0": {...}}`, with what is wrong added to `problems`."""
    if raw is None:
        return (None,) * 4
    if not isinstance(raw, dict) or set(raw) - set(CHANNELS):
        problems.append(f"{where}: channels is an object of iChannel0 to iChannel3.")
        return (None,) * 4
    read: list[Channel | None] = []
    for unit in CHANNELS:
        item = raw.get(unit)
        if item is None:
            read.append(None)
            continue
        said = f"{where}'s {unit}"
        if not isinstance(item, dict) or sum(key in item for key in ("pass", "tag", "sound")) != 1:
            problems.append(f'{said} reads one thing: {{"pass": "A"}}, {{"tag": "@photo"}}, or {{"sound": true}}.')
            read.append(None)
            continue
        wrap = item.get("wrap") or "clamp"
        if wrap not in WRAPS:
            problems.append(f"{said}: wrap is clamp, repeat, or mirror.")
            wrap = "clamp"
        previous = bool(item.get("previous"))
        if "pass" in item:
            name = str(item["pass"])
            if name not in formats:
                problems.append(f"{said} reads pass {json.dumps(name)}, which is not one of the passes ({', '.join(formats) or 'none'}).")
                read.append(None)
                continue
            if previous and name == own:
                problems.append(f"{said}: a pass reads its own last step as itself; previous is for another pass's.")
            default = "nearest" if formats[name] == "f32" else "linear"
            chosen = item.get("filter") or default
            if chosen not in ("nearest", "linear"):
                problems.append(f"{said}: a pass is read nearest or linear.")
                chosen = default
            read.append(Channel("pass", name, previous, chosen, wrap))
        elif "tag" in item:
            tag = str(item["tag"])
            chosen = item.get("filter") or "linear"
            if not tag.startswith("@") or chosen not in FILTERS or previous:
                problems.append(f"{said}: a library file is read by its tag, like @photo, nearest, linear, or mipmap.")
            read.append(Channel("media", tag, False, chosen if chosen in FILTERS else "linear", wrap))
        else:
            if not sound:
                problems.append(f"{said} reads the sound, but the shader has none: give sound, a library tag.")
            chosen = item.get("filter") or "linear"
            read.append(Channel("sound", "", False, chosen if chosen in ("nearest", "linear") else "linear", wrap))
    return tuple(read)


def combined(source: str, common: str) -> tuple[str, Callable[[int], str]]:
    """A pass's source with the common code put after its leading comments and directives, and where each line came from.

    The second value names a line of the combined source as the model reads
    it: `Line 8`, or with the pass's label `Image, line 8` and `Common, line
    2` (the label is filled in by the caller).
    """
    lines = source.splitlines()
    if not common.strip():
        return source, lambda line: f"line {line}"
    head = 0
    while head < len(lines) and LEADING_LINE.match(lines[head]):
        head += 1
    shared = common.rstrip("\n").splitlines()
    joined = "\n".join([*lines[:head], *shared, *lines[head:]]) + "\n"

    def where(line: int) -> str:
        if line <= head:
            return f"line {line}"
        if line <= head + len(shared):
            return f"common line {line - head}"
        return f"line {line - len(shared)}"

    return joined, where


def checked_pass(source: str, common: str, label: str, labeled: bool, buffer: bool) -> tuple[str, list[str], tuple[list[str], list[str]]]:
    """Bundle, lint, and compile one pass: its bundle, the library functions it took, and its problems and warnings, located.

    Raises:
        Broken: The source is empty or over `SOURCE_BYTES`, or its bundle over `BUNDLE_BYTES`.
        Unavailable: as `compile_findings` does.
    """
    named = f"{label}: " if label else ""
    if not source.strip():
        raise Broken([f"{named}The shader is empty. Give its whole source, with its mainImage."])
    if len(source.encode()) + len(common.encode()) > SOURCE_BYTES:
        raise Broken([f"{named}The shader is over the {SOURCE_BYTES // 1024} KB a shader may be. Call the library by name instead of pasting it."])
    glsl, lib = tools(), library()
    text, where = combined(source, common)
    bundled = glsl.bundle_source(lib, text, keep_docs=True)
    if len(bundled.encode()) > BUNDLE_BYTES:
        raise Broken([f"{named}With the library it uses the shader is over the {BUNDLE_BYTES // 1024} KB a shader may be."])

    def located(line: int) -> str:
        said = where(line)
        if not labeled:
            return said[0].upper() + said[1:]
        return f"{label}, {said}" if not said.startswith("common") else f"Common, {said[len('common '):]}"

    places = Places(text, bundled, located)
    found = [(finding.level, finding.message, rule_line(text, finding.message)) for finding in glsl.lint_shader(text, "shader", True)]
    lint = [(level, places.said(line, message, own=True)) for level, message, line in found]
    main = glsl.MAIN_BUFFER if buffer else glsl.MAIN_COMPLETE
    compiled = compile_findings(prelude() + bundled + main, prelude().count("\n"), places)
    said = [*lint, *compiled]
    problems = [text for level, text in said if level == "error"]
    if labeled:
        problems = [one if re.match(r"(Image|Pass \w+|Common), ", one) or one.startswith(label) else f"{label}: {one}" for one in problems]
    functions = [item.name for item in lib.bundle(text, False)[1] if item.kind == "fn"]
    return bundled, functions, (problems, [text for level, text in said if level != "error"])


def rule_line(source: str, message: str) -> int | None:
    """The line of `source` a lint rule's message is about, where the rule matches one: 1-based, or nothing.

    The rules are the skill's (`SHADER_RULES`), matched as the linter
    matches them but over the source with its comments blanked and its
    lines kept, so the line found is the one the rule saw.
    """
    code = re.sub(r"/\*.*?\*/|//[^\n]*", lambda found: " " * len(found[0].split("\n")[0]) + "\n" * found[0].count("\n"), source, flags=re.S)
    for pattern, _, said in tools().SHADER_RULES:
        if said == message:
            match = re.search(pattern, code, re.M)
            return code.count("\n", 0, match.start()) + 1 if match else None
    edges = re.match(r"smoothstep edges (\S+), (\S+) must increase", message)
    if edges:
        match = re.search(rf"\bsmoothstep\s*\(\s*{re.escape(edges[1])}[fF]?\s*,\s*{re.escape(edges[2])}", code)
        return code.count("\n", 0, match.start()) + 1 if match else None
    return None


class Places:
    """Where a line of a bundle came from: a line of the agent's source, or a function of the library.

    The bundler keeps the source's opening comments and directives at the
    top, then writes the library, then `SHADER_MARK`, then the rest of the
    source with its blank lines at either end trimmed (`bundle_source`). So a
    line at the top is the source's own line, and a line after the mark is
    found from the source's last line that is not blank, counting back.
    `where` names a line of the source as the model reads it.
    """

    def __init__(self, source: str, bundled: str, where: Callable[[int], str] = lambda line: f"Line {line}") -> None:
        self.lines = bundled.splitlines()
        self.where = where
        if bundled == source or SHADER_MARK not in self.lines:
            self.top, self.mark, self.offset = len(self.lines), len(self.lines), 0
            return
        own = source.splitlines()
        self.mark = len(self.lines) - 1 - self.lines[::-1].index(SHADER_MARK)
        self.top = len(bundled[: bundled.index("\n\n// Library code")].splitlines()) if "\n\n// Library code" in bundled else 0
        last = max((index for index, line in enumerate(own) if line.strip()), default=0)
        after = len(self.lines) - self.mark - 1
        self.offset = last - after + 1

    def said(self, line: int | None, message: str, own: bool = False) -> str:
        """A problem as the model reads it: on which line of its source, or in which library function.

        `line` is 1-based: in the source where `own` says the finding is of the
        source itself (a lint rule's), else in the bundle.
        """
        if line is None:
            return message
        if own:
            return f"{self.where(line)}: {message}"
        index = line - 1
        if index >= len(self.lines):
            return f"Where mainImage is called: {message}"
        if index < self.top:
            return f"{self.where(line)}: {message}"
        if index > self.mark:
            return f"{self.where(index - self.mark - 1 + self.offset + 1)}: {message}"
        function = next(
            (found[1] for found in (FUNCTION_LINE.match(text) for text in reversed(self.lines[: index + 1])) if found and found[1] not in ("return", "else")),
            None,
        )
        where = f"in the library's {function}" if function else "in the library"
        return f"{where[0].upper()}{where[1:]} (bundle line {line}): {message}. A name of yours that is also a library function's, or a call with the wrong types, does this."


def compile_findings(program: str, prelude_lines: int, places: Places) -> list[tuple[str, str]]:
    """What glslang says of a whole fragment shader, each finding located (`Places`), with its level.

    Raises:
        Unavailable: The machine has no glslang, or no account to run it as.
    """
    validator = glslang()
    try:
        account = unprivileged()
    except NoPicture as reason:
        raise Unavailable(str(reason)) from None
    with tempfile.TemporaryDirectory(prefix="moody-shader-") as made:
        folder = Path(made)
        folder.chmod(0o777)
        (folder / "shader.frag").write_text(program)
        (folder / "shader.frag").chmod(0o644)
        try:
            ran = subprocess.run(
                [validator, "-S", "frag", "shader.frag"],
                cwd=folder,
                env={"PATH": os.defpath},
                capture_output=True,
                text=True,
                errors="replace",
                timeout=COMPILE_SECONDS,
                **account,
            )
        except subprocess.TimeoutExpired:
            return [("error", f"Compiling it took more than {COMPILE_SECONDS} seconds. Make it smaller.")]
    said = ran.stdout + ran.stderr
    findings = [
        ("error" if level == "ERROR" else "warning", places.said(int(line) - prelude_lines, text.strip()))
        for level, line, text in GLSLANG_LINE.findall(said)
        if text.strip() != GLSLANG_ENDED
    ]
    if ran.returncode != 0 and not any(level == "error" for level, _ in findings):
        findings.append(("error", said.strip()[-500:] or "It did not compile."))
    return findings


def layout(checked: Checked, kinds: dict[str, str]) -> dict[str, Any]:
    """What a shader draws, as the renderer and the player page both take it: its inputs, targets, and programs in order.

    `kinds` is each library file's kind (`picture` or `video`) by its tag.
    An input is each file read, once, then the sound's texture where a
    channel reads it; a target is each pass's, its size nothing for the
    frame's; a program is each pass, then the image, with its channels as
    bindings: `{"target": k, "previous": ...}` or `{"input": k}`, each with
    its filter and wrap. A file read with `mipmap` anywhere has its mipmaps
    made.
    """
    inputs: list[dict[str, Any]] = []
    order = {one.name: index for index, one in enumerate(checked.passes)}
    every = [*(one.channels for one in checked.passes), checked.channels]
    for tag in checked.tags:
        mipmap = any(channel is not None and channel.source == tag and channel.filter == "mipmap" for read in every for channel in read)
        inputs.append({"kind": kinds.get(tag, "picture"), "tag": tag, "mipmap": mipmap})
    if any(channel is not None and channel.kind == "sound" for read in every for channel in read):
        inputs.append({"kind": "sound", "tag": checked.sound, "mipmap": False})
    position = {item["tag"] if item["kind"] != "sound" else "": index for index, item in enumerate(inputs)}

    def binding(channel: Channel | None) -> dict[str, Any] | None:
        if channel is None:
            return None
        if channel.kind == "pass":
            return {"target": order[channel.source], "previous": channel.previous, "filter": channel.filter, "wrap": channel.wrap}
        return {"input": position[channel.source], "filter": channel.filter, "wrap": channel.wrap}

    programs = [{"label": f"Pass {one.name}", "target": index, "once": one.once, "steps": one.steps, "step": one.step,
                 "channels": [binding(channel) for channel in (one.channels or (None,) * 4)]} for index, one in enumerate(checked.passes)]
    programs.append({"label": "Image", "target": -1, "once": False, "steps": 1, "step": 0.0,
                     "channels": [binding(channel) for channel in (checked.channels or (None,) * 4)]})
    targets = [{"width": one.size[0] if one.size else None, "height": one.size[1] if one.size else None, "format": one.format}
               for one in checked.passes]
    return {"inputs": inputs, "targets": targets, "programs": programs}


def player_page(checked: Checked, title: str, poster: bytes | None = None, media: dict[str, tuple[str, str]] | None = None,
                analysis: Analysis | None = None) -> str:
    """The player page with a checked shader in it: a self-contained page the artifact frame runs live.

    The shader goes in as JSON in a script element of its own, with every
    `<` escaped so nothing in it can close the element, and the title as
    text. `poster` is the JPEG of the first frame the page shows where the
    browser cannot run the shader. `media` is each library file's address on
    the page (`moody-media://<name>`) and kind (`picture`, `video`, or
    `sound`) by its tag; `analysis` is the sound read for the shader, which
    the page carries as data so its levels are the ones a render reads.
    """
    glsl = tools()
    media = media or {}
    kinds = {tag: kind for tag, (_, kind) in media.items()}
    config: dict[str, Any] = {
        "prelude": prelude(),
        "source": checked.bundled,
        "main": glsl.MAIN_COMPLETE,
        "mainBuffer": glsl.MAIN_BUFFER,
        "passes": [one.described() for one in checked.passes],
        "channels": described_channels(checked.channels),
        "sound": checked.sound,
        "layout": layout(checked, kinds),
        "media": {tag: address for tag, (address, _) in media.items()},
        "poster": f"data:image/jpeg;base64,{base64.b64encode(poster).decode()}" if poster else None,
    }
    if analysis is not None and checked.sound:
        config["audio"] = {
            "rate": shader_inputs.ANALYSIS_RATE, "period": analysis.period, "bins": shader_inputs.BINS, "wave": shader_inputs.WAVE,
            "width": shader_inputs.TEXTURE_WIDTH, "levels": list(shader_inputs.SCALARS), "data": base64.b64encode(analysis.frames).decode(),
        }
    data = json.dumps(config).replace("<", "\\u003c")
    page = (HERE / PLAYER).read_text()
    return page.replace("{{title}}", html.escape(title)).replace("{{config}}", data)


def published_config(page: str) -> dict[str, Any] | None:
    """The data a published player page carries, or nothing where the page is not one."""
    found = CONFIG_ELEMENT.search(page)
    if not found:
        return None
    try:
        config = json.loads(found[1])
    except ValueError:
        return None
    return config if isinstance(config, dict) and isinstance(config.get("source"), str) else None


def published_shader(page: str) -> str | None:
    """The bundled image pass a published player page carries, or nothing where the page is not one."""
    config = published_config(page)
    return config["source"] if config else None


def published_piece(page: str) -> dict[str, Any] | None:
    """The whole shader a published player page carries, as `check` takes it, or nothing where the page is not one."""
    config = published_config(page)
    if config is None:
        return None
    return {"source": config["source"], "passes": config.get("passes") or [], "channels": config.get("channels") or None,
            "sound": config.get("sound") or ""}


@dataclass(frozen=True)
class Segment:
    """A run of one scene's frames drawn by one renderer, cut into parts each encoded on its own (`draw_segment`).

    Local frame `k` is the shader at `origin + k / fps`, as frame `k`, and
    hears the sound at `sound_origin + k / fps`. The renderer draws from
    `begin` (0 for a scene with passes, which simulates from its first
    frame) and keeps the frames from `cuts[0]` on: part `n` is frames
    `cuts[n]` to `cuts[n + 1]`, encoded at `qualities[n]`, or held raw where
    `raw` asks (a still, a poster); a segment drawn only to be timed
    (`measuring`) keeps no pixels, so nothing large comes back from another
    container.
    """

    checked: Checked
    inputs: Inputs
    width: int
    height: int
    fps: int
    origin: float
    sound_origin: float
    begin: int
    cuts: tuple[int, ...]
    qualities: tuple[str, ...]
    raw: bool = False
    seconds: float = RENDER_SECONDS
    threads: int = 0
    """llvmpipe's threads, where several renderers share a machine; 0 for every core the process may use (`cores`)."""
    scene: int = 0
    """Which scene of the clip it draws."""
    measuring: bool = False


@dataclass(frozen=True)
class Drawn:
    """What a segment made: each part's file, each part's first frame's brightness, and how long a frame took."""

    parts: tuple[bytes, ...]
    brightness: tuple[float, ...]
    seconds_per_frame: float


# A way to draw segments elsewhere, side by side: their results in their order
FanOut = Callable[[list[Segment]], list[Drawn]]


class Raster:
    """One renderer (`shader_raster.py`) drawing a shader's frames, as a child process killed whole when done.

    The child is that file copied into a directory made for the render, run
    by this worker's Python in isolated mode, as another user where the
    worker is root, with an environment that names only the surfaceless EGL
    platform and Mesa's software driver. It is given the layout (`layout`)
    with each pass's program and each picture's pixels as files; a frame is
    asked for in a JSON line on its input, followed by each video's frame and
    the sound's texture for it (`Feeds`), and read whole from its output;
    every read waits until `deadline` at most.
    """

    def __init__(self, checked: Checked, feeds: Feeds, width: int, height: int, fps: float, folder: Path, deadline: float,
                 threads: int = 0) -> None:
        self.size = width * height * 4
        self.deadline = deadline
        self.feeds = feeds
        try:
            account = unprivileged()
        except NoPicture as reason:
            raise Unavailable(str(reason)) from None
        glsl = tools()
        described = layout(checked, feeds.kinds)
        sources = [prelude() + one.bundled + glsl.MAIN_BUFFER for one in checked.passes] + [checked.program]
        for index, (program, text) in enumerate(zip(described["programs"], sources)):
            program["file"] = f"program-{index}.frag"
            (folder / program["file"]).write_text(text)
            (folder / program["file"]).chmod(0o644)
        for target in described["targets"]:
            target["width"] = target["width"] or width
            target["height"] = target["height"] or height
        described["inputs"] = feeds.described(described["inputs"])
        described |= {"width": width, "height": height, "fps": fps}
        (folder / "layout.json").write_text(json.dumps(described))
        (folder / "raster.py").write_text((HERE / RASTER).read_text())
        for name in ("layout.json", "raster.py"):
            (folder / name).chmod(0o644)
        environment = {"PATH": os.defpath, "HOME": str(folder), **RASTER_ENVIRONMENT}
        environment["LP_NUM_THREADS"] = str(threads or cores())
        self.process = subprocess.Popen(
            [sys.executable, "-I", "raster.py", "layout.json"],
            cwd=folder,
            env=environment,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            start_new_session=True,
            **account,
        )

    def close(self) -> None:
        """End the renderer and anything it started."""
        try:
            os.killpg(self.process.pid, signal.SIGKILL)
        except (ProcessLookupError, PermissionError):
            pass
        self.process.wait()
        for stream in (self.process.stdin, self.process.stdout, self.process.stderr):
            if stream is not None:
                stream.close()

    def frame(self, seconds: float, index: int, sound_at: float, keep: bool = True) -> bytes:
        """One frame's pixels, RGBA and bottom row first: the shader at `seconds` as frame `index`, hearing the sound at `sound_at`.

        Raises:
            Broken: The shader did not compile on the renderer (`Slow` where the deadline passed first).
            Unavailable: The renderer could not start or ended without a frame.
        """
        assert self.process.stdin is not None and self.process.stdout is not None
        updates, extra = self.feeds.at(seconds, sound_at)
        ask = {"t": seconds, "i": index, "dt": 1.0 / self.feeds.fps, "keep": keep, **extra,
               "feeds": [[which, len(data)] for which, data in updates]}
        try:
            self.process.stdin.write(json.dumps(ask).encode() + b"\n" + b"".join(data for _, data in updates))
            self.process.stdin.flush()
        except BrokenPipeError:
            raise self.ended() from None
        wanted = self.size if keep else 1
        held = bytearray()
        descriptor = self.process.stdout.fileno()
        while len(held) < wanted:
            left = self.deadline - time.monotonic()
            if left <= 0:
                raise Slow([f"Rendering it took more than the {RENDER_SECONDS} seconds a render may. Render it smaller, "
                            "shorter, or at fewer frames a second, or make the shader cheaper."])
            ready, _, _ = select.select([descriptor], [], [], min(left, 1.0))
            if ready:
                chunk = os.read(descriptor, min(wanted - len(held), 1 << 22))
                if not chunk:
                    raise self.ended()
                held += chunk
        return bytes(held)

    def ended(self) -> Exception:
        """Why the renderer ended before it gave a frame: the shader's fault, or the machine's."""
        try:
            self.process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            self.process.kill()
            self.process.wait()
        assert self.process.stderr is not None
        said = self.process.stderr.read().decode(errors="replace").strip()
        if self.process.returncode == NOT_COMPILED:
            return Broken([f"The renderer's OpenGL ES refused it: {said[-1000:]}"])
        return Unavailable(f"the renderer could not draw on this machine: {said[-300:] or f'it ended with status {self.process.returncode}'}")


class Feeds:
    """A render's library files in its directory: each picture decoded once, each video decoding, the sound's analysis.

    Raises (on construction):
        Broken: A file is too large, is not the picture or video it is bound as, or is larger than a texture may be.
        Unavailable: The machine has no ffmpeg.
    """

    def __init__(self, inputs: Inputs, folder: Path, fps: float) -> None:
        self.fps = fps
        self.kinds = inputs.kinds()
        self.analysis = inputs.analysis
        self.files: dict[str, tuple[int, int, float]] = {}
        self.numbers: dict[str, int] = {}
        self.videos: dict[str, shader_inputs.VideoFeed] = {}
        for number, (tag, kind, data) in enumerate(inputs.media):
            if len(data) > shader_inputs.INPUT_BYTES:
                raise Broken([f"{tag} is over the {shader_inputs.INPUT_BYTES // (1024 * 1024)} MB a shader reads."])
            name = f"input-{number}"
            shader_inputs.placed(folder, name, data)
            try:
                width, height, seconds = shader_inputs.facts(folder, name)
            except ValueError as reason:
                raise Broken([f"{tag} could not be read as a {kind}: {reason}."]) from None
            if kind == "picture":
                if max(width, height) > shader_inputs.PICTURE_SIDE:
                    raise Broken([f"{tag} is {width}x{height}; a picture a shader reads is {shader_inputs.PICTURE_SIDE} pixels a side at most."])
                try:
                    rows = shader_inputs.picture_rows(folder, name, width, height)
                except ValueError as reason:
                    raise Broken([f"{tag} could not be decoded: {reason}."]) from None
                (folder / f"{name}.texture").write_bytes(rows)
                (folder / f"{name}.texture").chmod(0o644)
            elif width * height > shader_inputs.VIDEO_PIXELS:
                raise Broken([f"{tag} is {width}x{height}; a video a shader reads is {shader_inputs.VIDEO_PIXELS:,} pixels at most, like 1920x1080."])
            else:
                self.videos[tag] = shader_inputs.VideoFeed(folder, name, width, height, seconds, fps)
            self.files[tag] = (width, height, seconds)
            self.numbers[tag] = number
        self.positions: dict[str, int] = {}
        self.sound_position = -1

    def described(self, inputs: list[dict[str, Any]]) -> list[dict[str, Any]]:
        """The layout's inputs with their sizes and files, as the renderer takes them, minding where each one is."""
        made = []
        for index, item in enumerate(inputs):
            if item["kind"] == "sound":
                self.sound_position = index
                made.append({**item, "width": shader_inputs.TEXTURE_WIDTH, "height": 2})
                continue
            width, height, _ = self.files[item["tag"]]
            number = self.numbers[item["tag"]]
            self.positions[item["tag"]] = index
            made.append({**item, "width": width, "height": height, "file": f"input-{number}.texture"})
        return made

    def at(self, seconds: float, sound_at: float) -> tuple[list[tuple[int, bytes]], dict[str, Any]]:
        """What a frame is given: each video's frame and the sound's texture, then the levels and each video's time."""
        updates = [(self.positions[tag], feed.frame(seconds)) for tag, feed in self.videos.items() if tag in self.positions]
        extra: dict[str, Any] = {}
        if self.analysis is not None:
            extra["values"] = self.analysis.values(sound_at)
            if self.sound_position >= 0:
                updates.append((self.sound_position, self.analysis.texture(sound_at)))
        times = {self.positions[tag]: math.fmod(seconds, length) if length > 0 else 0.0
                 for tag, (_, _, length) in self.files.items() if tag in self.videos and tag in self.positions}
        if times:
            extra["times"] = times
        return updates, extra

    def close(self) -> None:
        """End every video's decoder."""
        for feed in self.videos.values():
            feed.close()


@contextmanager
def drawing(checked: Checked, inputs: Inputs, width: int, height: int, fps: float, deadline: float,
            threads: int = 0) -> Iterator[tuple[Raster, Path]]:
    """A renderer with the shader compiled at a render's size and its files read, and the directory made for the render.

    Raises:
        Broken, Unavailable: as `Feeds` and `Raster.frame` do.
    """
    with tempfile.TemporaryDirectory(prefix="moody-render-") as made, ExitStack() as stack:
        folder = Path(made)
        # The renderer and the decoders are another user: they read their files here, and ffmpeg writes here
        folder.chmod(0o777)
        feeds = Feeds(inputs, folder, fps)
        stack.callback(feeds.close)
        raster = Raster(checked, feeds, width, height, fps, folder, deadline, threads)
        stack.callback(raster.close)
        yield raster, folder


def sized(width: int, height: int) -> tuple[int, int]:
    """A render's size, as the bounds allow and H.264 needs (even sides).

    Raises:
        Broken: A side outside `SIDE_PIXELS`, or more pixels than `MOST_PIXELS`.
    """
    low, high = SIDE_PIXELS
    if not (low <= width <= high and low <= height <= high) or width * height > MOST_PIXELS:
        raise Broken([f"A render is {low} to {high} pixels a side and {MOST_PIXELS:,} pixels at most, like 1280x720 or 1080x1920; {width}x{height} is not."])
    return width - width % 2, height - height % 2


def brightness(pixels: bytes) -> float:
    """The mean brightness of an RGBA frame, 0 to 255, from a sample of its pixels."""
    step = max(4, (len(pixels) // 4 // 4096) * 4)
    sample = [pixels[index : index + 3] for index in range(0, len(pixels) - 3, step)]
    return sum(0.2126 * r + 0.7152 * g + 0.0722 * b for r, g, b in sample) / max(len(sample), 1)


def ffmpeg() -> str:
    """Where ffmpeg is.

    Raises:
        Unavailable: The machine has none.
    """
    found = shutil.which("ffmpeg")
    if found is None:
        raise Unavailable("the machine this turn runs on has no ffmpeg, which writes a render")
    return found


def encoder(width: int, height: int, fps: float, output: list[str], folder: Path, flip: bool = True) -> subprocess.Popen[bytes]:
    """ffmpeg reading raw RGBA frames on its input, bottom row first where `flip` says, and writing `output` in `folder`."""
    return subprocess.Popen(
        [ffmpeg(), "-nostdin", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{width}x{height}",
         "-r", f"{fps:g}", "-i", "pipe:0", *(["-vf", "vflip"] if flip else []), *output],
        cwd=folder,
        env={"PATH": os.defpath},
        stdin=subprocess.PIPE,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
    )


def encoded(process: subprocess.Popen[bytes], frames: Iterator[bytes], deadline: float) -> None:
    """Feed frames to an encoder and wait for it to finish its file.

    Raises:
        Unavailable: ffmpeg failed or ran past the deadline.
    """
    assert process.stdin is not None and process.stderr is not None
    try:
        for pixels in frames:
            process.stdin.write(pixels)
        process.stdin.close()
        process.wait(timeout=max(deadline - time.monotonic(), 5.0))
    except (BrokenPipeError, subprocess.TimeoutExpired):
        process.kill()
        process.wait()
    if process.returncode != 0:
        raise Unavailable(f"ffmpeg could not write the render: {process.stderr.read().decode(errors='replace').strip()[-300:]}")


def video_output(quality: str, name: str) -> list[str]:
    """ffmpeg's arguments for a part of a clip: H.264 at `quality`, in MPEG-TS, which joins with no new encode."""
    return ["-c:v", "libx264", "-preset", "veryfast", "-crf", quality, "-pix_fmt", "yuv420p", "-f", "mpegts", name]


def first_picture(pixels: bytes, width: int, height: int, folder: Path, size: tuple[int, int] | None = None) -> bytes:
    """A frame, bottom row first, as the small JPEG `look` hands the model, or fitted in `size` for a page's poster."""
    if size is None:
        looked = look_arguments("image", 0.0)
        place = looked.index("-vf") + 1
        shaped = [*looked[:place], f"vflip,{looked[place]}", *looked[place + 1 :]]
    else:
        shaped = ["-vf", f"vflip,scale={size[0]}:{size[1]}:force_original_aspect_ratio=decrease", "-frames:v", "1", "-q:v", POSTER_QUALITY]
    encoded(encoder(width, height, 1, [*shaped, "look.jpg"], folder, flip=False), iter([pixels]), time.monotonic() + 30)
    return (folder / "look.jpg").read_bytes()


def draw_segment(segment: Segment) -> Drawn:
    """Draw a segment's frames and encode each of its parts: what one renderer does, here or on another container.

    Raises:
        Broken, Unavailable: as `drawing` and `Raster.frame` do.
    """
    deadline = time.monotonic() + segment.seconds
    fps = segment.fps
    width, height = segment.width, segment.height
    with drawing(segment.checked, segment.inputs, width, height, fps, deadline, segment.threads) as (raster, folder):
        parts: list[bytes] = []
        lights: list[float] = []
        timed, spent = 0, 0.0
        for index in range(segment.begin, segment.cuts[0]):
            raster.frame(segment.origin + index / fps, index, segment.sound_origin + index / fps, keep=False)
        for part, (first, last) in enumerate(zip(segment.cuts, segment.cuts[1:])):
            held: list[bytes] = []

            def frames(first: int = first, last: int = last, held: list[bytes] = held) -> Iterator[bytes]:
                nonlocal timed, spent
                for index in range(first, last):
                    began = time.monotonic()
                    pixels = raster.frame(segment.origin + index / fps, index, segment.sound_origin + index / fps)
                    if index > segment.cuts[0]:
                        spent += time.monotonic() - began
                        timed += 1
                    if index == first:
                        lights.append(round(brightness(pixels), 1))
                    if segment.raw:
                        held.append(pixels)
                    yield pixels

            if segment.raw:
                for _ in frames():
                    pass
                parts.append(b"" if segment.measuring else held[-1])
                continue
            name = f"part-{part}.ts"
            encoded(encoder(width, height, fps, video_output(segment.qualities[part], name), folder), frames(), deadline)
            parts.append((folder / name).read_bytes())
    return Drawn(tuple(parts), tuple(lights), round(spent / timed, 3) if timed else 0.0)


def sent(drawn: Drawn) -> Iterator[Drawn | tuple[int, bytes]]:
    """What a segment made, in pieces small enough to leave a renderer with no network: the segment without its parts, then each part's bytes.

    A piece is the part's number and at most `PIECE_BYTES` of it, in order; a
    part with no bytes is one empty piece, so every part arrives. `received`
    puts them together.
    """
    yield replace(drawn, parts=())
    for number, part in enumerate(drawn.parts):
        for start in range(0, max(1, len(part)), PIECE_BYTES):
            yield number, part[start:start + PIECE_BYTES]


def received(pieces: Iterable[Drawn | tuple[int, bytes]]) -> Drawn:
    """The segment `sent` took apart, whole again."""
    arriving = iter(pieces)
    drawn = next(arriving)
    parts: dict[int, list[bytes]] = {}
    for number, piece in arriving:
        parts.setdefault(number, []).append(piece)
    return replace(drawn, parts=tuple(b"".join(held) for held in parts.values()))


def local_fan_out(segments: list[Segment]) -> list[Drawn]:
    """Draw segments on this machine, as many side by side as it has cores to share (`local_lanes`), the cores split between them."""
    lanes = max(1, min(local_lanes(), len(segments)))
    shared = [Segment(**{**one.__dict__, "threads": max(1, cores() // lanes)}) for one in segments]
    if lanes == 1:
        return [draw_segment(one) for one in shared]
    with ThreadPoolExecutor(lanes) as pool:
        return list(pool.map(draw_segment, shared))


def cores() -> int:
    """The cores this process may use: its cgroup's CPU quota where one is set, else the cores it may be scheduled on.

    A container's quota is not what `os.cpu_count` says, which is the
    host's, and llvmpipe starts a thread for every core it sees; a renderer
    given more threads than its share of cores only waits on them.
    """
    seen = len(os.sched_getaffinity(0)) if hasattr(os, "sched_getaffinity") else os.cpu_count() or 1
    try:
        quota, period = Path("/sys/fs/cgroup/cpu.max").read_text().split()[:2]
        if quota != "max":
            return max(1, min(seen, int(int(quota) / int(period) + 0.5)))
    except (OSError, ValueError):
        pass
    return max(1, seen)


def local_lanes() -> int:
    """How many renderers this machine draws side by side: one per two cores, so each keeps a core for its readback and encoding."""
    return max(1, cores() // 2)


@dataclass(frozen=True)
class Shot:
    """One scene of a clip: a shader, its files, where in its time it starts, and how long it shows."""

    checked: Checked
    inputs: Inputs
    at: float
    seconds: float
    fade: bool = True
    """Whether it crossfades in from the scene before it, or cuts."""


@dataclass
class Plan:
    """How a clip is drawn: its segments, and the order its parts go in, each a part or a crossfade of two."""

    segments: list[Segment] = field(default_factory=list)
    order: list[tuple[Any, ...]] = field(default_factory=list)
    """`("part", segment, part)` or `("fade", (segment, part), (segment, part), frames)`."""
    frames: int = 0


def plan(shots: list[Shot], width: int, height: int, fps: int, loop: bool, fade_seconds: float, lanes: int) -> Plan:
    """Cut a clip into segments and parts: the frames each scene shows, the stretches its crossfades are made of.

    Scene `i` shows `n_i` frames. Where scene `i + 1` fades in over `f`
    frames, scene `i` is drawn `f` frames past its end (its tail) and scene
    `i + 1`'s first `f` frames (its head) are the crossfade's other half, so
    the clip is as long as its scenes together. A looping clip is one scene
    whose tail fades over its own head and opens the clip. A scene with no
    passes is split into up to `lanes` segments of its body; a scene with
    passes is one segment from its first frame.
    """
    made = Plan()
    count = len(shots)
    frames = [max(1, round(shot.seconds * fps)) for shot in shots]
    if loop:
        fades = [min(round(LOOP_FADE_SECONDS * fps), round(frames[0] * LOOP_FADE_SHARE))]
    else:
        fades = [0] + [min(round(fade_seconds * fps), round(min(frames[i - 1], frames[i]) * SCENE_FADE_SHARE)) if shots[i].fade else 0
                       for i in range(1, count)]
    heads: dict[int, tuple[int, int]] = {}
    tails: dict[int, tuple[int, int]] = {}
    bodies: dict[int, list[tuple[int, int]]] = {}
    shown = 0
    for i, shot in enumerate(shots):
        head = fades[0] if loop else fades[i]
        tail = fades[0] if loop else (fades[i + 1] if i + 1 < count else 0)
        n = frames[i]
        start = round(shot.at * fps) if shot.checked.stateful else 0
        origin = 0.0 if shot.checked.stateful else shot.at
        sound_origin = (shown - start) / fps + (shot.at if count == 1 else 0.0)
        cuts = [start + c for c in (0, head, n, n + tail)]
        if shot.checked.stateful:
            spans = [(cuts[0], cuts[1]), (cuts[1], cuts[2]), (cuts[2], cuts[3])]
            kept = [span for span in spans if span[1] > span[0]]
            points = tuple(dict.fromkeys([kept[0][0], *(span[1] for span in kept)]))
            index = len(made.segments)
            made.segments.append(Segment(shot.checked, shot.inputs, width, height, fps, origin, sound_origin, 0, points,
                                         tuple(FADE_CRF if span != spans[1] else CLIP_CRF for span in kept), scene=i))
            where = {span: (index, number) for number, span in enumerate(kept)}
            if head:
                heads[i] = where[spans[0]]
            if tail:
                tails[i] = where[spans[2]]
            bodies[i] = [where[spans[1]]] if spans[1][1] > spans[1][0] else []
        else:
            def add(first: int, last: int, quality: str, shot: Shot = shot, origin: float = origin, sound_origin: float = sound_origin,
                    scene: int = i) -> tuple[int, int]:
                made.segments.append(Segment(shot.checked, shot.inputs, width, height, fps, origin, sound_origin, first, (first, last),
                                             (quality,), scene=scene))
                return len(made.segments) - 1, 0

            if head:
                heads[i] = add(cuts[0], cuts[1], FADE_CRF)
            body = cuts[2] - cuts[1]
            pieces = max(1, min(lanes, body // SEGMENT_FRAMES))
            edges = [cuts[1] + body * k // pieces for k in range(pieces + 1)]
            bodies[i] = [add(a, b, CLIP_CRF) for a, b in zip(edges, edges[1:]) if b > a]
            if tail:
                tails[i] = add(cuts[2], cuts[3], FADE_CRF)
        shown += n
    if loop and fades[0]:
        made.order.append(("fade", tails[0], heads[0], fades[0]))
    for i in range(count):
        made.order += [("part", *where) for where in bodies[i]]
        if not loop and i + 1 < count and fades[i + 1]:
            made.order.append(("fade", tails[i], heads[i + 1], fades[i + 1]))
    made.frames = sum(frames)
    return made


def assemble(plan_made: Plan, drawn: list[Drawn], width: int, height: int, fps: int, folder: Path,
             track: tuple[bytes, float, float] | None, deadline: float) -> bytes:
    """Join a clip's parts in order, each crossfade encoded from its two halves, with the sound under it: the MP4.

    `track` is the sound's file, its period, and where in it the clip starts.

    Raises:
        Unavailable: ffmpeg failed.
    """
    pieces: list[str] = []
    for number, step in enumerate(plan_made.order):
        if step[0] == "part":
            name = f"piece-{number}.ts"
            (folder / name).write_bytes(drawn[step[1]].parts[step[2]])
        else:
            (out_segment, out_part), (in_segment, in_part), frames = step[1], step[2], step[3]
            (folder / "outgoing.ts").write_bytes(drawn[out_segment].parts[out_part])
            (folder / "incoming.ts").write_bytes(drawn[in_segment].parts[in_part])
            name = f"piece-{number}.ts"
            # Short transport streams can lack a nominal rate. FFmpeg 7.1 requires one on both xfade inputs.
            timing = f"settb=1/{fps},setpts=N,fps={fps}"
            run_ffmpeg(folder, ["-i", "outgoing.ts", "-i", "incoming.ts", "-filter_complex",
                                f"[0:v]{timing}[a];[1:v]{timing}[b];"
                                f"[a][b]xfade=transition=fade:duration={frames / fps:.6f}:offset=0,format=yuv420p",
                                "-frames:v", str(frames), *video_output(CLIP_CRF, name)], deadline)
        pieces.append(name)
    (folder / "pieces.txt").write_text("".join(f"file '{name}'\n" for name in pieces))
    seconds = plan_made.frames / fps
    arguments = ["-f", "concat", "-safe", "0", "-i", "pieces.txt"]
    if track is not None:
        data, period, start = track
        shader_inputs.placed(folder, "sound-source", data)
        try:
            shader_inputs.sound_period_wave(folder, "sound-source", period, "sound.wav")
        except ValueError as reason:
            raise Unavailable(f"the sound could not be decoded for the clip: {reason}") from None
        arguments += ["-stream_loop", "-1", "-i", "sound.wav", "-filter_complex",
                      f"[1:a]atrim=start={math.fmod(start, period):.6f}:duration={seconds:.6f},asetpts=PTS-STARTPTS[s]",
                      "-map", "0:v", "-map", "[s]", "-c:a", "aac", "-b:a", "192k"]
    run_ffmpeg(folder, [*arguments, "-c:v", "copy", "-t", f"{seconds:.6f}", "-movflags", "+faststart", "clip.mp4"], deadline)
    return (folder / "clip.mp4").read_bytes()


def run_ffmpeg(folder: Path, arguments: list[str], deadline: float) -> None:
    """Run ffmpeg over files of the render's own making in `folder`.

    Raises:
        Unavailable: It failed or ran past the deadline.
    """
    try:
        ran = subprocess.run([ffmpeg(), "-nostdin", "-loglevel", "error", "-y", *arguments], cwd=folder, env={"PATH": os.defpath},
                             capture_output=True, text=True, errors="replace", timeout=max(deadline - time.monotonic(), 30.0))
    except subprocess.TimeoutExpired:
        raise Unavailable("ffmpeg took too long joining the clip") from None
    if ran.returncode != 0:
        raise Unavailable(f"ffmpeg could not join the clip: {ran.stderr.strip()[-300:]}")


def poster(checked: Checked, inputs: Inputs | None = None) -> bytes:
    """The first frame of a shader at `POSTER_SIZE`, as a JPEG: what the player shows where it cannot run, and the model looks at.

    Raises:
        Broken, Unavailable: as `draw_segment` does.
    """
    width, height = POSTER_SIZE
    pixels = draw_segment(Segment(checked, inputs or Inputs(), width, height, CLIP_DEFAULTS[1], 0.0, 0.0, 0, (0, 1), ("",), raw=True)).parts[0]
    with tempfile.TemporaryDirectory(prefix="moody-poster-") as made:
        return first_picture(pixels, width, height, Path(made), POSTER_SIZE)


def render_still(checked: Checked, at: float, width: int, height: int, inputs: Inputs | None = None) -> Rendered:
    """The shader's frame at `at` seconds, as a PNG at `width` by `height`; a shader with passes is simulated up to it.

    Raises:
        Broken: A size or time out of bounds, a shader the renderer refuses, or one slower than a render may be.
        Unavailable: The machine cannot render.
    """
    if not 0 <= at <= LATEST_STILL:
        raise Broken([f"at is a time from 0 to {LATEST_STILL:g} seconds into the shader."])
    width, height = sized(width, height)
    fps = CLIP_DEFAULTS[1]
    index = round(at * fps)
    if checked.stateful:
        segment = Segment(checked, inputs or Inputs(), width, height, fps, 0.0, 0.0, 0, (index, index + 1), ("",), raw=True)
    else:
        segment = Segment(checked, inputs or Inputs(), width, height, fps, at - index / fps, at - index / fps, index, (index, index + 1), ("",), raw=True)
    began = time.monotonic()
    pixels = draw_segment(segment).parts[0]
    spent = time.monotonic() - began
    with tempfile.TemporaryDirectory(prefix="moody-still-") as made:
        folder = Path(made)
        encoded(encoder(width, height, fps, ["-frames:v", "1", "-pix_fmt", "rgb24", "still.png"], folder), iter([pixels]), time.monotonic() + 60)
        look = first_picture(pixels, width, height, folder)
        return Rendered((folder / "still.png").read_bytes(), look, 1, round(spent, 3), round(brightness(pixels), 1))


def loop_frames(seconds: float, fps: int, loop: bool) -> tuple[int, int]:
    """How many frames a clip has, and over how many of its opening frames a looping clip fades in from past its end."""
    count = max(1, round(seconds * fps))
    fade = min(round(LOOP_FADE_SECONDS * fps), round(count * LOOP_FADE_SHARE)) if loop else 0
    return count, fade


def render_clip(checked: Checked, start: float, seconds: float, fps: int, width: int, height: int, loop: bool,
                inputs: Inputs | None = None, fan_out: FanOut | None = None, lanes: int = 0) -> Rendered:
    """The shader from `start` for `seconds`, at `fps`, as an H.264 MP4, looping seamlessly where `loop` says, with its sound.

    Raises:
        Broken: Bounds not met, a shader the renderer refuses, or one too slow for the clip asked.
        Unavailable: The machine cannot render or encode.
    """
    return render_scenes([Shot(checked, inputs or Inputs(), start, seconds)], fps, width, height, loop, SCENE_FADE_SECONDS,
                         fan_out=fan_out, lanes=lanes)


def render_scenes(shots: list[Shot], fps: int, width: int, height: int, loop: bool = False, fade_seconds: float = SCENE_FADE_SECONDS,
                  track: tuple[bytes, Analysis] | None = None, fan_out: FanOut | None = None, lanes: int = 0) -> Rendered:
    """A clip of one or more scenes, joined by crossfades or cuts (`plan`, `assemble`), with a sound under it.

    Each scene's first frames are drawn first and timed (`measured`), so a
    clip whose frames would not fit in `RENDER_SECONDS` across the lanes it
    is drawn in is refused before the rest is drawn (`Slow`). `fan_out`
    draws segments elsewhere, `lanes` of them side by side; without it they
    are drawn on this machine (`local_fan_out`). `track` is the clip's
    sound and its analysis; without it a one-scene clip carries its shader's
    sound, from the scene's start.

    Raises:
        Broken: Bounds not met, a shader the renderer refuses, or a clip too slow to draw.
        Unavailable: The machine cannot render or encode.
    """
    low, high = CLIP_SECONDS
    if not 1 <= len(shots) <= MOST_SCENES:
        raise Broken([f"A clip has 1 to {MOST_SCENES} scenes."])
    for shot in shots:
        if not 0 <= shot.at <= LATEST_STILL:
            raise Broken([f"at is a time from 0 to {LATEST_STILL:g} seconds into the shader."])
    total = sum(shot.seconds for shot in shots)
    if not low <= total <= high or any(shot.seconds <= 0 for shot in shots):
        raise Broken([f"seconds is {low:g} to {high:g} in all."])
    if not CLIP_RATES[0] <= fps <= CLIP_RATES[1]:
        raise Broken([f"fps is {CLIP_RATES[0]} to {CLIP_RATES[1]}."])
    if loop and len(shots) > 1:
        raise Broken(["loop is for a clip of one scene: a timeline runs from its first scene to its last."])
    width, height = sized(width, height)
    if fan_out is None:
        fan_out, lanes = local_fan_out, local_lanes()
    lanes = max(1, lanes)
    began = time.monotonic()
    each = measured(shots, width, height, fps, fan_out)
    made = plan(shots, width, height, fps, loop, fade_seconds, lanes)
    draws = [len(range(one.begin, one.cuts[-1])) for one in made.segments]
    work = [each[one.scene] * frames for one, frames in zip(made.segments, draws)]
    longest = max(work)
    estimate = max(longest, sum(work) / lanes)
    budget = RENDER_SECONDS - (time.monotonic() - began)
    if estimate > budget:
        slowest = max(range(len(shots)), key=lambda i: each[i])
        raise Slow([
            f"At {width}x{height} a frame of {'this shader' if len(shots) == 1 else f'scene {slowest + 1}'} takes {each[slowest]:.2f} s to "
            f"draw here, so this clip would take {estimate / 60:.1f} min across {lanes} renderer{'s' if lanes != 1 else ''}, past the "
            f"{RENDER_SECONDS // 60} min a render may run. Render fewer seconds, fewer frames a second, a smaller size, or make the "
            "shader cheaper (fewer steps or samples)."
        ])
    deadline = began + RENDER_SECONDS + 60
    segments = [Segment(**{**one.__dict__, "seconds": max(30.0, deadline - time.monotonic())}) for one in made.segments]
    drawn = fan_out(segments)
    if track is None and len(shots) == 1 and shots[0].inputs.sound is not None and shots[0].inputs.analysis is not None:
        sound: tuple[bytes, float, float] | None = (shots[0].inputs.sound, shots[0].inputs.analysis.period, shots[0].at)
    elif track is not None:
        sound = (track[0], track[1].period, 0.0)
    else:
        sound = None
    with tempfile.TemporaryDirectory(prefix="moody-clip-") as folder_made:
        # The sound's decoder is another user, which reads the sound and writes its wave here
        Path(folder_made).chmod(0o777)
        data = assemble(made, drawn, width, height, fps, Path(folder_made), sound, deadline)
    first = made.order[0]
    light = drawn[first[1][0]].brightness[first[1][1]] if first[0] == "fade" else drawn[first[1]].brightness[first[2]]
    timed = [one.seconds_per_frame for one in drawn if one.seconds_per_frame]
    try:
        look = picture_of(data, "video")
    except NoPicture as reason:
        raise Unavailable(f"no picture could be made of the clip: {reason}") from None
    return Rendered(data, look, made.frames, round(max(timed) if timed else max(each), 3), light, len(made.segments))


def measured(shots: list[Shot], width: int, height: int, fps: int, fan_out: FanOut) -> list[float]:
    """How long a frame of each scene takes to draw at a size, where the clip is drawn: the second of its first two frames, timed.

    The frames are drawn through `fan_out`, so a clip drawn on other
    containers is timed on one of them, with the threads a renderer has there.

    Raises:
        Broken, Unavailable: as `draw_segment` does.
    """
    segments = []
    for shot in shots:
        start = round(shot.at * fps) if not shot.checked.stateful else 0
        origin = shot.at - start / fps if not shot.checked.stateful else 0.0
        segments.append(Segment(shot.checked, shot.inputs, width, height, fps, origin, origin, start, (start, start + 1, start + 2),
                                ("", ""), raw=True, seconds=RENDER_SECONDS, measuring=True))
    began = time.monotonic()
    drawn = fan_out(segments)
    return [one.seconds_per_frame or (time.monotonic() - began) / 2 for one in drawn]
