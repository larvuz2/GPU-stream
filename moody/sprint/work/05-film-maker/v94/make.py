# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V94, "Why a key has teeth": build `lock.cpp`, speak and caption it, play the score, and encode.

    /opt/moody-tools/bin/python moody/sprint/work/05-film-maker/v94/make.py --factory <dir> [--stills 0,4,8]

28.8 s at 30 fps, 1080x1920. `lock.cpp` is our own painter and takes a frame number; one process draws each frame,
as many at once as there are cores. Each spoken line is its own run of the sprint's `say.py`, placed on the moment
it can be seen. The music (kalimba, marimba, upright bass, shaker) is recorded instruments and the clicks and knocks
are recorded objects, both from the factory's `band.py` (`--factory` names `moody/sprint/factory/tools` of the
sprint's base branch, whose `setup.sh` installs them). The captions are drawn with V25's `pill`. `--stills` writes
`v94-stills.jpg` of those moments into the temporary directory instead of the film.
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
OUT = HERE.parent / "media" / "V94.mp4"
SAY = HERE.parents[2] / "tools" / "say.py"
W, H, FPS, SECONDS, RATE = 1080, 1920, 30, 28.8, 48000
HIGH = 262

# (spoken from, the words, captions as (text, top), shown until)
LINES = [
    (0.1, "Why does a key have teeth?", [("Why does a key", HIGH), ("have teeth?", HIGH + 100)], 2.0),
    (2.2, "Inside your lock stand five little pins.", [("Inside your lock stand", HIGH), ("five little pins.", HIGH + 100)], 4.5),
    (4.7, "Each one is split in two.", [("Each one is split in two.", HIGH)], 6.3),
    (6.6, "To turn, every split must sit on this line.", [("To turn, every split", HIGH), ("must sit on this line.", HIGH + 100)], 9.3),
    (10.1, "A wrong key lifts them all wrong.", [("A wrong key lifts", HIGH), ("them all wrong.", HIGH + 100)], 12.0),
    (12.3, "Stuck.", [("Stuck.", HIGH)], 13.6),
    (14.2, "The right key.", [("The right key.", HIGH)], 15.5),
    (16.3, "Each tooth fits one pin.", [("Each tooth fits one pin.", HIGH)], 18.1),
    (18.6, "Click. Now it can turn.", [("Click. Now it can turn.", HIGH)], 20.6),
    (22.1, "No camera fits in a lock.", [("No camera fits in a lock.", HIGH)], 23.9),
    (24.0, "Chat with an AI, and it draws the film.", [("Chat with an AI,", HIGH), ("and it draws the film.", HIGH + 100)], 26.35),
    (26.45, "Moody dot tools.", [("Open moody.tools", HIGH + 40)], SECONDS),
]

_spec = importlib.util.spec_from_file_location("v25", HERE.parent / "v25" / "make.py")
v25 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(v25)


def caption(t: float) -> Image.Image:
    """The words over the frame at `t`, as a transparent layer."""
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer)
    for start, _, rows, end in LINES:
        if start <= t < end:
            pop = int(20 * max(0.0, 1 - (t - start) / 0.2))
            for text, top in rows:
                last = text.startswith("Open")
                v25.pill(draw, text, top - pop, 62 if last else 54, "#12101a" if last else "#fffaf0",
                         (255, 209, 102, 255) if last else (30, 24, 46, 222))
    return layer


