# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V60, "The robot and the umbrella": build `umbrella.cpp`, caption its frames, make its draft sound, and encode.

    python3 moody/sprint/work/05-film-maker/v60/make.py [--stills 0,4,8]

19 s at 30 fps, traced at 1080x1920. `--stills` writes `v60-stills.jpg` of those moments, captioned, into the
temporary directory instead of the film. The sound is synthesized here, on the picture's moments: rain, drops on
the umbrella, the wheels in water, the sneeze, the arm ratcheting out, the shake, chirps, the leaf leaving its
puddle, and a plucked tune that turns glad when the bird is dry. The captions are drawn with V25's `pill`, from
its `make.py`.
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
OUT = HERE.parent / "media" / "V60.mp4"
W, H, FPS, SECONDS, RATE = 1080, 1920, 30, 19.0, 48000
CAPTIONS = [(0.5, 2.7, "It has an umbrella.", 1420, 70), (3.3, 4.95, "The bird does not.", 1420, 70),
            (5.45, 6.85, "Stay dry?", 290, 84), (6.95, 8.4, "Or share?", 290, 84),
            (8.9, 10.7, "Up. Up. A bit more.", 290, 70), (11.45, 12.3, "One dry bird.", 1420, 74),
            (12.4, 13.55, "One very wet robot.", 1420, 70),
            (16.9, SECONDS, "Moody draws films in code", 1330, 56), (17.3, SECONDS, "Open moody.tools", 1430, 70)]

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
    noise = np.random.default_rng(60)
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

    rain = np.interp(clock, [0, 11, 11.4, 13, 13.4, SECONDS], [1, 1, .7, .9, 1, .8])
    put(0, band(500, 6500, total) * rain * (0.85 + 0.15 * np.sin(clock * 1.7)), 0.085)
    put(0, band(90, 500, total), 0.03)
    # Drops on the umbrella: near while it shelters the robot, farther up once it has risen.
    for at in np.sort(noise.uniform(0, SECONDS, int(SECONDS * 9))):
        put(at, pluck(noise.uniform(1400, 3200), 0.05), noise.uniform(0.02, 0.07) * (1.0 if at < 9 else 0.5),
            noise.uniform(-0.3, 0.3))
    # The wheels in water, while it rolls in.
    rolling = np.interp(clock, [0, 1.8, 2.7, SECONDS], [1, .8, 0, 0])
    put(0, band(800, 3000, total) * rolling * (0.5 + 0.5 * np.sin(clock * 30) ** 2), 0.12)
    put(2.6, glide(620, 330, 0.2), 0.14)
    low = (196.0, 233.08, 293.66, 233.08, 220.0, 261.63, 311.13, 261.63)
    for index, at in enumerate(np.arange(0.0, 8.2, 0.55)):
        put(at, pluck(low[index % 8]), 0.17, -0.2)
    for at in (3.35, 3.55):
        put(at, glide(2300, 1700, 0.14), 0.13, 0.25)  # a sorry chirp
    put(4.5, glide(900, 1500, 0.12), 0.1, 0.25)  # the sneeze, in and out
    put(4.66, band(1500, 6000, int(0.16 * RATE)) * np.exp(-span(0.16) * 24), 0.35, 0.25)
    for at, hz in ((5.45, 520), (6.4, 700), (7.4, 520), (8.15, 700)):
        put(at, glide(hz, hz * 1.12, 0.16), 0.13)  # its head, umbrella and bird
    # The arm runs out: a ratchet whose clicks climb.
    for index, at in enumerate(np.concatenate([np.arange(8.75, 9.5, 0.085), np.arange(9.8, 10.65, 0.085)])):
        put(at, pluck(330 + 38 * index, 0.09), 0.2, 0.15)
    put(8.75, glide(220, 520, 0.75), 0.1)
    put(9.8, glide(440, 880, 0.85), 0.1)
    put(10.75, pluck(1046.5, 1.0), 0.22, 0.2)
    for flap in np.arange(0, 0.6, 0.075):
        put(11.1 + flap, band(600, 4000, int(0.05 * RATE)) * np.exp(-span(0.05) * 60), 0.3, 0.2)  # the shake
    for at in (12.0, 12.2, 13.0):
        put(at, glide(2600, 3900, 0.09), 0.16, 0.25)
    tune = (392.0, 493.88, 587.33, 783.99, 659.25, 587.33, 659.25, 783.99, 987.77, 783.99, 587.33, 783.99)
    for index, at in enumerate(np.arange(11.95, 18.2, 0.3)):
        put(at, pluck(tune[index % 12]), 0.18, 0.2 if index % 2 else -0.2)
        if index % 2 == 0:
            put(at, pluck(tune[index % 12] / 4, 0.6), 0.18)
    for start, length in ((13.05, 0.8), (14.2, 0.9), (15.95, 0.8)):
        for flap in np.arange(0, length, 0.085):
            put(start + flap, band(600, 2500, int(0.04 * RATE)) * np.exp(-span(0.04) * 70), 0.17)
    put(14.18, glide(300, 900, 0.14), 0.25, -0.3)  # the leaf leaves its puddle
    put(14.2, band(1200, 5000, int(0.3 * RATE)) * np.exp(-span(0.3) * 14), 0.2, -0.3)
    put(15.2, glide(700, 260, 0.14), 0.3)  # the hat lands
    put(15.55, pluck(1318.51, 1.2), 0.28)
    put(17.3, glide(2600, 3900, 0.09), 0.16, 0.25)
    put(17.6, pluck(1567.98, 1.2), 0.22)
    put(18.3, pluck(783.99, 0.7), 0.22)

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
        binary, track = Path(work) / "umbrella", Path(work) / "track.wav"
        subprocess.run(["g++", "-O3", "-march=native", "-ffast-math", "-fopenmp", "-std=c++20", str(HERE / "umbrella.cpp"), "-o",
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
            sheet.save(Path(tempfile.gettempdir()) / "v60-stills.jpg", quality=89)
            return
        score(track)
        frames = int(SECONDS * FPS)
        renderer = shot(0, frames)
        encoder = subprocess.Popen(
            ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
             "-i", str(track), "-vf", "scale=out_color_matrix=bt709:out_range=tv", "-af", "loudnorm=I=-15:TP=-2:LRA=11",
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
