# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Render V85: the flock, the captions, and a draft sound.

    /opt/moody-tools/bin/python moody/sprint/work/03-shader-artist/v85/make.py
    /opt/moody-tools/bin/python moody/sprint/work/03-shader-artist/v85/make.py --still 0,8.6,18 --still-out s.jpg

The picture is `flock.cpp`, compiled here. The voice is the Scout's `read_aloud.py` and the music the factory's
`band.py` (recorded instruments), each taken from its branch of a light clone named by `SPRINT_CLONE`; the
factory's `tools/setup.sh` lists what the instruments need.
"""

from __future__ import annotations

import argparse
import importlib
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
READER = "origin/claude/sprint-12-scout:moody/sprint/work/12-scout/tools/read_aloud.py"
BAND = "origin/claude/epic-wozniak-o4tvfa:moody/sprint/factory/tools/band.py"
FPS, SECONDS, RATE = 30, 28.0, 48000
FRAME = 1080 * 1920 * 3
TEXT_X = 515
WHITE, LIME, PALE = (255, 255, 255), (198, 255, 61), (236, 232, 224)
# When each line starts, what is said, and the caption, with `|` between its rows.
LINES = (
    (0.15, "Who is leading them?", "who is leading them?"),
    (2.0, "Is it the one in front?", "is it the one|in front?"),
    (4.6, "The flock turns, and now it trails behind.", "the flock turns,|and now it trails behind"),
    (7.8, "This one watches only about seven neighbors.", "this one watches only|about seven neighbors"),
    (11.15, "When they turn, it turns.", "when they turn,|it turns"),
    (13.55, "Then a falcon comes.", "then a falcon comes"),
    (15.85, "One bird swerves. Its neighbors follow. Then theirs.", "one bird swerves.|its neighbors follow.|then theirs."),
    (19.6, "No leader. Just neighbors, all the way through.", "no leader. just neighbors,|all the way through"),
    (22.8, "What would you fill a sky with? Tell a chat.", "what would you fill|a sky with? tell a chat."),
    (25.6, "Open moody dot tools.", ""),
)


def font(name: str, size: int) -> ImageFont.FreeTypeFont:
    """The installed font that fontconfig gives for `name`."""
    path = subprocess.run(["fc-match", "-f", "%{file}", name], capture_output=True, text=True, check=True).stdout
    return ImageFont.truetype(path, size)


CAPTION, ADDRESS, SMALL = font("Archivo Black", 54), font("Archivo Black", 72), font("IBM Plex Mono:semibold", 36)


def ramp(t: float, on: float, off: float, fade: float = 0.15) -> float:
    """Opacity of something shown from `on` to `off` seconds."""
    return max(0.0, min(1.0, (t - on) / fade, (off - t) / fade))


def overlay(t: float, spoken: list[float]) -> Image.Image:
    """The captions of the frame at `t`, on a clear ground."""
    picture = Image.new("RGBA", (1080, 1920), (0, 0, 0, 0))

    def word(x: float, y: float, text: str, face: ImageFont.FreeTypeFont, color: tuple[int, int, int], alpha: float) -> None:
        if alpha <= 0:
            return
        sheet = Image.new("RGBA", picture.size, (0, 0, 0, 0))
        ImageDraw.Draw(sheet).text((x, y), text, font=face, fill=color, anchor="mm", stroke_width=6, stroke_fill=(30, 18, 36))
        if alpha < 1:
            sheet.putalpha(sheet.getchannel("A").point(lambda value: int(value * alpha)))
        picture.alpha_composite(sheet)

    for index, (start, _, caption) in enumerate(LINES):
        if not caption:
            continue
        rows = caption.split("|")
        following = LINES[index + 1][0] if index + 1 < len(LINES) else SECONDS
        off = min(spoken[index] + 0.5, following - 0.05)
        # From the invitation on, the words stand in the clear sky above the birds going to roost.
        base = 420 if index >= 8 else 1480 - 66 * (len(rows) - 1)
        for row, text in enumerate(rows):
            word(TEXT_X, base + 66 * row, text, CAPTION, WHITE, ramp(t, start - 0.1 if index else -1.0, off, 0.1))
    model = ramp(t, 9.4, 12.9, 0.3) + ramp(t, 16.0, 19.4, 0.3)
    word(TEXT_X, 290, "a simple model of a flock", SMALL, PALE, model)
    word(TEXT_X, 385, "Drawn in code.", CAPTION, WHITE, ramp(t, 25.55, 99.0))
    word(TEXT_X, 475, "open moody.tools", ADDRESS, LIME, ramp(t, 25.7, 99.0))
    return picture


def take(branch_path: str, out: Path) -> None:
    """Copy a file of another seat's branch to `out`."""
    out.write_bytes(subprocess.run(["git", "-C", CLONE, "show", branch_path], capture_output=True, check=True).stdout)


