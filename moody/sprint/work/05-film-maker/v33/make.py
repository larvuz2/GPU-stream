# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V33, "One line": build `ink.cpp`, letter its frames, make its draft sound, and encode.

    /opt/moody-tools/bin/python moody/sprint/work/05-film-maker/v33/make.py [--stills 0,4,8]

22 s at 30 fps. `--stills` writes `v33-stills.jpg` of those moments into the temporary directory instead of the film.
The sound is synthesized here: the brush, as noise that follows the tip's speed; a plucked string as each thing is
finished; wind as the picture opens; wing beats; and the seal's knock.
"""

import argparse
import subprocess
import tempfile
import wave
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "media" / "V33.mp4"
W, H, FPS, SECONDS = 1080, 1920, 30, 22
RATE = 48000
FONT = "/usr/share/fonts/truetype/caveatbrush/CaveatBrush-Regular.ttf"
INK, RED, PAPER = (24, 22, 28), (184, 56, 38), (244, 236, 218)
CAPTIONS = [(0.0, 3.6, "One line.", 290, 170, INK), (4.3, 7.8, "The brush never lifts.", 290, 100, INK),
            (12.0, 14.0, "Then, a mountain.", 1435, 110, INK),
            (14.2, 16.8, "All one line.", 1435, 120, INK), (17.8, 18.9, "Until now.", 1435, 120, INK),
            (19.1, 22.0, "Moody draws films", 252, 100, INK), (19.5, 22.0, "in code", 348, 100, INK),
            (20.0, 22.0, "Open moody.tools", 1445, 96, RED)]


def letter(t: float) -> Image.Image:
    """The words over the frame at `t`, brushed onto a transparent layer with a paper edge."""
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer)
    for start, end, text, y, size, color in CAPTIONS:
        if start <= t < end:
            font = ImageFont.truetype(FONT, size)
            shown = 1.0 if start == 0 else min(1.0, (t - start) / 0.15)
            draw.text((505, y + int(18 * (1 - shown))), text, font=font, fill=(*color, int(255 * shown)), anchor="ma",
                      stroke_width=10, stroke_fill=(*PAPER, int(235 * shown)))
    return layer


def sound(path: Path, speed: np.ndarray) -> None:
    """Write the draft track as 48 kHz stereo; `speed` is the tip's speed in each frame."""
    noise = np.random.default_rng(33)
    total = SECONDS * RATE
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

    def pluck(hz: float, seconds: float = 2.6) -> np.ndarray:
        period = int(RATE / hz)
        table = np.convolve(noise.uniform(-1, 1, period), np.ones(4) / 4, mode="same")
        voice = np.empty(int(seconds * RATE))
        for first in range(0, len(voice), period):
            voice[first : first + period] = table[: len(voice) - first]
            table = 0.497 * (table + np.roll(table, -1))
        return voice * np.minimum(1.0, (len(voice) - np.arange(len(voice))) / (0.4 * RATE))

    drag = np.interp(clock, np.arange(len(speed)) / FPS, np.clip(speed / 28, 0, 1) ** 0.6)
    drag = np.convolve(drag, np.ones(2400) / 2400, mode="same")
    put(0, band(900, 5200, total) * drag * (0.75 + 0.25 * band(8, 30, total)), 0.16)
    wind = band(120, 700, total) * (0.3 + 0.7 * np.clip((clock - 10.5) / 3, 0, 1)) * (0.7 + 0.3 * np.sin(clock * 1.3))
    put(0, wind, 0.09)
    # D minor pentatonic; a note as each thing is finished, then a run while the picture opens.
    notes = [(0.0, 293.7), (0.75, 440.0), (1.5, 392.0), (2.25, 349.2), (3.0, 440.0), (3.75, 523.3), (4.5, 392.0), (5.6, 349.2),
             (6.25, 440.0), (6.9, 587.3), (7.65, 523.3), (8.4, 698.5), (9.0, 440.0), (9.5, 392.0), (10.1, 523.3), (10.7, 587.3),
             (11.2, 293.7), (11.55, 349.2), (11.9, 392.0), (12.25, 440.0), (12.6, 523.3), (12.95, 587.3), (13.4, 698.5),
             (14.1, 587.3), (14.8, 440.0), (15.4, 523.3), (16.0, 880.0), (16.6, 698.5), (17.0, 587.3),
             (19.1, 587.3), (19.5, 698.5), (20.0, 880.0), (20.7, 587.3)]
    for index, (at, hz) in enumerate(notes):
        put(at, pluck(hz), 0.34, 0.25 * np.sin(index * 2.1))
    for at, hz in [(0.0, 146.8), (3.75, 130.8), (7.5, 116.5), (11.2, 146.8), (13.4, 196.0), (16.0, 146.8), (20.0, 146.8)]:
        put(at, pluck(hz, 3.6), 0.3)
    for beat in range(9):
        at = 17.6 + beat / 2.4
        flap = band(150, 1100, int(0.24 * RATE))
        put(at, flap * np.sin(np.linspace(0, np.pi, len(flap))) ** 2, 0.34 * (1 - beat / 11), -0.3 + beat * 0.08)
    knock = np.arange(int(0.5 * RATE)) / RATE
    put(18.75, np.sin(2 * np.pi * 92 * knock) * np.exp(-knock * 14) + band(300, 2000, len(knock)) * np.exp(-knock * 45) * 0.5, 0.55)

    mix = mix[:total]
    mix *= np.minimum(1.0, (SECONDS - clock) / 0.4)[:, None]
    mix /= np.abs(mix).max()
    with wave.open(str(path), "wb") as out:
        out.setnchannels(2)
        out.setsampwidth(2)
        out.setframerate(RATE)
        out.writeframes((mix * 30000).astype("<i2").tobytes())


