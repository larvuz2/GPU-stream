# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V148, "The one note": build `note.cpp`, speak and caption it, play the score, and encode.

    /opt/moody-tools/bin/python moody/sprint/work/05-film-maker/v148/make.py --factory <dir> --reader <read_aloud.py>

30 s at 30 fps, 1080x1920, on the plan of V141's script: one process of `note.cpp` per frame, the invitation spoken by the
sprint's `read_aloud.py`, recorded instruments from the factory's `band.py`, and V25's `pill` for the captions. The
orchestra swells and breaks off where the cymbals should sound; from there to the moth's flight the track is exactly
nothing, and no cymbal is ever heard.
"""
import argparse
import importlib.util
import json
import os
import subprocess
import sys
import tempfile
from collections import deque
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import soundfile
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "media" / "V148.mp4"
W, H, FPS, SECONDS, RATE = 1080, 1920, 30, 30.0, 48000
TOP = 258

# (spoken from, the words)
LINES = [
    (24.0, "Ever stopped just short? Describe your near miss in a chat; the encore is a cartoon."),
]

# (shown from, shown until, rows)
CARDS = [
    (24.0, 25.6, ["Ever stopped just short?"]),
    (25.6, 27.2, ["Describe your near miss", "in a chat;"]),
    (27.2, SECONDS, ["The encore is a cartoon."]),
]
ADDRESS = 27.6
"""When moody.tools comes on, under the second half of the invitation."""

_spec = importlib.util.spec_from_file_location("v25", HERE.parent / "v25" / "make.py")
v25 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(v25)


def caption(t: float) -> Image.Image:
    """The words over the frame at `t`."""
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer)
    up: list[str] = []  # the rows of the card before, which stay where they are when a row is added under them
    for start, end, rows in CARDS:
        if start - 0.05 <= t < end:
            for row, text in enumerate(rows):
                pop = 0 if text in up else int(20 * max(0.0, 1 - (t - start) / 0.2))
                v25.pill(draw, text, TOP + 100 * row - pop, 54, "#fffaf0", (22, 24, 44, 228))
        up = rows
    if t >= ADDRESS:
        pop = int(20 * max(0.0, 1 - (t - ADDRESS) / 0.2))
        v25.pill(draw, "Open moody.tools", TOP + 112 - pop, 62, "#12101a", (255, 209, 102, 255))
    return layer


def score(path: Path, work: Path, factory: Path, reader: Path) -> None:
    """Write the sound: a crash stopped short, the waits, a crescendo, the hole, the flight, and the applause."""
    sys.path.insert(0, str(factory))
    import band

    b = band.Band(bpm=60, seed=148)  # a beat is a second
    parts: dict[str, list] = {}

    def note(instrument: str, at: float, seconds: float, what, strength: float) -> None:
        parts.setdefault(instrument, []).append((at, seconds, what, strength))

    def run(instrument: str, at: float, step: float, notes: str, strength: float, long: float = 0.0) -> None:
        for i, what in enumerate(notes.split()):
            note(instrument, at + i * step, long or step * 0.9, what, strength)

    note("strings", 0.0, 0.65, ["D3", "A3", "F#4", "D5"], 0.75)
    note("french horn", 0.0, 0.65, ["A3", "D4"], 0.7)
    run("timpani", 0.0, 0.11, "D2 D2 D2 D2 D2 D2", 0.6)
    run("bassoon", 1.2, 0.3, "A2 D2", 0.5, 0.5)
    run("pizzicato", 2.0, 0.3, "D4 A3 D4 A3", 0.35)
    note("harp", 3.0, 0.8, ["B3", "D4", "F#4"], 0.45)
    run("clarinet", 3.5, 0.42, "F#4 F4 D4", 0.35)
    run("pizzicato", 4.9, 0.3125, "D4 E4 F#4 G4 A4 B4 C#5 D5", 0.4)
    run("upright bass", 4.9, 0.625, "D2 A2 D2 A2", 0.4)
    run("flute", 7.4, 0.4, "A5 F#5 D5 E5 F#5 A5", 0.34)
    run("harp", 7.4, 0.4, "D3 A3 F#3 A3 D3 A3", 0.35, 0.8)
    note("slow strings", 7.4, 2.4, ["D3", "F#3", "A3"], 0.25)
    run("trombone", 9.9, 0.18, "D3 F#3 A3", 0.6, 0.4)
    run("bassoon", 10.85, 0.35, "F3 E3 D#3", 0.55)
    for i in range(20):  # the music grows
        at, grow = 11.9 + i * 0.235, i / 19
        note("upright bass", at, 0.22, ["D2", "D2", "A2", "A2"][i // 5], 0.35 + 0.5 * grow)
        note("pizzicato" if i < 10 else "violin", at, 0.2, "D4 F#4 A4 D5 E4 G4 A4 E5 F#4 A4 D5 F#5 G4 B4 D5 G5 A4 C#5 E5 A5".split()[i], 0.35 + 0.5 * grow)
    note("slow strings", 11.9, 2.4, ["D3", "A3", "F#4"], 0.4)
    note("tremolo strings", 14.2, 2.42, ["A2", "E3", "C#4", "A4", "E5"], 0.85)
    note("french horn", 13.2, 1.0, ["D3", "A3"], 0.55)
    note("brass", 14.2, 2.42, ["A3", "C#4", "E4", "G4"], 0.8)
    for i in range(40):
        note("timpani", 14.2 + i * 0.06, 0.1, "A2", 0.25 + 0.7 * i / 39)

    run("harp", 19.25, 0.16, "D4 F#4 A4 D5 F#5 A5", 0.3, 1.2)
    run("celesta", 19.5, 0.35, "A5 D6 F#6 E6", 0.28, 0.9)
    note("slow strings", 20.3, 1.4, ["G3", "B3", "D4"], 0.3)
    note("cello", 20.9, 0.8, "D3", 0.4)
    for i in range(14):
        at = 21.6 + i * 0.6
        note("upright bass", at, 0.4, ["D2", "A2", "G2", "A2"][i % 4], 0.45)
        note("pizzicato", at + 0.3, 0.2, ["F#4", "E4", "D4", "E4"][i % 4], 0.35)
    run("clarinet", 21.8, 0.3, "D5 F#5 A5 F#5", 0.34)
    note("celesta", 23.2, 1.0, ["D6", "A5"], 0.55)
    note("harp", 23.2, 1.5, ["D3", "A3", "D4", "F#4"], 0.5)
    run("flute", 24.4, 0.6, "A5 B5 A5 F#5 E5 F#5", 0.22)
    run("flute", 27.5, 0.13, "D5 F#5 A5 D6 A5 D6 F#6", 0.35)
    note("strings", 29.0, 0.9, ["D3", "A3", "F#4", "D5"], 0.45)
    for instrument, notes in parts.items():
        b.play(instrument, notes)
    length = int(SECONDS * RATE)
    music = b.render(SECONDS)
    music = np.pad(music, ((0, max(0, length - len(music))), (0, 0)))[:length]
    clock = np.arange(len(music)) / RATE
    music *= np.clip((16.66 - clock) / 0.04, 0, 1)[:, None] + (clock >= 19.2)[:, None]  # the hole: nothing at all

    rng = np.random.default_rng(148)
    for _ in range(420):  # applause
        at = float(rng.uniform(21.7, 25.8))
        fade = min(1.0, (at - 21.6) / 0.5, (26.0 - at) / 1.6)
        band.place(music, band.hit("perc_snap", float(rng.uniform(0.7, 1.3)), 0.12), at, -27 + 8 * np.log10(max(fade, 0.05)) + float(rng.uniform(-4, 2)))
    for name, pitch, long, at, gain in [("perc_swoosh", 1.2, 0.4, 0.62, -15), ("perc_swoosh", 0.6, 0.5, 2.0, -20),
                                        ("perc_swoosh", 0.6, 0.5, 13.3, -18), ("perc_swoosh", 2.0, 0.2, 27.6, -20)]:
        band.place(music, band.hit(name, pitch, long), at, gain)

    (work / "script.txt").write_text("\n\n".join(words for _, words in LINES) + "\n", encoding="utf-8")
    subprocess.run([sys.executable, str(reader), "script.txt", "--out", "voice", "--speed", "1.1"], cwd=work, check=True,
                   stdout=subprocess.DEVNULL)
    spoken = band.read(work / "voice.wav")
    spoken *= 0.75 / np.abs(spoken).max()
    times = json.loads((work / "voice.words.json").read_text(encoding="utf-8"))["words"]
    duck = np.ones(len(music))
    voices, at, free = [], 0, 0.0
    for start, words in LINES:
        said = times[at: at + len(words.split())]
        at += len(said)
        speech = spoken[int(max(0.0, said[0]["start"] - 0.03) * RATE): int((said[-1]["end"] + 0.12) * RATE)].copy()
        ramp = np.minimum(1.0, np.arange(len(speech)) / (0.01 * RATE))
        speech *= np.minimum(ramp, ramp[::-1])[:, None]
        stop = start + len(speech) / RATE
        if start < free:
            raise SystemExit(f"two lines overlap at {start}")
        free = stop
        under = music[int(start * RATE): int(stop * RATE)] * 0.22  # what the duck below leaves of it
        over = 10 * np.log10(np.mean(speech**2) / np.mean(under**2))
        print(f"{start:5.2f} to {stop:5.2f}  voice {over:4.1f} dB over the rest  {words}")
        duck = np.minimum(duck, 1 - 0.78 * np.clip(np.minimum((clock - start + 0.2) / 0.2, (stop + 0.3 - clock) / 0.3), 0, 1))
        voices.append((speech, start))
    music *= duck[:, None]
    for speech, start in voices:
        band.place(music, speech, start)
    music *= np.minimum(1.0, (SECONDS - clock) / 0.25)[:, None]
    soundfile.write(path, music / max(1.0, np.abs(music).max()), RATE, subtype="FLOAT")


def main() -> None:
    """Compile the painter, then encode its captioned frames with the sound, or sheet a few of them."""
    parser = argparse.ArgumentParser()
    parser.add_argument("--factory", type=Path, required=True, help="the factory's tools folder")
    parser.add_argument("--reader", type=Path, required=True, help="the sprint's read_aloud.py")
    parser.add_argument("--stills", help="comma-separated seconds")
    parser.add_argument("--sheet", type=Path, default=Path(tempfile.gettempdir()) / "v148-stills.jpg", help="where the stills go")
    args = parser.parse_args()
    cores = os.cpu_count() or 1
    with tempfile.TemporaryDirectory() as temporary:
        work = Path(temporary)
        binary, track = work / "note", work / "track.wav"
        subprocess.run(["g++", "-O3", "-march=native", "-std=c++20", str(HERE / "note.cpp"), "-o", str(binary)], check=True)

        def frame(number: int) -> Image.Image:
            raw = subprocess.run([str(binary), str(number)], check=True, capture_output=True).stdout
            image = Image.frombytes("RGB", (W, H), raw).convert("RGBA")
            image.alpha_composite(caption(number / FPS))
            return image.convert("RGB")

        with ThreadPoolExecutor(cores) as pool:
            if args.stills:
                numbers = [round(float(t) * FPS) for t in args.stills.split(",")]
                sheet = Image.new("RGB", (366 * 6, 646 * ((len(numbers) + 5) // 6)), "gray")
                for index, image in enumerate(pool.map(frame, numbers)):
                    sheet.paste(image.resize((360, 640)), (366 * (index % 6), 646 * (index // 6)))
                sheet.save(args.sheet, quality=89)
                return
            score(track, work, args.factory.resolve(), args.reader.resolve())
            encoder = subprocess.Popen(
                ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                 "-i", str(track), "-vf", "scale=out_color_matrix=bt709:out_range=tv", "-af", "loudnorm=I=-13.6:TP=-2.5:LRA=11,alimiter=limit=0.68:level=false",
                 "-ar", str(RATE), "-c:v", "libx264", "-preset", "slow", "-crf", "20", "-maxrate", "2900k", "-bufsize", "5800k",
                 "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
                 "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", str(OUT)],
                stdin=subprocess.PIPE)
            pending: deque = deque()
            for number in range(round(SECONDS * FPS)):
                pending.append(pool.submit(frame, number))
                if len(pending) > 2 * cores:
                    encoder.stdin.write(pending.popleft().result().tobytes())
            while pending:
                encoder.stdin.write(pending.popleft().result().tobytes())
            encoder.stdin.close()
            if encoder.wait():
                raise SystemExit("the encode failed")
    print(f"{OUT} {OUT.stat().st_size / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
