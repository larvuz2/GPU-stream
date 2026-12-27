# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V161, "The footprints that got smaller": build `snow.cpp`, speak and caption it, play the score, and encode.

    /opt/moody-tools/bin/python moody/sprint/work/05-film-maker/v161/make.py --factory <dir> --reader <read_aloud.py>

30 s at 30 fps, 1080x1920: one process of `snow.cpp` per frame, the invitation spoken by the sprint's
`read_aloud.py`, recorded instruments from the factory's `band.py`, and V25's `pill` for the captions. The story has no
words until the invitation, so the score tells it: the four march lower and prouder as the prints shrink, a harp opens
the door, a horn carries the giant down the mountain, and a music box sings the last winter to sleep.
"""
import argparse
import importlib.util
import subprocess
import sys
import tempfile
from collections import deque
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "media" / "V161.mp4"
W, H, FPS, SECONDS, RATE = 1080, 1920, 30, 30.0, 48000
TOP = 258

SPOKEN_AT = 24.2
WORDS = "Ever found odd tracks? Describe the tracks in a chat. A cartoon finds the maker."
CARDS = [
    (SPOKEN_AT, 25.65, ["Ever found", "odd tracks?"]),
    (25.65, 27.2, ["Describe the tracks", "in a chat."]),
    (27.2, SECONDS, ["A cartoon finds", "the maker."]),
]
ADDRESS = 28.0
"""When moody.tools comes on, under the last words of the invitation."""

_spec = importlib.util.spec_from_file_location("v25", HERE.parent / "v25" / "make.py")
v25 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(v25)


def caption(t: float) -> Image.Image:
    """The words over the frame at `t`."""
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer)
    for start, end, rows in CARDS:
        if start <= t < end:
            for row, text in enumerate(rows):
                pop = int(20 * max(0.0, 1 - (t - start) / 0.2))
                v25.pill(draw, text, TOP + 100 * row - pop, 54, "#fffaf0", (22, 24, 44, 228))
    if t >= ADDRESS:
        pop = int(20 * max(0.0, 1 - (t - ADDRESS) / 0.2))
        v25.pill(draw, "Open moody.tools", TOP + 212 - pop, 62, "#12101a", (255, 209, 102, 255))
    return layer


def score(path: Path, work: Path, factory: Path, reader: Path) -> None:
    """Write the sound: an instrument for each turn of the trail, the small sounds, and the spoken line."""
    sys.path.insert(0, str(factory))
    import band

    b = band.Band(bpm=60, seed=161)  # a beat is a second
    parts: dict[str, list] = {}

    def cut(at: float) -> float:
        """A cue of the painter's own clock as film time: the middle of the film plays half a second early."""
        return at - 0.5 if 3.1 <= at < 24.0 else at

    def note(instrument: str, at: float, seconds: float, what, strength: float) -> None:
        at = at if at >= 24.0 else cut(at)
        parts.setdefault(instrument, []).append((at, seconds, what, strength))

    def run(instrument: str, at: float, step: float, notes: str, strength: float, long: float = 0.0) -> None:
        for i, what in enumerate(notes.split()):
            note(instrument, at + i * step, long or step * 0.9, what, strength)

    note("slow strings", 0.0, 3.0, ["D2", "A2", "F3"], 0.45)  # the print
    note("timpani", 0.0, 0.8, "D2", 0.7)
    run("bassoon", 0.5, 0.4, "D3 F3 A3 G#3 A3", 0.42)
    note("slow strings", 3.1, 3.0, ["D3", "A3"], 0.35)
    run("pizzicato", 3.1, 0.375, "D2 A2 D2 A2 D2 A2 F2 A2", 0.55)  # they set off
    run("clarinet", 4.0, 0.25, "D4 E4 F4 E4 D4", 0.35)
    for step, at in enumerate([6.1, 8.0, 9.7, 11.1]):  # each print smaller: each answer higher and lighter
        note("timpani", at, 0.6, ["D2", "F2", "A2", "D3"][step], 0.7 - 0.12 * step)
        run(["bassoon", "clarinet", "flute", "music box"][step], at + 0.3, 0.2,
            ["D3 F3 A3", "F4 A4 C5", "A5 C6 E6", "D5 F#5 A5 D6"][step], 0.4)
        run("pizzicato", at, 0.3, "D2 A2 F2 A2 D2"[: 14 if step < 3 else 8], 0.45)
    run("trumpet", 11.6, 0.18, "D4 F#4 A4 D5", 0.28)  # four chests out
    note("slow strings", 12.6, 1.4, ["C#3", "G3", "E4"], 0.35)  # the thumb
    run("pizzicato", 12.7, 0.34, "A4 A4 A4 A4", 0.3)
    run("harp", 14.05, 0.09, "D4 F#4 A4 D5 F#5", 0.5, 1.2)  # the door
    run("music box", 14.9, 0.34, "F#5 E5 D5 A4", 0.45, 0.7)
    note("slow strings", 16.3, 2.2, ["G2", "D3", "B3"], 0.4)
    run("flute", 16.95, 0.45, "D5 E5 A5", 0.33, 0.8)  # she looks up
    note("french horn", 18.5, 1.6, ["D3", "A3"], 0.45)
    run("french horn", 20.1, 0.4, "D3 F#3 A3 D4 E4", 0.42)  # down the mountain
    note("strings", 20.1, 2.0, ["D2", "A2", "F#3"], 0.35)
    for i in range(5):
        note("timpani", 20.1 + 0.4 * i, 0.4, "D2", 0.55 - 0.09 * i)
    run("clarinet", 22.3, 0.11, "D4 F#4 A4 D5", 0.4)  # fork to needle
    note("slow strings", 23.8, 6.7, ["G2", "D3", "B3", "F#4"], 0.36)
    run("harp", 25.2, 0.1, "G3 B3 D4 G4 B4 D5", 0.45, 1.4)  # the mittens
    run("music box", 25.5, 0.45, "D5 G5 B5 A5 F#5 A5 G5 E5 D5 G5", 0.34, 0.8)
    for instrument, notes in parts.items():
        b.play(instrument, notes)
    length = int(SECONDS * RATE)
    music = b.render(SECONDS)
    music = np.pad(music, ((0, max(0, length - len(music))), (0, 0)))[:length]
    clock = np.arange(len(music)) / RATE

    hits = [("perc_swoosh", 0.45, 2.0, 0.0, -18), ("perc_snap", 0.4, 0.2, 6.65, -10), ("perc_swoosh", 0.7, 0.7, 6.25, -18),
            ("perc_snap", 0.7, 0.15, 10.4, -14), ("perc_swoosh", 0.6, 1.0, 14.0, -18), ("perc_swoosh", 0.5, 1.5, 18.4, -18),
            ("perc_swoosh", 0.9, 0.6, 22.3, -18)] + \
           [("perc_snap", 1.6 + 0.2 * (i % 2), 0.06, 23.0 + i * 0.13, -17) for i in range(7)] + \
           [("perc_swoosh", 0.55, 1.8, 23.7, -18)]
    for name, pitch, long, at, gain in hits:
        band.place(music, band.hit(name, pitch, long), cut(at), gain)

    (work / "script.txt").write_text(WORDS + "\n", encoding="utf-8")
    subprocess.run([sys.executable, str(reader), "script.txt", "--out", "voice", "--speed", "1.05"], cwd=work, check=True,
                   stdout=subprocess.DEVNULL)
    spoken = band.read(work / "voice.wav")
    spoken *= 0.75 / np.abs(spoken).max()
    stop = SPOKEN_AT + len(spoken) / RATE
    under = music[int(SPOKEN_AT * RATE): int(stop * RATE)] * 0.22  # what the duck below leaves of it
    over = 10 * np.log10(np.mean(spoken**2) / np.mean(under**2))
    print(f"{SPOKEN_AT:5.2f} to {stop:5.2f}  voice {over:4.1f} dB over the rest")
    music *= (1 - 0.78 * np.clip(np.minimum((clock - SPOKEN_AT + 0.2) / 0.2, (stop + 0.3 - clock) / 0.3), 0, 1))[:, None]
    band.place(music, spoken, SPOKEN_AT)
    band.mix(path, music)


