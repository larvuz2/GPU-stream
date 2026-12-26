# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V98, "A cat with nothing to hold": build `cat.cpp`, speak and caption it, play the score, and encode.

    /opt/moody-tools/bin/python moody/sprint/work/05-film-maker/v98/make.py --factory <dir> [--stills 0,4,8]

29.6 s at 30 fps, 1080x1920. `cat.cpp` is our own painter and takes a frame number; one process draws each frame,
as many at once as there are cores. Each spoken line is its own run of the sprint's `say.py`, placed on the moment
it can be seen. The music (accordion, upright bass, vibraphone, felt piano) is recorded instruments and the knocks
are recorded objects, both from the factory's `band.py` (`--factory` names `moody/sprint/factory/tools` of the
sprint's base branch). The captions are drawn with V25's `pill`. `--stills` writes `v98-stills.jpg` of those
moments into the temporary directory instead of the film.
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
OUT = HERE.parent / "media" / "V98.mp4"
SAY = HERE.parents[2] / "tools" / "say.py"
W, H, FPS, SECONDS, RATE = 1080, 1920, 30, 29.6, 48000
HIGH = 262

# (spoken from, the words, captions as rows, shown until)
LINES = [
    (0.1, "Upside down. Nothing to push on.", ["Upside down.", "Nothing to push on."], 2.4),
    (2.45, "So it turns one half at a time.", ["So it turns", "one half at a time."], 4.25),
    (4.35, "Paws in, the front turns far.", ["Paws in,", "the front turns far."], 6.15),
    (6.25, "Legs out, the back twists a little the other way.", ["Legs out, the back twists", "a little the other way."], 8.7),
    (8.8, "Then they swap.", ["Then they swap."], 9.85),
    (9.95, "And again.", ["And again."], 10.95),
    (11.55, "Feet down.", ["Feet down."], 12.9),
    (13.7, "Now you. An office chair, feet up.", ["Now you.", "An office chair, feet up."], 15.75),
    (15.85, "Hold your arms out to one side.", ["Arms out", "to one side."], 17.65),
    (17.75, "Swing them across. You turn the other way.", ["Swing them across.", "You turn the other way."], 19.95),
    (20.05, "Pull them in, and carry them back.", ["Pull them in,", "and carry them back."], 21.9),
    (22.0, "Again. Each round, a little further.", ["Again. Each round,", "a little further."], 24.1),
    (24.5, "Who would you put in that chair?", ["Who would you put", "in that chair?"], 26.05),
    (26.15, "Chat them into a cartoon.", ["Chat them", "into a cartoon."], 27.8),
    (28.0, "Moody dot tools.", ["Open moody.tools"], SECONDS),
]

_spec = importlib.util.spec_from_file_location("v25", HERE.parent / "v25" / "make.py")
v25 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(v25)


def caption(t: float) -> Image.Image:
    """The words over the frame at `t`, with the two dials' names while they show, as a transparent layer."""
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer)
    shown = min(1.0, (t - 3.6) / 0.5, (11.3 - t) / 0.4)  # as the dials fade
    if shown > 0:
        for text, ink, shift in (("back half", "#8fe0ff", -215), ("front half", "#ffb066", 185)):
            label = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            v25.pill(ImageDraw.Draw(label), text, 1475, 34, ink, (30, 24, 46, 222))
            label = label.transform((W, H), Image.Transform.AFFINE, (1, 0, -shift, 0, 1, 0))
            label.putalpha(label.getchannel("A").point(lambda value, s=shown: int(value * s)))
            layer.alpha_composite(label)
        draw = ImageDraw.Draw(layer)
    for start, _, rows, end in LINES:
        if start <= t < end:
            pop = int(20 * max(0.0, 1 - (t - start) / 0.2))
            for row, text in enumerate(rows):
                last = text.startswith("Open")
                v25.pill(draw, text, HIGH + 100 * row + (40 if last else 0) - pop, 62 if last else 54,
                         "#12101a" if last else "#fffaf0", (255, 209, 102, 255) if last else (30, 24, 46, 222))
    return layer


