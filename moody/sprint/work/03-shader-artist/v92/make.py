# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Render V92: the shader, the captions, the bars' names, and a draft sound.

    /opt/moody-tools/bin/python moody/sprint/work/03-shader-artist/v92/make.py [--clip c.mp4] [--scale 0.8]
    /opt/moody-tools/bin/python moody/sprint/work/03-shader-artist/v92/make.py --still 0,6,19 --still-out s.jpg

The voice is spoken by the Scout's `read_aloud.py`, taken from that seat's branch (of a light clone, if
`SPRINT_CLONE` names one). The draft sound has no music: the voice, the lamp's chain, a breeze, birds at noon,
and crickets when the light is out.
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
FPS, SECONDS, RATE = 30, 27.6, 48000
TEXT_X = 515
WHITE, LIME = (255, 255, 255), (198, 255, 61)
# When each line starts, what is said, and the caption, with `|` between its rows.
LINES = (
    (0.7, "Where did the street go?", "where did the|street go?"),
    (2.6, "Now your cat has company.", "now your cat|has company"),
    (4.8, "The glass has not changed.", "the glass|has not changed"),
    (6.8, "It gives back the same small part all day.", "it gives back the same|small part all day"),
    (10.0, "At noon, the street is far brighter, so you miss it.", "at noon the street is far|brighter, so you miss it"),
    (14.7, "At night, that small part wins.", "at night,|that small part wins"),
    (17.0, "Tonight, to see out, turn off your light.", "tonight, to see out,|turn off your light"),
    (20.5, "Does your cat do something odd at dusk? Type it in a chat, watch the cartoon.", "does your cat do|something odd at dusk?/type it in a chat,|watch the cartoon"),
    (25.2, "Open moody dot tools.", ""),
)
# The invitation's caption turns over to its second half at this time.
TURN = 22.6


def font(name: str, size: int) -> ImageFont.FreeTypeFont:
    """The installed font that fontconfig gives for `name`."""
    path = subprocess.run(["fc-match", "-f", "%{file}", name], capture_output=True, text=True, check=True).stdout
    return ImageFont.truetype(path, size)


CAPTION, ADDRESS, SMALL = font("Archivo Black", 54), font("Archivo Black", 72), font("Archivo Black", 32)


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
        end = min(spoken[index] + 0.5, following - 0.05)
        pages = caption.split("/")
        for number, page in enumerate(pages):
            on = start - 0.1 if number == 0 else TURN
            off = TURN if number + 1 < len(pages) else end
            rows = page.split("|")
            for row, text in enumerate(rows):
                word(TEXT_X, 1520 - 68 * (len(rows) - 1 - row), text, CAPTION, WHITE, ramp(t, on, off, 0.1))
    # The bars' names ride the shader's slow zoom closely enough while it rests.
    shown = ramp(t, 6.8, 19.9, 0.3)
    word(196, 812, "street", SMALL, WHITE, shown)
    word(312, 812, "glass", SMALL, (255, 190, 100), shown)
    word(TEXT_X, 1442, "Drawn in code.", CAPTION, WHITE, ramp(t, 25.0, 99.0))
    word(TEXT_X, 1520, "moody.tools", ADDRESS, LIME, ramp(t, 25.1, 99.0))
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
    """The draft sound under the voice: the lamp's chain, a breeze, birds at noon, and crickets in the dark."""
    n = len(voice)
    time = np.arange(n) / RATE
    random = np.random.default_rng(92)

    def span(on: float, off: float, fade: float = 0.4) -> np.ndarray:
        return np.clip(np.minimum((time - on) / fade, (off - time) / fade), 0.0, 1.0)

    def place(at: float, piece: np.ndarray, left: float, right: float) -> None:
        first = int(at * RATE)
        piece = piece[: n - first]
        stereo[first : first + len(piece)] += piece[:, None] * np.array([left, right])

    stereo = np.zeros((n, 2))
    for side in range(2):
        breeze = np.convolve(random.standard_normal(n), np.ones(90) / 90, mode="same")
        stereo[:, side] += 0.22 * breeze * (0.7 + 0.3 * np.sin(2 * np.pi * 0.13 * time + side))
    # crickets: at dusk before the click, and again once the lamp is out
    chirp = 0.5 + 0.5 * np.sign(np.sin(2 * np.pi * 31.0 * time))
    for side, (pitch, beat) in enumerate(((4300.0, 1.7), (4650.0, 2.1))):
        gate = np.clip(np.sin(2 * np.pi * beat * time + side * 2.0) * 3.0, 0.0, 1.0)
        stereo[:, side] += 0.018 * np.sin(2 * np.pi * pitch * time) * chirp * gate * (span(-1.0, 1.0) + span(18.9, 29.0))
    # birds at noon
    for at in (9.3, 9.9, 10.9, 11.5, 12.4, 13.0):
        clock = np.arange(int(0.12 * RATE)) / RATE
        for index in range(3):
            tweet = np.sin(2 * np.pi * (3200.0 * clock + 6000.0 * clock**2 + 300.0 * index * clock)) * np.sin(np.pi * clock / 0.12) ** 2
            place(at + 0.13 * index, 0.03 * tweet, float(random.uniform(0.3, 1.0)), float(random.uniform(0.3, 1.0)))
    # the chain: a ratchet and its snap
    for at in (0.45, 18.75):
        for offset, gain in ((-0.09, 0.16), (0.0, 0.55), (0.03, 0.25)):
            clock = np.arange(int(0.05 * RATE)) / RATE
            snap = (random.standard_normal(len(clock)) * 0.6 + np.sin(2 * np.pi * 1900.0 * clock)) * np.exp(-clock * 220.0)
            place(at + offset, gain * snap, 0.7, 1.0)
    stereo *= np.minimum(1.0, (SECONDS - time) / 0.4)[:, None]
    loud = np.convolve(np.abs(voice), np.ones(4800) / 4800, mode="same")
    stereo *= (1 - 0.45 * np.clip(loud / 0.04, 0, 1))[:, None]
    return stereo + (0.75 * voice / np.max(np.abs(voice)))[:, None]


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
         "-c:v", "libx264", "-preset", "slow", "-crf", "21", "-maxrate", "3500k", "-bufsize", "7000k",
         "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-c:a", "aac", "-b:a", "192k", "-t", str(SECONDS),
         "-movflags", "+faststart", MEDIA / "V92.mp4"],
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
                subprocess.run(["node", SHADE, HERE / "v92.glsl", "--still", str(t), "--out", work / "s.png", "--scale", "0.4"], check=True, capture_output=True)
                frame = Image.open(work / "s.png").convert("RGBA").resize((1080, 1920), Image.Resampling.LANCZOS)
                frame.alpha_composite(overlay(t, spoken))
                sheet.paste(frame.convert("RGB").resize((432, 768), Image.Resampling.LANCZOS), (440 * (index % 6), 776 * (index // 6)))
            sheet.save(arguments.still_out, quality=90)
            return
        soundfile.write(work / "raw.wav", sound(voice), RATE, subtype="FLOAT")
        master(work / "raw.wav", work / "mix.wav")
        clip = Path(arguments.clip) if arguments.clip else work / "clip.mp4"
        if not arguments.clip:
            subprocess.run(["node", SHADE, HERE / "v92.glsl", "--seconds", str(SECONDS), "--out", clip, "--scale", arguments.scale], check=True)
        encode(clip, work / "mix.wav", spoken)


if __name__ == "__main__":
    main()
