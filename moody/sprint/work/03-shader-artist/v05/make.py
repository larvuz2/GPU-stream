# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Render V05: the shader, its formula and words, and a draft sound, into one video.

    /opt/moody-tools/bin/python moody/sprint/work/03-shader-artist/v05/make.py [--clip c.mp4] [--scale 1]

The sound plays the equation: one soft note for each tower along a street, its pitch the tower's remainder.
"""

from __future__ import annotations

import argparse
import subprocess
import tempfile
import wave
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
MEDIA = HERE.parent / "media"
SHADE = ROOT / "moody/marketing/ads/split-chat/shade.ts"
FPS, SECONDS, TURN, RATE = 30, 23.0, 14.2, 48000
CENTER_X = 515
WHITE, LIME = (255, 255, 255), (198, 255, 61)
CAPTIONS = (
    (-1.0, 3.1, "one equation builds|this whole city"),
    (8.8, 12.2, "from above, the|arithmetic shows"),
    (12.4, 16.6, "now change|one number"),
    (17.0, 19.8, "a different city"),
)
# Each step of the two sums: when it shows, when it goes, its line, and what it says.
SUMS = (
    (3.6, 6.3, 0, "x = 5,  y = 4"),
    (4.4, 6.3, 1, "25 + 16 = 41"),
    (5.0, 6.3, 2, "41 − 23 = 18 floors"),
    (6.35, 8.5, 0, "x = 3,  y = 7"),
    (6.6, 8.5, 1, "9 + 49 = 58"),
    (6.9, 8.5, 2, "58 − 23 − 23 = 12 floors"),
)


def font(name: str, size: int) -> ImageFont.FreeTypeFont:
    """The installed font that fontconfig gives for `name`."""
    path = subprocess.run(["fc-match", "-f", "%{file}", name], capture_output=True, text=True, check=True).stdout
    return ImageFont.truetype(path, size)


FORMULA, CAPTION, ADDRESS = font("IBM Plex Mono:bold", 57), font("Archivo Black", 64), font("Archivo Black", 76)
NOTE = font("IBM Plex Mono", 36)
SUM, ROLL = font("IBM Plex Mono:bold", 54), font("IBM Plex Mono:bold", 230)


def ramp(t: float, on: float, off: float, fade: float = 0.25) -> float:
    """Opacity of something shown from `on` to `off` seconds."""
    return max(0.0, min(1.0, (t - on) / fade, (off - t) / fade))


def plate(box: tuple[int, int, int, int], strength: int) -> Image.Image:
    """A soft dark ground over `box`."""
    shade = Image.new("L", (1080, 1920), 0)
    ImageDraw.Draw(shade).rounded_rectangle(box, radius=70, fill=strength)
    ground = Image.new("RGBA", (1080, 1920), (3, 2, 10, 0))
    ground.putalpha(shade.filter(ImageFilter.GaussianBlur(28)))
    return ground


HEAD = plate((60, 292, 970, 418), 200)
FOOT = plate((90, 1310, 940, 1540), 175)


def faded(picture: Image.Image, alpha: float) -> Image.Image:
    """`picture` at `alpha` of its own opacity."""
    copy = picture.copy()
    copy.putalpha(picture.getchannel("A").point(lambda value: int(value * alpha)))
    return copy


def overlay(t: float) -> Image.Image:
    """The formula and words of the frame at `t`, on a clear ground."""
    words = Image.new("RGBA", (1080, 1920), (0, 0, 0, 0))
    draw = ImageDraw.Draw(words)
    shown = 0.0

    def word(y: float, text: str, face: ImageFont.FreeTypeFont, color: tuple[int, int, int], alpha: float) -> None:
        nonlocal shown
        if alpha > 0:
            shown = max(shown, alpha)
            draw.text((CENTER_X, y), text, font=face, fill=(*color, int(255 * alpha)), anchor="mm", stroke_width=3, stroke_fill=(4, 3, 12, int(255 * alpha)))

    for on, off, text in CAPTIONS:
        lines = text.split("|")
        for index, line in enumerate(lines):
            word(1425 - 40 * (len(lines) - 1) + 80 * index, line, CAPTION, WHITE, ramp(t, on, off))
    for on, off, line, text in SUMS:
        word(1318 + 90 * line, text, SUM, LIME if line == 2 else WHITE, ramp(t, on, off, 0.12))
    word(445, "mod 23: take away 23s, keep the rest", NOTE, WHITE, ramp(t, 4.6, 8.5))
    end = ramp(t, 20.2, 30.0)
    word(1380, "This city was drawn in code.", NOTE, WHITE, end)
    word(1465, "open moody.tools", ADDRESS, LIME, end)

    roll = max(0.0, min(1.0, (t - 13.4) / (TURN - 13.4)))
    lead, number = "height = (x² + y²) mod ", str(23 + round(38 * roll * roll * (3 - 2 * roll)))
    word(610, number, ROLL, LIME, ramp(t, 12.9, 15.2))
    left = CENTER_X - FORMULA.getlength(lead + number) / 2
    changed = ramp(t, TURN, TURN + 3.3, 0.1)
    draw.text((left, 355), lead, font=FORMULA, fill=WHITE, anchor="lm")
    draw.text((left + FORMULA.getlength(lead), 355), number, font=FORMULA, fill=LIME if t >= 12.4 else WHITE, anchor="lm")
    if changed > 0:
        right = left + FORMULA.getlength(lead)
        draw.rectangle((right, 390, right + FORMULA.getlength(number), 397), fill=(*LIME, int(255 * changed)))
    return Image.alpha_composite(Image.alpha_composite(HEAD, faded(FOOT, shown)), words)


def sound(path: Path) -> None:
    """Write the draft sound: a drone, the towers of one street as notes, and a swell at the change."""
    n = int(SECONDS * RATE)
    time = np.arange(n) / RATE
    left = np.zeros(n)
    right = np.zeros(n)
    drone = sum(np.sin(2 * np.pi * f * time) * a for f, a in ((55.0, 0.16), (82.41, 0.09), (110.3, 0.06), (164.6, 0.03)))
    left += drone
    right += drone
    scale = (0, 3, 5, 7, 10)
    step = 0.1875
    for index in range(int(SECONDS / step)):
        start = index * step
        modulus = 23 if start < TURN else 61
        x = index % 32 - 16
        remainder = (x * x + 9) % modulus
        degree = int(remainder / modulus * 14)
        pitch = 220.0 * 2 ** ((scale[degree % 5] + 12 * (degree // 5)) / 12)
        first = int(start * RATE)
        length = min(int(0.6 * RATE), n - first)
        local = np.arange(length) / RATE
        note = (np.sin(2 * np.pi * pitch * local) + 0.3 * np.sin(4 * np.pi * pitch * local)) * np.exp(-local * 9) * np.minimum(local / 0.004, 1) * 0.16
        pan = 0.5 + x / 40
        left[first : first + length] += note * (1 - pan)
        right[first : first + length] += note * pan
    for index in range(int(SECONDS / 0.75)):
        first = int(index * 0.75 * RATE)
        length = min(int(0.4 * RATE), n - first)
        local = np.arange(length) / RATE
        thump = np.sin(2 * np.pi * (45 * local + 2.2 * (1 - np.exp(-local * 30)))) * np.exp(-local * 11) * 0.35
        left[first : first + length] += thump
        right[first : first + length] += thump
    rise = np.clip((time - (TURN - 2.0)) / 2.0, 0, 1) ** 2 * (time < TURN) + np.exp(-np.maximum(time - TURN, 0) * 2.2) * (time >= TURN)
    noise = np.random.default_rng(5).standard_normal(n)
    noise = np.convolve(noise, np.ones(24) / 24, mode="same")
    left += noise * rise * 0.35
    right += np.roll(noise, 900) * rise * 0.35
    fade = np.minimum(1.0, (SECONDS - time) / 0.4)
    stereo = np.tanh(np.stack((left, right), axis=1) * fade[:, None] * 1.2)
    with wave.open(str(path), "wb") as out:
        out.setnchannels(2)
        out.setsampwidth(2)
        out.setframerate(RATE)
        out.writeframes((stereo * 28000).astype(np.int16).tobytes())


def main() -> None:
    """Render the whole video."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scale", default="1")
    parser.add_argument("--clip", help="a shader clip already rendered, to redo only words and sound")
    arguments = parser.parse_args()
    with tempfile.TemporaryDirectory() as folder:
        work = Path(folder)
        sound(work / "draft.wav")
        clip = Path(arguments.clip) if arguments.clip else work / "clip.mp4"
        if not arguments.clip:
            subprocess.run(["node", SHADE, HERE / "v05.glsl", "--seconds", str(SECONDS), "--out", clip, "--scale", arguments.scale], check=True)
        MEDIA.mkdir(exist_ok=True)
        encoder = subprocess.Popen(
            ["ffmpeg", "-v", "error", "-y", "-i", clip, "-f", "rawvideo", "-pix_fmt", "rgba", "-s", "1080x1920", "-r", str(FPS), "-i", "-", "-i", work / "draft.wav",
             "-filter_complex", "[0:v]scale=1080:1920:flags=lanczos:in_color_matrix=bt709:out_color_matrix=bt709[bg];[bg][1:v]overlay=format=auto,format=yuv420p[v];[2:a]loudnorm=I=-14:TP=-2:LRA=11,aresample=48000[a]",
             "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-preset", "slow", "-crf", "22", "-maxrate", "3650k", "-bufsize", "7300k",
             "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-c:a", "aac", "-b:a", "192k", "-t", str(SECONDS), "-movflags", "+faststart", MEDIA / "V05.mp4"],
            stdin=subprocess.PIPE,
        )
        assert encoder.stdin is not None
        for index in range(int(SECONDS * FPS)):
            encoder.stdin.write(overlay(index / FPS).tobytes())
        encoder.stdin.close()
        if encoder.wait():
            raise SystemExit("ffmpeg failed")


if __name__ == "__main__":
    main()
