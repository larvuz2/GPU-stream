# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Render V02: the shader, its words and depth gauge, the voice and a synthesized wind, into one film.

    /opt/moody-tools/bin/python moody/sprint/work/03-shader-artist/v02/make.py [--clip c.mp4] [--scale 0.75]
    /opt/moody-tools/bin/python moody/sprint/work/03-shader-artist/v02/make.py --still 0,4.5,24 --still-out s.jpg

The times in `LINES` follow `v02.glsl`'s: Earth is beside the storm from 3 to 7 s and the camera falls
from 11 s. The sound is a draft for the Sound designer to mix.
"""

from __future__ import annotations

import argparse
import re
import subprocess
import tempfile
from pathlib import Path

import numpy as np
import soundfile
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
MEDIA = HERE.parent / "media"
SHADE = ROOT / "moody/marketing/ads/split-chat/shade.ts"
FPS, SECONDS, RATE = 30, 30.0, 48000
CENTER_X = 515
WHITE, DIM, WARM, LIME = (255, 255, 255), (205, 196, 190), (255, 176, 112), (198, 255, 61)
# When each line is said, what is said, and what the caption shows.
LINES = (
    (0.1, "This storm on Jupiter is wider than Earth.", ""),
    (3.2, "Here is Earth, at the same scale.", "Here is Earth, at the same scale."),
    (6.7, "Its outer winds pass six hundred kilometers an hour.", "Its outer winds pass 600 kilometers an hour."),
    (10.4, "Now go in.", "Now go in."),
    (12.0, "First, clouds of ammonia ice.", "First, clouds of ammonia ice."),
    (15.1, "Deeper, clouds that scientists think hold water.", "Deeper, clouds that scientists think hold water."),
    (18.4, "The Juno probe traced this storm at least three hundred and fifty kilometers down.", "The Juno probe traced this storm at least 350 kilometers down."),
    (23.2, "About as deep as the space station flies high.", "About as deep as the space station flies high."),
    (26.4, "This film was drawn in code. Open moody dot tools.", ""),
)
# Seconds and the gauge's kilometers below the cloud tops.
DEPTHS = ((11.8, 0.0), (14.8, 30.0), (17.2, 70.0), (18.6, 90.0), (22.4, 350.0))


def font(name: str, size: int) -> ImageFont.FreeTypeFont:
    """The installed font that fontconfig gives for `name`."""
    path = subprocess.run(["fc-match", "-f", "%{file}", name], capture_output=True, text=True, check=True).stdout
    return ImageFont.truetype(path, size)


TITLE, CAPTION, ADDRESS = font("Archivo Black", 68), font("Archivo Black", 46), font("Archivo Black", 76)
BIG, LABEL, NOTE = font("IBM Plex Mono:bold", 96), font("IBM Plex Mono:bold", 32), font("IBM Plex Mono", 26)
BAR = font("IBM Plex Mono:bold", 38)


def ramp(t: float, on: float, off: float, fade: float = 0.3) -> float:
    """Opacity of something shown from `on` to `off` seconds."""
    return max(0.0, min(1.0, (t - on) / fade, (off - t) / fade))


def wrap(text: str, face: ImageFont.FreeTypeFont, width: int = 800) -> list[str]:
    """`text` in lines no wider than `width` pixels."""
    lines = [""]
    for word in text.split():
        longer = f"{lines[-1]} {word}".strip()
        if face.getlength(longer) <= width or not lines[-1]:
            lines[-1] = longer
        else:
            lines.append(word)
    return lines


def veil(t: float) -> np.ndarray:
    """A soft darkening behind the words at the top and bottom, so they read over bright cloud."""
    y = np.arange(1920.0)
    bottom = np.clip((y - 1220) / 160, 0, 1) * np.clip((1720 - y) / 180, 0, 1) * 150
    top = np.clip((y - 180) / 100, 0, 1) * np.clip((640 - y) / 160, 0, 1) * 130 * max(ramp(t, -1.0, 3.1), ramp(t, 11.8, 23.0))
    pixels = np.zeros((1920, 1080, 4), np.uint8)
    pixels[..., 0] = 12
    pixels[..., 1] = 6
    pixels[..., 3] = np.maximum(bottom, top)[:, None].astype(np.uint8)
    return pixels


def overlay(t: float, captions: list[tuple[float, float, str]]) -> Image.Image:
    """The words, gauge, and comparison of the frame at `t`, on a clear ground."""
    picture = Image.fromarray(veil(t), "RGBA")

    def layer(alpha: float, draw_on) -> None:
        if alpha <= 0:
            return
        sheet = Image.new("RGBA", picture.size, (0, 0, 0, 0))
        draw_on(ImageDraw.Draw(sheet))
        sheet.putalpha(sheet.getchannel("A").point(lambda a: int(a * alpha)))
        picture.alpha_composite(sheet)

    def word(draw: ImageDraw.ImageDraw, y: float, text: str, face: ImageFont.FreeTypeFont, color: tuple[int, int, int], x: float = CENTER_X, anchor: str = "mm") -> None:
        draw.text((x, y), text, font=face, fill=color, anchor=anchor, stroke_width=3, stroke_fill=(14, 6, 4))

    def title(draw: ImageDraw.ImageDraw) -> None:
        word(draw, 330, "THIS STORM IS", TITLE, WHITE)
        word(draw, 415, "WIDER THAN EARTH", TITLE, WARM)

    layer(ramp(t, -1.0, 3.05), title)
    for on, off, text in captions:
        lines = wrap(text, CAPTION) if text else []

        def caption(draw: ImageDraw.ImageDraw, lines: list[str] = lines) -> None:
            for index, line in enumerate(lines):
                word(draw, 1400 + 58 * index - 29 * (len(lines) - 1), line, CAPTION, WHITE)

        layer(ramp(t, on, off, 0.18), caption)

    km = float(np.interp(t, [at for at, _ in DEPTHS], [value for _, value in DEPTHS]))
    name = next((text for on, off, text in ((12.0, 15.0, "ammonia ice"), (15.1, 18.3, "water, scientists think"), (18.4, 23.0, "inside the storm")) if on <= t < off), "")

    def gauge(draw: ImageDraw.ImageDraw) -> None:
        word(draw, 300, "DEPTH BELOW THE CLOUD TOPS", LABEL, DIM)
        word(draw, 390, f"{km:.0f} km", BIG, WHITE)
        word(draw, 475, name, LABEL, WARM)

    layer(ramp(t, 11.8, 23.0), gauge)

    def compare(draw: ImageDraw.ImageDraw) -> None:
        # One scale for both bars: 1.5 pixels a kilometer.
        x, scale = 140, 1.5
        draw.rounded_rectangle((100, 560, 930, 1080), 28, fill=(10, 5, 5, 215))
        word(draw, 630, "THE STORM, DOWN", BAR, DIM, x, "lm")
        draw.rectangle((x, 670, x + 350 * scale, 730), fill=WARM)
        for stripe in range(int(350 * scale), int(500 * scale), 18):
            draw.rectangle((x + stripe + 8, 670, x + stripe + 16, 730), fill=(150, 90, 55))
        word(draw, 772, "350 km, maybe up to 500", BAR, WHITE, x, "lm")
        word(draw, 870, "THE SPACE STATION, UP", BAR, DIM, x, "lm")
        draw.rectangle((x, 910, x + 420 * scale, 970), fill=(150, 200, 255))
        word(draw, 1014, "about 420 km", BAR, WHITE, x, "lm")

    layer(ramp(t, 23.1, 26.2), compare)

    def end(draw: ImageDraw.ImageDraw) -> None:
        word(draw, 1330, "This film was drawn in code.", CAPTION if CAPTION.getlength("This film was drawn in code.") <= 800 else LABEL, WHITE)
        word(draw, 1425, "open moody.tools", ADDRESS, LIME)

    layer(ramp(t, 26.3, 32.0), end)
    layer(1.0, lambda draw: word(draw, 1525, "Colors and clouds are drawn, not photographed", NOTE, DIM))
    return picture


def speak(work: Path) -> tuple[np.ndarray, list[tuple[float, float, str]]]:
    """The voice track at the film's rate, and each caption with its stretch of the film."""
    track = np.zeros(int(SECONDS * RATE))
    captions: list[tuple[float, float, str]] = []
    for index, (at, line, shown) in enumerate(LINES):
        script = work / f"l{index}.txt"
        script.write_text(line, encoding="utf-8")
        subprocess.run(["/opt/moody-tools/bin/python", ROOT / "moody/sprint/tools/say.py", script, "--out", work / f"l{index}", "--speed", "1.08"], check=True, capture_output=True)
        said, rate = soundfile.read(work / f"l{index}.wav")
        seconds = len(said) / rate
        limit = LINES[index + 1][0] if index + 1 < len(LINES) else SECONDS
        print(f"line {index}: {at} to {at + seconds:.2f}, next at {limit}")
        said = np.interp(np.arange(int(seconds * RATE)) / RATE, np.arange(len(said)) / rate, said)
        start = int(at * RATE)
        said = said[: len(track) - start]
        track[start : start + len(said)] += said
        captions.append((at, min(at + seconds + 0.6, limit), shown))
    return track, captions


