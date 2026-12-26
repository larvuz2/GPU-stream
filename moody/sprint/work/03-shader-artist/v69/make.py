# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Render V69: the shader, the fold counter, the labels and captions, and a draft sound.

    /opt/moody-tools/bin/python moody/sprint/work/03-shader-artist/v69/make.py [--clip c.mp4] [--scale 0.8]
    /opt/moody-tools/bin/python moody/sprint/work/03-shader-artist/v69/make.py --still 0,6,19 --still-out s.jpg

The voice is spoken by the Scout's `read_aloud.py`, and the bed under it is the Sound designer's
`V69-bed.flac`, both taken from those seats' branches (of a light
clone, if `SPRINT_CLONE` names one). The fold times of `table.py` are the bed's own.
"""

from __future__ import annotations

import argparse
import io
import os
import re
import subprocess
import tempfile
from pathlib import Path

import numpy as np
import soundfile
import table
from PIL import Image, ImageDraw, ImageFont


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
MEDIA = HERE.parent / "media"
# Where the other seats' branches are read: this checkout, or a light clone named by `SPRINT_CLONE`.
CLONE = os.environ.get("SPRINT_CLONE", str(ROOT))
SHADE = ROOT / "moody/marketing/ads/split-chat/shade.ts"
READER = "origin/claude/sprint-12-scout:moody/sprint/work/12-scout/tools/read_aloud.py"
BED = "origin/claude/sprint-07-sound-designer:moody/sprint/work/07-sound-designer/media/V69-bed.flac"
FPS, SECONDS, RATE = 30, 21.0, 48000
TEXT_X = 515
WHITE, LIME, PALE = (255, 255, 255), (198, 255, 61), (215, 228, 250)
# When each line starts, what is said, and the caption, with `|` between its rows.
LINES = (
    (0.1, "This ant wants to reach the Moon.", "this ant wants|to reach the Moon"),
    (2.45, "If you could fold paper, it would double every time.", "if you could fold it,|it doubles every time"),
    (5.95, "Fourteen folds: about as tall as you.", "14 folds:|about as tall as you"),
    (8.55, "Still nowhere near.", "still nowhere near"),
    (10.1, "Twenty-three: a skyscraper.", "23 folds:|a skyscraper"),
    (12.1, "Twenty-seven: above Everest.", "27 folds:|above Everest"),
    (14.4, "Keep folding.", "keep folding"),
    (16.55, "Forty-two: past the Moon.", "42 folds:|past the Moon"),
    (18.9, "Open moody dot tools.", ""),
)
# Label, height in meters, and screen x of each thing that stands beside the paper in `v69.glsl`.
THINGS = (("a mug, 10 cm", 0.10, 250), ("a person, 1.7 m", 1.7, 820), ("a 16-floor block, 50 m", 50.0, 790), ("Burj Khalifa, 828 m", 828.0, 285), ("Everest, 8.8 km", 8849.0, 760))
MOON = 3.844e8
# Which line names which fold.
HELD = {2: 14, 4: 23, 5: 27}


def font(name: str, size: int) -> ImageFont.FreeTypeFont:
    """The installed font that fontconfig gives for `name`."""
    path = subprocess.run(["fc-match", "-f", "%{file}", name], capture_output=True, text=True, check=True).stdout
    return ImageFont.truetype(path, size)


FOLDS, HEIGHT, SMALL = font("IBM Plex Mono:semibold", 54), font("IBM Plex Mono:semibold", 104), font("IBM Plex Mono:semibold", 38)
CAPTION, ADDRESS = font("Archivo Black", 54), font("Archivo Black", 72)


def ramp(t: float, on: float, off: float, fade: float = 0.2) -> float:
    """Opacity of something shown from `on` to `off` seconds."""
    return max(0.0, min(1.0, (t - on) / fade, (off - t) / fade))


def smooth(a: float, b: float, x: float) -> float:
    """GLSL's `smoothstep`."""
    u = min(max((x - a) / (b - a), 0.0), 1.0)
    return u * u * (3 - 2 * u)


