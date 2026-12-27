# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V124, "They are the glue": build `pads.cpp`, speak and caption it, play the score, and encode.

    /opt/moody-tools/bin/python moody/sprint/work/05-film-maker/v124/make.py --factory <dir> --reader <read_aloud.py>

27.5 s at 30 fps, 1080x1920, on the plan of V110's script: one process of `pads.cpp` per frame, the script spoken once
by the sprint's `read_aloud.py` and placed line by line, recorded instruments from the factory's `band.py`, and V25's
`pill` for the captions. The band plays a circus two-step that climbs while the two pull and rests while the child turns.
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
OUT = HERE.parent / "media" / "V124.mp4"
W, H, FPS, SECONDS, RATE = 1080, 1920, 30, 27.5, 48000
TOP = 258

# (spoken from, the words)
LINES = [
    (0.2, "Two strong people, two notepads, and no glue."),
    (3.4, "So what holds them?"),
    (5.0, "Inside, the pages take turns."),
    (7.6, "Your pull presses the pages together, and every page adds friction."),
    (12.4, "So the harder they pull, the tighter it holds."),
    (15.4, "They are the glue."),
    (17.5, "A child just turned the pages out, one by one."),
    (21.8, "What do you both grab? Describe that tug in a chat; cartoon rivals act it out."),
]

# (shown from, shown until, rows)
CARDS = [
    (0.2, 3.2, ["Two strong people,", "two notepads, and no glue."]),
    (3.4, 4.9, ["So what holds them?"]),
    (5.0, 7.4, ["Inside,", "the pages take turns."]),
    (7.6, 9.8, ["Your pull presses", "the pages together,"]),
    (9.8, 12.2, ["and every page", "adds friction."]),
    (12.4, 15.2, ["So the harder they pull,", "the tighter it holds."]),
    (15.4, 17.2, ["They are the glue."]),
    (17.5, 21.5, ["A child just turned", "the pages out, one by one."]),
    (21.8, 23.4, ["What do you both grab?"]),
    (23.4, SECONDS, ["Describe that tug in a chat;", "cartoon rivals act it out."]),
]
ADDRESS = 24.6
"""When moody.tools comes on, under the second half of the invitation."""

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
                v25.pill(draw, text, TOP + 100 * row - pop, 54, "#fffaf0", (22, 24, 44, 228))
        up = rows
    if t >= ADDRESS:
        pop = int(20 * max(0.0, 1 - (t - ADDRESS) / 0.2))
        v25.pill(draw, "Open moody.tools", TOP + 212 - pop, 62, "#12101a", (255, 209, 102, 255))
    return layer


def score(path: Path, work: Path, factory: Path, reader: Path) -> None:
    """Write the sound: a two-step that climbs with the pulling, a hush for the turning pages, and the two-step again."""
    sys.path.insert(0, str(factory))
    import band

    beat = 60 / 112
    b = band.Band(bpm=112, seed=124)
    parts: dict[str, list] = {}

    def note(instrument: str, at: float, seconds: float, what, strength: float) -> None:
        parts.setdefault(instrument, []).append((at / beat, seconds / beat, what, strength))

    def step(start: float, stop: float, lift: int, strength: float) -> None:
        for i in range(int((stop - start) / beat)):
            when = start + i * beat
            note("upright bass", when, 0.3, ["D2", "A2", "E2", "A2"][(i + lift) % 4], strength)
            note("pizzicato", when + beat / 2, 0.15, ["F#4", "E4", "G4", "E4"][(i + lift) % 4], strength * 0.8)

    step(0.0, 4.6, 0, 0.45)
    for i, what in enumerate(["D4", "F#4", "A4", "D5", "A4", "F#4", "E4", "A4"]):
        note("clarinet", 0.1 + i * beat, beat * 0.8, what, 0.36)
    for i, what in enumerate(["D4", "F#4", "A4", "D5", "F#5"]):
        note("harp", 4.9 + i * 0.1, 1.0, what, 0.45)
    note("slow strings", 5.0, 7.4, ["D3", "A3", "F#4"], 0.28)
    for i in range(9):
        note("pizzicato", 5.05 + i * 0.25 + 0.18, 0.12, "D4" if i % 2 == 0 else "A4", 0.4)
    for i in range(11):
        note("pizzicato", 10.0 + i * 0.18, 0.12, ["D4", "E4", "F#4", "G4", "A4", "B4", "C#5", "D5", "E5", "F#5", "G5"][i], 0.45)
    step(12.3, 15.3, 0, 0.55)
    for i, what in enumerate(["D3", "E3", "F#3", "G3", "A3"]):
        note("bassoon", 12.3 + i * 0.6, 0.55, what, 0.34 + i * 0.03)
    note("bassoon", 15.4, 1.2, "D2", 0.4)
    for i in range(10):
        note("celesta", 18.05 + i * 0.31 + 0.2, 0.5, ["D5", "E5", "F#5", "A5", "B5"][i % 5], 0.3)
    note("slow strings", 17.4, 4.4, ["G2", "D3", "B3"], 0.26)
    step(22.0, SECONDS - 0.4, 0, 0.48)
    for i, what in enumerate(["D4", "F#4", "A4", "D5", "B4", "A4", "F#4", "A4", "D5"]):
        note("clarinet", 22.0 + i * beat, beat * 0.8, what, 0.34)
    for instrument, notes in parts.items():
        b.play(instrument, notes)
    length = int(SECONDS * RATE)
    music = b.render(SECONDS)
    music = np.pad(music, ((0, max(0, length - len(music))), (0, 0)))[:length]
    clock = np.arange(len(music)) / RATE

    knocks = [("perc_swoosh", 0.6, 1.0, at, -18) for at in (0.02, 4.85, 12.2, 22.1)]
    knocks += [("perc_swoosh", 2.6, 0.16, 5.05 + i * 0.25 + 0.08, -19) for i in range(9)]
    knocks += [("perc_swoosh", 2.3, 0.18, 18.05 + i * 0.31, -19) for i in range(10)]
    knocks += [("drum_tom_mid_soft", 1.2, 0.2, at, -16) for at in (17.15, 17.22)]
    knocks += [("elec_blup", 0.8, 0.3, 16.0, -20), ("perc_snap", 0.8, 0.15, 21.25, -18), ("elec_ping", 1.5, 0.3, 24.6, -22)]
    for name, pitch, long, at, gain in knocks:
        band.place(music, band.hit(name, pitch, long), at, gain)

    (work / "script.txt").write_text("\n\n".join(words for _, words in LINES) + "\n", encoding="utf-8")
    subprocess.run([sys.executable, str(reader), "script.txt", "--out", "voice", "--speed", "1.1"], cwd=work, check=True,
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
    parser.add_argument("--sheet", type=Path, default=Path(tempfile.gettempdir()) / "v124-stills.jpg", help="where the stills go")
    args = parser.parse_args()
    cores = os.cpu_count() or 1
    with tempfile.TemporaryDirectory() as temporary:
        work = Path(temporary)
        binary, track = work / "pads", work / "track.wav"
        subprocess.run(["g++", "-O3", "-march=native", "-std=c++20", str(HERE / "pads.cpp"), "-o", str(binary)], check=True)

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
