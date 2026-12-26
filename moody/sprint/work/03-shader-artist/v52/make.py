# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Render V52: the shader, its numbers and words, and a draft sound, into one video.

    /opt/moody-tools/bin/python moody/sprint/work/03-shader-artist/v52/make.py TRACK [--clip c.mp4] [--scale 1]

`TRACK` is the Sound designer's `V52-string.flac`, four notes at 0, 4, 8, and 12 seconds. The free pluck after
them is synthesized here: every harmonic of 110 Hz at once, weighted by where the string is plucked.
"""

from __future__ import annotations

import argparse
import subprocess
import tempfile
import wave
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
MEDIA = HERE.parent / "media"
SHADE = ROOT / "moody/marketing/ads/split-chat/shade.ts"
FPS, SECONDS, FREE, RATE = 30, 21.5, 16.0, 48000
CENTER_X = 515
GAIN, CEILING = 2.3, 0.68
WHITE, LIME = (255, 255, 255), (198, 255, 61)
NOTES = ((255, 173, 69), (255, 80, 161), (48, 196, 255), (158, 255, 75))
HEADS = ((110, "1 loop"), (220, "2 loops"), (330, "3 loops"), (440, "4 loops"))
CAPTIONS = (
    (-1.0, 3.3, "one string, one loop:|its lowest note"),
    (3.45, 7.3, "touch the middle:|twice as fast"),
    (7.45, 11.3, "touch a third:|three times as fast"),
    (11.45, 15.6, "touch a quarter:|four times as fast"),
    (15.9, 18.7, "now just pluck it.|you hear them all"),
)


def font(name: str, size: int) -> ImageFont.FreeTypeFont:
    """The installed font that fontconfig gives for `name`."""
    path = subprocess.run(["fc-match", "-f", "%{file}", name], capture_output=True, text=True, check=True).stdout
    return ImageFont.truetype(path, size)


NUMBER, LOOPS, SUM = font("IBM Plex Mono:semibold", 112), font("IBM Plex Mono:semibold", 54), font("IBM Plex Mono:semibold", 62)
CAPTION, ADDRESS = font("Archivo Black", 60), font("Archivo Black", 76)


def ramp(t: float, on: float, off: float, fade: float = 0.2) -> float:
    """Opacity of something shown from `on` to `off` seconds."""
    return max(0.0, min(1.0, (t - on) / fade, (off - t) / fade))


def overlay(t: float) -> Image.Image:
    """The numbers and words of the frame at `t`, on a clear ground."""
    words = Image.new("RGBA", (1080, 1920), (0, 0, 0, 0))
    draw = ImageDraw.Draw(words)

    def word(x: float, y: float, text: str, face: ImageFont.FreeTypeFont, color: tuple[int, int, int], alpha: float) -> None:
        if alpha > 0:
            solid = int(255 * alpha)
            draw.text((x, y), text, font=face, fill=(*color, solid), anchor="mm", stroke_width=4, stroke_fill=(4, 3, 12, solid))

    for index, (hertz, loops) in enumerate(HEADS):
        on = 4.0 * index
        alpha = ramp(t, on - 1.0 if index == 0 else on, on + 4.0, 0.08)
        word(CENTER_X, 318, f"{hertz} Hz", NUMBER, NOTES[index], alpha)
        word(CENTER_X, 408, loops, LOOPS, WHITE, alpha)

    free = ramp(t, FREE, 99.0, 0.15)
    parts = [("110", NOTES[0]), ("+", WHITE), ("220", NOTES[1]), ("+", WHITE), ("330", NOTES[2]), ("+", WHITE), ("440", NOTES[3]), ("+…", WHITE)]
    x = CENTER_X - sum(SUM.getlength(text) + 8 for text, _ in parts) / 2
    for text, color in parts:
        width = SUM.getlength(text)
        word(x + width / 2, 318, text, SUM, color, free)
        x += width + 8
    word(CENTER_X, 400, "all at once", LOOPS, WHITE, free)

    for on, off, text in CAPTIONS:
        for index, line in enumerate(text.split("|")):
            word(CENTER_X, 1398 + 78 * index, line, CAPTION, WHITE, ramp(t, on, off))
    end = ramp(t, 18.85, 99.0)
    word(CENTER_X, 1398, "Drawn in code.", CAPTION, WHITE, end)
    word(CENTER_X, 1478, "open moody.tools", ADDRESS, LIME, end)
    return words


def sound(track: Path, path: Path) -> None:
    """Write the draft sound: `track` for the four notes, then the free pluck at the level of its loudest."""
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", track, "-f", "f32le", "-ac", "2", "-ar", str(RATE), "-"], capture_output=True, check=True).stdout
    notes = np.frombuffer(raw, dtype=np.float32).reshape(-1, 2)
    stereo = np.zeros((int(SECONDS * RATE), 2))
    head = min(len(notes), int(FREE * RATE))
    stereo[:head] = notes[:head]
    stereo[head - 480 : head] *= np.linspace(1, 0, 480)[:, None]
    for index, (hertz, _) in enumerate(HEADS):
        first = 4 * index * RATE
        local = np.arange(4 * RATE) / RATE
        ring = np.sin(2 * np.pi * hertz * local) + 0.25 * np.sin(4 * np.pi * hertz * local)
        stereo[first : first + len(local)] += (0.09 * ring * np.exp(-local / 3.5) * np.minimum(local / 0.02, 1) * np.minimum((4 - local) / 0.02, 1))[:, None]
    local = np.arange(len(stereo) - int(FREE * RATE)) / RATE
    pluck = sum(np.sin(n * np.pi * 0.18) / n**1.4 * np.sin(2 * np.pi * 110 * n * local) * np.exp(-local * (0.45 + 0.16 * n)) for n in range(1, 25))
    pluck *= np.minimum(local / 0.003, 1) * np.abs(notes).max() / np.abs(pluck).max()
    stereo[int(FREE * RATE) :] += pluck[:, None]
    stereo *= np.minimum(1.0, (SECONDS - np.arange(len(stereo)) / RATE) / 0.5)[:, None]
    with wave.open(str(path), "wb") as out:
        out.setnchannels(2)
        out.setsampwidth(2)
        out.setframerate(RATE)
        out.writeframes((CEILING * np.tanh(stereo * GAIN / CEILING) * 32767).astype(np.int16).tobytes())


def main() -> None:
    """Render the whole video."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("track", type=Path)
    parser.add_argument("--scale", default="1")
    parser.add_argument("--clip", help="a shader clip already rendered, to redo only words and sound")
    arguments = parser.parse_args()
    with tempfile.TemporaryDirectory() as folder:
        work = Path(folder)
        sound(arguments.track, work / "draft.wav")
        clip = Path(arguments.clip) if arguments.clip else work / "clip.mp4"
        if not arguments.clip:
            subprocess.run(["node", SHADE, HERE / "v52.glsl", "--seconds", str(SECONDS), "--out", clip, "--scale", arguments.scale], check=True)
        MEDIA.mkdir(exist_ok=True)
        encoder = subprocess.Popen(
            ["ffmpeg", "-v", "error", "-y", "-i", clip, "-f", "rawvideo", "-pix_fmt", "rgba", "-s", "1080x1920", "-r", str(FPS), "-i", "-", "-i", work / "draft.wav",
             "-filter_complex", "[0:v]scale=1080:1920:flags=lanczos:in_color_matrix=bt709:out_color_matrix=bt709[bg];[bg][1:v]overlay=format=auto,format=yuv420p[v];[2:a]aresample=48000[a]",
             "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-preset", "slow", "-crf", "21", "-maxrate", "4000k", "-bufsize", "8000k",
             "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-c:a", "aac", "-aac_coder", "fast", "-b:a", "192k", "-t", str(SECONDS), "-movflags", "+faststart", MEDIA / "V52.mp4"],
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