def stack(folds: int) -> str:
    """The height of a 0.1 mm sheet folded `folds` times, in the unit a person would say it in."""
    meters = 1e-4 * 2**folds
    if meters < 0.01:
        return f"{meters * 1000:.1f} mm"
    if meters < 1:
        return f"{meters * 100:.1f} cm"
    if meters < 1000:
        return f"{meters:,.1f} m" if meters < 10 else f"{meters:,.0f} m"
    return f"{meters / 1000:,.1f} km" if meters < 100_000 else f"{meters / 1000:,.0f} km"


def overlay(t: float, spoken: list[float]) -> Image.Image:
    """The counter, labels, and captions of the frame at `t`, on a clear ground."""
    picture = Image.new("RGBA", (1080, 1920), (0, 0, 0, 0))

    def word(x: float, y: float, text: str, face: ImageFont.FreeTypeFont, color: tuple[int, int, int], alpha: float) -> None:
        if alpha <= 0:
            return
        sheet = Image.new("RGBA", picture.size, (0, 0, 0, 0))
        ImageDraw.Draw(sheet).text((x, y), text, font=face, fill=color, anchor="mm", stroke_width=5, stroke_fill=(8, 10, 24))
        if alpha < 1:
            sheet.putalpha(sheet.getchannel("A").point(lambda value: int(value * alpha)))
        picture.alpha_composite(sheet)

    # A shade behind the counter while the paper itself passes behind it.
    shade = ramp(t, 11.5, 99.0, 1.0)
    if shade > 0:
        ImageDraw.Draw(picture).rounded_rectangle((255, 243, 775, 432), 44, fill=(8, 10, 24, int(185 * shade)))
    folds = sum(1 for f in table.FOLDS if f <= t)
    word(TEXT_X, 282, f"{folds} fold{'' if folds == 1 else 's'}", FOLDS, PALE, 1.0)
    word(TEXT_X, 368, stack(folds), HEIGHT, WHITE, 1.0)

    view = table.view(t)
    ppm = 700.0 / 10.0**view
    base = 1420.0 - 20.0 * smooth(7.0, 8.4, view)
    for name, meters, x in THINGS:
        tall = meters * ppm
        shown = smooth(70.0, 110.0, tall) * (1 - smooth(480.0, 560.0, tall))
        word(x, base - tall - 36, name, SMALL, WHITE, shown)

    # The last picture's measure: how far past the Moon the paper ends.
    end = ramp(t, 19.6, 99.0, 0.3)
    if end > 0:
        top, moon = base - 1e-4 * 2**42 * ppm, base - MOON * ppm
        draw = ImageDraw.Draw(picture)
        for y in (top, moon):
            draw.line((590, y, 660, y), fill=(*LIME, int(255 * end)), width=6)
        draw.line((625, top, 625, moon), fill=(*LIME, int(255 * end)), width=6)
        word(790, (top + moon) / 2 - 24, "55,000 km", SMALL, LIME, end)
        word(790, (top + moon) / 2 + 24, "past it", SMALL, LIME, end)
        word(385, moon + 110, "the Moon, 384,400 km", SMALL, WHITE, end)
    for y, text in ((1010, "not to scale: ant,"), (1062, "paper width, Earth,"), (1114, "and Moon")):
        word(290, y, text, SMALL, PALE, ramp(t, 19.6, 99.0, 0.3))

    for index, (start, _, caption) in enumerate(LINES):
        if not caption:
            continue
        rows = caption.split("|")
        following = LINES[index + 1][0] if index + 1 < len(LINES) else SECONDS
        off = min(spoken[index] + 0.5, following - 0.05)
        if index in HELD:
            off = min(off, table.FOLDS[HELD[index] + 1] - 0.05)  # Gone before the count is two folds past it.
        for row, text in enumerate(rows):
            word(TEXT_X, 1516 - 64 * (len(rows) - 1) + 64 * row, text, CAPTION, WHITE, ramp(t, start - 0.1 if index else -1.0, off, 0.1))
    word(TEXT_X, 1438, "Drawn in code.", CAPTION, WHITE, ramp(t, 18.8, 99.0))
    word(TEXT_X, 1520, "open moody.tools", ADDRESS, LIME, ramp(t, 18.9, 99.0))
    return picture


