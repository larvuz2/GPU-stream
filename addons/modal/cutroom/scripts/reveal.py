# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
#
# This file incorporates work covered by the following copyright and
# permission notice:
#
#   MIT License
#
#   Copyright (c) 2026 Bodila51
#
#   Permission is hereby granted, free of charge, to any person obtaining a copy
#   of this software and associated documentation files (the "Software"), to deal
#   in the Software without restriction, including without limitation the rights
#   to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
#   copies of the Software, and to permit persons to whom the Software is
#   furnished to do so, subject to the following conditions:
#
#   The above copyright notice and this permission notice shall be included in all
#   copies or substantial portions of the Software.
#
#   THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
#   IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
#   FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
#   AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
#   LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
#   OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
#   SOFTWARE.
"""Open a finished video with a reveal: word-mark signs, or words drawn as type, pop in on the voice, then punch out.

    cutroom reveal in.mp4 out.mp4 --sign first.png@1.9 [--sign second.png@2.75] --end 3.7
        [--chime auto|FILE|none] [--chime-gain 0.6]
    cutroom reveal in.mp4 out.mp4 --text FIRST@1.9 [--text SECOND@2.75] --end 3.7
        [--color "#F4C542"] [--outline "#3B2314"] [--chime auto|FILE|none]

A show's signature opening. Each sign is a picture with transparency (a
word mark, a logo; `key.py` cuts one out of a flat background) and the
second it appears at, which is the second the voice says its word
(`words.py` reads that off the narration). `--text` draws the word as type
instead: Inter Black in `--color`, with a thick `--outline` and a soft
shadow, rendered once by Pillow into a picture that is then popped exactly
as a sign is. Signs and words are not mixed in one call. Until `--end` the
video behind is dimmed and blurred; then the signs punch out and the video
is as it was.

One sign sits in the middle. Two are stacked, the first above and the
second, wider, below, each tilted a little the other way as it lands. The
places and widths are fractions (`LAYOUTS`) of the width the reveal is
composed for, measured from the video's middle: the video's own width at
16:9, and on a vertical 1080x1920 one the width at which the wider sign
spans 85% of the frame (`composed`); the size is read from the video. A word
is drawn as tall as `TYPE_SIZE` of that width, and narrowed to its place's
width where it is longer.

A sign pops in over 0.28 s, from 55% of its size through an overshoot of
108% to 100%, and in the last 0.25 s before `--end` every sign grows by 35%
as it fades. The frames are drawn with Pillow, thirty a second, and laid
over the video by FFmpeg, which leaves the video untouched after `--end`.

A chime starts with the last sign. `auto` is the three-second reveal chime
`chime.py` makes, the same sound every time; a file is used as it is; `none`
leaves the sound alone, and the sound is then copied without encoding again.
"""

from __future__ import annotations

import argparse
import math
import subprocess
import sys
import tempfile
from pathlib import Path

from common import INTER_BLACK, hold_peak, video_stream
from PIL import Image, ImageDraw, ImageFilter, ImageFont

FPS = 30
POP_SECONDS = 0.28
OUT_SECONDS = 0.25
# Where each sign sits, by how many there are: (center's offset from the middle, width, the tilt it lands from,
# in degrees), the first two as fractions of the width the reveal is composed for (`composed`)
LAYOUTS = {
    1: ((0.0, 1060 / 1920, -2.5),),
    2: ((-240 / 1920, 880 / 1920, -2.5), (240 / 1920, 1060 / 1920, 2.0)),
}
# The share of a frame's width the wider sign spans where the frame is narrower than 16:9
SPAN = 0.85
# A word's font size as a fraction of the composed width; its outline, shadow offset, and shadow blur as fractions of that
TYPE_SIZE = 0.115
STROKE, SHADOW_OFFSET, SHADOW_BLUR = 0.09, 0.05, 0.06
# The headline's colors in `explainer.py`, gold on dark brown
COLOR, OUTLINE = "#F4C542", "#3B2314"

Sign = tuple[Image.Image, float, int, int, float]


