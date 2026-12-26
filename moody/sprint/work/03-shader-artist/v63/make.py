# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Render V63: the shader, its measures, captions, and a draft sound.

    /opt/moody-tools/bin/python moody/sprint/work/03-shader-artist/v63/make.py [--clip c.mp4] [--scale 0.8]
    /opt/moody-tools/bin/python moody/sprint/work/03-shader-artist/v63/make.py --still 0,6,16 --still-out s.jpg

The voice is spoken by the Scout's `read_aloud.py`, taken from that seat's branch, one line at a time so
that each starts when its picture is on screen. The times in `LINES` follow `v63.glsl`.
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
READER = "origin/claude/sprint-12-scout:moody/sprint/work/12-scout/tools/read_aloud.py"
FPS, SECONDS, RATE = 30, 27.0, 48000
TEXT_X = 515
WHITE, LIME, PALE = (255, 255, 255), (198, 255, 61), (185, 200, 230)
# The shader's zoom: when it goes in and ends, when the town cuts in, and its last scale in pixels a meter.
ZOOM_AT, ZOOM_END, TOWN, S_END, ENTER = 11.6, 14.4, 18.6, 34.0, 12.0
# When each line starts, what is said, and the caption, with `|` between its rows.
LINES = (
    (0.1, "Saturn's rings are about two hundred and eighty thousand kilometers wide.", "Saturn's rings: about|280,000 kilometers wide"),
    (4.9, "That is twenty-two Earths, side by side.", "that is 22 Earths,|side by side"),
    (7.6, "Now look at them from the edge.", "now look at them|from the edge"),
    (10.1, "They all but vanish.", "they all but vanish"),
    (12.1, "Come closer.", "come closer"),
    (14.3, "In most places, they are about ten meters thick.", "in most places,|about 10 meters thick"),
    (18.75, "Make a model as thin as a sheet of paper,", "make a model as thin|as a sheet of paper,"),
    (21.6, "and it has to be almost three kilometers wide.", "and it has to be almost|3 kilometers wide"),
    (24.9, "Open moody dot tools.", ""),
)


def font(name: str, size: int) -> ImageFont.FreeTypeFont:
    """The installed font that fontconfig gives for `name`."""
    path = subprocess.run(["fc-match", "-f", "%{file}", name], capture_output=True, text=True, check=True).stdout
    return ImageFont.truetype(path, size)


NUMBER, SMALL = font("IBM Plex Mono:semibold", 92), font("IBM Plex Mono:semibold", 44)
CAPTION, ADDRESS, BIG = font("Archivo Black", 58), font("Archivo Black", 76), font("Archivo Black", 120)


def ramp(t: float, on: float, off: float, fade: float = 0.2) -> float:
    """Opacity of something shown from `on` to `off` seconds."""
    return max(0.0, min(1.0, (t - on) / fade, (off - t) / fade))


def zoom_scale(t: float) -> float:
    """Frame pixels a meter at `t` of the zoom; the same curve as the shader's camera and `sectionScale`."""
    start = 224.0 * ENTER / (60268.0 * 1000.0)
    u = min(max((t - ZOOM_AT - 1.3) / (ZOOM_END - ZOOM_AT - 1.3), 0.0), 1.0)
    u = u * u * (3 - 2 * u)
    scale = math.exp((1 - u) * math.log(start) + u * math.log(S_END))
    if t < ZOOM_AT + 1.3:
        scale = 224.0 * math.exp(min(max((t - ZOOM_AT) / 1.3, 0.0), 1.0) * math.log(ENTER)) / (60268.0 * 1000.0)
    return scale


def measure(meters: float) -> str:
    """A length in words, to two figures."""
    value, unit = (meters / 1000.0, "km") if meters >= 1000 else (meters, "m")
    digits = max(int(math.floor(math.log10(value))) - 1, 0)
    return f"{round(value, -digits):,.0f} {unit}"


