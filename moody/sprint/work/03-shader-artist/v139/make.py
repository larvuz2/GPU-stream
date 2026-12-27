# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Render V139: the shader, the captions, and a draft score.

    SPRINT_CLONE=<light clone> /opt/moody-tools/bin/python moody/sprint/work/03-shader-artist/v139/make.py

It needs what `v135/make.py` needs: the Scout's `read_aloud.py`, the factory's `band.py`, `fluidsynth`, and
the MuseScore General soundfont. The wind, the sea, the splash, and the sail's crack are made here from noise.
"""

import argparse
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
import soundfile
from PIL import Image, ImageDraw, ImageFont


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
MEDIA = HERE.parent / "media"
CLONE = os.environ.get("SPRINT_CLONE", str(ROOT))
SHADE = ROOT / "moody/marketing/ads/split-chat/shade.ts"
READER = "origin/claude/sprint-12-scout:moody/sprint/work/12-scout/tools/read_aloud.py"
BAND = "origin/claude/epic-wozniak-o4tvfa:moody/sprint/factory/tools/band.py"
FPS, SECONDS, RATE = 30, 30.0, 48000
TEXT_X = 515
WHITE, LIME = (255, 255, 255), (198, 255, 61)
# When each line starts, what is said, the caption with `|` between its rows, and the voice.
LINES = (
    (0.6, "Full sail, and going backward.", "Full sail,|and going backward.", "af_heart"),
    (4.2, "No sail, and going the other way?", "No sail, and going|the other way?", "af_heart"),
    (17.0, "A big iceberg listens to the sea more than to the wind.", "A big iceberg listens|to the sea|more than to the wind.", "af_heart"),
    (23.4, "Ever had a lucky tow? Type that trip in a chat; your film sets sail.", "Ever had a lucky tow?|Type that trip in a chat;|your film sets sail.", "af_heart"),
    (28.3, "Moody dot tools.", "", "af_heart"),
)
# When each caption leaves.
UNTIL = (3.4, 6.6, 21.0, 28.2, 99.0)


def font(size: int) -> ImageFont.FreeTypeFont:
    """The caption face at `size`, as fontconfig finds it."""
    path = subprocess.run(["fc-match", "-f", "%{file}", "Archivo Black"], capture_output=True, text=True, check=True).stdout
    return ImageFont.truetype(path, size)


CAPTION, ADDRESS = font(58), font(76)


def ramp(t: float, on: float, off: float, fade: float = 0.2) -> float:
    """Opacity of something shown from `on` to `off` seconds."""
    return max(0.0, min(1.0, (t - on) / fade, (off - t) / fade))


def overlay(t: float) -> Image.Image:
    """The words of the frame at `t`, on a clear ground."""
    picture = Image.new("RGBA", (1080, 1920), (0, 0, 0, 0))

    def word(y: float, text: str, face: ImageFont.FreeTypeFont, color: tuple[int, int, int], alpha: float) -> None:
        if alpha <= 0:
            return
        sheet = Image.new("RGBA", picture.size, (0, 0, 0, 0))
        ImageDraw.Draw(sheet).text((TEXT_X, y), text, font=face, fill=color, anchor="mm", stroke_width=6, stroke_fill=(8, 14, 40))
        if alpha < 1:
            sheet.putalpha(sheet.getchannel("A").point(lambda value: int(value * alpha)))
        picture.alpha_composite(sheet)

    for (start, _, caption, _), off in zip(LINES, UNTIL):
        alpha = ramp(t, start - 0.1, off, 0.15)
        for row, text in enumerate(caption.split("|")):
            # the second line stands in the water, clear of the sail and the captain
            word((1400 if start == 4.2 else 300) + 74 * row, text, CAPTION, WHITE, alpha)
    word(374, "moody.tools", ADDRESS, LIME, ramp(t, 28.3, 99.0))
    return picture


def extract(path: str, out: Path) -> None:
    """Write a file of another seat's branch to `out`."""
    out.write_bytes(subprocess.run(["git", "-C", CLONE, "show", path], capture_output=True, check=True).stdout)


