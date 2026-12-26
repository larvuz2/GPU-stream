# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Render V03: the shader, its words and millisecond readout, and its synthesized sound, as one loop.

    /opt/moody-tools/bin/python moody/sprint/work/03-shader-artist/v03/make.py [--clip c.mp4] [--scale 0.75]

The times here repeat `v03.glsl`'s (its header says them). Words and sound are functions of the loop's
phase, so the end runs into the start as the picture does.
"""

from __future__ import annotations

import argparse
import math
import re
import subprocess
import tempfile
from pathlib import Path

import numpy as np
import soundfile
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
MEDIA = HERE.parent / "media"
SHADE = ROOT / "moody/marketing/ads/split-chat/shade.ts"
FPS, LOOP, RATE = 30, 20.0, 48000
HIT, FALL = 1.6, 3.0
CENTER_X = 515
WHITE, DIM, WARM, LIME = (255, 255, 255), (170, 178, 205), (255, 172, 130), (198, 255, 61)


def font(name: str, size: int) -> ImageFont.FreeTypeFont:
    """The installed font that fontconfig gives for `name`."""
    path = subprocess.run(["fc-match", "-f", "%{file}", name], capture_output=True, text=True, check=True).stdout
    return ImageFont.truetype(path, size)


TITLE, BIG, LABEL = font("Archivo Black", 70), font("IBM Plex Mono:bold", 66), font("IBM Plex Mono", 28)
PHASE, ADDRESS, NOTE = font("Archivo Black", 52), font("Archivo Black", 76), font("IBM Plex Mono", 24)


def ramp(t: float, on: float, off: float, fade: float = 0.3) -> float:
    """Opacity of something shown from `on` to `off` loop seconds, wrapping when `off` is past the loop."""
    since = (t - on) % LOOP
    length = off - on
    return max(0.0, min(1.0, since / fade, (length - since) / fade)) if since < length else 0.0


def shade() -> Image.Image:
    """A soft darkening of the water under the words, so they read over bright rings."""
    y = np.arange(1920.0)
    alpha = np.clip((y - 1080) / 160, 0, 1) * np.clip((1700 - y) / 200, 0, 1) * 140
    pixels = np.zeros((1920, 1080, 4), np.uint8)
    pixels[..., 2] = 12
    pixels[..., 3] = alpha[:, None].astype(np.uint8)
    return Image.fromarray(pixels, "RGBA")


def overlay(t: float) -> Image.Image:
    """The words and the readout of the frame at loop time `t`, on a clear ground."""
    picture = shade()

    def word(y: float, text: str, face: ImageFont.FreeTypeFont, color: tuple[int, int, int], alpha: float) -> None:
        if alpha <= 0:
            return
        layer = Image.new("RGBA", picture.size, (0, 0, 0, 0))
        a = int(255 * alpha)
        ImageDraw.Draw(layer).text((CENTER_X, y), text, font=face, fill=(*color, a), anchor="mm", stroke_width=3, stroke_fill=(5, 4, 14, a))
        picture.alpha_composite(layer)

    title = ramp(t, 19.3, 22.2)
    word(1170, "ONE DROP", TITLE, WHITE, title)
    word(1255, "100× SLOWER", TITLE, WHITE, title)
    for on, off, text in ((2.3, 4.6, "a crown rises"), (4.7, 6.7, "the crater closes"), (6.8, 9.8, "a jet throws a drop"), (10.4, 14.4, "the rings run out")):
        word(1215, text, PHASE, WHITE, ramp(t, on, off))
    end = ramp(t, 14.8, 19.1, 0.4)
    word(1180, "This film was drawn in code.", LABEL, WHITE, end)
    word(1265, "open moody.tools", ADDRESS, LIME, end)
    since = (t - HIT + FALL) % LOOP - FALL
    shown = ramp(t, 19.1, 38.2, 0.4)
    word(1360, "REAL TIME SINCE IMPACT", LABEL, DIM, shown)
    ms = since * 10
    word(1425, f"{'−' if ms < -0.05 else ''}{abs(ms):.1f} ms", BIG, WARM, shown)
    word(1505, "A simplified model, not a simulation", NOTE, DIM, 1.0)
    return picture


def tone(length: float, pitch: float, decay: float, glide: float = 0.0) -> np.ndarray:
    """A struck sine that bends up by `glide` of its pitch each second, as a bubble rings."""
    s = np.arange(int(length * RATE)) / RATE
    phase = 2 * np.pi * pitch * (s + glide * s**2 / 2)
    return np.sin(phase) * np.exp(-s / decay) * np.clip(s / 0.004, 0, 1) * np.clip((length - s) / 0.05, 0, 1)


def place(track: np.ndarray, at: float, sound: np.ndarray, gain: float) -> None:
    """Add `sound` at loop time `at`, its tail carrying over the loop's end into its start."""
    index = (int(at * RATE) + np.arange(len(sound))) % len(track)
    np.add.at(track, index, gain * sound)


