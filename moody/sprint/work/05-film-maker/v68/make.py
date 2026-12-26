# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V68, "The paper boat and the drain": build `boat.cpp`, caption its frames, make its draft sound, and encode.

    /opt/moody-tools/bin/python moody/sprint/work/05-film-maker/v68/make.py [--stills 0,4,8]

16 s at 30 fps, 1080x1920. `boat.cpp` draws with the street of C++ 3D Styles (style 503), which
`cutroom codefilm extract 503` fetches into the temporary directory it is built in. The renderer uses one core, so
the frames are drawn by one process each, as many at once as there are cores. `--stills` writes `v68-stills.jpg`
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
OUT = HERE.parent / "media" / "V68.mp4"
W, H, FPS, SECONDS, RATE = 1080, 1920, 30, 16.0, 48000
CAPTIONS = [(12.6, SECONDS, "Moody draws films in code", 330, 66), (13.2, SECONDS, "Open moody.tools", 458, 70)]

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
    """Write the draft track as 48 kHz stereo: rain, the drain's gurgle, and a sound for each thing that happens."""
    noise = np.random.default_rng(68)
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

    def swell(length: float, peak: float) -> np.ndarray:
        t = span(length)
        return np.where(t < peak, (t / peak) ** 2, np.exp(-(t - peak) * 3.5))

    put(0, band(900, 7000, total), 0.022)  # rain
    drain = band(90, 500, total) * (0.6 + 0.4 * np.sin(2 * np.pi * 3.1 * clock))
    near = np.interp(clock, (0, 4.5, 7.6, 9.5, 10.6, 13, SECONDS), (0.11, 0.09, 0.12, 0.2, 0.1, 0.02, 0.01))
    put(0, drain * near, 1.0, 0.15)
    for at in np.arange(0.05, 11.0, 0.23):  # bubbles in the drain
        hz = noise.uniform(180, 420)
        put(at + noise.uniform(0, 0.1), glide(hz, hz * 1.9, 0.07), 0.05 if at < 7.6 else 0.09, 0.2)
    put(1.35, glide(520, 70, 0.45, 25), 0.42, 0.15)  # the leaf goes down
    put(1.72, glide(130, 300, 0.12), 0.3, 0.15)
    for index, at in enumerate(np.arange(2.0, 4.7, 0.34)):  # the boat's tune
        put(at, pluck((523.25, 659.25, 783.99, 659.25, 587.33, 698.46, 880.0, 698.46)[index % 8], 0.5, 8), 0.14, -0.2)
    put(4.86, pluck(190, 0.3, 16), 0.45)  # it hits the twig
    put(4.86, band(400, 2500, int(0.12 * RATE)) * np.exp(-span(0.12) * 30), 0.25)
    for at, hz in ((5.3, 98.0), (5.9, 103.83), (6.45, 98.0), (6.9, 110.0), (7.2, 116.54)):  # it holds, for now
        put(at, pluck(hz, 0.6, 5), 0.2)
    for at in (5.6, 6.5, 7.0, 7.3):  # creaks
        put(at, glide(240, 190, 0.2, 90) * (0.5 + 0.5 * np.sign(np.sin(2 * np.pi * 55 * span(0.2)))), 0.07)
    for index in range(4):  # snap
        put(7.6 + index * 0.02, band(1200, 9000, int(0.07 * RATE)) * np.exp(-span(0.07) * 55), 0.55 - index * 0.1)
    put(7.6, pluck(120, 0.4, 14), 0.5)
    put(7.75, glide(700, 140, 1.5, 30), 0.17)  # into the eye
    put(8.55, glide(400, 60, 0.5, 20), 0.3, 0.2)
    for at in (7.6, 8.5, 9.0):  # the tram's bell
        for offset in (0.0, 0.16):
            put(at + offset, pluck(1318.51, 0.7, 7) + pluck(1975.53, 0.7, 9) * 0.5, 0.09, -0.5)
    rumble = band(35, 220, int(6.0 * RATE)) * swell(6.0, 3.6)
    put(6.8, rumble / np.abs(rumble).max(), 0.34, -0.35)
    put(8.9, band(250, 4000, int(2.6 * RATE)) * swell(2.6, 1.15), 0.42)  # the wave
    put(10.05, pluck(80, 0.6, 8), 0.6)
    put(10.08, band(1000, 9000, int(1.2 * RATE)) * np.exp(-span(1.2) * 4), 0.22)
    put(10.75, pluck(90, 0.4, 12), 0.35)  # down again
    warm = (523.25, 659.25, 783.99, 1046.5, 880.0, 783.99, 659.25, 783.99, 1046.5, 1318.51, 1046.5, 783.99)
    for index, at in enumerate(np.arange(11.2, 14.8, 0.28)):
        put(at, pluck(warm[index % 12]), 0.16, 0.2 if index % 2 else -0.2)
        if index % 2 == 0:
            put(at, pluck(warm[index % 12] / 4, 0.7, 4), 0.18)
    for hz in (523.25, 659.25, 783.99, 1046.5):
        put(14.9, pluck(hz, 1.1, 2.5), 0.13)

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
        binary, track = Path(work) / "boat", Path(work) / "track.wav"
        subprocess.run(["cutroom", "codefilm", "extract", "503"], cwd=work, check=True, stdout=subprocess.DEVNULL)
        stage = Path(work) / "codefilm" / "503-wet-streets-at-night" / "src" / "126"
        subprocess.run(["g++", "-O3", "-march=native", "-ffast-math", "-std=c++20", "-w", "-I", str(stage), str(HERE / "boat.cpp"),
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
                sheet.save(Path(tempfile.gettempdir()) / "v68-stills.jpg", quality=89)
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
