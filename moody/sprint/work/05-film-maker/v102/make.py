# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V102, "Butter side down": build `toast.cpp`, speak and caption it, play the score, and encode.

    /opt/moody-tools/bin/python moody/sprint/work/05-film-maker/v102/make.py --factory <dir> --reader <read_aloud.py>

26.8 s at 30 fps, 1080x1920. `toast.cpp` is our own painter and takes a frame number; one process draws each frame,
as many at once as there are cores. The script is spoken once by the sprint's `read_aloud.py` (`--reader`, on
`claude/sprint-12-scout`), and each line is cut out by its word times and placed on the moment it can be seen. The
music (clarinet, plucked strings, bassoon, celesta) is recorded instruments and the knocks are recorded
objects, both from the factory's `band.py` (`--factory` names `moody/sprint/factory/tools` of the sprint's base
branch). The captions are drawn with V25's `pill`; they move to the foot of the picture for the comparison, whose
top the giraffe needs.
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
OUT = HERE.parent / "media" / "V102.mp4"
W, H, FPS, SECONDS, RATE = 1080, 1920, 30, 26.8, 48000
HIGH, LOW = 262, 1350

# (spoken from, the words, captions as rows, shown until)
LINES = [
    (0.15, "Butter side down. Again.", ["Butter side down.", "Again."], 2.1),
    (2.3, "Watch it slowly. It slides off, and starts to turn.", ["Watch it slowly.", "It slides off,", "and starts to turn."], 5.3),
    (5.55, "From your table, it usually has time for half a turn.", ["From your table,", "it usually has time", "for half a turn."], 8.45),
    (8.75, "So it isn't your luck. It's your table.", ["So it isn't your luck.", "It's your table."], 10.8),
    (11.2, "Now a giraffe's table, about three meters high.", ["Now a giraffe's table,", "about 3 meters high."], 14.1),
    (15.3, "From up there, it comes all the way round.", ["From up there, it comes", "all the way round."], 18.2),
    (19.05, "Butter up!", ["Butter up!"], 20.3),
    (20.75, "Whose breakfast goes wrong at your house?", ["Whose breakfast goes", "wrong at your house?"], 22.7),
    (22.8, "Tell a chat, get their cartoon.", ["Tell a chat,", "get their cartoon."], 24.7),
    (25.0, "Moody dot tools.", ["Open moody.tools"], SECONDS),
]

_spec = importlib.util.spec_from_file_location("v25", HERE.parent / "v25" / "make.py")
v25 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(v25)


def caption(t: float) -> Image.Image:
    """The words over the frame at `t`, and the two tables' heights while they stand side by side."""
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer)
    if t >= 22.3:  # where the camera of the comparison puts the two marks
        for text, size, y, x in (("75 cm", 34, 975, 254), ("3 m", 40, 470, 899)):
            label = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            v25.pill(ImageDraw.Draw(label), text, y, size, "#ffb066", (30, 24, 46, 222))
            layer.alpha_composite(label.transform((W, H), Image.Transform.AFFINE, (1, 0, W / 2 - x, 0, 1, 0)))
        draw = ImageDraw.Draw(layer)
    for start, _, rows, end in LINES:
        if start - 0.05 <= t < end:
            pop = int(20 * max(0.0, 1 - (t - start) / 0.2))
            top = (LOW if len(rows) > 1 else LOW - 40) if start >= 20.6 else HIGH
            for row, text in enumerate(rows):
                last = text.startswith("Open")
                v25.pill(draw, text, top + 100 * row + (40 if last else 0) - pop, 62 if last else 54,
                         "#12101a" if last else "#fffaf0", (255, 209, 102, 255) if last else (30, 24, 46, 222))
    return layer


