# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V118, "The plant that leaned the wrong way": build `room.cpp`, speak and caption it, play the score, and encode.

    /opt/moody-tools/bin/python moody/sprint/work/05-film-maker/v118/make.py --factory <dir> --reader <read_aloud.py>

30 s at 30 fps, 1080x1920. `room.cpp` takes a frame number; one process draws each frame, as many at once as there
are cores. The script is spoken once by the sprint's `read_aloud.py` (`--reader`, on `claude/sprint-12-scout`), and
each line is placed on the moment it can be seen. The music is the recorded instruments of the factory's `band.py`
(`--factory` names `moody/sprint/factory/tools` of the sprint's base branch), the objects are Sonic Pi's recordings.
The evening tune is played badly on purpose, with wrong notes and a late hand, and played true once the plant is
beside him. The captions are drawn with V25's `pill`.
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
OUT = HERE.parent / "media" / "V118.mp4"
W, H, FPS, SECONDS, RATE = 1080, 1920, 30, 30.0, 48000
TOP = 258

# (spoken from, the words)
LINES = [
    (0.3, "He turned it to the light."),
    (2.5, "It turned right back."),
    (5.6, "Every evening, a little further."),
    (10.6, "So out it went."),
    (16.0, "That night he played. Badly, as ever."),
    (22.3, "It was never the dark it wanted."),
    (24.8, "Who do you end up beside? Describe them in a chat, for a short cartoon."),
]

# (shown from, shown until, rows)
CARDS = [
    (0.3, 2.3, ["He turned it to the light."]),
    (2.5, 4.6, ["It turned right back."]),
    (5.6, 8.1, ["Every evening,", "a little further."]),
    (10.6, 12.4, ["So out it went."]),
    (16.0, 17.6, ["That night he played."]),
    (17.6, 19.4, ["Badly, as ever."]),
    (22.3, 24.6, ["It was never", "the dark it wanted."]),
    (24.8, 26.8, ["Who do you", "end up beside?"]),
    (26.8, SECONDS, ["Describe them in a chat,", "for a short cartoon."]),
]
ADDRESS = 27.8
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
    """Write the sound: the turns and the days, his bad playing, the glass, and the tune come right."""
    sys.path.insert(0, str(factory))
    import band

    beat = 60 / 96
    b = band.Band(bpm=96, seed=118)
    parts: dict[str, list] = {}

    def note(instrument: str, at: float, seconds: float, what, strength: float) -> None:
        parts.setdefault(instrument, []).append((at / beat, seconds / beat, what, strength))

    # the turn to the light, and the swing back behind him
    for i, what in enumerate(["D4", "F#4", "A4", "D5", "F#5"]):
        note("pizzicato", 0.25 + i * 0.28, 0.15, what, 0.5)
    for i, what in enumerate(["A4", "G4", "F#4", "E4", "F#4", "A4"]):
        note("clarinet", 2.5 + i * 0.24, 0.22, what, 0.42)
    note("bassoon", 4.1, 0.5, "A2", 0.45)
    note("slow strings", 0.0, 5.6, ["D3", "A3", "F#4"], 0.24)
    # three days, each a step higher
    for day, (morning, evening) in enumerate(((5.4, 6.2), (7.05, 7.7), (8.45, 9.2))):
        for i, what in enumerate(["D4", "F#4", "A4"]):
            note("pizzicato", morning + i * 0.13, 0.12, what, 0.45)
        for i, what in enumerate([["A4", "B4"], ["B4", "C#5"], ["C#5", "E5"]][day]):
            note("clarinet", evening + i * 0.25, 0.3, what, 0.4 + day * 0.05)
    # out it goes
    for i, what in enumerate(["D3", "C#3", "B2", "A2"]):
        note("upright bass", 11.3 + i * 0.5, 0.3, what, 0.5)
    note("slow strings", 12.6, 3.2, ["D3", "A3", "F#4"], 0.3)
    # he plays, badly: wrong neighbors, a hand that drags, chords that do not fit
    tune = ["D4", "F#4", "A4", "G#4", "F#4", "E4", "A#4", "A4", "D4", "F4", "A4", "B4", "C5", "A4", "G4", "F#4"]
    late = [0, 0.05, -0.02, 0.12, 0.02, -0.04, 0.09, 0.0]
    for i, what in enumerate(tune):
        note("accordion", 16.3 + i * 0.36 + late[i % 8], 0.32 + late[i % 8] / 2, what, 0.55)
    for i in range(7):
        note("accordion", 16.3 + i * 0.9, 0.5, [["D3", "A3"], ["G3", "B3"], ["A3", "C4"], ["D3", "G#3"]][i % 4], 0.3)
    # the glass
    for i, what in enumerate(["D4", "A4", "D5", "F#5", "A5", "D6"]):
        note("harp", 21.0 + i * 0.2, 1.0, what, 0.35 + i * 0.03)
    note("slow strings", 20.9, 3.6, ["B2", "F#3", "D4"], 0.34)
    # beside him, and the same tune comes out right
    for i, what in enumerate(["D4", "F#4", "A4", "D5", "B4", "A4", "F#4", "G4", "E4", "D4"]):
        note("accordion", 26.7 + i * 0.32, 0.32 if i < 9 else 0.9, what, 0.38)
    note("slow strings", 24.4, 5.4, ["D3", "A3", "F#4"], 0.3)
    for i in range(5):
        note("upright bass", 26.7 + i * beat, 0.3, ["D2", "A2"][i % 2], 0.4)
    for instrument, notes in parts.items():
        b.play(instrument, notes)
    length = int(SECONDS * RATE)
    music = b.render(SECONDS)
    music = np.pad(music, ((0, max(0, length - len(music))), (0, 0)))[:length]
    clock = np.arange(len(music)) / RATE

    knocks = [("perc_swoosh", 0.55, 0.7, at, -20) for at in (0.3, 2.6, 5.4, 6.2, 7.05, 7.7, 8.45, 9.1)]
    knocks += [("drum_tom_mid_soft", 1.4, 0.2, at, -18) for at in (1.7, 11.7, 13.0, 26.0)]
    knocks += [("perc_snap", 0.8, 0.15, at, -17) for at in (14.0, 14.25, 14.5)]
    knocks += [("elec_blup", 1.1, 0.2, at, -20) for at in (20.3, 20.6, 20.85, 21.1, 21.3, 21.5, 21.75)]
    knocks += [("perc_door", 1.6, 0.4, 10.95, -20), ("perc_door", 1.2, 0.5, 13.65, -18), ("perc_door", 1.6, 0.4, 24.45, -20), ("elec_ping", 1.5, 0.3, 26.9, -22)]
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
    parser.add_argument("--sheet", type=Path, default=Path(tempfile.gettempdir()) / "v118-stills.jpg", help="where the stills go")
    args = parser.parse_args()
    cores = os.cpu_count() or 1
    with tempfile.TemporaryDirectory() as temporary:
        work = Path(temporary)
        binary, track = work / "room", work / "track.wav"
        subprocess.run(["g++", "-O3", "-march=native", "-std=c++20", str(HERE / "room.cpp"), "-o", str(binary)], check=True)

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
