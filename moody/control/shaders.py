# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Shader art: a Shadertoy-style shader checked, shown live in the conversation, and rendered to a still or a clip.

The agent writes a fragment shader the way the `shaders` skill teaches: a
`mainImage(out vec4 fragColor, in vec2 fragCoord)` that calls the skill's GLSL
library by name (`sdRoundBox`, `fbm`, `tonemapAgX`) without pasting it. The
library and its bundler and linter are the skill's own (`glsl_tools.py`, read
from the skill's folder, `tools`), so the code the agent is taught by is the
code its shaders are checked with.

`check` bundles the shader (each library function it calls, and what those
call, inlined before it), lints it with the skill's rules, and compiles the
whole unit, the WebGL2 prelude that declares Shadertoy's uniforms included,
with glslang as GLSL ES 3.00: the language the person's browser runs. A
problem is said with the line of the agent's own source it is on, or the
library function it is in (`located`), so the next attempt fixes the right
line. glslang runs as `looking.py` runs ffmpeg: as another user where the
worker is root, with an empty environment, on a file in a directory made for
it, for `COMPILE_SECONDS` at most, over a source of `SOURCE_BYTES` at most.

`player_page` fills the one player page (`shader_player.html`) with a checked
shader: a self-contained WebGL2 canvas that the artifact frame runs as any
published page, with nothing loaded from anywhere. The page carries the
bundled shader as data, so a published page is also where the shader is kept:
`published_shader` reads it back for a render or a change.

`render_still` and `render_clip` draw the shader on the worker's CPU, since
the control plane has no GPU: OpenGL ES 3 on Mesa's llvmpipe through a
surfaceless EGL display (`shader_raster.py`), so the program compiled is the
GLSL ES 3.00 one the person's browser compiles, drawn by a JIT that uses
every core. Measured on the same templates at 1280x720 with four cores,
llvmpipe drew a frame 4 to 25 times faster than headless Chromium's
SwiftShader WebGL2 (a 2D poster 0.05 s against 0.39 s, a raymarched still
life 0.08 s against 0.44 s, volumetric clouds 0.6 s against 6.5 s), and it
needs no browser in the image. The renderer is a child process, since Mesa
compiles code a model wrote: it runs as another user where the worker is
root, with an environment that names its platform and nothing else, no
network to reach (it opens no socket; Python's isolated mode reads no
`site` of the worker's), and is killed whole once `RENDER_SECONDS` have
passed. Its frames, raw pixels, go to ffmpeg: one PNG, or an H.264 MP4.
A render's cost is measured on its own first frames, and a clip whose
frames would not fit in that time is refused before it is drawn, in a
sentence that says how long a frame takes and what to change (`Slow`). A
clip that loops crossfades its last `LOOP_FADE_SECONDS` into its opening:
the clip is drawn that much longer, and each of its first frames is the
shader at its own time mixed with the shader one clip length later
(`loop_mix`), so its last frame runs on into its first with no jump.

Failures are told apart as the thumbnails tell them: `Broken` is the
shader's own (it does not compile, it is too large, it is too slow to
render), in words for the model; `thumbs.Unavailable` is the machine's (no
glslang, no OpenGL ES, no ffmpeg, no account to run them as).
"""

from __future__ import annotations

import base64
import functools
import html
import importlib.util
import json
import os
import re
import select
import shutil
import signal
import subprocess
import sys
import tempfile
import time
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from types import ModuleType
from typing import Any, Iterator

from definitions import skills_directory
from looking import look_arguments, picture_of, NoPicture, unprivileged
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
# How long glslang may take over one shader
COMPILE_SECONDS = 30
# How many problems a failed check reports: the first ones are the ones to fix
PROBLEMS_SHOWN = 12
# The sizes a render may be, in pixels, and its default
SIDE_PIXELS = (16, 1920)
MOST_PIXELS = 1920 * 1080
SIZE = (1280, 720)
# A clip's length in seconds and its frame rate: the bounds and the defaults
CLIP_SECONDS = (0.5, 20.0)
CLIP_RATES = (1, 60)
CLIP_DEFAULTS = (4.0, 30)
# How long a still may be from the shader's start, in seconds
LATEST_STILL = 3600.0
# The longest a clip's crossfade into its own opening runs, and the share of the clip it may take at most
LOOP_FADE_SECONDS = 1.0
LOOP_FADE_SHARE = 0.25
# How long one render may run, from the renderer's start to the file
RENDER_SECONDS = 300
# The picture the player shows where a browser cannot run the shader, and the model looks at: the first frame
POSTER_SIZE = (640, 360)
# ffmpeg's quality for a clip (lower is better; 18 is near transparent) and for the poster's JPEG (2 best to 31)
CLIP_CRF = "18"
POSTER_QUALITY = "4"
# The renderer, run as a child process, the statuses it ends with, and the environment it is given
RASTER = "shader_raster.py"
NOT_COMPILED = 3
RASTER_ENVIRONMENT = {"EGL_PLATFORM": "surfaceless", "LIBGL_ALWAYS_SOFTWARE": "1", "GALLIUM_DRIVER": "llvmpipe",
                      "MESA_SHADER_CACHE_DISABLE": "true"}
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


class Broken(Exception):
    """Why a shader cannot be shown or rendered, as lines for the model: its own fault, each fixable in its source."""

    def __init__(self, problems: list[str]) -> None:
        super().__init__("\n".join(problems))
        self.problems = problems


@dataclass(frozen=True)
class Checked:
    """A shader that compiled: the agent's source, the paste-ready bundle, and what the bundle took from the library."""

    source: str
    bundled: str
    """The shader as one file for a Shadertoy-style host: the library functions it uses, then the source."""
    functions: tuple[str, ...]
    """The library functions inlined, by name, in the order they are declared."""
    warnings: tuple[str, ...]
    """What the linter and the compiler said that does not stop the shader, located as problems are."""

    @property
    def program(self) -> str:
        """The whole fragment shader a WebGL2 context compiles: the prelude, the bundle, and the `main` that calls it."""
        glsl = tools()
        return glsl.SHADERTOY_PRELUDE + self.bundled + glsl.MAIN_COMPLETE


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

    @property
    def opens_black(self) -> bool:
        """Whether the first frame is black by the thumbnails' test (`thumbs.BLACK_LEVEL`), so no tile is drawn of it."""
        return self.brightness < BLACK_LEVEL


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


