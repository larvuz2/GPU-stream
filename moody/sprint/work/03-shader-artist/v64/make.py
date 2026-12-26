# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Render V64: the shader, its labels, captions, and a draft sound.

    /opt/moody-tools/bin/python moody/sprint/work/03-shader-artist/v64/make.py [--clip c.mp4] [--scale 0.8]
    /opt/moody-tools/bin/python moody/sprint/work/03-shader-artist/v64/make.py --still 0,6,14 --still-out s.jpg

The voice is spoken by the Scout's `read_aloud.py`, taken from that seat's branch, one line at a time so
that each starts when its picture is on screen. The times in `LINES` follow `v64.glsl`.
"""

from __future__ import annotations

import argparse
import math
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
READER = "origin/claude/sprint-12-scout:moody/sprint/work/12-scout/tools/read_aloud.py"
FPS, SECONDS, RATE = 30, 26.6, 48000
TEXT_X = 515
# When the frame splits in two, and the top of the band of a story frame that each half shows.
SPLIT_AT, SPLIT_TOP = 24.2, 640
WHITE, LIME, PALE = (255, 255, 255), (198, 255, 61), (185, 200, 230)
HERS, HIS = (255, 209, 26), (51, 217, 255)
# The shader's world, in meters: the sun's height, the rain's distance, how far apart the two stand, and an eye.
SUN, CURTAIN, APART, EYE = math.radians(12.0), 30.0, 8.0, 1.55
# When each line starts, what is said, and the caption, with `|` between its rows.
LINES = (
    (0.1, "Look! It comes down right by that tree.", "look! it comes down|right by that tree"),
    (3.4, "Her friend stands ten steps away.", "her friend stands|ten steps away"),
    (6.2, "For him, it comes down on the haystack.", "for him, it comes down|on the haystack"),
    (9.3, "Each of them has their own raindrops:", "each of them has|their own raindrops:"),
    (11.8, "the ones forty-two degrees around the shadow of their own head.", "42° around the shadow|of their own head"),
    (16.4, "So he walks to where she stood.", "so he walks to|where she stood"),
    (18.9, "And there it is, by the tree.", "and there it is,|by the tree"),
    (21.2, "But not with her drops. Those have already fallen.", "but not with her drops.|those have already fallen"),
    (24.6, "Open moody dot tools.", ""),
)


def font(name: str, size: int) -> ImageFont.FreeTypeFont:
    """The installed font that fontconfig gives for `name`."""
    path = subprocess.run(["fc-match", "-f", "%{file}", name], capture_output=True, text=True, check=True).stdout
    return ImageFont.truetype(path, size)


SMALL = font("IBM Plex Mono:semibold", 44)
CAPTION, ADDRESS = font("Archivo Black", 52), font("Archivo Black", 68)


def ramp(t: float, on: float, off: float, fade: float = 0.2) -> float:
    """Opacity of something shown from `on` to `off` seconds."""
    return max(0.0, min(1.0, (t - on) / fade, (off - t) / fade))


def ease(a: float, b: float, t: float) -> float:
    """GLSL's `smoothstep`."""
    u = min(max((t - a) / (b - a), 0.0), 1.0)
    return u * u * (3 - 2 * u)


