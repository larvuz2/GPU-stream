# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V105, "Try to break it in two": build `spaghetti.cpp`, speak and caption it, play the score, and encode.

    /opt/moody-tools/bin/python moody/sprint/work/05-film-maker/v105/make.py --factory <dir> --reader <read_aloud.py>

27.2 s at 30 fps, 1080x1920. `spaghetti.cpp` is our own painter and takes a frame number; one process draws each
frame, as many at once as there are cores. The script is spoken once by the sprint's `read_aloud.py` (`--reader`,
on `claude/sprint-12-scout`), and each line is cut out by its word times and placed on the moment it can be seen.
The music (accordion, pizzicato, upright bass, tremolo strings, marimba, celesta) is recorded instruments and the
snaps are recorded objects, both from the factory's `band.py` (`--factory` names `moody/sprint/factory/tools` of
the sprint's base branch). The captions are drawn with V25's `pill`.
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
OUT = HERE.parent / "media" / "V105.mp4"
W, H, FPS, SECONDS, RATE = 1080, 1920, 30, 27.2, 48000
TOP = 262

# (spoken from, the words)
LINES = [
    (0.15, "Snap! Three pieces."),
    (2.1, "Try it gently."),
    (3.45, "Four."),
    (4.1, "Glare at it."),
    (5.0, "Three again."),
    (5.97, "Almost never two."),
    (7.25, "Now slowly. The first crack sets two new ends free."),
    (10.3, "Each half springs back, and a bend races along it,"),
    (13.4, "sharp enough to crack it again."),
    (15.4, "In a lab, with a machine, a hard twist first gives two."),
    (19.4, "At dinner, bend one, and count the pieces."),
    (21.75, "Think you can get two? Ask a chat to cartoon your attempt."),
    (24.88, "Moody dot tools."),
]
INVITE = ["Think you can get two?", "Ask a chat to cartoon", "your attempt."]

# (shown from, shown until, rows)
CARDS = [
    (0.15, 2.0, ["Snap!", "Three pieces."]),
    (2.1, 3.45, ["Try it gently."]),
    (3.45, 4.15, ["Try it gently.", "Four."]),
    (4.15, 5.0, ["Glare at it."]),
    (5.0, 5.95, ["Glare at it.", "Three again."]),
    (5.95, 7.15, ["Almost never two."]),
    (7.25, 8.3, ["Now, slowly."]),
    (8.3, 10.25, ["The first crack sets", "two new ends free."]),
    (10.3, 13.35, ["Each half springs back,", "and a bend races along it,"]),
    (13.4, 15.2, ["sharp enough", "to crack it again."]),
    (15.4, 16.75, ["In a lab, with a machine,"]),
    (16.75, 19.2, ["a hard twist first", "gives two."]),
    (19.4, 21.7, ["At dinner, bend one,", "and count the pieces."]),
    (21.75, 22.95, INVITE[:1]),
    (22.95, SECONDS, INVITE),
]
ADDRESS = 23.9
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
        # a count waits for its snap, so it gets no lead
        if start - (0 if rows[:-1] == up else 0.05) <= t < end:
            for row, text in enumerate(rows):
                pop = 0 if text in up else int(20 * max(0.0, 1 - (t - start) / 0.2))
                v25.pill(draw, text, TOP + 100 * row - pop, 54, "#fffaf0", (30, 24, 46, 225))
        up = rows
    if t >= ADDRESS:
        pop = int(20 * max(0.0, 1 - (t - ADDRESS) / 0.2))
        v25.pill(draw, "Open moody.tools", TOP + 312 - pop, 62, "#12101a", (255, 209, 102, 255))
    return layer


