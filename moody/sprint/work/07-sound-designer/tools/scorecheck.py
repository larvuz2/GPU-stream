# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Check a film's sound by numbers, as `composer.md` asks, for a score nobody here can hear.

    python scorecheck.py film.mp4 [bed.wav voice.wav]

The file gives loudness, true peak, the first sound, the longest gap, how the last half second falls, the share
of energy above 10 kHz, and what a small speaker loses (the loudness below 300 Hz taken away). With the bed and
the voice apart, on one scale, it also gives how far the voice stands above the rest in each spoken half second.
"""

import re
import subprocess
import sys

import numpy as np
import soundfile


def decode(path: str, filters: str = "acopy") -> np.ndarray:
    """The sound of `path` as stereo floats at 48 kHz, after an ffmpeg audio filter."""
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-vn", "-af", filters, "-ac", "2", "-ar", "48000", "-f", "f32le", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).reshape(-1, 2)


def ebu(path: str, filters: str = "") -> tuple[float, float]:
    """Integrated loudness in LUFS and true peak in dBTP."""
    heard = subprocess.run(["ffmpeg", "-hide_banner", "-i", path, "-vn", "-af", filters + "ebur128=peak=true", "-f", "null", "-"],
                           capture_output=True, text=True, check=True).stderr
    return float(re.findall(r"I:\s+(-?[\d.]+) LUFS", heard)[-1]), float(re.findall(r"Peak:\s+(-?[\d.]+) dBFS", heard)[-1])


def db(x: np.ndarray) -> float:
    """RMS level in dB, with silence at -200."""
    return float(10 * np.log10(np.mean(np.square(x, dtype=np.float64)) + 1e-20)) if len(x) else -200.0


def check(film: str, stems: list[str]) -> None:
    """Print one line per measurement."""
    sound = decode(film)
    loud, peak = ebu(film)
    small = ebu(film, "highpass=f=300:p=2,")[0]
    tenth = [db(sound[i : i + 4800]) for i in range(0, len(sound), 4800)]
    first = next(i for i, level in enumerate(tenth) if level > -45) / 10
    gap = longest = 0
    for level in tenth[:-5]:
        gap = gap + 1 if level < -50 else 0
        longest = max(longest, gap)
    spectrum = np.abs(np.fft.rfft(sound.mean(1))) ** 2
    hiss = 10 * np.log10(spectrum[np.fft.rfftfreq(len(sound), 1 / 48000) > 10000].sum() / spectrum.sum() + 1e-20)
    print(f"{loud:.1f} LUFS, {peak:.1f} dBTP, first sound {first:.1f} s, longest gap {longest / 10:.1f} s")
    print(f"last second {db(sound[-48000:-24000]):.0f} then {db(sound[-24000:-4800]):.0f} dB, last 50 ms {db(sound[-2400:]):.0f} dB")
    print(f"above 10 kHz {hiss:.0f} dB under the whole, small speaker {small - loud:+.1f} LU")
    if stems:
        bed, voice = (soundfile.read(p, always_2d=True)[0] for p in stems)
        margins = []
        for i in range(0, min(len(bed), len(voice)) - 24000 + 1, 24000):
            said = voice[i : i + 24000]
            # a half second counts when the voice fills at least half of it, so a word's edge is not judged
            if np.mean(np.abs(said).max(1).reshape(-1, 480).max(1) > 0.03) >= 0.5:
                margins.append((db(said) - db(bed[i : i + 24000]), i / 48000))
        under = [f"{at:.1f} s ({m:.0f} dB)" for m, at in margins if m < 6]
        print(f"voice over the rest: median {np.median([m for m, _ in margins]):.0f} dB, least {min(margins)[0]:.0f} dB, "
              f"{len(under)} of {len(margins)} spoken half seconds under 6 dB: {', '.join(under)}")


if __name__ == "__main__":
    check(sys.argv[1], sys.argv[2:4])
