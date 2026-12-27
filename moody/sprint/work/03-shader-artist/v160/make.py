# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Render V160: the shader, the captions, and a draft score.

    SPRINT_CLONE=<light clone> /opt/moody-tools/bin/python moody/sprint/work/03-shader-artist/v160/make.py

It needs what `v138/make.py` needs: the Scout's `read_aloud.py`, the factory's `band.py`, `fluidsynth`, and
the MuseScore General soundfont. The paper, the clock, and the breath are made here from noise.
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
# When each line starts, what is said, the caption with `|` between its rows, the voice, and the caption's
# center `(x, y of its first row)`: left of Grandma while her house is at the top, low under the last shot.
LINES = (
    (0.4, "It's Grandma's birthday, and Grandma is far away.", "Grandma's|birthday, and|she is far away.", "af_heart", (370, 295)),
    (4.5, "A desert, a sea, and the snow.", "A desert,|a sea, and|the snow.", "af_heart", (745, 1360)),
    (9.0, "So she took hold of the map,", "So she took hold|of the map,", "af_heart", (515, 340)),
    (11.3, "and pulled!", "and pulled!", "bf_emma", (515, 340)),
    (20.9, "Folding a map makes strange neighbors.", "Folding a map makes|strange neighbors.", "af_heart", (515, 340)),
    (23.35, "Somebody's cake too far away? Describe the road there in a chat; your cartoon steps over.", "Somebody's cake|too far away?", "af_heart", (515, 340)),
    (28.68, "Moody dot tools.", "", "af_heart", (515, 0)),
)
# When each caption leaves.
UNTIL = (3.9, 7.4, 11.2, 13.0, 23.3, 24.55, 99.0)
# The invitation's later captions: when, until when, where, and what. The first one moves down to the sea once
# the camera has risen and Grandma's house takes the top.
MORE = (
    (24.55, 25.75, (515, 930), "Somebody's cake|too far away?"),
    (25.8, 27.2, (515, 930), "Describe the road|there in a chat;"),
    (27.25, 28.65, (515, 1450), "your cartoon|steps over."),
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

    for (start, _, caption, _, center), off in zip(LINES, UNTIL):
        if caption:
            words(center, caption, CAPTION, WHITE, ramp(t, start - 0.1, off, 0.15))
    for start, off, center, caption in MORE:
        words(center, caption, CAPTION, WHITE, ramp(t, start, off, 0.08))
    words((515, 1500), "moody.tools", ADDRESS, LIME, ramp(t, 28.7, 99.0))
    return picture


def extract(path: str, out: Path) -> None:
    """Write a file of another seat's branch to `out`."""
    out.write_bytes(subprocess.run(["git", "-C", CLONE, "show", path], capture_output=True, check=True).stdout)


def speak(work: Path) -> np.ndarray:
    """The voice track."""
    extract(READER, work / "read_aloud.py")
    track = np.zeros(int(SECONDS * RATE))
    for index, (start, text, _, who, _) in enumerate(LINES):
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

    band = Band(bpm=60, seed=160, loose=0.6, room=0.8)
    for at, length, chord in ((0.0, 3.8, ["C3", "G3", "E4"]), (4.4, 2.6, ["A2", "E3", "C4"]), (7.0, 2.4, ["F3", "A3", "C4"]), (9.4, 1.8, ["G3", "B3", "D4"]), (11.2, 4.4, ["G2", "D3", "B3"]), (16.2, 3.4, ["C3", "E3", "G3", "C4"]), (20.2, 3.4, ["F3", "A3", "C4"]), (24.4, 2.8, ["G3", "B3", "D4"]), (27.4, 2.6, ["C3", "G3", "E4"])):
        band.play("slow strings", [(at, length, chord, 0.3)], swell=0.5)
    # she runs: light steps on the harp
    band.play("harp", [(0.05 + 0.29 * i, 0.3, note, 0.45) for i, note in enumerate(("C4", "E4", "G4", "E4", "C4", "E4", "G4", "A4", "G4", "E4", "C5"))], pan=-0.2)
    # the wave climbs, a note at a time
    band.play("clarinet", [(11.6 + 0.38 * i, 0.36, note, 0.5) for i, note in enumerate(("G3", "A3", "B3", "C4", "D4", "E4", "F#4", "G4", "B4"))], pan=0.2)
    band.play("tuba", [(10.9 + 0.55 * i, 0.4, note, 0.55) for i, note in enumerate(("G1", "D2", "G1", "D2", "G1", "D2", "G2"))], pan=0.3)
    # door to door, and the last candle
    band.play("harp", [(16.3 + 0.16 * i, 1.4, note, 0.55) for i, note in enumerate(("C4", "E4", "G4", "C5", "E5"))], pan=-0.2)
    band.play("music box", [(at, 0.9, note, 0.45) for at, note in ((19.5, "G5"), (19.85, "E5"), (20.2, "C6"))], pan=0.2)
    # the two neighbors
    band.play("tuba", [(21.0, 0.3, "C2", 0.5), (22.3, 0.3, "G2", 0.4)], pan=-0.3)
    band.play("clarinet", [(22.7 + 0.2 * i, 0.16, note, 0.4) for i, note in enumerate(("E4", "G4", "E4", "G4", "A4", "C5"))], pan=0.2)
    band.play("music box", [(at, 1.0, note, 0.4) for at, note in ((24.6, "E5"), (25.4, "G5"), (26.2, "C6"), (27.4, "A5"), (28.6, "G5"), (29.2, "C5"))], pan=0.2)
    return band.render(SECONDS)


def things() -> np.ndarray:
    """Puffs of candles, the clock, the paper dragging and falling, and the breath."""
    n = int(SECONDS * RATE)
    t = np.arange(n) / RATE
    noise = np.random.default_rng(160).standard_normal(n)

    def low(samples: int) -> np.ndarray:
        kernel = np.ones(samples) / samples
        return np.convolve(noise, kernel, mode="same") * np.sqrt(samples / 4)

    def burst(at: float, width: float) -> np.ndarray:
        return np.where(t >= at, np.exp(-np.maximum(t - at, 0) / width), 0.0)

    def span(on: float, off: float) -> np.ndarray:
        return np.clip(np.minimum((t - on) / 0.3, (off - t) / 0.3), 0, 1)

    track = np.zeros(n)
    for at in (3.6, 12.6):
        track += 0.12 * low(20) * burst(at, 0.06)
    for i in range(5):
        track += 0.25 * low(4) * burst(7.3 + 0.35 * i, 0.006)
    # paper: a rustle that grows with the wave, then the flop and the way back
    track += 0.09 * (low(5) - low(40)) * span(10.9, 15.2) * (0.5 + 0.5 * np.abs(np.sin(2 * np.pi * 2.7 * t))) * np.clip((t - 10.9) / 4, 0.2, 1)
    track += 0.45 * low(120) * burst(15.6, 0.12) + 0.06 * (low(5) - low(40)) * span(24.3, 25.9)
    track += 0.3 * low(60) * burst(17.3, 0.05)
    track += 0.16 * low(12) * span(18.95, 19.25)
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
         "-movflags", "+faststart", MEDIA / "V160.mp4"],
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
            subprocess.run(["node", SHADE, HERE / "v160.glsl", "--seconds", str(SECONDS), "--out", clip, "--scale", arguments.scale, "--workers", "4"], check=True)
        encode(clip, mix)


if __name__ == "__main__":
    main()
