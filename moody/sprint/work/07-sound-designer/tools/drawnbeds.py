# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Final sound for V20, V82, V86, and V91: voice and music apart, the music turned down under the voice, picture untouched.

    /opt/moody-tools/bin/python drawnbeds.py V20|V82|V86|V91 <empty work folder>

Needs `python3 moody/sprint/tools/setup.py` and the factory's `tools/setup.sh` run once, and a light clone of this
repository at `/tmp/sprint`, from which the maker's code and picture and the factory's tools are read. The result
is `<work>/<card>.mp4`, with `bed.wav` and `voice.wav` beside it for `scorecheck.py`.

V20 had no music: a steel guitar walks, a recorder follows the line across the map, and both stop for the wet
ruler. V82 keeps its maker's score, rain, fire, and voice. V86 had no music: the elephant is a marimba, the child and
the ant a kalimba, low and then high, over an upright bass and the soundfont's surf. V91 had no music: a harp and
an upright bass play the same four seconds, sample for sample, under each of the three pictures, so that the
music, like the face, adds nothing to one that it does not add to the others.
"""

from __future__ import annotations

import importlib
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
import soundfile
from scipy.signal import butter, resample_poly, sosfilt

from makeroom import main as mix

CLONE = "/tmp/sprint"
SEATS = {"V20": "04-motion-designer", "V82": "05-film-maker", "V86": "03-shader-artist", "V91": "06-demo-maker"}


def checkout(work: Path, card: str) -> tuple[Path, Path, Path]:
    """The maker's folder, the factory's tools, and the maker's film, extracted under `work`."""
    seat = SEATS[card]
    for ref, paths in ((f"origin/claude/sprint-{seat}", ["moody/sprint", ":!moody/sprint/work/*/media"]),
                       ("origin/claude/epic-wozniak-o4tvfa", ["moody/sprint/factory"])):
        folder = work / ref.rsplit("/", 1)[1]
        folder.mkdir(parents=True, exist_ok=True)
        archive = subprocess.run(["git", "-C", CLONE, "archive", ref, *paths], check=True, capture_output=True).stdout
        subprocess.run(["tar", "x", "-C", folder], input=archive, check=True)
    film = work / "film.mp4"
    film.write_bytes(subprocess.run(["git", "-C", CLONE, "show", f"origin/claude/sprint-{seat}:moody/sprint/work/{seat}/media/{card}.mp4"],
                                    check=True, capture_output=True).stdout)
    return (work / f"sprint-{seat}" / "moody/sprint/work" / seat, work / "epic-wozniak-o4tvfa/moody/sprint/factory/tools", film)


def v82(maker: Path, work: Path) -> tuple[np.ndarray, np.ndarray]:
    """The maker's own score, with each spoken line caught apart as `make.score` places it."""
    import band

    sys.path.insert(0, str(maker / "v82"))
    make = importlib.import_module("make")
    place, lines = band.place, []

    def apart(total: np.ndarray, sound: np.ndarray, at: float, gain: float = 0.0) -> None:
        # the maker places speech at unit gain and nothing else that way
        if gain == 0.0 and len(sound) > band.RATE:
            lines.append((sound, at))
        else:
            place(total, sound, at, gain)

    band.place = apart
    make.score(work / "bed.wav", work, work)
    band.place = place
    bed = soundfile.read(work / "bed.wav", always_2d=True)[0]
    voice = np.zeros_like(bed)
    for sound, at in lines:
        place(voice, sound, at)
    if len(lines) != len(make.LINES):
        raise SystemExit(f"caught {len(lines)} lines of {len(make.LINES)}: the maker's score changed")
    return bed, voice