def glslang() -> str:
    """Where glslang's validator is.

    Raises:
        Unavailable: The machine has none.
    """
    found = shutil.which("glslangValidator")
    if found is None:
        raise Unavailable("the machine this turn runs on has no glslangValidator, which compiles a shader")
    return found


def check(source: str) -> Checked:
    """Bundle, lint, and compile a shader, or say what is wrong with it, line by line.

    Raises:
        Broken: The source is empty or over `SOURCE_BYTES`, its bundle is over `BUNDLE_BYTES`, the
            linter found an error, or glslang did not compile it.
        Unavailable: The machine has no glslang or no account to run it as, or the skill is missing.
    """
    if not source.strip():
        raise Broken(["The shader is empty. Give its whole source, with its mainImage."])
    if len(source.encode()) > SOURCE_BYTES:
        raise Broken([f"The shader is over the {SOURCE_BYTES // 1024} KB a shader may be. Call the library by name instead of pasting it."])
    glsl, lib = tools(), library()
    bundled = glsl.bundle_source(lib, source, keep_docs=True)
    if len(bundled.encode()) > BUNDLE_BYTES:
        raise Broken([f"With the library it uses the shader is over the {BUNDLE_BYTES // 1024} KB a shader may be."])
    places = Places(source, bundled)
    found = [(finding.level, finding.message, rule_line(source, finding.message)) for finding in glsl.lint_shader(source, "shader", True)]
    lint = [(level, places.said(line, message, own=True)) for level, message, line in found]
    compiled = compile_findings(glsl.SHADERTOY_PRELUDE + bundled + glsl.MAIN_COMPLETE, glsl.SHADERTOY_PRELUDE.count("\n"), places)
    problems = [said for level, said in [*lint, *compiled] if level == "error"]
    if problems:
        shown = problems[:PROBLEMS_SHOWN]
        more = len(problems) - len(shown)
        raise Broken(shown + ([f"... and {more} more."] if more else []))
    functions = tuple(item.name for item in lib.bundle(source, False)[1] if item.kind == "fn")
    warnings = tuple(dict.fromkeys(said for level, said in [*lint, *compiled] if level != "error"))
    return Checked(source=source, bundled=bundled, functions=tuple(dict.fromkeys(functions)), warnings=warnings)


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
    """

    def __init__(self, source: str, bundled: str) -> None:
        self.lines = bundled.splitlines()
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
            return f"Line {line}: {message}"
        index = line - 1
        if index >= len(self.lines):
            return f"Where mainImage is called: {message}"
        if index < self.top:
            return f"Line {line}: {message}"
        if index > self.mark:
            return f"Line {index - self.mark - 1 + self.offset + 1}: {message}"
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


def player_page(checked: Checked, title: str, poster: bytes | None = None) -> str:
    """The player page with a checked shader in it: a self-contained page the artifact frame runs live.

    The shader goes in as JSON in a script element of its own, with every
    `<` escaped so nothing in it can close the element, and the title as
    text. `poster` is the JPEG of the first frame the page shows where the
    browser cannot run the shader.
    """
    glsl = tools()
    config = {
        "prelude": glsl.SHADERTOY_PRELUDE,
        "source": checked.bundled,
        "main": glsl.MAIN_COMPLETE,
        "poster": f"data:image/jpeg;base64,{base64.b64encode(poster).decode()}" if poster else None,
    }
    data = json.dumps(config).replace("<", "\\u003c")
    page = (HERE / PLAYER).read_text()
    return page.replace("{{title}}", html.escape(title)).replace("{{config}}", data)


def published_shader(page: str) -> str | None:
    """The bundled shader a published player page carries, or nothing where the page is not one."""
    found = CONFIG_ELEMENT.search(page)
    if not found:
        return None
    try:
        config = json.loads(found[1])
    except ValueError:
        return None
    source = config.get("source") if isinstance(config, dict) else None
    return source if isinstance(source, str) else None


class Slow(Broken):
    """A render that would take longer than a render may, said with how long a frame takes and what to change."""


class Raster:
    """One renderer (`shader_raster.py`) drawing a checked shader's frames, as a child process killed whole when done.

    The child is that file copied into a directory made for the render, run
    by this worker's Python in isolated mode, as another user where the
    worker is root, with an environment that names only the surfaceless EGL
    platform and Mesa's software driver. A frame is asked for in a line on
    its input and read whole from its output; every read waits until
    `deadline` at most.
    """

    def __init__(self, checked: Checked, width: int, height: int, fps: float, folder: Path, deadline: float) -> None:
        self.size = width * height * 4
        self.deadline = deadline
        try:
            account = unprivileged()
        except NoPicture as reason:
            raise Unavailable(str(reason)) from None
        for name, text in (("raster.py", (HERE / RASTER).read_text()), ("program.frag", checked.program)):
            (folder / name).write_text(text)
            (folder / name).chmod(0o644)
        self.process = subprocess.Popen(
            [sys.executable, "-I", "raster.py", "program.frag", str(width), str(height), f"{fps:g}"],
            cwd=folder,
            env={"PATH": os.defpath, "HOME": str(folder), **RASTER_ENVIRONMENT},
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

    def frame(self, seconds: float, index: int, also: float = -1.0, weight: float = 0.0) -> bytes:
        """One frame's pixels, RGBA and top row first: the shader at `seconds`, mixed with it at `also` by `weight`.

        Raises:
            Broken: The shader did not compile on the renderer (`Slow` where the deadline passed first).
            Unavailable: The renderer could not start or ended without a frame.
        """
        assert self.process.stdin is not None and self.process.stdout is not None
        try:
            self.process.stdin.write(f"{seconds!r} {index} {also!r} {weight!r}\n".encode())
            self.process.stdin.flush()
        except BrokenPipeError:
            raise self.ended() from None
        held = bytearray()
        descriptor = self.process.stdout.fileno()
        while len(held) < self.size:
            left = self.deadline - time.monotonic()
            if left <= 0:
                raise Slow([f"Rendering it took more than the {RENDER_SECONDS} seconds a render may. Render it smaller, "
                            "shorter, or at fewer frames a second, or make the shader cheaper."])
            ready, _, _ = select.select([descriptor], [], [], min(left, 1.0))
            if ready:
                chunk = os.read(descriptor, min(self.size - len(held), 1 << 22))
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


@contextmanager
def drawing(checked: Checked, width: int, height: int, fps: float, deadline: float) -> Iterator[tuple[Raster, Path]]:
    """A renderer with the shader compiled at a render's size, and the directory made for the render.

    Raises:
        Broken, Unavailable: as `Raster.frame` does.
    """
    with tempfile.TemporaryDirectory(prefix="moody-render-") as made:
        folder = Path(made)
        # The renderer is another user: it reads its program here, and ffmpeg writes the file here
        folder.chmod(0o777)
        raster = Raster(checked, width, height, fps, folder, deadline)
        try:
            yield raster, folder
        finally:
            raster.close()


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


def encoder(width: int, height: int, fps: float, output: list[str], folder: Path) -> subprocess.Popen[bytes]:
    """ffmpeg reading raw RGBA frames on its input and writing `output` in `folder`."""
    return subprocess.Popen(
        [ffmpeg(), "-nostdin", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{width}x{height}",
         "-r", f"{fps:g}", "-i", "pipe:0", *output],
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


def first_picture(pixels: bytes, width: int, height: int, folder: Path, size: tuple[int, int] | None = None) -> bytes:
    """A frame as the small JPEG `look` hands the model, or fitted in `size` for a page's poster."""
    if size is None:
        shaped = look_arguments("image", 0.0)
    else:
        shaped = ["-vf", f"scale={size[0]}:{size[1]}:force_original_aspect_ratio=decrease", "-frames:v", "1", "-q:v", POSTER_QUALITY]
    encoded(encoder(width, height, 1, [*shaped, "look.jpg"], folder), iter([pixels]), time.monotonic() + 30)
    return (folder / "look.jpg").read_bytes()


