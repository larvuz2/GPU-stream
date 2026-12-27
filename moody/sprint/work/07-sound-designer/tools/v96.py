# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V96's sound: the maker's voice and rain, a recorded shore, and thunder built from recorded drums. No music.

    /opt/moody-tools/bin/python v96.py <empty work folder>

The film is about counting to the thunder, so each clap starts on the maker's frame (9.15 and 22.1 s, nine and
three seconds after its flash) and nothing low sounds before the first. No recording of thunder is at hand: a
slowed bass drum is the body, a slowed drum roll and irregular toms are the rumble, and the near clap adds a
slowed snare and splash as its crack. The rain stays filtered noise, as no recording of rain is at hand either.
The sea is the soundfont's shore, the buoy a recorded bell, the gull's taps and the typing recorded snaps.

Rain and sea are turned down under the voice by `makeroom.room`; thunder is not, since it has to come forward
between lines, and takes the maker's own duck under the two answers. The finished sum is handed to `makeroom`
as its one layer, over a silent bed, so that it only masters it and joins it to the untouched picture.
Needs what `drawnbeds.py` needs.
"""

from __future__ import annotations

import importlib
import os
import subprocess
import sys
from pathlib import Path

import numpy as np
import soundfile
from scipy.signal import butter, sosfilt

from makeroom import main as master
from makeroom import room

CLONE = "/tmp/sprint"
SEAT = "03-shader-artist"


def main(work: Path) -> None:
    """Build the layers and write `V96.mp4`, with `voice.wav` and `rest.wav` for `scorecheck.py`."""
    work = work.resolve()
    for ref, paths in ((f"origin/claude/sprint-{SEAT}", ["moody/sprint", ":!moody/sprint/work/*/media"]),
                       ("origin/claude/epic-wozniak-o4tvfa", ["moody/sprint/factory"])):
        folder = work / ref.rsplit("/", 1)[1]
        folder.mkdir(parents=True, exist_ok=True)
        archive = subprocess.run(["git", "-C", CLONE, "archive", ref, *paths], check=True, capture_output=True).stdout
        subprocess.run(["tar", "x", "-C", folder], input=archive, check=True)
    film = work / "film.mp4"
    film.write_bytes(subprocess.run(["git", "-C", CLONE, "show", f"origin/claude/sprint-{SEAT}:moody/sprint/work/{SEAT}/media/V96.mp4"],
                                    check=True, capture_output=True).stdout)
    sys.path[:0] = [str(work / "epic-wozniak-o4tvfa/moody/sprint/factory/tools"), str(work / f"sprint-{SEAT}/moody/sprint/work/{SEAT}/v96")]
    os.environ["SPRINT_CLONE"] = CLONE
    make = importlib.import_module("make")
    import band

    rate, seconds = band.RATE, make.SECONDS
    count = round(seconds * rate)
    said = make.speak(work)[0]
    voice = np.repeat((0.6 * said / np.abs(said).max())[:, None], 2, 1)
    t = np.arange(count) / rate
    random = np.random.default_rng(96)

    noise = random.standard_normal(count)

    def low(signal: np.ndarray, samples: int) -> np.ndarray:
        return np.convolve(signal, np.ones(samples) / samples, mode="same")

    rain = (noise - low(noise, 6)) * 0.011 + low(noise, 14) * 0.02
    band.INSTRUMENTS["seashore"] = 122
    shore = band.Band(bpm=60, seed=96, room=0.3)
    shore.play("seashore", [(0.0, 10.0, "C4", 0.5), (9.0, 11.0, "C4", 0.45), (19.0, 11.0, "C4", 0.5)])
    sea = band.level(shore.render(seconds)[:count], -30)
    weather = np.repeat(rain[:, None], 2, 1)
    weather[: len(sea)] += sea
    bed = room(weather, voice)

    def filtered(sound: np.ndarray, cutoff: float, kind: str = "lowpass") -> np.ndarray:
        return sosfilt(butter(2, cutoff, kind, fs=rate, output="sos"), sound, axis=0)

    def clap(near: bool) -> np.ndarray:
        """Four seconds of thunder, starting on its first sample."""
        total = np.zeros((4 * rate, 2))
        band.place(total, band.hit("drum_bass_hard", 0.34), 0.0)
        roll = band.hit("drum_roll", 0.3, 3.6)
        age = np.arange(len(roll)) / rate
        rolls = 1 + 0.6 * np.sin(2 * np.pi * 3.1 * age) * np.sin(2 * np.pi * 1.3 * age + 1)
        band.place(total, roll * (np.minimum(1.0, age / 0.08) * np.exp(-age / 1.1) * rolls)[:, None], 0.02, -1)
        for i, at in enumerate((0.0, 0.31, 0.52, 0.94, 1.45, 2.1)):
            band.place(total, band.hit("drum_tom_lo_hard", float(random.uniform(0.3, 0.5))), at, -3 - 2.4 * i)
        # a small speaker plays nothing of the body, so the rumble is doubled an octave up
        high = band.hit("drum_roll", 0.65, 2.2)
        age = np.arange(len(high)) / rate
        band.place(total, high * (np.minimum(1.0, age / 0.05) * np.exp(-age / 0.7))[:, None], 0.0, -4)
        for i, at in enumerate((0.0, 0.23, 0.61)):
            band.place(total, band.hit("drum_tom_mid_hard", 0.55 - 0.06 * i), at, -5 - 3 * i)
        total = filtered(total, 3500 if near else 2400)
        if near:
            band.place(total, filtered(band.hit("drum_snare_hard", 0.45), 6000), 0.0, -1)
            band.place(total, filtered(band.hit("drum_splash_hard", 0.55), 5000), 0.0, -5)
        # lifted above 300 Hz, where a phone speaker begins
        total += 1.5 * filtered(total, 300, "highpass")
        total *= np.minimum(1.0, (len(total) - np.arange(len(total))) / (0.4 * rate))[:, None]
        return total

    thunder = np.zeros((count, 2))
    for at, near, loud in ((make.THUNDER, False, -17), (make.THUNDER_AGAIN, True, -14)):
        band.place(thunder, band.level(clap(near), loud), at)
    # the maker's duck: the thunder gives way while each answer is spoken
    under = 1 - 0.85 * np.clip((t - 9.75) / 0.3, 0, 1) * np.clip((13.9 - t) / 0.3, 0, 1)
    under *= 1 - 0.85 * np.clip((t - 22.65) / 0.2, 0, 1) * np.clip((24.8 - t) / 0.3, 0, 1)
    rest = bed + thunder * under[:, None]

    def strike(name: str, at: float, pitch: float, length: float, gain: float) -> None:
        band.place(rest, band.level(band.hit(name, pitch, length), -20), at, gain)

    strike("perc_swoosh", 1.45, 0.7, 0.9, -17)
    strike("perc_bell", 3.15, 0.8, 1.6, -13)
    strike("perc_swoosh", 8.5, 0.8, 0.6, -12)
    strike("perc_swoosh", 16.2, 0.55, 1.2, -16)
    for at in (18.0, 18.5):
        strike("perc_snap", at, 0.7, 0.2, -7)
    for at in (25.2, 25.9, 26.6):
        strike("perc_snap", at, 2.0, 0.08, -20)

    # the first clap's tail under "nine seconds"
    rest *= 10 ** (np.interp(t, (10.35, 10.5, 11.0, 11.15), (0.0, -2.5, -2.5, 0.0)) / 20)[:, None]
    # the shore gives way to the last words
    rest *= 10 ** (np.interp(t, (27.3, 27.5, 28.0, 28.2), (0.0, -3.0, -3.0, 0.0)) / 20)[:, None]

    sum_path, silent = work / "sum.wav", work / "silent.wav"
    soundfile.write(sum_path, rest + voice, rate, subtype="FLOAT")
    soundfile.write(silent, np.zeros_like(rest), rate, subtype="FLOAT")
    master(str(film), str(silent), str(sum_path), str(work / "V96.mp4"))
    soundfile.write(work / "voice.wav", voice, rate, subtype="FLOAT")
    soundfile.write(work / "rest.wav", rest, rate, subtype="FLOAT")
    for at in (make.THUNDER, make.THUNDER_AGAIN):
        first = np.flatnonzero(np.abs(thunder[round((at - 0.5) * rate) :]).max(1) > 0.02)[0] / rate + at - 0.5
        print(f"thunder due {at:.2f} s, starts {first:.3f} s")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
