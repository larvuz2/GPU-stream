# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Render V137: the shader, the words, and a draft score.

    /opt/moody-tools/bin/python moody/sprint/work/03-shader-artist/v137/make.py [--clip c.mp4] [--scale 1.0]

The voice is spoken by the Scout's `read_aloud.py` and the instruments are played by the factory's `band.py`,
both taken from their branches (of a light clone, if `SPRINT_CLONE` names one). `band.py` needs `fluidsynth`
and the MuseScore General soundfont, which the factory's `setup.sh` installs. The water, the clink of the coin, the
baster, and the pot are made here from noise and a few partials.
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
# When each line starts, what is said, and its captions: (from, to, rows parted by `|`).
LINES = (
    (0.3, "No tip? The cup is empty.", ((0.0, 2.9, "No tip?|The cup is empty."),)),
    (3.6, "Don't move your head. Just pour in water.", ((3.5, 7.9, "Don't move your head.|Just pour in water."),)),
    (8.2, "There's the coin. It never moved.", ((8.1, 11.3, "There's the coin.|It never moved."),)),
    (12.3, "Water bends the light, so you see over the rim.", ((12.2, 16.9, "Water bends the light,|so you see over the rim."),)),
    (17.5, "Take the water away, and the coin is gone.", ((17.4, 21.4, "Take the water away,|and the coin is gone."),)),
    (21.7, "Where do your coins vanish? Describe that spot in a chat, it gets a film.",
     ((21.6, 23.6, "Where do your|coins vanish?"), (23.65, 26.7, "Describe that spot|in a chat;|it gets a film."))),
    (27.1, "Moody dot tools.", ()),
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
    """The words of the frame at `t`, on a clear ground, low on the table where nothing happens."""
    picture = Image.new("RGBA", (1080, 1920), (0, 0, 0, 0))

    def word(y: float, text: str, face: ImageFont.FreeTypeFont, color: tuple[int, int, int], alpha: float) -> None:
        if alpha <= 0:
            return
        sheet = Image.new("RGBA", picture.size, (0, 0, 0, 0))
        ImageDraw.Draw(sheet).text((TEXT_X, y), text, font=face, fill=color, anchor="mm", stroke_width=5, stroke_fill=(30, 10, 8))
        if alpha < 1:
            sheet.putalpha(sheet.getchannel("A").point(lambda value: int(value * alpha)))
        picture.alpha_composite(sheet)

    for _, _, captions in LINES:
        for on, off, caption in captions:
            rows = caption.split("|")
            for row, text in enumerate(rows):
                word(1475 - 70 * (len(rows) - 1 - row), text, CAPTION, WHITE, ramp(t, on - 0.1, off, 0.1))
    word(1490, "moody.tools", ADDRESS, LIME, ramp(t, 26.85, 99.0))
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
    """A small café waltz of recorded instruments, one beat half a second."""
    extract(BAND, work / "band.py")
    sys.path.insert(0, str(work))
    from band import Band

    band = Band(bpm=120, seed=137, loose=0.8, room=0.5)

    def at(second: float) -> float:
        return second * 2

    # the peer into the cup, and no tip
    band.play("pizzicato", [(at(s), 0.5, n, 0.6) for s, n in ((0.0, "E4"), (0.5, "G4"), (1.0, "B4"), (1.9, "D#4"), (2.3, "D4"))])
    # the water goes in: a harp that climbs with the level
    climb = ("C3", "E3", "G3", "C4", "D4", "E4", "G4", "A4", "C5", "D5", "E5", "G5")
    band.play("harp", [(at(4.2 + 0.48 * i), 1.6, n, 0.45) for i, n in enumerate(climb)], pan=-0.2)
    band.play("celesta", [(at(8.3), 2.0, "C6", 0.65), (at(8.55), 2.0, "E6", 0.65), (at(8.8), 3.0, "G6", 0.7)])
    # the explanation, unhurried
    tune = ((11.6, "E5"), (12.6, "G5"), (13.6, "A5"), (14.6, "G5"), (15.6, "C6"))
    band.play("music box", [(at(s), 1.8, n, 0.45) for s, n in tune], pan=0.2)
    band.play("pizzicato", [(at(s), 0.5, n, 0.45) for s, n in zip(np.arange(11.5, 17.0, 0.75), ("C3", "G3", "A2", "E3", "F3", "C3", "G2", "G3"))])
    # and down again
    band.play("clarinet", [(at(s), 1.8, n, 0.4) for s, n in ((17.7, "G4"), (18.4, "E4"), (19.1, "C4"), (19.8, "A3"))], swell=0.3)
    band.play("celesta", [(at(21.2), 1.5, "G5", 0.5), (at(21.45), 2.0, "C6", 0.5)])
    # the rounds: a bouncing bass and a tune
    for index, s in enumerate(np.arange(22.0, 27.0, 0.5)):
        band.play("pizzicato", [(at(s), 0.6, ("C3", "G3", "A2", "E3", "F2", "C3", "G2", "D3")[index % 8], 0.55)])
    band.play("clarinet", [(at(s), 0.9, n, 0.4) for s, n in ((22.0, "E5"), (22.5, "G5"), (23.5, "D5"), (24.0, "F5"), (25.0, "E5"), (25.5, "A5"), (26.5, "B5"))])
    band.play("music box", [(at(27.9), 0.8, "E5", 0.5), (at(28.25), 0.8, "G5", 0.5), (at(28.55), 0.8, "C6", 0.55)])
    return band.render(SECONDS)


def things() -> np.ndarray:
    """Pouring, the baster, cups set down, and the soup pot, from noise and partials."""
    n = int(SECONDS * RATE)
    t = np.arange(n) / RATE
    random = np.random.default_rng(137)
    noise = random.standard_normal(n)

    def low(samples: int) -> np.ndarray:
        return np.convolve(noise, np.ones(samples) / samples, mode="same") * np.sqrt(samples / 4)

    def burst(at: float, width: float) -> np.ndarray:
        return np.where(t >= at, np.exp(-np.maximum(t - at, 0) / width), 0.0)

    def span(on: float, off: float, fade: float) -> np.ndarray:
        return np.clip(np.minimum((t - on) / fade, (off - t) / fade), 0, 1)

    def drop(at: float, pitch: float, loud: float) -> np.ndarray:
        age = np.maximum(t - at, 0)
        return loud * np.sin(2 * np.pi * (pitch * age + 4 * pitch * age * age)) * burst(at, 0.03) * np.clip(age * 600, 0, 1)

    hiss = low(5) - low(40) * 0.3
    track = np.zeros(n)
    for on, off, loud in ((4.2, 10.0, 1.0), (23.45, 23.95, 0.7), (25.05, 25.6, 0.8)):
        track += 0.035 * loud * hiss * span(on, off, 0.2)
        for at in np.arange(on, off, 0.09):
            track += drop(at + random.uniform(0, 0.05), random.uniform(450, 1100) * (1 + 0.6 * (at - on) / (off - on)), 0.035 * loud)
    # the baster draws up, then squirts
    gurgle = 0.55 + 0.45 * np.sin(2 * np.pi * 14 * t)
    track += 0.07 * low(12) * gurgle * span(17.7, 20.0, 0.25)
    track += 0.05 * hiss * span(20.6, 21.5, 0.15)
    for at in (1.5, 3.4, 10.8, 22.4, 24.0, 25.4):
        track += 0.10 * low(3) * burst(at, 0.01)
    # the pot, and his head in it
    for pitch, loud in ((196, 0.12), (523, 0.05), (811, 0.03)):
        track += loud * np.sin(2 * np.pi * pitch * t) * burst(26.35, 0.35)
    # the coin laid in his hand
    for pitch, loud in ((2093, 0.10), (3136, 0.05), (4434, 0.025)):
        track += loud * np.sin(2 * np.pi * pitch * t) * burst(27.78, 0.22)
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
         "-movflags", "+faststart", MEDIA / "V137.mp4"],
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
            subprocess.run(["node", SHADE, HERE / "v137.glsl", "--seconds", str(SECONDS), "--out", clip, "--scale", arguments.scale, "--workers", "4"], check=True)
        encode(clip, mix)


if __name__ == "__main__":
    main()
