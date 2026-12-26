# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V55, "The robot at the red light": build `robot.cpp`, caption its frames, make its draft sound, and encode.

    python3 moody/sprint/work/05-film-maker/v55/make.py [--stills 0,4,8]

19.5 s at 30 fps, traced at 1080x1920. `--stills` writes `v55-stills.jpg` of those moments, captioned, into the
temporary directory instead of the film. The sound is synthesized here, on the picture's moments: a hush of wind,
the wheels in snow, the brake, the signal's tick while it is red, the bird's chirps and wingbeats, a plucked tune
that stops while the robot is tempted, a sigh, the green light's chime, and the tune again as it rolls to us. The
captions are drawn with V25's `pill`, from its `make.py`.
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
OUT = HERE.parent / "media" / "V55.mp4"
W, H, FPS, SECONDS, RATE = 1080, 1920, 30, 19.5, 48000
GREEN = 13.6
CAPTIONS = [(2.2, 3.5, "Red light.", 290, 84), (3.6, 5.9, "Not a car. Not a soul.", 290, 70),
            (8.9, 10.4, "The bird doesn't wait.", 290, 70), (10.6, 12.2, "Nobody would know.", 290, 74),
            (12.3, 13.55, "It waits anyway.", 290, 74),
            (16.4, SECONDS, "Moody draws films", 280, 72), (16.7, SECONDS, "in code", 410, 72),
            (17.1, SECONDS, "Open moody.tools", 1420, 70)]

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
    noise = np.random.default_rng(55)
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

    def pluck(hz: float, seconds: float = 0.9) -> np.ndarray:
        t = span(seconds)
        voice = np.sin(2 * np.pi * hz * t) + 0.4 * np.sin(4 * np.pi * hz * t) * np.exp(-t * 9)
        return voice * np.exp(-t * 5) * np.minimum(1, t / 0.004)

    def glide(start: float, end: float, seconds: float) -> np.ndarray:
        t = span(seconds)
        return np.sin(2 * np.pi * np.cumsum(start + (end - start) * t / seconds) / RATE) * np.sin(np.pi * t / seconds)

    put(0, band(120, 700, total) * (0.7 + 0.3 * np.sin(clock * 0.9)), 0.045)
    # The wheels in snow, loud only while it drives.
    driving = np.interp(clock, [0, 1.3, 1.8, 10.4, 10.7, 11.4, 12.1, 12.5, 12.9, 13.95, 14.3, 17.0, 18.0, SECONDS],
                        [1, 1, 0, 0, .5, 0, 0, .5, 0, 0, 1, .8, .2, .2])
    put(0, band(900, 3800, total) * driving * (0.6 + 0.4 * np.sin(clock * 34) ** 2), 0.12)
    put(0, np.sin(2 * np.pi * np.cumsum(190 + 70 * driving) / RATE) * driving, 0.035)
    put(1.5, band(500, 3500, int(0.45 * RATE)) * np.exp(-span(0.45) * 9), 0.4)  # the brake
    put(1.55, glide(700, 320, 0.22), 0.16)
    for tick in np.arange(2.4, GREEN - 0.1, 1.0):
        put(tick, pluck(1250, 0.07), 0.12, 0.35)
    bass = (196.0, 246.94, 293.66, 246.94, 220.0, 261.63, 293.66, 329.63)
    for index, at in enumerate(np.arange(0.0, 10.2, 0.5)):
        put(at, pluck(bass[index % 8]), 0.2, -0.2)
        if index % 4 == 2:
            put(at + 0.25, pluck(bass[(index + 2) % 8] * 2, 0.5), 0.12, 0.2)
    put(3.8, glide(520, 430, 0.18), 0.12, -0.3)  # its head turning left, then right
    put(5.1, glide(430, 560, 0.18), 0.12, 0.3)
    for at in (6.5, 6.75, 7.45, 7.6, 8.45):
        put(at, glide(2600, 3800, 0.09), 0.16, -0.25)
    for flap in np.arange(0, 0.8, 0.09):
        put(6.25 + flap, band(600, 2500, int(0.04 * RATE)) * np.exp(-span(0.04) * 70), 0.14, -0.3)
    for flap in np.arange(0, 1.6, 0.09):
        put(8.75 + flap, band(600, 2500, int(0.04 * RATE)) * np.exp(-span(0.04) * 70), 0.2 * (1 - flap / 2), -0.4)
    for index, at in enumerate((10.5, 10.95, 11.4)):
        put(at, pluck((146.83, 155.56, 164.81)[index], 0.5), 0.28)  # creeping
    put(12.1, glide(360, 250, 0.3), 0.14)  # rolls back
    put(12.75, band(500, 2200, int(0.7 * RATE)) * np.sin(np.pi * span(0.7) / 0.7), 0.16)  # the sigh
    put(GREEN, pluck(880, 1.2), 0.4, 0.3)
    put(GREEN + 0.14, pluck(1318.51, 1.4), 0.4, 0.3)
    put(14.0, glide(330, 990, 0.3), 0.22)  # the hop
    put(14.02, band(1500, 7000, int(0.5 * RATE)) * np.exp(-span(0.5) * 8), 0.25)  # the snow shaken off
    tune = (392.0, 493.88, 587.33, 783.99, 659.25, 587.33, 659.25, 783.99, 987.77, 783.99, 587.33, 783.99)
    for index, at in enumerate(np.arange(14.3, 18.9, 0.3)):
        put(at, pluck(tune[index % 12]), 0.22, 0.2 if index % 2 else -0.2)
        if index % 2 == 0:
            put(at, pluck(tune[index % 12] / 4, 0.6), 0.22)
    put(17.45, glide(600, 900, 0.12), 0.14)
    put(18.05, pluck(1567.98, 1.2), 0.25)  # the wink
    put(18.95, pluck(783.99, 1.0), 0.2)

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
        binary, track = Path(work) / "robot", Path(work) / "track.wav"
        subprocess.run(["g++", "-O3", "-march=native", "-ffast-math", "-fopenmp", "-std=c++20", str(HERE / "robot.cpp"), "-o",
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
            sheet.save(Path(tempfile.gettempdir()) / "v55-stills.jpg", quality=89)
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
