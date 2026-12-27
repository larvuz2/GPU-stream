# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Render V154: the shader, the words, and a draft score.

    /opt/moody-tools/bin/python moody/sprint/work/03-shader-artist/v154/make.py [--clip c.mp4] [--scale 1.0]

The voice is spoken by the Scout's `read_aloud.py` and the instruments are played by the factory's `band.py`,
both taken from their branches (of a light clone, if `SPRINT_CLONE` names one). `band.py` needs `fluidsynth`
and the MuseScore General soundfont, which the factory's `setup.sh` installs. The tear, the surf,
and the knocks are made here from noise and a few partials.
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
FPS, SECONDS, RATE = 30, 28.0, 48000
TEXT_X = 515
WHITE, LIME = (255, 255, 255), (198, 255, 61)
# When each line starts, what is said, and its captions: (from, to, rows parted by `|`).
LINES = (
    (0.25, "Opening night, and the sea just tore.", ((0.0, 2.6, "Opening night,|and the sea just tore."),)),
    (3.0, "One comb? Now the captain is in jail.", ((2.9, 5.7, "One comb?|Now the captain's in jail."),)),
    (6.0, "He needs one more. From the bald director.", ((5.9, 8.55, "He needs one more.|From the bald director."),)),
    (9.0, "Two long combs, a little crossed, make waves.", ((8.9, 11.6, "Two long combs, a little|crossed, make waves."),)),
    (14.1, "Cross them less, and the waves spread apart.", ((14.0, 16.7, "Cross them less,|and the waves spread apart."),)),
    (17.9, "The front row lifts its feet.", ((17.75, 20.2, "The front row|lifts its feet."),)),
    (21.0, "What sailed on your bathtub sea? Type that voyage in a chat; see it on film.",
     ((20.9, 23.25, "What sailed on your|bathtub sea?"), (23.3, 26.1, "Type that voyage in a chat;|see it on film."))),
    (26.3, "Moody dot tools.", ()),
)

def font(size: int) -> ImageFont.FreeTypeFont:
    """The caption face at `size`, as fontconfig finds it."""
    path = subprocess.run(["fc-match", "-f", "%{file}", "Archivo Black"], capture_output=True, text=True, check=True).stdout
    return ImageFont.truetype(path, size)


CAPTION, ADDRESS = font(56), font(72)


def ramp(t: float, on: float, off: float, fade: float = 0.2) -> float:
    """Opacity of something shown from `on` to `off` seconds."""
    return max(0.0, min(1.0, (t - on) / fade, (off - t) / fade))


def base(on: float) -> int:
    """The baseline of a caption that starts at `on`: at the top where faces or the toe are low in the picture."""
    return 350 if 8.0 < on < 11.0 else (420 if on > 20.0 else 1475)


