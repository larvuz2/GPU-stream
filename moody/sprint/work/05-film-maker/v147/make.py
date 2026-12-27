# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V147, "The man and the stone": build `stone.cpp`, speak and caption it, play the score, and encode.

    /opt/moody-tools/bin/python moody/sprint/work/05-film-maker/v147/make.py --factory <dir> --reader <read_aloud.py>

30 s at 30 fps, 1080x1920, on the plan of V149's script: one process of `stone.cpp` per frame (scene seconds mapped to film seconds by `CLOCK` there), the invitation spoken by
the sprint's `read_aloud.py`, recorded instruments from the factory's `band.py`, and V25's `pill` for the captions. The
story has no words until the invitation, so the score tells it: each push climbs a step higher, each fall runs down the
harp, the music stops when the stone stays, and it comes back when the stone reaches the grain.
"""
import argparse
import importlib.util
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
OUT = HERE.parent / "media" / "V147.mp4"
W, H, FPS, SECONDS, RATE = 1080, 1920, 30, 30.0, 48000
TOP = 258

# (spoken from, the words)
LINES = [(25.2, "Dishes back again? In a chat, describe a cartoon where dirty plates feed a village.")]

# (shown from, shown until, rows)
CARDS = [
    (25.2, 26.4, ["Dishes back again?"]),
    (26.4, 28.1, ["In a chat,", "describe a cartoon"]),
    (28.1, SECONDS, ["where dirty plates", "feed a village."]),
]
ADDRESS = 28.5
"""When moody.tools comes on, under the end of the invitation, while he chews."""

FILM = [0, 2.6, 3.8, 7.0, 7.9, 10.9, 11.7, 14.1, 16.5, 17.4, 18.8, 20.3, 21.4, 23.3, 24.9, 30.0]
SCENE = [0, 2.8, 4.4, 8.0, 9.2, 12.6, 13.6, 16.4, 18.8, 19.8, 21.4, 21.4, 22.7, 24.7, 26.2, 31.3]
"""`CLOCK` of `stone.cpp`: the two knots at scene second 21.4 are the choice, which the score plays in film seconds."""

_spec = importlib.util.spec_from_file_location("v25", HERE.parent / "v25" / "make.py")
v25 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(v25)


def caption(t: float) -> Image.Image:
    """The words over the frame at `t`."""
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer)
    up: list[str] = []  # the rows of the card before, which stay where they are when a row is added under them
    for start, end, rows in CARDS:
        if start <= t < end:
            for row, text in enumerate(rows):
                pop = 0 if text in up else int(20 * max(0.0, 1 - (t - start) / 0.2))
                v25.pill(draw, text, TOP + 100 * row - pop, 54, "#fffaf0", (22, 24, 44, 228))
        up = rows
    if t >= ADDRESS:
        pop = int(20 * max(0.0, 1 - (t - ADDRESS) / 0.2))
        v25.pill(draw, "Open moody.tools", TOP + 212 - pop, 62, "#12101a", (255, 209, 102, 255))
    return layer


def score(path: Path, work: Path, factory: Path, reader: Path) -> None:
    """Write the sound: a tune for the polishing, a climb under each push, a fall after it, the mill, and the line."""
    sys.path.insert(0, str(factory))
    import band

    b = band.Band(bpm=60, seed=147)  # a beat is a second
    parts: dict[str, list] = {}

    def on_film(at: float) -> float:
        """The film second of a scene second, by the `CLOCK` of `stone.cpp`: the score is written beside the scenes."""
        return float(np.interp(at, SCENE, FILM))

    def note(instrument: str, at: float, seconds: float, what, strength: float) -> None:
        at = on_film(at)
        parts.setdefault(instrument, []).append((at, seconds, what, strength))

    def run(instrument: str, at: float, step: float, notes: str, strength: float, long: float = 0.0) -> None:
        for i, what in enumerate(notes.split()):
            note(instrument, at + i * step, long or step * 0.9, what, strength)

    def thud(at: float, strength: float) -> None:
        note("timpani", at, 0.6, "D2", strength)
        note("upright bass", at, 0.5, "D2", strength * 0.8)

    run("flute", 0.1, 0.28, "D5 F#5 A5 F#5 G5 E5 F#5 D5", 0.35)  # he is content
    run("pizzicato", 0.1, 0.56, "D3 A3 G3 A3", 0.35, 0.3)
    for k in range(1, 5):  # the stone hops away behind him, when `film` puts it on the ground
        thud(k * 0.604, 0.55 - 0.08 * k)
    thud(3.1, 0.65)  # the sack
    run("xylophone", 3.45, 0.09, "A5 F#5 D5", 0.3)
    run("pizzicato", 4.4, 0.36, "D3 E3 F#3 G3 A3 B3 A3 C#4", 0.5)  # round one climbs
    run("bassoon", 4.4, 0.72, "D2 F#2 A2 B2", 0.45)
    run("harp", 7.3, 0.06, "D6 B5 A5 F#5 D5 B4 A4 F#4 D4 A3", 0.45, 0.5)  # and falls
    thud(8.66, 0.45)
    run("pizzicato", 9.2, 0.33, "E3 F#3 G3 A3 B3 C#4 B3 D4", 0.52)  # round two, a step higher
    run("cello", 9.2, 0.7, "E2 G2 B2 D3", 0.45)
    note("flute", 11.35, 0.6, "A5", 0.4)  # the hand that reaches
    run("harp", 12.05, 0.06, "E6 C#6 B5 G5 E5 C#5 B4 G4 E4 B3", 0.45, 0.5)
    thud(13.15, 0.45)
    run("pizzicato", 13.2, 0.09, "A4 B4 C#5 D5", 0.25)  # somebody runs
    run("pizzicato", 13.6, 0.31, "F#3 G3 A3 B3 C#4 D4 C#4 E4 F#4", 0.55)  # round three
    run("cello", 13.6, 0.7, "F#2 A2 C#3 E3", 0.5)
    note("slow strings", 14.6, 1.8, ["A3", "C#4", "E4"], 0.3)
    run("flute", 16.4, 0.1, "D5 E5 F#5 G5 A5 B5 C#6", 0.35)  # up, and over
    thud(17.1, 0.8)
    note("strings", 17.1, 1.0, ["D3", "A3", "D4", "F#4"], 0.35)
    run("harp", 17.65, 0.12, "F#4 A4 D5", 0.4, 0.7)  # the bow is tied
    note("clarinet", 18.2, 0.6, "A4", 0.22)  # a sigh, then nothing
    note("tubular bells", 19.2, 1.2, "A5", 0.4)
    note("cello", 19.7, 1.7, "B2", 0.45)
    run("bassoon", 19.9, 0.45, "F#2 F2 E2", 0.45)
    run("pizzicato", 21.5, 0.22, "A3 C#4 E4 G4", 0.35)
    for i in range(10):  # the roll into the fall
        note("timpani", 22.4 + i * 0.06, 0.1, "A2", 0.2 + 0.05 * i)
    thud(23.0, 0.95)
    note("strings", 23.0, 1.5, ["D3", "A3", "F#4", "A4", "D5"], 0.6)
    run("clarinet", 23.2, 0.25, "D5 E5 F#5 A5 F#5 E5 D5 A4 B4 D5 E5 F#5 E5 D5 B4 A4 D5 F#5 A5 F#5 G5 E5 F#5 D5 E5 C#5", 0.34)
    for i in range(12):
        note("upright bass", 23.0 + i * 0.56, 0.35, ["D2", "A2", "G2", "A2"][i % 4], 0.45)
        run("pizzicato", 23.28 + i * 0.56, 0.01, "F#3 A3", 0.3, 0.2)
    run("harp", 25.75, 0.1, "F#4 A4 D5", 0.4, 0.7)
    note("strings", 29.2, 0.8, ["D3", "A3", "F#4", "D5"], 0.5)
    for at, what, strength in [(19.0, ["D3", "A3"], 0.25), (19.45, ["E3", "B3"], 0.28), (19.85, ["F#3", "C#4"], 0.3)]:
        parts.setdefault("slow strings", []).append((at, 0.5, what, strength))  # the choice, in film seconds
    parts.setdefault("harp", []).append((20.05, 0.6, "A4", 0.4))
    for instrument, notes in parts.items():
        b.play(instrument, notes)
    length = int(SECONDS * RATE)
    music = b.render(SECONDS)
    music = np.pad(music, ((0, max(0, length - len(music))), (0, 0)))[:length]
    clock = np.arange(len(music)) / RATE

    hits = [("perc_swoosh", 1.0, 0.3, 3.1, -17), ("perc_swoosh", 0.7, 0.4, 7.35, -17), ("perc_swoosh", 1.0, 0.3, 8.66, -23),
            ("perc_swoosh", 0.7, 0.4, 12.05, -17), ("perc_swoosh", 1.0, 0.3, 13.15, -23), ("perc_swoosh", 0.8, 0.4, 16.5, -18),
            ("perc_snap", 0.5, 0.15, 17.1, -14), ("perc_snap", 0.9, 0.1, 22.3, -16), ("perc_swoosh", 0.6, 0.8, 23.0, -12),
            ("perc_swoosh", 0.9, 0.4, 23.55, -18), ("perc_snap", 0.6, 0.12, 25.75, -18)]
    for name, pitch, long, at, gain in hits:
        band.place(music, band.hit(name, pitch, long), on_film(at), gain)
    band.place(music, band.hit("perc_swoosh", 1.2, 0.35), 19.92, -20)  # the bow comes undone
    for k in range(34):  # grain cracking under the stone
        band.place(music, band.hit("perc_snap", 1.6 + 0.7 * ((k * 7) % 5) / 5, 0.05), on_film(23.02 + 0.045 * k), -22 - k * 0.3)
    for k in range(5):  # teeth in a crust
        band.place(music, band.hit("perc_snap", 1.3, 0.06), on_film(26.8 + 0.62 * k), -30)

    (work / "script.txt").write_text("\n\n".join(words for _, words in LINES) + "\n", encoding="utf-8")
    subprocess.run([sys.executable, str(reader), "script.txt", "--out", "voice", "--speed", "1.12"], cwd=work, check=True,
                   stdout=subprocess.DEVNULL)
    spoken = band.read(work / "voice.wav")
    spoken *= 0.75 / np.abs(spoken).max()
    duck = np.ones(len(music))
    voices = []
    for start, words in LINES:
        stop = start + len(spoken) / RATE
        under = music[int(start * RATE): int(stop * RATE)] * 0.22  # what the duck below leaves of it
        over = 10 * np.log10(np.mean(spoken**2) / np.mean(under**2))
        print(f"{start:5.2f} to {stop:5.2f}  voice {over:4.1f} dB over the rest  {words}")
        duck = np.minimum(duck, 1 - 0.78 * np.clip(np.minimum((clock - start + 0.2) / 0.2, (stop + 0.3 - clock) / 0.3), 0, 1))
        voices.append((spoken, start))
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
    parser.add_argument("--sheet", type=Path, default=Path(tempfile.gettempdir()) / "v147-stills.jpg", help="where the stills go")
    args = parser.parse_args()
    cores = os.cpu_count() or 1
    with tempfile.TemporaryDirectory() as temporary:
        work = Path(temporary)
        binary, track = work / "stone", work / "track.wav"
        subprocess.run(["g++", "-O3", "-march=native", "-std=c++20", str(HERE / "stone.cpp"), "-o", str(binary)], check=True)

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
