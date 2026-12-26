# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Render V86: the island, the words, and a draft sound without music.

    /opt/moody-tools/bin/python moody/sprint/work/03-shader-artist/v86/make.py
    /opt/moody-tools/bin/python moody/sprint/work/03-shader-artist/v86/make.py --still 0,8,19 --still-out s.jpg

The picture is `coast.cpp`, compiled here; its `--info` gives the steps and lengths that the words show, so no
number is typed twice. The voice is the Scout's `read_aloud.py`, taken from its branch of a light clone named
by `SPRINT_CLONE`. The effects are a peg for every step (recordings from the `sonic-pi-samples` package, CC0)
and surf made of filtered noise. There is no music: the Sound designer adds it.
"""

from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
import soundfile
from PIL import Image, ImageDraw, ImageFont
from scipy.signal import butter, resample_poly, sosfilt

HERE = Path(__file__).resolve().parent
MEDIA = HERE.parent / "media"
CLONE = os.environ.get("SPRINT_CLONE", str(HERE.parents[4]))
READER = "origin/claude/sprint-12-scout:moody/sprint/work/12-scout/tools/read_aloud.py"
SAMPLES = Path("/usr/share/sonic-pi/samples")
FPS, SECONDS, RATE = 30, 30.0, 48000
FRAME = 1080 * 1920 * 3
TEXT_X = 515
WHITE, LIME, PALE = (255, 255, 255), (198, 255, 61), (240, 234, 224)
CORAL, YELLOW, GREEN = (255, 110, 96), (255, 214, 70), (217, 255, 102)
# When each line starts, what is said, and the caption, with `|` between its rows.
LINES = (
    (0.15, "How long is this coast?", "how long is|this coast?"),
    (1.9, "An elephant walks it in giant steps.", "an elephant walks it|in giant steps"),
    (6.0, "A child steps into every cove. It grows!", "a child steps into|every cove. it grows!"),
    (9.7, "Now ask an ant.", "now ask an ant"),
    (12.6, "To an ant, every notch is a bay.", "to an ant,|every notch is a bay"),
    (17.0, "Pull the three walks straight.", "pull the three walks|straight"),
    (19.1, "Who is right? All three. Each for its step.", "who is right? all three.|each for its step."),
    (22.3, "So two maps can give one coast two lengths.", "so two maps can give|one coast two lengths"),
    (24.85, "What would your ant walk around? Make that video by chatting.", "what would your ant|walk around? make that|video by chatting."),
    (28.2, "Open moody dot tools.", ""),
)


def font(name: str, size: int) -> ImageFont.FreeTypeFont:
    """The installed font that fontconfig gives for `name`."""
    path = subprocess.run(["fc-match", "-f", "%{file}", name], capture_output=True, text=True, check=True).stdout
    return ImageFont.truetype(path, size)


CAPTION, ADDRESS, SMALL = font("Archivo Black", 54), font("Archivo Black", 72), font("IBM Plex Mono:semibold", 34)
BIG, LABEL = font("Archivo Black", 112), font("Archivo Black", 46)


class Numbers:
    """What `coast --info` measured: each frame's walker, steps, and meters, and each walk's totals."""

    def __init__(self, program: Path) -> None:
        rows = subprocess.run([program, "--info"], capture_output=True, text=True, check=True).stdout.splitlines()
        self.frames = [(int(a[1]), int(a[2]), float(a[3])) for a in (row.split() for row in rows if not row.startswith("total"))]
        self.totals = [(float(a[1]), int(a[2]), float(a[3])) for a in (row.split() for row in rows if row.startswith("total"))]


def ramp(t: float, on: float, off: float, fade: float = 0.15) -> float:
    """Opacity of something shown from `on` to `off` seconds."""
    return max(0.0, min(1.0, (t - on) / fade, (off - t) / fade))


def overlay(t: float, spoken: list[float], numbers: Numbers) -> Image.Image:
    """The captions, counters, and labels of the frame at `t`, on a clear ground."""
    picture = Image.new("RGBA", (1080, 1920), (0, 0, 0, 0))

    def word(x: float, y: float, text: str, face: ImageFont.FreeTypeFont, color: tuple[int, int, int], alpha: float,
             anchor: str = "mm", stroke: int = 6) -> None:
        if alpha <= 0:
            return
        sheet = Image.new("RGBA", picture.size, (0, 0, 0, 0))
        ImageDraw.Draw(sheet).text((x, y), text, font=face, fill=color, anchor=anchor, stroke_width=stroke, stroke_fill=(34, 20, 44))
        if alpha < 1:
            sheet.putalpha(sheet.getchannel("A").point(lambda value: int(value * alpha)))
        picture.alpha_composite(sheet)

    for index, (start, _, caption) in enumerate(LINES):
        if not caption:
            continue
        rows = caption.split("|")
        following = LINES[index + 1][0] if index + 1 < len(LINES) else SECONDS
        off = min(spoken[index] + 0.6, following - 0.05)
        # From the invitation on, the words stand in the sky, clear of the figures on the shore.
        base = 420 if index >= 8 else 1470 - 66 * (len(rows) - 1)
        face = CAPTION if max(CAPTION.getlength(row) for row in rows) <= 850 else LABEL
        for row, text in enumerate(rows):
            word(TEXT_X, base + 66 * row, text, face, WHITE, ramp(t, start - 0.1 if index else -1.0, off, 0.1))

    kind, steps, meters = numbers.frames[min(int(t * FPS + 0.5), len(numbers.frames) - 1)]
    shown = (ramp(t, 1.9, 5.9), ramp(t, 6.4, 10.3), ramp(t, 12.4, 16.9))[kind]
    size = f"{'step' if steps == 1 else 'steps'} of {('2.5 m', '50 cm', '1 cm')[kind]}"
    color = (CORAL, YELLOW, GREEN)[kind]
    word(TEXT_X, 325, f"{meters:.0f} m" if meters >= 1 else f"{meters * 100:.0f} cm", BIG, color, shown, stroke=8)
    word(TEXT_X, 425, f"{steps:,} {size}", SMALL, WHITE, shown)

    for who, (name, tint) in enumerate((("elephant", CORAL), ("child", YELLOW), ("ant", GREEN))):
        alpha = ramp(t, 18.4 + 0.25 * who, 22.2, 0.3)
        word(96, 468 + 150 * who, f"{name}  {numbers.totals[who][2]:.0f} m", LABEL, tint, alpha, "lm")
    for card, who in enumerate((0, 2)):
        word((272, 718)[card], 832, f"{numbers.totals[who][2]:.0f} m", LABEL, WHITE, ramp(t, 22.8, 24.7, 0.3))
    island = ramp(t, 0.2, 5.9, 0.3) + ramp(t, 19.0, 25.0, 0.3)
    word(TEXT_X, 495 if t < 6 else 345, "an invented island, measured", SMALL, PALE, island * (1 if t > 6 else ramp(t, 2.0, 5.9)))
    word(TEXT_X, 610, "Drawn in code.", CAPTION, WHITE, ramp(t, 28.15, 99.0))
    word(TEXT_X, 705, "open moody.tools", ADDRESS, LIME, ramp(t, 28.3, 99.0))
    return picture


def speak(work: Path) -> tuple[np.ndarray, list[float]]:
    """The voice track, and when each line of it ends."""
    (work / "read_aloud.py").write_bytes(subprocess.run(["git", "-C", CLONE, "show", READER], capture_output=True, check=True).stdout)
    track = np.zeros(int(SECONDS * RATE))
    ends = []
    for index, (start, text, _) in enumerate(LINES):
        (work / f"l{index}.txt").write_text(text + "\n", encoding="utf-8")
        subprocess.run([sys.executable, work / "read_aloud.py", work / f"l{index}.txt", "--out", work / f"v{index}"], check=True, capture_output=True)
        line, rate = soundfile.read(work / f"v{index}.wav")
        line = resample_poly(line, RATE, rate)
        ends.append(start + len(line) / RATE)
        following = LINES[index + 1][0] if index + 1 < len(LINES) else SECONDS
        print(f"line {index}: {start:.2f} to {ends[-1]:.2f}" + ("  RUNS INTO THE NEXT" if ends[-1] > following else ""), file=sys.stderr)
        first = int(start * RATE)
        line = line[: len(track) - first]
        track[first : first + len(line)] += line
    return track, ends


def effects(numbers: Numbers) -> np.ndarray:
    """Surf under the whole film, and a knock for every peg a walker drives, no closer than a twentieth of a second."""
    rng = np.random.default_rng(86)
    count = int(SECONDS * RATE)
    clock = np.arange(count) / RATE
    surf = sosfilt(butter(2, (180, 1400), "bandpass", fs=RATE, output="sos"), rng.standard_normal(count))
    surf *= 0.55 + 0.45 * np.sin(2 * np.pi * clock / 4.3) ** 2
    track = 0.03 * surf / np.abs(surf).max() * np.minimum(1.0, clock / 0.05)

    knocks = []
    for name, pitch, level in (("bd_boom", 1.0, 0.5), ("drum_tom_lo_soft", 2.0, 0.22), ("elec_tick", 1.6, 0.16)):
        sample, rate = soundfile.read(SAMPLES / f"{name}.flac", always_2d=True)
        sample = resample_poly(sample.mean(axis=1), RATE, int(rate * pitch))[: RATE // 2]
        knocks.append(level * sample / np.abs(sample).max())
    last, before = -1.0, (0, 0)
    for index, (kind, steps, _) in enumerate(numbers.frames):
        t = index / FPS
        if (kind, steps) != before and steps > 0 and t - last >= (0.05 if t > 8 else 0.12):
            first = int(t * RATE)
            knock = knocks[kind][: count - first]
            track[first : first + len(knock)] += knock
            last = t
        before = (kind, steps)
    return track


def master(raw: Path, out: Path) -> None:
    """Gain to -14 LUFS from a measuring pass, with a limiter that keeps peaks under -1 dBTP."""
    heard = subprocess.run(["ffmpeg", "-hide_banner", "-i", raw, "-af", "ebur128", "-f", "null", "-"], capture_output=True, text=True, check=True).stderr
    gain = -13.6 - float(re.findall(r"I:\s+(-?[\d.]+) LUFS", heard)[-1])
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", raw, "-af", f"volume={gain:.2f}dB,alimiter=limit=0.74:attack=3:release=60:level=false", "-ar", str(RATE), out], check=True)


def sound(work: Path, voice: np.ndarray, numbers: Numbers) -> None:
    """Write the draft mix: the effects, ducked under the voice."""
    bed = effects(numbers)
    loud = np.convolve(np.abs(voice), np.ones(4800) / 4800, mode="same")
    bed *= 1 - 0.5 * np.clip(loud / 0.04, 0, 1)
    bed += 0.75 * voice / np.max(np.abs(voice))
    bed *= np.minimum(1.0, (SECONDS - np.arange(len(voice)) / RATE) / 0.3)
    soundfile.write(work / "raw.wav", np.stack((bed, bed), axis=1), RATE, subtype="FLOAT")
    master(work / "raw.wav", work / "mix.wav")


def encode(program: Path, mix: Path, spoken: list[float], numbers: Numbers) -> None:
    """Lay the words over the island's frames as they are drawn and write the video under the BT.709 matrix."""
    drawer = subprocess.Popen([program], stdout=subprocess.PIPE)
    MEDIA.mkdir(exist_ok=True)
    encoder = subprocess.Popen(
        ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "1080x1920", "-r", str(FPS), "-i", "-", "-i", mix,
         "-map", "0:v", "-map", "1:a", "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p",
         "-c:v", "libx264", "-preset", "slow", "-crf", "20", "-maxrate", "2800k", "-bufsize", "5600k",
         "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-c:a", "aac", "-b:a", "192k", "-t", str(SECONDS),
         "-movflags", "+faststart", MEDIA / "V86.mp4"],
        stdin=subprocess.PIPE,
    )
    assert drawer.stdout is not None and encoder.stdin is not None
    for index in range(int(SECONDS * FPS)):
        picture = Image.frombytes("RGB", (1080, 1920), drawer.stdout.read(FRAME)).convert("RGBA")
        picture.alpha_composite(overlay(index / FPS, spoken, numbers))
        encoder.stdin.write(picture.convert("RGB").tobytes())
    encoder.stdin.close()
    if encoder.wait() or drawer.wait():
        raise SystemExit("the render failed")