def poster(checked: Checked) -> bytes:
    """The first frame of a shader at `POSTER_SIZE`, as a JPEG: what the player shows where it cannot run, and the model looks at.

    Raises:
        Broken, Unavailable: as `Raster.frame` does.
    """
    width, height = POSTER_SIZE
    deadline = time.monotonic() + RENDER_SECONDS
    with drawing(checked, width, height, CLIP_DEFAULTS[1], deadline) as (raster, folder):
        return first_picture(raster.frame(0.0, 0), width, height, folder, POSTER_SIZE)


def render_still(checked: Checked, at: float, width: int, height: int) -> Rendered:
    """The shader's frame at `at` seconds, as a PNG at `width` by `height`.

    Raises:
        Broken: A size or time out of bounds, a shader the renderer refuses, or one slower than a render may be.
        Unavailable: The machine cannot render.
    """
    if not 0 <= at <= LATEST_STILL:
        raise Broken([f"at is a time from 0 to {LATEST_STILL:g} seconds into the shader."])
    width, height = sized(width, height)
    deadline = time.monotonic() + RENDER_SECONDS
    with drawing(checked, width, height, CLIP_DEFAULTS[1], deadline) as (raster, folder):
        began = time.monotonic()
        pixels = raster.frame(at, round(at * CLIP_DEFAULTS[1]))
        spent = time.monotonic() - began
        encoded(encoder(width, height, CLIP_DEFAULTS[1], ["-frames:v", "1", "-pix_fmt", "rgb24", "still.png"], folder), iter([pixels]), deadline)
        look = first_picture(pixels, width, height, folder)
        return Rendered((folder / "still.png").read_bytes(), look, 1, round(spent, 3), round(brightness(pixels), 1))