def speak(work: Path) -> np.ndarray:
    """The voice track."""
    extract(READER, work / "read_aloud.py")
    track = np.zeros(int(SECONDS * RATE))
    for index, (start, text, _, who) in enumerate(LINES):
        (work / f"l{index}.txt").write_text(text + "\n", encoding="utf-8")
        subprocess.run(["/opt/moody-tools/bin/python", work / "read_aloud.py", work / f"l{index}.txt", "--out", work / f"v{index}", "--voice", who], check=True, capture_output=True)
        line, rate = soundfile.read(work / f"v{index}.wav")
        line = np.interp(np.arange(int(len(line) * RATE / rate)) / RATE, np.arange(len(line)) / rate, line)
        following = LINES[index + 1][0] if index + 1 < len(LINES) else SECONDS
        if start + len(line) / RATE > following:
            print(f"line {index} runs into the next: ends {start + len(line) / RATE:.2f}, next {following}")
        first = int(start * RATE)
        line = line[: len(track) - first]
        track[first : first + len(line)] += line
    return track


def music(work: Path) -> np.ndarray:
    """An accordion waltz that stumbles while the ship goes backward and swings once the ice has it."""
    extract(BAND, work / "band.py")
    sys.path.insert(0, str(work))
    from band import Band

    band = Band(bpm=60, seed=139, loose=0.6, room=0.8)
    # backward: the tune walks down
    for i, note in enumerate(("A4", "G4", "F4", "E4", "D4", "C#4")):
        band.play("accordion", [(0.3 + 0.5 * i, 0.4, note, 0.45)], pan=-0.15)
    for at, chord in ((0.0, ["D3", "F3", "A3"]), (3.6, ["G3", "A#3", "D4"]), (6.8, ["D3", "A3"]), (8.8, ["A#2", "F3", "D4"]), (11.2, ["C3", "E3", "G3"]), (14.0, ["G3", "B3", "D4"]), (16.4, ["C3", "G3", "E4"]), (18.6, ["A2", "E3", "C4"]), (21.6, ["F3", "A3", "C4"]), (24.6, ["G3", "B3", "D4"]), (27.4, ["C3", "G3", "E4"])):
        band.play("slow strings", [(at, 3.0, chord, 0.3)], swell=0.5)
    # the penguin goes by
    band.play("bassoon", [(4.0 + 0.45 * i, 0.3, note, 0.5) for i, note in enumerate(("D3", "F3", "A3", "F3", "D3"))], pan=0.25)
    # down with the boot, and round
    band.play("vibraphone", [(at, 1.2, note, 0.4) for at, note in ((7.1, "A4"), (7.7, "F4"), (8.3, "D4"), (9.0, "E4"), (9.4, "A4"), (9.8, "C#5"), (10.2, "E5"))], pan=-0.2)
    # hauling, the throw, and the rope drawn taut
    band.play("pizzicato", [(11.4 + 0.4 * i, 0.2, note, 0.55) for i, note in enumerate(("C3", "D3", "E3", "F3", "G3", "A3", "B3"))])
    band.play("harp", [(14.45 + 0.1 * i, 1.0, note, 0.5) for i, note in enumerate(("G4", "B4", "D5", "G5", "B5"))], pan=0.2)
    band.play("french horn", [(16.4, 0.5, "G3", 0.55), (16.9, 1.6, "C4", 0.55)])
    # the fleet, a waltz
    for bar, (low, high) in enumerate((("F2", "A3"), ("F2", "C4"), ("G2", "B3"), ("G2", "D4"), ("C3", "E4"))):
        at = 21.6 + 1.5 * bar
        band.play("tuba", [(at, 0.35, low, 0.55)], pan=0.2)
        band.play("pizzicato", [(at + 0.5, 0.2, high, 0.35), (at + 1.0, 0.2, high, 0.35)], pan=-0.2)
    band.play("accordion", [(at, 0.45, note, 0.42) for at, note in ((21.6, "A4"), (22.1, "C5"), (22.6, "F5"), (23.1, "E5"), (24.6, "D5"), (25.1, "B4"), (26.1, "G4"), (27.6, "G5"), (28.1, "E5"), (28.6, "C5"), (29.1, "C5"))], pan=-0.15)
    return band.render(SECONDS)