def overlay(t: float, spoken: list[float]) -> Image.Image:
    """The measures and captions of the frame at `t`, on a clear ground."""
    picture = Image.new("RGBA", (1080, 1920), (0, 0, 0, 0))

    def word(x: float, y: float, text: str, face: ImageFont.FreeTypeFont, color: tuple[int, int, int], alpha: float) -> None:
        if alpha <= 0:
            return
        sheet = Image.new("RGBA", picture.size, (0, 0, 0, 0))
        ImageDraw.Draw(sheet).text((x, y), text, font=face, fill=color, anchor="mm", stroke_width=5, stroke_fill=(3, 5, 12))
        if alpha < 1:
            sheet.putalpha(sheet.getchannel("A").point(lambda value: int(value * alpha)))
        picture.alpha_composite(sheet)

    word(TEXT_X, 330, "280,000 km", NUMBER, WHITE, ramp(t, -1.0, 7.3, 0.3))
    word(TEXT_X, 405, "from edge to edge", SMALL, PALE, ramp(t, -1.0, 4.7, 0.3))
    word(TEXT_X, 405, "= 22 Earths", SMALL, LIME, ramp(t, 6.2, 7.3, 0.2))
    word(TEXT_X, 330, "edge on", NUMBER, WHITE, ramp(t, 10.2, ZOOM_AT + 0.1, 0.3))

    zooming = ramp(t, ZOOM_AT + 0.3, TOWN, 0.01 if t > 18 else 0.3)
    word(TEXT_X, 290, "this picture is", SMALL, PALE, zooming)
    word(TEXT_X, 370, f"{measure(1080.0 / zoom_scale(t))} wide", NUMBER, WHITE, zooming)

    # A scale bar that stretches with the zoom and gives way to one a tenth as long.
    bar = ramp(t, ZOOM_AT + 1.3, ZOOM_END - 0.1, 0.2)
    if bar > 0:
        scale = zoom_scale(t)
        step = 10.0 ** math.floor(math.log10(860.0 / scale))
        half = step * scale / 2
        draw = ImageDraw.Draw(picture)
        color = (*LIME, int(255 * bar))
        draw.line((540 - half, 1070, 540 + half, 1070), fill=color, width=10)
        for x in (540 - half, 540 + half):
            draw.line((x, 1040, x, 1100), fill=color, width=10)
        word(540, 1165, f"{step / 1000:,.0f} km" if step >= 1000 else f"{step:,.0f} m", ADDRESS, LIME, bar)

    # The slab's thickness, marked: 10 m is 340 px at the zoom's end and grows with the camera's last drift.
    mark = ramp(t, ZOOM_END - 0.1, TOWN, 0.01 if t > 18 else 0.3)
    if mark > 0:
        half = 5.0 * S_END * (1 + 0.025 * max(t - ZOOM_END, 0.0))
        draw = ImageDraw.Draw(picture)
        for y in (860 - half, 860 + half):
            draw.line((90, y, 170, y), fill=(*LIME, int(255 * mark)), width=8)
        draw.line((130, 860 - half, 130, 860 + half), fill=(*LIME, int(255 * mark)), width=8)
        word(235, 860 - half - 62, "10 m", ADDRESS, LIME, mark)
        word(TEXT_X, 450, "thickness: NASA", SMALL, PALE, mark)
        word(715, 860 + half + 55, "a 3-story house", SMALL, WHITE, mark)

    word(TEXT_X, 300, "paper: 0.1 mm", NUMBER, WHITE, ramp(t, TOWN, 22.0, 0.01 if t < 19 else 0.3))
    word(TEXT_X, 385, "the rings, shrunk to match", SMALL, PALE, ramp(t, TOWN, 22.0, 0.01 if t < 19 else 0.3))
    wide = ramp(t, 22.3, 99.0, 0.3)
    word(TEXT_X, 300, "2.8 km", BIG, LIME, wide)
    # Beside the walker, at the shader's own pace.
    at = 40.0 + 1000.0 * min(max((t - 22.3) / 4.6, 0.0), 1.0)
    word(min(max(at, 420.0), 660.0), 920, "35 minutes on foot", CAPTION, WHITE, ramp(t, 23.0, 99.0, 0.3))
    # The two landmarks, where the shader's last framing puts them.
    word(423, 690, "stadium", SMALL, WHITE, ramp(t, 22.4, 99.0, 0.3))
    word(618, 1097, "park", SMALL, WHITE, ramp(t, 22.4, 99.0, 0.3))

    for index, (start, _, caption) in enumerate(LINES):
        if not caption:
            continue
        rows = caption.split("|")
        following = LINES[index + 1][0] if index + 1 < len(LINES) else SECONDS
        off = min(spoken[index] + 0.5, following - 0.05)
        for row, text in enumerate(rows):
            word(TEXT_X, 1462 - 36 * (len(rows) - 1) + 72 * row, text, CAPTION, WHITE, ramp(t, start - 0.1 if index else -1.0, off, 0.1))
    word(TEXT_X, 1420, "Drawn in code.", CAPTION, WHITE, ramp(t, 24.8, 99.0))
    word(TEXT_X, 1505, "open moody.tools", ADDRESS, LIME, ramp(t, 24.95, 99.0))
    return picture


