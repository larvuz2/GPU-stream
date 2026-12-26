# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Render V81: the shader, the captions, and a draft sound.

    /opt/moody-tools/bin/python moody/sprint/work/03-shader-artist/v81/make.py [--clip c.mp4] [--scale 0.8]
    /opt/moody-tools/bin/python moody/sprint/work/03-shader-artist/v81/make.py --still 0,6,19 --still-out s.jpg

The voice is spoken by the Scout's `read_aloud.py`, taken from that seat's branch (of a light clone, if
`SPRINT_CLONE` names one). The bed under it (surf, a low chord, and a chime for the falling blue) is made here.
"""

from __future__ import annotations

import argparse
import os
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
# Where the other seats' branches are read: this checkout, or a light clone named by `SPRINT_CLONE`.
CLONE = os.environ.get("SPRINT_CLONE", str(ROOT))
SHADE = ROOT / "moody/marketing/ads/split-chat/shade.ts"
READER = "origin/claude/sprint-12-scout:moody/sprint/work/12-scout/tools/read_aloud.py"
FPS, SECONDS, RATE = 30, 25.0, 48000
TEXT_X = 515
WHITE, LIME = (255, 255, 255), (198, 255, 61)
# When each line starts, what is said, and the caption, with `|` between its rows.
LINES = (
    (0.15, "Where did the sun's blue go?", "where did the sun's|blue go?"),
    (2.5, "Not in the net.", "not in the net"),
    (4.7, "Sunlight sets out with every color.", "sunlight sets out|with every color"),
    (7.25, "At noon it crosses only a little air.", "at noon it crosses|only a little air"),
    (9.6, "At sunset it comes in sideways, through far more.", "at sunset it comes in|sideways, through far more"),
    (12.8, "Air throws blue around the most, so it drops out on the way.", "air scatters blue most,|so it drops out on the way"),
    (16.1, "What is left for you is red.", "what is left for you|is red"),
    (18.45, "And the blue you lost?", "and the blue you lost?"),
    (21.05, "Some of it is somebody else's blue sky.", "some of it is somebody|else's blue sky"),
    (23.35, "Open moody dot tools.", ""),
)


def font(name: str, size: int) -> ImageFont.FreeTypeFont:
    """The installed font that fontconfig gives for `name`."""
    path = subprocess.run(["fc-match", "-f", "%{file}", name], capture_output=True, text=True, check=True).stdout
    return ImageFont.truetype(path, size)


CAPTION, ADDRESS = font("Archivo Black", 54), font("Archivo Black", 72)


def ramp(t: float, on: float, off: float, fade: float = 0.2) -> float:
    """Opacity of something shown from `on` to `off` seconds."""
    return max(0.0, min(1.0, (t - on) / fade, (off - t) / fade))


def overlay(t: float, spoken: list[float]) -> Image.Image:
    """The captions of the frame at `t`, on a clear ground."""
    picture = Image.new("RGBA", (1080, 1920), (0, 0, 0, 0))
    def word(x: float, y: float, text: str, face: ImageFont.FreeTypeFont, color: tuple[int, int, int], alpha: float) -> None:
        if alpha <= 0:
            return
        sheet = Image.new("RGBA", picture.size, (0, 0, 0, 0))
        ImageDraw.Draw(sheet).text((x, y), text, font=face, fill=color, anchor="mm", stroke_width=5, stroke_fill=(8, 10, 24))
        if alpha < 1:
            sheet.putalpha(sheet.getchannel("A").point(lambda value: int(value * alpha)))
        picture.alpha_composite(sheet)

    for index, (start, _, caption) in enumerate(LINES):
        if not caption:
            continue
        rows = caption.split("|")
        following = LINES[index + 1][0] if index + 1 < len(LINES) else SECONDS
        off = min(spoken[index] + 0.5, following - 0.05)
        for row, text in enumerate(rows):
            word(TEXT_X, 1490 - 66 * (len(rows) - 1) + 66 * row, text, CAPTION, WHITE, ramp(t, start - 0.1 if index else -1.0, off, 0.1))
    word(TEXT_X, 300, "not to scale", CAPTION, WHITE, 0.8 * (ramp(t, 7.4, 16.0) + ramp(t, 18.3, 21.0)))
    word(TEXT_X, 1440, "Drawn in code.", CAPTION, WHITE, ramp(t, 23.1, 99.0))
    word(TEXT_X, 1520, "open moody.tools", ADDRESS, LIME, ramp(t, 23.2, 99.0))
    return picture


def speak(work: Path) -> tuple[np.ndarray, list[float]]:
    """The voice track, and when each line of it ends."""
    reader = subprocess.run(["git", "-C", CLONE, "show", READER], capture_output=True, check=True).stdout
    (work / "read_aloud.py").write_bytes(reader)
    track = np.zeros(int(SECONDS * RATE))
    ends = []
    for index, (start, text, _) in enumerate(LINES):
        (work / f"l{index}.txt").write_text(text + "\n", encoding="utf-8")
        subprocess.run(["/opt/moody-tools/bin/python", work / "read_aloud.py", work / f"l{index}.txt", "--out", work / f"v{index}"], check=True, capture_output=True)
        line, rate = soundfile.read(work / f"v{index}.wav")
        line = np.interp(np.arange(int(len(line) * RATE / rate)) / RATE, np.arange(len(line)) / rate, line)
        ends.append(start + len(line) / RATE)
        following = LINES[index + 1][0] if index + 1 < len(LINES) else SECONDS
        if ends[-1] > following:
            print(f"line {index} runs into the next: ends {ends[-1]:.2f}, next {following}")
        first = int(start * RATE)
        line = line[: len(track) - first]
        track[first : first + len(line)] += line
    return track, ends


def sound(voice: np.ndarray) -> np.ndarray:
    """The draft sound: the voice over surf at the shore, a low chord, and chimes where blue falls."""
    n = len(voice)
    time = np.arange(n) / RATE
    random = np.random.default_rng(81)

    def span(on: float, off: float, fade: float = 0.4) -> np.ndarray:
        return np.clip(np.minimum((time - on) / fade, (off - time) / fade), 0.0, 1.0)

    stereo = np.zeros((n, 2))
    shore = np.clip(span(-1.0, 4.8) + span(15.6, 18.5), 0, 1)
    for side in range(2):
        noise = np.convolve(random.standard_normal(n), np.ones(40) / 40, mode="same")
        stereo[:, side] += 0.30 * noise * shore * (0.45 + 0.55 * np.sin(2 * np.pi * 0.27 * time + side) ** 2)
    for on, off, notes in ((0.0, 7.4, (110.0, 164.8, 261.6)), (7.0, 12.9, (98.0, 146.8, 233.1)), (12.5, 18.4, (87.3, 130.8, 207.7)), (18.1, 21.2, (110.0, 164.8, 246.9)), (20.8, 26.0, (130.8, 196.0, 329.6))):
        for index, pitch in enumerate(notes):
            tone = np.sin(2 * np.pi * pitch * time) + 0.25 * np.sin(2 * np.pi * pitch * 2.003 * time)
            stereo += (0.035 * tone * span(on, off, 0.6))[:, None] * np.array([1.0 - 0.2 * index, 0.6 + 0.2 * index])
    chimes = [(t, 0.05) for t in np.arange(6.5, 12.7, 0.34)] + [(t, 0.08) for t in np.arange(12.8, 15.6, 0.17)] + [(t, 0.07) for t in np.arange(19.0, 23.0, 0.22)]
    chimes += [(0.55, 0.0), (1.05, 0.0)]
    for start, gain in chimes:
        first = int(start * RATE)
        clock = np.arange(min(int(0.5 * RATE), n - first)) / RATE
        pitch = random.choice([1046.5, 1318.5, 1568.0, 1760.0, 2093.0])
        note = gain * np.sin(2 * np.pi * pitch * clock) * np.exp(-clock * 11) * np.minimum(1.0, clock / 0.004)
        stereo[first : first + len(clock)] += note[:, None] * random.uniform(0.4, 1.0, 2)
    # The two sweeps of the net.
    for start in (0.3, 0.75):
        swish = np.convolve(random.standard_normal(n), np.ones(12) / 12, mode="same")
        stereo += (0.35 * swish * np.where(span(start, start + 0.35, 0.17) > 0, span(start, start + 0.35, 0.17), 0))[:, None]
    stereo *= np.minimum(1.0, (SECONDS - time) / 0.4)[:, None]
    loud = np.convolve(np.abs(voice), np.ones(4800) / 4800, mode="same")
    stereo *= (1 - 0.55 * np.clip(loud / 0.04, 0, 1))[:, None]
    return stereo + (0.75 * voice / np.max(np.abs(voice)))[:, None]


def master(raw: Path, out: Path) -> None:
    """Gain to -14 LUFS from a measuring pass, with a limiter that keeps peaks under -1 dBTP."""
    heard = subprocess.run(["ffmpeg", "-hide_banner", "-i", raw, "-af", "ebur128", "-f", "null", "-"], capture_output=True, text=True, check=True).stderr
    gain = -13.6 - float(re.findall(r"I:\s+(-?[\d.]+) LUFS", heard)[-1])
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", raw, "-af", f"volume={gain:.2f}dB,alimiter=limit=0.74:attack=3:release=60:level=false", "-ar", str(RATE), out], check=True)


def encode(clip: Path, mix: Path, spoken: list[float]) -> None:
    """Lay the words over the shader's clip and write the video, both met as RGB under the BT.709 matrix."""
    decoder = subprocess.Popen(
        ["ffmpeg", "-v", "error", "-i", clip, "-vf", "scale=1080:1920:flags=lanczos:in_color_matrix=bt709,format=rgb24", "-f", "rawvideo", "-"],
        stdout=subprocess.PIPE,
    )
    MEDIA.mkdir(exist_ok=True)
    encoder = subprocess.Popen(
        ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "1080x1920", "-r", str(FPS), "-i", "-", "-i", mix,
         "-map", "0:v", "-map", "1:a", "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p",
         "-c:v", "libx264", "-preset", "slow", "-crf", "21", "-maxrate", "3500k", "-bufsize", "7000k",
         "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-c:a", "aac", "-b:a", "192k", "-t", str(SECONDS),
         "-movflags", "+faststart", MEDIA / "V81.mp4"],
        stdin=subprocess.PIPE,
    )
    assert decoder.stdout is not None and encoder.stdin is not None
    for index in range(int(SECONDS * FPS)):
        picture = Image.frombytes("RGB", (1080, 1920), decoder.stdout.read(1080 * 1920 * 3)).convert("RGBA")
        picture.alpha_composite(overlay(index / FPS, spoken))
        encoder.stdin.write(picture.convert("RGB").tobytes())
    encoder.stdin.close()
    if encoder.wait() or decoder.wait():
        raise SystemExit("ffmpeg failed")


