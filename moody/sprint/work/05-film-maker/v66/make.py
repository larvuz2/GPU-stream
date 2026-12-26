# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V66, "Going up": build `elevator.cpp`, caption its frames, make its draft sound, and encode.

    python3 moody/sprint/work/05-film-maker/v66/make.py [--stills 0,4,8]

21 s at 30 fps, 1080x1920. `--stills` writes `v66-stills.jpg` of those moments, captioned, into the temporary
directory instead of the film. The sound is synthesized here, on the picture's moments: the bell and the doors at
each floor, the screams as sliding whistles, what each rider drops, the lamp dying, the flashlight's clicks, and
a tune that turns warm when the child smiles. The captions are drawn with V25's `pill`, from its `make.py`.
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
OUT = HERE.parent / "media" / "V66.mp4"
W, H, FPS, SECONDS, RATE = 1080, 1920, 30, 21.0, 48000
CAPTIONS = [(0.2, 2.4, "Nobody rides with a ghost.", 425, 64), (3.55, 4.95, "Practice a friendly face.", 425, 66),
            (8.05, 9.45, "Softer. Much softer.", 425, 70), (12.75, 14.1, "Then the lights go out.", 425, 68),
            (14.45, 15.8, "Top floor. It is very dark.", 425, 68),
            (16.1, 18.2, "Somebody needed a light.", 425, 66),
            (18.9, SECONDS, "Moody draws films in code", 425, 68), (19.4, SECONDS, "Open moody.tools", 525, 72)]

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
            v25.pill(draw, text, y - pop if last else y + pop, size, "#12101a" if last else "#fffaf0",
                     (255, 209, 102, 255) if last else (18, 16, 26, 215))
    return layer


