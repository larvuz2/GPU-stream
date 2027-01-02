# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""A texture that holds every lane, and the GLSL that reads it at a second.

Each lane is a run of texels, 4,096 to a row. A PNG has a value as 16 bits in
red (the high byte) and green (the low one) over the lane's own range, which
every browser decodes the same, as 8-bit channels; an EXR (by OUT's ending)
has the value itself as a 32-bit float. The shader fetches texels by number,
so no filter and no mipmap blurs two values into a third, and it goes
straight between frames by itself.
"""

from __future__ import annotations

import struct
from pathlib import Path

import numpy as np

from moody_sound.bake import Baked, Written, said, words
from moody_sound.cli import Wrong

ABOUT = "a data texture (.png or .exr) and the GLSL function that samples it"
ENDING = ".png"
WIDTH = 4096
"""Texels in a row at most, which every WebGL2 has."""


def grid(row: np.ndarray, width: int, rows: int) -> np.ndarray:
    """A lane as rows of texels, its last value held to the end."""
    return np.pad(row, (0, width * rows - len(row)), mode="edge").reshape(rows, width)


def png(path: Path, codes: np.ndarray) -> None:
    """Writes 16-bit codes as red and green bytes."""
    import cv2

    picture = np.zeros((*codes.shape, 3), np.uint8)
    picture[..., 2], picture[..., 1] = codes >> 8, codes & 255
    path.write_bytes(cv2.imencode(".png", picture)[1].tobytes())


def exr(path: Path, values: np.ndarray) -> None:
    """Writes values as an uncompressed OpenEXR file of 32-bit floats, the same in blue, green, and red."""
    height, width = values.shape

    def field(name: str, kind: str, data: bytes) -> bytes:
        return name.encode() + b"\0" + kind.encode() + b"\0" + struct.pack("<i", len(data)) + data

    channels = b"".join(name + b"\0" + struct.pack("<iiii", 2, 0, 1, 1) for name in (b"B", b"G", b"R")) + b"\0"
    window = struct.pack("<iiii", 0, 0, width - 1, height - 1)
    head = struct.pack("<ii", 20000630, 2) + field("channels", "chlist", channels) + field("compression", "compression", b"\0")
    head += field("dataWindow", "box2i", window) + field("displayWindow", "box2i", window) + field("lineOrder", "lineOrder", b"\0")
    head += field("pixelAspectRatio", "float", struct.pack("<f", 1)) + field("screenWindowCenter", "v2f", struct.pack("<ff", 0, 0))
    head += field("screenWindowWidth", "float", struct.pack("<f", 1)) + b"\0"
    size = width * 12
    first = len(head) + 8 * height
    offsets = b"".join(struct.pack("<Q", first + y * (size + 8)) for y in range(height))
    lines = (struct.pack("<ii", y, size) + values[y].astype("<f4").tobytes() * 3 for y in range(height))
    path.write_bytes(head + offsets + b"".join(lines))


def write(baked: Baked, out: Path) -> Written:
    """Writes the texture, and the function beside it as `.glsl`."""
    if out.suffix.lower() not in (".png", ".exr"):
        raise Wrong("the texture is a .png or an .exr")
    names = words(list(baked.values))
    width = min(WIDTH, baked.frames)
    rows = -(-baked.frames // width)
    table = np.concatenate([grid(row, width, rows) for row in baked.values.values()])
    low = np.array([row.min() for row in baked.values.values()])
    span = np.array([max(float(np.ptp(row)), 1e-9) for row in baked.values.values()])
    floats = out.suffix.lower() == ".exr"
    if floats:
        exr(out, table)
        texel = "texelFetch(track, at, 0).r"
    else:
        spread = (table - np.repeat(low, rows)[:, None]) / np.repeat(span, rows)[:, None]
        png(out, np.floor(np.clip(spread, 0, 1) * 65535 + 0.5).astype(np.uint16))
        texel = "dot(floor(texelFetch(track, at, 0).rg * 255.0 + 0.5), vec2(256.0, 1.0)) / 65535.0 * SOUND_SPAN[lane] + SOUND_LOW[lane]"

    def listed(values: np.ndarray) -> str:
        return ", ".join(f"{value:.9e}" for value in values)

    count = len(names)
    ranges = "" if floats else f"const float SOUND_LOW[{count}] = float[{count}]({listed(low)});\nconst float SOUND_SPAN[{count}] = float[{count}]({listed(span)});\n"
    lanes = "".join(f"const int SOUND_{made} = {index};  // {said(name)}\n" for index, (name, made) in enumerate(names.items()))
    first = next(iter(names.values()))
    code = f"""// {said(out.name)} read in GLSL ES 3.00 (WebGL2), with `precision highp float` and `uniform sampler2D` in the shader.
// Load it with no flip, no color space, no premultiplied alpha, no mipmaps, and the nearest filter.
// `sound(track, SOUND_{first}, seconds)` is that lane at a second.
#define SOUND_FLIPPED 0  // 1 where the loader turns pictures upside down
const int SOUND_FRAMES = {baked.frames};
const int SOUND_WIDTH = {width};
const int SOUND_ROWS = {rows};
const float SOUND_FPS = {baked.fps:.6f};
{lanes}{ranges}
float soundFrame(sampler2D track, int lane, int frame) {{
  ivec2 at = ivec2(frame % SOUND_WIDTH, lane * SOUND_ROWS + frame / SOUND_WIDTH);
#if SOUND_FLIPPED
  at.y = {len(table) - 1} - at.y;
#endif
  return {texel};
}}

float sound(sampler2D track, int lane, float seconds) {{
  float at = clamp(seconds * SOUND_FPS, 0.0, float(SOUND_FRAMES - 1));
  int frame = int(at);
  return mix(soundFrame(track, lane, frame), soundFrame(track, lane, min(frame + 1, SOUND_FRAMES - 1)), fract(at));
}}
"""
    beside = out.with_suffix(".glsl")
    beside.write_text(code, encoding="utf-8")
    return [(out, f"{width}x{len(table)} texels"), (beside, f"sound(track, SOUND_{first}, seconds) in a fragment or vertex shader")]
