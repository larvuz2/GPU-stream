# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Render V06: the ink shader, its titles and three color chips, and a draft sound, into one looping video.

    /opt/moody-tools/bin/python moody/sprint/work/03-shader-artist/v06/make.py [--still 0,1,2] [--clip c.mp4]

The picture and the sound are both functions of the time modulo the video's length, so the last frame leads into
the first: whatever rings past the end of the sound is added to its start.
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
FPS, ACT, SECONDS, RATE = 30, 6.0, 18.0, 48000
# The shader's three colors, as they come out on screen.
NAVY, CORAL, CREAM, WHITE = (14, 22, 61), (255, 84, 66), (255, 232, 189), (255, 255, 255)
CHIPS = (NAVY, CORAL, CREAM)
CENTER = 525


def font(name: str, size: int) -> ImageFont.FreeTypeFont:
    """The installed font that fontconfig gives for `name`."""
    path = subprocess.run(["fc-match", "-f", "%{file}", name], capture_output=True, text=True, check=True).stdout
    return ImageFont.truetype(path, size)


TITLE, LINE = font("Archivo Black", 170), font("Archivo Black", 90)
ADDRESS = font("Archivo Black", 100)
SMALL, HEX = font("Archivo Black", 46), font("IBM Plex Mono:semibold", 34)


def ramp(u: float, on: float, off: float, fade: float = 0.25) -> float:
    """Opacity of something shown from `on` to `off` seconds."""
    return max(0.0, min(1.0, (u - on) / fade, (off - u) / fade))


def chips(draw: ImageDraw.ImageDraw, pouring: int) -> None:
    """The three colors and their codes on a white card, the one now pouring ringed."""
    draw.rounded_rectangle((175, 1430, 875, 1548), 34, fill=(*WHITE, 245), outline=(*NAVY, 60), width=2)
    for index, color in enumerate(CHIPS):
        x = 295 + 230 * index
        if index == pouring:
            draw.ellipse((x - 36, 1436, x + 36, 1508), outline=(*NAVY, 255), width=6)
        draw.ellipse((x - 26, 1446, x + 26, 1498), fill=(*color, 255), outline=(*NAVY, 90), width=2)
        draw.text((x, 1528), "#%02X%02X%02X" % color, font=HEX, fill=(*NAVY, 255), anchor="mm")


def overlay(t: float) -> Image.Image:
    """The words and chips of the frame at `t`, on a clear ground."""
    t %= SECONDS
    act, u = int(t / ACT), t % ACT
    picture = Image.new("RGBA", (1080, 1920), (0, 0, 0, 0))
    draw = ImageDraw.Draw(picture)

    def word(y: float, text: str, face: ImageFont.FreeTypeFont, color: tuple[int, int, int], alpha: float, edge: tuple[int, int, int] | None = None) -> None:
        if alpha > 0:
            solid = int(255 * alpha)
            draw.text((CENTER, y), text, font=face, fill=(*color, solid), anchor="mm", stroke_width=4 if edge else 0, stroke_fill=(*edge, solid) if edge else None)

    chips(draw, (act + 1) % 3)
    shown = ramp(u, 4.15, 5.85)
    lift = 30 * (1 - min(max((u - 4.15) / 0.5, 0.0), 1.0)) ** 3
    # One caption, on a plate so the ink never runs through its words.
    caption = ramp(u, 0.35, 3.0) if act == 0 else 0.0
    if caption > 0:
        draw.rounded_rectangle((100, 280, 950, 390), 34, fill=(*WHITE, int(245 * caption)))
        word(335, "your three colors, one loop", SMALL, NAVY, caption)
    # A title for an invented festival on the first two pages, to show what a page is for.
    if act == 0:
        word(800 + lift, "Lantern", TITLE, WHITE, shown)
        word(975 + lift, "Tide", TITLE, WHITE, shown)
        word(1130 + lift, "an example title", SMALL, WHITE, shown)
    elif act == 1:
        word(800 + lift, "June", TITLE, NAVY, shown)
        word(975 + lift, "12 to 14", TITLE, NAVY, shown)
        word(1130 + lift, "an example date", SMALL, NAVY, shown)
    else:
        word(790 + lift, "drawn in code", SMALL, CREAM, shown)
        word(910 + lift, "open", LINE, CREAM, shown)
        word(1030 + lift, "moody.tools", ADDRESS, (198, 255, 61), shown)
    return picture


