# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Render V126: the shader, the two captions, and a draft score.

    /opt/moody-tools/bin/python moody/sprint/work/03-shader-artist/v126/make.py [--clip c.mp4] [--scale 1.0]

The voice is spoken by the Scout's `read_aloud.py` and the instruments are played by the factory's `band.py`,
both taken from their branches (of a light clone, if `SPRINT_CLONE` names one). `band.py` needs `fluidsynth`
and the MuseScore General soundfont, which the factory's `setup.sh` installs. The score is a harp, a music
box, a celesta, plucked and bowed strings; steps, the lids, the door, and the switch are made here.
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
FPS, SECONDS, RATE = 30, 29.2, 48000
TEXT_X = 515
WHITE, LIME = (255, 255, 255), (198, 255, 61)
# When each line starts, what is said, and the caption, with `|` between its rows.
LINES = (
    (22.5, "Who do you leave a light on for? Chat about that night owl, watch their cartoon.", "who do you leave|a light on for?|chat about that night owl,|watch their cartoon."),
    (27.6, "Moody dot tools.", ""),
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

    for row, text in enumerate(LINES[0][2].split("|")):
        word(300 + 68 * row, text, CAPTION, WHITE, ramp(t, LINES[0][0] - 0.1, 99.0, 0.15))
    word(1470, "moody.tools", ADDRESS, LIME, ramp(t, 26.8, 99.0))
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

    band = Band(bpm=60, seed=126, loose=0.8, room=0.6)

    def timed(name: str, notes: list, **options: float) -> None:
        """Play notes written in the story's seconds at their place on the film's clock."""
        band.play(name, [(film(note[0]), *note[1:]) for note in notes], **options)

    # craning, then the one star
    band.play("harp", [(0.0, 1, "A3", 0.5), (0.5, 1, "E4", 0.45), (1.0, 1, "A4", 0.5), (1.5, 1, "C5", 0.55), (2.0, 0.5, "B4", 0.45)])
    band.play("celesta", [(3.0, 1.5, "E6", 0.6), (4.65, 1.0, "E6", 0.45)])
    # the stumble and the shame
    timed("pizzicato", [(3.45, 0.25, "G4", 0.7), (3.65, 0.25, "Eb4", 0.65), (3.85, 0.4, "B3", 0.6), (4.45, 0.3, "E5", 0.55)])
    timed("clarinet", [(5.0, 0.55, "E4", 0.4), (5.55, 0.9, "C4", 0.35)], swell=0.4)
    # the walk home
    steps = ("A2", "E3", "F2", "C3", "C3", "G3", "G2", "D3", "A2", "E3", "F2", "C3", "E2", "B2")
    timed("pizzicato", [(6.0 + 0.5 * i, 0.4, note, 0.45) for i, note in enumerate(steps)], pan=-0.2)
    tune = ((6.0, "A4"), (6.5, "C5"), (7.0, "E5"), (8.0, "D5"), (8.5, "C5"), (9.0, "G4"), (10.0, "B4"), (10.5, "D5"), (11.0, "C5"), (12.0, "A4"), (12.5, "G4"))
    timed("music box", [(at, 0.9, note, 0.45) for at, note in tune], pan=0.2)
    # her window, lit and put out
    band.play("slow strings", [(13.0, 3.0, ["F3", "A3", "C4"], 0.35), (16.0, 2.0, ["E3", "G3", "C4"], 0.28)], swell=0.5)
    band.play("harp", [(13.2, 0.5, "F4", 0.4), (13.4, 0.5, "A4", 0.4), (13.6, 1.0, "C5", 0.45), (14.6, 1.0, "A5", 0.35), (16.3, 1.5, "G4", 0.3)])
    # its own eye, then the whole street
    band.play("celesta", [(18.9, 1.0, "E6", 0.55), (20.4, 1.0, "G6", 0.5), (21.3, 1.0, "A6", 0.5), (21.9, 1.0, "B6", 0.45), (22.4, 2.0, "C7", 0.5)])
    band.play("slow strings", [(18.0, 2.2, ["A2", "E3", "C4"], 0.35), (20.2, 2.0, ["F2", "C4", "A4"], 0.45), (22.2, 4.2, ["C3", "G3", "E4", "C5"], 0.5),
                               (26.4, 2.8, ["C3", "E4", "G4", "D5"], 0.42)], swell=0.4)
    rise = ("C3", "G3", "C4", "E4", "G4", "C5", "E5", "G5")
    band.play("harp", [(20.3 + 0.25 * i, 1.5, note, 0.4 + 0.03 * i) for i, note in enumerate(rise)], pan=-0.25)
    band.play("harp", [(25.6 + 0.07 * i, 1.0, note, 0.4) for i, note in enumerate(("G5", "A5", "C6", "D6", "E6", "G6"))], pan=0.3)
    band.play("music box", [(26.9, 0.8, "E5", 0.45), (27.5, 0.8, "G5", 0.45), (28.1, 1.4, "C6", 0.5)])
    return band.render(SECONDS)


def film(at: float) -> float:
    """When a moment of the story is seen: the shader's `story` turned round."""
    if at < 2.8:
        return at * 4.8 / 2.8
    if at < 7:
        return at + 2
    return 9 + (at - 7) / 2 if at < 11 else at


def things() -> np.ndarray:
    """Her steps, her stumble, the lids, the door, and the switch, from noise and a few partials."""
    n = int(SECONDS * RATE)
    t = np.arange(n) / RATE
    random = np.random.default_rng(126)
    noise = random.standard_normal(n)

    def low(samples: int) -> np.ndarray:
        return np.convolve(noise, np.ones(samples) / samples, mode="same")

    def burst(at: float, width: float) -> np.ndarray:
        return np.where(t >= at, np.exp(-np.maximum(t - at, 0) / width), 0.0)

    soft, sharp = low(24), low(4)
    track = low(200) * 0.012
    # her feet, two to each turn of the walk in the shader
    for start, end in ((0.3, 5.2), (6.35, 6.95), (8.1, 12.4), (13.3, 14.0)):
        for at in np.arange(start, end, np.pi / 6.4):
            track = track + 0.10 * soft * burst(at, 0.025)
    track = track + 0.45 * low(60) * burst(6.0, 0.08)
    # a lid: two small knocks of brass
    for at, loud in ((2.0, 0.7), (3.75, 0.6), (4.65, 1.0), (6.3, 1.3), (18.0, 0.8), (20.3, 0.7), (21.2, 0.6), (21.8, 0.5), (22.3, 0.5), (24.7, 0.4)):
        age = np.maximum(t - at, 0)
        ring = np.sin(2 * np.pi * 1760 * age) + 0.6 * np.sin(2 * np.pi * 2830 * age)
        track = track + loud * 0.025 * ring * burst(at, 0.06) + loud * 0.06 * sharp * burst(at, 0.008)
    for at in (13.05, 14.33):
        track = track + 0.3 * low(30) * burst(at, 0.05)
    for at in (14.5, 16.35):
        track = track + 0.16 * sharp * burst(at, 0.006)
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
         "-movflags", "+faststart", MEDIA / "V126.mp4"],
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
            subprocess.run(["node", SHADE, HERE / "v126.glsl", "--seconds", str(SECONDS), "--out", clip, "--scale", arguments.scale, "--workers", "4"], check=True)
        encode(clip, mix)


if __name__ == "__main__":
    main()
