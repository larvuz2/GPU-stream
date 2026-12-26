# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V27, "Neon rain, a taxi waits": build `taxi.cpp`, caption its frames, play its draft sound, and encode.

    python3 moody/sprint/work/05-film-maker/v27/make.py

17 s at 30 fps. The captions are drawn with V25's `pill`, from its `make.py`. The sound is rain and an idling
engine under a slow tune, with an event for everything the picture does: the arriving splash, two honks, each window's switch, a last
honk, the door, two barks, the taxi's door, and the drive off.
"""

import importlib.util
import subprocess
import tempfile
import wave
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "media" / "V27.mp4"
W, H, FPS, SECONDS, RATE = 1080, 1920, 30, 17, 48000
CAPTIONS = [(0.0, 3.6, "Who called a taxi", 290, 76), (0.0, 3.6, "at 3 a.m.?", 430, 92), (8.5, 10.2, "Oh.", 290, 96),
            (11.3, 12.8, "Step on it.", 290, 84), (13.4, 17.0, "Moody draws films", 280, 84), (13.8, 17.0, "in code", 430, 84),
            (14.2, 17.0, "Open moody.tools", 1390, 70)]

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
    noise = np.random.default_rng(27)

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
        return (np.sin(2 * np.pi * freq * t) + 0.3 * np.sin(4 * np.pi * freq * t)) * np.exp(-t * decay) * np.minimum(1, t / 0.008)

    whole = clock(SECONDS)
    put(0, soft(noise.uniform(-1, 1, len(whole)), 7), 0.16)
    for at in noise.uniform(0, SECONDS - 0.1, 420):
        put(at, note(noise.uniform(1800, 4200), 0.03, 160), 0.012)
    idle = np.sin(2 * np.pi * 46 * whole + 2.5 * np.sin(2 * np.pi * 11 * whole)) + 0.4 * np.sin(2 * np.pi * 92 * whole)
    put(0, idle * np.interp(whole, [0, 11.3, 12.6, 12.8, 17], [1, 1, 2.2, 1.1, 0.9]), 0.06)
    rev = clock(1.4)
    put(11.6, soft(2 * ((np.cumsum(55 + 75 * rev) / RATE) % 1) - 1, 40) * np.sin(np.pi * rev / 1.4), 0.3)
    for index, freq in enumerate([220.0, 261.63, 329.63, 293.66, 220.0, 196.0, 246.94, 329.63]):
        put(0.2 + index * 1.15, note(freq, 2.0, 2.2), 0.11)
    splash = clock(0.7)
    put(0.45, soft(noise.uniform(-1, 1, len(splash)), 4) * np.sin(np.pi * splash / 0.7) * np.exp(-splash * 3), 0.6)
    for at in (1.8, 3.3, 4.5, 5.4, 6.1):
        put(at, soft(noise.uniform(-1, 1, int(0.05 * RATE)), 3) * np.exp(-clock(0.05) * 90), 0.4)
        put(at, note(130, 0.12, 40), 0.25)
    for at in (0.9, 1.25, 6.35):
        put(at, (note(370, 0.25, 3) + note(466, 0.25, 3)) * np.minimum(1, (0.25 - clock(0.25)) / 0.03), 0.22)
    creak = clock(0.8)
    put(7.0, soft(np.sign(np.sin(2 * np.pi * np.cumsum(90 + 60 * creak + 25 * np.sin(31 * creak)) / RATE)), 24)
        * np.sin(np.pi * creak / 0.8), 0.09)
    for index, freq in enumerate((392.0, 493.88, 587.33, 783.99)):
        put(7.4 + index * 0.12, note(freq, 2.4, 1.8), 0.13)
    bark = clock(0.16)
    for at in (9.15, 9.42, 15.9):
        tone = np.cumsum(620 - 1900 * bark) / RATE
        put(at, soft(np.sin(2 * np.pi * tone) + 0.6 * np.sin(4 * np.pi * tone) + 0.7 * noise.uniform(-1, 1, len(bark)), 9)
            * np.sin(np.pi * bark / 0.16), 0.4)
    for step in np.arange(8.0, 10.4, 0.16):
        put(step, note(900, 0.04, 120), 0.08)
    put(10.95, note(75, 0.4, 14) + 0.5 * soft(noise.uniform(-1, 1, int(0.4 * RATE)), 30) * np.exp(-clock(0.4) * 20), 0.7)
    for index, freq in enumerate((523.25, 659.25, 783.99, 1046.5)):
        put(13.4 + index * 0.14, note(freq, 2.6, 1.6), 0.16)
    mix = mix[: SECONDS * RATE]
    mix *= np.minimum(1, (SECONDS - whole) / 0.1) * 0.8 / np.abs(mix).max()
    with wave.open(str(path), "wb") as file:
        file.setnchannels(1)
        file.setsampwidth(2)
        file.setframerate(RATE)
        file.writeframes((mix * 32767).astype("<i2").tobytes())


def main() -> None:
    """Compile the renderer and encode its captioned frames with the sound."""
    with tempfile.TemporaryDirectory() as work:
        binary, track = Path(work) / "taxi", Path(work) / "sound.wav"
        subprocess.run(["g++", "-O3", "-march=native", "-ffast-math", "-fopenmp", "-std=c++20", str(HERE / "taxi.cpp"), "-o",
                        str(binary)], check=True)
        score(track)
        renderer = subprocess.Popen([str(binary), "0", str(SECONDS * FPS), str(W)], stdout=subprocess.PIPE)
        encoder = subprocess.Popen(
            ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
             "-i", str(track), "-vf", "scale=out_color_matrix=bt709:out_range=tv", "-af", "loudnorm=I=-14:TP=-2:LRA=11",
             "-ar", str(RATE), "-c:v", "libx264", "-preset", "slow", "-crf", "21", "-maxrate", "4400k", "-bufsize", "8800k",
             "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
             "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", str(OUT)],
            stdin=subprocess.PIPE)
        for number in range(SECONDS * FPS):
            raw = renderer.stdout.read(W * H * 3)
            if len(raw) != W * H * 3:
                raise SystemExit(f"the renderer stopped at frame {number}")
            image = Image.frombytes("RGB", (W, H), raw).convert("RGBA")
            image.alpha_composite(caption(number / FPS))
            encoder.stdin.write(image.convert("RGB").tobytes())
        encoder.stdin.close()
        if encoder.wait() or renderer.wait():
            raise SystemExit("the render or the encode failed")
    print(f"{OUT} {OUT.stat().st_size / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
