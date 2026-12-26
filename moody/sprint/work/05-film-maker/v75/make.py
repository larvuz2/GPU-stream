# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V75, "Everybody moves up": build `crabs.cpp`, speak and caption the end lines, play the score, and encode.

    /opt/moody-tools/bin/python moody/sprint/work/05-film-maker/v75/make.py --factory <dir> [--stills 0,4,8]

27 s at 30 fps, 1080x1920. `crabs.cpp` draws with the clay stage of C++ 3D Styles, which `cutroom codefilm
extract 4` fetches into the temporary directory it is built in; the frames are drawn by as many processes as
there are cores. The music is recorded instruments played by the factory's `band.py`, the clicks and thuds are
its recorded objects, and only the wash of the sea is made from noise. `--factory` names the factory's `tools`
folder (`moody/sprint/factory/tools` of the sprint's base branch), whose `setup.sh` installs the instruments.
The voice is the sprint's `say.py`, and the captions are drawn with V25's `pill`.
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
OUT = HERE.parent / "media" / "V75.mp4"
SAY = HERE.parents[2] / "tools" / "say.py"
W, H, FPS, SECONDS, RATE = 1080, 1920, 30, 27.0, 48000
SPOKEN = ("Real hermit crabs do this too.", "They line up by size, and trade up.", "Name who needs a bigger home,",
          "and chat it into a film.", "Moody dot tools.")
VOICE_AT = 17.6
CAPTIONS = [(17.6, 21.3, "Real hermit crabs do this too.", 360, 58), (19.4, 21.3, "They line up by size, and trade up.", 462, 52),
            (21.4, SECONDS, "Name who needs a bigger home,", 360, 58), (22.95, SECONDS, "and chat it into a film.", 462, 58),
            (24.45, SECONDS, "Open moody.tools", 580, 68)]
HOPS = (7.5, 8.9, 10.3, 11.7, 13.1)

_spec = importlib.util.spec_from_file_location("v25", HERE.parent / "v25" / "make.py")
v25 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(v25)


def caption(t: float) -> Image.Image:
    """The words over the frame at `t`, as a transparent layer."""
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer)
    for start, end, text, y, size in CAPTIONS:
        if start <= t < end:
            pop = int(20 * max(0.0, 1 - (t - start) / 0.2))
            last = text.startswith("Open")
            v25.pill(draw, text, y - pop, size, "#12101a" if last else "#fffaf0",
                     (255, 209, 102, 255) if last else (18, 16, 26, 215))
    return layer


