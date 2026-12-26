# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V26: render `room.py`, caption it, play its draft sound, and encode.

    /opt/moody-tools/bin/python moody/sprint/work/05-film-maker/v26/make.py [--frames DIR]

`--frames` takes a folder of frames already rendered instead of rendering them (about 30 minutes on 4 cores).
The film is animated at 15 frames a second, rendered at 810x1440, and delivered at 1080x1920 and 30.
"""

import argparse
import subprocess
import sys
import tempfile
import wave
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "media" / "V26.mp4"
W, H, FPS, SECONDS = 1080, 1920, 15, 17
OPENING, PLAN, SETTLED = 0.8, 0.5, 16.1
DISPLAY = "/usr/share/fonts/truetype/archivo-black/ArchivoBlack-Regular.ttf"
CAPTIONS = [(0.0, 1.9, "A ROOM\nFROM A SCRIPT"), (1.9, 2.7, "The floor"), (2.7, 5.1, "The walls"), (5.1, 8.1, "The furniture"),
            (8.1, 11.5, "Every book"), (11.5, 13.7, "Then evening")]


def drawn_as(frame: int) -> int:
    """`room.drawn_as`, repeated because importing `room` would need Blender."""
    if frame < round(OPENING * FPS):
        return frame + round(14.2 * FPS)
    return min(frame, round(SETTLED * FPS))


def pill(draw: ImageDraw.ImageDraw, text: str, y: int, size: int, fill: str, back: tuple[int, int, int, int]) -> None:
    """One centered line on a rounded plate, shrunk until it keeps inside the side margins."""
    font = ImageFont.truetype(DISPLAY, size)
    while font.getlength(text) > 780:
        size -= 4
        font = ImageFont.truetype(DISPLAY, size)
    half = font.getlength(text) / 2
    draw.rounded_rectangle((515 - half - 34, y, 515 + half + 34, y + size + 48), 30, fill=back)
    draw.text((515, y + 24 + size / 2), text, font=font, fill=fill, anchor="mm")


def caption(image: Image.Image, t: float) -> Image.Image:
    """The frame at `t` with its words."""
    layer = Image.new("RGBA", image.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer)
    dark = (18, 16, 26, 225)
    for start, end, text in CAPTIONS:
        if start <= t < end:
            pop = int(22 * max(0.0, 1 - (t - start) / 0.2)) if start else 0
            for line, words in enumerate(text.split("\n")):
                pill(draw, words, (262 if "\n" in text else 300) + pop + line * 140, 80 if "\n" in text else 78, "#fffaf0", dark)
    if t >= 13.7:
        pill(draw, "Built in Blender", 290, 84, "#fffaf0", dark)
        if t >= 14.2:
            pill(draw, "with Moody", 448, 84, "#fffaf0", dark)
        if t >= 14.8:
            pill(draw, "Open moody.tools", 1400, 70, "#12101a", (255, 209, 102, 255))
    image = image.convert("RGBA")
    image.alpha_composite(layer)
    return image.convert("RGB")


def sound(path: Path) -> None:
    """A soft two-chord bed, a knock for every arrival, the lamp's click, and evening crickets."""
    rate = 48000
    mix = np.zeros(SECONDS * rate + rate)
    noise = np.random.default_rng(26)

    def clock(seconds: float) -> np.ndarray:
        return np.arange(int(seconds * rate)) / rate

    def put(at: float, wave_: np.ndarray, gain: float) -> None:
        start = int(at * rate)
        wave_ = wave_[: len(mix) - start]
        mix[start : start + len(wave_)] += wave_ * gain

    def film(at: float) -> float:
        """Film time of the build's clock time `at`, the inverse of `room.script_time`."""
        return OPENING + at / 1.8 * PLAN if at < 2.2 else at - 0.9

    def mallet(freq: float) -> np.ndarray:
        t = clock(0.7)
        return np.minimum(1, t / 0.003) * (np.sin(2 * np.pi * freq * t) * np.exp(-t * 8) + 0.35 * np.sin(8 * np.pi * freq * t) * np.exp(-t * 30))

    for bar in range((SECONDS + 1) // 2):
        chord = [(130.81, 196.0, 329.63), (110.0, 164.81, 261.63), (87.31, 174.61, 220.0), (98.0, 146.83, 246.94)][bar % 4]
        t = clock(2.4)
        envelope = np.minimum(1, t / 0.4) * np.minimum(1, (2.4 - t) / 0.4)
        put(bar * 2, sum(np.sin(2 * np.pi * f * t) + 0.2 * np.sin(4 * np.pi * f * t) for f in chord) * envelope, 0.05)
    for beat in range(SECONDS * 2):
        put(beat / 2, mallet([523.25, 659.25, 783.99, 659.25][beat % 4]), 0.07)
    scale = [261.63, 293.66, 329.63, 392.0, 440.0, 523.25, 587.33, 659.25, 783.99, 880.0]
    arrivals = [0.1 + 0.11 * i for i in range(15)]  # the plan's lines
    arrivals += [2.3 + 0.09 * i for i in range(14)]  # floor rows
    arrivals += [3.9, 4.3, 4.6, 4.8, 5.3, 6.3, 6.5, 6.95, 7.2, 7.4, 7.6, 7.85, 8.05, 8.4, 8.6, 8.9, 9.1, 9.3]
    arrivals += [10.95 + 0.11 * i for i in range(8)] + [11.7, 11.9, 12.4, 12.6]
    for index, at in enumerate(arrivals):
        put(film(at), mallet(scale[index % len(scale)]), 0.16)
    for book in range(42):
        put(film(9.85 + book * 0.045), mallet(scale[book % len(scale)] * 2), 0.06)
    for cut in (OPENING, 1.9, 2.7, 5.1, 8.1, 11.5):
        t = clock(0.4)
        put(cut - 0.4, np.convolve(noise.uniform(-1, 1, len(t)), np.ones(12) / 12, "same") * (t / 0.4) ** 3, 0.25)
    t = clock(0.08)
    put(film(13.2), noise.uniform(-1, 1, len(t)) * np.exp(-t * 90), 0.45)
    for chirp in range(16):
        t = clock(0.14)
        put(film(13.6) + chirp * 0.27, np.sin(2 * np.pi * 4300 * t) * np.sin(2 * np.pi * 38 * t) ** 2 * np.sin(np.pi * t / 0.14), 0.035)
    for chirp in range(3):  # the opening is already evening
        t = clock(0.14)
        put(chirp * 0.27, np.sin(2 * np.pi * 4300 * t) * np.sin(2 * np.pi * 38 * t) ** 2 * np.sin(np.pi * t / 0.14), 0.05)
    mix = mix[: SECONDS * rate]
    mix *= np.minimum(1, (SECONDS - clock(SECONDS)) / 0.3) * 0.8 / np.abs(mix).max()
    with wave.open(str(path), "wb") as file:
        file.setnchannels(1)
        file.setsampwidth(2)
        file.setframerate(rate)
        file.writeframes((mix * 32767).astype("<i2").tobytes())


def main() -> None:
    """Render if asked to, then compose and encode."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--frames")
    arguments = parser.parse_args()
    work = Path(tempfile.gettempdir()) / "v26"
    work.mkdir(exist_ok=True)
    frames = Path(arguments.frames) if arguments.frames else work
    if not arguments.frames:
        subprocess.run([sys.executable, str(HERE / "room.py"), str(frames), "--samples", "12"], check=True)
    score = work / "score.wav"
    sound(score)
    OUT.parent.mkdir(exist_ok=True)
    encoder = subprocess.Popen(
        ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
         "-i", str(score), "-vf", "fps=30,scale=out_color_matrix=bt709:out_range=tv", "-c:v", "libx264", "-preset", "slow", "-crf", "19",
         "-maxrate", "4500k", "-bufsize", "9000k", "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709",
         "-color_trc", "bt709", "-af", "loudnorm=I=-14:TP=-1.5:LRA=11,volume=1.4dB,alimiter=limit=0.75:level=false:attack=1", "-ar", "48000", "-c:a", "aac", "-b:a", "192k",
         "-movflags", "+faststart", str(OUT)],
        stdin=subprocess.PIPE,
    )
    assert encoder.stdin
    for index in range(FPS * SECONDS):
        with Image.open(frames / f"f{drawn_as(index):04d}.png") as image:
            zoom = 1 + 0.12 * max(0.0, 1 - index / FPS / OPENING)
            edge_x, edge_y = image.width * (1 - 1 / zoom) / 2, image.height * (1 - 1 / zoom) / 2
            full = image.convert("RGB").resize(
                (W, H), Image.Resampling.LANCZOS, box=(edge_x, edge_y, image.width - edge_x, image.height - edge_y))
        encoder.stdin.write(caption(full, index / FPS).tobytes())
    encoder.stdin.close()
    if encoder.wait():
        raise RuntimeError("ffmpeg failed")
    print(OUT)


if __name__ == "__main__":
    main()