def main() -> None:
    """Compile the renderer, then encode its lettered frames with the draft track, or sheet a few of them."""
    parser = argparse.ArgumentParser()
    parser.add_argument("--stills", help="comma-separated seconds")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as work:
        binary, track = Path(work) / "ink", Path(work) / "track.wav"
        subprocess.run(["g++", "-O3", "-march=native", "-ffast-math", "-fopenmp", "-std=c++20", str(HERE / "ink.cpp"), "-o",
                        str(binary)], check=True)

        def shot(first: int, count: int) -> subprocess.Popen[bytes]:
            return subprocess.Popen([str(binary), str(first), str(count)], stdout=subprocess.PIPE)

        def read(renderer: subprocess.Popen[bytes], number: int) -> Image.Image:
            raw = renderer.stdout.read(W * H * 3)
            if len(raw) != W * H * 3:
                raise SystemExit(f"the renderer stopped at frame {number}")
            image = Image.frombytes("RGB", (W, H), raw).convert("RGBA")
            image.alpha_composite(letter(number / FPS))
            return image.convert("RGB")

        if args.stills:
            numbers = [int(float(t) * FPS) for t in args.stills.split(",")]
            sheet = Image.new("RGB", (366 * 4, 646 * ((len(numbers) + 3) // 4)), "gray")
            for index, number in enumerate(numbers):
                sheet.paste(read(shot(number, 1), number).resize((360, 640)), (366 * (index % 4), 646 * (index // 4)))
            sheet.save(Path(tempfile.gettempdir()) / "v33-stills.jpg", quality=85)
            return
        speed = subprocess.run([str(binary), "speed"], check=True, capture_output=True, text=True).stdout.split()
        sound(track, np.array(speed, dtype=float))
        renderer = shot(0, SECONDS * FPS)
        encoder = subprocess.Popen(
            ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
             "-i", str(track), "-vf", "scale=out_color_matrix=bt709:out_range=tv", "-af",
             "loudnorm=I=-14:TP=-2:LRA=11", "-ar", str(RATE), "-c:v", "libx264", "-preset", "slow", "-crf", "21", "-maxrate",
             "3900k", "-bufsize", "7800k", "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709",
             "-color_trc", "bt709", "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", str(OUT)],
            stdin=subprocess.PIPE)
        for number in range(SECONDS * FPS):
            encoder.stdin.write(read(renderer, number).tobytes())
        encoder.stdin.close()
        if encoder.wait() or renderer.wait():
            raise SystemExit("the render or the encode failed")
    print(f"{OUT} {OUT.stat().st_size / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
