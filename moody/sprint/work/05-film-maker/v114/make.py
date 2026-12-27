# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V114, "What the crows built": build `crows.cpp`, speak and caption it, play the score, and encode.

    /opt/moody-tools/bin/python moody/sprint/work/05-film-maker/v114/make.py --factory <dir> --reader <read_aloud.py>

29.6 s at 30 fps, 1080x1920. `crows.cpp` is our own cut-paper painter and takes a frame number; one process draws
each frame, as many at once as there are cores. The script is spoken once by the sprint's `read_aloud.py`
(`--reader`, on `claude/sprint-12-scout`), and each line is cut out by its word times and placed on the moment it
can be seen. The music (nylon guitar, cello, clarinet, pizzicato, celesta, piccolo for the young) and the wing
beats are recorded instruments and objects from the factory's `band.py` (`--factory` names
`moody/sprint/factory/tools` of the sprint's base branch). The captions are drawn with V25's `pill`.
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
OUT = HERE.parent / "media" / "V114.mp4"
W, H, FPS, SECONDS, RATE = 1080, 1920, 30, 29.6, 48000
TOP = 262

# (spoken from, the words)
LINES = [
    (0.3, "A scarecrow wanted company."),
    (2.9, "His arms had other ideas."),
    (5.7, "Then came the cold."),
    (9.5, "So he offered the other sleeve."),
    (12.8, "They came every day."),
    (16.6, "By spring, he was gone."),
    (23.1, "Well. Not gone."),
    (24.9, "Where's your old sweater now? Chat its next life into a cartoon."),
]
INVITE = ["Where's your old", "sweater now?", "Chat its next life", "into a cartoon."]

# (shown from, shown until, rows)
CARDS = [
    (0.3, 2.3, ["A scarecrow", "wanted company."]),
    (2.9, 5.0, ["His arms had", "other ideas."]),
    (5.7, 7.6, ["Then came the cold."]),
    (9.5, 11.9, ["So he offered", "the other sleeve."]),
    (12.8, 14.7, ["They came every day."]),
    (16.6, 18.6, ["By spring,", "he was gone."]),
    (23.1, 24.6, ["Well... not gone."]),
    (24.9, 26.45, INVITE[:2]),
    (26.45, SECONDS, INVITE),
]
ADDRESS = 28.0
"""When moody.tools comes on, under the invitation that is still up."""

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
                v25.pill(draw, text, TOP + 100 * row - pop, 54, "#fffaf0", (30, 24, 46, 225))
        up = rows
    if t >= ADDRESS:
        pop = int(20 * max(0.0, 1 - (t - ADDRESS) / 0.2))
        v25.pill(draw, "Open moody.tools", TOP + 412 - pop, 62, "#12101a", (255, 209, 102, 255))
    return layer


