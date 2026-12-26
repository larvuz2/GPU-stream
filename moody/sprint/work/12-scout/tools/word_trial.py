# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Render the word-times trial: one voice, its words shown one at a time by two sets of times.

    /opt/moody-tools/bin/python word_trial.py <voice.wav> <motion.json> <out name>

Writes `<out name>.mp4`, a word at a time in the middle of the frame, and
`<out name>.png`, the sound drawn from left to right in rows of three seconds
with a line where each word appears, for a judge who cannot listen.
"""

from __future__ import annotations

import json
import subprocess
import sys

import numpy as np
import soundfile
from PIL import Image, ImageDraw, ImageFont

FONT = "/usr/share/fonts/truetype/archivo-black/ArchivoBlack-Regular.ttf"
WIDTH, HEIGHT, RATE = 720, 1280, 30


def film(voice: str, words: list[dict[str, str | float]], out: str, seconds: float) -> None:
    """The video: each word from its start until the next one's."""
    command = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{WIDTH}x{HEIGHT}", "-r", str(RATE)]
    command += ["-i", "-", "-i", voice, "-af", "loudnorm=I=-14:TP=-1.5", "-ar", "48000", "-c:v", "libx264", "-pix_fmt", "yuv420p"]
    pipe = subprocess.Popen([*command, "-c:a", "aac", "-shortest", f"{out}.mp4"], stdin=subprocess.PIPE)
    assert pipe.stdin
    shown, frame = None, b""
    for index in range(int(seconds * RATE)):
        said = [str(word["w"]) for word in words if float(word["s"]) <= index / RATE]
        text = said[-1] if said else ""
        if (len(said), text) != shown:
            picture = Image.new("RGB", (WIDTH, HEIGHT), (18, 20, 28))
            size = 110
            while ImageFont.truetype(FONT, size).getlength(text) > 580:
                size -= 4
            color = (255, 214, 92) if len(said) % 2 else (240, 240, 236)
            ImageDraw.Draw(picture).text((WIDTH // 2, 600), text, font=ImageFont.truetype(FONT, size), fill=color, anchor="mm")
            shown, frame = (len(said), text), picture.tobytes()
        pipe.stdin.write(frame)
    pipe.stdin.close()
    if pipe.wait():
        raise RuntimeError("ffmpeg failed")


def strip(audio: np.ndarray, rate: int, words: list[dict[str, str | float]], out: str) -> None:
    """The picture of the sound with every word's start on it."""
    row, scale = 170, 520
    rows = int(np.ceil(len(audio) / rate / 3))
    picture = Image.new("RGB", (3 * scale, row * rows), (18, 20, 28))
    draw = ImageDraw.Draw(picture)
    step = rate // scale
    level = np.abs(audio[: len(audio) // step * step]).reshape(-1, step).max(1) / np.abs(audio).max()
    for index, high in enumerate(level):
        x, middle = index % (3 * scale), index // (3 * scale) * row + 105
        if middle < row * rows:
            draw.line([(x, middle - 55 * high), (x, middle + 55 * high)], fill=(110, 150, 210))
    face = ImageFont.truetype(FONT, 17)
    for index, word in enumerate(words):
        at = int(float(word["s"]) * rate / step)
        x, top = at % (3 * scale), at // (3 * scale) * row
        draw.line([(x, top + 6), (x, top + 160)], fill=(255, 214, 92), width=2)
        draw.text((x + 4, top + 6 + 20 * (index % 2)), str(word["w"]), font=face, fill=(240, 240, 236))
    picture.save(f"{out}.png")


def main() -> None:
    """Write the video and the picture."""
    voice, times, out = sys.argv[1:4]
    audio, rate = soundfile.read(voice)
    with open(times, encoding="utf-8") as file:
        words = json.load(file)
    film(voice, words, out, len(audio) / rate)
    strip(audio, rate, words, out)


if __name__ == "__main__":
    main()