def v86(maker: Path, work: Path) -> tuple[np.ndarray, np.ndarray]:
    """Three walkers on recorded instruments, their pegs on recorded drums, and the maker's voice."""
    import band

    sys.path.insert(0, str(maker / "v86"))
    os.environ["SPRINT_CLONE"] = CLONE
    make = importlib.import_module("make")
    program = work / "coast"
    subprocess.run(["g++", "-O3", "-march=native", "-ffast-math", "-fopenmp", "-std=c++17", maker / "v86/coast.cpp", "-o", program], check=True)
    voice = make.speak(work)[0]
    voice = np.repeat((0.6 * voice / np.abs(voice).max())[:, None], 2, 1)

    band.INSTRUMENTS["seashore"] = 122
    b = band.Band(bpm=60, seed=86, room=0.35)
    b.play("seashore", [(0, 9.8, "C4", 0.5), (17.0, 7.5, "C4", 0.4), (24.5, 5.4, "C4", 0.45)], gain=-16)
    # the elephant: slow and low
    b.play("marimba", [(0.1 + 1.2 * i, 1.0, n, 0.5) for i, n in enumerate("C3 G2 A2 E3 F2".split())], pan=-0.25)
    b.play("upright bass", [(0.1, 2.0, "C2", 0.5), (2.5, 2.0, "A1", 0.5), (4.9, 1.0, "G1", 0.55)])
    # the child: twice as quick
    b.play("kalimba", [(6.0 + 0.45 * i, 0.4, n, 0.4 + 0.02 * i) for i, n in enumerate("C4 E4 D4 G4 E4 A4 G4 C5".split())], pan=0.2)
    b.play("upright bass", [(6.0, 1.6, "F2", 0.5), (7.8, 1.6, "G2", 0.55)])
    # the dive, then the ant: quick and very high, above the voice
    b.play("marimba", [(9.9 + 0.22 * i, 0.3, n, 0.32) for i, n in enumerate("G4 E4 D4 C4 A3 G3 E3 D3".split())], pan=-0.2)
    b.play("kalimba", [(11.6 + 0.21 * i, 0.2, ("C6", "E6", "D6", "G6", "E6", "A6")[i % 6], 0.26 + 0.005 * i) for i in range(24)], pan=0.3)
    b.play("upright bass", [(11.6, 2.4, "A1", 0.5), (14.2, 2.4, "F2", 0.55)])
    # the walks pull straight, one string each
    b.play("marimba", [(17.2, 1.6, "C3", 0.5)], pan=-0.3)
    b.play("kalimba", [(17.7, 1.4, "G4", 0.45), (18.2, 1.4, "E6", 0.45)], pan=0.2)
    for at, low, chord in ((19.1, "F2", ["A3", "C4"]), (20.7, "G2", ["B3", "D4"]), (22.3, "A2", ["C4", "E4"]), (23.6, "G2", ["B3", "D4"]),
                           (24.9, "F2", ["A3", "C4"]), (26.5, "G2", ["B3", "D4"])):
        b.play("upright bass", [(at, 1.2, low, 0.45)])
        b.play("marimba", [(at + 0.05, 0.9, chord, 0.3)], pan=-0.2, gain=-3)
    b.play("upright bass", [(28.2, 1.7, "C2", 0.6)])
    b.play("marimba", [(28.2, 1.7, ["C3", "G3", "E4"], 0.5)])
    b.play("kalimba", [(28.5, 1.3, "C6", 0.4)], pan=0.3)
    bed = b.render(make.SECONDS)
    bed = np.pad(bed, ((0, max(0, len(voice) - len(bed))), (0, 0)))[: len(voice)]

    knocks = [band.level(band.hit(name, pitch, 0.25), -20) for name, pitch in
              (("drum_tom_lo_soft", 1.0), ("drum_tom_mid_soft", 1.8), ("perc_snap", 2.2))]
    last, before = -1.0, (0, 0)
    for index, (kind, steps, _) in enumerate(make.Numbers(program).frames):
        at = index / make.FPS
        if (kind, steps) != before and steps > 0 and at - last >= (0.1 if at > 8 else 0.12):
            band.place(bed, knocks[kind], at, (-3, -7, -16)[kind])
            last = at
        before = (kind, steps)
    return bed, voice


