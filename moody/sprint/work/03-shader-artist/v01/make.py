# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Render V01: the shader, its readouts and captions, the voice and the tick sounds, into one film.

    /opt/moody-tools/bin/python moody/sprint/work/03-shader-artist/v01/make.py [--still 1,9,22] [--scale 0.75]

The physics here repeats `v01.glsl`'s (its header says it), so the numbers on screen and the ticks
heard are the ones the picture is drawn from.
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
FPS, SECONDS, RATE = 30, 24.5, 48000
UNIT, U0, PERIOD, TICKS = 0.6, math.sqrt(6.0), 0.41412, 22
END = 20.9
LINES = (
    (0.15, "A clock falls into a black hole."),
    (2.75, "We watch from far away."),
    (4.9, "Its ticks reach us further apart, and redder."),
    (9.6, "At twice the horizon, each tick takes three times longer."),
    (14.2, "By its own time, it is through in five and a half seconds."),
    (18.3, "For us, it never arrives."),
    (21.0, "This film was drawn in code. Open moody dot tools."),
)


def t_obs(u: float) -> float:
    """The observed time of the fall at `u`, up to a constant, in units of rs / c."""
    return 2 / 3 * u**3 + u**2 + 2 * u + 2 * math.log(u - 1)


def fall(t: float) -> tuple[float, float, float]:
    """Radius in horizon radii, redshift z, and the clock's own seconds at film time `t`."""
    goal = t_obs(U0) - t / UNIT
    w = min((goal - 3.6667) / 2, math.log(U0 - 1))
    for _ in range(40):
        u = 1 + math.exp(w)
        w -= (2 / 3 * u**3 + u**2 + 2 * u + 2 * w - goal) / (2 * u**3)
    u = 1 + math.exp(w)
    return u * u, 1 / (u - 1), 2 / 3 * (U0**3 - u**3) * UNIT


def arrival(n: int) -> tuple[float, float]:
    """The film time tick `n` reaches us, and its stretch 1 + z."""
    u = (U0**3 - 1.5 * PERIOD * n) ** (1 / 3)
    return (t_obs(U0) - t_obs(u)) * UNIT, u / (u - 1)


def font(name: str, size: int) -> ImageFont.FreeTypeFont:
    """The installed font that fontconfig gives for `name`."""
    path = subprocess.run(["fc-match", "-f", "%{file}", name], capture_output=True, text=True, check=True).stdout
    return ImageFont.truetype(path, size)


TITLE, BIG, LABEL = font("Archivo Black", 58), font("IBM Plex Mono:bold", 54), font("IBM Plex Mono", 27)
CAPTION, ADDRESS, NOTE = font("Archivo Black", 46), font("Archivo Black", 76), font("IBM Plex Mono", 23)
MARGIN_X, WIDTH = 515, 800


def wrap(draw: ImageDraw.ImageDraw, text: str, face: ImageFont.FreeTypeFont) -> list[str]:
    """`text` in lines no wider than the safe width."""
    lines = [""]
    for word in text.split():
        longer = f"{lines[-1]} {word}".strip()
        if draw.textlength(longer, font=face) <= WIDTH or not lines[-1]:
            lines[-1] = longer
        else:
            lines.append(word)
    return lines


def number(z: float) -> str:
    """A redshift with the digits that mean something."""
    return f"{z:.2f}" if z < 10 else f"{z:.1f}" if z < 100 else f"{z:,.0f}"