def angle_inset(alpha: float) -> Image.Image:
    """A side view of her, with true angles: sunlight from behind, the line to her head's shadow, a drop 42 degrees off it."""
    sheet = Image.new("RGBA", (1080, 1920), (0, 0, 0, 0))
    draw = ImageDraw.Draw(sheet)
    draw.rounded_rectangle((90, 330, 940, 730), 28, fill=(5, 8, 18, 250))
    eye = np.array((295.0, 560.0))
    down = np.array((math.cos(SUN), math.sin(SUN)))
    rise = math.radians(41.5) - SUN
    up = np.array((math.cos(rise), -math.sin(rise)))
    shadow, drop = eye + down * 420, eye + up * 250
    for k in range(10):
        draw.line((*(eye + down * 42 * k), *(eye + down * (42 * k + 24))), fill=HERS, width=7)
    draw.line((*eye, *drop), fill=HERS, width=7)
    draw.arc((*(eye - 130), *(eye + 130)), -math.degrees(rise), math.degrees(SUN), fill=WHITE, width=7)
    for y in (-48, 48):
        start = eye + np.array((-190.0, y - 190 * math.tan(SUN)))
        end = start + down * 130
        draw.line((*start, *end), fill=(255, 236, 160), width=6)
        side = np.array((-down[1], down[0]))
        draw.polygon([tuple(end + down * 20), tuple(end + side * 12), tuple(end - side * 12)], fill=(255, 236, 160))
    draw.ellipse((*(eye - 24), *(eye + 24)), fill=HERS)
    draw.ellipse((*(drop - 17), *(drop + 17)), fill=(255, 90, 60))
    draw.ellipse((shadow[0] - 38, shadow[1] - 11, shadow[0] + 38, shadow[1] + 11), fill=(120, 120, 135))
    draw.text((eye[0] + 210, eye[1] - 30), "42°", font=ADDRESS, fill=WHITE, anchor="mm")
    draw.text((drop[0] + 40, drop[1]), "a drop", font=SMALL, fill=WHITE, anchor="lm")
    draw.text((shadow[0], shadow[1] + 50), "her head's shadow", font=SMALL, fill=PALE, anchor="mm")
    draw.text((215, 445), "sunlight", font=SMALL, fill=(255, 236, 160), anchor="mm")
    sheet.putalpha(sheet.getchannel("A").point(lambda value: int(value * alpha)))
    return sheet


def overlay(t: float, spoken: list[float]) -> Image.Image:
    """The labels and captions of the frame at `t`, on a clear ground."""
    picture = Image.new("RGBA", (1080, 1920), (0, 0, 0, 0))
    def word(x: float, y: float, text: str, face: ImageFont.FreeTypeFont, color: tuple[int, int, int], alpha: float) -> None:
        if alpha <= 0:
            return
        sheet = Image.new("RGBA", picture.size, (0, 0, 0, 0))
        ImageDraw.Draw(sheet).text((x, y), text, font=face, fill=color, anchor="mm", stroke_width=5, stroke_fill=(3, 5, 12))
        if alpha < 1:
            sheet.putalpha(sheet.getchannel("A").point(lambda value: int(value * alpha)))
        picture.alpha_composite(sheet)

    word(TEXT_X, 300, "what she sees", SMALL, HERS, ramp(t, -1.0, 4.2, 0.3))
    word(TEXT_X, 300, "what he sees", SMALL, HIS, ramp(t, 5.4, 9.2, 0.3))
    word(TEXT_X, 300, "what he sees", SMALL, HIS, ramp(t, 16.5, 20.8, 0.3))
    word(TEXT_X, 290, "hers: by the tree", SMALL, HERS, ramp(t, 24.5, 99.0, 0.3))
    word(TEXT_X, 1100, "his: on the haystack", SMALL, HIS, ramp(t, 24.5, 99.0, 0.3))

    again = ramp(t, 21.6, 24.3, 0.3)
    word(230, 960, "her drops", SMALL, HERS, ramp(t, 10.8, 15.7, 0.3))
    word(760, 960, "his drops", SMALL, HIS, ramp(t, 11.5, 15.7, 0.3))
    word(TEXT_X, 300, "new drops, every moment", SMALL, HIS, again)
    word(TEXT_X, 300, "the sun is behind them", SMALL, PALE, ramp(t, 10.6, 12.4, 0.3))
    angle = ramp(t, 12.6, 15.7, 0.3)
    if angle > 0:
        picture.alpha_composite(angle_inset(angle))

    for index, (start, _, caption) in enumerate(LINES):
        if not caption:
            continue
        rows = caption.split("|")
        # Beside the figure in the story view, centered in the high one.
        under = TEXT_X if 9.2 <= start < 16.0 or 21.0 <= start < 24.0 else 660
        following = LINES[index + 1][0] if index + 1 < len(LINES) else SECONDS
        off = min(spoken[index] + 0.5, following - 0.05)
        for row, text in enumerate(rows):
            word(under, 1462 - 36 * (len(rows) - 1) + 72 * row, text, CAPTION, WHITE, ramp(t, start - 0.1 if index else -1.0, off, 0.1))
    word(TEXT_X, 908, "Drawn in code.", CAPTION, WHITE, ramp(t, 24.5, 99.0))
    word(TEXT_X, 992, "open moody.tools", ADDRESS, LIME, ramp(t, 24.65, 99.0))
    return picture


