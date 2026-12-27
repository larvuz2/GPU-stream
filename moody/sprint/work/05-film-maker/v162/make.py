# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V162, "The steps behind him": build `steps.cpp`, speak and caption it, play the score, and encode.

    /opt/moody-tools/bin/python moody/sprint/work/05-film-maker/v162/make.py --factory <dir> --reader <read_aloud.py>

30 s at 30 fps, 1080x1920: one process of `steps.cpp` per frame, the invitation spoken by the sprint's
`read_aloud.py`, recorded instruments from the factory's `band.py`, and V25's `pill` for the captions. The story has no
words until the invitation and lives by its taps: `TAPS` is read from `steps.cpp`, so the stick is heard exactly when
its knocks are seen.
"""
import argparse
import importlib.util
import re
import subprocess
import sys
import tempfile
from collections import deque
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "media" / "V162.mp4"
W, H, FPS, SECONDS, RATE = 1080, 1920, 30, 30.0, 48000
TOP = 258

_taps = re.search(r"TAPS\[\] = \{(.*?)\};", (HERE / "steps.cpp").read_text(), re.S)
TAPS = [float(x.strip().rstrip("f")) for x in _taps.group(1).split(",")]
"""When her stick strikes, in film seconds."""
SPOKEN_AT = 24.6
WORDS = "Describe your night walk in a chat. Whose cartoon feet tap behind you?"
CARDS = [
    (SPOKEN_AT, 26.7, ["Describe your night walk", "in a chat."]),
    (26.7, SECONDS, ["Whose cartoon feet", "tap behind you?"]),
]
ADDRESS = 27.9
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
    """Write the sound: her stick on every tap, his steps and nerves in the strings, and the spoken line."""
    sys.path.insert(0, str(factory))
    import band

    b = band.Band(bpm=60, seed=162)  # a beat is a second
    parts: dict[str, list] = {}

    def note(instrument: str, at: float, seconds: float, what, strength: float) -> None:
        parts.setdefault(instrument, []).append((at, seconds, what, strength))

    def run(instrument: str, at: float, step: float, notes: str, strength: float, long: float = 0.0) -> None:
        for i, what in enumerate(notes.split()):
            note(instrument, at + i * step, long or step * 0.9, what, strength)

    note("slow strings", 0.0, 3.0, ["D2", "A2"], 0.35)
    run("pizzicato", 0.02, 0.27, "D3 A3", 0.5)  # he strolls
    run("bassoon", 0.75, 0.45, "D3 F3 G#3 A3", 0.38)
    run("pizzicato", 3.0, 0.14, "D3 A3 D4", 0.5)  # the shoe goes up
    note("slow strings", 3.4, 1.5, ["C#3", "G3"], 0.3)
    run("bassoon", 5.2, 0.16, "A3 D3", 0.45)
    run("pizzicato", 6.1, 0.5, "D4 F4 D4 F4", 0.42)  # on tiptoe
    run("pizzicato", 8.1, 0.25, "D3 E3 F3 G3 A3 A#3 C4 C#4 D4 E4", 0.55)  # running
    note("strings", 8.1, 2.6, ["D2", "A2", "F3"], 0.4)
    note("timpani", 10.7, 0.8, "D2", 0.7)  # his back hits the door
    note("slow strings", 10.9, 3.6, ["C#2", "G2", "E3"], 0.4)
    run("harp", 14.7, 0.09, "D4 F#4 A4 D5", 0.45, 1.2)  # it is only her
    run("music box", 15.2, 0.36, "A5 F#5 D5 E5 F#5 A5", 0.42, 0.7)
    run("clarinet", 16.6, 0.35, "B4 C5 B4", 0.3)  # she looks behind her
    note("slow strings", 18.1, 1.2, ["G2", "D3", "B3"], 0.36)
    note("slow strings", 19.3, 2.9, ["B2", "F#3", "D4"], 0.3)  # her lantern
    run("clarinet", 20.1, 0.45, "F#4 E4 D4", 0.34)  # his eyes go down
    run("harp", 21.2, 0.11, "D4 A4 D5 F#5 A5", 0.45, 1.0)  # and up to his own lamp
    run("flute", 22.25, 0.16, "D5 F#5 A5 D6 B5 A5 F#5 D5", 0.3, 0.3)  # a day goes by
    run("flute", 23.85, 0.3, "A5 D6 C#6", 0.32)  # he whistles
    note("slow strings", 23.8, 6.2, ["G2", "D3", "B3", "F#4"], 0.34)
    for i, what in enumerate(["D3", "E3", "F#3", "A3", "D2"]):  # one more, and one more
        note("bassoon" if i == 4 else "pizzicato", 24.9 + 0.5 * i, 0.45, what, 0.5)
    run("music box", 27.6, 0.3, "D5 F#5 A5 B5 A5 F#5 D5 A4", 0.34, 0.7)
    for instrument, notes in parts.items():
        b.play(instrument, notes)
    length = int(SECONDS * RATE)
    music = b.render(SECONDS)
    music = np.pad(music, ((0, max(0, length - len(music))), (0, 0)))[:length]
    clock = np.arange(len(music)) / RATE

    hits = [("perc_snap", 0.55, 0.12, at, -12 if at < 14.7 else -15) for at in TAPS]  # her stick
    hits += [("perc_swoosh", 1.2, 0.4, 1.0, -20), ("perc_swoosh", 0.55, 2.4, 8.1, -17), ("perc_swoosh", 0.7, 1.4, 22.2, -18)]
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
        painter, track = work / "steps", work / "sound.wav"
        subprocess.run(["g++", "-O3", "-std=c++17", "-o", str(painter), str(HERE / "steps.cpp")], check=True)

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