def score(path: Path, voice: Path, factory: Path) -> None:
    """Write the sound: the band, the recorded objects, the sea, and the voice with the music held down under it."""
    sys.path.insert(0, str(factory))
    import band

    beat = 1.4 / 3  # a hop lasts one bar of three
    b = band.Band(bpm=60 / beat, seed=75)
    parts: dict[str, list] = {}

    def note(instrument: str, at: float, seconds: float, what, strength: float) -> None:
        parts.setdefault(instrument, []).append((at / beat, seconds / beat, what, strength))

    # shoving itself into the cup
    for at in np.arange(0.0, 1.2, 0.24):
        low = "C2" if int(round(at / 0.24)) % 2 else "D2"
        note("bassoon", at, 0.16, low, 0.75)
        note("pizzicato", at + 0.12, 0.2, "G3" if low == "C2" else "A3", 0.55)
    # asking the neighbor, who will not have it
    for at, what in ((1.3, "E3"), (1.52, "G3"), (1.72, "C4")):
        note("clarinet", at, 0.2, what, 0.6)
    note("muted trumpet", 1.98, 0.22, ["D#3", "A3"], 0.85)
    note("muted trumpet", 2.24, 0.5, ["D3", "G#3"], 0.9)
    # the bucket comes down
    for i, what in enumerate(("C6", "A5", "F5", "D5", "B4", "G4", "E4")):
        note("flute", 2.68 + i * 0.095, 0.11, what, 0.55 + 0.04 * i)
    note("contrabass", 3.37, 0.6, "C2", 0.95)
    # wonder, then the run across
    for i, what in enumerate(("C4", "E4", "G4", "B4", "D5", "G5", "B5")):
        note("harp", 3.65 + i * 0.17, 0.8, what, 0.45 + 0.04 * i)
    note("celesta", 4.4, 0.5, ["E5", "G5"], 0.6)
    for i, what in enumerate(("G3", "A3", "B3", "C4", "D4", "E4", "F#4", "G4", "A4", "B4")):
        note("pizzicato", 5.0 + i * 0.11, 0.14, what, 0.6)
    note("marimba", 6.3, 0.9, ["C4", "E4", "G4", "C5"], 0.85)
    note("strings", 6.3, 1.2, ["C3", "G3", "E4"], 0.45)
    note("oboe", 6.95, 0.45, "G4", 0.45)
    # five hops, each a step higher
    for k, at in enumerate(HOPS):
        root = 48 + (0, 2, 4, 5, 7)[k]
        third = 3 if k in (1, 2) else 4
        note("upright bass", at, 0.6, root - 12, 0.8)
        for late in (beat, 2 * beat):
            note("nylon guitar", at + late, 0.35, [root + third, root + 7, root + 12], 0.45)
        for i, step in enumerate((0, third, 7, 12)):
            note("clarinet" if k % 2 == 0 else "flute", at + 0.22 + i * 0.13, 0.16, root + 12 + step, 0.55 + 0.06 * i)
        note("marimba", at + 0.80, 0.5, [root + 12, root + 19, root + 24], 0.85)
        note("glockenspiel" if "glockenspiel" in band.INSTRUMENTS else "celesta", at + 1.12, 0.3, root + 36, 0.45)
    # one shell left over, and somebody smaller
    note("english horn", 14.55, 1.0, "A4", 0.45)
    note("english horn", 15.3, 0.5, "G4", 0.35)
    for i, what in enumerate(("E5", "G5", "E5", "G5", "A5", "B5")):
        note("xylophone", 15.55 + i * 0.145, 0.12, what, 0.4)
    for at, what in ((16.6, "C6"), (16.95, ["E5", "G5", "C6"])):
        note("celesta", at, 0.8, what, 0.7)
    # everybody home
    chords = (("C2", ["E3", "G3", "C4"]), ("A1", ["E3", "A3", "C4"]), ("F1", ["F3", "A3", "C4"]), ("G1", ["D3", "G3", "B3"]),
              ("C2", ["E3", "G3", "C4"]), ("F1", ["F3", "A3", "C4"]))
    for bar, (low, chord) in enumerate(chords):
        at = 17.5 + bar * 1.4
        note("upright bass", at, 1.0, low, 0.7)
        note("slow strings", at, 1.45, chord, 0.35)
        for late in (beat, 2 * beat):
            note("nylon guitar", at + late, 0.4, chord, 0.4)
    tune = ("E5", "G5", "C5", "E5", "A5", "E5", "F5", "A5", "C5", "D5", "G5", "B4", "E5", "G5", "C6", "A5", "F5", "D5")
    for i, what in enumerate(tune):
        note("flute", 17.5 + i * beat, beat * 0.95, what, 0.4)
    note("marimba", 25.9, 1.0, ["C4", "G4", "C5", "E5"], 0.75)
    note("upright bass", 25.9, 1.0, "C2", 0.8)
    note("strings", 25.9, 1.05, ["C3", "G3", "E4", "C5"], 0.45)

    pans = {"clarinet": -0.25, "flute": 0.25, "marimba": 0.2, "nylon guitar": -0.3, "celesta": 0.35, "harp": -0.2}
    for instrument, notes in parts.items():
        quiet = -4.0 if instrument in ("slow strings", "strings", "nylon guitar") else 0.0
        b.play(instrument, sorted(notes, key=lambda n: n[0]), gain=quiet, pan=pans.get(instrument, 0.0))
    music = b.render(SECONDS)

    for index, at in enumerate((0.05, 0.33, 0.55, 0.86, 1.08)):  # the cup rattling
        band.place(music, band.hit("perc_bell", 3.1 + 0.15 * (index % 2), 0.09), at, -25)
    for at in (1.75, 2.0):  # a tap on the neighbor's shell
        band.place(music, band.hit("perc_snap2", 1.5, 0.12), at, -15)
    for at in (2.42, 2.58):  # and its claw
        band.place(music, band.hit("perc_snap", 1.3, 0.12), at, -13)
    band.place(music, band.hit("drum_tom_lo_hard", 0.8), 3.37, -8)
    band.place(music, band.hit("perc_impact2", 0.9, 0.5), 3.37, -17)
    band.place(music, band.hit("drum_tom_lo_soft", 0.9), 3.72, -16)
    band.place(music, band.hit("drum_tom_mid_soft", 1.1), 6.28, -12)
    for k, at in enumerate(HOPS):
        band.place(music, band.hit("perc_swoosh", 1.5 + 0.12 * k, 0.35), at + 0.2, -22)
        band.place(music, band.hit("drum_tom_mid_soft", 1.2 + 0.18 * k, 0.4), at + 0.80, -13)
        band.place(music, band.hit("perc_snap", 1.8 + 0.1 * k, 0.08), at + 0.92, -21)
    band.place(music, band.hit("drum_tom_hi_soft", 1.9, 0.25), 16.95, -15)
    band.place(music, band.hit("perc_bell2", 1.6, 1.2), 17.05, -24)

    # the sea: low noise that swells and draws back
    clock = np.arange(len(music)) / RATE
    noise = np.random.default_rng(75)
    hz = np.fft.rfftfreq(len(music), 1 / RATE)
    shape = 1 / (1 + (180 / (hz + 1)) ** 4) / (1 + (hz / 1500) ** 4)
    sea = np.stack([np.fft.irfft(np.fft.rfft(noise.standard_normal(len(music))) * shape, len(music)) for _ in range(2)], axis=1)
    sea *= (0.35 + 0.65 * np.sin(np.pi * clock / 4.3) ** 4)[:, None] / np.abs(sea).max()
    music += sea * 0.05

    speech = band.read(voice)
    speech *= 0.75 / np.abs(speech).max()
    start, stop = VOICE_AT, VOICE_AT + len(speech) / RATE
    duck = 1 - 0.55 * np.clip(np.minimum((clock - start + 0.25) / 0.25, (stop + 0.4 - clock) / 0.4), 0, 1)
    music *= duck[:, None]
    band.place(music, speech, VOICE_AT)
    music *= np.minimum(1.0, (SECONDS - clock) / 0.25)[:, None]
    soundfile.write(path, music / max(1.0, np.abs(music).max()), RATE, subtype="FLOAT")


