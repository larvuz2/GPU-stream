# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V28: put `render.py`'s tiles on its plate, move `camera.py`'s camera, caption, sound, and encode.

    /opt/moody-tools/bin/python make.py DIR

`DIR` is what `render.py DIR` wrote (all 660 frames: about 35 minutes in four
processes on 4 cores). The sound is made from the simulation itself: each knock,
chime, and clink is a sudden change in a marble's velocity, at the frame it
happened, and the rolling is as loud as the marbles are fast.
"""

import argparse
import json
import subprocess
import tempfile
import wave
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

import camera

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "media" / "V28.mp4"
FPS, FRAMES, RATE = 30, 660, 48000
SCALE, WIDTH, HEIGHT = 1.5, 2025, 3600
UNIT, MIDDLE = camera.UNIT, camera.MIDDLE
DISPLAY = "/usr/share/fonts/truetype/archivo-black/ArchivoBlack-Regular.ttf"
CAPTIONS = [(0.0, 3.3, "REAL PHYSICS IN BLENDER", 1370), (4.5, 8.5, "Every bounce is simulated", 290),
            (9.5, 13.5, "Built by a script", 290), (14.5, 17.8, "The gold one is last", 290),
            (19.0, 22.0, "Moody runs real Blender", 290)]
def feather(size: tuple[int, int], box: list) -> Image.Image:
    """A tile's mask, fading over its outer pixels except on the plate's own edge."""
    width, height = size
    edge = 14
    x = np.minimum(1.0, np.minimum(np.arange(width) if box[0] > 0 else np.full(width, edge),
                                   np.arange(width)[::-1] if box[2] < WIDTH else np.full(width, edge)) / edge)
    y = np.minimum(1.0, np.minimum(np.arange(height) if box[1] > 0 else np.full(height, edge),
                                   np.arange(height)[::-1] if box[3] < HEIGHT else np.full(height, edge)) / edge)
    return Image.fromarray((np.outer(y, x) * 255).astype(np.uint8))


def events(frames: list) -> tuple[list, np.ndarray]:
    """Every impact as (seconds, marble, strength, x, z), and the marbles' rolling speed per frame."""
    hits, roll = [], np.zeros(FRAMES)
    for number in range(5):
        p = np.array([f["marbles"][number] for f in frames])
        v = np.diff(p, axis=0) * FPS
        dv = np.diff(v, axis=0)
        dv[:, 2] += 9.81 / FPS
        strength = np.linalg.norm(dv, axis=1)
        moved = np.linalg.norm(v[1:], axis=1)
        released = int(np.argmax(v[:, 0] > 0.05))
        last = -9
        for i in range(released + 3, len(strength)):
            if strength[i] > 0.55 and i - last > 3:
                hits.append(((i + 1) / FPS, number, float(strength[i]), float(p[i + 1, 0]), float(p[i + 1, 2])))
                last = i
            if strength[i] < 0.35:
                roll[i + 1] += min(4.0, moved[i])
    return sorted(hits), roll


def caption(image: Image.Image, t: float) -> None:
    """Write the words of `t` on the frame."""
    draw = ImageDraw.Draw(image, "RGBA")
    for start, end, text, y in CAPTIONS:
        if start <= t < end:
            size = 66
            font = ImageFont.truetype(DISPLAY, size)
            while font.getlength(text) > 790:
                size -= 2
                font = ImageFont.truetype(DISPLAY, size)
            half = font.getlength(text) / 2
            lift = int(20 * max(0.0, 1 - (t - start) / 0.2)) if start else 0
            draw.rounded_rectangle((515 - half - 32, y + lift, 515 + half + 32, y + lift + size + 48), 30, fill=(14, 20, 28, 232))
            draw.text((515, y + lift + 24 + size / 2), text, font=font, fill="#fff6e6", anchor="mm")