def speak(work: Path) -> tuple[np.ndarray, list[float]]:
    """The voice track, and when each line of it ends."""
    reader = subprocess.run(["git", "-C", ROOT, "show", READER], capture_output=True, check=True).stdout
    (work / "read_aloud.py").write_bytes(reader)
    track = np.zeros(int(SECONDS * RATE))
    ends = []
    for index, (start, text, _) in enumerate(LINES):
        (work / f"l{index}.txt").write_text(text + "\n", encoding="utf-8")
        subprocess.run(["/opt/moody-tools/bin/python", work / "read_aloud.py", work / f"l{index}.txt", "--out", work / f"v{index}"], check=True, capture_output=True)
        line, rate = soundfile.read(work / f"v{index}.wav")
        line = np.interp(np.arange(int(len(line) * RATE / rate)) / RATE, np.arange(len(line)) / rate, line)
        ends.append(start + len(line) / RATE)
        following = LINES[index + 1][0] if index + 1 < len(LINES) else SECONDS
        if ends[-1] > following:
            print(f"line {index} runs into the next: ends {ends[-1]:.2f}, next {following}")
        first = int(start * RATE)
        line = line[: len(track) - first]
        track[first : first + len(line)] += line
    return track, ends


def sound(voice: np.ndarray) -> np.ndarray:
    """The draft sound: the voice over rain and a chord, a note for each landing, and one for the followed drop."""
    n = len(voice)
    time = np.arange(n) / RATE
    random = np.random.default_rng(64)
    pad = sum(a * np.sin(2 * np.pi * f * time + k) for k, (f, a) in enumerate(((73.4, 0.08), (146.8, 0.04), (220.0, 0.03), (293.7, 0.018), (370.0, 0.012))))
    stereo = np.stack((pad, pad), axis=1)
    for side in range(2):
        rain = np.diff(random.standard_normal(n + 1))
        stereo[:, side] += 0.012 * np.convolve(rain, np.ones(4) / 4, mode="same")

    def add(at: float, wave: np.ndarray, pan: float = 0.5) -> None:
        first = int(at * RATE)
        wave = wave[: n - first]
        stereo[first : first + len(wave)] += wave[:, None] * np.array((2 - 2 * pan, 2 * pan))

    def bell(pitch: float, loud: float, decay: float) -> np.ndarray:
        local = np.arange(int(1.6 * RATE)) / RATE
        return loud * np.sin(2 * np.pi * pitch * local) * np.exp(-local * decay) * np.minimum(local / 0.005, 1)

    add(0.02, bell(587.3, 0.15, 2.0))
    add(0.02, bell(880.0, 0.08, 2.0))
    add(0.6, bell(740.0, 0.12, 2.5), 0.7)
    add(6.3, bell(659.3, 0.12, 2.5), 0.8)
    for k, pitch in enumerate((587.3, 740.0, 880.0, 1174.7)):
        add(9.4 + 0.12 * k, bell(pitch, 0.05, 3.0), 0.3)
        add(11.1 + 0.12 * k, bell(pitch * 1.122, 0.05, 3.0), 0.7)
    for k in range(9):
        add(16.4 + k * 0.28, bell(196.0 if k % 2 else 220.0, 0.08, 22.0), 0.75 - 0.03 * k)
    add(18.7, bell(740.0, 0.14, 2.0))
    add(22.3, bell(1174.7, 0.12, 2.5), 0.35)
    add(23.5, bell(293.7, 0.10, 2.5), 0.35)
    for f in (293.7, 370.0, 440.0):
        add(24.6, bell(f * 2, 0.07, 1.6))
    loud = np.convolve(np.abs(voice), np.ones(4800) / 4800, mode="same")
    stereo *= (1 - 0.55 * np.clip(loud / 0.04, 0, 1))[:, None]
    stereo += (0.75 * voice / np.max(np.abs(voice)))[:, None]
    return stereo * np.minimum(1.0, (SECONDS - time) / 0.4)[:, None]


def master(raw: Path, out: Path) -> None:
    """Gain to -14 LUFS from a measuring pass, with a limiter that keeps peaks under -1 dBTP."""
    heard = subprocess.run(["ffmpeg", "-hide_banner", "-i", raw, "-af", "ebur128", "-f", "null", "-"], capture_output=True, text=True, check=True).stderr
    gain = -13.6 - float(re.findall(r"I:\s+(-?[\d.]+) LUFS", heard)[-1])
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", raw, "-af", f"volume={gain:.2f}dB,alimiter=limit=0.74:attack=3:release=60:level=false", "-ar", str(RATE), out], check=True)


