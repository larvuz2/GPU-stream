# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V121, "First, not forgotten": build `suitcase.cpp`, speak and caption it, play the score, and encode.

    /opt/moody-tools/bin/python moody/sprint/work/05-film-maker/v121/make.py --factory <dir> --reader <read_aloud.py>

27.6 s at 30 fps, 1080x1920. `suitcase.cpp` is our own cut-paper painter and takes a frame number; one process draws
each frame, as many at once as there are cores. The script is spoken once by the sprint's `read_aloud.py`
(`--reader`, on `claude/sprint-12-scout`), and each line is cut out by its word times and placed on the moment it
can be seen. The music and the sounds are recorded instruments and objects from the factory's `band.py`
(`--factory` names `moody/sprint/factory/tools` of the sprint's base branch). The captions are drawn with V25's
`pill`.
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
OUT = HERE.parent / "media" / "V121.mp4"
W, H, FPS, SECONDS, RATE = 1080, 1920, 30, 27.6, 48000
TOP = 258

# (spoken from, the words)
LINES = [
    (0.3, "A suitcase made an entrance."),
    (2.4, "Everyone else got a hug."),
    (4.1, "Who forgot this one?"),
    (6.3, "It tried its buckles."),
    (9.8, "Its tallest handle."),
    (13.0, "Then the lamps gave up."),
    (18.3, "Nobody had forgotten it."),
    (20.8, "It came first."),
    (22.6, "Ever had a bag land before you? Chat its wait into a cartoon."),
]
INVITE = ["Ever had a bag", "land before you?", "Chat its wait", "into a cartoon."]

# (shown from, shown until, rows)
CARDS = [
    (0.3, 2.2, ["A suitcase made", "an entrance."]),
    (2.4, 3.9, ["Everyone else", "got a hug."]),
    (4.1, 5.8, ["Who forgot", "this one?"]),
    (6.3, 8.4, ["It tried its buckles."]),
    (9.8, 11.8, ["Its tallest handle."]),
    (13.0, 15.0, ["Then the lamps", "gave up."]),
    (18.3, 20.4, ["Nobody had", "forgotten it."]),
    (20.8, 22.3, ["It came first."]),
    (22.6, 24.3, INVITE[:2]),
    (24.3, SECONDS, INVITE[2:]),  # the second half alone, so that the landed plane stays in sight
]
ADDRESS = 25.9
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
    """Write the sound: a plucked walk that stumbles with his arms, a cello for the sleeve, a waltz for spring, and the voice."""
    sys.path.insert(0, str(factory))
    import band

    beat = 60 / 96
    b = band.Band(bpm=96, seed=121)
    parts: dict[str, list] = {}

    def note(instrument: str, at: float, seconds: float, what, strength: float) -> None:
        parts.setdefault(instrument, []).append((at / beat, seconds / beat, what, strength))

    # the entrance, and its ta-da
    for i, what in enumerate(["C4", "E4", "G4"]):
        note("pizzicato", i * 0.22, 0.2, what, 0.55)
    note("muted trumpet", 1.15, 0.22, "G4", 0.5)
    note("muted trumpet", 1.38, 0.8, "C5", 0.55)
    # other people's welcomes
    for at, long, what in ((2.2, 0.6, "E4"), (2.8, 0.6, "G4"), (3.4, 0.8, "A4")):
        note("clarinet", at, long, what, 0.4)
    note("slow strings", 2.2, 2.2, ["F3", "A3", "C4"], 0.3)
    # who forgot this one, and two tries at being wanted
    for at, long, what in ((4.1, 0.6, "D3"), (4.8, 0.8, "A#2"), (5.7, 0.4, "A2")):
        note("bassoon", at, long, what, 0.45)
    for k in range(20):
        at = 5.8 + k * beat * 0.5
        if at < 12.4:
            note("upright bass" if k % 2 == 0 else "pizzicato", at, 0.25, ["C2", "E4", "G2", "G4", "A2", "E4", "G2", "D4"][k % 8], 0.45)
    for i, what in enumerate(["C4", "D4", "E4", "G4", "A4", "C5"]):
        note("vibraphone", 9.85 + i * 0.1, 0.5, what, 0.45)
    note("muted trumpet", 10.9, 0.6, "E5", 0.4)
    note("slow strings", 11.6, 1.7, ["E3", "G3", "C4"], 0.3)  # holds the hall between the last pose and the first lamp
    # a step down with every lamp
    for at, what in ((12.9, "A3"), (13.6, "F3"), (14.3, "D3"), (15.0, "A2")):
        note("cello", at, 0.9, what, 0.55)
    note("slow strings", 13.0, 4.4, ["D2", "A2"], 0.28)
    # the plane is down
    for at in (16.0, 16.5, 17.0):
        note("celesta", at, 0.4, "E5", 0.5)
        note("celesta", at + 0.16, 0.5, "B5", 0.45)
    # the door, and somebody running
    for k in range(14):
        note("pizzicato", 17.55 + k * 0.15, 0.14, ["C4", "E4", "G4", "C5"][k % 4], 0.4 + k * 0.025)
    # found
    note("strings", 19.6, 1.4, ["F3", "A3", "C4", "F4"], 0.55)
    note("strings", 21.0, 1.6, ["C3", "G3", "E4", "C5"], 0.5)
    for i in range(int((27.0 - 22.4) / beat)):
        low, chord = [("C2", ["E3", "G3"]), ("F2", ["A3", "C4"]), ("G2", ["B3", "D4"])][(i // 3) % 3]
        note("upright bass" if i % 3 == 0 else "nylon guitar", 22.4 + i * beat, beat, low if i % 3 == 0 else chord, 0.42)
    for at, long, what in ((22.5, 1.2, "E4"), (23.8, 1.2, "G4"), (25.1, 1.2, "A4"), (26.3, 1.2, "C5")):
        note("accordion", at, long, what, 0.32)
    for instrument, notes in parts.items():
        b.play(instrument, notes)
    music = b.render(SECONDS)
    music = np.pad(music, ((0, max(0, int(SECONDS * RATE) - len(music))), (0, 0)))[: int(SECONDS * RATE)]
    clock = np.arange(len(music)) / RATE

    # the flaps, hands round a bag, buckles, lamp switches, the door, feet, and the catch
    knocks = [("perc_swoosh", 0.9, 0.5, 0.0, -12), ("drum_tom_mid_soft", 1.0, 0.3, 1.0, -13),
              ("perc_swoosh", 1.1, 0.4, 5.5, -17), ("perc_swoosh", 1.1, 0.4, 8.8, -17),
              ("perc_snap", 0.9, 0.15, 6.95, -12), ("perc_snap", 1.0, 0.15, 7.45, -12), ("elec_blup", 1.5, 0.2, 10.6, -18),
              ("drum_bass_hard", 0.8, 0.5, 17.4, -8), ("perc_snap", 0.6, 0.3, 17.42, -12), 
              ("drum_tom_mid_soft", 0.8, 0.5, 19.6, -12)]
    knocks += [("perc_snap", 0.55, 0.12, at, -15) for at in (12.9, 13.6, 14.3, 15.0, 22.0, 22.45, 22.9, 23.35)]
    knocks += [("drum_tom_mid_soft", 1.9, 0.12, 17.9 + i * 0.262, -19) for i in range(6)]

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
    parser.add_argument("--sheet", type=Path, default=Path(tempfile.gettempdir()) / "v121-stills.jpg", help="where the stills go")
    args = parser.parse_args()
    cores = os.cpu_count() or 1
    with tempfile.TemporaryDirectory() as temporary:
        work = Path(temporary)
        binary, track = work / "suitcase", work / "track.wav"
        subprocess.run(["g++", "-O3", "-march=native", "-std=c++20", str(HERE / "suitcase.cpp"), "-o", str(binary)], check=True)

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