def score(path: Path, work: Path, factory: Path, reader: Path) -> None:
    """Write the sound: a kitchen waltz that stops dead for the slow motion, a ticking lab, snaps, and the voice."""
    sys.path.insert(0, str(factory))
    import band

    beat = 60 / 116
    b = band.Band(bpm=116, seed=105)
    parts: dict[str, list] = {}

    def note(instrument: str, at: float, seconds: float, what, strength: float) -> None:
        parts.setdefault(instrument, []).append((at / beat, seconds / beat, what, strength))

    def waltz(start: float, end: float, chords: list, strength: float) -> None:
        for i in range(int((end - start) / beat)):
            low, chord = chords[(i // 3) % len(chords)]
            if i % 3 == 0:
                note("upright bass", start + i * beat, beat * 0.8, low, strength)
            else:
                note("pizzicato", start + i * beat, beat * 0.35, chord, strength * 0.65)

    def tune(at: float, names: list[str], step: float, strength: float, instrument: str = "accordion") -> None:
        for i, what in enumerate(names):
            note(instrument, at + i * step, step * 0.95, what, strength)

    minor = [("A1", ["C4", "E4"]), ("E2", ["B3", "E4"])]
    major = [("C2", ["E4", "G4"]), ("G1", ["D4", "G4"]), ("F1", ["C4", "F4"]), ("G1", ["D4", "G4"])]
    waltz(0.2, 6.9, minor, 0.66)
    tune(2.2, ["A4", "C5", "E5"], 0.35, 0.45)
    tune(4.2, ["E5", "D#5"], 0.3, 0.5)
    tune(5.75, ["C5", "B4", "A4"], 0.36, 0.45, "clarinet")
    # slow motion: held strings that climb with the running bend
    for at, long, what in ((7.1, 1.65, ["A2", "E3"]), (9.0, 1.6, ["A#2", "F3"]), (10.6, 1.5, ["B2", "F#3"]),
                           (12.1, 1.1, ["C3", "G3"]), (13.2, 0.9, ["C#3", "G#3"])):
        note("tremolo strings", at, long, what, 0.42)
    tune(10.4, ["E5", "F5", "F#5", "G5", "G#5", "A5", "A#5", "B5", "C6", "C#6"], 0.36, 0.34, "celesta")
    note("celesta", 14.15, 0.9, ["D6", "A6"], 0.5)
    # the lab ticks
    for i in range(14):
        note("marimba", 15.4 + i * 0.21, 0.15, "C4" if i % 2 == 0 else "G3", 0.5)
    note("celesta", 18.35, 1.0, ["C6", "E6", "G6"], 0.55)
    waltz(19.2, 26.4, major, 0.66)
    tune(19.4, ["E5", "G5", "C6"], 0.4, 0.4)
    tune(21.75, ["G5", "E5", "F5", "D5", "E5", "G5", "A5", "B5", "C6"], 0.52, 0.4)
    note("accordion", 26.5, 0.6, ["E4", "G4", "C5"], 0.5)
    note("upright bass", 26.5, 0.6, "C2", 0.7)
    for instrument, notes in parts.items():
        b.play(instrument, notes)
    music = b.render(SECONDS)
    music = np.pad(music, ((0, max(0, int(SECONDS * RATE) - len(music))), (0, 0)))[: int(SECONDS * RATE)]
    clock = np.arange(len(music)) / RATE

    snaps = [0.0, 3.4, 4.95, 8.75, 14.1, 18.3, 20.5]
    knocks = [("perc_snap", 1.2, 0.3, at, -7) for at in snaps]
    knocks += [("perc_snap2", 0.9, 0.3, at + 0.07, -13) for at in snaps if at != 18.3]
    knocks += [("drum_tom_mid_soft", 1.6, 0.2, at, -18) for at in (0.95, 1.2, 4.2, 5.75, 6.0, 14.85, 21.05)]
    knocks += [("perc_swoosh", 1.2, 0.8, at, -20) for at in (2.2, 4.3, 6.95, 15.15, 19.1)]
    knocks += [("elec_blup", 0.8, 0.2, 3.9, -16), ("perc_bell", 1.8, 0.8, 18.42, -20), ("perc_swoosh", 0.5, 1.6, 10.3, -22),
               ("perc_swoosh", 0.55, 1.4, 16.0, -24)]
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
        under = music[int(start * RATE): int(stop * RATE)] * 0.28  # what the duck below leaves of it
        over = 10 * np.log10(np.mean(speech**2) / np.mean(under**2))
        print(f"{start:5.2f} to {stop:5.2f}  voice {over:4.1f} dB over the rest  {words}")
        duck = np.minimum(duck, 1 - 0.72 * np.clip(np.minimum((clock - start + 0.2) / 0.2, (stop + 0.3 - clock) / 0.3), 0, 1))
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
    parser.add_argument("--sheet", type=Path, default=Path(tempfile.gettempdir()) / "v105-stills.jpg", help="where the stills go")
    args = parser.parse_args()
    cores = os.cpu_count() or 1
    with tempfile.TemporaryDirectory() as temporary:
        work = Path(temporary)
        binary, track = work / "spaghetti", work / "track.wav"
        subprocess.run(["g++", "-O3", "-march=native", "-std=c++20", str(HERE / "spaghetti.cpp"), "-o", str(binary)], check=True)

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
                 "-ar", str(RATE), "-c:v", "libx264", "-preset", "slow", "-crf", "20", "-maxrate", "3200k", "-bufsize", "6400k",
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