def score(path: Path, work: Path, factory: Path) -> None:
    """Write the sound: the band on the picture's moments, recorded knocks, and the voice over them."""
    sys.path.insert(0, str(factory))
    import band

    beat = 60 / 100
    b = band.Band(bpm=100, seed=94)
    parts: dict[str, list] = {}

    def note(instrument: str, at: float, seconds: float, what, strength: float) -> None:
        parts.setdefault(instrument, []).append((at / beat, seconds / beat, what, strength))

    # the riddle: a kalimba that keeps asking
    for i in range(16):
        note("kalimba", 0.05 + i * beat, 0.5, ("D4", "A4", "F4", "E4")[i % 4], 0.6)
    for at, what in ((0.0, "D2"), (2.4, "A1"), (4.8, "A#1"), (7.2, "A1"), (8.8, "A1")):
        note("upright bass", at, 1.8, what, 0.7)
    # the wrong key climbs and sticks
    for i, what in enumerate(("D4", "D#4", "E4", "F4", "F#4", "G4", "G#4", "A4")):
        note("marimba", 9.5 + i * 0.3, 0.25, what, 0.5 + 0.04 * i)
    note("upright bass", 12.2, 0.8, "G#1", 0.95)
    for i, what in enumerate(("G#3", "D3", "A3")):
        note("marimba", 13.05 + i * 0.36, 0.5, what, 0.45)
    # the right key: each step higher, then each split answers
    for i, what in enumerate(("D4", "F#4", "A4", "D5", "F#4", "A4", "D5", "F#5")):
        note("kalimba", 14.2 + i * 0.36, 0.4, what, 0.55)
    for i, what in enumerate(("D5", "E5", "F#5", "A5", "D6")):
        note("marimba", 17.35 + i * 0.14, 0.8, what, 0.75)
    # the turn and the door: warm and rolling
    for bar, (low, chord) in enumerate((("D2", ["F#4", "A4", "D5"]), ("G1", ["G4", "B4", "D5"]), ("B1", ["F#4", "B4", "D5"]),
                                        ("G1", ["G4", "B4", "E5"]), ("A1", ["E4", "A4", "C#5"]), ("D2", ["F#4", "A4", "D5"]))):
        at = 19.3 + bar * 1.45
        note("upright bass", at, 1.2, low, 0.7)
        for i, what in enumerate(chord + chord[1:2]):
            note("kalimba", at + i * 0.3, 0.6, what, 0.5)
    note("marimba", 26.0, 1.5, ["D4", "A4", "F#5"], 0.55)
    note("upright bass", 27.7, 1.1, "D2", 0.75)
    for i, what in enumerate(("D4", "F#4", "A4", "D5")):
        note("kalimba", 27.7 + i * 0.12, 1.0, what, 0.6)
    b.drums([(t / beat, "shaker", 0.28 if i % 2 else 0.4) for i, t in enumerate(19.3 + k * beat / 2 for k in range(28))])
    for instrument, notes in parts.items():
        b.play(instrument, notes)
    music = b.render(SECONDS)
    music = np.pad(music, ((0, max(0, int(SECONDS * RATE) - len(music))), (0, 0)))[: int(SECONDS * RATE)]
    clock = np.arange(len(music)) / RATE

    knocks = [("perc_swoosh", 0.7, 0.9, 0.0, -18), ("perc_swoosh", 0.8, 0.8, 9.4, -18), ("perc_swoosh", 0.7, 0.9, 14.0, -18),
              ("drum_tom_lo_soft", 0.8, 0.4, 12.2, -9), ("perc_snap", 0.8, 0.1, 12.2, -15), ("drum_tom_lo_soft", 1.0, 0.3, 12.5, -13),
              ("perc_snap", 1.0, 0.1, 18.62, -8), ("drum_tom_mid_soft", 1.6, 0.2, 18.64, -12), ("perc_swoosh", 0.6, 1.2, 19.45, -16),
              ("drum_tom_lo_soft", 1.3, 0.3, 20.7, -12), ("perc_swoosh", 0.8, 1.0, 21.5, -17), ("perc_bell", 1.4, 1.2, 22.7, -24),
              ("perc_bell2", 1.6, 1.0, 17.9, -23),
              ("perc_bell", 2.6, 0.25, 23.85, -22), ("drum_tom_mid_soft", 2.2, 0.1, 25.35, -20),
              ("drum_tom_mid_soft", 2.4, 0.1, 25.64, -20), ("drum_tom_mid_soft", 2.2, 0.1, 25.92, -21),
              ("drum_tom_mid_soft", 2.4, 0.1, 26.2, -22),
              ("drum_tom_mid_soft", 2.2, 0.1, 26.48, -23), ("perc_bell", 2.8, 0.25, 28.0, -23)]
    for i in range(10):  # pins riding the teeth
        for start in (0.3, 9.9, 14.6):
            knocks.append(("perc_snap", 1.7 + (i % 4) * 0.25, 0.03, start + i * 0.17 + (i % 3) * 0.03, -23))
    for i in range(5):
        knocks.append(("perc_snap", 2.2, 0.04, 7.2 + i * 0.28, -17))
    for i in range(5):
        knocks.append(("perc_snap", 1.3 + i * 0.12, 0.05, 17.35 + i * 0.14, -15))
    for name, pitch, long, at, gain in knocks:
        band.place(music, band.hit(name, pitch, long), at, gain)

    duck = np.ones(len(music))
    voices = []
    for number, (start, words, _, _) in enumerate(LINES):
        (work / "line.txt").write_text(words + "\n", encoding="utf-8")
        subprocess.run([sys.executable, str(SAY), "line.txt", "--out", f"v{number}", "--speed", "1.05"], cwd=work, check=True,
                       stdout=subprocess.DEVNULL)
        speech = band.read(work / f"v{number}.wav")
        speech *= 0.75 / np.abs(speech).max()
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
    parser.add_argument("--stills", help="comma-separated seconds")
    args = parser.parse_args()
    cores = os.cpu_count() or 1
    with tempfile.TemporaryDirectory() as temporary:
        work = Path(temporary)
        binary, track = work / "lock", work / "track.wav"
        subprocess.run(["g++", "-O3", "-march=native", "-ffast-math", "-std=c++20", str(HERE / "lock.cpp"), "-o", str(binary)],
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
                sheet.save(Path(tempfile.gettempdir()) / "v94-stills.jpg", quality=89)
                return
            score(track, work, args.factory)
            encoder = subprocess.Popen(
                ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                 "-i", str(track), "-vf", "scale=out_color_matrix=bt709:out_range=tv", "-af", "loudnorm=I=-14:TP=-2:LRA=11",
                 "-ar", str(RATE), "-c:v", "libx264", "-preset", "slow", "-crf", "20", "-maxrate", "3000k", "-bufsize", "6000k",
                 "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
                 "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", str(OUT)],
                stdin=subprocess.PIPE)
            pending: deque = deque()
            for number in range(int(SECONDS * FPS)):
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