def main() -> None:
    """Render stills for checking, or the whole film."""
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--still")
    parser.add_argument("--still-out", default="stills.jpg")
    arguments = parser.parse_args()
    with tempfile.TemporaryDirectory() as folder:
        work = Path(folder)
        program = work / "coast"
        subprocess.run(["g++", "-O3", "-march=native", "-ffast-math", "-fopenmp", "-std=c++17", HERE / "coast.cpp", "-o", program], check=True)
        numbers = Numbers(program)
        voice, spoken = speak(work)
        if arguments.still:
            times = arguments.still.split(",")
            raw = subprocess.run([program, *times], capture_output=True, check=True).stdout
            sheet = Image.new("RGB", (440 * min(len(times), 6) - 8, 776 * ((len(times) + 5) // 6) - 8), (110, 110, 110))
            for index, t in enumerate(times):
                frame = Image.frombytes("RGB", (1080, 1920), raw[index * FRAME : (index + 1) * FRAME]).convert("RGBA")
                frame.alpha_composite(overlay(float(t), spoken, numbers))
                sheet.paste(frame.convert("RGB").resize((432, 768), Image.Resampling.LANCZOS), (440 * (index % 6), 776 * (index // 6)))
            sheet.save(arguments.still_out, quality=90)
            return
        sound(work, voice, numbers)
        encode(program, work / "mix.wav", spoken, numbers)


if __name__ == "__main__":
    main()