def band(noise: np.ndarray, low: float, high: float) -> np.ndarray:
    """`noise` with only the frequencies from `low` to `high` hertz, at a peak of 1."""
    spectrum = np.fft.rfft(noise)
    f = np.fft.rfftfreq(len(noise), 1 / RATE)
    spectrum *= np.clip((f - low) / (low * 0.3 + 1), 0, 1) * np.clip((high - f) / (high * 0.3), 0, 1)
    out = np.fft.irfft(spectrum, len(noise))
    return out / np.max(np.abs(out))


def sound(voice: np.ndarray) -> np.ndarray:
    """Wind that sinks in pitch with the fall, a low drone, a tone for Earth, and the voice."""
    t = np.arange(len(voice)) / RATE
    noise = np.random.default_rng(2).standard_normal(len(voice))
    high, low = band(noise, 300, 2400), band(noise, 40, 260)
    deep = np.clip((t - 11.0) / 12.0, 0, 1)
    swell = 0.7 + 0.3 * np.sin(2 * np.pi * 0.23 * t) * np.sin(2 * np.pi * 0.11 * t + 1)
    wind = swell * (high * (0.25 + 0.55 * np.clip(t / 11, 0, 1)) * (1 - 0.8 * deep) + low * (0.4 + 0.8 * deep))
    wind += high * 0.9 * np.exp(-(((t - 11.4) / 0.6) ** 2))
    drone = sum(a * np.sin(2 * np.pi * f * t) for f, a in ((55, 0.5), (55.35, 0.4), (82.4, 0.2), (110.2, 0.12)))
    since = np.clip(t - 3.1, 0, None)
    bell = (t >= 3.1) * np.exp(-since / 1.1) * np.minimum(since / 0.02, 1) * (np.sin(2 * np.pi * 440 * t) + 0.5 * np.sin(2 * np.pi * 659.3 * t))
    bed = 0.16 * wind + 0.09 * drone + 0.07 * bell
    bed *= np.clip(0.4 + t / 0.05, 0, 1) * np.clip((SECONDS - t) / 0.5, 0, 1)
    loud = np.convolve(np.abs(voice), np.ones(4800) / 4800, mode="same")
    duck = 1 - 0.55 * np.clip(loud / 0.04, 0, 1)
    return 0.75 * voice / np.max(np.abs(voice)) + duck * bed


