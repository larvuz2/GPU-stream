# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Render V163: the shader, the captions, and a draft score.

    SPRINT_CLONE=<light clone> /opt/moody-tools/bin/python moody/sprint/work/03-shader-artist/v163/make.py

It needs what `v138/make.py` needs: the Scout's `read_aloud.py`, the factory's `band.py`, `fluidsynth`, and
the MuseScore General soundfont. The hush, the broom, the call, and its catch are made here from noise.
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
WHITE, LIME = (255, 255, 255), (198, 255, 61)
# When each line starts, what is said, the caption with `|` between its rows, the voice, when the caption
# leaves, and its center `(x, y of its first row)`.
LINES = (
    (0.3, "Aunt Rosa allows no noise.", "Aunt Rosa|allows no noise.", "af_heart", 3.85, (515, 320)),
    (4.1, "Ben has news that cannot wait.", "Ben has news|that cannot wait.", "af_heart", 7.7, (515, 320)),
    (8.2, "So he whispers along the wall.", "So he whispers|along the wall.", "af_heart", 11.7, (515, 420)),
    (12.0, "In this round hall, a whisper along the wall is heard on the other side.", "In this round hall,|a whisper along the wall", "af_heart", 14.75, (515, 1400)),
    (17.05, "That evening, Rosa tries it, too.", "That evening,|Rosa tries it, too.", "af_heart", 19.15, (515, 330)),
    (19.3, "Hello?", "\u2026hello?", "bf_emma", 21.1, (515, 330)),
    (21.75, "Hello, Rosa.", "Hello, Rosa.", "bm_george", 23.4, (515, 420)),
    (23.9, "Got a hello you never sent? Type that hello in a chat; a cartoon delivers.", "Got a hello|you never sent?", "af_heart", 25.6, (515, 330)),
    (28.65, "Moody dot tools.", "", "af_heart", 99.0, (515, 0)),
)
# Captions that follow their line's first one: when, until when, where, and what.
MORE = (
    (14.85, 16.7, (515, 320), "is heard|on the other side."),
    (25.65, 27.2, (515, 330), "Type that hello|in a chat;"),
    (27.25, 28.65, (515, 330), "a cartoon|delivers."),
)


def font(size: int) -> ImageFont.FreeTypeFont:
    """The caption face at `size`, as fontconfig finds it."""
    path = subprocess.run(["fc-match", "-f", "%{file}", "Archivo Black"], capture_output=True, text=True, check=True).stdout
    return ImageFont.truetype(path, size)


CAPTION, ADDRESS, HUSH = font(56), font(72), font(150)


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

    for start, _, caption, _, off, center in LINES:
        if caption:
            words(center, caption, CAPTION, WHITE, ramp(t, start - 0.1, off, 0.15))
    for start, off, center, caption in MORE:
        words(center, caption, CAPTION, WHITE, ramp(t, start, off, 0.08))
    words((760, 500), "SHH!", HUSH, WHITE, ramp(t, 1.25, 2.4, 0.08))
    words((540, 540), "SHH!", HUSH, WHITE, ramp(t, 5.3, 6.5, 0.08))
    words((515, 1500), "moody.tools", ADDRESS, LIME, ramp(t, 28.7, 99.0))
    return picture


def extract(path: str, out: Path) -> None:
    """Write a file of another seat's branch to `out`."""
    out.write_bytes(subprocess.run(["git", "-C", CLONE, "show", path], capture_output=True, check=True).stdout)


