# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V144, "The sculptor who wanted a giant": build `sculptor.cpp`, speak and caption it, play the score, and encode.

    /opt/moody-tools/bin/python moody/sprint/work/05-film-maker/v144/make.py --factory <dir> --reader <read_aloud.py>

29 s at 30 fps, 1080x1920: one process of `sculptor.cpp` per frame, the invitation spoken by the sprint's
`read_aloud.py`, recorded instruments from the factory's `band.py`, and V25's `pill` for the captions. The story has no
words until the invitation, so the score tells it: every statue gets a smaller instrument, each blind blow is a gust, a
held breath, and a crack, and the low brass of the first picture comes back for the last.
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
OUT = HERE.parent / "media" / "V144.mp4"
W, H, FPS, SECONDS, RATE = 1080, 1920, 30, 29.0, 48000
TOP = 258

SPOKEN_AT = 23.4
WORDS = "Tiny snag, ruined day? In a chat, describe that mess. Your mishap becomes a cartoon."
CARDS = [
    (SPOKEN_AT, 25.0, ["Tiny snag,", "ruined day?"]),
    (25.0, 26.8, ["In a chat,", "describe that mess."]),
    (26.8, SECONDS, ["Your mishap", "becomes a cartoon."]),
]
ADDRESS = 27.0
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
    """Write the sound: the wind, the chisel, a smaller instrument for each smaller statue, and the line."""
    sys.path.insert(0, str(factory))
    import band

    b = band.Band(bpm=60, seed=144)  # a beat is a second
    parts: dict[str, list] = {}

    def note(instrument: str, at: float, seconds: float, what, strength: float) -> None:
        parts.setdefault(instrument, []).append((at, seconds, what, strength))

    def run(instrument: str, at: float, step: float, notes: str, strength: float, long: float = 0.0) -> None:
        for i, what in enumerate(notes.split()):
            note(instrument, at + i * step, long or step * 0.9, what, strength)

    def thud(at: float, strength: float) -> None:
        note("timpani", at, 0.6, "D2", strength)
        note("upright bass", at, 0.5, "D2", strength * 0.8)

    note("french horn", 0.0, 0.7, ["D3", "A3"], 0.5)  # a grand work, cut short
    thud(0.7, 0.9)
    run("bassoon", 1.4, 0.35, "A2 G#2", 0.4)  # the look at what is left
    run("clarinet", 2.65, 0.14, "D4 F#4 B4", 0.35)  # an idea
    run("pizzicato", 3.7, 0.2, "D3 F#3 A3 D4 F#4", 0.5)
    run("trumpet", 4.8, 0.22, "A4 D5 F#5", 0.34, 0.3)  # the horse
    run("pizzicato", 6.0, 0.24, "D4 D4 E4", 0.3)  # aim
    run("flute", 6.8, 0.07, "A4 B4 C#5 D5 E5 F#5 G5", 0.25)  # the gust takes the coat
    thud(7.5, 0.7)
    run("bassoon", 8.2, 0.4, "F3 E3 D#3", 0.45)
    run("pizzicato", 10.0, 0.14, "D4 F#4 A4 D5", 0.45)
    run("clarinet", 10.6, 0.18, "F#5 A5 G5 F#5", 0.32)  # the dog
    run("pizzicato", 11.65, 0.24, "E4 E4 F#4", 0.3)
    run("flute", 12.35, 0.07, "B4 C#5 D5 E5 F#5 G5 A5", 0.25)
    thud(13.05, 0.55)
    run("bassoon", 13.45, 0.25, "A3 G#3", 0.45)
    run("celesta", 14.15, 0.16, "A5 F#5 D6", 0.35)  # the mouse
    run("flute", 15.05, 0.05, "D5 E5 F#5 G5 A5", 0.22)
    run("xylophone", 15.72, 0.07, "D6 A5", 0.45)
    run("music box", 16.4, 0.45, "D5 F#5", 0.45, 0.6)  # the button
    run("music box", 17.0, 0.36, "A5 G5 F#5 E5 F#5 A5 D6", 0.45, 0.6)  # and the gap it fits
    note("slow strings", 17.4, 1.9, ["D3", "A3", "F#4"], 0.3)
    run("harp", 18.6, 0.07, "D4 F#4 A4 D5", 0.45, 0.8)
    run("flute", 19.5, 0.07, "A4 B4 C#5 D5 E5 F#5 G5", 0.25)  # the same wind
    note("tubular bells", 20.1, 1.0, "D5", 0.3)  # and nothing moves
    for i, pitch in enumerate("D3 E3 F#3 G3 A3 B3 C#4 D4".split()):
        note("strings", 21.0 + i * 0.15, 0.16, pitch, 0.3 + 0.04 * i)
    thud(22.2, 0.95)
    note("french horn", 22.2, 1.2, ["D3", "A3", "F#4"], 0.65)
    run("trumpet", 22.2, 0.18, "A4 D5 F#5", 0.4, 0.5)
    for i in range(10):
        note("upright bass", 23.4 + i * 0.56, 0.35, ["D2", "A2", "G2", "A2"][i % 4], 0.4)
        run("pizzicato", 23.68 + i * 0.56, 0.01, "F#3 A3", 0.28, 0.2)
    run("xylophone", 26.55, 0.01, "A3", 0.35, 0.2)  # he sits
    run("music box", 27.1, 0.16, "A5 D6", 0.35, 0.5)  # the pigeon
    note("strings", 28.2, 0.8, ["D3", "A3", "F#4", "D5"], 0.45)
    for instrument, notes in parts.items():
        b.play(instrument, notes)
    length = int(SECONDS * RATE)
    music = b.render(SECONDS)
    music = np.pad(music, ((0, max(0, length - len(music))), (0, 0)))[:length]
    clock = np.arange(len(music)) / RATE

    hits = [("perc_swoosh", 0.55, 1.0, 0.0, -14), ("perc_swoosh", 0.7, 1.2, 2.35, -19), ("perc_snap", 0.5, 0.2, 0.7, -10), ("perc_swoosh", 0.55, 1.6, 6.6, -15),
            ("perc_snap", 0.7, 0.15, 7.5, -10), ("perc_snap", 0.5, 0.2, 7.9, -16), ("perc_swoosh", 0.6, 1.6, 12.1, -15),
            ("perc_snap", 0.8, 0.15, 13.05, -11), ("perc_snap", 0.6, 0.2, 13.55, -16), ("perc_swoosh", 0.7, 0.9, 15.0, -17),
            ("perc_snap", 1.3, 0.1, 15.7, -12), ("perc_swoosh", 0.55, 1.4, 19.4, -15), ("perc_snap", 0.5, 0.2, 22.2, -12),
            ("perc_swoosh", 0.65, 1.8, 24.6, -22)]
    for name, pitch, long, at, gain in hits:
        band.place(music, band.hit(name, pitch, long), at, gain)
    for start, stop in [(3.65, 4.6), (10.0, 10.5), (21.05, 22.1)]:  # chisel on stone
        for k in range(int((stop - start) / 0.11)):
            band.place(music, band.hit("perc_snap", 1.5 + 0.5 * ((k * 7) % 5) / 5, 0.05), start + 0.11 * k, -20)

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
        painter, track = work / "sculptor", work / "sound.wav"
        subprocess.run(["g++", "-O3", "-std=c++17", "-o", str(painter), str(HERE / "sculptor.cpp")], check=True)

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
                 "-i", str(track), "-vf", "scale=out_color_matrix=bt709:out_range=tv", "-af", "loudnorm=I=-11.6:TP=-3.0:LRA=11,alimiter=limit=0.66:level=false",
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
