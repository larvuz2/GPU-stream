# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Render V93: the shader, the captions, the labels, and a draft sound.

    /opt/moody-tools/bin/python moody/sprint/work/03-shader-artist/v93/make.py [--clip c.mp4] [--scale 0.8]
    /opt/moody-tools/bin/python moody/sprint/work/03-shader-artist/v93/make.py --still 0,6,19 --still-out s.jpg

The voice is spoken by the Scout's `read_aloud.py`, taken from that seat's branch (of a light clone, if
`SPRINT_CLONE` names one). The draft sound has no music: the voice, a night breeze, and crickets.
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
WHITE, LIME, BLUE, WARM = (255, 255, 255), (198, 255, 61), (188, 214, 255), (255, 208, 144)
# When each line starts, what is said, and the caption, with `|` between its rows.
LINES = (
    (0.3, "One of these lights is shaking.", "one of these lights|is shaking"),
    (2.1, "One is a star. One is a planet. Which?", "one is a star, one a planet.|which?"),
    (5.0, "A star is so far away, it is just a point.", "a star is so far away,|it is just a point"),
    (8.0, "One thread of light. Moving air throws it about.", "one thread of light.|moving air throws it about"),
    (11.1, "A planet is a tiny disk: many threads.", "a planet is a tiny disk:|many threads"),
    (13.9, "When one jumps away, the others stay.", "when one jumps away,|the others stay"),
    (16.3, "Low stars flicker most: more air in the way.", "low stars flicker most:|more air in the way"),
    (19.4, "Tonight, find the one high up that does not flicker.", "tonight, find the one high up|that does not flicker"),
    (22.3, "It is probably a planet.", "it is probably|a planet"),
    (24.3, "Type: what is that light over my roof? Get it back as a film.", "type: what is that light|over my roof?/get it back|as a film"),
    (28.0, "Open moody dot tools.", ""),
)
# The invitation's caption turns over to its second half at this time.
TURN = 26.5


def font(name: str, size: int) -> ImageFont.FreeTypeFont:
    """The installed font that fontconfig gives for `name`."""
    path = subprocess.run(["fc-match", "-f", "%{file}", name], capture_output=True, text=True, check=True).stdout
    return ImageFont.truetype(path, size)


CAPTION, ADDRESS, SMALL = font("Archivo Black", 54), font("Archivo Black", 72), font("Archivo Black", 40)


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
    for text, x, y, color, on, off in (
        ("star", 490, 690, BLUE, 2.4, 4.8), ("planet", 840, 570, WARM, 3.2, 4.8),
        ("a star", 540, 280, BLUE, 6.3, 10.6), ("a star", 290, 280, BLUE, 11.5, 16.0), ("a planet", 790, 250, WARM, 11.3, 16.0),
        ("high", 250, 340, WHITE, 17.3, 19.3), ("low", 985, 710, WHITE, 17.0, 19.3),
    ):
        word(x, y, text, SMALL, color, ramp(t, on, off))
    word(TEXT_X, 1442, "Drawn in code.", CAPTION, WHITE, ramp(t, 27.9, 99.0))
    word(TEXT_X, 1520, "moody.tools", ADDRESS, LIME, ramp(t, 28.0, 99.0))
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
    """The draft sound under the voice: a night breeze, crickets, and a soft rush as the view moves."""
    n = len(voice)
    t = np.arange(n) / RATE
    random = np.random.default_rng(93)
    noise = random.standard_normal(n)
    breeze = np.convolve(noise, np.ones(120) / 120, mode="same") * (0.04 + 0.015 * np.sin(2 * np.pi * t / 7))
    chirp = np.sin(2 * np.pi * 4300 * t) * np.clip(np.sin(2 * np.pi * 28 * t), 0, 1) * (np.sin(2 * np.pi * 1.3 * t) > 0.55)
    rush = np.convolve(noise, np.ones(30) / 30, mode="same")
    swell = sum(np.exp(-(((t - at) / 0.3) ** 2)) for at in (5.4, 16.4, 19.7))
    return voice + breeze + 0.006 * chirp + 0.07 * rush * swell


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
         "-movflags", "+faststart", MEDIA / "V93.mp4"],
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
                subprocess.run(["node", SHADE, HERE / "v93.glsl", "--still", str(t), "--out", work / "s.png", "--scale", "0.4"], check=True, capture_output=True)
                frame = Image.open(work / "s.png").convert("RGBA").resize((1080, 1920), Image.Resampling.LANCZOS)
                frame.alpha_composite(overlay(t, spoken))
                sheet.paste(frame.convert("RGB").resize((432, 768), Image.Resampling.LANCZOS), (440 * (index % 6), 776 * (index // 6)))
            sheet.save(arguments.still_out, quality=90)
            return
        soundfile.write(work / "raw.wav", sound(voice), RATE, subtype="FLOAT")
        master(work / "raw.wav", work / "mix.wav")
        clip = Path(arguments.clip) if arguments.clip else work / "clip.mp4"
        if not arguments.clip:
            subprocess.run(["node", SHADE, HERE / "v93.glsl", "--seconds", str(SECONDS), "--out", clip, "--scale", arguments.scale], check=True)
        encode(clip, work / "mix.wav", spoken)


if __name__ == "__main__":
    main()