def main() -> None:
    """Build the painter, then either a contact sheet of the captioned stills or the film."""
    args = argparse.ArgumentParser(description=main.__doc__)
    args.add_argument("--factory", type=Path, help="the factory's tools folder, for `band.py`")
    args.add_argument("--reader", type=Path, help="`read_aloud.py` of the Scout")
    args.add_argument("--stills", help="film seconds, comma separated, for a captioned sheet instead of the film")
    args.add_argument("--sheet", type=Path, help="where the sheet goes")
    args = args.parse_args()
    with tempfile.TemporaryDirectory() as folder:
        work = Path(folder)
        painter, track = work / "snow", work / "sound.wav"
        subprocess.run(["g++", "-O3", "-std=c++17", "-o", str(painter), str(HERE / "snow.cpp")], check=True)

        def frame(number: int) -> Image.Image:
            raw = subprocess.run([str(painter), str(number)], check=True, capture_output=True).stdout
            image = Image.frombytes("RGB", (W, H), raw).convert("RGBA")
            image.alpha_composite(caption(number / FPS))
            return image.convert("RGB")

        with ThreadPoolExecutor(4) as pool:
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
                 "-i", str(track), "-vf", "scale=out_color_matrix=bt709:out_range=tv", "-af", "loudnorm=I=-13.4:TP=-3.0:LRA=11,alimiter=limit=0.66:level=false",
                 "-ar", str(RATE), "-c:v", "libx264", "-preset", "slow", "-crf", "20", "-maxrate", "2600k", "-bufsize", "5200k",
                 "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
                 "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", str(OUT)],
                stdin=subprocess.PIPE)
            pending: deque = deque()
            for number in range(round(SECONDS * FPS)):
                pending.append(pool.submit(frame, number))
                if len(pending) > 8:
                    encoder.stdin.write(pending.popleft().result().tobytes())
            while pending:
                encoder.stdin.write(pending.popleft().result().tobytes())
            encoder.stdin.close()
            if encoder.wait():
                raise SystemExit("the encode failed")
    print(f"{OUT} {OUT.stat().st_size / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