def master(raw: Path, out: Path) -> None:
    """Gain to -14 LUFS from a measuring pass, with a limiter that keeps peaks under -1 dBTP."""
    heard = subprocess.run(["ffmpeg", "-hide_banner", "-i", raw, "-af", "ebur128", "-f", "null", "-"], capture_output=True, text=True, check=True).stderr
    gain = -13.4 - float(re.findall(r"I:\s+(-?[\d.]+) LUFS", heard)[-1])
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", raw, "-af", f"volume={gain:.2f}dB,alimiter=limit=0.74:attack=3:release=60:level=false", "-ar", str(RATE), out], check=True)


def main() -> None:
    """Render stills for checking, or the whole film."""
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--still")
    parser.add_argument("--still-out", default="stills.jpg")
    parser.add_argument("--scale", default="0.75")
    parser.add_argument("--clip", help="a shader clip already rendered, to redo only words and sound")
    arguments = parser.parse_args()
    with tempfile.TemporaryDirectory() as folder:
        work = Path(folder)
        voice, captions = speak(work)
        if arguments.still:
            times = [float(value) for value in arguments.still.split(",")]
            sheet = Image.new("RGB", (440 * len(times) - 8, 768), (110, 110, 110))
            for index, t in enumerate(times):
                subprocess.run(["node", SHADE, HERE / "v02.glsl", "--still", str(t), "--out", work / "s.png", "--scale", "0.4"], check=True, capture_output=True)
                frame = Image.open(work / "s.png").convert("RGBA").resize((1080, 1920), Image.LANCZOS)
                frame.alpha_composite(overlay(t, captions))
                sheet.paste(frame.convert("RGB").resize((432, 768), Image.LANCZOS), (440 * index, 0))
            sheet.save(arguments.still_out, quality=90)
            return
        soundfile.write(work / "raw.wav", sound(voice), RATE, subtype="FLOAT")
        master(work / "raw.wav", work / "mix.wav")
        clip = Path(arguments.clip) if arguments.clip else work / "clip.mp4"
        if not arguments.clip:
            subprocess.run(["node", SHADE, HERE / "v02.glsl", "--seconds", str(SECONDS), "--out", clip, "--scale", arguments.scale], check=True)
        MEDIA.mkdir(exist_ok=True)
        encoder = subprocess.Popen(
            ["ffmpeg", "-v", "error", "-y", "-i", clip, "-f", "rawvideo", "-pix_fmt", "rgba", "-s", "1080x1920", "-r", str(FPS), "-i", "-", "-i", work / "mix.wav",
             "-filter_complex", "[0:v]scale=1080:1920:flags=lanczos:in_color_matrix=bt709:out_color_matrix=bt709[bg];[bg][1:v]overlay=format=auto,format=yuv420p[v]",
             "-map", "[v]", "-map", "2:a", "-c:v", "libx264", "-preset", "slow", "-crf", "22", "-maxrate", "2900k", "-bufsize", "5800k",
             "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-c:a", "aac", "-b:a", "192k", "-t", str(SECONDS), "-movflags", "+faststart", MEDIA / "V02.mp4"],
            stdin=subprocess.PIPE,
        )
        assert encoder.stdin is not None
        for index in range(int(SECONDS * FPS)):
            encoder.stdin.write(overlay(index / FPS, captions).tobytes())
        encoder.stdin.close()
        if encoder.wait():
            raise SystemExit("ffmpeg failed")


if __name__ == "__main__":
    main()
