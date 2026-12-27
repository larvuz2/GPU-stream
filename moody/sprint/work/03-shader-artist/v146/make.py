# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Render V146: the shader, the captions, and a draft score.

    SPRINT_CLONE=<light clone> /opt/moody-tools/bin/python moody/sprint/work/03-shader-artist/v146/make.py

It needs the Scout's `read_aloud.py`, the factory's `band.py`, `fluidsynth`, and the MuseScore General soundfont.
The snore, the scrabbling boots, the weight going over, and the hippo's thump are made here from noise.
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
    (0.3, "Two porters. Each wants the other end.", "Two porters. Each|wants the other end.", "af_heart", 3.6, (515, 330)),
    (4.0, "Both push, but only one can walk.", "Both push, but|only one can walk.", "af_heart", 6.2, (515, 330)),
    (6.3, "Red carries more weight, so Red is stuck.", "Red carries more weight,|so Red is stuck.", "af_heart", 8.6, (515, 1420)),
    (8.75, "As Blue comes closer, the weight moves onto Blue.", "As Blue comes closer,|the weight moves onto Blue.", "af_heart", 11.75, (515, 330)),
    (12.0, "Now Red walks, and Blue is stuck.", "Now Red walks,|and Blue is stuck.", "af_heart", 14.1, (515, 330)),
    (14.8, "Each thinks the other is being stubborn.", "Each thinks the other|is being stubborn.", "af_heart", 17.0, (515, 1420)),
    (18.8, "They end up under the hippo, at the balance point.", "They end up under the hippo,|at the balance point.", "af_heart", 21.7, (515, 330)),
    (21.9, "Try it: slide two fingers under a broom.", "Try it: slide two fingers|under a broom.", "af_heart", 24.35, (515, 330)),
    (24.3, "Nobody budging? In a chat, type that standoff and watch a cartoon.", "Nobody budging?|In a chat, type that standoff|and watch a cartoon.", "af_heart", 28.6, (515, 300)),
    (28.65, "Moody dot tools.", "", "af_heart", 99.0, (515, 0)),
)
# Captions that follow their line's first one: when, until when, where, and what.
MORE: tuple[tuple[float, float, tuple[int, int], str], ...] = ()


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

    for start, _, caption, _, off, center in LINES:
        if caption:
            words(center, caption, CAPTION, WHITE, ramp(t, start - 0.1, off, 0.15))
    for start, off, center, caption in MORE:
        words(center, caption, CAPTION, WHITE, ramp(t, start, off, 0.08))
    words((515, 1500), "moody.tools", ADDRESS, LIME, ramp(t, 28.6, 99.0))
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
    """A tuba's trudge for the two porters, a plucked note for every step, and bells when the fingers meet."""
    extract(BAND, work / "band.py")
    sys.path.insert(0, str(work))
    from band import Band

    band = Band(bpm=60, seed=146, loose=0.6, room=0.7)
    walking = ((0.0, 3.8), (4.4, 10.6), (11.7, 13.9), (14.8, 17.0), (24.8, 29.6))
    for on, off in walking:
        for i, at in enumerate(np.arange(on, off - 0.3, 0.5)):
            band.play("tuba", [(float(at), 0.35, ("C2", "G1")[i % 2], 0.45)])
            band.play("pizzicato", [(float(at) + 0.25, 0.2, ["E4", "G4"], 0.25)], pan=0.3)
    band.play("clarinet", [(0.4, 0.5, "E4", 0.4), (1.0, 0.5, "G4", 0.4), (1.6, 0.9, "C4", 0.4), (4.5, 1.2, "A3", 0.35), (6.4, 1.4, "G#3", 0.35), (12.1, 0.3, "C4", 0.4), (12.5, 0.6, "E4", 0.4), (15.0, 0.3, "F4", 0.4), (15.4, 0.3, "F#4", 0.4), (15.8, 0.6, "G4", 0.45)], pan=-0.2)
    band.play("bassoon", [(10.9, 0.3, "C3", 0.5), (11.2, 0.6, "G2", 0.5), (17.2, 1.4, "C#3", 0.45)], pan=0.2)
    band.play("slow strings", [(18.7, 3.4, ["C3", "G3", "E4"], 0.3)], swell=0.5)
    for i, note in enumerate(("C5", "E5", "G5", "C6")):
        band.play("music box", [(19.0 + 0.3 * i, 0.9, note, 0.35)])
    for i, at in enumerate((22.35, 23.25, 23.75, 24.15)):
        band.play("harp", [(at + 0.15 * j, 0.4, ("C4", "E4", "G4", "A4")[(i + j) % 4], 0.4) for j in range(3)])
    band.play("music box", [(24.45, 0.9, "C6", 0.45)])
    band.play("music box", [(28.65, 0.3, "G5", 0.35), (29.0, 0.7, "C6", 0.35)])
    return band.render(SECONDS)


def things() -> np.ndarray:
    """The snore, the boots that spin, the weight going over, and the hippo's thump."""
    n = int(SECONDS * RATE)
    t = np.arange(n) / RATE
    noise = np.random.default_rng(146).standard_normal(n)

    def low(samples: int) -> np.ndarray:
        kernel = np.ones(samples) / samples
        return np.convolve(noise, kernel, mode="same") * np.sqrt(samples / 4)

    def span(on: float, off: float, fade: float = 0.08) -> np.ndarray:
        return np.clip(np.minimum((t - on) / fade, (off - t) / fade), 0, 1)

    # the bubble grows on the breath and pops, on the shader's own cycle
    cycle = np.mod(t * 0.42 + 0.35, 1.0)
    quiet = span(0.0, 22.2) * (1 - span(20.2, 21.6))
    track = 0.05 * (low(120) - low(500)) * np.sin(np.pi * np.clip(cycle / 0.86, 0, 1)) ** 2 * (0.6 + 0.4 * np.sin(2 * np.pi * 27 * t)) * quiet
    track += 0.10 * (low(2) - low(10)) * np.exp(-np.clip(cycle - 0.86, 0, None) * 160) * (cycle >= 0.86) * quiet
    boots = span(4.3, 11.0) + span(11.6, 14.0) + span(14.7, 15.8) + span(16.1, 17.0)
    track += 0.09 * (low(8) - low(60)) * boots * np.abs(np.sin(2 * np.pi * 3.0 * t)) ** 4
    for at in (10.9, 14.0, 15.9):
        track += 0.20 * (low(40) - low(300)) * np.exp(-np.clip(t - at, 0, None) * 12) * span(at, at + 0.5, 0.01)
    track += 0.45 * (low(90) - low(600)) * np.exp(-np.clip(t - 21.2, 0, None) * 7) * span(21.2, 22.0, 0.01)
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
         "-movflags", "+faststart", MEDIA / "V146.mp4"],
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
            subprocess.run(["node", SHADE, HERE / "v146.glsl", "--seconds", str(SECONDS), "--out", clip, "--scale", arguments.scale, "--workers", "4"], check=True)
        encode(clip, mix)


if __name__ == "__main__":
    main()