def things() -> np.ndarray:
    """Wind and sea, the crack of the sail, the splash, the deep, and the rope drawn taut."""
    n = int(SECONDS * RATE)
    t = np.arange(n) / RATE
    noise = np.random.default_rng(139).standard_normal(n)

    def low(samples: int) -> np.ndarray:
        kernel = np.ones(samples) / samples
        return np.convolve(noise, kernel, mode="same") * np.sqrt(samples / 4)

    def burst(at: float, width: float) -> np.ndarray:
        return np.where(t >= at, np.exp(-np.maximum(t - at, 0) / width), 0.0)

    under = np.interp(t, (0, 6.8, 7.2, 10.8, 11.2, 19.0, 19.6, 21.4, 21.8, 30), (0, 0, 1, 1, 0, 0, 1, 1, 0, 0))
    wind = 0.022 * low(30) * (0.7 + 0.3 * np.sin(2 * np.pi * t / 3.1)) * (1 - under)
    track = wind + 0.014 * low(110) * (0.6 + 0.4 * np.sin(2 * np.pi * t / 4.2)) + 0.03 * low(400) * under
    track = track + 0.5 * low(10) * burst(0.4, 0.05)
    track = track + 0.35 * low(20) * burst(7.0, 0.16)
    for at in (6.3, 13.6, 16.4):
        track = track + 0.3 * low(60) * burst(at, 0.05)
    for at in (7.4, 7.9, 8.5, 9.2):
        track = track + 0.08 * np.sin(2 * np.pi * (420 + 500 * np.clip(t - at, 0, 0.15) / 0.15) * t) * burst(at, 0.05)
    return track


def master(raw: Path, out: Path) -> None:
    """Gain to -14 LUFS from a measuring pass, with a limiter that keeps peaks under -1 dBTP."""
    heard = subprocess.run(["ffmpeg", "-hide_banner", "-i", raw, "-af", "ebur128", "-f", "null", "-"], capture_output=True, text=True, check=True).stderr
    gain = -13.6 - float(re.findall(r"I:\s+(-?[\d.]+) LUFS", heard)[-1])
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", raw, "-af", f"volume={gain:.2f}dB,alimiter=limit=0.74:attack=3:release=60:level=false", "-ar", str(RATE), out], check=True)


def soundtrack(work: Path) -> Path:
    """Voice, score, and things, the score 9 dB down while somebody speaks."""
    voice = speak(work)
    speaking = np.convolve((np.abs(voice) > 0.01).astype(float), np.ones(RATE // 2) / (RATE // 2), mode="same")
    duck = 1 - 0.65 * np.minimum(speaking * 4, 1)
    score = music(work)[: len(voice)]
    mixed = score * 0.55 * duck[:, None] + (voice + things())[:, None]
    soundfile.write(work / "raw.wav", mixed, RATE, subtype="FLOAT")
    master(work / "raw.wav", work / "mix.wav")
    return work / "mix.wav"


def encode(clip: Path, mix: Path) -> None:
    """Lay the words over the shader's clip and write the video, both met as RGB under the BT.709 matrix."""
    decoder = subprocess.Popen(
        ["ffmpeg", "-v", "error", "-i", clip, "-vf", "scale=1080:1920:flags=lanczos:in_color_matrix=bt709,format=rgb24", "-f", "rawvideo", "-"],
        stdout=subprocess.PIPE,
    )
    MEDIA.mkdir(exist_ok=True)
    encoder = subprocess.Popen(
        ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "1080x1920", "-r", str(FPS), "-i", "-", "-i", mix,
         "-map", "0:v", "-map", "1:a", "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p",
         "-c:v", "libx264", "-preset", "slow", "-crf", "22", "-maxrate", "2700k", "-bufsize", "5400k",
         "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-c:a", "aac", "-b:a", "192k", "-t", str(SECONDS),
         "-movflags", "+faststart", MEDIA / "V139.mp4"],
        stdin=subprocess.PIPE,
    )
    assert decoder.stdout is not None and encoder.stdin is not None
    for index in range(round(SECONDS * FPS)):
        picture = Image.frombytes("RGB", (1080, 1920), decoder.stdout.read(1080 * 1920 * 3)).convert("RGBA")
        picture.alpha_composite(overlay(index / FPS))
        encoder.stdin.write(picture.convert("RGB").tobytes())
    encoder.stdin.close()
    if encoder.wait() or decoder.wait():
        raise SystemExit("ffmpeg failed")


def main() -> None:
    """Render the whole film."""
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--scale", default="1.0")
    parser.add_argument("--clip", help="a shader clip already rendered, to redo only words and sound")
    arguments = parser.parse_args()
    with tempfile.TemporaryDirectory() as folder:
        work = Path(folder)
        mix = soundtrack(work)
        clip = Path(arguments.clip) if arguments.clip else work / "clip.mp4"
        if not arguments.clip:
            subprocess.run(["node", SHADE, HERE / "v139.glsl", "--seconds", str(SECONDS), "--out", clip, "--scale", arguments.scale, "--workers", "4"], check=True)
        encode(clip, mix)


if __name__ == "__main__":
    main()
