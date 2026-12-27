# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Render V135: the shader, the captions, and a draft score.

    /opt/moody-tools/bin/python moody/sprint/work/03-shader-artist/v135/make.py [--clip c.mp4] [--scale 1.0]

The voice is spoken by the Scout's `read_aloud.py` and the instruments are played by the factory's `band.py`,
both taken from their branches (of a light clone, if `SPRINT_CLONE` names one). `band.py` needs `fluidsynth`
and the MuseScore General soundfont, which the factory's `setup.sh` installs. The steps, the gasps, and the knock of the mirror
on the stool are made here from noise and a few partials.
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
# When each line starts, what is said, and the caption, with `|` between its rows.
LINES = (
    (0.3, "He wants to see his shoes.", "He wants to see|his shoes."),
    (4.2, "So how far back must he go?", "So how far back|must he go?"),
    (10.9, "In a flat mirror, stepping back never shows you more of yourself.", "In a flat mirror,|stepping back never shows|you more of yourself."),
    (21.8, "Which outfit escaped the house by mistake?", "Which outfit escaped|the house by mistake?"),
    (24.6, "In a chat, describe that outfit. A cartoon follows.", "In a chat, describe that outfit.|A cartoon follows."),
    (28.3, "Moody dot tools.", ""),
)
# When each caption leaves.
UNTIL = (3.6, 7.4, 16.6, 24.5, 99.0)


def font(size: int) -> ImageFont.FreeTypeFont:
    """The caption face at `size`, as fontconfig finds it."""
    path = subprocess.run(["fc-match", "-f", "%{file}", "Archivo Black"], capture_output=True, text=True, check=True).stdout
    return ImageFont.truetype(path, size)


CAPTION, ADDRESS = font(42), font(72)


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

    for (start, _, caption), off in zip(LINES, UNTIL):
        for row, text in enumerate(caption.split("|")):
            word(318 + 58 * row, text, CAPTION, WHITE, ramp(t, start - 0.1, off, 0.15))
    word(1512, "moody.tools", ADDRESS, LIME, ramp(t, 27.9, 99.0))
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
    """A strut for his vanity, one note for each step back, and a fanfare for the shoes."""
    extract(BAND, work / "band.py")
    sys.path.insert(0, str(work))
    from band import Band

    band = Band(bpm=60, seed=135, loose=0.6, room=0.5)
    band.play("clarinet", [(0.0, 0.35, "C4", 0.5), (0.4, 0.35, "E4", 0.5), (0.8, 0.35, "G4", 0.55), (1.2, 0.9, "C5", 0.55)])
    steps = ("C3", "D3", "E3", "F3", "G3", "A3")
    for i, note in enumerate(steps):
        at = 2.4 + 1.45 * i
        band.play("pizzicato", [(at, 0.3, note, 0.75), (at + 0.35, 0.3, note, 0.55)])
    band.play("tuba", [(8.6 + 0.725 * i, 0.4, note, 0.45) for i, note in enumerate(("C2", "G2", "C2", "G2"))], pan=0.3)
    band.play("celesta", [(10.9, 0.8, "G5", 0.45), (11.7, 0.8, "C6", 0.45), (12.5, 1.2, "E6", 0.45)])
    band.play("harp", [(11.0 + i, 1.4, note, 0.4) for i, note in enumerate(("C3", "A2", "F2", "G2", "C3"))], pan=-0.25)
    band.play("harp", [(17.0 + 0.22 * i, 0.8, note, 0.5) for i, note in enumerate(("E6", "D6", "C6", "A5", "G5", "E5", "D5", "C5", "A4", "G4", "E4", "C4"))], pan=0.2)
    band.play("clarinet", [(19.7, 0.2, "G4", 0.6), (19.95, 0.2, "G4", 0.6), (20.2, 0.8, "C5", 0.65)])
    band.play("tuba", [(20.2, 0.7, "C2", 0.6)], pan=0.3)
    band.play("tuba", [(21.15, 0.22, "G2", 0.6), (21.38, 0.22, "F#2", 0.6), (21.61, 0.6, "F2", 0.6)], pan=0.3)
    band.play("pizzicato", [(23.0, 0.2, "C4", 0.8), (23.12, 0.2, "G4", 0.8), (23.24, 0.4, "C5", 0.8)])
    band.play("music box", [(at, 0.8, note, 0.4) for at, note in ((23.6, "E5"), (24.4, "G5"), (25.6, "A5"), (26.8, "G5"), (27.6, "B4"), (28.0, "D5"), (28.4, "C5"))], pan=0.2)
    band.play("slow strings", [(22.0, 3.3, ["C3", "E3", "G3"], 0.3), (25.3, 2.2, ["F3", "A3", "C4"], 0.3), (27.5, 2.5, ["C3", "E3", "G3"], 0.34)], swell=0.5)
    return band.render(SECONDS)


def things() -> np.ndarray:
    """His six steps back, the passers' gasps, and the mirror set down on the stool."""
    n = int(SECONDS * RATE)
    t = np.arange(n) / RATE
    noise = np.random.default_rng(135).standard_normal(n)

    def low(samples: int) -> np.ndarray:
        kernel = np.ones(samples) / samples
        return np.convolve(noise, kernel, mode="same") * np.sqrt(samples / 4)

    def burst(at: float, width: float) -> np.ndarray:
        return np.where(t >= at, np.exp(-np.maximum(t - at, 0) / width), 0.0)

    track = np.zeros(n)
    for i in range(6):
        for at in (2.45 + 1.45 * i, 2.85 + 1.45 * i):
            track = track + 0.22 * low(30) * burst(at, 0.025)
    # a small rising "oh" as each one notices
    for at, pitch in ((6.0, 230.0), (8.8, 180.0), (11.4, 320.0)):
        age = np.clip(t - at, 0, None)
        phase = 2 * np.pi * (pitch * age + pitch * 0.9 * age * age)
        voice = np.sin(phase) + 0.4 * np.sin(2 * phase) + 0.2 * np.sin(3 * phase)
        track = track + 0.022 * voice * np.clip(age / 0.04, 0, 1) * burst(at, 0.16)
    track = track + 0.45 * low(60) * burst(19.6, 0.05)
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
         "-movflags", "+faststart", MEDIA / "V135.mp4"],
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
            subprocess.run(["node", SHADE, HERE / "v135.glsl", "--seconds", str(SECONDS), "--out", clip, "--scale", arguments.scale, "--workers", "4"], check=True)
        encode(clip, mix)


if __name__ == "__main__":
    main()