def overlay(t: float, captions: list[tuple[float, float, str]]) -> Image.Image:
    """The words and numbers of the frame at `t`, on a clear ground."""
    picture = Image.new("RGBA", (1080, 1920), (0, 0, 0, 0))
    draw = ImageDraw.Draw(picture)

    def center(x: float, y: float, text: str, face: ImageFont.FreeTypeFont, fill: tuple[int, ...]) -> None:
        draw.text((x, y), text, font=face, fill=fill, anchor="mm", stroke_width=3, stroke_fill=(0, 0, 0, fill[3] if len(fill) > 3 else 255))

    if t < 4.6:
        fade = int(255 * min(1.0, (4.6 - t) / 0.5))
        center(MARGIN_X, 290, "WHAT FALLS INTO", TITLE, (255, 255, 255, fade))
        center(MARGIN_X, 358, "A BLACK HOLE", TITLE, (255, 255, 255, fade))
    r, z, own = fall(t)
    over = r - 1
    radius = f"{r:.2f}" if over >= 0.1 else f"{r:.{min(6, 1 - math.floor(math.log10(over)))}f}"
    dim, white, warm = (160, 170, 190, 255), (255, 255, 255, 255), (255, 150, 90, 255)
    for x, label, value, fill in ((300, "DISTANCE ÷ HORIZON", radius, white), (750, "REDSHIFT z", number(z), warm)):
        center(x, 1095, label, LABEL, dim)
        center(x, 1148, value, BIG, fill)
    for x, label, value, fill in ((300, "ITS CLOCK", f"{min(own, 5.47):.2f} s", warm), (750, "OUR CLOCK", f"{t:.2f} s", white)):
        center(x, 1215, label, LABEL, dim)
        center(x, 1268, value, BIG, fill)
    spoken = next((text for start, end, text in captions if start <= t < end), "")
    if t < END:
        lines = wrap(draw, spoken, CAPTION)
        for index, line in enumerate(lines):
            center(MARGIN_X, 1385 + 56 * index, line, CAPTION, white)
    else:
        center(MARGIN_X, 1355, "This film was drawn in code.", CAPTION if draw.textlength("This film was drawn in code.", font=CAPTION) <= WIDTH else LABEL, white)
        center(MARGIN_X, 1440, "open moody.tools", ADDRESS, (198, 255, 61, 255))
    center(MARGIN_X, 1502, "Real time for a 61,000-Sun black hole · free fall from rest", NOTE, dim)
    center(MARGIN_X, 1532, "Clock size and brightness not to scale", NOTE, dim)
    return picture


def speak(work: Path) -> tuple[np.ndarray, list[tuple[float, float, str]]]:
    """The voice track at the film's rate, and each caption with its stretch of the film."""
    track = np.zeros(int(SECONDS * RATE))
    captions: list[tuple[float, float, str]] = []
    for index, (at, line) in enumerate(LINES):
        script = work / f"l{index}.txt"
        script.write_text(line, encoding="utf-8")
        subprocess.run(["/opt/moody-tools/bin/python", ROOT / "moody/sprint/tools/say.py", script, "--out", work / f"l{index}", "--speed", "1.05"], check=True, capture_output=True)
        said, rate = soundfile.read(work / f"l{index}.wav")
        seconds = len(said) / rate
        limit = LINES[index + 1][0] if index + 1 < len(LINES) else SECONDS
        print(f"line {index}: {at} to {at + seconds:.2f}, next at {limit}")
        said = np.interp(np.arange(int(seconds * RATE)) / RATE, np.arange(len(said)) / rate, said)
        start = int(at * RATE)
        said = said[: len(track) - start]
        track[start : start + len(said)] += said
        text = line.replace("moody dot tools", "moody.tools")
        captions.append((at, min(at + seconds + 0.5, limit), text))
    return track, captions


def sound(voice: np.ndarray) -> np.ndarray:
    """A low drone, one tick for each tick that reaches us (lower as it is redder), and the voice."""
    t = np.arange(len(voice)) / RATE
    drone = sum(a * np.sin(2 * np.pi * f * t + p) for f, a, p in ((55, 0.5, 0), (55.4, 0.4, 1), (82.4, 0.25, 2), (110.3, 0.14, 0.5), (164.8, 0.05, 1.5)))
    drone *= (0.75 + 0.25 * np.sin(2 * np.pi * 0.11 * t)) * np.clip(t / 0.05, 0, 1) * np.clip((SECONDS - t) / 1.2, 0, 1)
    ticks = np.zeros_like(voice)
    noise = np.random.default_rng(1).standard_normal(RATE)
    for n in range(1, TICKS + 1):
        at, stretch = arrival(n)
        if at >= SECONDS - 0.2:
            continue
        length = min(0.09 * math.sqrt(stretch), 0.9)
        s = np.arange(int(length * RATE)) / RATE
        pitch = max(1900 / math.sqrt(stretch), 160)
        click = np.sin(2 * np.pi * pitch * s) * np.exp(-s / (length / 5)) + 0.5 * noise[: len(s)] * np.exp(-s / 0.004)
        start = int(at * RATE)
        click = click[: len(ticks) - start]
        ticks[start : start + len(click)] += click
    loud = np.convolve(np.abs(voice), np.ones(4800) / 4800, mode="same")
    duck = 1 - 0.55 * np.clip(loud / 0.04, 0, 1)
    voice = voice / np.max(np.abs(voice))
    return 0.75 * voice + duck * (0.13 * drone + 0.3 * ticks)


