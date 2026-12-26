# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Render V78: the shader, the captions, and a draft sound.

    /opt/moody-tools/bin/python moody/sprint/work/03-shader-artist/v78/make.py [--clip c.mp4] [--scale 0.6]
    /opt/moody-tools/bin/python moody/sprint/work/03-shader-artist/v78/make.py --still 0,6,16 --still-out s.jpg

The voice is spoken by the Scout's `read_aloud.py`, and the bed under it is the Sound designer's
`V78-bed.flac`, both taken from those seats' branches (of a light clone, if `SPRINT_CLONE` names one). The turns of `sim.py` are the bed's own.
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
import sim
import soundfile
from PIL import Image, ImageDraw, ImageFont


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
MEDIA = HERE.parent / "media"
# Where the other seats' branches are read: this checkout, or a light clone named by `SPRINT_CLONE`.
CLONE = os.environ.get("SPRINT_CLONE", str(ROOT))
SHADE = ROOT / "moody/marketing/ads/split-chat/shade.ts"
READER = "origin/claude/sprint-12-scout:moody/sprint/work/12-scout/tools/read_aloud.py"
BED = "origin/claude/sprint-07-sound-designer:moody/sprint/work/07-sound-designer/media/V78-bed.flac"
FPS, SECONDS, RATE = 30, 18.0, 48000
TEXT_X = 515
WHITE, LIME = (255, 255, 255), (198, 255, 61)
# When each line starts, what is said, and the caption, with `|` between its rows.
LINES = (
    (0.1, "Come on, little one.", "come on,|little one"),
    (2.75, "Oh! It got bigger.", "it got bigger!"),
    (4.6, "First one to the bottom wins.", "first to the|bottom wins"),
    (7.6, "But the big one is way ahead.", "the big one|is way ahead"),
    (10.6, "Wait. It stopped!", "it stopped!"),
    (12.3, "Quick! Use its road!", "use its road!"),
    (15.05, "We won!", "we won!"),
    (16.3, "Open moody dot tools.", ""),
)


def font(name: str, size: int) -> ImageFont.FreeTypeFont:
    """The installed font that fontconfig gives for `name`."""
    path = subprocess.run(["fc-match", "-f", "%{file}", name], capture_output=True, text=True, check=True).stdout
    return ImageFont.truetype(path, size)


CAPTION, ADDRESS = font("Archivo Black", 62), font("Archivo Black", 72)


def ramp(t: float, on: float, off: float, fade: float = 0.12) -> float:
    """Opacity of something shown from `on` to `off` seconds."""
    return max(0.0, min(1.0, (t - on) / fade, (off - t) / fade))


def overlay(t: float, spoken: list[float]) -> Image.Image:
    """The captions of the frame at `t`, on a clear ground."""
    picture = Image.new("RGBA", (1080, 1920), (0, 0, 0, 0))

    def word(y: float, text: str, face: ImageFont.FreeTypeFont, color: tuple[int, int, int], alpha: float) -> None:
        if alpha <= 0:
            return
        sheet = Image.new("RGBA", picture.size, (0, 0, 0, 0))
        ImageDraw.Draw(sheet).text((TEXT_X, y), text, font=face, fill=color, anchor="mm", stroke_width=7, stroke_fill=(10, 12, 30))
        if alpha < 1:
            sheet.putalpha(sheet.getchannel("A").point(lambda value: int(value * alpha)))
        picture.alpha_composite(sheet)

    for index, (start, _, caption) in enumerate(LINES):
        if not caption:
            continue
        following = LINES[index + 1][0] if index + 1 < len(LINES) else SECONDS
        off = min(spoken[index] + 0.7, following - 0.05)
        for row, text in enumerate(caption.split("|")):
            word(310 + 72 * row, text, CAPTION, WHITE, ramp(t, start - 0.05 if index else -1.0, off))
    word(310, "Drawn in code.", CAPTION, WHITE, ramp(t, 16.2, 99.0, 0.2))
    word(400, "open moody.tools", ADDRESS, LIME, ramp(t, 16.3, 99.0, 0.2))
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
    return stereo


def master(raw: Path, out: Path) -> None:
    """Gain to -14 LUFS from a measuring pass, with a limiter that keeps peaks under -1 dBTP.

    The band is cut at 15 kHz before the limiter: left whole, this mix comes out of the AAC encoder several dB
    over its own peak.
    """
    heard = subprocess.run(["ffmpeg", "-hide_banner", "-i", raw, "-af", "ebur128", "-f", "null", "-"], capture_output=True, text=True, check=True).stderr
    gain = -13.2 - float(re.findall(r"I:\s+(-?[\d.]+) LUFS", heard)[-1])
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", raw, "-af", f"volume={gain:.2f}dB,lowpass=f=15000,alimiter=limit=0.62:attack=3:release=60:level=false", "-ar", str(RATE), out], check=True)


def shader(work: Path) -> Path:
    """The shader and its table, written beside each other for `shade.ts`."""
    (work / "v78.glsl").write_text((HERE / "v78.glsl").read_text(encoding="utf-8"), encoding="utf-8")
    (work / "table.glsl").write_text(sim.glsl(), encoding="utf-8")
    return work / "v78.glsl"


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
         "-c:v", "libx264", "-preset", "slow", "-crf", "21", "-maxrate", "4500k", "-bufsize", "9000k",
         "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-c:a", "aac", "-b:a", "192k", "-t", str(SECONDS),
         "-movflags", "+faststart", MEDIA / "V78.mp4"],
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
    parser.add_argument("--scale", default="0.6")
    parser.add_argument("--clip", help="a shader clip already rendered, to redo only words and sound")
    arguments = parser.parse_args()
    with tempfile.TemporaryDirectory() as folder:
        work = Path(folder)
        voice, spoken = speak(work)
        if arguments.still:
            times = [float(value) for value in arguments.still.split(",")]
            sheet = Image.new("RGB", (440 * min(len(times), 6) - 8, 776 * ((len(times) + 5) // 6) - 8), (110, 110, 110))
            subprocess.run(["node", SHADE, shader(work), "--still", arguments.still, "--out", work / "s.jpg", "--scale", "0.4"], check=True, capture_output=True)
            drawn = Image.open(work / "s.jpg").convert("RGB")
            for index, t in enumerate(times):
                corner = (440 * (index % 6), 776 * (index // 6))
                frame = drawn if len(times) == 1 else drawn.crop((*corner, corner[0] + 432, corner[1] + 768))
                frame = frame.convert("RGBA").resize((1080, 1920), Image.Resampling.LANCZOS)
                frame.alpha_composite(overlay(t, spoken))
                sheet.paste(frame.convert("RGB").resize((432, 768), Image.Resampling.LANCZOS), corner)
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
