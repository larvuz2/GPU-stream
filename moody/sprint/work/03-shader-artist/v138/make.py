# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Render V138: the shader, the captions, and a draft score.

    SPRINT_CLONE=<light clone> /opt/moody-tools/bin/python moody/sprint/work/03-shader-artist/v138/make.py

It needs what `v135/make.py` needs: the Scout's `read_aloud.py`, the factory's `band.py`, `fluidsynth`, and
the MuseScore General soundfont. The sea, the thumps, and the rattling door are made here from noise.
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
    (0.65, "Again!", "Again!", "af_nicole"),
    (4.5, "Whoever stands higher has the sun a little longer.", "Whoever stands higher|has the sun a little longer.", "af_heart"),
    (22.65, "Again!", "Again!", "bf_emma"),
    (23.85, "Ever begged for one more go?", "Ever begged for|one more go?", "af_heart"),
    (25.6, "Describe that evening in a chat: cartoon time.", "Describe that evening|in a chat:|cartoon time.", "af_heart"),
    (28.65, "Moody dot tools.", "", "af_heart"),
)
# When each caption leaves.
UNTIL = (2.2, 9.2, 23.75, 25.55, 99.0)


def font(size: int) -> ImageFont.FreeTypeFont:
    """The caption face at `size`, as fontconfig finds it."""
    path = subprocess.run(["fc-match", "-f", "%{file}", "Archivo Black"], capture_output=True, text=True, check=True).stdout
    return ImageFont.truetype(path, size)


CAPTION, CRY, ADDRESS = font(56), font(108), font(72)
# Where each "Again!" stands: beside the fist that calls it.
CRIES = {0: (550, 860), 2: (540, 900)}


def ramp(t: float, on: float, off: float, fade: float = 0.2) -> float:
    """Opacity of something shown from `on` to `off` seconds."""
    return max(0.0, min(1.0, (t - on) / fade, (off - t) / fade))


def overlay(t: float) -> Image.Image:
    """The words of the frame at `t`, on a clear ground."""
    picture = Image.new("RGBA", (1080, 1920), (0, 0, 0, 0))

    def word(y: float, text: str, face: ImageFont.FreeTypeFont, color: tuple[int, int, int], alpha: float, x: int = TEXT_X) -> None:
        if alpha <= 0:
            return
        sheet = Image.new("RGBA", picture.size, (0, 0, 0, 0))
        ImageDraw.Draw(sheet).text((x, y), text, font=face, fill=color, anchor="mm", stroke_width=5, stroke_fill=(8, 10, 24))
        if alpha < 1:
            sheet.putalpha(sheet.getchannel("A").point(lambda value: int(value * alpha)))
        picture.alpha_composite(sheet)

    for index, ((start, _, caption, _), off) in enumerate(zip(LINES, UNTIL)):
        alpha = ramp(t, start - 0.1, off, 0.15)
        if index in CRIES:
            word(CRIES[index][1], caption, CRY, WHITE, alpha, CRIES[index][0])
            continue
        for row, text in enumerate(caption.split("|")):
            # the invitation stands lower, under the lamp that the close view puts at the upper left
            word((650 if index > 2 else 318) + 72 * row, text, CAPTION, WHITE, alpha)
    word(900, "moody.tools", ADDRESS, LIME, ramp(t, 28.6, 99.0))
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
    """A lullaby that climbs a step each time she goes higher and falls away each time the sun goes."""
    extract(BAND, work / "band.py")
    sys.path.insert(0, str(work))
    from band import Band

    band = Band(bpm=60, seed=138, loose=0.6, room=0.8)
    for at, chord in ((0.0, ["D3", "A3"]), (4.0, ["G3", "B3", "D4"]), (10.0, ["E3", "G3", "B3"]), (14.2, ["F3", "A3", "C4"]), (17.5, ["G3", "B3", "D4"]), (20.0, ["A3", "C4", "E4"]), (23.4, ["C3", "G3", "C4", "E4"]), (26.5, ["C3", "E3", "G3"])):
        band.play("slow strings", [(at, 3.6, chord, 0.3)], swell=0.5)
    # the sun comes back: harp upward, one step higher every time
    for at, notes in ((2.6, ("D4", "F#4", "A4", "D5")), (11.2, ("E4", "G4", "B4", "E5")), (15.1, ("F4", "A4", "C5", "F5")), (18.2, ("G4", "B4", "D5", "G5")), (19.4, ("A4", "C5", "E5", "A5")), (23.7, ("C5", "E5", "G5", "C6"))):
        band.play("harp", [(at + 0.14 * i, 1.4, note, 0.5) for i, note in enumerate(notes)], pan=-0.2)
    # and goes: two falling notes
    for at in (0.45, 9.3, 13.5, 16.9, 22.2, 25.0):
        band.play("clarinet", [(at, 0.18, "A4", 0.45), (at + 0.2, 0.3, "F4", 0.4)], pan=0.2)
    band.play("tuba", [(14.4 + 0.5 * i, 0.3, note, 0.55) for i, note in enumerate(("F2", "C2", "F2", "C2", "F2", "A2", "C3", "F2"))], pan=0.3)
    band.play("music box", [(at, 1.0, note, 0.4) for at, note in ((24.4, "E5"), (25.3, "G5"), (26.2, "C6"), (27.4, "A5"), (28.4, "G5"), (29.2, "C5"))], pan=0.2)
    return band.render(SECONDS)


def things() -> np.ndarray:
    """A calm sea, the thumps of rows getting under, and the locked door rattling."""
    n = int(SECONDS * RATE)
    t = np.arange(n) / RATE
    noise = np.random.default_rng(138).standard_normal(n)

    def low(samples: int) -> np.ndarray:
        kernel = np.ones(samples) / samples
        return np.convolve(noise, kernel, mode="same") * np.sqrt(samples / 4)

    def burst(at: float, width: float) -> np.ndarray:
        return np.where(t >= at, np.exp(-np.maximum(t - at, 0) / width), 0.0)

    track = 0.018 * low(90) * (0.6 + 0.4 * np.sin(2 * np.pi * t / 4.2))
    for at in (2.9, 10.75, 14.75, 17.95, 19.15, 23.4):
        track = track + 0.4 * low(110) * burst(at, 0.07)
    for at in (5.9, 6.1, 6.3, 6.55, 6.8):
        track = track + 0.2 * low(14) * burst(at, 0.02)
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
         "-movflags", "+faststart", MEDIA / "V138.mp4"],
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
            subprocess.run(["node", SHADE, HERE / "v138.glsl", "--seconds", str(SECONDS), "--out", clip, "--scale", arguments.scale, "--workers", "4"], check=True)
        encode(clip, mix)


if __name__ == "__main__":
    main()
