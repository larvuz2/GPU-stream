# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V168, "The quietest man in town": build `baby.cpp`, speak and caption it, play the score, and encode.

    /opt/moody-tools/bin/python moody/sprint/work/05-film-maker/v168/make.py --factory <dir> --reader <read_aloud.py>

30 s at 30 fps, 1080x1920: one process of `baby.cpp` per frame, the invitation spoken by the sprint's
`read_aloud.py`, recorded instruments from the factory's `band.py`, and V25's `pill` for the captions. The story has no
words until the invitation and lives by its sound: noise upon noise, then three soft taps at a time.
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
OUT = HERE.parent / "media" / "V168.mp4"
W, H, FPS, SECONDS, RATE = 1080, 1920, 30, 30.0, 48000
TOP = 258

TIPS = [7.55, 8.25, 8.95, 14.2, 14.9, 15.6, 18.35, 18.85]
"""When a lettered "tip" comes up, in film seconds, as `baby.cpp` draws them."""
SPOKEN_AT = 24.9
WORDS = "Who keeps your house awake? Describe the noise they make; a chat can animate it."
CARDS = [
    (SPOKEN_AT, 26.6, ["Who keeps your house awake?"]),
    (26.6, SECONDS, ["Describe the noise they make;", "a chat can animate it."]),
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
    """Write the sound: the din that grows, the soft taps, the clink, and the spoken line."""
    sys.path.insert(0, str(factory))
    import band

    b = band.Band(bpm=60, seed=168)  # a beat is a second
    parts: dict[str, list] = {}

    def note(instrument: str, at: float, seconds: float, what, strength: float) -> None:
        parts.setdefault(instrument, []).append((at, seconds, what, strength))

    def run(instrument: str, at: float, step: float, notes: str, strength: float, long: float = 0.0) -> None:
        for i, what in enumerate(notes.split()):
            note(instrument, at + i * step, long or step * 0.9, what, strength)

    note("strings", 0.0, 3.2, ["A4", "A#4", "E5"], 0.6)  # the wail
    run("clarinet", 0.02, 0.4, "E5 F5 E5 F#5 G5 F#5 G#5 A5", 0.6, 0.45)
    run("flute", 3.2, 0.35, "D5 F#5 A5 F#5", 0.55)  # they sing
    for i in range(8):
        note("timpani", 4.6 + 0.175 * i, 0.17, "D2" if i % 2 else "A2", 0.75)  # the drum
    run("clarinet", 4.7, 0.35, "A5 A#5 A5 A#5", 0.55)
    run("flute", 6.0, 0.23, "D6 D6 A5 D6 E6 D#6", 0.7)  # the trumpet, on the highest wind there is
    note("strings", 6.0, 1.4, ["D3", "D#4", "A4"], 0.65)
    run("pizzicato", 7.55, 0.7, "D3 F3 A3", 0.55)  # tip, tip, tip
    run("bassoon", 9.6, 0.2, "D3 A3", 0.4)
    note("slow strings", 10.4, 3.5, ["D2", "A2"], 0.25)
    run("clarinet", 10.8, 0.3, "D4 E4 F4", 0.38)  # it draws breath
    run("harp", 12.0, 0.35, "A4 F4 D4", 0.3, 0.8)  # the candlestick goes back
    run("pizzicato", 14.2, 0.7, "D3 F3 A3", 0.45)
    run("music box", 16.6, 0.8, "A5 D5", 0.45, 1.2)  # one eye, then the other
    note("slow strings", 16.3, 2.0, ["G2", "D3", "B3"], 0.28)
    run("pizzicato", 18.35, 0.5, "D3 F3", 0.45)
    note("clarinet", 19.8, 0.6, "B4", 0.35)  # an eye opens
    run("bassoon", 20.6, 0.45, "D3 A2 D3 A2", 0.32)
    note("slow strings", 20.8, 1.8, ["D3", "A3", "F#4"], 0.33)  # it gets light
    note("slow strings", 22.4, 2.3, ["D3", "A3", "D4"], 0.3)  # morning
    run("flute", 22.5, 0.22, "A5 B5 D6", 0.3, 0.3)
    run("pizzicato", 23.5, 0.35, "A3 F#3 D3", 0.3)  # shh
    note("slow strings", 24.6, 5.4, ["G2", "D3", "B3", "F#4"], 0.32)
    run("music box", 24.7, 0.3, "D5 F#5 A5 F#5", 0.35, 0.7)
    run("pizzicato", 25.6, 0.45, "D3 E3 F#3 A3 D2", 0.45)
    run("music box", 28.2, 0.28, "D5 A5 F#5 D5 A4 D4", 0.34, 0.8)
    for instrument, notes in parts.items():
        b.play(instrument, notes)
    length = int(SECONDS * RATE)
    music = b.render(SECONDS)
    music = np.pad(music, ((0, max(0, length - len(music))), (0, 0)))[:length]
    clock = np.arange(len(music)) / RATE

    hits = [("perc_snap", 0.45, 0.1, at, -17) for at in TIPS]
    hits += [("perc_snap", 1.6, 0.2, 23.05, -10), ("perc_snap", 1.75, 0.2, 23.18, -11), ("perc_snap", 0.7, 0.3, 2.15, -8), ("perc_swoosh", 1.2, 0.4, 1.15, -18),
             ("perc_swoosh", 0.6, 0.8, 9.6, -20), ("perc_swoosh", 0.5, 0.9, 23.45, -19)]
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
        painter, track = work / "baby", work / "sound.wav"
        subprocess.run(["g++", "-O3", "-std=c++17", "-o", str(painter), str(HERE / "baby.cpp")], check=True)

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
                 "-i", str(track), "-vf", "scale=out_color_matrix=bt709:out_range=tv", "-af", "loudnorm=I=-12.0:TP=-2.5:LRA=8,alimiter=limit=0.7:level=false",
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
