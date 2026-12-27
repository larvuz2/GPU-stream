# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Render V169: the shader, the captions, and a draft score.

    SPRINT_CLONE=<light clone> /opt/moody-tools/bin/python moody/sprint/work/03-shader-artist/v169/make.py

It needs the Scout's `read_aloud.py`, the factory's `band.py`, `fluidsynth`, and the MuseScore General soundfont.
The wind, the rattle of the shaken globes, and the snow landing are made here from noise.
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
FPS, SECONDS, RATE = 30, 30.0, 48000
# The shader's `SHAKES` and `DELAY`: when a globe is shaken, and how much later that snow lands on her.
SHAKES, DELAY = (0.3, 4.3, 6.2, 7.4), 1.5
WHITE, LIME = (255, 255, 255), (198, 255, 61)
# When each line starts, what is said, the caption with `|` between its rows, the voice, when the caption
# leaves, its center `(x, y of its first row)`, and the voice's speed.
LINES = (
    (0.2, "She shakes her little man.", "She shakes her|little man.", "af_heart", 1.75, (515, 300), 1.0),
    (1.9, "Then it snows on her.", "Then it snows|on her.", "af_heart", 3.9, (515, 300), 1.0),
    (4.1, "She blames him, and shakes harder.", "She blames him,|and shakes harder.", "af_heart", 6.1, (515, 300), 1.0),
    (6.2, "Harder and harder. Deeper and deeper.", "Harder and harder.|Deeper and deeper.", "af_heart", 9.2, (515, 300), 1.0),
    (9.5, "Up to her chin, she lifts him to throw.", "Up to her chin,|she lifts him to throw.", "af_heart", 12.2, (515, 300), 1.0),
    (12.4, "He is up to his chin, too, lifting something.", "He is up to his chin, too,|lifting something.", "af_heart", 14.75, (515, 300), 1.0),
    (16.32, "She sets him down, gently. The snow stops.", "She sets him down, gently.|The snow stops.", "af_heart", 19.05, (515, 300), 1.06),
    (19.2, "Who was holding her globe?", "Who was holding|her globe?", "af_heart", 21.8, (515, 300), 1.0),
    (22.0, "The little man.", "The little man.", "af_heart", 22.95, (515, 300), 1.0),
    (23.15, "Silly quarrel going round? Describe both sides in a chat; two tiny cartoons make peace.", "Silly quarrel going round?|Describe both sides|in a chat; two tiny|cartoons make peace.", "af_heart", 28.42, (515, 1280), 1.1),
    (28.66, "Moody dot tools.", "", "af_heart", 99.0, (515, 0), 1.08),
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

    def words(center: tuple[int, int], text: str, face: ImageFont.FreeTypeFont, color: tuple[int, int, int], alpha: float) -> None:
        if alpha <= 0:
            return
        sheet = Image.new("RGBA", picture.size, (0, 0, 0, 0))
        for row, line in enumerate(text.split("|")):
            ImageDraw.Draw(sheet).text((center[0], center[1] + 72 * row), line, font=face, fill=color, anchor="mm", stroke_width=6, stroke_fill=(24, 12, 20))
        if alpha < 1:
            sheet.putalpha(sheet.getchannel("A").point(lambda value: int(value * alpha)))
        picture.alpha_composite(sheet)

    for start, _, caption, _, off, center, _ in LINES:
        if caption:
            words(center, caption, CAPTION, WHITE, ramp(t, start - 0.1, off, 0.15))
    words((515, 1500), "moody.tools", ADDRESS, LIME, ramp(t, 28.5, 99.0))
    return picture


def extract(path: str, out: Path) -> None:
    """Write a file of another seat's branch to `out`."""
    out.write_bytes(subprocess.run(["git", "-C", CLONE, "show", path], capture_output=True, check=True).stdout)


def speak(work: Path) -> np.ndarray:
    """The voice track."""
    extract(READER, work / "read_aloud.py")
    track = np.zeros(int(SECONDS * RATE))
    for index, (start, text, _, who, _, _, speed) in enumerate(LINES):
        (work / f"l{index}.txt").write_text(text + "\n", encoding="utf-8")
        subprocess.run(["/opt/moody-tools/bin/python", work / "read_aloud.py", work / f"l{index}.txt", "--out", work / f"v{index}", "--voice", who, "--speed", str(speed)], check=True, capture_output=True)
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
    """A music box that turns round and round, harp ripples at every shake, and strings once the quarrel ends."""
    extract(BAND, work / "band.py")
    sys.path.insert(0, str(work))
    from band import Band

    band = Band(bpm=60, seed=169, loose=0.5, room=0.8)
    play = band.play
    for index, at in enumerate(np.arange(0.0, 14.4, 0.4)):
        play("music box", [(float(at), 0.5, ("E5", "G5", "B5", "G5", "F5", "A5")[index % 6], 0.3)], pan=0.25)
    for index, shake in enumerate(SHAKES):
        play("harp", [(shake + 0.07 * step, 0.3, ("C5", "E5", "G5", "B5", "D6", "B5", "G5", "E5")[step], 0.35) for step in range(8)], pan=-0.2)
        play("pizzicato", [(shake + DELAY + 0.1, 0.4, ["C3", "G3"], 0.45 + 0.08 * index)])
    play("clarinet", [(2.3, 0.4, "E4", 0.4), (2.8, 0.8, "C4", 0.4), (4.4, 0.3, "F4", 0.45), (4.8, 0.3, "F#4", 0.45), (5.2, 0.8, "G4", 0.45)], pan=-0.25)
    play("slow strings", [(6.2, 3.2, ["C3", "G3", "D#4"], 0.3), (9.4, 2.6, ["D3", "A3", "F4"], 0.35), (12.0, 2.6, ["E3", "B3", "G#4"], 0.35)], swell=0.6)
    play("music box", [(15.0, 1.0, "C6", 0.4)])
    play("slow strings", [(16.2, 2.8, ["F3", "C4", "A4"], 0.3), (19.0, 2.8, ["G3", "D4", "B4"], 0.3), (21.9, 6.6, ["C3", "G3", "E4"], 0.3)], swell=0.5)
    for index, note in enumerate(("C5", "E5", "G5", "C6", "E6")):
        play("music box", [(21.5 + 0.22 * index, 1.0, note, 0.35)])
    for index, at in enumerate(np.arange(23.4, 28.6, 0.6)):
        play("pizzicato", [(float(at), 0.3, ("C3", "G3", "E3", "G3")[index % 4], 0.35)])
    play("music box", [(28.5, 0.3, "G5", 0.35), (28.9, 0.9, "C6", 0.35)])
    return band.render(SECONDS)


def things() -> np.ndarray:
    """The wind that stops with the snow, the rattle of each shake, and each heap of snow landing."""
    n = int(SECONDS * RATE)
    t = np.arange(n) / RATE
    noise = np.random.default_rng(169).standard_normal(n)

    def low(samples: int) -> np.ndarray:
        kernel = np.ones(samples) / samples
        return np.convolve(noise, kernel, mode="same") * np.sqrt(samples / 4)

    blowing = np.interp(t, (0.0, 1.8, 6.0, 9.4, 17.4, 18.2, SECONDS), (0.3, 0.6, 1.0, 1.2, 1.0, 0.05, 0.05))
    track = 0.035 * (low(60) - low(400)) * blowing * (0.7 + 0.3 * np.sin(2 * np.pi * 0.37 * t))
    for shake in SHAKES:
        on = np.clip(np.minimum((t - shake) / 0.1, (shake + 0.95 - t) / 0.2), 0, 1)
        track += 0.07 * (low(2) - low(20)) * on * np.abs(np.sin(2 * np.pi * 5.0 * t)) ** 3
        since = t - (shake + DELAY + 0.45)
        track += 0.35 * (low(70) - low(500)) * np.where(since < 0, np.clip(1 + since / 0.2, 0, 1), np.exp(-np.clip(since, 0, None) * 6))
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
         "-c:v", "libx264", "-preset", "slow", "-crf", "22", "-maxrate", "2600k", "-bufsize", "5200k",
         "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-c:a", "aac", "-b:a", "192k", "-t", str(SECONDS),
         "-movflags", "+faststart", MEDIA / "V169.mp4"],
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
            subprocess.run(["node", SHADE, HERE / "v169.glsl", "--seconds", str(SECONDS), "--out", clip, "--scale", arguments.scale, "--workers", "4"], check=True)
        encode(clip, mix)


if __name__ == "__main__":
    main()
