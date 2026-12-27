# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""The final sound of a motion designer's card: their voice and score built apart, lightened, and mixed again.

    /opt/moody-tools/bin/python motionmix.py V79|V97|V108|V116|V120|V123|V127|V132|V134|V106 <empty work folder> [maker's commit]

The maker's own steps (`remake.sh` without the picture) rebuild `voice.wav` and `bed.wav`, so that the music can
be held under the voice by `makeroom.py`, which keeps their picture bit for bit. A phone speaker plays little
below 300 Hz, where the low voice of V79 and V97 puts much of its weight, so a low shelf takes `SHELF` dB off
voice and score alike before the master. The voice is padded to the picture's length, or the mix would end where
the last word does.

Two places the maker's score leaves open are filled: V108's page meets the sea at 10.7 s with no sound of its own
(a short run down the dulcimer and a slow drum splash, as no recording of water is at hand), and V97's held chord
has died away before "Gone?" (a soft held cello and viola carry it there). V132's wind is filtered noise, and no
recording of wind is at hand, so the music carries the climb without it; its one electronic sample gives way to a
recorded drum (`RECORDED`). V134's knocks are drums in the maker's score; a recorded woodblock, struck low, is laid
on each place the wardrobe meets wood, and the last one, the armchair sticking, over the balance so that nothing
turns it down. A voice that a scene starts late (`voice_start`, in frames) is moved there. Needs what `drawnbeds.py` needs, and `cutroom`.
"""

from __future__ import annotations

import importlib
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import soundfile

import makeroom
from makeroom import main as master
from struck import strike

CLONE = "/tmp/sprint"
SEAT = "04-motion-designer"
RATE = 48000
DIPS = {"V123": ("9.0:-9",), "V108": ("27.9:-4",), "V120": ("15.0:-4",), "V127": ("16.0:-7", "24.5:-6")}
SHELF = {"V79": -6.0, "V97": -6.0, "V108": -2.0, "V116": -2.0, "V120": -2.0, "V127": -2.0, "V123": -2.0, "V132": -2.0, "V134": -2.0, "V106": -2.0}
# what a maker's `bed.py` synthesizes, and what it is given instead
RECORDED = {"V132": (("    air,\n", "    0 * air,\n"), ('hit("elec_pop", 0.7, 0.3)', 'hit("drum_tom_hi_soft", 1.3, 0.3)'))}

# cards whose drum strikes come out of the AAC encoder above the limiter's ceiling
CEILINGS = {"V132": 0.62, "V134": 0.72}
TARGETS = {"V132": -13.0, "V134": -13.3}


def git(*arguments: str) -> bytes:
    """What a git command prints in the light clone."""
    return subprocess.run(["git", "-C", CLONE, *arguments], check=True, capture_output=True).stdout


def shelved(source: Path, out: Path, gain: float, samples: int) -> None:
    """`source` as 48 kHz stereo with its lows turned by `gain` dB, padded or cut to `samples`."""
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", source, "-af", f"aresample={RATE},bass=g={gain}:f=250",
                    "-ac", "2", "-c:a", "pcm_f32le", out], check=True)
    sound = soundfile.read(out, always_2d=True)[0][:samples]
    soundfile.write(out, np.pad(sound, ((0, samples - len(sound)), (0, 0))), RATE, subtype="FLOAT")


def fill(card: str, base: Path, bed: Path) -> None:
    """Add to the maker's `bed.wav` what the picture shows or needs and their score does not play."""
    sys.path.insert(0, str(base))
    band = importlib.import_module("band")
    total = soundfile.read(bed, always_2d=True)[0]
    seconds = len(total) / RATE
    if card == "V108":
        run = band.Band(bpm=60, seed=108, room=0.4)
        run.play("dulcimer", [(10.2 + 0.09 * i, 0.4, note, 0.5 - 0.04 * i) for i, note in enumerate(("A5", "F#5", "D5", "A4", "F#4", "D4"))])
        band.place(total, band.level(run.render(seconds), -24), 0.0)
        band.place(total, band.level(band.hit("drum_splash_soft", 0.6, 0.9), -24), 10.7)
    if card == "V97":
        held = band.Band(bpm=60, seed=97, room=0.4)
        held.play("cello", [(11.6, 1.6, "E3", 0.4)], swell=0.2)
        held.play("viola", [(11.7, 1.5, "B3", 0.35)], swell=0.2)
        band.place(total, band.level(held.render(seconds), -32), 0.0)
    soundfile.write(bed, total, RATE, subtype="FLOAT")


def wood(base: Path, bed: Path) -> None:
    """Lay V134's knocks of wood on the maker's drums, and hand the last to `makeroom` to lay over everything."""
    sys.path.insert(0, str(base))
    band = importlib.import_module("band")
    total = soundfile.read(bed, always_2d=True)[0]
    half = np.pi / 3.6
    saws = [(10.45 + half * (i + 0.9), 0.62, -17) for i in range(4)]
    for at, pitch, gain in [(6.7, 0.55, -13), (8.5, 0.5, -12), (9.0, 0.7, -18), *saws, (16.0, 0.55, -15), (17.0, 0.5, -14),
                            (18.3, 0.45, -12)]:
        band.place(total, strike(band, "low woodblock", pitch, 0.4), at, gain)
    soundfile.write(bed, total, RATE, subtype="FLOAT")
    thud = np.zeros((RATE, 2))
    for at, sound, gain in ((0.0, strike(band, "low woodblock", 0.42, 0.7), -5), (0.0, band.hit("drum_tom_lo_soft", 0.8, 0.7), -11),
                            (0.13, strike(band, "low woodblock", 0.55, 0.4), -12)):
        band.place(thud, sound, at, gain)
    makeroom.OVER = [(28.05, thud)]


def main(card: str, work: Path, ref: str = f"origin/claude/sprint-{SEAT}") -> None:
    """Write `<card>.mp4`, `voice.wav`, and `<card>.bed.wav` into `work`."""
    work = work.resolve()
    work.mkdir(parents=True, exist_ok=True)
    subprocess.run(["tar", "x", "-C", work], input=git("archive", ref, "moody/sprint", ":!moody/sprint/work/*/media"), check=True)
    base = work / "moody/sprint/work" / SEAT
    folder = base / "motion" / card
    film = work / "film.mp4"
    film.write_bytes(git("show", f"{ref}:moody/sprint/work/{SEAT}/media/{card}.mp4"))

    def setting(name: str) -> str:
        return (folder / name).read_text(encoding="utf-8").strip()

    speak = "read_aloud.py" if (folder / "read-aloud").exists() else "../../tools/say.py"
    steps = [["/opt/moody-tools/bin/python", speak, folder / "script.txt", "--out", folder / "voice",
              "--voice", setting("voice-name"), "--speed", setting("speed"), "--gap", "0.14"]]
    if (folder / "pause").exists():
        steps.append(["/opt/moody-tools/bin/python", "pause.py", folder])
    steps.append(["cutroom", "motion", "time", folder, "--voice", folder / "voice.wav", "--script", folder / "script.txt",
                  "--words", folder / "voice.motion.json"])
    score = (folder / "bed.py").read_text(encoding="utf-8")
    for synthesized, recorded in RECORDED.get(card, ()):
        assert synthesized in score, synthesized
        score = score.replace(synthesized, recorded)
    (folder / "bed.py").write_text(score, encoding="utf-8")
    steps.append(["/opt/moody-tools/bin/python", folder / "bed.py"])
    for step in steps:
        subprocess.run(step, check=True, cwd=base, stdout=subprocess.DEVNULL)
    fill(card, base, folder / "bed.wav")
    seconds = float(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=duration",
                                    "-of", "csv=p=0", film], check=True, capture_output=True, text=True).stdout)
    samples = round(seconds * RATE)
    voice, bed = work / "voice.wav", work / "score.wav"
    shelved(folder / "voice.wav", voice, SHELF[card], samples)
    late = json.loads((folder / "scene.json").read_text(encoding="utf-8")).get("voice_start", 0) / 30
    if late:
        said = soundfile.read(voice, always_2d=True)[0]
        soundfile.write(voice, np.pad(said, ((round(late * RATE), 0), (0, 0)))[:samples], RATE, subtype="FLOAT")
    shelved(folder / "bed.wav", bed, SHELF[card], samples)
    if card == "V134":
        wood(base, bed)
    makeroom.CEILING = CEILINGS.get(card, makeroom.CEILING)
    makeroom.TARGET = TARGETS.get(card, makeroom.TARGET)
    master(str(film), str(bed), str(voice), str(work / f"{card}.mp4"), *DIPS.get(card, ()))


if __name__ == "__main__":
    main(sys.argv[1], Path(sys.argv[2]), *sys.argv[3:4])