def pop(t: float) -> float:
    """A sign's scale `t` seconds after it appears: 0.55, an overshoot to 1.08, then 1.0, eased back out."""
    if t <= 0:
        return 0
    if t >= POP_SECONDS:
        return 1.0
    x = t / POP_SECONDS
    c = 2.2
    return 0.55 + 0.45 * (1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2)


def parse_sign(value: str) -> tuple[str, float]:
    """A `--sign` or `--text` argument, `FILE@SECOND` or `WORD@SECOND`, as the file or word and the second."""
    path, separator, at = value.rpartition("@")
    try:
        return path, float(at) if separator and path.strip() else float("nan")
    except ValueError:
        return value, float("nan")


def composed(size: tuple[int, int]) -> float:
    """The width the reveal is composed for on a frame of `size`, which `LAYOUTS` and `TYPE_SIZE` are fractions of.

    The reveal is drawn for a 16:9 frame, where that width is the frame's
    own. A wider frame is composed by its height, so the stacked signs still
    fit it. A narrower one, a phone's, has room above and below and none at
    the sides, so the reveal grows until its wider sign spans `SPAN` of the
    frame's width: the same share of the width a 16:9 frame gives it would
    leave it small on a phone.
    """
    w, h = size
    widest = max(width for layout in LAYOUTS.values() for _, width, _ in layout)
    return min(w * SPAN / widest, h * 16 / 9)


def placements(count: int, size: tuple[int, int]) -> list[tuple[int, int, float]]:
    """Each of `count` signs' center height, width, and landing tilt on a frame of `size`, from `LAYOUTS`."""
    unit = composed(size)
    return [
        (round(size[1] / 2 + dy * unit), round(width * unit), tilt)
        for dy, width, tilt in LAYOUTS[count]
    ]


def type_art(
    word: str, size: int, color: str = COLOR, outline: str = OUTLINE
) -> Image.Image:
    """A word drawn as type, with its outline and shadow, on a transparent picture cropped to what was drawn.

    `size` is the font size in pixels; the caller draws at twice the size it
    shows, so the pop's overshoot and the growth on the way out stay sharp.
    """
    font = ImageFont.truetype(INTER_BLACK, size)
    stroke = round(size * STROKE)
    offset = round(size * SHADOW_OFFSET)
    blur = size * SHADOW_BLUR
    left, top, right, bottom = font.getbbox(word, stroke_width=stroke)
    pad = stroke + offset + round(blur * 3)
    box = (right - left + 2 * pad, bottom - top + 2 * pad)
    at = (pad - left, pad - top)
    shadow = Image.new("RGBA", box, (0, 0, 0, 0))
    ImageDraw.Draw(shadow).text(
        (at[0] + offset, at[1] + offset),
        word,
        font=font,
        fill=(0, 0, 0, 170),
        stroke_width=stroke,
        stroke_fill=(0, 0, 0, 170),
    )
    art = shadow.filter(ImageFilter.GaussianBlur(blur))
    ImageDraw.Draw(art).text(
        at, word, font=font, fill=color, stroke_width=stroke, stroke_fill=outline
    )
    return art.crop(art.getbbox())


