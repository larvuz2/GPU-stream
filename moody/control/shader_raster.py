# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Draw a fragment shader's frames on the CPU, as a child process of its own: OpenGL ES 3 on Mesa's llvmpipe.

`shaders.py` runs this file as a separate program, as another user where the
worker is root and with an empty environment, because the shader it compiles
is code a model or a person wrote, and Mesa's compiler and LLVM's JIT run it
in this process. It uses the Python standard library alone: EGL and GLES
through `ctypes`, a surfaceless display (no window, no X server, no GPU),
and an OpenGL ES 3 context, so the shader is compiled as the GLSL ES 3.00
the person's browser compiles, by llvmpipe, which draws with every core.

The program is the whole fragment shader (`shaders.Checked.program`), read
from the file named first on the command line; the frame's size and rate
follow. Each line on standard input asks for one frame, as `time index also
weight`, and is answered on standard output with the frame's pixels: RGBA,
top row first, as a picture is stored. A frame with a `weight` over zero is the shader at `also`
mixed over the shader at `time` by that weight, by the framebuffer's own
blending (a looping clip's crossfade). Uniforms are set as the player page
sets them (`shader_player.html`): the resolution, the time, the frame, its
rate, the date, and the mouse at rest. A shader that does not compile ends
the program with its log on standard error and `NOT_COMPILED` as the status.
"""

from __future__ import annotations

import ctypes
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
GL_TRIANGLES, GL_RGBA, GL_UNSIGNED_BYTE, GL_BLEND = 0x0004, 0x1908, 0x1401, 0x0BE2
GL_CONSTANT_ALPHA, GL_ONE_MINUS_CONSTANT_ALPHA = 0x8003, 0x8004
GL_PACK_ALIGNMENT = 0x0D05
# One triangle that covers the frame, from the vertex index alone, as the player page draws it
VERTEX = (
    "#version 300 es\nvoid main() {\n"
    "  vec2 p = vec2(float((gl_VertexID << 1) & 2), float(gl_VertexID & 2));\n"
    "  gl_Position = vec4(p * 2.0 - 1.0, 0.0, 1.0);\n}\n"
)


class Renderer:
    """An OpenGL ES 3 context on a surfaceless EGL display, drawing one program into a framebuffer of a fixed size."""

    def __init__(self, program: str, width: int, height: int) -> None:
        self.width, self.height = width, height
        self.egl = ctypes.CDLL("libEGL.so.1")
        self.gl = ctypes.CDLL("libGLESv2.so.2")
        self.context()
        self.program = self.link(program)
        self.framebuffer()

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

    def shader(self, kind: int, source: str) -> int:
        """A compiled shader of one stage.

        Raises:
            SyntaxError: It did not compile; its log is the message.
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
            raise SyntaxError(log.value.decode(errors="replace") or "it did not compile")
        return made

    def link(self, fragment: str) -> int:
        """The program of the frame-covering triangle and the fragment shader, linked and in use.

        Raises:
            SyntaxError: A stage did not compile, or the two did not link.
        """
        gl = self.gl
        program = gl.glCreateProgram()
        gl.glAttachShader(program, self.shader(GL_VERTEX_SHADER, VERTEX))
        gl.glAttachShader(program, self.shader(GL_FRAGMENT_SHADER, fragment))
        gl.glLinkProgram(program)
        status = ctypes.c_int()
        gl.glGetProgramiv(program, GL_LINK_STATUS, ctypes.byref(status))
        if not status.value:
            log = ctypes.create_string_buffer(8192)
            gl.glGetProgramInfoLog(program, len(log), None, log)
            raise SyntaxError(log.value.decode(errors="replace") or "it did not link")
        gl.glUseProgram(program)
        array = ctypes.c_uint()
        gl.glGenVertexArrays(1, ctypes.byref(array))
        gl.glBindVertexArray(array)
        gl.glGetUniformLocation.argtypes = [ctypes.c_uint, ctypes.c_char_p]
        self.at = {name: gl.glGetUniformLocation(program, name.encode()) for name in
                   ("iResolution", "iTime", "iTimeDelta", "iFrameRate", "iFrame", "iMouse", "iDate")}
        return program

    def framebuffer(self) -> None:
        """Draw into a color renderbuffer of the frame's size, read back with rows packed tight.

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
        gl.glViewport(0, 0, self.width, self.height)
        self.pixels = ctypes.create_string_buffer(self.width * self.height * 4)

    def draw(self, seconds: float, index: int, fps: float) -> None:
        """Draw the shader once at `seconds`, as frame `index` of a render at `fps`."""
        gl, at, f = self.gl, self.at, ctypes.c_float
        now = time.localtime()
        gl.glUniform3f(at["iResolution"], f(self.width), f(self.height), f(1.0))
        gl.glUniform1f(at["iTime"], f(seconds))
        gl.glUniform1f(at["iTimeDelta"], f(1.0 / fps))
        gl.glUniform1f(at["iFrameRate"], f(fps))
        gl.glUniform1i(at["iFrame"], index)
        gl.glUniform4f(at["iMouse"], f(0.0), f(0.0), f(0.0), f(0.0))
        gl.glUniform4f(at["iDate"], f(now.tm_year), f(now.tm_mon - 1), f(now.tm_mday),
                       f(now.tm_hour * 3600 + now.tm_min * 60 + now.tm_sec))
        gl.glDrawArrays(GL_TRIANGLES, 0, 3)

    def frame(self, seconds: float, index: int, fps: float, also: float, weight: float) -> bytes:
        """One frame's pixels, RGBA and top row first: the shader at `seconds`, mixed with it at `also` by `weight`."""
        gl = self.gl
        if weight > 0:
            self.draw(also, index, fps)
            gl.glEnable(GL_BLEND)
            gl.glBlendColor(ctypes.c_float(0.0), ctypes.c_float(0.0), ctypes.c_float(0.0), ctypes.c_float(1.0 - weight))
            gl.glBlendFunc(GL_CONSTANT_ALPHA, GL_ONE_MINUS_CONSTANT_ALPHA)
        self.draw(seconds, index, fps)
        gl.glDisable(GL_BLEND)
        gl.glReadPixels(0, 0, self.width, self.height, GL_RGBA, GL_UNSIGNED_BYTE, self.pixels)
        # OpenGL reads from the bottom row up
        raw, stride = self.pixels.raw, self.width * 4
        return b"".join(raw[row * stride : (row + 1) * stride] for row in range(self.height - 1, -1, -1))


def main(arguments: list[str]) -> int:
    """Compile the program named in `arguments` and answer each frame asked on standard input, until it closes."""
    path, width, height, fps = arguments[0], int(arguments[1]), int(arguments[2]), float(arguments[3])
    with open(path, encoding="utf-8") as file:
        program = file.read()
    try:
        renderer = Renderer(program, width, height)
    except SyntaxError as log:
        sys.stderr.write(str(log))
        return NOT_COMPILED
    except (OSError, RuntimeError) as reason:
        sys.stderr.write(str(reason))
        return NO_RENDERER
    out = sys.stdout.buffer
    for line in sys.stdin:
        seconds, index, also, weight = line.split()
        out.write(renderer.frame(float(seconds), int(index), fps, float(also), float(weight)))
        out.flush()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
