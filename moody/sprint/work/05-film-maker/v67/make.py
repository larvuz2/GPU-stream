# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V67, "The snail and the strawberry": build `snail.cpp`, caption its frames, make its draft sound, and encode.

    /opt/moody-tools/bin/python moody/sprint/work/05-film-maker/v67/make.py [--stills 0,4,8]

16 s at 30 fps, 1080x1920. `snail.cpp` draws with the clay stage of C++ 3D Styles (style 4), which
`cutroom codefilm extract 4` fetches into the temporary directory it is built in. The renderer uses one core, so
the frames are drawn by one process each, as many at once as there are cores. `--stills` writes `v67-stills.jpg`
of those moments, captioned, into the temporary directory instead of the film. The sound is synthesized here, on
the picture's moments. The captions are drawn with V25's `pill`, from its `make.py`.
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
OUT = HERE.parent / "media" / "V67.mp4"
W, H, FPS, SECONDS, RATE = 1080, 1920, 30, 16.0, 48000
CAPTIONS = [(13.1, SECONDS, "Moody draws films in code", 1300, 66), (13.6, SECONDS, "Open moody.tools", 1428, 70)]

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
    noise = np.random.default_rng(67)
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

    put(0, band(150, 900, total), 0.015)  # the meadow's air
    for at in (0.3, 1.7, 3.35, 6.3, 11.5, 14.2):  # birds
        for offset in (0.0, 0.11, 0.24):
            put(at + offset, glide(3300, 4200, 0.07), 0.035, 0.6 if at % 2 > 1 else -0.6)
    # A walking bass and a tune under the story, which stops when the stem starts to tremble.
    walk = (261.63, 329.63, 392.0, 329.63, 220.0, 261.63, 329.63, 261.63)
    for index, at in enumerate(np.arange(0.0, 8.8, 0.42)):
        put(at, pluck(walk[index % 8] / 2, 0.5, 8), 0.14)
        if index % 2:
            put(at, pluck(walk[index % 8] * 2, 0.4, 10), 0.05, 0.3)
    for start, end in ((0.0, 1.0), (2.9, 3.65), (4.45, 6.7)):  # the crawl
        for at in np.arange(start + 0.1, end, 0.24):
            put(at, glide(150, 260, 0.09), 0.13, 0.15)
    put(1.15, glide(280, 620, 0.45, 8), 0.2)  # stretch
    put(1.95, glide(520, 880, 0.35, 25), 0.2)  # and further
    put(2.42, glide(700, 160, 0.25), 0.22)
    thud(2.6, 0.45, 110)
    for at, hz in ((2.7, 392.0), (2.95, 311.13)):
        put(at, pluck(hz, 0.7), 0.2, -0.2)
    put(3.1, pluck(1567.98, 1.2, 4), 0.2)  # an idea
    put(3.68, glide(300, 700, 0.2), 0.18)
    put(3.75, band(500, 2500, int(0.55 * RATE)) * np.sin(np.pi * span(0.55) / 0.55), 0.09)  # turns around
    for index, hz in enumerate((392.0, 440.0, 493.88, 587.33, 659.25, 783.99, 880.0)):
        put(4.6 + index * 0.3, pluck(hz), 0.17, 0.1)  # one step higher each
    for at in (5.95, 6.3, 6.6, 6.85):  # the stem gives
        put(at, glide(190, 120, 0.22, 60), 0.14)
    crunch(7.42, 0.4)
    for at, hz in ((7.6, 1046.5), (7.72, 1318.51)):
        put(at, pluck(hz), 0.17)
    put(7.98, glide(900, 180, 0.3), 0.24)  # the gulp
    thud(8.24, 0.4, 130)
    put(8.3, glide(180, 420, 0.22, 30), 0.22)
    for at, hz in ((8.5, 659.25), (8.65, 783.99), (8.8, 1046.5)):
        put(at, pluck(hz), 0.16)
    put(8.85, glide(130, 420, 0.6, 45), 0.2)  # the stem winds up
    put(9.45, pluck(98, 1.1, 4) * (1 + 0.8 * np.sin(2 * np.pi * 15 * span(1.1))), 0.35)  # twang
    put(9.46, glide(500, 2400, 0.55, 60), 0.26, -0.2)  # and away
    put(10.0, glide(2300, 350, 0.7, 30), 0.22)  # coming down
    thud(10.7, 1.0, 55)
    thud(10.74, 0.5, 90)
    put(10.72, band(200, 3000, int(0.45 * RATE)) * np.exp(-span(0.45) * 9), 0.25)
    thud(11.04, 0.3, 120)
    for at in (11.2, 11.5):
        put(at, pluck(2200, 0.06, 80), 0.18)
    put(11.8, glide(500, 1150, 0.25), 0.2)  # oh
    warm = (523.25, 659.25, 783.99, 1046.5, 880.0, 783.99, 659.25, 783.99, 1046.5, 1318.51, 1046.5, 783.99)
    for index, at in enumerate(np.arange(12.4, 15.2, 0.24)):
        put(at, pluck(warm[index % 12]), 0.16, 0.2 if index % 2 else -0.2)
        if index % 2 == 0:
            put(at, pluck(warm[index % 12] / 4, 0.6), 0.18)
    crunch(12.86, 0.55)
    for at in (13.35, 13.6, 14.45, 14.62):  # chewing
        put(at, band(300, 1800, int(0.09 * RATE)) * np.sin(np.pi * span(0.09) / 0.09), 0.14)
    for hz in (523.25, 659.25, 783.99, 1046.5):
        put(15.25, pluck(hz, 0.75, 3), 0.13)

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
        binary, track = Path(work) / "snail", Path(work) / "track.wav"
        subprocess.run(["cutroom", "codefilm", "extract", "4"], cwd=work, check=True, stdout=subprocess.DEVNULL)
        stage = Path(work) / "codefilm" / "4-thumbprint-clay" / "src" / "04"
        subprocess.run(["g++", "-O3", "-march=native", "-ffast-math", "-std=c++20", "-I", str(stage), str(HERE / "snail.cpp"),
                        "-o", str(binary)], check=True)

        def frame(number: int) -> Image.Image:
            raw = subprocess.run([str(binary), str(W), str(H), str(number), "1"], check=True, capture_output=True).stdout
            image = Image.frombytes("RGB", (W, H), raw).convert("RGBA")
            image.alpha_composite(caption(number / FPS))
            return image.convert("RGB")

        with ThreadPoolExecutor(cores) as pool:
            if args.stills:
                numbers = [round(float(t) * FPS) for t in args.stills.split(",")]
                sheet = Image.new("RGB", (366 * 5, 646 * ((len(numbers) + 4) // 5)), "gray")
                for index, image in enumerate(pool.map(frame, numbers)):
                    sheet.paste(image.resize((360, 640)), (366 * (index % 5), 646 * (index // 5)))
                sheet.save(Path(tempfile.gettempdir()) / "v67-stills.jpg", quality=89)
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