def speak(work: Path) -> tuple[np.ndarray, list[float]]:
    """The voice track, and when each line of it ends."""
    reader = subprocess.run(["git", "-C", ROOT, "show", READER], capture_output=True, check=True).stdout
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
    """The draft sound: the voice over a wide chord, a tick for each Earth, a falling tone, and the walker's steps."""
    n = len(voice)
    time = np.arange(n) / RATE
    random = np.random.default_rng(63)
    pad = sum(a * np.sin(2 * np.pi * f * time + k) for k, (f, a) in enumerate(((55.0, 0.11), (110.3, 0.05), (164.8, 0.04), (220.6, 0.022), (329.0, 0.012))))
    # The chord thins as the rings turn edge on, and comes back warmer over the town.
    pad *= np.interp(time, (0, 7.0, 10.6, 11.6, TOWN, TOWN + 0.3, SECONDS), (1.0, 1.0, 0.3, 0.3, 0.4, 0.9, 1.0))
    stereo = np.stack((pad, pad), axis=1)

    def add(at: float, wave: np.ndarray, pan: float = 0.5) -> None:
        first = int(at * RATE)
        wave = wave[: n - first]
        stereo[first : first + len(wave)] += wave[:, None] * np.array((2 - 2 * pan, 2 * pan))

    def bell(pitch: float, loud: float, decay: float) -> np.ndarray:
        local = np.arange(int(1.6 * RATE)) / RATE
        return loud * np.sin(2 * np.pi * pitch * local) * np.exp(-local * decay) * np.minimum(local / 0.005, 1)

    add(0.02, bell(440.0, 0.16, 2.2))
    add(0.02, bell(659.3, 0.10, 2.2))
    for k in range(22):
        add(4.75 + k / 15.0, bell(523.3 * 2 ** (k / 24), 0.06, 14.0), 0.2 + 0.6 * k / 21)
    length = int((ZOOM_END - ZOOM_AT) * RATE)
    local = np.arange(length) / RATE
    phase = 2 * np.pi * np.cumsum(880.0 * 2 ** (-local / 1.4)) / RATE
    noise = np.convolve(random.standard_normal(length), np.ones(30) / 30, mode="same")
    swell = np.sin(np.pi * local / local[-1]) ** 0.7
    add(ZOOM_AT, (0.07 * np.sin(phase) + 0.5 * noise) * swell)
    add(ZOOM_END, bell(98.0, 0.3, 3.0))
    add(TOWN, bell(587.3, 0.14, 3.0))
    for k in range(10):
        add(22.3 + k * 0.33, bell(392.0 if k % 2 else 440.0, 0.07, 18.0), 0.2 + 0.6 * k / 9)
    for f in (220.0, 277.2, 329.6):
        add(24.9, bell(f * 2, 0.07, 1.6))
    loud = np.convolve(np.abs(voice), np.ones(4800) / 4800, mode="same")
    stereo *= (1 - 0.55 * np.clip(loud / 0.04, 0, 1))[:, None]
    stereo += (0.75 * voice / np.max(np.abs(voice)))[:, None]
    return stereo * np.minimum(1.0, (SECONDS - time) / 0.4)[:, None]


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
         "-c:v", "libx264", "-preset", "slow", "-crf", "21", "-maxrate", "3200k", "-bufsize", "6400k",
         "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-c:a", "aac", "-b:a", "192k", "-t", str(SECONDS),
         "-movflags", "+faststart", MEDIA / "V63.mp4"],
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
    parser.add_argument("--scale", default="0.8")
    parser.add_argument("--clip", help="a shader clip already rendered, to redo only words and sound")
    arguments = parser.parse_args()
    with tempfile.TemporaryDirectory() as folder:
        work = Path(folder)
        voice, spoken = speak(work)
        if arguments.still:
            times = [float(value) for value in arguments.still.split(",")]
            sheet = Image.new("RGB", (440 * min(len(times), 6) - 8, 776 * ((len(times) + 5) // 6) - 8), (110, 110, 110))
            for index, t in enumerate(times):
                subprocess.run(["node", SHADE, HERE / "v63.glsl", "--still", str(t), "--out", work / "s.png", "--scale", "0.4"], check=True, capture_output=True)
                frame = Image.open(work / "s.png").convert("RGBA").resize((1080, 1920), Image.Resampling.LANCZOS)
                frame.alpha_composite(overlay(t, spoken))
                sheet.paste(frame.convert("RGB").resize((432, 768), Image.Resampling.LANCZOS), (440 * (index % 6), 776 * (index // 6)))
            sheet.save(arguments.still_out, quality=90)
            return
        soundfile.write(work / "raw.wav", sound(voice), RATE, subtype="FLOAT")
        master(work / "raw.wav", work / "mix.wav")
        clip = Path(arguments.clip) if arguments.clip else work / "clip.mp4"
        if not arguments.clip:
            subprocess.run(["node", SHADE, HERE / "v63.glsl", "--seconds", str(SECONDS), "--out", clip, "--scale", arguments.scale], check=True)
        encode(clip, work / "mix.wav", spoken)


if __name__ == "__main__":
    main()