def sound(path: Path, hits: list, roll: np.ndarray) -> None:
    """Knocks on wood, chimes on the walls' brass, clinks in the jar, the rolling, and a soft bed."""
    seconds = FRAMES / FPS
    mix = np.zeros(int(seconds * RATE) + RATE * 2)
    noise = np.random.default_rng(28)

    def clock(length: float) -> np.ndarray:
        return np.arange(int(length * RATE)) / RATE

    def put(at: float, samples: np.ndarray, gain: float) -> None:
        start = int(at * RATE)
        samples = samples[: len(mix) - start]
        mix[start : start + len(samples)] += samples * gain

    def bell(freq: float, length: float, decay: float) -> np.ndarray:
        t = clock(length)
        tone = sum(a * np.sin(2 * np.pi * freq * m * t) * np.exp(-t * decay * d) for m, a, d in ((1, 1.0, 1), (2.76, 0.4, 2.2), (5.4, 0.18, 4)))
        return tone * np.minimum(1, t / 0.002)

    scale = [261.63, 293.66, 329.63, 392.0, 440.0, 523.25, 587.33, 659.25, 783.99, 880.0, 1046.5]
    for at, _, strength, x, z in hits:
        gain = min(1.0, strength / 4)
        note = scale[int(np.clip(z - 0.4, 0, 10))]
        if z < 1.9:
            put(at, bell(note * 4, 0.5, 14), 0.16 * gain + 0.03)
        elif abs(x) > 2.2:
            put(at, bell(note * 2, 1.4, 4), 0.3 * gain + 0.1)
        else:
            t = clock(0.25)
            put(at, bell(note, 0.25, 22) + noise.uniform(-0.5, 0.5, len(t)) * np.exp(-t * 180), 0.32 * gain + 0.08)
    level = np.interp(clock(seconds), np.arange(FRAMES) / FPS, roll)
    rumble = np.convolve(noise.uniform(-1, 1, len(level)), np.ones(60) / 60, "same")
    mix[: len(level)] += rumble * np.minimum(level, 8) * 0.09
    for bar in range(11):
        chord = [(130.81, 196.0, 329.63), (110.0, 164.81, 261.63), (87.31, 174.61, 220.0), (98.0, 146.83, 246.94)][bar % 4]
        t = clock(2.4)
        envelope = np.minimum(1, t / 0.4) * np.minimum(1, (2.4 - t) / 0.4)
        put(bar * 2, sum(np.sin(2 * np.pi * f * t) + 0.2 * np.sin(4 * np.pi * f * t) for f in chord) * envelope, 0.035)
    for index, freq in enumerate((523.25, 659.25, 783.99, 1046.5, 1318.5)):
        put(18.6 + index * 0.11, bell(freq, 3.0, 1.6), 0.2)
    mix = mix[: int(seconds * RATE)]
    mix *= np.minimum(1, (seconds - clock(seconds)) / 0.15) * 0.8 / np.abs(mix).max()
    with wave.open(str(path), "wb") as file:
        file.setnchannels(1)
        file.setsampwidth(2)
        file.setframerate(RATE)
        file.writeframes((mix * 32767).astype(np.int16).tobytes())


def main() -> None:
    """Compose every frame into the encoder, with the sound beside it."""
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("dir")
    args = parser.parse_args()
    source = Path(args.dir)
    frames = json.loads((source / "run.json").read_text())["frames"]
    plate = Image.open(source / "plate.png").convert("RGB")
    hits, roll = events(frames)
    views = camera.path([f["marbles"] for f in frames])
    glow = Image.new("L", (135, 225), 0)
    ImageDraw.Draw(glow).ellipse((45, 45, 90, 180), fill=255)
    glow = glow.filter(ImageFilter.GaussianBlur(24))
    OUT.parent.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as work:
        track = Path(work) / "sound.wav"
        sound(track, hits, roll)
        encoder = subprocess.Popen(
            ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "1080x1920", "-r", str(FPS), "-i", "-",
             "-i", str(track), "-af", "volume=8.5dB,alimiter=limit=0.74:level=false:attack=3:release=60", "-ar", str(RATE), "-c:v", "libx264", "-preset", "slow",
             "-crf", "20", "-maxrate", "3800k", "-bufsize", "7600k", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k",
             "-shortest", "-movflags", "+faststart", str(OUT)],
            stdin=subprocess.PIPE)
        for number, frame in enumerate(frames):
            t = number / FPS
            image = plate.copy()
            for index, box in enumerate(frame["tiles"]):
                tile = Image.open(source / "tiles" / f"{number + 1:04d}_{index}.png").convert("RGB")
                image.paste(tile, (box[0], box[1]), feather(tile.size, box))
            for at, _, strength, x, z in hits:
                age = t - at
                if 0 <= age < 0.45 and abs(x) > 2.2 and z > 1.9:
                    mask = glow.point([int(v * (1 - age / 0.45) * min(1.0, 0.4 + strength / 4)) for v in range(256)])
                    at_x = int((675 + np.sign(x) * 2.54 * UNIT) * SCALE) - 67
                    at_y = int((1200 - (z - MIDDLE) * UNIT) * SCALE) - 112
                    image.paste((255, 214, 130), (at_x, at_y), mask)
            box = tuple(v * SCALE for v in views[number])
            view = image.resize((1080, 1920), Image.Resampling.LANCZOS, box=box)
            caption(view, t)
            encoder.stdin.write(view.tobytes())
        encoder.stdin.close()
        if encoder.wait():
            raise SystemExit("ffmpeg failed")
    print(f"{OUT} {OUT.stat().st_size / 1e6:.1f} MB, {len(hits)} impacts")


if __name__ == "__main__":
    main()