def frame(
    t: float, end: float, signs: list[Sign], size: tuple[int, int]
) -> Image.Image:
    """The overlay at second `t` on a frame of `size`: every sign that has appeared, at its scale, tilt, and opacity."""
    w_frame = size[0]
    image = Image.new("RGBA", size, (0, 0, 0, 0))
    leaving = (
        0.0
        if t < end - OUT_SECONDS
        else min(1.0, (t - (end - OUT_SECONDS)) / OUT_SECONDS)
    )
    for art, t0, cy, width, lands_from in signs:
        scale = pop(t - t0)
        if scale <= 0:
            continue
        scale *= 1 + 0.35 * leaving
        alpha = 1 - leaving
        w = max(2, int(width * scale))
        h = max(2, int(art.height * w / art.width))
        sign = art.resize((w, h), Image.LANCZOS)
        if alpha < 1:
            sign.putalpha(sign.getchannel("A").point(lambda v, a=alpha: int(v * a)))
        tilt = lands_from * (1 - min(1, (t - t0) / POP_SECONDS))
        if abs(tilt) > 0.05:
            sign = sign.rotate(tilt, resample=Image.BICUBIC, expand=True)
        image.alpha_composite(
            sign, (w_frame // 2 - sign.width // 2, cy - sign.height // 2)
        )
    return image


def main() -> None:
    """Draw the overlay's frames and lay them, and the chime, over the video."""
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("src")
    ap.add_argument("dst")
    kind = ap.add_mutually_exclusive_group(required=True)
    kind.add_argument(
        "--sign",
        action="append",
        metavar="FILE@SECOND",
        help="a picture with transparency; one or two",
    )
    kind.add_argument(
        "--text",
        action="append",
        metavar="WORD@SECOND",
        help="a word drawn as type; one or two",
    )
    ap.add_argument("--color", default=COLOR, help="the words' color, hex")
    ap.add_argument("--outline", default=OUTLINE, help="the words' outline, hex")
    ap.add_argument(
        "--end", type=float, required=True, help="the second the signs are gone by"
    )
    ap.add_argument("--chime", default="auto", help="auto, a sound file, or none")
    ap.add_argument("--chime-gain", type=float, default=0.6)
    a = ap.parse_args()
    values = a.sign or a.text
    option = "--sign" if a.sign else "--text"
    if len(values) not in LAYOUTS:
        sys.exit("reveal takes one or two signs")
    stream = video_stream(a.src) or sys.exit(f"{a.src} has no picture")
    size = (int(stream["width"]), int(stream["height"]))
    signs: list[Sign] = []
    for value, (cy, width, lands_from) in zip(values, placements(len(values), size)):
        name, at = parse_sign(value)
        if math.isnan(at):
            sys.exit(f"{option} {value!r} is not {'FILE' if a.sign else 'WORD'}@SECOND")
        if a.sign:
            art = Image.open(name).convert("RGBA")
        else:
            try:
                art = type_art(
                    name, round(2 * TYPE_SIZE * composed(size)), a.color, a.outline
                )
            except ValueError as error:
                sys.exit(f"--color or --outline is not a color: {error}")
            width = min(width, art.width // 2)
        signs.append((art, at, cy, width, lands_from))
    with tempfile.TemporaryDirectory() as folder:
        for index in range(int(math.ceil(a.end * FPS))):
            frame(index / FPS, a.end, signs, size).save(f"{folder}/f{index:04d}.png")
        until = a.end - 0.15
        dim = f"eq=brightness=-0.22:saturation=0.75:enable='lt(t,{until})'"
        graph = (
            f"[0:v]{dim},boxblur=6:1:enable='lt(t,{until})'[bg];"
            f"[1:v]format=rgba,setpts=PTS-STARTPTS[ov];[bg][ov]overlay=0:0:eof_action=pass:format=auto[v]"
        )
        inputs = ["-i", a.src, "-framerate", str(FPS), "-i", f"{folder}/f%04d.png"]
        sound = ["-map", "0:a", "-c:a", "copy"]
        if a.chime != "none":
            chime = a.chime
            if chime == "auto":
                from chime import write

                chime = write(f"{folder}/chime.wav")
            inputs += ["-i", chime]
            delay = int(signs[-1][1] * 1000)
            graph += (
                f";[2:a]volume={a.chime_gain},adelay={delay}|{delay}[c];"
                f"[0:a][c]amix=inputs=2:normalize=0:duration=first,alimiter=limit=0.95[a]"
            )
            sound = ["-map", "[a]", "-c:a", "aac", "-b:a", "192k"]
        cmd = [
            "ffmpeg",
            "-y",
            "-v",
            "error",
            *inputs,
            "-filter_complex",
            graph,
            "-map",
            "[v]",
        ]
        cmd += [
            "-c:v",
            "libx264",
            "-preset",
            "medium",
            "-crf",
            "19",
            "-pix_fmt",
            "yuv420p",
        ]
        subprocess.run([*cmd, *sound, "-movflags", "+faststart", a.dst], check=True)
        if a.chime != "none":
            hold_peak(Path(a.dst), "192k")
    print(a.dst)


if __name__ == "__main__":
    main()
