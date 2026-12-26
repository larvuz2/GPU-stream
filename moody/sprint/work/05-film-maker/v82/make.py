# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V82, "The cloud that ran after a man": build `cloud.cpp`, speak and caption it, play the score, and encode.

    /opt/moody-tools/bin/python moody/sprint/work/05-film-maker/v82/make.py --factory <dir> [--stills 0,4,8]

29.4 s at 30 fps, 1080x1920. `cloud.cpp` is our own painter and takes a frame number; one process draws each frame,
as many at once as there are cores. Each spoken line is its own run of the sprint's `say.py`, placed on the moment
it can be seen. The music is recorded instruments and the knocks are recorded objects, both from the factory's
`band.py` (`--factory` names `moody/sprint/factory/tools` of the sprint's base branch, whose `setup.sh` installs
them); only the rain and the fire are made from noise. The captions are drawn with V25's `pill`. `--stills` writes
`v82-stills.jpg` of those moments into the temporary directory instead of the film.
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
OUT = HERE.parent / "media" / "V82.mp4"
SAY = HERE.parents[2] / "tools" / "say.py"
W, H, FPS, SECONDS, RATE = 1080, 1920, 30, 29.4, 48000
LOW, UNDER, HIGH = 1370, 1440, 290  # UNDER keeps his portrait in the window uncovered