def sound(path: Path) -> None:
    """Write the draft sound: each act's drop, the rush of its pour, and a chord as its page settles, on a soft pad."""
    n, tail = int(SECONDS * RATE), int(3 * RATE)
    time = np.arange(n) / RATE
    random = np.random.default_rng(6)
    # Every pad frequency completes whole cycles in the video's length, so the loop has no click.
    pad = sum(np.sin(2 * np.pi * round(f * SECONDS) / SECONDS * time) * a for f, a in ((110.0, 0.09), (165.0, 0.06), (220.3, 0.035), (277.2, 0.02)))
    pad *= 0.85 + 0.15 * np.sin(2 * np.pi * time / ACT)
    stereo = np.zeros((n + tail, 2))
    stereo[:n] = pad[:, None]

    def add(at: float, wave: np.ndarray, pan: float = 0.5) -> None:
        first = int(at * RATE)
        stereo[first : first + len(wave)] += wave[:, None] * np.array((2 - 2 * pan, 2 * pan))

    for act, root in enumerate((440.0, 493.9, 392.0)):
        start = act * ACT
        local = np.arange(int(0.5 * RATE)) / RATE
        plink = np.sin(2 * np.pi * (root * local + 1.6 * root * 0.03 * (1 - np.exp(-local / 0.03)))) * np.exp(-local * 11) * np.minimum(local / 0.004, 1)
        add(start + 0.30, 0.45 * plink)
        add(start + 0.02, 0.10 * plink[: int(0.12 * RATE)])
        length = int(4.0 * RATE)
        local = np.arange(length) / RATE
        noise = np.convolve(random.standard_normal(length), np.ones(40) / 40, mode="same")
        swell = np.interp(local, (0, 0.3, 1.0, 2.0, 3.3, 4.0), (0, 0.5, 0.25, 0.3, 1.0, 0))
        add(start + 0.3, 0.55 * noise * swell, 0.35 + 0.15 * act)
        local = np.arange(int(2.4 * RATE)) / RATE
        chord = sum(np.sin(2 * np.pi * root * k * local) for k in (1.0, 1.2599, 1.4983, 2.0))
        add(start + 4.1, 0.055 * chord * np.exp(-local * 1.7) * np.minimum(local / 0.02, 1))
    stereo[:tail] += stereo[n:]
    soundfile.write(path, stereo[:n], RATE, subtype="FLOAT")


def master(raw: Path, out: Path) -> None:
    """Gain to -14 LUFS from a measuring pass, with a limiter that keeps peaks under -1 dBTP."""
    heard = subprocess.run(["ffmpeg", "-hide_banner", "-i", raw, "-af", "ebur128", "-f", "null", "-"], capture_output=True, text=True, check=True).stderr
    gain = -13.8 - float(re.findall(r"I:\s+(-?[\d.]+) LUFS", heard)[-1])
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", raw, "-af", f"volume={gain:.2f}dB,alimiter=limit=0.74:attack=3:release=60:level=false", "-ar", str(RATE), out], check=True)


def encode(clip: Path, mix: Path) -> None:
    """Lay the words over the shader's clip and write the video.

    The two meet as RGB, converted with the BT.709 matrix both ways: blending them as YUV with ffmpeg's `overlay`
    shifts every color, and the chips name theirs.
    """
    decoder = subprocess.Popen(
        ["ffmpeg", "-v", "error", "-i", clip, "-vf", "scale=1080:1920:flags=lanczos:in_color_matrix=bt709,format=rgb24", "-f", "rawvideo", "-"],
        stdout=subprocess.PIPE,
    )
    MEDIA.mkdir(exist_ok=True)
    encoder = subprocess.Popen(
        ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "1080x1920", "-r", str(FPS), "-i", "-", "-i", mix,
         "-map", "0:v", "-map", "1:a", "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p",
         "-c:v", "libx264", "-preset", "slow", "-crf", "20", "-maxrate", "4500k", "-bufsize", "9000k",
         "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-c:a", "aac", "-b:a", "192k", "-t", str(SECONDS),
         "-movflags", "+faststart", MEDIA / "V06.mp4"],
        stdin=subprocess.PIPE,
    )
    assert decoder.stdout is not None and encoder.stdin is not None
    for index in range(int(SECONDS * FPS)):
        picture = Image.frombytes("RGB", (1080, 1920), decoder.stdout.read(1080 * 1920 * 3)).convert("RGBA")
        picture.alpha_composite(overlay(index / FPS))
        encoder.stdin.write(picture.convert("RGB").tobytes())
    encoder.stdin.close()
    if encoder.wait() or decoder.wait():
        raise SystemExit("ffmpeg failed")


def main() -> None:
    """Render stills for checking, or the whole video."""
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--still")
    parser.add_argument("--still-out", default="stills.jpg")
    parser.add_argument("--scale", default="0.8")
    parser.add_argument("--clip", help="a shader clip already rendered, to redo only words and sound")
    arguments = parser.parse_args()
    with tempfile.TemporaryDirectory() as folder:
        work = Path(folder)
        if arguments.still:
            times = [float(value) for value in arguments.still.split(",")]
            sheet = Image.new("RGB", (440 * min(len(times), 6) - 8, 776 * ((len(times) + 5) // 6) - 8), (110, 110, 110))
            for index, t in enumerate(times):
                subprocess.run(["node", SHADE, HERE / "v06.glsl", "--still", str(t), "--out", work / "s.png", "--scale", "0.4"], check=True, capture_output=True)
                frame = Image.open(work / "s.png").convert("RGBA").resize((1080, 1920), Image.Resampling.LANCZOS)
                frame.alpha_composite(overlay(t))
                sheet.paste(frame.convert("RGB").resize((432, 768), Image.Resampling.LANCZOS), (440 * (index % 6), 776 * (index // 6)))
            sheet.save(arguments.still_out, quality=90)
            return
        sound(work / "raw.wav")
        master(work / "raw.wav", work / "mix.wav")
        clip = Path(arguments.clip) if arguments.clip else work / "clip.mp4"
        if not arguments.clip:
            subprocess.run(["node", SHADE, HERE / "v06.glsl", "--seconds", str(SECONDS), "--out", clip, "--scale", arguments.scale], check=True)
        encode(clip, work / "mix.wav")


if __name__ == "__main__":
    main()