def master(raw: Path, out: Path) -> None:
    """Gain to -14 LUFS from a measuring pass, with a limiter that keeps peaks under -1 dBTP."""
    heard = subprocess.run(["ffmpeg", "-hide_banner", "-i", raw, "-af", "ebur128", "-f", "null", "-"], capture_output=True, text=True, check=True).stderr
    gain = -13.0 - float(re.findall(r"I:\s+(-?[\d.]+) LUFS", heard)[-1])
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", raw, "-af", f"volume={gain:.2f}dB,alimiter=limit=0.74:attack=3:release=60:level=false", "-ar", str(RATE), out], check=True)


def main() -> None:
    """Render stills for checking, or the whole film and its card."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--still")
    parser.add_argument("--scale", default="0.75")
    parser.add_argument("--clip", help="a shader clip already rendered, to redo only words and sound")
    arguments = parser.parse_args()
    with tempfile.TemporaryDirectory() as folder:
        work = Path(folder)
        voice, captions = speak(work)
        if arguments.still:
            times = [float(value) for value in arguments.still.split(",")]
            sheet = Image.new("RGB", (432 * len(times) + 8 * (len(times) - 1), 768), (110, 110, 110))
            for index, t in enumerate(times):
                subprocess.run(["node", SHADE, HERE / "v01.glsl", "--still", str(t), "--out", work / "s.png", "--scale", arguments.scale], check=True, capture_output=True)
                frame = Image.open(work / "s.png").convert("RGBA").resize((1080, 1920), Image.LANCZOS)
                frame.alpha_composite(overlay(t, captions))
                sheet.paste(frame.convert("RGB").resize((432, 768), Image.LANCZOS), (440 * index, 0))
            sheet.save(MEDIA.parent / "v01" / "stills.jpg", quality=90)
            return
        clip = Path(arguments.clip) if arguments.clip else work / "clip.mp4"
        if not arguments.clip:
            subprocess.run(["node", SHADE, HERE / "v01.glsl", "--seconds", str(SECONDS), "--out", clip, "--scale", arguments.scale], check=True)
        soundfile.write(work / "raw.wav", sound(voice), RATE)
        master(work / "raw.wav", work / "mix.wav")
        MEDIA.mkdir(exist_ok=True)
        encoder = subprocess.Popen(
            ["ffmpeg", "-v", "error", "-y", "-i", clip, "-f", "rawvideo", "-pix_fmt", "rgba", "-s", "1080x1920", "-r", str(FPS), "-i", "-", "-i", work / "mix.wav",
             "-filter_complex", "[0:v]scale=1080:1920:flags=lanczos:in_color_matrix=bt709:out_color_matrix=bt709[bg];[bg][1:v]overlay=format=auto,format=yuv420p[v]",
             "-map", "[v]", "-map", "2:a", "-c:v", "libx264", "-preset", "slow", "-crf", "21", "-maxrate", "3400k", "-bufsize", "6800k",
             "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-c:a", "aac", "-b:a", "192k", "-t", str(SECONDS), "-movflags", "+faststart", MEDIA / "V01.mp4"],
            stdin=subprocess.PIPE,
        )
        assert encoder.stdin is not None
        for index in range(int(SECONDS * FPS)):
            encoder.stdin.write(overlay(index / FPS, captions).tobytes())
        encoder.stdin.close()
        if encoder.wait():
            raise SystemExit("ffmpeg failed")


if __name__ == "__main__":
    main()