# (spoken from, the words, captions as (text, top), shown until)
LINES = [
    (0.15, "This little cloud has picked one man.", [("This little cloud", LOW), ("has picked one man.", LOW + 100)], 2.4),
    (2.55, "He runs. It runs.", [("He runs. It runs.", LOW)], 4.15),
    (6.75, "It found him.", [("It found him.", LOW)], 8.15),
    (8.45, "He slams the door.", [("He slams the door.", LOW)], 9.85),
    (10.05, "It takes the chimney.", [("It takes the chimney.", LOW)], 11.55),
    (13.0, "It will not give up.", [("It will not give up.", LOW)], 14.6),
    (14.75, "It drags him by the coat.", [("It drags him by the coat.", LOW)], 16.55),
    (17.9, "Oh. That's his roof.", [("Oh. That's his roof.", UNDER)], 19.9),
    (20.85, "It wasn't chasing him.", [("It wasn't chasing him.", UNDER)], 22.2),
    (22.3, "It was fetching him.", [("It was fetching him.", UNDER)], 23.75),
    (24.1, "Chat a cartoon where the thing chasing you", [("Chat a cartoon where", HIGH), ("the thing chasing you", HIGH + 100)], SECONDS),
    (26.4, "is really helping.", [("is really helping.", HIGH + 200)], SECONDS),
    (27.8, "Moody dot tools.", [("Open moody.tools", HIGH + 310)], SECONDS),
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
    """Write the sound: the band on the picture's moments, rain and fire, recorded knocks, and the voice over them."""
    sys.path.insert(0, str(factory))
    import band

    beat = 60 / 105  # one beat is two of his steps
    b = band.Band(bpm=105, seed=82)
    parts: dict[str, list] = {}

    def note(instrument: str, at: float, seconds: float, what, strength: float) -> None:
        parts.setdefault(instrument, []).append((at / beat, seconds / beat, what, strength))

    # the chase and the hiding place: a trot, then tiptoe
    for i in range(14):
        at = i * beat / 2
        note("pizzicato", at, 0.18, ("D3", "A3", "F3", "A3")[i % 4], 0.7)
        if i % 4 == 0:
            note("bassoon", at, 0.3, "D2" if i % 8 == 0 else "A1", 0.7)
    for at, what in ((0.2, "A4"), (0.5, "D5"), (0.8, "F5"), (1.1, "E5"), (1.4, "D5"), (2.0, "A4"), (2.3, "C#5"), (2.6, "E5"),
                     (2.9, "G5"), (3.2, "F5"), (3.5, "E5")):
        note("clarinet", at, 0.26, what, 0.55)
    for i, what in enumerate(("D3", "E3", "F3", "F#3")):
        note("pizzicato", 4.5 + i * 0.6, 0.25, what, 0.5)
    note("muted trumpet", 6.55, 0.5, ["G4", "C#5"], 0.8)  # found
    for i in range(6):
        note("xylophone", 7.0 + i * 0.19, 0.12, ("A5", "G#5")[i % 2], 0.5)
    # the door, the chimney, the soot
    note("contrabass", 8.95, 0.5, "D2", 0.95)
    for i, what in enumerate(("D4", "F4", "A4", "D5", "F5")):
        note("flute", 9.75 + i * 0.15, 0.15, what, 0.55)
    for i, what in enumerate(("A5", "F5", "D5", "A4", "F4", "D4", "A3")):
        note("flute", 10.95 + i * 0.075, 0.09, what, 0.6)
    note("clarinet", 11.8, 0.9, "F4", 0.3)
    note("muted trumpet", 12.6, 0.3, ["F#3", "C4"], 0.9)
    for i, what in enumerate(("D4", "D4", "E4", "F4", "A4", "D5")):
        note("oboe", 13.1 + i * 0.22, 0.2, what, 0.55)
    # hauled back by the coat, then he turns
    for i in range(5):
        note("cello", 14.6 + i * beat * 0.9, 0.4, "D3" if i % 2 == 0 else "A2", 0.75)
        note("pizzicato", 14.85 + i * beat * 0.9, 0.2, "A3", 0.55)
    note("strings", 16.15, 2.6, ["D3", "A3", "D#4"], 0.5)
    note("tremolo strings", 17.4, 1.4, ["D4", "F4", "A#4"], 0.55)
    note("timpani", 18.8, 0.9, "D2", 0.9)
    # the cloud at work
    for i, what in enumerate(("D3", "A3", "D4", "F#4", "A4", "D5", "F#5", "A5")):
        note("harp", 19.7 + i * 0.13, 0.9, what, 0.5 + 0.04 * i)
    for at, chord, low in ((20.3, ["D3", "F#4", "A4"], "D2"), (21.45, ["B2", "D4", "G4"], "G1"), (22.6, ["C#3", "E4", "A4"], "A1")):
        note("slow strings", at, 1.25, chord, 0.55)
        note("upright bass", at, 1.0, low, 0.75)
    for at, what in ((20.3, "A4"), (20.9, "D5"), (21.45, "B4"), (22.0, "D5"), (22.6, "E5"), (23.15, "C#5")):
        note("french horn", at, 0.6, what, 0.45)
    # home again
    for bar, (low, chord) in enumerate((("D2", ["F#3", "A3", "D4"]), ("B1", ["F#3", "B3", "D4"]), ("G1", ["G3", "B3", "D4"]),
                                        ("A1", ["E3", "A3", "C#4"]), ("D2", ["F#3", "A3", "D4"]))):
        at = 23.75 + bar * 2 * beat
        note("upright bass", at, 1.0, low, 0.65)
        for late in (0, beat):
            note("nylon guitar", at + late, 0.45, chord, 0.4)
    tune = ("F#5", "A5", "D5", "F#5", "B5", "F#5", "G5", "B5", "A5", "D6")
    for i, what in enumerate(tune):
        note("celesta" if i < 4 else "flute", 23.8 + i * beat, beat * 0.9, what, 0.42)
    for instrument, notes in parts.items():
        b.play(instrument, notes, gain=-2.0 if instrument in ("strings", "slow strings") else 0.0)
    music = b.render(SECONDS)
    music = np.pad(music, ((0, max(0, int(SECONDS * RATE) - len(music))), (0, 0)))[: int(SECONDS * RATE)]

    for i in range(13):  # his steps
        band.place(music, band.hit("drum_tom_mid_soft", 2.0 if i % 2 else 1.8, 0.14), 0.02 + i * beat / 2, -23)
    for name, pitch, long, at, gain in (
            ("drum_tom_lo_soft", 0.8, None, 8.94, -9), ("perc_snap", 1.0, 0.1, 8.96, -16), ("drum_tom_mid_soft", 1.4, 0.4, 9.28, -13),
            ("perc_swoosh", 1.4, 0.5, 9.75, -20), ("perc_swoosh", 0.9, 0.7, 12.55, -15), ("drum_tom_lo_soft", 1.1, 0.5, 12.6, -13),
            ("drum_tom_hi_soft", 1.8, 0.2, 13.15, -18), ("perc_bell", 1.5, 1.0, 19.1, -22), ("perc_swoosh", 1.2, 0.5, 2.75, -20), ("drum_tom_lo_soft", 1.3, 0.3, 3.5, -12), ("perc_bell2", 1.6, 1.2, 27.75, -23),
    ):
        band.place(music, band.hit(name, pitch, long), at, gain)

    clock = np.arange(len(music)) / RATE
    noise = np.random.default_rng(82)
    hz = np.fft.rfftfreq(len(music), 1 / RATE)

    def hiss(low: float, high: float) -> np.ndarray:
        shape = 1 / (1 + (low / (hz + 1)) ** 4) / (1 + (hz / high) ** 4)
        sound = np.stack([np.fft.irfft(np.fft.rfft(noise.standard_normal(len(music))) * shape, len(music)) for _ in range(2)], axis=1)
        return sound / np.abs(sound).max()

    rain = np.interp(clock, (0, 8, 9, 12.5, 14.6, 19.6, 20.6, 22.8, 24.0, 26.5, 27.5, SECONDS),
                     (0.02, 0.02, 0.008, 0.008, 0.012, 0.006, 0.17, 0.17, 0.0, 0.0, 0.02, 0.02))
    music += hiss(1400, 7000) * rain[:, None]
    fire = np.interp(clock, (18.7, 18.9, 20.8, 22.4), (0, 1, 1, 0), left=0, right=0)
    music += hiss(120, 600) * (fire * 0.10)[:, None]
    for at in np.sort(noise.uniform(18.85, 21.6, 70)):
        band.place(music, band.hit("perc_snap", noise.uniform(1.6, 3.0), 0.03), at, -24)

    duck = np.ones(len(music))
    voices = []
    for number, (start, words, _, _) in enumerate(LINES):
        (work / "line.txt").write_text(words + "\n", encoding="utf-8")
        subprocess.run([sys.executable, str(SAY), "line.txt", "--out", f"v{number}", "--speed", "1.05"], cwd=work, check=True,
                       stdout=subprocess.DEVNULL)
        speech = band.read(work / f"v{number}.wav")
        speech *= 0.75 / np.abs(speech).max()
        stop = start + len(speech) / RATE
        print(f"{start:5.2f} to {stop:5.2f}  {words}")
        duck = np.minimum(duck, 1 - 0.55 * np.clip(np.minimum((clock - start + 0.2) / 0.2, (stop + 0.3 - clock) / 0.3), 0, 1))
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
        binary, track = work / "cloud", work / "track.wav"
        subprocess.run(["g++", "-O3", "-march=native", "-ffast-math", "-std=c++20", str(HERE / "cloud.cpp"), "-o", str(binary)],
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
                sheet.save(Path(tempfile.gettempdir()) / "v82-stills.jpg", quality=89)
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
