# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V90, "One minute to seven": build `clock.cpp`, speak and caption it, play the score, and encode.

    /opt/moody-tools/bin/python moody/sprint/work/05-film-maker/v90/make.py --factory <dir> --reader <read_aloud.py>

25.4 s at 30 fps, 1080x1920. `clock.cpp` is our own painter and takes a frame number; one process draws each frame,
as many at once as there are cores. The script is spoken once by the sprint's `read_aloud.py` (`--reader`, on
`claude/sprint-12-scout`), and each line is cut out by its word times and placed on the moment it can be seen. The
music (pizzicato, tremolo strings, clarinet, xylophone, celesta, nylon guitar, upright bass, music box) is recorded
instruments and the ticks and bells are recorded objects, both from the factory's `band.py` (`--factory` names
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
OUT = HERE.parent / "media" / "V90.mp4"
W, H, FPS, SECONDS, RATE = 1080, 1920, 30, 25.4, 48000
TOP = 262

# (spoken from, the words)
LINES = [
    (0.15, "Almost seven."),
    (1.35, "At seven, this clock must ring."),
    (3.45, "But she looks so comfortable."),
    (5.45, "So he holds on."),
    (7.35, "And holds."),
    (9.2, "And holds."),
    (14.5, "Sunday."),
    (16.5, "Some mornings can wait."),
    (19.0, "Is your alarm meaner? Chat its worst morning into a cartoon."),
    (23.15, "Moody dot tools."),
]
INVITE = ["Is your alarm meaner?", "Chat its worst morning", "into a cartoon."]

# (shown from, shown until, rows)
CARDS = [
    (0.15, 1.3, ["Almost seven."]),
    (1.35, 3.4, ["At seven,", "this clock must ring."]),
    (3.45, 5.4, ["But she looks", "so comfortable."]),
    (5.45, 7.0, ["So he holds on."]),
    (7.35, 8.6, ["And holds."]),
    (9.2, 10.6, ["And holds..."]),
    (14.5, 16.2, ["Sunday."]),
    (16.5, 18.6, ["Some mornings", "can wait."]),
    (19.0, 20.35, INVITE[:1]),
    (20.35, SECONDS, INVITE),
]
ADDRESS = 22.6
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
        v25.pill(draw, "Open moody.tools", TOP + 312 - pop, 62, "#12101a", (255, 209, 102, 255))
    return layer


def score(path: Path, work: Path, factory: Path, reader: Path) -> None:
    """Write the sound: a tiptoe over rising strings, a real bell for the din, a slow waltz for Sunday, and the voice."""
    sys.path.insert(0, str(factory))
    import band

    beat = 60 / 108
    b = band.Band(bpm=108, seed=90)
    parts: dict[str, list] = {}

    def note(instrument: str, at: float, seconds: float, what, strength: float) -> None:
        parts.setdefault(instrument, []).append((at / beat, seconds / beat, what, strength))

    # the clock's tiptoe: plucked steps that climb a half step with every jerk, over strings that tighten
    for start, end, steps in ((0.1, 4.3, ["A2", "E3"]), (4.3, 6.5, ["A#2", "F3"]), (6.5, 8.7, ["B2", "F#3"]), (8.7, 10.6, ["C3", "G3"])):
        for i in range(int((end - start) / (beat / 2))):
            note("pizzicato", start + i * beat / 2, 0.2, steps[i % 2], 0.6 if i % 2 == 0 else 0.45)
        note("tremolo strings", start, end - start, steps, 0.2 + 0.05 * start / 2)
    for i, what in enumerate(["E5", "C5", "A4", "B4", "C5"]):
        note("clarinet", 3.45 + i * 0.36, 0.34, what, 0.36)
    for at in (4.3, 6.5, 8.7):
        note("xylophone", at, 0.1, "E5", 0.55)
        note("xylophone", at + 0.11, 0.25, "A5", 0.6)
    note("xylophone", 0.55, 0.1, "E5", 0.55)
    note("xylophone", 0.66, 0.25, "A5", 0.6)
    note("timpani", 10.55, 0.2, "A2", 0.7)
    note("slow strings", 12.7, 1.8, ["A2", "E3"], 0.3)
    # Sunday dawns on him
    for i, what in enumerate(["C5", "E5", "G5", "C6", "E6"]):
        note("celesta", 14.5 + i * 0.12, 1.2 - i * 0.1, what, 0.5)
    note("slow strings", 14.4, 2.2, ["C3", "G3", "E4"], 0.35)
    # a slow waltz to sleep by
    chords = [("C2", ["E3", "G3"]), ("F2", ["A3", "C4"]), ("G2", ["B3", "D4"]), ("C2", ["G3", "E4"])]
    for i in range(int((25.0 - 16.6) / beat)):
        low, chord = chords[(i // 3) % len(chords)]
        if i % 3 == 0:
            note("upright bass", 16.6 + i * beat, beat * 1.4, low, 0.55)
        else:
            note("nylon guitar", 16.6 + i * beat, beat * 0.9, chord, 0.4)
    for at, long, what in ((16.6, 1.6, "E5"), (18.3, 1.1, "G5"), (19.4, 1.6, "A5"), (21.1, 1.5, "F5"), (22.7, 1.0, "D5"), (23.8, 1.5, "C5")):
        note("music box", at, long, what, 0.48)
    note("celesta", 24.7, 0.6, ["C5", "G5", "C6"], 0.4)
    for instrument, notes in parts.items():
        b.play(instrument, notes)
    music = b.render(SECONDS)
    music = np.pad(music, ((0, max(0, int(SECONDS * RATE) - len(music))), (0, 0)))[: int(SECONDS * RATE)]
    clock = np.arange(len(music)) / RATE

    # the tick, the three jerks, the slip, the din of a struck bell, and a small ting on his snore
    knocks = [("elec_tick", 1.0 if i % 2 else 0.8, 0.1, 0.05 + i * 0.5, -17) for i in range(21)]
    knocks += [("perc_swoosh", 1.3, 0.6, at, -15) for at in (4.3, 6.5, 8.7, 10.7)]
    knocks += [("drum_tom_mid_soft", 1.5, 0.25, at, -12) for at in (5.0, 7.95)]
    knocks += [("perc_bell", 1.35 + 0.02 * (i % 2), 0.3, 10.78 + i * 0.085, -13) for i in range(21)]
    knocks += [("perc_bell", 1.35, 0.9, 12.58, -16), ("elec_blup", 1.0, 0.2, 13.05, -14), ("perc_swoosh", 0.8, 0.8, 14.25, -22),
               ("perc_bell", 2.4, 0.7, 20.54, -24), ("perc_bell", 2.4, 0.7, 23.68, -24)]
    knocks += [("elec_tick", 1.0 if i % 2 else 0.8, 0.1, 12.9 + i * 0.5, -19) for i in range(4)]
    knocks += [("elec_tick", 0.7, 0.12, 0.55, -8), ("perc_swoosh", 1.3, 0.6, 0.55, -14)]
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
    parser.add_argument("--sheet", type=Path, default=Path(tempfile.gettempdir()) / "v90-stills.jpg", help="where the stills go")
    args = parser.parse_args()
    cores = os.cpu_count() or 1
    with tempfile.TemporaryDirectory() as temporary:
        work = Path(temporary)
        binary, track = work / "clock", work / "track.wav"
        subprocess.run(["g++", "-O3", "-march=native", "-std=c++20", str(HERE / "clock.cpp"), "-o", str(binary)], check=True)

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
