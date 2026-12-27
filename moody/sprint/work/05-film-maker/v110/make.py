# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V110, "The sea in the mug": build `sea.cpp`, speak and caption it, play the score, and encode.

    /opt/moody-tools/bin/python moody/sprint/work/05-film-maker/v110/make.py --factory <dir> --reader <read_aloud.py>

28 s at 30 fps, 1080x1920, on the plan of V118's script: one process of `sea.cpp` per frame, the script spoken once
by the sprint's `read_aloud.py` and placed line by line, recorded instruments from the factory's `band.py`, and V25's
`pill` for the captions. The sea itself is filtered noise swelling in waves, and it falls silent in the quiet room.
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
from scipy.signal import lfilter

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "media" / "V110.mp4"
W, H, FPS, SECONDS, RATE = 1080, 1920, 30, 28.0, 48000
TOP = 258

# (spoken from, the words)
LINES = [
    (0.3, "Far inland, she heard the sea."),
    (3.6, "No shell for him. He took a mug."),
    (6.7, "Same sea."),
    (8.3, "So where does it come from?"),
    (10.9, "The fridge, the street, and footsteps go in."),
    (14.0, "It is the room you hear, turned up by the hollow."),
    (17.8, "Try it somewhere noisy, then somewhere quiet."),
    (22.4, "What hums at your place? Describe the sound in a chat; a cartoon creature walks out."),
]

# (shown from, shown until, rows)
CARDS = [
    (0.3, 2.9, ["Far inland,", "she heard the sea."]),
    (3.6, 5.0, ["No shell for him."]),
    (5.0, 6.5, ["He took a mug."]),
    (6.7, 8.0, ["Same sea."]),
    (8.3, 10.5, ["So where does", "it come from?"]),
    (10.9, 13.8, ["The fridge, the street,", "and footsteps go in."]),
    (14.0, 17.6, ["It is the room you hear,", "turned up by the hollow."]),
    (17.8, 22.0, ["Try it somewhere noisy,", "then somewhere quiet."]),
    (22.4, 24.0, ["What hums", "at your place?"]),
    (24.0, SECONDS, ["Describe the sound in a chat;", "a cartoon creature walks out."]),
]
ADDRESS = 25.0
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
        v25.pill(draw, "Open moody.tools", TOP + 212 - pop, 62, "#12101a", (255, 209, 102, 255))
    return layer


def score(path: Path, work: Path, factory: Path, reader: Path) -> None:
    """Write the sound: the turns and the days, his bad playing, the glass, and the tune come right."""
    sys.path.insert(0, str(factory))
    import band

    beat = 60 / 96
    b = band.Band(bpm=96, seed=110)
    parts: dict[str, list] = {}

    def note(instrument: str, at: float, seconds: float, what, strength: float) -> None:
        parts.setdefault(instrument, []).append((at / beat, seconds / beat, what, strength))

    for i, what in enumerate(["D4", "A4", "D5", "F#5", "A5", "D6"]):
        note("harp", 0.05 + i * 0.09, 1.2, what, 0.55)
    note("slow strings", 0.0, 8.2, ["D3", "A3", "F#4"], 0.28)
    for i, what in enumerate(["F#4", "A4", "D5", "C#5", "A4", "B4", "G4", "A4"]):
        note("clarinet", 1.4 + i * 0.6, 0.5, what, 0.36)
    for i, what in enumerate(["D4", "F#4", "A4", "D5", "F#5"]):
        note("harp", 5.3 + i * 0.12, 1.0, what, 0.45)
    for i, what in enumerate(["D3", "F3", "G3", "A3"]):
        note("pizzicato", 8.4 + i * 0.5, 0.2, what, 0.5)
    # the three noises walk in: a bassoon hum, pizzicato for the street, low plucks for the steps
    note("bassoon", 10.9, 3.0, "D2", 0.34)
    for i in range(6):
        note("pizzicato", 11.6 + i * 0.22, 0.15, ["A3", "D4"][i % 2], 0.4)
    for i in range(6):
        note("upright bass", 12.2 + i * 0.28, 0.2, ["D2", "A2"][i % 2], 0.4)
    note("slow strings", 13.8, 3.8, ["B2", "F#3", "D4"], 0.34)
    for i, what in enumerate(["D4", "F#4", "A4", "D5", "F#5", "A5"]):
        note("harp", 13.8 + i * 0.16, 1.2, what, 0.4 + i * 0.03)
    for i in range(3):
        note("pizzicato", 17.9 + i * 0.4, 0.2, ["D4", "A4", "F#4"][i], 0.45)
    for i, what in enumerate(["A5", "F#5", "D5", "E5"]):  # the hush: a few small notes, so that it is quiet and not dead
        note("celesta", 20.1 + i * 0.45, 0.8, what, 0.3)
    # the room comes back
    note("slow strings", 22.2, 5.8, ["D3", "A3", "F#4"], 0.28)
    for i, what in enumerate(["D4", "F#4", "A4", "D5", "B4", "A4", "F#4", "G4", "A4", "B4", "A4", "F#4", "D4"]):
        note("clarinet", 22.4 + i * 0.4, 0.35 if i < 12 else 0.9, what, 0.34)
    for i in range(8):
        note("upright bass", 22.4 + i * beat, 0.3, ["D2", "A2"][i % 2], 0.4)
    for instrument, notes in parts.items():
        b.play(instrument, notes)
    length = int(SECONDS * RATE)
    music = b.render(SECONDS)
    music = np.pad(music, ((0, max(0, length - len(music))), (0, 0)))[:length]
    clock = np.arange(len(music)) / RATE

    # the sea in the shell: noise through two one-pole filters, swelling in waves, gone while the room is quiet
    noise = np.random.default_rng(110).standard_normal((length, 2))
    low = lfilter([0.09], [1, -0.91], noise, axis=0)
    low -= lfilter([0.02], [1, -0.98], low, axis=0)
    swell = 0.55 + 0.45 * np.sin(2 * np.pi * clock / 2.9 - 0.4) ** 2
    there = np.interp(clock, [0, 0.1, 0.55, 2.0, 8.2, 9.6, 13.8, 14.3, 17.6, 19.3, 20.1, 22.2, 22.9, 28],
                      [0.6, 1.0, 1.6, 0.9, 0.8, 0.25, 0.25, 0.9, 0.7, 0.7, 0.0, 0.0, 0.6, 0.6])
    music += low / np.abs(low).max() * (swell * there * 0.22)[:, None]

    knocks = [("perc_swoosh", 0.6, 1.0, at, -18) for at in (0.02, 1.3, 8.3, 23.0)]
    knocks += [("drum_tom_mid_soft", 1.6, 0.15, at, -20) for at in (11.9, 12.7, 13.4)]
    knocks += [("elec_blup", 0.8, 0.3, at, -18) for at in (13.9, 14.1)]
    knocks += [("perc_snap", 0.8, 0.15, 5.3, -18), ("elec_ping", 1.5, 0.3, 25.0, -22)]
    for name, pitch, long, at, gain in knocks:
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
    parser.add_argument("--sheet", type=Path, default=Path(tempfile.gettempdir()) / "v110-stills.jpg", help="where the stills go")
    args = parser.parse_args()
    cores = os.cpu_count() or 1
    with tempfile.TemporaryDirectory() as temporary:
        work = Path(temporary)
        binary, track = work / "sea", work / "track.wav"
        subprocess.run(["g++", "-O3", "-march=native", "-std=c++20", str(HERE / "sea.cpp"), "-o", str(binary)], check=True)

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