def score(path: Path, work: Path, factory: Path) -> None:
    """Write the sound: a waltz for the fall, a climbing tune for the chair, recorded knocks, and the voice over them."""
    sys.path.insert(0, str(factory))
    import band

    beat = 60 / 108
    b = band.Band(bpm=108, seed=98)
    parts: dict[str, list] = {}

    def note(instrument: str, at: float, seconds: float, what, strength: float) -> None:
        parts.setdefault(instrument, []).append((at / beat, seconds / beat, what, strength))

    # the fall: a slow waltz on the accordion
    chords = [("D2", ["F4", "A4"]), ("A1", ["E4", "A4"]), ("A#1", ["F4", "A#4"]), ("G1", ["D4", "G4"]),
              ("D2", ["F4", "A4"]), ("A1", ["E4", "G4"])]
    for bar in range(7):
        low, chord = chords[bar % 6]
        at = 0.05 + bar * 3 * beat
        note("upright bass", at, beat, low, 0.7)
        for k in (1, 2):
            note("accordion", at + k * beat, beat * 0.6, chord, 0.38)
    for i, what in enumerate(("A4", "D5", "F5", "E5", "D5", "C#5", "D5", "A#4", "A4", "G4", "F4", "E4")):
        note("felt piano", 0.6 + i * beat * 1.5, 1.0, what, 0.6)
    # each half turns: the front climbs, the back answers lower
    for i, what in enumerate(("D5", "F5", "A5", "D6")):
        note("vibraphone", 4.2 + i * 0.5, 0.8, what, 0.55)
    for i, what in enumerate(("A3", "G3")):
        note("vibraphone", 6.6 + i * 0.6, 0.9, what, 0.55)
    for i, what in enumerate(("E5", "G5", "B5", "D6", "F#6")):
        note("vibraphone", 8.9 + i * 0.45, 0.7, what, 0.55)
    note("vibraphone", 11.45, 1.6, ["D5", "F#5", "A5"], 0.7)
    note("upright bass", 11.45, 1.2, "D2", 0.85)
    # the chair: brighter, a step up with each round
    for i, (low, chord) in enumerate((("D2", ["F#4", "A4"]), ("D2", ["F#4", "A4"]), ("G1", ["G4", "B4"]), ("A1", ["E4", "A4"]),
                                      ("D2", ["F#4", "A4"]), ("B1", ["F#4", "B4"]), ("G1", ["G4", "B4"]), ("A1", ["E4", "C#5"]),
                                      ("D2", ["F#4", "A4"]))):
        at = 13.7 + i * 3 * beat
        note("upright bass", at, beat, low, 0.72)
        for k in (1, 2):
            note("accordion", at + k * beat, beat * 0.55, chord, 0.4)
    for at, what in ((17.8, "D5"), (18.25, "F#5"), (18.7, "A5"), (22.0, "E5"), (22.25, "G5"), (23.3, "F#5"), (23.55, "A5"),
                     (25.0, "B5"), (26.8, "C#6"), (28.7, "D6")):
        note("vibraphone", at, 0.9, what, 0.55)
    note("accordion", 28.0, 1.5, ["D4", "F#4", "A4"], 0.42)
    note("upright bass", 28.8, 0.8, "D2", 0.8)
    for instrument, notes in parts.items():
        b.play(instrument, notes)
    music = b.render(SECONDS)
    music = np.pad(music, ((0, max(0, int(SECONDS * RATE) - len(music))), (0, 0)))[: int(SECONDS * RATE)]
    clock = np.arange(len(music)) / RATE

    knocks = [("perc_swoosh", 0.55, 1.6, 0.0, -20), ("perc_swoosh", 0.8, 0.9, 4.1, -18), ("perc_swoosh", 0.7, 0.9, 8.8, -19),
              ("drum_tom_lo_soft", 0.9, 0.3, 11.38, -11), ("perc_snap", 1.0, 0.1, 11.2, -8), ("perc_bell", 2.9, 0.3, 11.2, -16),
              ("perc_bell2", 3.3, 0.3, 11.27, -17), ("perc_snap", 1.8, 0.05, 11.33, -12), ("perc_bell", 3.7, 0.25, 11.42, -19),
              ("perc_swoosh", 0.7, 0.8, 13.45, -18), ("perc_swoosh", 0.6, 1.2, 17.9, -19), ("perc_swoosh", 0.7, 0.6, 22.0, -20),
              ("perc_swoosh", 0.7, 0.6, 23.25, -20), ("perc_snap", 1.5, 0.05, 21.5, -16), ("perc_snap", 1.7, 0.05, 22.95, -16),
              ("perc_snap", 1.9, 0.05, 24.3, -16)]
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
        binary, track = work / "cat", work / "track.wav"
        subprocess.run(["g++", "-O3", "-march=native", "-ffast-math", "-std=c++20", str(HERE / "cat.cpp"), "-o", str(binary)],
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
                sheet.save(Path(tempfile.gettempdir()) / "v98-stills.jpg", quality=89)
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
