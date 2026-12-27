# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V129, "The wall": build `wall.cpp`, speak and caption it, play the score, and encode.

    /opt/moody-tools/bin/python moody/sprint/work/05-film-maker/v129/make.py --factory <dir> --reader <read_aloud.py>

28.8 s at 30 fps, 1080x1920. `wall.cpp` is our own cut-paper painter and takes a frame number; one process draws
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
OUT = HERE.parent / "media" / "V129.mp4"
W, H, FPS, SECONDS, RATE = 1080, 1920, 30, 28.8, 48000
TOP = 258

# (spoken from, the words)
LINES = [
    (0.4, "One leaf was one too many."),
    (3.9, "So he built a wall."),
    (9.6, "He built it higher."),
    (13.4, "And higher."),
    (19.7, "Then he went home."),
    (23.7, "Had a silly feud? Type yours into a chat, then play your cartoon."),
]
INVITE = ["Had a silly feud?", "Type yours into a chat,", "then play", "your cartoon."]

# (shown from, shown until, rows)
CARDS = [
    (0.4, 2.6, ["One leaf was", "one too many."]),
    (3.9, 5.8, ["So he built a wall."]),
    (9.6, 11.6, ["He built it higher."]),
    (13.4, 15.0, ["And higher."]),
    (19.7, 21.9, ["Then he went home."]),
    (23.7, 26.0, INVITE[:2]),
    (26.0, SECONDS, INVITE[2:]),
]
ADDRESS = 26.9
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
    """Write the sound: a clipped march that climbs with the wall, a hush for home, a waltz for the pears, and the voice."""
    sys.path.insert(0, str(factory))
    import band

    beat = 60 / 108
    b = band.Band(bpm=108, seed=129)
    parts: dict[str, list] = {}

    def note(instrument: str, at: float, seconds: float, what, strength: float) -> None:
        parts.setdefault(instrument, []).append((at / beat, seconds / beat, what, strength))

    # the leaf coming down, and his eye
    for i, what in enumerate(["G5", "E5", "C5", "A4"]):
        note("vibraphone", 0.05 + i * 0.24, 0.4, what, 0.4)
    for at in (1.2, 1.5, 1.8):
        note("pizzicato", at, 0.12, "F#4", 0.55)
    note("clarinet", 2.6, 0.5, "C4", 0.4)
    note("clarinet", 3.2, 0.6, "E4", 0.4)
    # the march of the building, a step up every few bars
    at, k = 4.4, 0
    while at < 15.2:
        stage = min(3, int((at - 4.4) / 2.7))
        low, high = [(["C2", "G2"], "E4"), (["D2", "A2"], "F#4"), (["E2", "B2"], "G#4"), (["F2", "C3"], "A4")][stage]
        note("upright bass", at, 0.25, low[k % 2], 0.55)
        note("pizzicato", at + beat / 2, 0.14, high, 0.45)
        at, k = at + beat, k + 1
    for at, long, what in ((5.2, 1.6, "C3"), (7.0, 2.4, "D3"), (9.5, 2.8, "E3"), (12.4, 2.8, "G3")):
        note("bassoon", at, long, what, 0.38)
    note("slow strings", 9.5, 5.8, ["C3", "G3"], 0.3)
    # the one that got through, and the door
    for at, what in ((15.4, "B4"), (15.75, "A#4"), (16.1, "A4")):
        note("muted trumpet", at, 0.3, what, 0.4)
    for i in range(10):
        note("pizzicato", 16.9 + i * 0.16, 0.14, ["C3", "D3", "E3", "G3"][i % 4], 0.4 + i * 0.02)
    note("muted trumpet", 18.6, 0.2, "G4", 0.5)
    note("muted trumpet", 18.82, 0.7, "C5", 0.55)
    # home is not there
    note("slow strings", 20.3, 2.2, ["D3", "A3", "F4"], 0.35)
    note("cello", 20.6, 1.6, "A2", 0.45)
    # the pears
    for i in range(int((28.3 - 23.2) / beat)):
        low, chord = [("C2", ["E3", "G3"]), ("F2", ["A3", "C4"]), ("G2", ["B3", "D4"])][(i // 3) % 3]
        note("upright bass" if i % 3 == 0 else "nylon guitar", 23.2 + i * beat, beat, low if i % 3 == 0 else chord, 0.42)
    for at, long, what in ((23.3, 1.2, "E4"), (24.6, 1.2, "G4"), (25.9, 1.2, "A4"), (27.2, 1.4, "C5")):
        note("accordion", at, long, what, 0.32)
    for instrument, notes in parts.items():
        b.play(instrument, notes)
    music = b.render(SECONDS)
    music = np.pad(music, ((0, max(0, int(SECONDS * RATE) - len(music))), (0, 0)))[: int(SECONDS * RATE)]
    clock = np.arange(len(music)) / RATE

    knocks = [("perc_swoosh", 1.3, 0.3, 0.0, -18), ("drum_tom_mid_soft", 1.0, 0.3, 5.3, -13)]
    knocks += [("drum_tom_mid_soft", 1.3, 0.14, at, -17) for at in
               (5.9, 6.45, 7.0, 7.45, 7.9, 8.35, 8.8, 9.25, 9.7, 10.1, 10.5, 10.9, 11.3, 11.7, 12.1, 12.45, 12.8, 13.1,
                13.4, 13.7, 14.0, 14.3, 14.6, 14.9)]
    knocks += [("perc_swoosh", 1.2, 0.4, at, -19) for at in (6.1, 8.4, 10.0, 11.7, 13.3)]
    knocks += [("drum_bass_hard", 0.9, 0.5, 18.5, -9), ("perc_snap", 0.8, 0.15, 18.75, -13), ("perc_snap", 0.8, 0.15, 19.05, -13)]
    knocks += [("drum_tom_mid_soft", 1.7, 0.15, at, -9) for at in (22.4, 22.62, 22.84)]
    knocks += [("perc_swoosh", 0.8, 0.5, 22.9, -18), ("elec_blup", 1.3, 0.2, 25.0, -19), ("elec_blup", 1.6, 0.2, 26.6, -19)]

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
    parser.add_argument("--sheet", type=Path, default=Path(tempfile.gettempdir()) / "v129-stills.jpg", help="where the stills go")
    args = parser.parse_args()
    cores = os.cpu_count() or 1
    with tempfile.TemporaryDirectory() as temporary:
        work = Path(temporary)
        binary, track = work / "wall", work / "track.wav"
        subprocess.run(["g++", "-O3", "-march=native", "-std=c++20", str(HERE / "wall.cpp"), "-o", str(binary)], check=True)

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
