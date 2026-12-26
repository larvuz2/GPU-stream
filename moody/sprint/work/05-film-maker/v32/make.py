# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V32, "The night train": build `train.cpp`, caption its frames, make its draft sound, and encode.

    python3 moody/sprint/work/05-film-maker/v32/make.py [--stills 0,4,8]

19.5 s at 30 fps, painted at 1080x1920. `--stills` writes `v32-stills.jpg` of those moments, captioned, into the
temporary directory instead of the film. The sound is synthesized here, on the picture's moments: a horn, the clack
of the wheels on the rail joints, wind, a slow tune that quickens while the child runs, their footsteps, the throw,
and a chime when the scarf lands. The captions are drawn with V25's `pill`, from its `make.py`.
"""

import argparse
import importlib.util
import subprocess
import tempfile
import wave
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "media" / "V32.mp4"
W, H, FPS, SECONDS, RATE = 1080, 1920, 30, 19.5, 48000
SPOT, RUN, END, THROW, CATCH = 4.5, 4.95, 11.3, 12.15, 13.35
CAPTIONS = [(0.8, 2.5, "Every night, the train.", 290, 72), (2.8, 4.4, "Nobody looks out.", 290, 74),
            (4.55, 5.6, "Except one.", 290, 84), (6.2, 8.6, "Car after car", 290, 74),
            (8.7, 10.6, "to stay beside it.", 290, 74), (11.2, 12.4, "Then, no more train.", 290, 72),
            (16.0, SECONDS, "Moody draws films", 280, 72), (16.3, SECONDS, "in code", 410, 72),
            (16.8, SECONDS, "Open moody.tools", 560, 70)]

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
            v25.pill(draw, text, y + pop, size, "#12101a" if last else "#fffaf0",
                     (255, 209, 102, 255) if last else (18, 16, 26, 215))
    return layer


def score(path: Path) -> None:
    """Write the draft track as 48 kHz stereo."""
    noise = np.random.default_rng(32)
    total = int(SECONDS * RATE)
    mix = np.zeros((total + 4 * RATE, 2))
    clock = np.arange(total) / RATE

    def put(at: float, voice: np.ndarray, gain: float, pan: float = 0.0) -> None:
        start = int(at * RATE)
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

    def pluck(hz: float, seconds: float = 1.1) -> np.ndarray:
        t = span(seconds)
        voice = np.sin(2 * np.pi * hz * t) + 0.35 * np.sin(4 * np.pi * hz * t) * np.exp(-t * 8)
        return voice * np.exp(-t * 4) * np.minimum(1, t / 0.004)

    def glide(start: float, end: float, seconds: float) -> np.ndarray:
        t = span(seconds)
        return np.sin(2 * np.pi * np.cumsum(start + (end - start) * t / seconds) / RATE) * np.sin(np.pi * t / seconds)

    def horn(seconds: float) -> np.ndarray:
        t = span(seconds)
        voice = sum(np.sin(2 * np.pi * hz * t) + 0.4 * np.sin(4 * np.pi * hz * t) for hz in (311.13, 369.99, 466.16))
        return voice / 4 * np.minimum(1, t / 0.05) * np.minimum(1, (seconds - t) / 0.3)

    # The train: loud beside us, then drawing away.
    loud = np.interp(clock, [0, 4.4, 5.0, 11.3, 12.5, 13.6, 14.6, SECONDS], [1, 1, .7, .75, .55, .45, .06, .03])
    put(0, band(80, 600, total) * loud, 0.16)
    put(0, band(900, 3000, total) * loud, 0.035)
    put(0, band(200, 900, total) * (0.7 + 0.3 * np.sin(clock * 0.9)), 0.02)
    at = 0.05
    while at < 14.0:
        for offset in (0.0, 0.13):
            put(at + offset, band(150, 1800, int(0.08 * RATE)) * np.exp(-span(0.08) * 55), 0.3 * float(np.interp(at, [0, 11, 14], [1, .7, .15])))
        at += 0.735 if at < 9.8 else 1.1
    put(0.0, horn(1.1), 0.2, 0.3)
    put(13.9, horn(1.4), 0.07, -0.4)
    slow = (329.63, 392.0, 493.88, 440.0, 392.0, 329.63, 293.66, 329.63)
    for index, when in enumerate(np.arange(0.4, 4.5, 0.6)):
        put(when, pluck(slow[index % 8]), 0.2, -0.2 if index % 2 else 0.2)
    put(SPOT, pluck(987.77), 0.3, 0.3)
    put(SPOT + 0.1, pluck(1318.51), 0.3, 0.3)
    run = (392.0, 493.88, 587.33, 659.25, 587.33, 493.88, 659.25, 783.99)
    for index, when in enumerate(np.arange(RUN, END - 0.1, 0.25)):
        put(when, pluck(run[index % 8] * (1.122 if when > 8.5 else 1), 0.5), 0.2, 0.2 if index % 2 else -0.2)
        if index % 4 == 0:
            put(when, pluck(run[index % 8] / 4, 0.9), 0.26)
    for when in np.arange(RUN + 0.1, END, 0.209):
        put(when, band(100, 900, int(0.06 * RATE)) * np.exp(-span(0.06) * 60), 0.24, 0.25)
    for when in (6.3, 7.0, 7.75, 8.5, 9.2, 9.95, 10.7):
        put(when, glide(500, 900, 0.1), 0.07, 0.4)  # someone jolts
    put(END, glide(600, 260, 0.5), 0.2, 0.2)
    put(THROW, band(700, 3500, int(0.6 * RATE)) * np.sin(np.pi * span(0.6) / 0.6), 0.22, 0.3)
    put(THROW + 0.55, band(700, 3000, int(0.6 * RATE)) * np.sin(np.pi * span(0.6) / 0.6), 0.16, -0.1)
    for index, hz in enumerate((523.25, 659.25, 783.99, 1046.5)):
        put(CATCH + 0.09 * index, pluck(hz, 1.8), 0.28)
    for when in np.arange(RUN + 0.6, END - 0.4, 0.419):
        put(when, glide(150, 90, 0.08), 0.14, -0.35)  # the fox bouncing
    for when in (13.9, 14.25):
        put(when, glide(700, 1300, 0.12), 0.16, -0.3)  # the yip
    for index, when in enumerate(np.arange(15.0, 19.0, 0.55)):
        put(when, pluck(slow[index % 8] * 2, 1.6), 0.2, -0.2 if index % 2 else 0.2)
        if index % 2 == 0:
            put(when, pluck(slow[index % 8] / 2, 1.6), 0.2)

    mix = mix[:total]
    mix *= np.minimum(1.0, (SECONDS - clock) / 0.2)[:, None]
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
    with tempfile.TemporaryDirectory() as work:
        binary, track = Path(work) / "train", Path(work) / "track.wav"
        subprocess.run(["g++", "-O3", "-march=native", "-ffast-math", "-fopenmp", "-std=c++20", str(HERE / "train.cpp"), "-o",
                        str(binary)], check=True)

        def shot(first: int, count: int) -> subprocess.Popen[bytes]:
            return subprocess.Popen([str(binary), str(first), str(count), str(W)], stdout=subprocess.PIPE)

        def read(renderer: subprocess.Popen[bytes], number: int) -> Image.Image:
            raw = renderer.stdout.read(W * H * 3)
            if len(raw) != W * H * 3:
                raise SystemExit(f"the renderer stopped at frame {number}")
            image = Image.frombytes("RGB", (W, H), raw).convert("RGBA")
            image.alpha_composite(caption(number / FPS))
            return image.convert("RGB")

        if args.stills:
            numbers = [round(float(t) * FPS) for t in args.stills.split(",")]
            sheet = Image.new("RGB", (366 * 5, 646 * ((len(numbers) + 4) // 5)), "gray")
            for index, number in enumerate(numbers):
                sheet.paste(read(shot(number, 1), number).resize((360, 640)), (366 * (index % 5), 646 * (index // 5)))
            sheet.save(Path(tempfile.gettempdir()) / "v32-stills.jpg", quality=89)
            return
        score(track)
        frames = int(SECONDS * FPS)
        renderer = shot(0, frames)
        encoder = subprocess.Popen(
            ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
             "-i", str(track), "-vf", "scale=out_color_matrix=bt709:out_range=tv", "-af", "loudnorm=I=-14:TP=-2:LRA=11",
             "-ar", str(RATE), "-c:v", "libx264", "-preset", "slow", "-crf", "19", "-maxrate", "4600k", "-bufsize", "9200k",
             "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
             "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", str(OUT)],
            stdin=subprocess.PIPE)
        for number in range(frames):
            encoder.stdin.write(read(renderer, number).tobytes())
        encoder.stdin.close()
        if encoder.wait() or renderer.wait():
            raise SystemExit("the render or the encode failed")
    print(f"{OUT} {OUT.stat().st_size / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
