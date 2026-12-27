# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V128, "It came back": build `sea.cpp`, speak and caption it, play the score, and encode.

    /opt/moody-tools/bin/python moody/sprint/work/05-film-maker/v128/make.py --factory <dir> --reader <read_aloud.py>

30 s at 30 fps, 1080x1920. `sea.cpp` is our own print painter and takes a frame number; one process draws each
frame, as many at once as there are cores. The script is spoken once by the sprint's `read_aloud.py` (`--reader`,
on `claude/sprint-12-scout`), and each line is cut out by its word times and placed on the moment it can be seen.
The music is the recorded instruments of the factory's `band.py` (`--factory` names `moody/sprint/factory/tools`
of the sprint's base branch) and the objects are Sonic Pi's recordings. The surf is filtered noise, since the field
recordings `band.py` offers could not be fetched from here. The captions are drawn with V25's `pill`.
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
from scipy.signal import butter, lfilter

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "media" / "V128.mp4"
W, H, FPS, SECONDS, RATE = 1080, 1920, 30, 30.0, 48000
TOP = 258

# (spoken from, the words)
LINES = [
    (0.45, "He sent for help."),
    (4.1, "It came back."),
    (9.3, "He threw it harder."),
    (13.9, "Much harder."),
    (18.9, "Then he gave up."),
    (22.0, "The sea did not."),
    (23.8, "What keeps coming back to you? Describe it in a chat, then watch your cartoon."),
]
INVITE = ["What keeps coming", "back to you?", "Describe it in a chat,", "then watch your cartoon."]

