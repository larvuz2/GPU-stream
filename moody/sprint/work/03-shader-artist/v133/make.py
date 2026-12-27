# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Render V133: the shader, the invitation, and a draft score.

    /opt/moody-tools/bin/python moody/sprint/work/03-shader-artist/v133/make.py [--clip c.mp4] [--scale 1.0]

The voice is spoken by the Scout's `read_aloud.py` and the instruments are played by the factory's `band.py`,
both taken from their branches (of a light clone, if `SPRINT_CLONE` names one). `band.py` needs `fluidsynth`
and the MuseScore General soundfont, which the factory's `setup.sh` installs. The sea, the pop, the bites, the
crab, and the fish are made here from noise and a few partials.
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
    (23.4, "What did you believe at six?", "what did you|believe at six?"),
    (25.45, "Type that belief in a chat. A film returns.", "type that belief in a chat.|a film returns."),
    (28.65, "Moody dot tools.", ""),
)


def font(size: int) -> ImageFont.FreeTypeFont:
    """The caption face at `size`, as fontconfig finds it."""
    path = subprocess.run(["fc-match", "-f", "%{file}", "Archivo Black"], capture_output=True, text=True, check=True).stdout
    return ImageFont.truetype(path, size)


CAPTION, ADDRESS = font(56), font(72)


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

    for index in (0, 1):
        start, _, caption = LINES[index]
        off = LINES[1][0] - 0.05 if index == 0 else 99.0
        for row, text in enumerate(caption.split("|")):
            word(330 + 72 * row, text, CAPTION, WHITE, ramp(t, start - 0.1, off, 0.15))
    word(1505, "moody.tools", ADDRESS, LIME, ramp(t, 28.1, 99.0))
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

    band = Band(bpm=60, seed=133, loose=0.8, room=0.6)
    # the tug, rising with each heave
    band.play("pizzicato", [(0.0, 0.3, "G3", 0.6), (0.5, 0.3, "A3", 0.6), (1.0, 0.3, "B3", 0.65), (1.5, 0.3, "C4", 0.65), (2.0, 0.3, "D4", 0.7), (2.35, 0.3, "E4", 0.75), (2.65, 0.3, "F#4", 0.8)])
    # free, and then the sea goes down the hole
    band.play("celesta", [(3.05, 1.0, "G6", 0.7)])
    band.play("harp", [(4.1 + 0.2 * i, 0.8, note, 0.5) for i, note in enumerate(("E6", "D6", "B5", "A5", "G5", "E5", "D5", "B4", "A4", "G4", "E4", "D4", "B3", "A3", "G3", "E3"))], pan=0.2)
    band.play("clarinet", [(7.0, 0.8, "B3", 0.4), (7.8, 1.0, "G3", 0.35)], swell=0.4)
    band.play("pizzicato", [(9.0, 0.25, "D4", 0.6), (9.25, 0.25, "D4", 0.6), (9.8, 0.4, "G2", 0.8), (10.45, 0.4, "D3", 0.6)])
    # the long wait, a slow tune that falls with the light
    tune = ((11.0, "D5"), (11.75, "E5"), (12.5, "G5"), (14.0, "E5"), (14.75, "D5"), (15.5, "B4"), (17.0, "C5"), (17.75, "B4"), (18.5, "G4"))
    band.play("music box", [(at, 0.9, note, 0.42) for at, note in tune], pan=0.2)
    steps = ("G2", "D3", "E2", "B2", "C3", "G3", "D3", "A2")
    band.play("harp", [(11.0 + i, 1.5, note, 0.4) for i, note in enumerate(steps)], pan=-0.25)
    # asleep, the grandfather, and the Moon
    band.play("slow strings", [(18.7, 3.0, ["C3", "E3", "G3"], 0.3), (21.7, 3.0, ["A2", "E3", "C4"], 0.3), (24.7, 2.8, ["D3", "F#3", "C4"], 0.32), (27.5, 2.5, ["G2", "D3", "B3"], 0.36)], swell=0.5)
    band.play("celesta", [(21.4, 0.8, "B5", 0.5), (22.3, 0.8, "D6", 0.55), (22.85, 1.6, "G6", 0.6)])
    band.play("music box", [(28.1, 0.8, "B4", 0.45), (28.7, 0.8, "D5", 0.45), (29.3, 0.7, "G5", 0.5)])
    return band.render(SECONDS)


def things() -> np.ndarray:
    """The sea, the chain, the pop, the drain, bites, the crab's feet, and the fish, from noise and partials."""
    n = int(SECONDS * RATE)
    t = np.arange(n) / RATE
    random = np.random.default_rng(133)
    noise = random.standard_normal(n)

    def low(samples: int) -> np.ndarray:
        kernel = np.ones(samples) / samples
        return np.convolve(noise, kernel, mode="same") * np.sqrt(samples / 4)

    def burst(at: float, width: float) -> np.ndarray:
        return np.where(t >= at, np.exp(-np.maximum(t - at, 0) / width), 0.0)

    def span(on: float, off: float, fade: float) -> np.ndarray:
        return np.clip(np.minimum((t - on) / fade, (off - t) / fade), 0, 1)

    soft, sharp = low(40), low(4)
    # small waves: near at the start, gone while the sea is out, back with it
    near = np.interp(t, [0, 4, 8, 12, 17, 21, SECONDS], [1, 1, 0.08, 0.08, 0.4, 0.9, 0.9])
    track = soft * (0.35 + 0.65 * np.sin(np.pi * t / 3.1) ** 4) * near * 0.035
    for at in (0.55, 1.15, 2.05, 2.4, 2.75):
        track = track + 0.10 * sharp * burst(at, 0.012)
    age = np.maximum(t - 3.0, 0)
    track = track + 0.45 * np.sin(2 * np.pi * (180 * age + 900 * age * age)) * burst(3.0, 0.07) * np.clip(age * 400, 0, 1)
    # the drain: a rush with a gurgle that slows
    gurgle = 0.55 + 0.45 * np.sin(2 * np.pi * np.cumsum(np.interp(t, [3, 7.2], [13, 3])) / RATE)
    track = track + low(14) * gurgle * span(3.15, 7.4, 0.9) * 0.085
    track = track + 0.5 * low(120) * burst(9.8, 0.09)
    # the boats come down on the sand, one and then the other
    for at in (5.6, 6.0):
        track = track + 0.35 * low(90) * burst(at, 0.06)
    for at in (6.05, 7.25, 8.45, 9.65):
        track = track + 0.16 * soft * burst(at, 0.035)
    for at in (12.3, 13.7, 15.1):
        for k in range(3):
            track = track + 0.07 * sharp * burst(at + 0.09 * k, 0.015)
    for on, off in ((13.0, 15.2), (16.4, 19.3)):
        for at in np.arange(on, off, 0.13):
            track = track + 0.045 * np.sin(2 * np.pi * 2300 * t) * burst(at, 0.006)
    for at in (11.0, 11.55, 12.1, 19.7, 20.15):
        track = track + 0.09 * soft * burst(at, 0.03)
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
         "-movflags", "+faststart", MEDIA / "V133.mp4"],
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
            subprocess.run(["node", SHADE, HERE / "v133.glsl", "--seconds", str(SECONDS), "--out", clip, "--scale", arguments.scale, "--workers", "4"], check=True)
        encode(clip, mix)


if __name__ == "__main__":
    main()
