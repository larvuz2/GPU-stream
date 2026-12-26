# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V71, "The portrait that wanted the cake": build `portrait.cpp`, caption its frames, make its draft sound, and encode.

    /opt/moody-tools/bin/python moody/sprint/work/05-film-maker/v71/make.py [--stills 0,4,8]

21 s at 30 fps, 1080x1920. `portrait.cpp` draws the frames in one process each, as many at once as there are cores. `--stills` writes
`v71-stills.jpg` of those moments, captioned, into the temporary directory instead of the film. The sound is
synthesized here, on the picture's moments. The captions are drawn with V25's `pill`, from its `make.py`.
"""
import argparse
import importlib.util
import os
import subprocess
import tempfile
import wave
from collections import deque
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "media" / "V71.mp4"
W, H, FPS, SECONDS, RATE = 1080, 1920, 30, 21.0, 48000
CAPTIONS = [(18.9, SECONDS, "Moody draws films in code", 252, 62), (19.4, SECONDS, "Open moody.tools", 352, 70)]

_spec = importlib.util.spec_from_file_location("v25", HERE.parent / "v25" / "make.py")
v25 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(v25)


def caption(t: float) -> Image.Image:
    """The words over the frame at `t`, as a transparent layer."""
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer)
    for start, end, text, y, size in CAPTIONS:
        if start <= t < end:
            pop = int(20 * max(0.0, 1 - (t - start) / 0.2))
            last = text.startswith("Open")
            v25.pill(draw, text, y - pop, size, "#12101a" if last else "#fffaf0",
                     (255, 209, 102, 255) if last else (18, 16, 26, 215))
    return layer


def score(path: Path) -> None:
    """Write the draft track as 48 kHz stereo."""
    noise = np.random.default_rng(71)
    total = int(SECONDS * RATE)
    mix = np.zeros((total + 4 * RATE, 2))
    clock = np.arange(total) / RATE

    def put(at: float, voice: np.ndarray, gain: float, pan: float = 0.0) -> None:
        start = max(0, int(at * RATE))
        voice = voice[: len(mix) - start]
        mix[start : start + len(voice), 0] += voice * gain * (1 - pan)
        mix[start : start + len(voice), 1] += voice * gain * (1 + pan)

    def band(low: float, high: float, length: int) -> np.ndarray:
        spectrum = np.fft.rfft(noise.standard_normal(length))
        hz = np.fft.rfftfreq(length, 1 / RATE)
        spectrum *= 1 / (1 + (low / (hz + 1)) ** 4) / (1 + (hz / high) ** 4)
        voice = np.fft.irfft(spectrum, length)
        return voice / np.abs(voice).max()

    def span(seconds: float) -> np.ndarray:
        return np.arange(int(seconds * RATE)) / RATE

    def pluck(hz: float, seconds: float = 0.7, decay: float = 6.0) -> np.ndarray:
        t = span(seconds)
        voice = np.sin(2 * np.pi * hz * t) + 0.35 * np.sin(4 * np.pi * hz * t) * np.exp(-t * 9)
        return voice * np.exp(-t * decay) * np.minimum(1, t / 0.004)

    def glide(start: float, end: float, seconds: float, wobble: float = 0.0) -> np.ndarray:
        t = span(seconds)
        hz = start + (end - start) * t / seconds + wobble * np.sin(2 * np.pi * 13 * t)
        return np.sin(2 * np.pi * np.cumsum(hz) / RATE) * np.sin(np.pi * t / seconds) ** 0.5

    def thud(at: float, gain: float, hz: float = 90) -> None:
        put(at, pluck(hz, 0.4, 14), gain)
        put(at, band(100, 900, int(0.1 * RATE)) * np.exp(-span(0.1) * 40), gain * 0.6)

    def crunch(at: float, gain: float) -> None:
        for index in range(5):
            put(at + index * 0.025, band(1200, 7000, int(0.05 * RATE)) * np.exp(-span(0.05) * 60), gain * (1 - index * 0.15))

    put(0, band(80, 500, total), 0.012)  # the museum's night
    for at in np.arange(0.5, SECONDS, 1.0):  # a clock somewhere
        put(at, pluck(1800 if at % 2 > 1 else 1500, 0.05, 90), 0.05, -0.4)

    def tiptoe(start: float, end: float, step: float = 0.23) -> None:
        """A creeping bass while she reaches."""
        for index, at in enumerate(np.arange(start, end, step)):
            put(at, pluck((196.0, 207.65, 220.0, 233.08, 246.94, 261.63, 277.18, 293.66)[index % 8] / 2, 0.3, 14), 0.2)

    def click(at: float) -> None:
        put(at, band(1500, 6000, int(0.03 * RATE)) * np.exp(-span(0.03) * 120), 0.3)

    def snap(at: float) -> None:
        put(at, band(600, 4000, int(0.3 * RATE)) * np.sin(np.pi * span(0.3) / 0.3), 0.2)
        put(at + 0.24, pluck(523.25, 0.5, 8), 0.2)
        put(at + 0.24, pluck(554.37, 0.5, 8), 0.14)

    def chomp(at: float) -> None:
        for index in range(4):
            put(at + index * 0.03, band(500, 4500, int(0.06 * RATE)) * np.exp(-span(0.06) * 50), 0.4 - index * 0.06)
        put(at, pluck(110, 0.25, 18), 0.3)

    tiptoe(0.0, 1.4)
    put(0.05, glide(330, 520, 1.2, 18), 0.09, -0.2)  # the reach
    click(1.3)
    snap(1.6)
    tiptoe(3.7, 5.6)
    put(5.12, glide(700, 1100, 0.2), 0.18, 0.3)  # a finger in the cream
    put(5.6, glide(900, 500, 0.18, 30), 0.18)  # the lick
    put(5.75, pluck(1318.51, 0.6), 0.16)
    put(5.78, pluck(1567.98, 0.6), 0.12)
    click(5.8)
    snap(6.05)
    for at, hz in ((7.1, 146.83), (7.6, 155.56)):  # he looks longer
        put(at, pluck(hz, 1.0, 3), 0.22)
    tiptoe(8.7, 9.7, 0.16)
    for at in (10.0, 10.55, 11.1):
        chomp(at)
    click(11.45)
    snap(11.6)
    for at in (12.0, 12.25, 14.7, 14.95):  # she chews when she can
        put(at, band(300, 1500, int(0.09 * RATE)) * np.sin(np.pi * span(0.09) / 0.09), 0.14, -0.3)
    put(13.2, glide(220, 440, 0.6), 0.1)  # to the crumbs
    put(13.85, pluck(196, 1.4, 2.5), 0.24)
    put(13.86, pluck(207.65, 1.4, 2.5), 0.2)
    put(15.6, pluck(2637, 0.5, 9), 0.2)  # the fork
    for index, hz in enumerate((392.0, 440.0, 493.88, 523.25, 587.33)):
        put(16.0 + index * 0.19, pluck(hz), 0.15, -0.2)
    put(16.97, pluck(2093, 0.8, 5), 0.24, -0.2)  # hung
    put(18.75, glide(330, 520, 0.5, 18), 0.09, -0.2)
    put(19.33, pluck(2637, 0.6, 7), 0.22, -0.2)  # taken
    for index, hz in enumerate((523.25, 659.25, 783.99, 1046.5, 783.99, 1046.5)):
        put(19.55 + index * 0.17, pluck(hz), 0.16, 0.2 if index % 2 else -0.2)
    for hz in (261.63, 523.25, 659.25, 783.99):
        put(20.5, pluck(hz, 0.5, 4), 0.12)

    mix = mix[:total]
    mix *= np.minimum(1.0, (SECONDS - clock) / 0.1)[:, None]
    mix /= np.abs(mix).max()
    with wave.open(str(path), "wb") as out:
        out.setnchannels(2)
        out.setsampwidth(2)
        out.setframerate(RATE)
        out.writeframes((mix * 30000).astype("<i2").tobytes())


def main() -> None:
    """Compile the renderer, then encode its captioned frames with the draft track, or sheet a few of them."""
    parser = argparse.ArgumentParser()
    parser.add_argument("--stills", help="comma-separated seconds")
    args = parser.parse_args()
    cores = os.cpu_count() or 1
    with tempfile.TemporaryDirectory() as work:
        binary, track = Path(work) / "portrait", Path(work) / "track.wav"
        subprocess.run(["g++", "-O3", "-march=native", "-ffast-math", "-fopenmp", "-std=c++20", str(HERE / "portrait.cpp"),
                        "-o", str(binary)], check=True)

        def frame(number: int) -> Image.Image:
            raw = subprocess.run([str(binary), str(number), "1"], check=True, capture_output=True, env={**os.environ, "OMP_NUM_THREADS": "1"}).stdout
            image = Image.frombytes("RGB", (W, H), raw).convert("RGBA")
            image.alpha_composite(caption(number / FPS))
            return image.convert("RGB")

        with ThreadPoolExecutor(cores) as pool:
            if args.stills:
                numbers = [round(float(t) * FPS) for t in args.stills.split(",")]
                sheet = Image.new("RGB", (366 * 5, 646 * ((len(numbers) + 4) // 5)), "gray")
                for index, image in enumerate(pool.map(frame, numbers)):
                    sheet.paste(image.resize((360, 640)), (366 * (index % 5), 646 * (index // 5)))
                sheet.save(Path(tempfile.gettempdir()) / "v71-stills.jpg", quality=89)
                return
            score(track)
            encoder = subprocess.Popen(
                ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                 "-i", str(track), "-vf", "scale=out_color_matrix=bt709:out_range=tv", "-af", "loudnorm=I=-14:TP=-2:LRA=11",
                 "-ar", str(RATE), "-c:v", "libx264", "-preset", "slow", "-crf", "19", "-maxrate", "5200k", "-bufsize", "10400k",
                 "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
                 "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", str(OUT)],
                stdin=subprocess.PIPE)
            pending: deque = deque()
            for number in range(int(SECONDS * FPS)):
                pending.append(pool.submit(frame, number))
                if len(pending) > 2 * cores:
                    encoder.stdin.write(pending.popleft().result().tobytes())
            while pending:
                encoder.stdin.write(pending.popleft().result().tobytes())
            encoder.stdin.close()
            if encoder.wait():
                raise SystemExit("the encode failed")
    print(f"{OUT} {OUT.stat().st_size / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
