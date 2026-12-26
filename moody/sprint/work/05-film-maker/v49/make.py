# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V49, "A storm in a bottle": build `bottle.cpp`, caption its frames, make its draft sound, and encode.

    python3 moody/sprint/work/05-film-maker/v49/make.py [--stills 0,4,8]

20 s at 30 fps, traced at 1080x1920. `--stills` writes `v49-stills.jpg` of those moments, captioned, into the
temporary directory instead of the film. The sound is synthesized here: a clock and a music box in the lamplit
room, then wind, rain, rising surf, thunder on every bolt, the cork's pop, the fish's wet slaps, and the music
box again. The captions are drawn with V25's `pill`, from its `make.py`.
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
OUT = HERE.parent / "media" / "V49.mp4"
W, H, FPS, SECONDS, RATE = 1080, 1920, 30, 20, 48000
POP = 14.3
STRIKES = (4.9, 6.3, 7.4, 9.0, 10.3, 11.6, 12.4, 13.5, POP)
CAPTIONS = [(0.0, 2.8, "It's only a model.", 290, 78), (3.0, 4.8, "Then the lamp goes out.", 290, 74),
            (4.9, 6.95, "And the sea wakes up.", 290, 74),
            (16.3, 20.0, "Moody draws films", 280, 84), (16.6, 20.0, "in code", 430, 84),
            (17.0, 20.0, "Open moody.tools", 1420, 70)]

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
                     (255, 209, 102, 255) if last else (18, 16, 26, 215))
    return layer


def score(path: Path) -> None:
    """Write the draft track as 48 kHz stereo."""
    noise = np.random.default_rng(49)
    total = SECONDS * RATE
    mix = np.zeros((total + 5 * RATE, 2))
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

    def chime(hz: float, seconds: float = 1.6) -> np.ndarray:
        t = span(seconds)
        voice = np.sin(2 * np.pi * hz * t) + 0.35 * np.sin(2 * np.pi * hz * 2.76 * t) * np.exp(-t * 6)
        return voice * np.exp(-t * 3.2) * np.minimum(1, t / 0.004)

    def glide(start: float, end: float, seconds: float) -> np.ndarray:
        t = span(seconds)
        return np.sin(2 * np.pi * np.cumsum(start + (end - start) * t / seconds) / RATE) * np.sin(np.pi * t / seconds)

    storm = np.interp(clock, [0, 3.2, 5, 7.6, POP, POP + 1.3, SECONDS], [0, 0.02, 0.4, 1, 1, 0, 0])
    heave = 0.65 + 0.35 * np.sin(clock * 3.1)
    put(0, band(90, 650, total) * storm * heave, 0.34, -0.15)
    put(0, band(1800, 7000, total) * storm, 0.11, 0.15)
    put(0, band(280, 1100, total) * storm * (0.5 + 0.5 * np.sin(clock * 1.7) ** 2), 0.16)
    put(0, band(150, 900, total) * np.interp(clock, [0, 3, 3.5, SECONDS], [1, 1, 0.3, 0.3]) * (0.6 + 0.4 * np.sin(clock * 2.2)), 0.035)
    for tick in np.arange(0.0, 3.0, 0.5):
        put(tick, band(1500, 5000, int(0.03 * RATE)) * np.exp(-span(0.03) * 180), 0.22)
    tune = (783.99, 987.77, 1174.66, 987.77, 880.0, 1046.5, 783.99)
    for index, at in enumerate(np.arange(0.0, 2.9, 0.42)):
        put(at, chime(tune[index % 7]), 0.16, 0.2)
    put(2.9, band(900, 4000, int(0.06 * RATE)) * np.exp(-span(0.06) * 90), 0.7)  # the lamp's switch
    put(3.1, np.sin(2 * np.pi * 55 * span(3.0)) * np.sin(np.pi * span(3.0) / 3), 0.16)
    for index, at in enumerate(STRIKES):
        crack = band(700, 8000, int(0.25 * RATE)) * np.exp(-span(0.25) * 16)
        roll = band(30, 260, int(2.2 * RATE)) * np.exp(-span(2.2) * 1.8) * (0.7 + 0.3 * band(3, 12, int(2.2 * RATE)))
        pan = 0.3 if index % 2 else -0.3
        put(at, crack, 0.42, pan)
        put(at + 0.04, roll, 0.55, pan)
    put(12.6, glide(120, 420, 1.7), 0.14)
    put(POP, glide(900, 180, 0.14), 0.9, 0.2)
    put(POP, band(300, 3000, int(0.5 * RATE)) * np.exp(-span(0.5) * 8), 0.5, 0.2)
    put(POP + 0.75, chime(190, 0.3), 0.35, 0.2)  # the cork lands
    first = POP + 1.07
    for hop in range(8):
        at = first + 0.62 * hop
        if at < SECONDS - 0.4:
            put(at, band(250, 2600, int(0.12 * RATE)) * np.exp(-span(0.12) * 40), 0.45 if hop < 6 else 0.2, 0.15)
            put(at + 0.05, glide(380, 760, 0.09), 0.1, 0.15)
    for index, at in enumerate((15.8, 16.2, 16.6, 17.0, 17.45, 17.9, 18.4, 19.0)):
        put(at, chime((783.99, 987.77, 1174.66, 1567.98, 1318.51, 1174.66, 987.77, 783.99)[index]), 0.17, -0.2)

    mix = mix[:total]
    mix *= np.minimum(1.0, (SECONDS - clock) / 0.25)[:, None]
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
        binary, track = Path(work) / "bottle", Path(work) / "track.wav"
        subprocess.run(["g++", "-O3", "-march=native", "-ffast-math", "-fopenmp", "-std=c++20", str(HERE / "bottle.cpp"), "-o",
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
            numbers = [int(float(t) * FPS) for t in args.stills.split(",")]
            sheet = Image.new("RGB", (366 * 4, 646 * ((len(numbers) + 3) // 4)), "gray")
            for index, number in enumerate(numbers):
                sheet.paste(read(shot(number, 1), number).resize((360, 640)), (366 * (index % 4), 646 * (index // 4)))
            sheet.save(Path(tempfile.gettempdir()) / "v49-stills.jpg", quality=87)
            return
        score(track)
        renderer = shot(0, SECONDS * FPS)
        encoder = subprocess.Popen(
            ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
             "-i", str(track), "-vf", "scale=out_color_matrix=bt709:out_range=tv", "-af", "loudnorm=I=-14:TP=-2:LRA=11",
             "-ar", str(RATE), "-c:v", "libx264", "-preset", "slow", "-crf", "20", "-maxrate", "4400k", "-bufsize", "8800k",
             "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
             "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", str(OUT)],
            stdin=subprocess.PIPE)
        for number in range(SECONDS * FPS):
            encoder.stdin.write(read(renderer, number).tobytes())
        encoder.stdin.close()
        if encoder.wait() or renderer.wait():
            raise SystemExit("the render or the encode failed")
    print(f"{OUT} {OUT.stat().st_size / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