# (shown from, shown until, rows)
CARDS = [
    (0.45, 2.6, ["He sent for help."]),
    (4.1, 6.0, ["It came back."]),
    (9.3, 11.4, ["He threw it harder."]),
    (13.9, 15.6, ["Much harder."]),
    (18.9, 20.9, ["Then he gave up."]),
    (22.0, 23.7, ["The sea did not."]),
    (23.8, 25.9, INVITE[:2]),
    (25.9, SECONDS, INVITE[2:]),
]
ADDRESS = 27.0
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
    """Write the sound: the surf, a shanty that hurries with the throws, a chime per bottle back, a waltz under sail."""
    sys.path.insert(0, str(factory))
    import band

    beat = 60 / 112
    b = band.Band(bpm=112, seed=128)
    parts: dict[str, list] = {}

    def note(instrument: str, at: float, seconds: float, what, strength: float) -> None:
        parts.setdefault(instrument, []).append((at / beat, seconds / beat, what, strength))

    # the first throw and his pride
    for i, what in enumerate(["D4", "F#4", "A4", "D5"]):
        note("pizzicato", 0.02 + i * 0.11, 0.12, what, 0.6)
    for at, what in ((2.0, "A4"), (2.3, "F#4"), (2.6, "A4"), (2.9, "D5")):
        note("clarinet", at, 0.28, what, 0.42)
    # it is back
    for at, what in ((4.0, "A3"), (4.4, "G#3")):
        note("bassoon", at, 0.4, what, 0.5)
    # the run-up and the second, and the flurry, each bar quicker
    for i in range(8):
        note("pizzicato", 5.5 + i * 0.13, 0.12, ["D3", "E3", "F#3", "G3", "A3", "B3", "C#4", "D4"][i], 0.5)
    at, step = 9.0, beat
    while at < 13.8:
        note("upright bass", at, 0.2, "D2", 0.55)
        note("nylon guitar", at + step / 2, 0.14, ["F#3", "A3", "D4"], 0.45)
        at, step = at + step, max(0.26, step * 0.93)
    # round and round, and up it goes
    for i in range(18):
        note("clarinet", 13.85 + i * 0.095, 0.1, ["D4", "E4", "F#4", "G4", "A4", "B4"][i % 6], 0.35 + i * 0.012)
    note("flute", 15.6, 1.2, "A5", 0.3)
    # given up
    note("slow strings", 18.4, 2.8, ["B2", "F#3", "D4"], 0.33)
    for at, long, what in ((18.6, 0.8, "B3"), (19.4, 0.8, "A3"), (20.2, 1.0, "F#3")):
        note("cello", at, long, what, 0.45)
    # it floats
    for i, what in enumerate(["D3", "A3", "D4", "F#4", "A4", "D5", "F#5", "A5"]):
        note("harp", 21.2 + i * 0.14, 0.9, what, 0.35 + i * 0.03)
    note("slow strings", 21.6, 2.4, ["D3", "A3", "F#4"], 0.36)
    # under sail: a waltz
    for i in range(int((29.6 - 23.2) / beat)):
        low, chord = [("D2", ["F#3", "A3"]), ("G2", ["B3", "D4"]), ("A2", ["C#4", "E4"]), ("D2", ["F#3", "A3"])][(i // 3) % 4]
        note("upright bass" if i % 3 == 0 else "nylon guitar", 23.2 + i * beat, beat, low if i % 3 == 0 else chord, 0.45)
    for at, long, what in ((23.2, 0.9, "A4"), (24.2, 0.5, "F#4"), (24.8, 1.4, "D5"), (26.4, 0.9, "B4"), (27.4, 0.5, "C#5"), (28.0, 1.8, "D5")):
        note("accordion", at, long, what, 0.34)
    # each bottle back rings, a step higher as the heap grows
    scale = ["D5", "E5", "F#5", "A5", "B5", "D6"]
    for i, at in enumerate((3.7, 8.3, 9.9, 10.8, 11.5, 12.1, 12.7, 13.2, 13.6, 14.0, 14.5, 15.1)):
        note("celesta", at, 0.2, scale[min(5, i // 2)], 0.55)
    for i in range(20):
        note("marimba", 17.7 + i * 0.145, 0.15, scale[(i * 5) % 6], 0.35)
    for instrument, notes in parts.items():
        b.play(instrument, notes)
    length = int(SECONDS * RATE)
    music = b.render(SECONDS)
    music = np.pad(music, ((0, max(0, length - len(music))), (0, 0)))[:length]
    clock = np.arange(len(music)) / RATE

    # the surf: low-passed noise that swells and draws back every few seconds
    noise = np.random.default_rng(128).standard_normal((length, 2))
    surf = lfilter(*butter(2, [180, 1900], "bandpass", fs=RATE), noise, axis=0)
    surf *= (0.35 + 0.65 * (0.5 + 0.5 * np.sin(clock * 2 * np.pi / 3.7)) ** 2)[:, None]
    music += surf / np.abs(surf).max() * 0.07

    knocks = [("perc_swoosh", 1.2, 0.4, at - 0.1, -13) for at in (0.45, 6.5, 9.3, 10.7, 11.9, 12.9, 15.6)]
    knocks += [("perc_swash", 0.8, 0.8, 1.75, -12), ("perc_swash", 1.3, 0.4, 7.7, -18), ("perc_swash", 0.6, 1.2, 21.2, -13)]
    knocks += [("perc_snap", 0.9, 0.15, at, -16) for at in (2.35, 2.62, 2.88, 3.15)]
    knocks += [("elec_ping", 1.5, 0.25, 3.7, -15), ("elec_ping", 2.0, 0.12, 5.1, -22), ("drum_tom_mid_soft", 1.6, 0.2, 3.72, -13)]
    knocks += [("drum_cowbell", 0.8, 0.35, 17.3, -12), ("drum_tom_lo_hard", 1.0, 0.4, 17.3, -9)]
    knocks += [("elec_blup", 1.4, 0.2, at, -19) for at in (17.7, 18.0, 18.3, 18.6, 19.0, 19.5, 20.2)]
    knocks += [("perc_swoosh", 0.7, 0.6, 23.1, -14), ("perc_door", 1.5, 0.2, 22.95, -18), ("perc_snap", 0.7, 0.15, 22.05, -18)]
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
    parser.add_argument("--sheet", type=Path, default=Path(tempfile.gettempdir()) / "v128-stills.jpg", help="where the stills go")
    args = parser.parse_args()
    cores = os.cpu_count() or 1
    with tempfile.TemporaryDirectory() as temporary:
        work = Path(temporary)
        binary, track = work / "sea", work / "track.wav"
        subprocess.run(["g++", "-O3", "-march=native", "-std=c++20", str(HERE / "sea.cpp"), "-o", str(binary)], check=True)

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