def score(path: Path) -> None:
    """Write the draft track as 48 kHz stereo."""
    noise = np.random.default_rng(66)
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

    def pluck(hz: float, seconds: float = 0.9, decay: float = 5.0) -> np.ndarray:
        t = span(seconds)
        voice = np.sin(2 * np.pi * hz * t) + 0.4 * np.sin(4 * np.pi * hz * t) * np.exp(-t * 9)
        return voice * np.exp(-t * decay) * np.minimum(1, t / 0.004)

    def glide(start: float, end: float, seconds: float, wobble: float = 0.0) -> np.ndarray:
        t = span(seconds)
        hz = start + (end - start) * t / seconds + wobble * np.sin(2 * np.pi * 11 * t)
        return np.sin(2 * np.pi * np.cumsum(hz) / RATE) * np.sin(np.pi * t / seconds) ** 0.5

    def thud(at: float, gain: float, hz: float = 90) -> None:
        put(at, pluck(hz, 0.4, 14), gain)
        put(at, band(100, 900, int(0.1 * RATE)) * np.exp(-span(0.1) * 40), gain * 0.6)

    put(0, band(40, 260, total) * np.interp(clock, [0, 12.7, 13.2, SECONDS], [1, 1, 0.3, 0.3]), 0.05)  # the motor
    # The bell and the doors of each floor.
    for index, (opens, shuts) in enumerate(((0.0, 2.45), (4.75, 7.05), (9.35, 11.75), (14.15, 18.55))):
        bell = (1046.5, 1174.66, 1318.51, 783.99)[index]
        put(opens - 0.05, pluck(bell, 1.3, 3.5), 0.22)
        for at in (opens, shuts):
            put(at, band(300, 2200, int(0.55 * RATE)) * np.sin(np.pi * span(0.55) / 0.55), 0.09)
        thud(shuts + 0.55, 0.3, 75)
    # Three screams, each a sliding whistle of its own, and what each one drops.
    put(1.08, glide(700, 1750, 0.85, 90), 0.24, 0.2)
    thud(2.15, 0.25, 160)
    put(1.7, band(900, 5000, int(0.35 * RATE)) * np.exp(-span(0.35) * 10), 0.2, -0.1)  # the coffee
    put(5.68, glide(330, 900, 0.9, 60), 0.3, 0.2)
    thud(6.22, 0.8, 60)
    for at in (6.35, 6.63, 6.92):
        thud(at, 0.3, 130)
    put(6.25, glide(900, 1300, 0.5, 120), 0.18, 0.2)  # ow
    put(10.38, glide(450, 1200, 0.3, 40), 0.24, 0.2)
    for at in (10.64, 10.7):
        put(at, pluck(620, 0.7, 7) + pluck(911, 0.7, 7), 0.24, 0.2)  # the visor slams
    for at in np.arange(10.85, 11.75, 0.07):
        put(at, pluck(noise.uniform(1500, 2600), 0.06, 40), 0.1, 0.25)  # the rattle
    # The practiced faces.
    put(3.55, glide(300, 900, 0.3), 0.2)
    put(3.85, pluck(233.08, 0.8), 0.2)
    for at, hz in ((8.05, 1318.51), (8.2, 1567.98), (8.35, 2093.0)):
        put(at, pluck(hz, 0.9), 0.14)
    for at, hz in ((2.75, 392.0), (3.0, 311.13), (7.6, 392.0), (7.85, 311.13), (12.05, 349.23), (12.35, 293.66), (12.65, 233.08)):
        put(at, pluck(hz, 0.8), 0.2, -0.2)
    # The floor counter ticking upward.
    for at in (4.0, 8.6, 13.3):
        put(at, pluck(1760, 0.15, 30), 0.16)
    # The lamp dies.
    for at in (12.78, 12.9, 13.02):
        put(at, band(2000, 8000, int(0.04 * RATE)), 0.16)
    put(13.1, glide(500, 70, 0.5), 0.3)
    put(13.3, pluck(1567.98, 1.6, 2.5), 0.08)  # its own glow
    put(13.45, pluck(1975.53, 1.6, 2.5), 0.06)
    put(14.2, band(150, 700, int(2.2 * RATE)) * np.sin(np.pi * span(2.2) / 2.2), 0.05)
    for at in (14.7, 15.2, 15.65):
        put(at, pluck(2400, 0.05, 90), 0.3, 0.25)  # click
        put(at + 0.09, pluck(1800, 0.05, 90), 0.2, 0.25)
    put(15.9, glide(600, 1100, 0.25), 0.16, 0.25)  # oh!
    warm = (523.25, 659.25, 783.99, 1046.5, 880.0, 783.99, 659.25, 783.99, 1046.5, 1318.51, 1046.5, 783.99, 880.0, 1046.5)
    for index, at in enumerate(np.arange(16.0, 20.2, 0.28)):
        put(at, pluck(warm[index % 14]), 0.18, 0.2 if index % 2 else -0.2)
        if index % 2 == 0:
            put(at, pluck(warm[index % 14] / 4, 0.7), 0.2)
    for hz in (523.25, 659.25, 783.99, 1046.5):
        put(20.2, pluck(hz, 0.8, 3), 0.13)

    mix = mix[:total]
    mix *= np.minimum(1.0, (SECONDS - clock) / 0.15)[:, None]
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
        binary, track = Path(work) / "elevator", Path(work) / "track.wav"
        subprocess.run(["g++", "-O3", "-march=native", "-ffast-math", "-fopenmp", "-std=c++20", str(HERE / "elevator.cpp"), "-o",
                        str(binary)], check=True)

        def shot(first: int, count: int) -> subprocess.Popen[bytes]:
            return subprocess.Popen([str(binary), str(first), str(count)], stdout=subprocess.PIPE)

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
            sheet.save(Path(tempfile.gettempdir()) / "v66-stills.jpg", quality=89)
            return
        score(track)
        frames = int(SECONDS * FPS)
        renderer = shot(0, frames)
        encoder = subprocess.Popen(
            ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
             "-i", str(track), "-vf", "scale=out_color_matrix=bt709:out_range=tv", "-af", "loudnorm=I=-14:TP=-2:LRA=11",
             "-ar", str(RATE), "-c:v", "libx264", "-preset", "slow", "-crf", "18", "-maxrate", "4200k", "-bufsize", "8400k",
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