def speak(work: Path) -> tuple[np.ndarray, list[float]]:
    """The voice track, and when each line of it ends."""
    reader = subprocess.run(["git", "-C", CLONE, "show", READER], capture_output=True, check=True).stdout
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
    """The draft sound: the voice over the Sound designer's bed, ducked while a line is spoken."""
    flac = subprocess.run(["git", "-C", CLONE, "show", BED], capture_output=True, check=True).stdout
    bed, rate = soundfile.read(io.BytesIO(flac), always_2d=True)
    n = len(voice)
    time = np.arange(n) / RATE
    stereo = np.zeros((n, 2))
    for side in range(2):
        stereo[:, side] = np.interp(time, np.arange(len(bed)) / rate, bed[:, min(side, bed.shape[1] - 1)], right=0.0)
    loud = np.convolve(np.abs(voice), np.ones(4800) / 4800, mode="same")
    stereo *= (1 - 0.55 * np.clip(loud / 0.04, 0, 1))[:, None]
    stereo += (0.75 * voice / np.max(np.abs(voice)))[:, None]
    # The bed ends at 20 s; a low tone holds under the last line.
    tail = np.clip((time - 19.0) / 0.8, 0, 1) * np.minimum(1.0, (SECONDS - time) / 0.3)
    stereo += (0.03 * tail * (np.sin(2 * np.pi * 110.0 * time) + 0.5 * np.sin(2 * np.pi * 164.8 * time)))[:, None]
    return stereo


def master(raw: Path, out: Path) -> None:
    """Gain to -14 LUFS from a measuring pass, with a limiter that keeps peaks under -1 dBTP."""
    heard = subprocess.run(["ffmpeg", "-hide_banner", "-i", raw, "-af", "ebur128", "-f", "null", "-"], capture_output=True, text=True, check=True).stderr
    gain = -13.6 - float(re.findall(r"I:\s+(-?[\d.]+) LUFS", heard)[-1])
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", raw, "-af", f"volume={gain:.2f}dB,alimiter=limit=0.74:attack=3:release=60:level=false", "-ar", str(RATE), out], check=True)


def shader(work: Path) -> Path:
    """The shader and its table, written beside each other for `shade.ts`."""
    (work / "v69.glsl").write_text((HERE / "v69.glsl").read_text(encoding="utf-8"), encoding="utf-8")
    (work / "table.glsl").write_text(table.glsl(), encoding="utf-8")
    return work / "v69.glsl"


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
         "-c:v", "libx264", "-preset", "slow", "-crf", "21", "-maxrate", "3500k", "-bufsize", "7000k",
         "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-c:a", "aac", "-b:a", "192k", "-t", str(SECONDS),
         "-movflags", "+faststart", MEDIA / "V69.mp4"],
        stdin=subprocess.PIPE,
    )
    assert decoder.stdout is not None and encoder.stdin is not None
    for index in range(int(SECONDS * FPS)):
        picture = Image.frombytes("RGB", (1080, 1920), decoder.stdout.read(1080 * 1920 * 3)).convert("RGBA")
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
                subprocess.run(["node", SHADE, shader(work), "--still", str(t), "--out", work / "s.png", "--scale", "0.4"], check=True, capture_output=True)
                frame = Image.open(work / "s.png").convert("RGBA").resize((1080, 1920), Image.Resampling.LANCZOS)
                frame.alpha_composite(overlay(t, spoken))
                sheet.paste(frame.convert("RGB").resize((432, 768), Image.Resampling.LANCZOS), (440 * (index % 6), 776 * (index // 6)))
            sheet.save(arguments.still_out, quality=90)
            return
        soundfile.write(work / "raw.wav", sound(voice), RATE, subtype="FLOAT")
        master(work / "raw.wav", work / "mix.wav")
        clip = Path(arguments.clip) if arguments.clip else work / "clip.mp4"
        if not arguments.clip:
            subprocess.run(["node", SHADE, shader(work), "--seconds", str(SECONDS), "--out", clip, "--scale", arguments.scale], check=True)
        encode(clip, work / "mix.wav", spoken)


if __name__ == "__main__":
    main()