def encode(clip: Path, mix: Path, spoken: list[float]) -> None:
    """Lay the words over the shader's clip and write the video, both met as RGB under the BT.709 matrix."""
    decoder = subprocess.Popen(
        ["ffmpeg", "-v", "error", "-i", clip, "-vf", "scale=1080:1920:flags=lanczos:in_color_matrix=bt709,format=rgb24", "-f", "rawvideo", "-"],
        stdout=subprocess.PIPE,
    )
    MEDIA.mkdir(exist_ok=True)
    encoder = subprocess.Popen(
        ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "1080x1920", "-r", str(FPS), "-i", "-", "-i", mix,
         "-map", "0:v", "-map", "1:a", "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p",
         "-c:v", "libx264", "-preset", "slow", "-crf", "21", "-maxrate", "3200k", "-bufsize", "6400k",
         "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-c:a", "aac", "-b:a", "192k", "-t", str(SECONDS),
         "-movflags", "+faststart", MEDIA / "V64.mp4"],
        stdin=subprocess.PIPE,
    )
    assert decoder.stdout is not None and encoder.stdin is not None
    # The end shows both bows at once: her view above, his below, from frames of the two story views.
    hers: list[Image.Image] = []
    his: list[Image.Image] = []
    for index in range(int(SECONDS * FPS)):
        picture = Image.frombytes("RGB", (1080, 1920), decoder.stdout.read(1080 * 1920 * 3)).convert("RGBA")
        t = index / FPS
        if 0.8 <= t < 3.2:
            hers.append(picture.crop((0, SPLIT_TOP, 1080, SPLIT_TOP + 960)))
        if 6.6 <= t < 9.0:
            his.append(picture.crop((0, SPLIT_TOP, 1080, SPLIT_TOP + 960)))
        if t >= SPLIT_AT:
            step = min(index - round(SPLIT_AT * FPS), len(hers) - 1, len(his) - 1)
            split = Image.new("RGBA", picture.size)
            split.paste(hers[step], (0, 0))
            split.paste(his[step], (0, 960))
            ImageDraw.Draw(split).rectangle((0, 855, 1080, 1050), fill=(3, 5, 12, 255))
            picture = Image.blend(picture, split, min(1.0, (t - SPLIT_AT) / 0.35))
        picture.alpha_composite(overlay(index / FPS, spoken))
        encoder.stdin.write(picture.convert("RGB").tobytes())
    encoder.stdin.close()
    if encoder.wait() or decoder.wait():
        raise SystemExit("ffmpeg failed")


def main() -> None:
    """Render stills for checking, or the whole film."""
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--still")
    parser.add_argument("--still-out", default="stills.jpg")
    parser.add_argument("--scale", default="0.8")
    parser.add_argument("--clip", help="a shader clip already rendered, to redo only words and sound")
    arguments = parser.parse_args()
    with tempfile.TemporaryDirectory() as folder:
        work = Path(folder)
        voice, spoken = speak(work)
        if arguments.still:
            times = [float(value) for value in arguments.still.split(",")]
            sheet = Image.new("RGB", (440 * min(len(times), 6) - 8, 776 * ((len(times) + 5) // 6) - 8), (110, 110, 110))
            for index, t in enumerate(times):
                subprocess.run(["node", SHADE, HERE / "v64.glsl", "--still", str(t), "--out", work / "s.png", "--scale", "0.4"], check=True, capture_output=True)
                frame = Image.open(work / "s.png").convert("RGBA").resize((1080, 1920), Image.Resampling.LANCZOS)
                frame.alpha_composite(overlay(t, spoken))
                sheet.paste(frame.convert("RGB").resize((432, 768), Image.Resampling.LANCZOS), (440 * (index % 6), 776 * (index // 6)))
            sheet.save(arguments.still_out, quality=90)
            return
        soundfile.write(work / "raw.wav", sound(voice), RATE, subtype="FLOAT")
        master(work / "raw.wav", work / "mix.wav")
        clip = Path(arguments.clip) if arguments.clip else work / "clip.mp4"
        if not arguments.clip:
            subprocess.run(["node", SHADE, HERE / "v64.glsl", "--seconds", str(SECONDS), "--out", clip, "--scale", arguments.scale], check=True)
        encode(clip, work / "mix.wav", spoken)


if __name__ == "__main__":
    main()