def main() -> None:
    """Compile the renderer, then encode its captioned frames with the sound, or sheet a few of them."""
    parser = argparse.ArgumentParser()
    parser.add_argument("--factory", type=Path, required=True, help="the factory's tools folder")
    parser.add_argument("--stills", help="comma-separated seconds")
    args = parser.parse_args()
    cores = os.cpu_count() or 1
    with tempfile.TemporaryDirectory() as work:
        binary, track = Path(work) / "crabs", Path(work) / "track.wav"
        subprocess.run(["cutroom", "codefilm", "extract", "4"], cwd=work, check=True, stdout=subprocess.DEVNULL)
        stage = Path(work) / "codefilm" / "4-thumbprint-clay" / "src" / "04"
        subprocess.run(["g++", "-O3", "-march=native", "-ffast-math", "-std=c++20", "-I", str(stage), str(HERE / "crabs.cpp"),
                        "-o", str(binary)], check=True)

        def frame(number: int) -> Image.Image:
            raw = subprocess.run([str(binary), str(W), str(H), str(number), "1"], check=True, capture_output=True).stdout
            image = Image.frombytes("RGB", (W, H), raw).convert("RGBA")
            image.alpha_composite(caption(number / FPS))
            return image.convert("RGB")

        with ThreadPoolExecutor(cores) as pool:
            if args.stills:
                numbers = [round(float(t) * FPS) for t in args.stills.split(",")]
                sheet = Image.new("RGB", (366 * 5, 646 * ((len(numbers) + 4) // 5)), "gray")
                for index, image in enumerate(pool.map(frame, numbers)):
                    sheet.paste(image.resize((360, 640)), (366 * (index % 5), 646 * (index // 5)))
                sheet.save(Path(tempfile.gettempdir()) / "v75-stills.jpg", quality=89)
                return
            (Path(work) / "lines.txt").write_text("\n".join(SPOKEN) + "\n", encoding="utf-8")
            subprocess.run([sys.executable, str(SAY), "lines.txt", "--out", "voice", "--speed", "1.08"], cwd=work, check=True)
            score(track, Path(work) / "voice.wav", args.factory)
            encoder = subprocess.Popen(
                ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                 "-i", str(track), "-vf", "scale=out_color_matrix=bt709:out_range=tv", "-af", "loudnorm=I=-14:TP=-2:LRA=11",
                 "-ar", str(RATE), "-c:v", "libx264", "-preset", "slow", "-crf", "20", "-maxrate", "3200k", "-bufsize", "6400k",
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