def score(path: Path, work: Path, factory: Path, reader: Path) -> None:
    """Write the sound: a plucked walk that stumbles with his arms, a cello for the sleeve, a waltz for spring, and the voice."""
    sys.path.insert(0, str(factory))
    import band

    beat = 60 / 92
    b = band.Band(bpm=92, seed=114)
    parts: dict[str, list] = {}

    def note(instrument: str, at: float, seconds: float, what, strength: float) -> None:
        parts.setdefault(instrument, []).append((at / beat, seconds / beat, what, strength))

    # autumn: a hopeful tune that the crows leave behind, and two springs of his arms
    for i, what in enumerate(["C4", "E4", "G4", "E4", "A3", "C4", "E4"]):
        note("nylon guitar", i * beat, beat * 1.2, what, 0.5)
    for at in (2.3, 3.9):
        for i, what in enumerate(["G3", "F3", "E3"]):
            note("pizzicato", at + i * 0.18, 0.18, what, 0.45)
        for i, what in enumerate(["C4", "G4", "C5"]):
            note("pizzicato", at + 0.66 + i * 0.07, 0.3, what, 0.75)
    # the cold: thin strings, and one clarinet for the crow that comes back
    note("slow strings", 5.0, 4.4, ["A2", "E3"], 0.25)
    for at, long, what in ((6.0, 0.6, "E4"), (6.7, 0.5, "A4"), (7.4, 1.1, "G4"), (8.7, 0.7, "E4")):
        note("clarinet", at, long, what, 0.38)
    note("pizzicato", 8.45, 0.2, "A4", 0.7)
    # he holds out the other sleeve
    for at, long, what in ((9.4, 1.0, "F3"), (10.4, 0.9, "A3"), (11.3, 1.3, "C4")):
        note("cello", at, long, what, 0.5)
    note("slow strings", 9.4, 3.2, ["F2", "C3", "A3"], 0.32)
    # every day
    for i in range(10):
        low, chord = [("C3", ["E4", "G4"]), ("A2", ["C4", "E4"]), ("F2", ["A3", "C4"]), ("G2", ["B3", "D4"])][(i // 2) % 4]
        note("nylon guitar", 12.6 + i * 0.34, 0.4, low if i % 2 == 0 else chord, 0.45)
    for i, what in enumerate(["G5", "E5", "D5", "C5"]):
        note("clarinet", 12.9 + i * 0.85, 0.8, what, 0.3)
    note("cello", 16.2, 2.3, "A2", 0.45)
    # up the tree: a bell for each piece of him, then a waltz for the young ones
    for at, run in ((19.4, ["E5", "G5", "C6"]), (21.4, ["F5", "A5", "D6"]), (23.3, ["G5", "C6", "E6", "G6"])):
        for i, what in enumerate(run):
            note("celesta", at + i * 0.13, 1.2, what, 0.5)
    note("slow strings", 18.4, 4.9, ["C3", "G3", "E4"], 0.3)
    for i in range(int((29.0 - 23.4) / beat)):
        low, chord = [("C2", ["E3", "G3"]), ("F2", ["A3", "C4"]), ("G2", ["B3", "D4"])][(i // 3) % 3]
        note("upright bass" if i % 3 == 0 else "nylon guitar", 23.4 + i * beat, beat, low if i % 3 == 0 else chord, 0.45)
    for at, long, what in ((23.4, 1.2, "E5"), (24.6, 1.2, "G5"), (25.8, 1.2, "A5"), (27.0, 1.0, "F5"), (28.0, 1.4, "C5")):
        note("music box", at, long, what, 0.45)
    for at in (23.9, 24.5, 27.7, 28.5):  # the young ones
        note("piccolo", at, 0.08, "E6", 0.4)
        note("piccolo", at + 0.11, 0.1, "A6", 0.45)
    for instrument, notes in parts.items():
        b.play(instrument, notes)
    music = b.render(SECONDS)
    music = np.pad(music, ((0, max(0, int(SECONDS * RATE) - len(music))), (0, 0)))[: int(SECONDS * RATE)]
    clock = np.arange(len(music)) / RATE

    # wings: the burst, each spring of his arms, every coming and going
    knocks = [("perc_swoosh", 1.1 + 0.13 * (i % 5), 0.35, 0.02 + i * 0.075, -17 - i // 3) for i in range(16)]
    knocks += [("perc_swoosh", 0.9, 0.5, at, -13) for at in (2.95, 4.55)]
    knocks += [("drum_tom_mid_soft", 1.6, 0.25, at, -14) for at in (2.95, 4.55)]
    knocks += [("perc_swoosh", 1.7, 0.25, at + i * 0.11, -20) for at in (5.55, 7.3, 10.8, 12.75, 13.6, 14.45, 15.15, 23.45) for i in range(3)]
    knocks += [("perc_snap", 0.8, 0.15, 8.45, -16), ("elec_blup", 1.3, 0.2, 25.8, -18), ("perc_swoosh", 1.4, 0.3, 26.6, -17)]

    for name, pitch, long, at, gain in knocks:
        band.place(music, band.hit(name, pitch, long), at, gain)

    (work / "script.txt").write_text("\n\n".join(words for _, words in LINES) + "\n", encoding="utf-8")
    subprocess.run([sys.executable, str(reader), "script.txt", "--out", "voice", "--speed", "1.05"], cwd=work, check=True,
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
    parser.add_argument("--sheet", type=Path, default=Path(tempfile.gettempdir()) / "v114-stills.jpg", help="where the stills go")
    args = parser.parse_args()
    cores = os.cpu_count() or 1
    with tempfile.TemporaryDirectory() as temporary:
        work = Path(temporary)
        binary, track = work / "crows", work / "track.wav"
        subprocess.run(["g++", "-O3", "-march=native", "-std=c++20", str(HERE / "crows.cpp"), "-o", str(binary)], check=True)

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
