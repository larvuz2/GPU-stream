# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V157, "The balloon man who could not land": build `balloon.cpp`, speak and caption it, play the score, and encode.

    /opt/moody-tools/bin/python moody/sprint/work/05-film-maker/v157/make.py --factory <dir> --reader <read_aloud.py>

29 s at 30 fps, 1080x1920: one process of `balloon.cpp` per frame, the invitation spoken by the sprint's
`read_aloud.py`, recorded instruments from the factory's `band.py`, and V25's `pill` for the captions. The story has no
words until the invitation, so the score tells it: each gift is a harp that lets go and a fall in the low strings, her
music box waits below, and the walk home is its waltz.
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
OUT = HERE.parent / "media" / "V157.mp4"
W, H, FPS, SECONDS, RATE = 1080, 1920, 30, 29.0, 48000
TOP = 258

SPOKEN_AT = 23.4
WORDS = "Ever got carried away? Type that tale in a chat. Your story lands as a cartoon."
CARDS = [
    (SPOKEN_AT, 24.95, ["Ever got", "carried away?"]),
    (24.95, 26.6, ["Type that tale", "in a chat."]),
    (26.6, SECONDS, ["Your story lands", "as a cartoon."]),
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

    b = band.Band(bpm=60, seed=157)  # a beat is a second
    parts: dict[str, list] = {}

    def note(instrument: str, at: float, seconds: float, what, strength: float) -> None:
        parts.setdefault(instrument, []).append((at, seconds, what, strength))

    def run(instrument: str, at: float, step: float, notes: str, strength: float, long: float = 0.0) -> None:
        for i, what in enumerate(notes.split()):
            note(instrument, at + i * step, long or step * 0.9, what, strength)

    note("slow strings", 0.0, 2.9, ["G3", "D4", "B4"], 0.3)
    run("pizzicato", 0.05, 0.3, "G3 B3 D4 G4 D4", 0.45)  # the dangling shoes
    run("clarinet", 0.9, 0.16, "D5 E5 F#5 G5 D5", 0.35)  # the stork looks
    run("flute", 3.05, 0.19, "B5 A5 G5 E5 D5 B4 A4 G4", 0.27)  # all the way down
    run("music box", 4.6, 0.32, "D5 G5 B5 A5", 0.45, 0.6)  # her
    run("pizzicato", 5.9, 0.5, "G3 D4 B3", 0.4)
    for gift, (give, land) in enumerate([(7.45, 8.45), (11.05, 12.15), (14.45, 15.55)]):
        run("harp", give, 0.07, ["G4 B4 D5 G5", "A4 C5 E5 A5", "B4 D5 F#5 B5"][gift], 0.45, 0.9)
        run("bassoon", give + 0.55, 0.1, ["D4 B3 A3 G3", "C4 A3 G3 E3", "B3 G3 E3 D3"][gift], 0.45)
        note("timpani", land, 0.5, ["D3", "C3", "G2"][gift], 0.55)
        note("upright bass", land, 0.5, ["G2", "C2", "D2"][gift], 0.6)
        run("pizzicato", land + 0.35, 0.22, "B4 D5 G5", 0.35)  # still again
    run("clarinet", 9.3, 0.3, "G4 B4 D5", 0.3)
    run("clarinet", 13.0, 0.3, "A4 C5 E5", 0.3)
    note("slow strings", 16.5, 2.5, ["C3", "G3", "E4"], 0.32)  # a hand's width to go
    run("music box", 17.5, 0.35, "D5 G5 B5", 0.45, 0.6)
    note("strings", 19.0, 0.9, ["G2", "D3", "B3", "G4"], 0.55)  # down
    run("trumpet", 19.05, 0.16, "D5 G5 B5", 0.3, 0.4)
    run("flute", 20.0, 0.11, "G4 A4 B4 C#5 D5 E5 F#5 A5", 0.3)  # and she goes up
    run("strings", 21.1, 0.17, "D4 E4 F#4 G4 A4", 0.42)
    note("timpani", 21.95, 0.7, "D3", 0.85)  # caught
    note("french horn", 21.95, 1.0, ["D3", "A3", "F#4"], 0.55)
    for bar in range(7):  # the waltz home
        at = 22.95 + bar * 0.9
        note("upright bass", at, 0.3, ["G2", "D2", "C2", "D2"][bar % 4], 0.45)
        for beat in (1, 2):
            run("pizzicato", at + beat * 0.3, 0.01, "B3 D4", 0.26, 0.2)
    run("music box", 23.0, 0.45, "D5 G5 B5 A5 F#5 A5 G5 E5 G5 F#5 A5 D6 G5", 0.36, 0.7)
    run("clarinet", 27.4, 0.14, "D5 E5 F#5 G5 D5", 0.4)  # the stork has the pretzel
    note("slow strings", 27.2, 1.8, ["G2", "D3", "B3", "G4"], 0.4)
    for instrument, notes in parts.items():
        b.play(instrument, notes)
    length = int(SECONDS * RATE)
    music = b.render(SECONDS)
    music = np.pad(music, ((0, max(0, length - len(music))), (0, 0)))[:length]
    clock = np.arange(len(music)) / RATE

    hits = [("perc_swoosh", 0.55, 2.0, 0.0, -18), ("perc_swoosh", 0.8, 1.0, 1.0, -20), ("perc_swoosh", 0.6, 0.7, 8.0, -15),
            ("perc_swoosh", 0.55, 0.7, 11.7, -15), ("perc_swoosh", 0.5, 0.7, 15.1, -15), ("perc_snap", 0.5, 0.2, 19.05, -13),
            ("perc_swoosh", 0.75, 1.4, 20.0, -18), ("perc_snap", 0.9, 0.15, 21.95, -9),
            ("perc_swoosh", 0.8, 1.2, 26.3, -20), ("perc_snap", 1.1, 0.12, 27.35, -14)]
    for name, pitch, long, at, gain in hits:
        band.place(music, band.hit(name, pitch, long), at, gain)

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
        painter, track = work / "balloon", work / "sound.wav"
        subprocess.run(["g++", "-O3", "-std=c++17", "-o", str(painter), str(HERE / "balloon.cpp")], check=True)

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