def thrown() -> list[tuple[float, float]]:
    """When each droplet of the crown is back in the water, and its size, as the shader throws them."""
    landings = []
    for i in range(17):
        s2, s3 = (i * 0.4142135 + 0.3) % 1, (i * 0.7320508 + 0.7) % 1
        up = 0.24 + 0.34 * s2
        air = (up + math.sqrt(up**2 + 4 * 0.049 * 0.62)) / 0.098
        landings.append((HIT + 0.9 + 0.5 * s3 + air, s3))
    return landings


def sound() -> np.ndarray:
    """A pad whose every partial turns a whole number of times in the loop, and the water's sounds."""
    t = np.arange(int(LOOP * RATE)) / RATE
    track = np.zeros_like(t)
    for cycles, amp, swell in ((1100, 0.5, 1), (1108, 0.35, 2), (1650, 0.22, 3), (2200, 0.16, 1), (3302, 0.07, 2), (4400, 0.05, 4)):
        track += 0.2 * amp * np.sin(2 * np.pi * cycles * t / LOOP + cycles) * (0.72 + 0.28 * np.sin(2 * np.pi * swell * t / LOOP + amp * 9))
    noise = np.random.default_rng(3).standard_normal(RATE * 3)
    place(track, HIT, tone(1.4, 74, 0.35, -0.25), 0.9)
    place(track, HIT, noise[:RATE] * np.exp(-t[:RATE] / 0.05), 0.12)
    place(track, HIT + 0.12, tone(0.9, 310, 0.22, 0.9), 0.45)
    hiss = np.diff(noise[: int(3.5 * RATE) + 1])
    place(track, HIT + 0.1, hiss * np.sin(np.pi * np.arange(len(hiss)) / len(hiss)) ** 2, 0.05)
    place(track, HIT + 4.4, tone(0.8, 130, 0.2, 0.6), 0.45)
    place(track, HIT + 5.6, tone(0.5, 820, 0.09, 1.6), 0.3)
    for at, size in thrown():
        place(track, at, tone(0.25, 2300 - 1100 * size, 0.035, 2.2), 0.07 + 0.1 * size)
    place(track, HIT + 13.8, tone(1.0, 420, 0.18, 1.1), 0.5)
    for beat, pitch in enumerate((440.0, 659.25, 880.0, 1318.5)):
        place(track, 14.8 + 0.22 * beat, tone(2.6, pitch, 0.8), 0.14)
    return track


def loudness(path: Path) -> float:
    """The file's integrated loudness in LUFS."""
    heard = subprocess.run(["ffmpeg", "-hide_banner", "-i", path, "-af", "ebur128", "-f", "null", "-"], capture_output=True, text=True, check=True).stderr
    return float(re.findall(r"I:\s+(-?[\d.]+) LUFS", heard)[-1])


def master(track: np.ndarray, work: Path) -> Path:
    """Gain to -14 LUFS and limit three turns of the loop, and keep the middle one, so its ends still join."""
    raw, limited, out = work / "raw.wav", work / "limited.wav", work / "mix.wav"
    soundfile.write(raw, np.tile(track, 3), RATE, subtype="FLOAT")
    gain = -14.0 - loudness(raw)
    for _ in range(3):
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", raw, "-af", f"volume={gain:.2f}dB,alimiter=limit=0.7:attack=3:release=60:level=false", "-ar", str(RATE), limited], check=True)
        gain += -14.0 - loudness(limited)
    samples, _ = soundfile.read(limited)
    soundfile.write(out, samples[len(track) : 2 * len(track)], RATE)
    return out


def main() -> None:
    """Render the whole loop."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scale", default="0.75")
    parser.add_argument("--clip", help="a shader clip already rendered, to redo only words and sound")
    arguments = parser.parse_args()
    with tempfile.TemporaryDirectory() as folder:
        work = Path(folder)
        clip = Path(arguments.clip) if arguments.clip else work / "clip.mp4"
        if not arguments.clip:
            subprocess.run(["node", SHADE, HERE / "v03.glsl", "--seconds", str(LOOP), "--out", clip, "--scale", arguments.scale], check=True)
        mix = master(sound(), work)
        MEDIA.mkdir(exist_ok=True)
        encoder = subprocess.Popen(
            ["ffmpeg", "-v", "error", "-y", "-i", clip, "-f", "rawvideo", "-pix_fmt", "rgba", "-s", "1080x1920", "-r", str(FPS), "-i", "-", "-i", mix,
             "-filter_complex", "[0:v]crop=iw:ih-6:0:6,scale=1080:1920:flags=lanczos:in_color_matrix=bt709:out_color_matrix=bt709[bg];[bg][1:v]overlay=format=auto,format=yuv420p[v]",
             "-map", "[v]", "-map", "2:a", "-c:v", "libx264", "-preset", "slow", "-crf", "20", "-maxrate", "4200k", "-bufsize", "8400k",
             "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-c:a", "aac", "-b:a", "192k", "-t", str(LOOP), "-movflags", "+faststart", MEDIA / "V03.mp4"],
            stdin=subprocess.PIPE,
        )
        assert encoder.stdin is not None
        for index in range(int(LOOP * FPS)):
            encoder.stdin.write(overlay(index / FPS).tobytes())
        encoder.stdin.close()
        if encoder.wait():
            raise SystemExit("ffmpeg failed")


if __name__ == "__main__":
    main()