def speak(work: Path) -> tuple[np.ndarray, list[float]]:
    """The voice track, and when each line of it ends."""
    take(READER, work / "read_aloud.py")
    track = np.zeros(int(SECONDS * RATE))
    ends = []
    for index, (start, text, _) in enumerate(LINES):
        (work / f"l{index}.txt").write_text(text + "\n", encoding="utf-8")
        subprocess.run([sys.executable, work / "read_aloud.py", work / f"l{index}.txt", "--out", work / f"v{index}"], check=True, capture_output=True)
        line, rate = soundfile.read(work / f"v{index}.wav")
        line = np.interp(np.arange(int(len(line) * RATE / rate)) / RATE, np.arange(len(line)) / rate, line)
        ends.append(start + len(line) / RATE)
        following = LINES[index + 1][0] if index + 1 < len(LINES) else SECONDS
        print(f"line {index}: {start:.2f} to {ends[-1]:.2f}" + ("  RUNS INTO THE NEXT" if ends[-1] > following else ""))
        first = int(start * RATE)
        line = line[: len(track) - first]
        track[first : first + len(line)] += line
    return track, ends


def music(work: Path) -> np.ndarray:
    """Harp and strings for the flock, a low tremolo for the falcon, a plucked note a link, and celesta at dusk.

    The tempo is 60, so a beat is a second and the score reads in the picture's own times.
    """
    take(BAND, work / "band.py")
    sys.path.insert(0, str(work))
    band = importlib.import_module("band").Band(bpm=60, seed=85, room=0.45)
    chords = ((0.0, 3.5, ("D3", "A3", "F#4")), (3.5, 3.5, ("B2", "F#3", "D4")), (7.0, 3.5, ("G2", "D3", "B3")),
              (10.5, 3.0, ("A2", "E3", "C#4")), (19.4, 3.4, ("G2", "D3", "B3")), (22.8, 2.8, ("A2", "E3", "C#4")), (25.6, 2.4, ("D3", "A3", "F#4")))
    band.play("slow strings", [(at, long, list(tones), 0.42) for at, long, tones in chords], gain=-5, swell=0.3)
    harp = []
    for at, long, tones in chords:
        figure = (tones[0], tones[1], tones[2], tones[1].replace("3", "4"), tones[2], tones[1])
        harp += [(at + i * 0.44, 0.9, figure[i % 6], 0.5 - 0.1 * (i % 2)) for i in range(int(long / 0.44))]
    band.play("harp", harp, gain=-2, pan=-0.2)
    band.play("clarinet", [(0.3, 1.2, "A4", 0.45), (2.1, 1.0, "B4", 0.4), (4.7, 1.6, "F#4", 0.45), (7.9, 1.4, "D5", 0.4), (9.4, 1.6, "B4", 0.4),
                           (11.3, 0.5, "A4", 0.4), (11.8, 1.3, "E5", 0.45), (19.6, 1.5, "D5", 0.45), (21.2, 1.4, "B4", 0.4)], gain=-4, pan=0.25)
    band.play("tremolo strings", [(13.4, 2.6, ["D2", "A2"], 0.55), (15.9, 3.4, ["C#2", "G#2"], 0.5)], swell=0.5)
    band.play("timpani", [(13.5, 1.0, "D2", 0.5), (15.85, 1.2, "A1", 0.8)], gain=-3)
    steps = ("D3", "F3", "A3", "D4", "E4", "F4", "A4", "C5", "D5", "E5", "F5", "A5")
    wave = [(15.9, 0.4, "A3", 0.8), (16.75, 0.4, "D4", 0.7), (17.5, 0.4, "F4", 0.7)]
    wave += [(17.62 + 0.15 * i, 0.2, tone, 0.6 - 0.02 * i) for i, tone in enumerate(steps[2:])]
    band.play("pizzicato", wave, gain=1)
    band.play("celesta", [(22.9 + 0.33 * i, 1.0, tone, 0.45) for i, tone in enumerate(("A5", "F#5", "D5", "E5", "A4", "D5", "F#5", "A5"))]
              + [(25.7, 2.0, ["D5", "A5"], 0.5)], gain=-3, pan=0.3)
    return band.render(SECONDS)


