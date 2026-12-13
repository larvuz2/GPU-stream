# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Draw a shader's frames on the CPU, as a child process of its own: OpenGL ES 3 on Mesa's llvmpipe.

`shaders.py` runs this file as a separate program, as another user where the
worker is root and with an empty environment, because the shaders it compiles
are code a model or a person wrote, and Mesa's compiler and LLVM's JIT run
them in this process. It uses the Python standard library alone: EGL and GLES
through `ctypes`, a surfaceless display (no window, no X server, no GPU), and
an OpenGL ES 3 context, so each pass is compiled as the GLSL ES 3.00 the
person's browser compiles, by llvmpipe, which draws with every core.

What it draws is described by the JSON file named on the command line
(`shaders.raster_layout`): the frame's size, the passes' targets (each two
floating-point textures, the latest result and the one before it, cleared to
zero), the inputs (a picture uploaded once, a video or the sound's texture
replaced each frame), and the programs in the order they run, the image last,
each with what its four channels read and with which filter and wrap (a
sampler object per binding, so one texture is read nearest by one pass and
linear by another). Each line on standard input asks for one frame as JSON
(`shaders.Raster.frame`): its time, index, and delta, whether its pixels are
wanted, the sound's levels, each video's time, and the sizes of the input
updates that follow the line as raw bytes. It is answered with the frame's
pixels (RGBA, bottom row first, as OpenGL reads them; the encoder flips
them), or one byte where they are not wanted.

The passes run as the player page runs them (`shader_player.html`): on the
first frame each pass marked `once` runs its iterations (`iFrame` 0, 1, ...);
on every frame each other pass runs its steps, `steps` of them, or, with a
fixed `step` in seconds, as many as bring its count to the clock's (one at
time 0, at most `steps` a frame); then the image. A pass writes its older
texture and then calls it the latest, so a pass reading itself reads its last
step, and `previous` reads the step before another pass's latest. A shader
that does not compile ends the program with its log on standard error and
`NOT_COMPILED` as the status.
"""

from __future__ import annotations

import ctypes
import json
import math
import sys
import time

# The status a program that does not compile ends with, and one whose renderer could not start
NOT_COMPILED = 3
NO_RENDERER = 4
EGL_OPENGL_ES_API = 0x30A0
EGL_RENDERABLE_TYPE, EGL_OPENGL_ES3_BIT, EGL_SURFACE_TYPE, EGL_NONE = 0x3040, 0x0040, 0x3033, 0x3038
EGL_CONTEXT_MAJOR_VERSION = 0x3098
GL_FRAGMENT_SHADER, GL_VERTEX_SHADER = 0x8B30, 0x8B31
GL_COMPILE_STATUS, GL_LINK_STATUS = 0x8B81, 0x8B82
GL_FRAMEBUFFER, GL_RENDERBUFFER, GL_COLOR_ATTACHMENT0, GL_RGBA8 = 0x8D40, 0x8D41, 0x8CE0, 0x8058
GL_FRAMEBUFFER_COMPLETE = 0x8CD5
GL_TRIANGLES, GL_RGBA, GL_UNSIGNED_BYTE, GL_FLOAT = 0x0004, 0x1908, 0x1401, 0x1406
GL_PACK_ALIGNMENT, GL_UNPACK_ALIGNMENT = 0x0D05, 0x0CF5
GL_TEXTURE_2D, GL_TEXTURE0 = 0x0DE1, 0x84C0
GL_RGBA32F, GL_RGBA16F, GL_R8, GL_RED = 0x8814, 0x881A, 0x8229, 0x1903
GL_TEXTURE_MIN_FILTER, GL_TEXTURE_MAG_FILTER, GL_TEXTURE_WRAP_S, GL_TEXTURE_WRAP_T = 0x2801, 0x2800, 0x2802, 0x2803
GL_NEAREST, GL_LINEAR, GL_LINEAR_MIPMAP_LINEAR = 0x2600, 0x2601, 0x2703
GL_CLAMP_TO_EDGE, GL_REPEAT, GL_MIRRORED_REPEAT = 0x812F, 0x2901, 0x8370
GL_COLOR_BUFFER_BIT = 0x4000
FILTERS = {"nearest": (GL_NEAREST, GL_NEAREST), "linear": (GL_LINEAR, GL_LINEAR), "mipmap": (GL_LINEAR_MIPMAP_LINEAR, GL_LINEAR)}
WRAPS = {"clamp": GL_CLAMP_TO_EDGE, "repeat": GL_REPEAT, "mirror": GL_MIRRORED_REPEAT}
FORMATS = {"f32": GL_RGBA32F, "f16": GL_RGBA16F}
# The uniforms every program may declare, beside its channels
UNIFORMS = ("iResolution", "iTime", "iTimeDelta", "iFrameRate", "iFrame", "iMouse", "iDate", "iChannelTime",
            "iChannelResolution", "iBass", "iMid", "iTreble", "iLevel", "iBeat")
LEVELS = ("iBass", "iMid", "iTreble", "iLevel", "iBeat")
# One triangle that covers the frame, from the vertex index alone, as the player page draws it
VERTEX = (
    "#version 300 es\nvoid main() {\n"
    "  vec2 p = vec2(float((gl_VertexID << 1) & 2), float(gl_VertexID & 2));\n"
    "  gl_Position = vec4(p * 2.0 - 1.0, 0.0, 1.0);\n}\n"
)


class Target:
    """A pass's two floating-point textures of one size: the latest result and the one before, each with a framebuffer."""

    def __init__(self, gl: ctypes.CDLL, width: int, height: int, kind: str) -> None:
        self.width, self.height = width, height
        self.textures: list[int] = []
        self.framebuffers: list[int] = []
        for _ in range(2):
            texture, framebuffer = ctypes.c_uint(), ctypes.c_uint()
            gl.glGenTextures(1, ctypes.byref(texture))
            gl.glBindTexture(GL_TEXTURE_2D, texture)
            gl.glTexStorage2D(GL_TEXTURE_2D, 1, FORMATS[kind], width, height)
            gl.glGenFramebuffers(1, ctypes.byref(framebuffer))
            gl.glBindFramebuffer(GL_FRAMEBUFFER, framebuffer)
            gl.glFramebufferTexture2D(GL_FRAMEBUFFER, GL_COLOR_ATTACHMENT0, GL_TEXTURE_2D, texture, 0)
            if gl.glCheckFramebufferStatus(GL_FRAMEBUFFER) != GL_FRAMEBUFFER_COMPLETE:
                raise RuntimeError(f"no {kind} target of {width}x{height}")
            gl.glClearColor(ctypes.c_float(0), ctypes.c_float(0), ctypes.c_float(0), ctypes.c_float(0))
            gl.glClear(GL_COLOR_BUFFER_BIT)
            self.textures.append(texture.value)
            self.framebuffers.append(framebuffer.value)
        self.latest = 0

    def texture(self, previous: bool) -> int:
        """The latest result, or the one before it."""
        return self.textures[self.latest ^ 1 if previous else self.latest]

    def written(self) -> int:
        """The framebuffer a step writes: the older texture's."""
        return self.framebuffers[self.latest ^ 1]

    def swap(self) -> None:
        """Call the texture just written the latest."""
        self.latest ^= 1


