# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Render V96: the shader, the captions, the count and the marks, and a draft sound.

    /opt/moody-tools/bin/python moody/sprint/work/03-shader-artist/v96/make.py [--clip c.mp4] [--scale 0.8]
    /opt/moody-tools/bin/python moody/sprint/work/03-shader-artist/v96/make.py --still 0,6,19 --still-out s.jpg

The voice is spoken by the Scout's `read_aloud.py`, taken from that seat's branch (of a light clone, if
`SPRINT_CLONE` names one). The draft sound has no music: the voice, rain, the swell, and two claps of
thunder. The first clap comes `THUNDER - FLASH` after the first flash, which is the count the film is about.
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
WHITE, LIME, BLUE = (255, 255, 255), (198, 255, 61), (188, 230, 255)
# The flashes and the claps, as the shader has them.
FLASH, THUNDER, FLASH_AGAIN, THUNDER_AGAIN = 0.15, 9.15, 19.1, 22.1
# When each line starts, what is said, and the caption, with `|` between its rows.
LINES = (
    (0.35, "Lightning! No sound yet. Count.", "lightning! no sound yet.|count."),
    (2.7, "Thunder is slow. Three seconds for every kilometer.", "thunder is slow:|3 seconds for|every kilometer"),
    (9.95, "Nine seconds. Divide by three: three kilometers away.", "9 seconds. divide by 3:|3 kilometers away"),
    (13.9, "For miles, divide by five.", "for miles,|divide by 5"),
    (16.05, "Hear thunder? Lightning can reach you. Go indoors.", "hear thunder? lightning|can reach you. go indoors."),
    (19.3, "Here comes another. You count.", "here comes another.|you count."),
    (22.75, "Three. About one kilometer.", "3: about|1 kilometer"),
    (24.75, "Had a closer one than this keeper? Message it and get a film.", "had a closer one than|this keeper? message it|and get a film"),
    (28.1, "Open moody dot tools.", ""),
)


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
        end = min(spoken[index] + 0.6, following - 0.05)
        rows = caption.split("|")
        for row, text in enumerate(rows):
            word(TEXT_X, 1520 - 68 * (len(rows) - 1 - row), text, CAPTION, WHITE, ramp(t, start - 0.1, end, 0.1))

    # The count, one number a second from the flash; the second count is the viewer's own.
    seconds = int(t - FLASH + 1e-6)
    if 1 <= seconds <= 9 and t < 9.9:
        age = t - FLASH - seconds
        size = 230 if seconds == 9 else int(150 + 50 * max(0.0, 1 - age / 0.25))
        word(TEXT_X, 390, str(seconds), font("Archivo Black", size), LIME if seconds == 9 else WHITE, ramp(t, FLASH + 1, 9.9, 0.1))
    # The marks of distance, on the things the sound passes, measured from the strike.
    for text, meters, height, passed in (("1 km", 2000, 700, 3.15), ("2 km", 1000, 700, 6.15)):
        x = 540 + 1.32 * (meters - camera(t)) * 0.9
        if 130 < x < 930:
            word(x, height, text, ADDRESS, BLUE, ramp(t, passed, 8.6, 0.12))
    for text, size, y, color, on, off in (
        ("9 ÷ 3 = 3 km", 92, 380, WHITE, 10.9, 13.8), ("9 ÷ 5 ≈ 2 miles", 80, 380, WHITE, 14.4, 16.0),
        ("3 ÷ 3 = 1 km", 92, 380, LIME, 22.9, 24.7),
    ):
        word(TEXT_X, y, text, font("Archivo Black", size), color, ramp(t, on, off))
    word(TEXT_X, 1420, "Drawn in code.", CAPTION, WHITE, ramp(t, 28.0, 99.0))
    word(TEXT_X, 1510, "moody.tools", ADDRESS, LIME, ramp(t, 28.1, 99.0))
    return picture


def camera(t: float) -> float:
    """The meters from the lighthouse at the middle of the sea view, as the shader has it."""
    sound = 3000 * (1 - min(max((t - FLASH) / (THUNDER - FLASH), 0.0), 1.0))
    u = min(max((t - 1.9) / 1.2, 0.0), 1.0)
    return 2760 + (sound - 2760) * u * u * (3 - 2 * u)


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
    """The draft sound under the voice: rain, the swell, a rush as the view flies, and the two claps."""
    n = len(voice)
    t = np.arange(n) / RATE
    random = np.random.default_rng(96)
    noise = random.standard_normal(n)

    def low(signal: np.ndarray, samples: int) -> np.ndarray:
        return np.convolve(signal, np.ones(samples) / samples, mode="same")

    rain = (noise - low(noise, 6)) * 0.011 + low(noise, 14) * 0.02
    swell = low(random.standard_normal(n), 260) * (0.11 + 0.06 * np.sin(2 * np.pi * t / 4.3))
    rush = low(noise, 30) * 0.08 * sum(np.exp(-(((t - at) / 0.28) ** 2)) for at in (1.8, 8.75))

    def clap(at: float, level: float, crack: float) -> np.ndarray:
        r = t - at
        on = r >= 0
        rumble = low(low(random.standard_normal(n), 220), 90)
        rumble /= np.abs(rumble).max()
        rolls = 1 + 0.6 * np.sin(2 * np.pi * 3.1 * r) * np.sin(2 * np.pi * 1.3 * r + 1)
        body = rumble * np.where(on, np.minimum(r * 14, 1) * np.exp(-np.maximum(r, 0) / 0.85), 0) * rolls
        edge = low(random.standard_normal(n), 5) * np.where(on, np.exp(-np.maximum(r, 0) / 0.09), 0)
        return level * body + crack * edge

    # The thunder ducks while the answer is spoken, so the words are heard.
    under = 1 - 0.65 * np.clip((t - 9.8) / 0.3, 0, 1) * np.clip((13.9 - t) / 0.3, 0, 1)
    under *= 1 - 0.65 * np.clip((t - 22.65) / 0.2, 0, 1) * np.clip((24.8 - t) / 0.3, 0, 1)
    return voice + rain + swell + rush + (clap(THUNDER, 0.85, 0.2) + clap(THUNDER_AGAIN, 1.0, 0.5)) * under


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
         "-movflags", "+faststart", MEDIA / "V96.mp4"],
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
                subprocess.run(["node", SHADE, HERE / "v96.glsl", "--still", str(t), "--out", work / "s.png", "--scale", "0.4"], check=True, capture_output=True)
                frame = Image.open(work / "s.png").convert("RGBA").resize((1080, 1920), Image.Resampling.LANCZOS)
                frame.alpha_composite(overlay(t, spoken))
                sheet.paste(frame.convert("RGB").resize((432, 768), Image.Resampling.LANCZOS), (440 * (index % 6), 776 * (index // 6)))
            sheet.save(arguments.still_out, quality=90)
            return
        soundfile.write(work / "raw.wav", sound(voice), RATE, subtype="FLOAT")
        master(work / "raw.wav", work / "mix.wav")
        clip = Path(arguments.clip) if arguments.clip else work / "clip.mp4"
        if not arguments.clip:
            subprocess.run(["node", SHADE, HERE / "v96.glsl", "--seconds", str(SECONDS), "--out", clip, "--scale", arguments.scale], check=True)
        encode(clip, work / "mix.wav", spoken)


if __name__ == "__main__":
    main()