def master(raw: Path, out: Path) -> None:
    """Gain to -14 LUFS from a measuring pass, with a limiter that keeps peaks under -1 dBTP."""
    heard = subprocess.run(["ffmpeg", "-hide_banner", "-i", raw, "-af", "ebur128", "-f", "null", "-"], capture_output=True, text=True, check=True).stderr
    gain = -13.6 - float(re.findall(r"I:\s+(-?[\d.]+) LUFS", heard)[-1])
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", raw, "-af", f"volume={gain:.2f}dB,alimiter=limit=0.74:attack=3:release=60:level=false", "-ar", str(RATE), out], check=True)


def sound(work: Path, voice: np.ndarray) -> None:
    """Write the draft mix: the music, ducked under the voice."""
    bed = music(work)[: len(voice)]
    bed = np.pad(bed, ((0, len(voice) - len(bed)), (0, 0)))
    bed *= 0.22 / max(np.abs(bed).max(), 1e-9)
    loud = np.convolve(np.abs(voice), np.ones(4800) / 4800, mode="same")
    bed *= (1 - 0.5 * np.clip(loud / 0.04, 0, 1))[:, None]
    bed += (0.75 * voice / np.max(np.abs(voice)))[:, None]
    bed *= np.minimum(1.0, (SECONDS - np.arange(len(voice)) / RATE) / 0.3)[:, None]
    soundfile.write(work / "raw.wav", bed, RATE, subtype="FLOAT")
    master(work / "raw.wav", work / "mix.wav")


def encode(flock: Path, mix: Path, spoken: list[float]) -> None:
    """Lay the words over the flock's frames as they are drawn and write the video under the BT.709 matrix."""
    drawer = subprocess.Popen([flock], stdout=subprocess.PIPE)
    MEDIA.mkdir(exist_ok=True)
    encoder = subprocess.Popen(
        ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "1080x1920", "-r", str(FPS), "-i", "-", "-i", mix,
         "-map", "0:v", "-map", "1:a", "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p",
         "-c:v", "libx264", "-preset", "slow", "-crf", "21", "-maxrate", "3000k", "-bufsize", "6000k",
         "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-c:a", "aac", "-b:a", "192k", "-t", str(SECONDS),
         "-movflags", "+faststart", MEDIA / "V85.mp4"],
        stdin=subprocess.PIPE,
    )
    assert drawer.stdout is not None and encoder.stdin is not None
    for index in range(int(SECONDS * FPS)):
        picture = Image.frombytes("RGB", (1080, 1920), drawer.stdout.read(FRAME)).convert("RGBA")
        picture.alpha_composite(overlay(index / FPS, spoken))
        encoder.stdin.write(picture.convert("RGB").tobytes())
    encoder.stdin.close()
    if encoder.wait() or drawer.wait():
        raise SystemExit("the render failed")


def main() -> None:
    """Render stills for checking, or the whole film."""
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--still")
    parser.add_argument("--still-out", default="stills.jpg")
    arguments = parser.parse_args()
    with tempfile.TemporaryDirectory() as folder:
        work = Path(folder)
        flock = work / "flock"
        subprocess.run(["g++", "-O3", "-march=native", "-ffast-math", "-fopenmp", "-std=c++17", HERE / "flock.cpp", "-o", flock], check=True)
        voice, spoken = speak(work)
        if arguments.still:
            times = arguments.still.split(",")
            raw = subprocess.run([flock, *times], capture_output=True, check=True).stdout
            sheet = Image.new("RGB", (440 * min(len(times), 6) - 8, 776 * ((len(times) + 5) // 6) - 8), (110, 110, 110))
            for index, t in enumerate(times):
                frame = Image.frombytes("RGB", (1080, 1920), raw[index * FRAME : (index + 1) * FRAME]).convert("RGBA")
                frame.alpha_composite(overlay(float(t), spoken))
                sheet.paste(frame.convert("RGB").resize((432, 768), Image.Resampling.LANCZOS), (440 * (index % 6), 776 * (index // 6)))
            sheet.save(arguments.still_out, quality=90)
            return
        sound(work, voice)
        encode(flock, work / "mix.wav", spoken)


if __name__ == "__main__":
    main()