class Renderer:
    """An OpenGL ES 3 context on a surfaceless EGL display, running a shader's passes and drawing its image at a fixed size."""

    def __init__(self, layout: dict, folder: str) -> None:
        self.width, self.height = int(layout["width"]), int(layout["height"])
        self.fps = float(layout["fps"])
        self.egl = ctypes.CDLL("libEGL.so.1")
        self.gl = ctypes.CDLL("libGLESv2.so.2")
        self.declare()
        self.context()
        self.programs = [self.link(program) for program in layout["programs"]]
        self.targets = [Target(self.gl, int(t["width"]), int(t["height"]), t["format"]) for t in layout["targets"]]
        self.inputs = [self.input(item, folder) for item in layout["inputs"]]
        self.samplers: dict[tuple[str, str], int] = {}
        self.framebuffer()
        self.done = [0] * len(self.programs)
        self.started = False
        self.levels = dict.fromkeys(LEVELS, 0.0)
        self.times: dict[int, float] = {}

    def declare(self) -> None:
        """Give `ctypes` the argument types of the calls that take floats or pointers."""
        gl, f, p = self.gl, ctypes.c_float, ctypes.c_void_p
        gl.glUniform1f.argtypes = [ctypes.c_int, f]
        gl.glUniform3f.argtypes = [ctypes.c_int, f, f, f]
        gl.glUniform4f.argtypes = [ctypes.c_int, f, f, f, f]
        gl.glUniform1fv.argtypes = [ctypes.c_int, ctypes.c_int, p]
        gl.glUniform3fv.argtypes = [ctypes.c_int, ctypes.c_int, p]
        gl.glClearColor.argtypes = [f, f, f, f]
        gl.glGetUniformLocation.argtypes = [ctypes.c_uint, ctypes.c_char_p]
        gl.glTexImage2D.argtypes = [ctypes.c_uint, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int,
                                    ctypes.c_uint, ctypes.c_uint, p]
        gl.glTexSubImage2D.argtypes = [ctypes.c_uint, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int,
                                       ctypes.c_uint, ctypes.c_uint, p]
        gl.glReadPixels.argtypes = [ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_uint, ctypes.c_uint, p]

    def context(self) -> None:
        """Make an OpenGL ES 3 context current with no surface.

        Raises:
            RuntimeError: EGL has no display, no ES 3 configuration, or no context to give.
        """
        egl = self.egl
        egl.eglGetDisplay.restype = ctypes.c_void_p
        egl.eglGetDisplay.argtypes = [ctypes.c_void_p]
        egl.eglInitialize.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p]
        egl.eglChooseConfig.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_int, ctypes.c_void_p]
        egl.eglCreateContext.restype = ctypes.c_void_p
        egl.eglCreateContext.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p]
        egl.eglMakeCurrent.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p]
        display = egl.eglGetDisplay(None)
        if not display or not egl.eglInitialize(display, None, None):
            raise RuntimeError("EGL has no display")
        egl.eglBindAPI(EGL_OPENGL_ES_API)
        config, found = ctypes.c_void_p(), ctypes.c_int()
        wanted = (ctypes.c_int * 5)(EGL_RENDERABLE_TYPE, EGL_OPENGL_ES3_BIT, EGL_SURFACE_TYPE, 0, EGL_NONE)
        if not egl.eglChooseConfig(display, wanted, ctypes.byref(config), 1, ctypes.byref(found)) or not found.value:
            raise RuntimeError("EGL has no OpenGL ES 3 configuration")
        context = egl.eglCreateContext(display, config, None, (ctypes.c_int * 3)(EGL_CONTEXT_MAJOR_VERSION, 3, EGL_NONE))
        if not context or not egl.eglMakeCurrent(display, None, None, context):
            raise RuntimeError("EGL gave no OpenGL ES 3 context")
        array = ctypes.c_uint()
        self.gl.glGenVertexArrays(1, ctypes.byref(array))
        self.gl.glBindVertexArray(array)

    def shader(self, kind: int, source: str, label: str) -> int:
        """A compiled shader of one stage.

        Raises:
            SyntaxError: It did not compile; its log, after the pass's name, is the message.
        """
        gl = self.gl
        made = gl.glCreateShader(kind)
        text = ctypes.c_char_p(source.encode())
        gl.glShaderSource(made, 1, ctypes.byref(text), None)
        gl.glCompileShader(made)
        status = ctypes.c_int()
        gl.glGetShaderiv(made, GL_COMPILE_STATUS, ctypes.byref(status))
        if not status.value:
            log = ctypes.create_string_buffer(8192)
            gl.glGetShaderInfoLog(made, len(log), None, log)
            raise SyntaxError(f"{label}: {log.value.decode(errors='replace') or 'it did not compile'}")
        return made

    def link(self, program: dict) -> dict:
        """A pass's program, linked, with its uniforms' places and its channels' samplers set to units 0 to 3.

        Raises:
            SyntaxError: A stage did not compile, or the two did not link.
        """
        gl = self.gl
        with open(program["file"], encoding="utf-8") as file:
            fragment = file.read()
        made = gl.glCreateProgram()
        gl.glAttachShader(made, self.shader(GL_VERTEX_SHADER, VERTEX, program["label"]))
        gl.glAttachShader(made, self.shader(GL_FRAGMENT_SHADER, fragment, program["label"]))
        gl.glLinkProgram(made)
        status = ctypes.c_int()
        gl.glGetProgramiv(made, GL_LINK_STATUS, ctypes.byref(status))
        if not status.value:
            log = ctypes.create_string_buffer(8192)
            gl.glGetProgramInfoLog(made, len(log), None, log)
            raise SyntaxError(f"{program['label']}: {log.value.decode(errors='replace') or 'it did not link'}")
        gl.glUseProgram(made)
        for unit in range(4):
            place = gl.glGetUniformLocation(made, f"iChannel{unit}".encode())
            if place >= 0:
                gl.glUniform1i(place, unit)
        at = {name: gl.glGetUniformLocation(made, name.encode()) for name in UNIFORMS}
        return {**program, "id": made, "at": at}

    def input(self, item: dict, folder: str) -> dict:
        """An input's texture: a picture uploaded now, or a video or sound texture left for each frame to fill."""
        gl = self.gl
        texture = ctypes.c_uint()
        gl.glGenTextures(1, ctypes.byref(texture))
        gl.glBindTexture(GL_TEXTURE_2D, texture)
        gl.glPixelStorei(GL_UNPACK_ALIGNMENT, 1)
        width, height = int(item["width"]), int(item["height"])
        sound = item["kind"] == "sound"
        internal, kind = (GL_R8, GL_RED) if sound else (GL_RGBA8, GL_RGBA)
        pixels = None
        if item["kind"] == "picture":
            with open(f"{folder}/{item['file']}", "rb") as file:
                pixels = ctypes.create_string_buffer(file.read())
        gl.glTexImage2D(GL_TEXTURE_2D, 0, internal, width, height, 0, kind, GL_UNSIGNED_BYTE, pixels)
        made = {**item, "texture": texture.value, "internal": internal, "format": kind}
        if pixels is not None and item.get("mipmap"):
            gl.glGenerateMipmap(GL_TEXTURE_2D)
        return made

    def framebuffer(self) -> None:
        """Draw the image into a color renderbuffer of the frame's size, read back with rows packed tight.

        Raises:
            RuntimeError: The framebuffer is not complete, which a size the driver refuses makes.
        """
        gl = self.gl
        buffer, target = ctypes.c_uint(), ctypes.c_uint()
        gl.glGenRenderbuffers(1, ctypes.byref(buffer))
        gl.glBindRenderbuffer(GL_RENDERBUFFER, buffer)
        gl.glRenderbufferStorage(GL_RENDERBUFFER, GL_RGBA8, self.width, self.height)
        gl.glGenFramebuffers(1, ctypes.byref(target))
        gl.glBindFramebuffer(GL_FRAMEBUFFER, target)
        gl.glFramebufferRenderbuffer(GL_FRAMEBUFFER, GL_COLOR_ATTACHMENT0, GL_RENDERBUFFER, buffer)
        if gl.glCheckFramebufferStatus(GL_FRAMEBUFFER) != GL_FRAMEBUFFER_COMPLETE:
            raise RuntimeError(f"no framebuffer of {self.width}x{self.height}")
        gl.glPixelStorei(GL_PACK_ALIGNMENT, 1)
        self.image = target.value
        self.pixels = ctypes.create_string_buffer(self.width * self.height * 4)

    def sampler(self, filter_name: str, wrap: str) -> int:
        """The sampler object of a filter and a wrap, made once."""
        key = (filter_name, wrap)
        if key not in self.samplers:
            gl, made = self.gl, ctypes.c_uint()
            gl.glGenSamplers(1, ctypes.byref(made))
            low, high = FILTERS[filter_name]
            gl.glSamplerParameteri(made, GL_TEXTURE_MIN_FILTER, low)
            gl.glSamplerParameteri(made, GL_TEXTURE_MAG_FILTER, high)
            gl.glSamplerParameteri(made, GL_TEXTURE_WRAP_S, WRAPS[wrap])
            gl.glSamplerParameteri(made, GL_TEXTURE_WRAP_T, WRAPS[wrap])
            self.samplers[key] = made.value
        return self.samplers[key]

    def feed(self, index: int, data: bytes) -> None:
        """Replace an input's texture with a new frame of it: a video's frame, or the sound's texture."""
        gl, item = self.gl, self.inputs[index]
        gl.glBindTexture(GL_TEXTURE_2D, item["texture"])
        gl.glPixelStorei(GL_UNPACK_ALIGNMENT, 1)
        held = ctypes.create_string_buffer(data, len(data))
        gl.glTexSubImage2D(GL_TEXTURE_2D, 0, 0, 0, int(item["width"]), int(item["height"]), item["format"], GL_UNSIGNED_BYTE, held)
        if item.get("mipmap"):
            gl.glGenerateMipmap(GL_TEXTURE_2D)

    def draw(self, number: int, seconds: float, delta: float, frame: int) -> None:
        """Run one program once: a pass's step into its target, or the image into the frame."""
        gl, program = self.gl, self.programs[number]
        at, f = program["at"], ctypes.c_float
        target = self.targets[program["target"]] if program["target"] >= 0 else None
        width, height = (target.width, target.height) if target else (self.width, self.height)
        gl.glBindFramebuffer(GL_FRAMEBUFFER, target.written() if target else self.image)
        gl.glViewport(0, 0, width, height)
        gl.glUseProgram(program["id"])
        sizes, times = (ctypes.c_float * 12)(), (ctypes.c_float * 4)()
        for unit, channel in enumerate(program["channels"]):
            gl.glActiveTexture(GL_TEXTURE0 + unit)
            if channel is None:
                gl.glBindTexture(GL_TEXTURE_2D, 0)
                gl.glBindSampler(unit, 0)
                continue
            if "target" in channel:
                read = self.targets[channel["target"]]
                gl.glBindTexture(GL_TEXTURE_2D, read.texture(bool(channel.get("previous"))))
                sizes[3 * unit : 3 * unit + 3] = [read.width, read.height, 1.0]
                times[unit] = seconds
            else:
                item = self.inputs[channel["input"]]
                gl.glBindTexture(GL_TEXTURE_2D, item["texture"])
                sizes[3 * unit : 3 * unit + 3] = [int(item["width"]), int(item["height"]), 1.0]
                times[unit] = self.times.get(channel["input"], seconds)
            gl.glBindSampler(unit, self.sampler(channel["filter"], channel["wrap"]))
        gl.glActiveTexture(GL_TEXTURE0)
        now = time.localtime()
        gl.glUniform3f(at["iResolution"], f(width), f(height), f(1.0))
        gl.glUniform1f(at["iTime"], f(seconds))
        gl.glUniform1f(at["iTimeDelta"], f(delta))
        gl.glUniform1f(at["iFrameRate"], f(self.fps))
        gl.glUniform1i(at["iFrame"], frame)
        gl.glUniform4f(at["iMouse"], f(0.0), f(0.0), f(0.0), f(0.0))
        gl.glUniform4f(at["iDate"], f(now.tm_year), f(now.tm_mon - 1), f(now.tm_mday),
                       f(now.tm_hour * 3600 + now.tm_min * 60 + now.tm_sec))
        gl.glUniform3fv(at["iChannelResolution"], 4, sizes)
        gl.glUniform1fv(at["iChannelTime"], 4, times)
        for name in LEVELS:
            gl.glUniform1f(at[name], f(self.levels[name]))
        gl.glDrawArrays(GL_TRIANGLES, 0, 3)
        if target:
            target.swap()

    def frame(self, ask: dict, feeds: list[bytes]) -> bytes | None:
        """Run the passes due at a frame and draw its image: its pixels, bottom row first, where `keep` asks for them."""
        seconds, index, delta = float(ask["t"]), int(ask["i"]), float(ask["dt"])
        for (which, _), data in zip(ask.get("feeds", []), feeds):
            self.feed(int(which), data)
        self.levels.update({name: float(value) for name, value in ask.get("values", {}).items() if name in self.levels})
        self.times = {int(which): float(value) for which, value in ask.get("times", {}).items()}
        last = len(self.programs) - 1
        if not self.started:
            self.started = True
            for number, program in enumerate(self.programs[:last]):
                if program["once"]:
                    for step in range(int(program["steps"])):
                        self.draw(number, seconds, delta, step)
        for number, program in enumerate(self.programs[:last]):
            if program["once"]:
                continue
            step = float(program["step"])
            due = int(program["steps"])
            if step > 0:
                due = min(due, max(0, int(math.floor(seconds / step + 1e-6)) + 1 - self.done[number]))
            for _ in range(due):
                count = self.done[number]
                self.draw(number, count * step if step > 0 else seconds, step if step > 0 else delta, count)
                self.done[number] += 1
        self.draw(last, seconds, delta, index)
        if not ask.get("keep", True):
            self.gl.glFinish()
            return None
        self.gl.glBindFramebuffer(GL_FRAMEBUFFER, self.image)
        self.gl.glReadPixels(0, 0, self.width, self.height, GL_RGBA, GL_UNSIGNED_BYTE, self.pixels)
        return self.pixels.raw


def main(arguments: list[str]) -> int:
    """Build the renderer the layout named in `arguments` describes and answer each frame asked on standard input."""
    with open(arguments[0], encoding="utf-8") as file:
        layout = json.load(file)
    try:
        renderer = Renderer(layout, ".")
    except SyntaxError as log:
        sys.stderr.write(str(log))
        return NOT_COMPILED
    except (OSError, RuntimeError, KeyError, ValueError) as reason:
        sys.stderr.write(str(reason))
        return NO_RENDERER
    source, out = sys.stdin.buffer, sys.stdout.buffer
    for line in source:
        ask = json.loads(line)
        feeds = [source.read(int(size)) for _, size in ask.get("feeds", [])]
        pixels = renderer.frame(ask, feeds)
        out.write(pixels if pixels is not None else b"\x01")
        out.flush()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