def overlay(t: float) -> Image.Image:
    """The words of the frame at `t`, on a clear ground, where nothing happens."""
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
                word(base(on) - 70 * (len(rows) - 1 - row), text, CAPTION, WHITE, ramp(t, on - 0.1, off, 0.1))
    word(1505, "moody.tools", ADDRESS, LIME, ramp(t, 26.1, 99.0))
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
    """A small pit band of recorded instruments, one beat half a second."""
    extract(BAND, work / "band.py")
    sys.path.insert(0, str(work))
    from band import Band

    band = Band(bpm=120, seed=154, loose=0.8, room=0.6)

    def at(second: float) -> float:
        return second * 2

    # the overture, cut off by the rip
    band.play("clarinet", [(at(s), 0.45, n, 0.5) for s, n in ((0.0, "G4"), (0.2, "C5"), (0.4, "E5"), (0.6, "G5"))])
    # no sea: a few worried plucks, and the lamp
    band.play("pizzicato", [(at(s), 0.5, n, 0.5) for s, n in ((1.8, "E3"), (2.4, "D#3"), (3.0, "D3"), (3.6, "C#3"), (4.6, "C3"), (5.3, "B2"))])
    # the bald director gives up his comb
    band.play("clarinet", [(at(s), 1.0, n, 0.4) for s, n in ((6.0, "E4"), (6.9, "D4"), (7.8, "C4"))], swell=0.3)
    # comb over comb, and the sea rolls: a waltz
    band.play("celesta", [(at(s), 1.5, n, 0.55) for s, n in ((9.6, "C5"), (9.85, "E5"), (10.1, "G5"), (10.35, "C6"))])
    roll = ("C3", "G3", "E4", "A2", "E3", "C4", "F2", "C3", "A3", "G2", "D3", "B3")
    for index, s in enumerate(np.arange(11.4, 17.4, 0.5)):
        band.play("harp", [(at(s), 1.4, roll[index % 12], 0.5)], pan=-0.2)
    tune = ((11.5, "E5"), (12.5, "G5"), (13.0, "C6"), (14.0, "A5"), (15.0, "D6"), (16.0, "E6"), (16.8, "G6"))
    band.play("music box", [(at(s), 1.6, n, 0.45) for s, n in tune], pan=0.2)
    # feet up
    band.play("pizzicato", [(at(17.85 + 0.28 * i), 0.4, n, 0.65) for i, n in enumerate(("C4", "E4", "G4", "C5"))])
    band.play("celesta", [(at(s), 1.6, n, 0.5) for s, n in ((19.4, "G5"), (19.9, "E5"), (20.4, "C5"))])
    # the lights come up, and a light walk to the end
    for index, s in enumerate(np.arange(21.0, 26.5, 0.5)):
        band.play("pizzicato", [(at(s), 0.6, ("C3", "G3", "A2", "E3", "F2", "C3", "G2", "D3")[index % 8], 0.45)])
    band.play("clarinet", [(at(s), 0.9, n, 0.35) for s, n in ((21.5, "E5"), (22.5, "G5"), (23.5, "F5"), (24.5, "A5"), (25.5, "G5"))])
    band.play("music box", [(at(27.1), 0.8, "E5", 0.5), (at(27.4), 0.8, "G5", 0.5), (at(27.65), 0.8, "C6", 0.55)])
    return band.render(SECONDS)


def things() -> np.ndarray:
    """The tear, the surf, the comb's teeth, and the toe on the boards, from noise and partials."""
    n = int(SECONDS * RATE)
    t = np.arange(n) / RATE
    random = np.random.default_rng(154)
    noise = random.standard_normal(n)

    def low(samples: int) -> np.ndarray:
        return np.convolve(noise, np.ones(samples) / samples, mode="same") * np.sqrt(samples / 4)

    def burst(at: float, width: float) -> np.ndarray:
        return np.where(t >= at, np.exp(-np.maximum(t - at, 0) / width), 0.0)

    def span(on: float, off: float, fade: float) -> np.ndarray:
        return np.clip(np.minimum((t - on) / fade, (off - t) / fade), 0, 1)

    crackle = 0.4 + 0.6 * (np.sin(2 * np.pi * (38 * t + 30 * t * t)) > 0)
    track = 0.14 * (low(3) - low(30) * 0.3) * crackle * span(0.75, 1.5, 0.03)
    # the cloth falls, and the boards
    track += 0.16 * low(60) * burst(2.55, 0.09)
    # surf under the new sea, one swell for each wave the combs make
    swell = 0.55 + 0.45 * np.cos(2 * np.pi * 0.34 * t)
    track += 0.030 * low(14) * swell * (span(10.6, 11.6, 0.4) + span(11.6, 21.4, 0.6))
    for at in (22.3, 26.68):
        track += 0.12 * np.sin(2 * np.pi * 150 * t) * burst(at, 0.05) + 0.05 * low(4) * burst(at, 0.012)
    for at in np.arange(3.55, 3.85, 0.035):
        track += 0.03 * np.sin(2 * np.pi * (1500 + 3000 * (at - 3.55)) * t) * burst(at, 0.012)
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
         "-movflags", "+faststart", MEDIA / "V154.mp4"],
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
            subprocess.run(["node", SHADE, HERE / "v154.glsl", "--seconds", str(SECONDS), "--out", clip, "--scale", arguments.scale, "--workers", "4"], check=True)
        encode(clip, mix)


if __name__ == "__main__":
    main()
