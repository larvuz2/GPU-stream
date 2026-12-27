# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V141, "Two chairs": build `chairs.cpp`, speak and caption it, play the score, and encode.

    /opt/moody-tools/bin/python moody/sprint/work/05-film-maker/v141/make.py --factory <dir> --reader <read_aloud.py>

29.5 s at 30 fps, 1080x1920, on the plan of V110's script: one process of `chairs.cpp` per frame, the script spoken once
by the sprint's `read_aloud.py` and placed line by line, recorded instruments from the factory's `band.py`, and V25's
`pill` for the captions. The band plays a small waltz that stops for each trouble.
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
OUT = HERE.parent / "media" / "V141.mp4"
W, H, FPS, SECONDS, RATE = 1080, 1920, 30, 29.5, 48000
TOP = 258

# (spoken from, the words)
LINES = [
    (23.8, "Ever hauled something silly across town? Describe that trek in a chat; watch it animated."),
]

# (shown from, shown until, rows)
CARDS = [
    (23.8, 25.5, ["Ever hauled something silly", "across town?"]),
    (25.5, SECONDS, ["Describe that trek in a chat;", "watch it animated."]),
]
ADDRESS = 27.0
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
    """Write the sound: a waltz for the crossing, a stop for each trouble, a hush at the table, and the waltz again."""
    sys.path.insert(0, str(factory))
    import band

    beat = 60 / 100
    b = band.Band(bpm=100, seed=141)
    parts: dict[str, list] = {}

    def note(instrument: str, at: float, seconds: float, what, strength: float) -> None:
        parts.setdefault(instrument, []).append((at / beat, seconds / beat, what, strength))

    def waltz(start: float, stop: float, strength: float) -> None:
        bars = [("D2", ["F#3", "A3"]), ("A2", ["E3", "G3"]), ("G2", ["D3", "B3"]), ("A2", ["E3", "A3"])]
        for i in range(int((stop - start) / beat)):
            when = start + i * beat
            low, high = bars[(i // 3) % 4]
            if i % 3 == 0:
                note("upright bass", when, 0.5, low, strength)
            else:
                note("pizzicato", when, 0.2, high, strength * 0.7)

    def tune(start: float, notes: list, instrument: str, strength: float) -> None:
        for i, what in enumerate(notes):
            note(instrument, start + i * beat, beat * 0.9, what, strength)

    waltz(0.1, 3.4, 0.45)
    tune(0.7, ["D5", "F#5", "A5", "F#5"], "clarinet", 0.34)
    note("bassoon", 3.5, 0.5, "A2", 0.4)
    note("bassoon", 4.35, 0.9, "D2", 0.45)
    waltz(5.4, 8.6, 0.45)
    tune(5.4, ["F#5", "E5", "D5", "A4", "D5"], "clarinet", 0.34)
    tune(8.7, ["A2", "C#3", "E3", "A2", "C#3"], "bassoon", 0.4)
    for i, what in enumerate(["E5", "G5", "B5"]):
        note("celesta", 10.1 + i * 0.2, 0.5, what, 0.35)
    note("slow strings", 12.2, 3.0, ["B2", "F#3", "D4"], 0.3)
    for i in range(9):
        note("pizzicato", 13.0 + i * 0.22, 0.12, ["D4", "E4", "F4", "G4", "G#4", "A4", "A#4", "B4", "C5"][i], 0.4)
    for i, what in enumerate(["D3", "A3", "D4", "F#4", "A4", "D5", "F#5"]):
        note("harp", 15.2 + i * 0.09, 1.2, what, 0.45)
    note("slow strings", 17.4, 4.2, ["G2", "D3", "B3"], 0.26)
    tune(18.0, ["B4", "D5", "G5", "F#5", "D5", "A4"], "clarinet", 0.3)
    note("harp", 19.6, 1.5, "D4", 0.45)
    note("bassoon", 22.4, 0.8, "A2", 0.4)
    note("celesta", 23.0, 0.8, "E5", 0.3)
    waltz(23.6, SECONDS - 0.4, 0.45)
    tune(24.0, ["D5", "F#5", "A5", "B5", "A5", "F#5", "E5", "A5", "D5"], "clarinet", 0.3)
    for instrument, notes in parts.items():
        b.play(instrument, notes)
    length = int(SECONDS * RATE)
    music = b.render(SECONDS)
    music = np.pad(music, ((0, max(0, length - len(music))), (0, 0)))[:length]
    clock = np.arange(len(music)) / RATE

    knocks = [("perc_swoosh", 0.5, 0.8, at, -14) for at in (0.1, 2.1, 6.3, 7.9, 25.2)]
    knocks += [("perc_swoosh", 0.35, 1.6, 15.4, -11), ("drum_tom_mid_soft", 0.9, 0.3, 4.4, -12)]
    knocks += [("elec_blup", 1.0, 0.3, at, -20) for at in (9.4, 11.1, 12.3, 26.6, 28.0)]
    knocks += [("perc_snap", 0.8, 0.15, 13.0, -18), ("perc_swoosh", 1.8, 0.2, 18.5, -18), ("elec_ping", 1.5, 0.3, 23.55, -22)]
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
    parser.add_argument("--sheet", type=Path, default=Path(tempfile.gettempdir()) / "v141-stills.jpg", help="where the stills go")
    args = parser.parse_args()
    cores = os.cpu_count() or 1
    with tempfile.TemporaryDirectory() as temporary:
        work = Path(temporary)
        binary, track = work / "chairs", work / "track.wav"
        subprocess.run(["g++", "-O3", "-march=native", "-std=c++20", str(HERE / "chairs.cpp"), "-o", str(binary)], check=True)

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