def score(path: Path, work: Path, factory: Path, reader: Path) -> None:
    """Write the sound: a sly tune that climbs with the camera, recorded knocks, and the voice over them."""
    sys.path.insert(0, str(factory))
    import band

    beat = 60 / 112
    b = band.Band(bpm=112, seed=102)
    parts: dict[str, list] = {}

    def note(instrument: str, at: float, seconds: float, what, strength: float) -> None:
        parts.setdefault(instrument, []).append((at / beat, seconds / beat, what, strength))

    def walk(start: float, end: float, chords: list, strength: float) -> None:
        for i in range(int((end - start) / beat)):
            low, chord = chords[(i // 4) % len(chords)]
            if i % 2 == 0:
                note("bassoon", start + i * beat, beat * 0.5, low, strength)
            else:
                note("pizzicato", start + i * beat, beat * 0.4, chord, strength * 0.7)

    # breakfast: a creeping two-step in D minor
    walk(0.05, 10.4, [("D2", ["F4", "A4"]), ("A1", ["E4", "G4"])], 0.66)
    for at, what in ((2.4, "A4"), (2.9, "D5"), (3.45, "F5"), (4.0, "E5"), (4.7, "D5"), (5.3, "C#5"), (5.9, "D5"), (6.45, "E5"),
                     (7.0, "F5"), (7.55, "G5")):
        note("clarinet", at, 0.45, what, 0.55)
    note("celesta", 1.95, 0.3, ["D6", "A6"], 0.4)
    # the climb, then the fall from up there in F major, one step higher each eighth of the turn
    for i, what in enumerate(("D4", "E4", "F4", "G4", "A4", "A#4", "C5", "D5", "E5", "F5")):
        note("clarinet", 10.7 + i * 0.22, 0.24, what, 0.5 + i * 0.02)
    walk(12.9, 18.8, [("F2", ["A4", "C5"]), ("C2", ["G4", "C5"])], 0.62)
    for i, what in enumerate(("C5", "F5", "G5", "A5", "C6", "D6", "E6")):
        note("celesta", 14.3 + (1 + i / 8 - 1) ** 0.5 * 4.7 * 0.98, 0.6, what, 0.38)
    note("celesta", 19.0, 1.6, ["F6", "A6", "C7"], 0.55)
    note("pizzicato", 19.0, 0.8, ["F3", "C4", "F4", "A4"], 0.85)
    walk(20.3, 26.0, [("F2", ["A4", "C5"]), ("A#1", ["A#4", "D5"]), ("C2", ["G4", "C5"])], 0.6)
    for at, what in ((20.6, "A5"), (21.2, "G5"), (21.8, "F5"), (22.5, "A5"), (23.6, "C6"), (24.7, "D6"), (25.9, "F5")):
        note("clarinet", at, 0.5, what, 0.45)
    note("pizzicato", 26.15, 0.6, ["F3", "C4", "A4"], 0.8)
    for instrument, notes in parts.items():
        b.play(instrument, notes)
    music = b.render(SECONDS)
    music = np.pad(music, ((0, max(0, int(SECONDS * RATE) - len(music))), (0, 0)))[: int(SECONDS * RATE)]
    clock = np.arange(len(music)) / RATE

    knocks = [("perc_swoosh", 0.9, 0.9, 0.0, -18), ("drum_tom_lo_soft", 0.8, 0.3, 1.53, -12), ("elec_blup", 0.55, 0.25, 1.56, -16),
              ("perc_swoosh", 1.3, 0.8, 1.95, -17), ("perc_snap", 1.6, 0.05, 4.7, -17), ("drum_tom_lo_soft", 0.8, 0.3, 8.28, -12),
              ("elec_blup", 0.55, 0.25, 8.31, -16), ("perc_swoosh", 0.5, 1.8, 10.7, -19), ("perc_snap", 1.6, 0.05, 14.3, -17),
              ("perc_swoosh", 0.45, 2.6, 16.6, -20), ("drum_tom_mid_soft", 1.1, 0.25, 18.98, -13), ("perc_bell", 2.2, 0.8, 19.02, -18),
              ("perc_snap", 0.8, 0.1, 20.0, -13), ("perc_swoosh", 0.6, 1.4, 20.3, -20)]
    for name, pitch, long, at, gain in knocks:
        band.place(music, band.hit(name, pitch, long), at, gain)

    (work / "script.txt").write_text("\n\n".join(words for _, words, _, _ in LINES) + "\n", encoding="utf-8")
    subprocess.run([sys.executable, str(reader), "script.txt", "--out", "voice", "--speed", "1.02"], cwd=work, check=True,
                   stdout=subprocess.DEVNULL)
    spoken = band.read(work / "voice.wav")
    spoken *= 0.75 / np.abs(spoken).max()
    times = json.loads((work / "voice.words.json").read_text(encoding="utf-8"))["words"]
    duck = np.ones(len(music))
    voices, at = [], 0
    for start, words, _, _ in LINES:
        said = times[at: at + len(words.split())]
        at += len(said)
        speech = spoken[int(max(0.0, said[0]["start"] - 0.03) * RATE): int((said[-1]["end"] + 0.12) * RATE)].copy()
        ramp = np.minimum(1.0, np.arange(len(speech)) / (0.01 * RATE))
        speech *= np.minimum(ramp, ramp[::-1])[:, None]
        stop = start + len(speech) / RATE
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
    args = parser.parse_args()
    cores = os.cpu_count() or 1
    with tempfile.TemporaryDirectory() as temporary:
        work = Path(temporary)
        binary, track = work / "toast", work / "track.wav"
        subprocess.run(["g++", "-O3", "-march=native", "-ffast-math", "-std=c++20", str(HERE / "toast.cpp"), "-o", str(binary)],
                       check=True)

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
                sheet.save(Path(tempfile.gettempdir()) / "v102-stills.jpg", quality=89)
                return
            score(track, work, args.factory.resolve(), args.reader.resolve())
            encoder = subprocess.Popen(
                ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                 "-i", str(track), "-vf", "scale=out_color_matrix=bt709:out_range=tv", "-af", "loudnorm=I=-14:TP=-2:LRA=11",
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
