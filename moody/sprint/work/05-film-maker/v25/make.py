# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V25, "One street, six looks": build `street.cpp`, caption its frames, play its draft tune, and encode.

    python3 moody/sprint/work/05-film-maker/v25/make.py [--stills 0.5,4,7]

24 s at 30 fps, cut on a 120 bpm grid: six looks of three seconds, one look a beat for three seconds, and the end
card. `--stills` writes a sheet of those moments beside the work folder's temporary files instead of the film.
"""

import argparse
import subprocess
import tempfile
import wave
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "media" / "V25.mp4"
W, H, FPS, SECONDS = 1080, 1920, 30, 24
DISPLAY = "/usr/share/fonts/truetype/archivo-black/ArchivoBlack-Regular.ttf"
LOOKS = ["in clay", "in neon rain", "in ink", "in cut paper", "as a blueprint", "in pixels"]


def pill(draw: ImageDraw.ImageDraw, text: str, y: int, size: int, fill: str, back: tuple[int, int, int, int]) -> None:
    """One centered line on a rounded plate, shrunk until it keeps inside the side margins."""
    font = ImageFont.truetype(DISPLAY, size)
    while font.getlength(text) > 780:
        size -= 4
        font = ImageFont.truetype(DISPLAY, size)
    half = font.getlength(text) / 2
    draw.rounded_rectangle((515 - half - 34, y, 515 + half + 34, y + size + 48), 30, fill=back)
    draw.text((515, y + 24 + size / 2), text, font=font, fill=fill, anchor="mm")


def caption(t: float) -> Image.Image | None:
    """The words over the frame at `t`, as a transparent layer."""
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer)
    dark, light = (18, 16, 26, 225), (255, 250, 240, 245)
    if t < 18:
        index = int(t // 3)
        since = t - 3 * index
        pop = int(22 * max(0.0, 1 - since / 0.2))
        if index == 0:
            pill(draw, "ONE STREET", 290, 92, "#fffaf0", dark)
            if t >= 0.5:
                pill(draw, LOOKS[0], 450, 62, "#12101a", light)
        else:
            pill(draw, LOOKS[index], 330 + pop, 70, "#fffaf0", dark)
    elif t < 21:
        pill(draw, "SAME STREET", 330, 84, "#fffaf0", dark)
    else:
        draw.rectangle((0, 0, W, H), fill=(18, 16, 26, int(130 * min(1.0, (t - 21) / 0.3))))
        pill(draw, "Drawn in code", 500, 88, "#fffaf0", dark)
        if t >= 21.5:
            pill(draw, "with Moody", 660, 88, "#fffaf0", dark)
        if t >= 22:
            pill(draw, "Open moody.tools", 930, 74, "#12101a", (255, 209, 102, 255))
    return layer


def tune(path: Path) -> None:
    """A draft score on the cut's grid, one lead voice for each look, as 48 kHz stereo."""
    rate = 48000
    mix = np.zeros((SECONDS * rate + rate, 2))
    noise = np.random.default_rng(25)

    def put(at: float, sound: np.ndarray, gain: float, pan: float = 0.0) -> None:
        start = int(at * rate)
        sound = sound[: len(mix) - start]
        mix[start : start + len(sound), 0] += sound * gain * (1 - pan)
        mix[start : start + len(sound), 1] += sound * gain * (1 + pan)

    def clock(seconds: float) -> np.ndarray:
        return np.arange(int(seconds * rate)) / rate

    def voice(look: int, freq: float) -> np.ndarray:
        t = clock(0.6)
        a = 2 * np.pi * freq * t
        attack = np.minimum(1, t / 0.004)
        if look == 0:  # wooden mallet
            return attack * (np.sin(a) * np.exp(-t * 9) + 0.4 * np.sin(4 * a) * np.exp(-t * 28))
        if look == 1:  # detuned synth
            saw = sum(2 * ((freq * d * t) % 1) - 1 for d in (0.995, 1.0, 1.006)) / 3
            return attack * np.convolve(saw, np.ones(14) / 14, "same") * np.exp(-t * 4)
        if look == 2:  # plucked string
            period = int(rate / freq)
            buffer = noise.uniform(-1, 1, period)
            out = np.empty(len(t))
            for i in range(len(t)):
                k = i % period
                out[i] = buffer[k]
                buffer[k] = 0.497 * (buffer[k] + buffer[(k + 1) % period])
            return out
        if look == 3:  # reed
            wobble = a + 0.6 * np.sin(2 * np.pi * 5.5 * t)
            return attack * (np.sin(wobble) + 0.35 * np.sin(2 * wobble) + 0.25 * np.sin(3 * wobble)) * np.exp(-t * 3.5) * 0.7
        if look == 4:  # glass tick
            return attack * np.sin(2 * a + 1.5 * np.sin(3 * a) * np.exp(-t * 18)) * np.exp(-t * 11)
        return attack * np.sign(np.sin(a)) * np.exp(-t * 7) * 0.45  # chip square

    scale = [392.0, 440.0, 523.25, 587.33, 659.25, 783.99]
    phrase = [0, 2, 4, 3, 2, 4, 5, 4, 3, 1, 2, 0]
    roots = [98.0, 98.0, 130.81, 146.83]
    for step in range(SECONDS * 4):
        at = step / 4
        look = int(at // 3) if at < 18 else int((at - 18) / 0.5) % 6 if at < 21 else 0
        if at < 22.5 and step % 2 == 0:
            note = scale[phrase[(step // 2) % len(phrase)]]
            put(at, voice(look, note), 0.22, 0.25 * np.sin(step))
        if at < 22.5:
            t = clock(0.05)
            put(at, noise.uniform(-1, 1, len(t)) * np.exp(-t * 90), 0.05 if step % 4 == 2 else 0.025, 0.4)
        if step % 2 == 0 and at < 22.5:
            t = clock(0.22)
            put(at, np.sin(2 * np.pi * (52 * t + 70 * (1 - np.exp(-t * 28)) / 28)) * np.exp(-t * 14), 0.5)
            u = clock(0.45)
            root = roots[(step // 8) % 4]
            put(at + 0.25, (np.sin(2 * np.pi * root * u) + 0.3 * np.sin(4 * np.pi * root * u)) * np.exp(-u * 6) * np.minimum(1, u / 0.01), 0.2)
    for cut in [3, 6, 9, 12, 15, 18, 21]:
        t = clock(0.35)
        swell = noise.uniform(-1, 1, len(t)) * (t / 0.35) ** 3
        put(cut - 0.35, np.convolve(swell, np.ones(6) / 6, "same"), 0.18)
    t = clock(3.0)
    rain = np.convolve(noise.uniform(-1, 1, len(t)), np.ones(5) / 5, "same")
    put(3.0, rain * np.minimum(1, np.minimum(t / 0.05, (3 - t) / 0.1)), 0.09)
    u = clock(2.8)
    chord = sum(np.sin(2 * np.pi * f * u) for f in (261.63, 329.63, 392.0, 523.25)) * np.exp(-u * 1.3) * np.minimum(1, u / 0.01)
    put(21.0, chord, 0.13)
    mix = mix[: SECONDS * rate]
    mix *= 0.8 / np.abs(mix).max()
    with wave.open(str(path), "wb") as file:
        file.setnchannels(2)
        file.setsampwidth(2)
        file.setframerate(rate)
        file.writeframes((mix * 32767).astype("<i2").tobytes())


def frames(binary: Path, first: int, count: int):
    """The captioned frames from `first`, as PIL images."""
    with subprocess.Popen([str(binary), str(first), str(count), str(W)], stdout=subprocess.PIPE) as process:
        assert process.stdout
        for index in range(first, first + count):
            raw = process.stdout.read(W * H * 3)
            if len(raw) != W * H * 3:
                raise RuntimeError(f"the renderer stopped at frame {index}")
            image = Image.frombytes("RGB", (W, H), raw).convert("RGBA")
            layer = caption(index / FPS)
            if layer:
                image.alpha_composite(layer)
            yield image.convert("RGB")


def main() -> None:
    """Render the film, or a sheet of stills."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stills")
    arguments = parser.parse_args()
    work = Path(tempfile.gettempdir()) / "v25"
    work.mkdir(exist_ok=True)
    binary = work / "street"
    subprocess.run(["g++", "-O3", "-march=native", "-ffast-math", "-fopenmp", "-std=c++20", str(HERE / "street.cpp"), "-o", str(binary)], check=True)
    if arguments.stills:
        times = [float(t) for t in arguments.stills.split(",")]
        sheet = Image.new("RGB", (360 * min(6, len(times)), 640 * ((len(times) + 5) // 6)))
        for i, t in enumerate(times):
            image = next(frames(binary, int(t * FPS), 1))
            sheet.paste(image.resize((360, 640), Image.Resampling.LANCZOS), (360 * (i % 6), 640 * (i // 6)))
        sheet.save(work / "stills.jpg", quality=90)
        print(work / "stills.jpg")
        return
    master, score = work / "master.mp4", work / "score.wav"
    tune(score)
    encoder = subprocess.Popen(
        ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
         "-c:v", "libx264", "-preset", "veryfast", "-crf", "12", "-pix_fmt", "yuv420p", str(master)],
        stdin=subprocess.PIPE,
    )
    assert encoder.stdin
    for image in frames(binary, 0, SECONDS * FPS):
        encoder.stdin.write(image.tobytes())
    encoder.stdin.close()
    if encoder.wait():
        raise RuntimeError("ffmpeg failed on the master")
    video = ["-c:v", "libx264", "-preset", "slow", "-b:v", "3600k", "-maxrate", "6000k", "-bufsize", "7200k", "-pix_fmt", "yuv420p",
             "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-passlogfile", str(work / "pass")]
    scale = ["-vf", "scale=out_color_matrix=bt709:out_range=tv"]
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(master), *scale, *video, "-pass", "1", "-an", "-f", "null", "-"], check=True)
    OUT.parent.mkdir(exist_ok=True)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(master), "-i", str(score), *scale, *video, "-pass", "2",
                    "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-ar", "48000", "-c:a", "aac", "-b:a", "192k",
                    "-movflags", "+faststart", str(OUT)], check=True)
    print(OUT)


if __name__ == "__main__":
    main()