def main() -> None:
    """Render stills for checking, or the whole film."""
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--still")
    parser.add_argument("--still-out", default="stills.jpg")
    parser.add_argument("--scale", default="0.75")
    parser.add_argument("--clip", help="a shader clip already rendered, to redo only words and sound")
    arguments = parser.parse_args()
    with tempfile.TemporaryDirectory() as folder:
        work = Path(folder)
        voice, spoken = speak(work)
        if arguments.still:
            times = [float(value) for value in arguments.still.split(",")]
            sheet = Image.new("RGB", (440 * min(len(times), 6) - 8, 776 * ((len(times) + 5) // 6) - 8), (110, 110, 110))
            for index, t in enumerate(times):
                subprocess.run(["node", SHADE, HERE / "v81.glsl", "--still", str(t), "--out", work / "s.png", "--scale", "0.4"], check=True, capture_output=True)
                frame = Image.open(work / "s.png").convert("RGBA").resize((1080, 1920), Image.Resampling.LANCZOS)
                frame.alpha_composite(overlay(t, spoken))
                sheet.paste(frame.convert("RGB").resize((432, 768), Image.Resampling.LANCZOS), (440 * (index % 6), 776 * (index // 6)))
            sheet.save(arguments.still_out, quality=90)
            return
        soundfile.write(work / "raw.wav", sound(voice), RATE, subtype="FLOAT")
        master(work / "raw.wav", work / "mix.wav")
        clip = Path(arguments.clip) if arguments.clip else work / "clip.mp4"
        if not arguments.clip:
            subprocess.run(["node", SHADE, HERE / "v81.glsl", "--seconds", str(SECONDS), "--out", clip, "--scale", arguments.scale], check=True)
        encode(clip, work / "mix.wav", spoken)


if __name__ == "__main__":
    main()
