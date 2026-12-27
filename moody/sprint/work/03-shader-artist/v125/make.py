# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Render V125: the shader, the captions, and a draft score.

    /opt/moody-tools/bin/python moody/sprint/work/03-shader-artist/v125/make.py [--clip c.mp4] [--scale 1.0]

The voice is spoken by the Scout's `read_aloud.py` and the instruments are played by the factory's `band.py`,
both taken from their branches (of a light clone, if `SPRINT_CLONE` names one). `band.py` needs `fluidsynth`
and the MuseScore General soundfont, which the factory's `setup.sh` installs. The score is plucked strings, a
marimba, and a celesta; the band's creak and twang are made here.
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
FPS, SECONDS, RATE = 30, 29.0, 48000
TEXT_X = 515
WHITE, LIME = (255, 255, 255), (198, 255, 61)
# When each line starts, what is said, and the caption, with `|` between its rows.
LINES = (
    (0.4, "Nobody lit anything.", "nobody lit anything."),
    (2.7, "So why is it warm?", "so why is it warm?"),
    (5.6, "Hold it, and it cools down.", "hold it,|and it cools down."),
    (9.4, "Now let it go.", "now let it go."),
    (10.9, "Colder than the room!", "colder than the room!"),
    (12.3, "Your turn. On your lip, not your eyes.", "your turn: on your lip,|not your eyes."),
    (14.9, "Stretch it fast, and it warms.", "stretch it fast:|it warms."),
    (18.6, "Let it go, and it cools.", "let it go:|it cools."),
    (21.9, "Dig something odd from a drawer.", "dig something odd|from a drawer."),
    (24.3, "Describe your find in chat, meet its cartoon self.", "describe your find in chat,|meet its cartoon self."),
    (27.7, "Moody dot tools.", ""),
)


def font(size: int) -> ImageFont.FreeTypeFont:
    """The caption face at `size`, as fontconfig finds it."""
    path = subprocess.run(["fc-match", "-f", "%{file}", "Archivo Black"], capture_output=True, text=True, check=True).stdout
    return ImageFont.truetype(path, size)


CAPTION, ADDRESS = font(54), font(72)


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
        ImageDraw.Draw(sheet).text((TEXT_X, y), text, font=face, fill=color, anchor="mm", stroke_width=5, stroke_fill=(8, 10, 24))
        if alpha < 1:
            sheet.putalpha(sheet.getchannel("A").point(lambda value: int(value * alpha)))
        picture.alpha_composite(sheet)

    for index, (start, _, caption) in enumerate(LINES[:-1]):
        rows = caption.split("|")
        # the invitation's two parts stand at the top, one after the other
        asking = index >= len(LINES) - 3
        last = index == len(LINES) - 2
        off = 99.0 if last else min(LINES[index + 1][0] - 0.1, start + 2.6)
        top = 320 if asking else 1580 - 70 * len(rows)
        for row, text in enumerate(rows):
            word(top + 70 * row, text, CAPTION, WHITE, ramp(t, start - 0.1, off, 0.12))
    word(1500, "moody.tools", ADDRESS, LIME, ramp(t, 25.9, 99.0))
    return picture


def extract(path: str, out: Path) -> None:
    """Write a file of another seat's branch to `out`."""
    out.write_bytes(subprocess.run(["git", "-C", CLONE, "show", path], capture_output=True, check=True).stdout)


def speak(work: Path) -> np.ndarray:
    """The voice track."""
    extract(READER, work / "read_aloud.py")
    track = np.zeros(int(SECONDS * RATE))
    for index, (start, text, _) in enumerate(LINES):
        (work / f"l{index}.txt").write_text(text + "\n", encoding="utf-8")
        subprocess.run(["/opt/moody-tools/bin/python", work / "read_aloud.py", work / f"l{index}.txt", "--out", work / f"v{index}"], check=True, capture_output=True)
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
    """The score, one beat a second so that a beat is a time in the film."""
    extract(BAND, work / "band.py")
    sys.path.insert(0, str(work))
    from band import Band

    band = Band(bpm=60, seed=125, loose=0.6, room=0.45)
    # the two pulls climb; the two releases fall
    for at in (0.25, 14.6, 25.0):
        band.play("harp", [(at + 0.07 * i, 0.6, note, 0.6) for i, note in enumerate(("C4", "E4", "G4", "B4", "D5", "G5"))])
    for at in (9.3, 18.5):
        band.play("celesta", [(at + 0.12 * i, 0.9, note, 0.55) for i, note in enumerate(("B5", "G5", "E5", "C5", "A4"))])
    # a walking bass of plucked strings under the whole, resting on the cold
    walk = ("C3", "G3", "A3", "E3", "F3", "C3", "D3", "G3")
    band.play("pizzicato", [(float(at), 0.4, walk[at % len(walk)], 0.5) for at in range(1, 28) if at not in (10, 11, 20)])
    band.play("marimba", [(at + 0.5, 0.3, note, 0.38) for at, note in zip(range(2, 27, 2), ("E5", "G5", "A5", "G5", "F5", "E5", "D5", "G5", "E5", "C5", "D5", "E5", "G5"))], pan=0.3)
    band.play("celesta", [(15.8, 1.2, "E6", 0.6), (19.9, 1.2, "A4", 0.55), (27.3, 0.8, "G5", 0.5), (27.9, 1.0, "C6", 0.5)])
    return band.render(SECONDS)


def things() -> np.ndarray:
    """The band's creak as it is pulled and its twang as it is let go, from noise and a falling tone."""
    n = int(SECONDS * RATE)
    t = np.arange(n) / RATE
    noise = np.random.default_rng(125).standard_normal(n)
    grain = np.convolve(noise, np.ones(14) / 14, mode="same")
    track = np.zeros(n)
    for at in (0.25, 14.6, 25.0):
        age = np.clip(t - at, 0, 0.45)
        creak = (np.sin(2 * np.pi * (60 * age + 90 * age * age)) > 0.6) * grain
        track = track + 0.35 * creak * ((t >= at) & (t < at + 0.45))
    for at in (9.3, 18.5, 27.3):
        age = np.maximum(t - at, 0)
        track = track + 0.16 * np.sin(2 * np.pi * 130 * age + 4 * np.sin(2 * np.pi * 17 * age)) * np.exp(-age / 0.14) * (t >= at)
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
         "-c:v", "libx264", "-preset", "slow", "-crf", "21", "-maxrate", "2900k", "-bufsize", "5800k",
         "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-c:a", "aac", "-b:a", "192k", "-t", str(SECONDS),
         "-movflags", "+faststart", MEDIA / "V125.mp4"],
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
            subprocess.run(["node", SHADE, HERE / "v125.glsl", "--seconds", str(SECONDS), "--out", clip, "--scale", arguments.scale, "--workers", "4"], check=True)
        encode(clip, mix)


if __name__ == "__main__":
    main()
