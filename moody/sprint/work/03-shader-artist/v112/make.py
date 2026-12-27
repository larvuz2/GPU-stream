# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Render V112: the shader, the captions, and a draft sound.

    /opt/moody-tools/bin/python moody/sprint/work/03-shader-artist/v112/make.py [--clip c.mp4] [--scale 1.0]
    /opt/moody-tools/bin/python moody/sprint/work/03-shader-artist/v112/make.py --still 0,9,17 --still-out s.jpg

The voice is spoken by the Scout's `read_aloud.py`, taken from that seat's branch (of a light clone, if
`SPRINT_CLONE` names one). The draft sound has no music: the voice, a desert wind, the bicycle's chain while
the camel pedals, the duck's squeaks, a whoosh at each cut, a chime at the van's picture and at the bent ray, and a slurp.
"""

import argparse
import os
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
# Where the other seats' branches are read: this checkout, or a light clone named by `SPRINT_CLONE`.
CLONE = os.environ.get("SPRINT_CLONE", str(ROOT))
SHADE = ROOT / "moody/marketing/ads/split-chat/shade.ts"
READER = "origin/claude/sprint-12-scout:moody/sprint/work/12-scout/tools/read_aloud.py"
FPS, SECONDS, RATE = 30, 30.0, 48000
TEXT_X = 515
WHITE, LIME = (255, 255, 255), (198, 255, 61)
# When each line starts, what is said, and the caption, with `|` between its rows.
LINES = (
    (0.2, "Water ahead! With a duck in it!", "water ahead!|with a duck in it!"),
    (3.0, "He gets there. Bone dry. The water ran on.", "he gets there. bone dry.|the water ran on."),
    (6.4, "He goes faster. So does the puddle.", "he goes faster.|so does the puddle."),
    (9.5, "And look: in it, the ice cream van is upside down.", "and look: in it, the ice cream|van is upside down."),
    (13.2, "From the side: the air on a hot road is thinner.", "from the side: the air|on a hot road is thinner."),
    (16.6, "Sky light, coming in low, bends back up before the tar.", "sky light, coming in low,|bends back up before the tar."),
    (20.5, "That water is sky. Look steeply: only tar.", "that water is sky.|look steeply: only tar."),
    (24.2, "Chased water that ran away? Chat it over, and make that cartoon.", "chased water that ran away?|chat it over, and|make that cartoon"),
    (28.3, "Open moody dot tools.", ""),
)


def font(name: str, size: int) -> ImageFont.FreeTypeFont:
    """The installed font that fontconfig gives for `name`."""
    path = subprocess.run(["fc-match", "-f", "%{file}", name], capture_output=True, text=True, check=True).stdout
    return ImageFont.truetype(path, size)


CAPTION, ADDRESS = font("Archivo Black", 54), font("Archivo Black", 72)


def ramp(t: float, on: float, off: float, fade: float = 0.2) -> float:
    """Opacity of something shown from `on` to `off` seconds."""
    return max(0.0, min(1.0, (t - on) / fade, (off - t) / fade))


def overlay(t: float, spoken: list[float]) -> Image.Image:
    """The captions of the frame at `t`, on a clear ground."""
    picture = Image.new("RGBA", (1080, 1920), (0, 0, 0, 0))

    def word(x: float, y: float, text: str, face: ImageFont.FreeTypeFont, color: tuple[int, int, int], alpha: float) -> None:
        if alpha <= 0:
            return
        sheet = Image.new("RGBA", picture.size, (0, 0, 0, 0))
        ImageDraw.Draw(sheet).text((x, y), text, font=face, fill=color, anchor="mm", stroke_width=5, stroke_fill=(8, 10, 24))
        if alpha < 1:
            sheet.putalpha(sheet.getchannel("A").point(lambda value: int(value * alpha)))
        picture.alpha_composite(sheet)

    for index, (start, _, caption) in enumerate(LINES):
        if not caption:
            continue
        following = LINES[index + 1][0] if index + 1 < len(LINES) else SECONDS
        # The invitation stays up while the address is spoken under it.
        invitation = index == len(LINES) - 2
        end = SECONDS + 1 if invitation else min(spoken[index] + 0.6, following - 0.05)
        rows = caption.split("|")
        for row, text in enumerate(rows):
            word(TEXT_X, (1420 if invitation else 1510) - 68 * (len(rows) - 1 - row), text, CAPTION, WHITE, ramp(t, start - 0.1, end, 0.1))
    word(TEXT_X, 1508, "moody.tools", ADDRESS, LIME, ramp(t, 27.4, 99.0))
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
    """The draft sound under the voice: wind, the chain while the camel rides, whooshes, chimes, and a slurp."""
    n = len(voice)
    t = np.arange(n) / RATE
    random = np.random.default_rng(112)

    def low(signal: np.ndarray, samples: int) -> np.ndarray:
        return np.convolve(signal, np.ones(samples) / samples, mode="same")

    def since(at: float) -> np.ndarray:
        return np.maximum(t - at, 0)

    track = voice + low(random.standard_normal(n), 200) * (0.07 + 0.02 * np.sin(2 * np.pi * 0.17 * t))
    # the chain clicks with the road ridden, as the shader's pedals turn
    def idled(a: float, b: float) -> np.ndarray:
        k = np.clip((t - a) / (b - a), 0, 1)
        return (b - a) * (k**3 - 0.5 * k**4) + since(b)

    ridden = 4.0 * (t - idled(2.6, 3.4) + idled(4.7, 5.3)) + 2.25 * (t - 6.4 + np.sqrt((t - 6.4) ** 2 + 0.4))
    click = np.mod(ridden * 1.6, 1.0)
    riding = ((t < 3.1) | (t >= 4.9)) & (t < 13.0) | ((t >= 24.0) & (t < 26.8))
    track = track + 0.05 * low(random.standard_normal(n), 6) * np.exp(-click / 0.05) * riding
    for at in (9.4, 13.0, 24.0):
        track = track + low(random.standard_normal(n), 14) * 0.22 * np.exp(-(((t - at) / 0.13) ** 2))
    for at, pitch in ((10.6, 880.0), (19.0, 1046.5), (19.15, 1568.0), (26.9, 1318.5)):
        ring = np.sin(2 * np.pi * pitch * since(at)) + 0.3 * np.sin(2 * np.pi * pitch * 2.76 * since(at))
        track = track + 0.06 * ring * np.exp(-since(at) / 0.5) * (t >= at)
    # the duck squeaks as he stops beside it
    for at, length in ((3.45, 0.13), (3.66, 0.2)):
        age = since(at)
        squeak = np.sin(2 * np.pi * (900 * age + 1600 * age**2) + 0.8 * np.sin(2 * np.pi * 60 * age))
        track = track + 0.12 * squeak * np.sin(np.pi * np.clip(age / length, 0, 1))
    slurp = low(random.standard_normal(n), 8) * (0.5 + 0.5 * np.sin(2 * np.pi * 14 * t))
    for at in (27.3, 27.9):
        track = track + 0.3 * slurp * np.exp(-(((t - at) / 0.14) ** 2))
    return track


def master(raw: Path, out: Path) -> None:
    """Gain to -14 LUFS from a measuring pass, with a limiter that keeps peaks under -1 dBTP."""
    heard = subprocess.run(["ffmpeg", "-hide_banner", "-i", raw, "-af", "ebur128", "-f", "null", "-"], capture_output=True, text=True, check=True).stderr
    gain = -12.0 - float(re.findall(r"I:\s+(-?[\d.]+) LUFS", heard)[-1])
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
         "-c:v", "libx264", "-preset", "slow", "-crf", "22", "-maxrate", "2900k", "-bufsize", "5800k",
         "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-c:a", "aac", "-b:a", "192k", "-t", str(SECONDS),
         "-movflags", "+faststart", MEDIA / "V112.mp4"],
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
    parser.add_argument("--scale", default="0.75")
    parser.add_argument("--clip", help="a shader clip already rendered, to redo only words and sound")
    arguments = parser.parse_args()
    with tempfile.TemporaryDirectory() as folder:
        work = Path(folder)
        voice, spoken = speak(work)
        if arguments.still:
            times = [float(value) for value in arguments.still.split(",")]
            sheet = Image.new("RGB", (440 * min(len(times), 6) - 8, 776 * ((len(times) + 5) // 6) - 8), (110, 110, 110))
            for index, t in enumerate(times):
                subprocess.run(["node", SHADE, HERE / "v112.glsl", "--still", str(t), "--out", work / "s.png", "--scale", "0.4"], check=True, capture_output=True)
                frame = Image.open(work / "s.png").convert("RGBA").resize((1080, 1920), Image.Resampling.LANCZOS)
                frame.alpha_composite(overlay(t, spoken))
                sheet.paste(frame.convert("RGB").resize((432, 768), Image.Resampling.LANCZOS), (440 * (index % 6), 776 * (index // 6)))
            sheet.save(arguments.still_out, quality=90)
            return
        soundfile.write(work / "raw.wav", sound(voice), RATE, subtype="FLOAT")
        master(work / "raw.wav", work / "mix.wav")
        clip = Path(arguments.clip) if arguments.clip else work / "clip.mp4"
        if not arguments.clip:
            subprocess.run(["node", SHADE, HERE / "v112.glsl", "--seconds", str(SECONDS), "--out", clip, "--scale", arguments.scale], check=True)
        encode(clip, work / "mix.wav", spoken)


if __name__ == "__main__":
    main()
