# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V149, "Who took this picture?": build `album.cpp`, speak and caption it, play the score, and encode.

    /opt/moody-tools/bin/python moody/sprint/work/05-film-maker/v149/make.py --factory <dir> --reader <read_aloud.py>

30 s at 30 fps, 1080x1920, on the plan of V148's script: one process of `album.cpp` per frame, the child's few words and
the invitation spoken by the sprint's `read_aloud.py`, recorded instruments from the factory's `band.py`, and V25's
`pill` for the captions. The flip book gets a celesta, one note a page, so the wave can be heard as well as seen.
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
OUT = HERE.parent / "media" / "V149.mp4"
W, H, FPS, SECONDS, RATE = 1080, 1920, 30, 30.0, 48000
TOP = 258

# (spoken from, the words)
LINES = [
    (0.2, "Mom."),
    (0.85, "Uncle."),
    (1.5, "Dog."),
    (2.15, "Mom."),
    (3.75, "Where are you?"),
    (23.9, "Missed a great shot? Describe that moment in a chat; a cartoon can still catch it."),
]

# (shown from, shown until, rows)
CARDS = [
    (0.2, 0.85, ["Mom."]),
    (0.85, 1.5, ["Uncle."]),
    (1.5, 2.15, ["Dog."]),
    (2.15, 2.95, ["Mom."]),
    (3.75, 5.0, ["Where are you?"]),
    (23.9, 25.3, ["Missed a great shot?"]),
    (25.3, 27.2, ["Describe that moment", "in a chat"]),
    (27.2, SECONDS, ["A cartoon can still catch it."]),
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
    """Write the sound: the finger taps, the spreads, the hat three times, the flip book, and the spoken lines."""
    sys.path.insert(0, str(factory))
    import band

    b = band.Band(bpm=60, seed=149)  # a beat is a second
    frames = np.arange(round(19.8 * FPS), round(29.4 * FPS)) / FPS
    u = frames - 19.8  # pages gone since the flip began, as `pages` in `album.cpp` counts them
    gone = np.where(u < 2.2, 1.6 * u + 1.4545 * u * u, 10.56 + 8 * (u - 2.2)).astype(int)
    turns = [float(frames[np.argmax(gone >= k)]) for k in range(1, gone[-1] + 1)]
    parts: dict[str, list] = {}

    def note(instrument: str, at: float, seconds: float, what, strength: float) -> None:
        parts.setdefault(instrument, []).append((at, seconds, what, strength))

    def run(instrument: str, at: float, step: float, notes: str, strength: float, long: float = 0.0) -> None:
        for i, what in enumerate(notes.split()):
            note(instrument, at + i * step, long or step * 0.9, what, strength)

    run("pizzicato", 0.3, 0.65, "D4 F#4 A4 D4", 0.55, 0.4)  # one under each finger tap
    run("upright bass", 0.3, 1.3, "D2 A2", 0.4, 0.8)
    note("clarinet", 2.9, 0.9, "E4", 0.3)
    run("harp", 4.6, 0.3, "B3 D4 F#4", 0.35, 1.0)
    run("flute", 5.3, 0.25, "F#5 A5 D6", 0.3, 0.5)
    for start in (6.4, 8.4, 10.2):  # each spread skips along
        run("pizzicato", start + 0.1, 0.3, "D4 A4 F#4 A4 E4 B4", 0.35)
        run("upright bass", start + 0.1, 0.6, "D2 A2 G2", 0.4)
    run("clarinet", 6.6, 0.4, "A4 B4 A4 F#4", 0.33)
    run("bassoon", 7.3, 0.22, "F3 D3 A2", 0.5, 0.35)  # the cake
    run("flute", 8.6, 0.2, "D5 F#5 A5 F#5 D6", 0.33)  # the dog
    run("clarinet", 10.4, 0.35, "F#4 A4 D5 C#5 A4", 0.33)
    note("slow strings", 12.0, 2.6, ["B2", "F#3", "D4"], 0.25)
    run("pizzicato", 12.1, 0.14, "A4 F#4 D4", 0.45)  # the crumb
    note("cello", 13.6, 1.2, "B2", 0.4)
    for i, what in enumerate(["F#5", "G5"]):  # the same hat on two more pages
        note("celesta", 14.85 + 0.7 * i, 0.6, what, 0.45)
        note("harp", 14.85 + 0.7 * i, 0.7, ["D3", "A3"], 0.4)
    run("flute", 16.25, 0.14, "D5 E5 F#5 A5 B5", 0.3)
    note("slow strings", 16.25, 2.0, ["G3", "B3", "D4"], 0.3)
    note("celesta", 16.85, 0.9, ["D6", "A5"], 0.5)
    run("clarinet", 18.2, 0.3, "D4 E4 F#4", 0.35)
    run("bassoon", 18.75, 0.28, "A2 F#2", 0.45, 0.4)
    run("harp", 19.45, 0.07, "A3 D4 F#4 A4 D5", 0.35, 0.6)
    for k, at in enumerate(turns):  # the flip book: a note a page, rising and falling with the arm
        height = int(round(3 + 2.9 * np.sin(2 * np.pi * (k - 3) / 7)))
        note("celesta", at, 0.2, ["D5", "E5", "F#5", "A5", "B5", "D6", "E6"][height], 0.36 if at < 23.8 else 0.16)
    for i in range(15):
        note("upright bass", 20.0 + i * 0.6, 0.4, ["D2", "A2", "G2", "A2"][i % 4], 0.4)
    note("slow strings", 21.5, 6.1, ["D3", "F#3", "A3"], 0.25)
    note("strings", 28.9, 1.0, ["D3", "A3", "F#4", "D5"], 0.45)
    for instrument, notes in parts.items():
        b.play(instrument, notes)
    length = int(SECONDS * RATE)
    music = b.render(SECONDS)
    music = np.pad(music, ((0, max(0, length - len(music))), (0, 0)))[:length]
    clock = np.arange(len(music)) / RATE

    for at in (0.3, 0.95, 1.6, 2.25):
        band.place(music, band.hit("perc_snap", 0.7, 0.12), at, -16)
    for name, pitch, long, at, gain in [("perc_swoosh", 1.4, 0.3, 6.4, -18), ("perc_swoosh", 1.4, 0.3, 8.4, -18),
                                        ("perc_swoosh", 1.4, 0.3, 10.2, -18), ("perc_swoosh", 1.0, 0.3, 14.8, -17),
                                        ("perc_swoosh", 1.0, 0.3, 15.5, -17), ("perc_swoosh", 0.7, 0.4, 16.3, -19),
                                        ("perc_snap", 0.5, 0.15, 7.5, -14), ("perc_snap", 0.6, 0.12, 12.5, -20)]:
        band.place(music, band.hit(name, pitch, long), at, gain)
    for at in turns:  # paper from under the thumb, countable at first
        band.place(music, band.hit("perc_swoosh", 2.6, 0.09), at - 0.05, -22 if at < 23.7 else -33)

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
    parser.add_argument("--sheet", type=Path, default=Path(tempfile.gettempdir()) / "v149-stills.jpg", help="where the stills go")
    args = parser.parse_args()
    cores = os.cpu_count() or 1
    with tempfile.TemporaryDirectory() as temporary:
        work = Path(temporary)
        binary, track = work / "album", work / "track.wav"
        subprocess.run(["g++", "-O3", "-march=native", "-std=c++20", str(HERE / "album.cpp"), "-o", str(binary)], check=True)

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
                 "-i", str(track), "-vf", "scale=out_color_matrix=bt709:out_range=tv", "-af", "loudnorm=I=-14.1:TP=-2.5:LRA=11,alimiter=limit=0.68:level=false",
                 "-ar", str(RATE), "-c:v", "libx264", "-preset", "slow", "-crf", "20", "-maxrate", "2600k", "-bufsize", "5200k",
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