def v91(maker: Path, work: Path) -> tuple[np.ndarray, np.ndarray]:
    """One unchanging figure, the maker's rain, recorded knocks on their cuts, and their lines spoken again."""
    import assemble
    import band

    sys.path.insert(0, str(maker / "src/window"))
    film = importlib.import_module("film")
    count = round(film.END * band.RATE)

    b = band.Band(bpm=60, seed=91, room=0.3, loose=0.6)
    b.play("harp", [(0.05, 0.9, "C3", 0.4), (1.05, 0.9, "G3", 0.3), (2.05, 0.9, "D4", 0.32), (3.05, 0.9, "G3", 0.28)], pan=0.2)
    b.play("upright bass", [(0.05, 3.2, "C2", 0.35)], pan=-0.2)
    four = b.render(4.0)
    four *= np.minimum(1.0, (len(four) - np.arange(len(four))) / (0.05 * band.RATE))[:, None]
    bed = np.zeros((count, 2))
    for start in range(0, 24, 4):
        band.place(bed, four, start)
    end = band.Band(bpm=60, seed=92, room=0.4)
    end.play("harp", [(0.0, 2.2, ["C3", "G3", "D4"], 0.45)], pan=0.2)
    end.play("upright bass", [(0.0, 2.2, "C2", 0.45)], pan=-0.2)
    band.place(bed, end.render(2.3), 25.3)

    noise = np.random.default_rng(91).standard_normal((count, 2))
    bed += sosfilt(butter(2, (500, 6000), "bandpass", fs=band.RATE, output="sos"), noise, axis=0) * 0.012

    def knock(at: float, pitch: float, gain: float) -> None:
        band.place(bed, band.level(band.hit("drum_tom_mid_soft", pitch, 0.2), -20), at, gain)

    for pair in range(3):
        knock(pair * 4 + 1.6, 1.1, -5)
        if pair:
            knock(pair * 4, 0.9, -5)
    for at, step, _ in film.STEPS:
        knock(film.TIMELINE + at, 2.4 if step % 2 else 1.7, -3)
    for column in range(3):
        knock(film.TRIPTYCH + 0.25 + column * 0.12, 1.4 + 0.25 * column, -5)
    knock(film.CLOSE, 0.9, -4)

    voice = np.zeros((count, 2))
    lines = {"voice": "af_heart", "speed": 1.05, "lines": [{"at": at, "say": say} for at, say, _ in film.LINES]}
    for line, sound in assemble.spoken(lines, work):
        band.place(voice, np.repeat(sound[:, None], 2, 1) if sound.ndim == 1 else sound, line["at"])
    voice = sosfilt(butter(2, 75, "highpass", fs=band.RATE, output="sos"), voice, axis=0)
    voice *= 0.6 / np.abs(voice).max()
    return bed, voice


