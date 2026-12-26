# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Makes V103's take: `python3 sing.py <work folder>` writes `take.wav`, a sung line with a whistle in it.

The voice is the sprint's synthetic one (Kokoro) saying a long "la", taken apart with the WORLD vocoder and put
back on a tune of the sprint's own, so that no real person sings. The whistle is a steady tone at `WHINE` hertz,
as a ringing microphone or a charger leaves in a recording.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pyworld
import soundfile
from kokoro_onnx import Kokoro
from scipy.signal import resample_poly

RATE = 48000
WHINE = 3150.0
SECONDS = 28.0
TUNE = [(67, 0.62), (71, 0.62), (74, 1.1), (72, 0.42), (71, 0.42), (69, 1.3), (0, 0.3),
        (66, 0.62), (69, 0.62), (72, 1.1), (71, 0.42), (69, 0.42), (67, 1.5), (0, 0.4)]
"""The tune: MIDI note (0 for a breath) and its seconds."""


def main(folder: Path) -> None:
    """Sing the tune twice over and over, and add the whistle."""
    voice = Kokoro("/opt/moody-voice/kokoro-v1.0.onnx", "/opt/moody-voice/voices-v1.0.bin")
    spoken, rate = voice.create("Laaaaaaaaaa.", voice="af_heart", speed=0.6, lang="en-us")
    x = spoken.astype(np.float64)
    f0, when = pyworld.harvest(x, rate)
    envelope = pyworld.cheaptrick(x, f0, when, rate)
    air = pyworld.d4c(x, f0, when, rate)
    loud = np.sqrt(envelope.sum(axis=1))
    held = np.flatnonzero((f0 > 0) & (loud > 0.6 * loud.max()))
    vowel = held[len(held) // 5: -len(held) // 5 or None]
    frames = round(SECONDS / 0.005)
    pitch = np.zeros(frames)
    level = np.zeros(frames)
    chosen = np.zeros(frames, dtype=int)
    at, step, last = 0, 0, TUNE[0][0]
    while at < frames:
        note, seconds = TUNE[step % len(TUNE)]
        count = min(round(seconds / 0.005), frames - at)
        clock = np.arange(count) * 0.005
        if note:
            glide = last + (note - last) * np.clip(clock / 0.07, 0, 1)
            vibrato = 0.28 * np.clip((clock - 0.22) / 0.3, 0, 1) * np.sin(2 * np.pi * 5.6 * clock)
            pitch[at: at + count] = 440 * 2 ** ((glide + vibrato - 69) / 12)
            swell = np.minimum(1, clock / 0.06) * np.minimum(1, (seconds - clock) / 0.09) * (0.85 + 0.15 * np.sin(np.pi * clock / seconds))
            level[at: at + count] = np.clip(swell, 0, 1)
            # The vowel's own frames run back and forth, so that the tone keeps breathing as a held one does.
            run = (np.arange(at, at + count)) % (2 * len(vowel) - 2)
            chosen[at: at + count] = vowel[np.where(run < len(vowel), run, 2 * len(vowel) - 2 - run)]
            last = note
        else:
            chosen[at: at + count] = vowel[0]
        at, step = at + count, step + 1
    sung = pyworld.synthesize(pitch, envelope[chosen] * np.maximum(level ** 2, 1e-7)[:, None], air[chosen], rate, 5.0)
    sung = resample_poly(sung, RATE, rate)[: round(SECONDS * RATE)]
    sung *= 0.20 / np.abs(sung).max() * 1.6
    clock = np.arange(len(sung)) / RATE
    whistle = 0.055 * np.sin(2 * np.pi * WHINE * clock)
    soundfile.write(folder / "voice_only.wav", sung, RATE, subtype="FLOAT")
    soundfile.write(folder / "take.wav", sung + whistle, RATE, subtype="FLOAT")
    print("peak", np.abs(sung + whistle).max(), "vowel frames", len(vowel))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