def speak(work: Path) -> np.ndarray:
    """The voice track."""
    extract(READER, work / "read_aloud.py")
    track = np.zeros(int(SECONDS * RATE))
    for index, (start, text, _, who, _, _) in enumerate(LINES):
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
    """Plucked strings that tiptoe under the hush, and a music box wherever the lights run."""
    extract(BAND, work / "band.py")
    sys.path.insert(0, str(work))
    from band import Band

    band = Band(bpm=60, seed=163, loose=0.6, room=0.85)
    for at, length, chord in ((0.0, 3.8, ["D3", "A3", "F4"]), (4.0, 3.8, ["A#2", "F3", "D4"]), (7.9, 3.8, ["G2", "D3", "B3"]), (11.8, 5.1, ["C3", "G3", "E4"]), (17.0, 4.0, ["A2", "E3", "C4"]), (21.6, 3.4, ["F3", "A3", "C4"]), (24.9, 2.6, ["G3", "B3", "D4"]), (27.5, 2.5, ["C3", "G3", "E4"])):
        band.play("slow strings", [(at, length, chord, 0.28)], swell=0.5)
    # tiptoe
    band.play("harp", [(0.4 + 0.5 * i, 0.3, note, 0.4) for i, note in enumerate(("D3", "A3", "D3", "A3", "F3", "A3", "D3"))], pan=-0.25)
    band.play("clarinet", [(8.0, 0.3, "D4", 0.4), (8.45, 0.3, "E4", 0.4), (8.9, 0.5, "G4", 0.45)], pan=-0.2)

    def run(at: float, step: float, notes: tuple[str, ...], level: float) -> None:
        """A string of bells, from one side of the room to the other."""
        for i, note in enumerate(notes):
            band.play("music box", [(at + step * i, 0.9, note, level)], pan=-0.6 + 1.2 * i / max(len(notes) - 1, 1))

    round_ = ("C5", "D5", "E5", "G5", "A5", "G5", "E5", "G5", "A5", "C6", "D6", "E6")
    run(9.0, 0.22, round_[:8], 0.4)
    run(11.9, 0.24, round_, 0.42)
    run(15.75, 0.1, ("E6", "D6", "E6", "D6", "E6"), 0.35)
    run(19.9, 0.2, round_[:7], 0.3)
    run(21.3, 0.11, round_[5:9], 0.3)
    run(23.1, 0.3, ("E5", "G5", "C6"), 0.3)
    run(25.4, 0.26, round_, 0.28)
    run(28.6, 0.3, ("G5", "E5", "C6"), 0.3)
    return band.render(SECONDS)


def things() -> np.ndarray:
    """The hush, the broom, and the call that goes straight."""
    n = int(SECONDS * RATE)
    t = np.arange(n) / RATE
    noise = np.random.default_rng(163).standard_normal(n)

    def low(samples: int) -> np.ndarray:
        kernel = np.ones(samples) / samples
        return np.convolve(noise, kernel, mode="same") * np.sqrt(samples / 4)

    def span(on: float, off: float, fade: float = 0.08) -> np.ndarray:
        return np.clip(np.minimum((t - on) / fade, (off - t) / fade), 0, 1)

    hiss = low(2) - low(9)
    track = 0.11 * hiss * (span(1.2, 1.9) + span(5.25, 6.0))
    # the broom, stroke by stroke, until the finger stops it
    track += 0.05 * (low(6) - low(40)) * span(0.0, 1.3) * np.abs(np.sin(4.0 * t)) ** 3
    # the call, the hand that snatches it, and the last of it going out
    track += 0.09 * (low(8) - low(60)) * span(4.1, 5.1)
    track += 0.35 * (low(30) - low(200)) * np.exp(-np.clip(t - 5.13, 0, None) * 28) * span(5.13, 5.4, 0.005)
    track += 0.07 * hiss * np.exp(-np.clip(t - 6.12, 0, None) * 9) * span(6.12, 6.6, 0.02)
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
         "-movflags", "+faststart", MEDIA / "V163.mp4"],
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
            subprocess.run(["node", SHADE, HERE / "v163.glsl", "--seconds", str(SECONDS), "--out", clip, "--scale", arguments.scale, "--workers", "4"], check=True)
        encode(clip, mix)


if __name__ == "__main__":
    main()
