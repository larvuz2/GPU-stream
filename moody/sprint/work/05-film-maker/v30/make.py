# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V30, "One more pancake": build `kitchen.cpp`, caption its poses, play its draft sound, and encode.

    python3 moody/sprint/work/05-film-maker/v30/make.py

18 s at 30 fps, posed at 12 as stop motion is. The captions are drawn with V25's `pill`, from its `make.py`. The
sound is a plucked tune with an event for everything the picture does: the pan's sizzle, every flip and landing,
the butter, the syrup, the long fall, and the mouse.
"""

import importlib.util
import subprocess
import tempfile
import wave
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "media" / "V30.mp4"
W, H, FPS, POSES, SECONDS, RATE = 1080, 1920, 30, 12, 18, 48000
CAPTIONS = [(0.0, 2.0, "Order up!", 290, 96), (9.6, 11.2, "One more!", 290, 96),
            (15.5, 18.0, "Moody draws films", 280, 84), (15.9, 18.0, "in code", 430, 84),
            (16.3, 18.0, "Open moody.tools", 1420, 70)]

_spec = importlib.util.spec_from_file_location("v25", HERE.parent / "v25" / "make.py")
v25 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(v25)


def caption(t: float) -> Image.Image:
    """The words over the frame at `t`, as a transparent layer."""
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer)
    for start, end, text, y, size in CAPTIONS:
        if start <= t < end:
            pop = int(20 * max(0.0, 1 - (t - start) / 0.2)) if start else 0
            last = text.startswith("Open")
            v25.pill(draw, text, y + pop, size, "#12101a" if last else "#fffaf0",
                     (255, 209, 102, 255) if last else (18, 16, 26, 225))
    return layer


def score(path: Path) -> None:
    """The draft sound, as 48 kHz mono."""
    mix = np.zeros((SECONDS + 3) * RATE)
    noise = np.random.default_rng(30)

    def clock(seconds: float) -> np.ndarray:
        return np.arange(int(seconds * RATE)) / RATE

    def put(at: float, sound: np.ndarray, gain: float) -> None:
        start = int(at * RATE)
        sound = sound[: len(mix) - start]
        mix[start : start + len(sound)] += sound * gain

    def soft(samples: np.ndarray, width: int) -> np.ndarray:
        return np.convolve(samples, np.ones(width) / width, "same")

    def note(freq: float, length: float, decay: float) -> np.ndarray:
        t = clock(length)
        return (np.sin(2 * np.pi * freq * t) + 0.3 * np.sin(4 * np.pi * freq * t)) * np.exp(-t * decay) * np.minimum(1, t / 0.005)

    def glide(start: float, end: float, length: float) -> np.ndarray:
        t = clock(length)
        return np.sin(2 * np.pi * np.cumsum(start + (end - start) * t / length) / RATE) * np.sin(np.pi * t / length)

    def whoosh(length: float) -> np.ndarray:
        t = clock(length)
        return soft(noise.uniform(-1, 1, len(t)), 30) * np.sin(np.pi * t / length) ** 2

    def slap(at: float, gain: float) -> None:
        t = clock(0.25)
        put(at, soft(noise.uniform(-1, 1, len(t)), 10) * np.exp(-t * 35) + note(95, 0.25, 18), gain)

    tune = [523.25, 659.25, 783.99, 659.25, 587.33, 698.46, 880.0, 698.46]
    for beat in range(int(SECONDS * 3)):
        at = beat / 3
        if 12.8 <= at < 15.3:
            continue
        put(at, note(tune[beat % 8], 0.4, 11), 0.11)
        if beat % 2 == 0:
            put(at, note([130.81, 146.83, 174.61, 196.0][(beat // 6) % 4], 0.5, 7), 0.16)
    hiss = clock(9.6)
    crackle = np.where(noise.uniform(0, 1, len(hiss)) > 0.9985, noise.uniform(-6, 6, len(hiss)), 0)
    put(0, soft(noise.uniform(-1, 1, len(hiss)) + crackle, 3) * np.interp(hiss, [0, 4.3, 5.2, 9.6], [1, 1, 0.35, 0.35]), 0.035)
    for at, length in ((0.0, 0.9), (2.0, 1.45), (4.3, 0.9), (10.4, 1.1)):
        put(at, whoosh(length), 0.9)
        put(at, glide(320, 900, min(length, 0.8)), 0.09)
    for at in (1.25, 3.45, 5.2):
        slap(at, 0.55)
    put(6.3, glide(500, 180, 0.18), 0.35)
    for at in np.arange(6.9, 9.3, 0.13):
        put(at, glide(260 + noise.uniform(0, 160), 420 + noise.uniform(0, 200), 0.11), 0.07)
    put(9.55, glide(200, 700, 0.3), 0.2)
    put(12.8, glide(1500, 260, 1.4), 0.2)
    slap(14.2, 1.0)
    put(14.2, note(58, 0.6, 7), 0.6)
    for at in np.arange(14.4, 14.95, 0.11):
        put(at, glide(260 + noise.uniform(0, 160), 420 + noise.uniform(0, 200), 0.11), 0.09)
    put(15.15, glide(500, 180, 0.18), 0.35)
    for index, freq in enumerate((196.0, 207.65, 220.0)):  # someone stirs under there
        put(14.55 + index * 0.27, note(freq, 0.5, 5), 0.3)
    for at in (15.35, 15.5):
        put(at, glide(1900, 2700, 0.1), 0.2)
    put(16.2, glide(900, 1400, 0.25), 0.2)
    for index, freq in enumerate((523.25, 659.25, 783.99, 1046.5)):
        put(16.3 + index * 0.13, note(freq, 1.7, 2.2), 0.15)
    mix = mix[: SECONDS * RATE]
    mix *= np.minimum(1, (SECONDS - clock(SECONDS)) / 0.15) * 0.8 / np.abs(mix).max()
    with wave.open(str(path), "wb") as file:
        file.setnchannels(1)
        file.setsampwidth(2)
        file.setframerate(RATE)
        file.writeframes((mix * 32767).astype("<i2").tobytes())


def main() -> None:
    """Compile the renderer and encode its captioned poses with the sound."""
    with tempfile.TemporaryDirectory() as work:
        binary, track = Path(work) / "kitchen", Path(work) / "sound.wav"
        subprocess.run(["g++", "-O3", "-march=native", "-ffast-math", "-fopenmp", "-std=c++20", str(HERE / "kitchen.cpp"), "-o",
                        str(binary)], check=True)
        score(track)
        renderer = subprocess.Popen([str(binary), "0", str(SECONDS * POSES), str(W)], stdout=subprocess.PIPE)
        encoder = subprocess.Popen(
            ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
             "-i", str(track), "-vf", "scale=out_color_matrix=bt709:out_range=tv", "-af", "loudnorm=I=-13:TP=-2:LRA=11",
             "-ar", str(RATE), "-c:v", "libx264", "-preset", "slow", "-crf", "20", "-maxrate", "4400k", "-bufsize", "8800k",
             "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
             "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", str(OUT)],
            stdin=subprocess.PIPE)
        pose, image = -1, None
        for number in range(SECONDS * FPS):
            if number * POSES // FPS != pose:
                pose = number * POSES // FPS
                raw = renderer.stdout.read(W * H * 3)
                if len(raw) != W * H * 3:
                    raise SystemExit(f"the renderer stopped at pose {pose}")
                image = Image.frombytes("RGB", (W, H), raw).convert("RGBA")
            framed = image.copy()
            framed.alpha_composite(caption(number / FPS))
            encoder.stdin.write(framed.convert("RGB").tobytes())
        encoder.stdin.close()
        if encoder.wait() or renderer.wait():
            raise SystemExit("the render or the encode failed")
    print(f"{OUT} {OUT.stat().st_size / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