def loop_frames(seconds: float, fps: int, loop: bool) -> tuple[int, int]:
    """How many frames a clip has, and how many of its first ones are crossfaded from past its end to loop."""
    count = max(1, round(seconds * fps))
    fade = min(round(LOOP_FADE_SECONDS * fps), round(count * LOOP_FADE_SHARE)) if loop else 0
    return count, fade


def loop_mix(index: int, count: int, fade: int, fps: int) -> tuple[float, float]:
    """The frame of a looping clip mixed into frame `index`, as its time, and by how much, 0 where none is.

    Frame `index` of the first `fade` is the shader at its own time mixed
    with the shader one clip length later, fully that later frame at the
    clip's first frame and fully its own by the end of the fade. The clip's
    last frame is the shader at `count - 1`, and the frame after it, the
    clip's first again, is the shader at `count`: the loop runs on.
    """
    if index >= fade:
        return -1.0, 0.0
    return (count + index) / fps, 1.0 - index / fade


def render_clip(checked: Checked, start: float, seconds: float, fps: int, width: int, height: int, loop: bool) -> Rendered:
    """The shader from `start` for `seconds`, at `fps`, as an H.264 MP4, looping seamlessly where `loop` says.

    The first two frames are drawn before the rest: the first compiles the
    shader and warms the renderer, and the second is timed, so a clip whose
    draws would not fit in `RENDER_SECONDS` is refused at once (`Slow`). A
    looping clip's crossfaded frames each draw the shader twice.

    Raises:
        Broken: Bounds not met, a shader the renderer refuses, or one too slow for the clip asked.
        Unavailable: The machine cannot render or encode.
    """
    low, high = CLIP_SECONDS
    if not 0 <= start <= LATEST_STILL:
        raise Broken([f"at is a time from 0 to {LATEST_STILL:g} seconds into the shader."])
    if not low <= seconds <= high:
        raise Broken([f"seconds is {low:g} to {high:g}."])
    if not CLIP_RATES[0] <= fps <= CLIP_RATES[1]:
        raise Broken([f"fps is {CLIP_RATES[0]} to {CLIP_RATES[1]}."])
    width, height = sized(width, height)
    count, fade = loop_frames(seconds, fps, loop)
    deadline = time.monotonic() + RENDER_SECONDS
    with drawing(checked, width, height, fps, deadline) as (raster, folder):
        opening = raster.frame(*timed(0, start, count, fade, fps))
        began = time.monotonic()
        second = raster.frame(*timed(1, start, count, fade, fps)) if count > 1 else opening
        each = (time.monotonic() - began) / (2 if fade > 1 else 1)
        if each * (count + fade) > deadline - time.monotonic():
            raise Slow([
                f"At {width}x{height} a frame of this shader takes {each:.1f} s to draw here, so this clip would take "
                f"{each * (count + fade) / 60:.0f} min, past the {RENDER_SECONDS // 60} min a render may run. Render fewer "
                "seconds, fewer frames a second, a smaller size, or make the shader cheaper (fewer steps or samples)."
            ])

        def frames() -> Iterator[bytes]:
            yield opening
            if count > 1:
                yield second
            for index in range(2, count):
                yield raster.frame(*timed(index, start, count, fade, fps))

        output = ["-c:v", "libx264", "-preset", "veryfast", "-crf", CLIP_CRF, "-pix_fmt", "yuv420p", "-movflags", "+faststart", "clip.mp4"]
        encoded(encoder(width, height, fps, output, folder), frames(), deadline)
        data = (folder / "clip.mp4").read_bytes()
    try:
        look = picture_of(data, "video")
    except NoPicture as reason:
        raise Unavailable(f"no picture could be made of the clip: {reason}") from None
    return Rendered(data, look, count, round(each, 3), round(brightness(opening), 1))


def timed(index: int, start: float, count: int, fade: int, fps: int) -> tuple[float, int, float, float]:
    """What `Raster.frame` draws frame `index` of a clip from `start` with: its time, its index, and what is mixed into it."""
    also, weight = loop_mix(index, count, fade, fps)
    return start + index / fps, index, (start + also if weight else also), weight