def v20(maker: Path, work: Path) -> tuple[np.ndarray, np.ndarray]:
    """A walking bed on the maker's words, and their voice spoken and paused as their `remake.sh` does it."""
    import band

    card = maker / "motion/V20"
    say = maker / "read_aloud.py" if (card / "read-aloud").exists() else maker.parents[1] / "tools/say.py"
    subprocess.run([sys.executable, say, card / "script.txt", "--out", card / "voice", "--voice", (card / "voice-name").read_text().strip(),
                    "--speed", (card / "speed").read_text().strip(), "--gap", "0.14"], cwd=maker, check=True, capture_output=True)
    if (card / "pause").exists():
        subprocess.run([sys.executable, "pause.py", "motion/V20"], cwd=maker, check=True, capture_output=True)
    said = {w["w"].lower().strip(".,?!"): w["s"] for w in json.loads((card / "voice.motion.json").read_text())}
    spoken, rate = soundfile.read(card / "voice.wav", always_2d=True)
    spoken = resample_poly(spoken[:, 0], band.RATE, rate)

    seconds = 21.6
    b = band.Band(bpm=60, seed=20, room=0.35)
    ruler, nobody, end = said["rule"], said["nobody"], said["open"]
    step = 0.0
    for i in range(100):
        if step >= ruler - 0.4:
            break
        b.play("steel guitar", [(step, 0.55, ("D3", "A3", "B3", "A3", "G2", "D3", "E3", "D3")[i % 8], 0.5 if i % 2 == 0 else 0.34)], pan=-0.2)
        step += 0.5
    b.play("upright bass", [(0.0, 3.4, "D2", 0.45), (said["from"], 3.0, "G1", 0.5), (said["over"], 2.8, "B1", 0.5),
                            (said["through"], 2.8, "A1", 0.55), (said["about"], 2.0, "D2", 0.55)])
    b.play("recorder", [(said["from"], 0.9, "D6", 0.3), (said["from"] + 1.0, 1.4, "F#6", 0.32), (said["over"], 0.9, "E6", 0.3),
                        (said["over"] + 1.0, 1.2, "A6", 0.34), (said["through"], 1.0, "G6", 0.32), (said["through"] + 1.1, 1.4, "B6", 0.36),
                        (said["about"], 1.6, "A6", 0.34)], pan=0.3, swell=0.3, gain=-6)
    # the ruler: the walk stops, and two low plucks go under the water
    b.play("steel guitar", [(ruler, 1.0, "A2", 0.55), (said["wet"], 1.6, ["F2", "C3"], 0.65)])
    b.play("upright bass", [(said["wet"], 1.6, "F1", 0.6)])
    # the walker sets out again
    for i in range(int((end - nobody) / 0.6)):
        b.play("steel guitar", [(nobody + 0.6 * i, 0.6, ("D3", "A3", "F#3", "A3")[i % 4], 0.42)], pan=-0.2)
    b.play("upright bass", [(nobody, end - nobody, "D2", 0.45)])
    b.play("steel guitar", [(end, seconds - end - 0.1, ["D3", "A3", "D4", "F#4"], 0.55)])
    b.play("recorder", [(end + 0.1, seconds - end - 0.2, "D6", 0.3)], pan=0.3, gain=-8)
    b.play("upright bass", [(end, seconds - end - 0.1, "D2", 0.55)])
    bed = b.render(seconds)
    band.place(bed, band.level(band.hit("perc_swoosh", 0.8, 0.8), -20), 2.3, -6)
    band.place(bed, band.level(band.hit("perc_swash", 1.0, 0.8), -20), said["wet"], -6)
    voice = np.zeros_like(bed)
    band.place(voice, np.repeat((0.6 * spoken / np.abs(spoken).max())[:, None], 2, 1), 0.0)
    return bed, voice


def main(card: str, work: Path) -> None:
    """Build the two layers, then mix them onto the maker's picture."""
    work = work.resolve()
    maker, factory, film = checkout(work, card)
    sys.path.insert(0, str(factory))
    bed, voice = {"V20": v20, "V82": v82, "V86": v86, "V91": v91}[card](maker, work)
    with tempfile.TemporaryDirectory() as name:
        raw_bed, raw_voice = Path(name) / "bed.wav", Path(name) / "voice.wav"
        soundfile.write(raw_bed, bed, 48000, subtype="FLOAT")
        soundfile.write(raw_voice, voice, 48000, subtype="FLOAT")
        mix(str(film), str(raw_bed), str(raw_voice), str(work / f"{card}.mp4"))
    soundfile.write(work / "voice.wav", voice, 48000, subtype="FLOAT")
    (work / f"{card}.bed.wav").replace(work / "bed.wav")


if __name__ == "__main__":
    main(sys.argv[1], Path(sys.argv[2]))
