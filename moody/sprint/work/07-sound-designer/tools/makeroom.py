# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Mix a maker's music again so that their voice stands clear of it, and keep their picture as it is.

    python makeroom.py film.mp4 bed.wav voice.wav out.mp4

The music and objects are only ever turned down: to 13 dB under the voice's own level while a line is spoken,
and to 4 dB under it between lines, so that the band still comes forward in the gaps. The master is one gain
to -14 LUFS with a limiter under -1 dBTP. The sound is cut to the picture's length.

A knock or a horn that starts suddenly can pass the slow gain above; `at:dB` arguments after the output turn
the music down for half a second from that moment, as in `10.0:-8`.
"""

import re
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
import soundfile
from scipy.ndimage import maximum_filter1d, minimum_filter1d, uniform_filter1d

from scorecheck import ebu

RATE, HOP = 48000, 480
UNDER_SPEECH, BETWEEN = 13.0, 4.0
# a card with sharp strikes sets these: the master's aim before the limiter in LUFS, and the limiter's ceiling
TARGET, CEILING = -13.8, 0.76
# (second, sound) pairs laid over the finished balance, for a strike the picture turns on and `room` must not lower
OVER: list[tuple[float, np.ndarray]] = []
# further options of the AAC encoder, for a card whose sound it brings back with a spike
ENCODER: list[str] = []


def levels(x: np.ndarray, window: int) -> np.ndarray:
    """RMS in dB every 10 ms, over `window` hops."""
    power = np.square(x).mean(1)[: len(x) // HOP * HOP].reshape(-1, HOP).mean(1)
    return 10 * np.log10(uniform_filter1d(power, window) + 1e-12)


def room(bed: np.ndarray, voice: np.ndarray) -> np.ndarray:
    """The bed, turned down where it would crowd the voice."""
    said = levels(voice, 3) > -40
    level = 10 * np.log10(np.mean(10 ** (levels(voice, 3)[said] / 10)))
    # 0.15 s of lead and tail, and gaps under 0.4 s stay held, so the music does not pump between words
    held = maximum_filter1d(said.astype(float), 30)
    held = minimum_filter1d(maximum_filter1d(held, 40), 40)
    cap = level - BETWEEN - (UNDER_SPEECH - BETWEEN) * held
    gain = np.minimum(0.0, cap - levels(bed, 30)[: len(cap)])
    gain = uniform_filter1d(minimum_filter1d(gain, 15), 25)
    curve = np.interp(np.arange(len(bed)), np.arange(len(gain)) * HOP + HOP // 2, gain)
    return bed * 10 ** (curve / 20)[:, None]


def main(film: str, bed_path: str, voice_path: str, out: str, *dips: str) -> None:
    """Mix, master, and join the new sound to the untouched video stream."""
    bed = soundfile.read(bed_path, always_2d=True)[0]
    voice = soundfile.read(voice_path, always_2d=True)[0]
    seconds = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=duration", "-of", "csv=p=0", film],
                             capture_output=True, text=True, check=True).stdout
    length = min(len(bed), len(voice), round(float(seconds) * RATE))
    clock = np.arange(len(bed)) / RATE
    for dip in dips:
        at, level = (float(part) for part in dip.split(":"))
        bed = bed * 10 ** (np.interp(clock, (at - 0.1, at, at + 0.5, at + 0.7), (0.0, level, level, 0.0)) / 20)[:, None]
    mix = room(bed[:length], voice[:length]) + voice[:length]
    for at, sound in OVER:
        start = round(at * RATE)
        mix[start : start + len(sound)] += sound[: length - start]
    mix *= np.minimum(1.0, (length - np.arange(length)) / (0.25 * RATE))[:, None]
    with tempfile.TemporaryDirectory() as name:
        raw, wav = Path(name) / "raw.wav", Path(name) / "mix.wav"
        soundfile.write(raw, mix, RATE, subtype="FLOAT")
        gain = TARGET - ebu(str(raw))[0]
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", raw, "-af",
                        f"volume={gain:.2f}dB,alimiter=limit={CEILING}:attack=3:release=60:level=false", "-ar", str(RATE), wav], check=True)
        # a picture near the 12 MB a file may weigh leaves the sound less room
        for rate in ("192k", "128k"):
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", film, "-i", wav, "-map", "0:v", "-map", "1:a", "-c:v", "copy",
                            "-c:a", "aac", "-b:a", rate, *ENCODER, "-movflags", "+faststart", out], check=True)
            if Path(out).stat().st_size < 12_000_000:
                break
    soundfile.write(Path(out).with_suffix(".bed.wav"), room(bed[:length], voice[:length]), RATE, subtype="FLOAT")
    video = [re.sub(r"\s", "", subprocess.run(["ffmpeg", "-v", "error", "-i", p, "-map", "0:v", "-c", "copy", "-f", "md5", "-"],
                                              capture_output=True, text=True, check=True).stdout) for p in (film, out)]
    print("picture unchanged" if video[0] == video[1] else f"PICTURE DIFFERS {video}")


if __name__ == "__main__":
    main(*sys.argv[1:])
