# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Measure what `read_aloud.py` changes, on scripts given as files.

    /opt/moody-tools/bin/python measure_voice.py [--pitch] <voice>:<speed>:<script.txt> ...

**Word times.** Where the voice pauses inside a line, the audio itself shows
when the next word begins, whatever any method says. Each such pause of 150 ms or
more (a consonant can hold its breath for 90) is a check: the distance from that onset to the word start `say.py` guesses,
and to the one the model reports. The first pause belongs to the first
punctuation mark, the second to the second. A line with more or fewer pauses
than marks is left out and counted, so neither method's times choose what is
compared.

**Speaking together** (`--pitch`). The spread of the pitch in semitones and the pace in
words a second, for lines spoken alone and in takes of up to 200 tokens. A wider
spread is a livelier line only as a rule of thumb; ears decide.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from kokoro_onnx import Kokoro

sys.path[:0] = [str(Path(__file__).resolve().parents[3] / "tools"), str(Path(__file__).resolve().parent)]
from read_aloud import MODEL, RATE, speak, timed_model  # noqa: E402
from say import spread  # noqa: E402

HOP = 240


def quiet_frames(audio: np.ndarray) -> np.ndarray:
    """Which 10 ms frames are 35 dB or more under the loudest."""
    frames = audio[: len(audio) // HOP * HOP].reshape(-1, HOP)
    level = np.sqrt((frames**2).mean(1))
    return level < level.max() * 10 ** (-35 / 20)


def onsets(audio: np.ndarray) -> list[float]:
    """When sound returns after each pause of 150 ms or more inside the audio."""
    found, run, heard = [], 0, False
    for index, quiet in enumerate(quiet_frames(audio)):
        if quiet:
            run += 1
            continue
        if heard and run >= 15:
            found.append(index * HOP / RATE)
        heard, run = True, 0
    return found


def pitches(audio: np.ndarray) -> np.ndarray:
    """The pitch of each voiced 40 ms window in semitones over 55 Hz, by autocorrelation."""
    size, found = 960, []
    for start in range(0, len(audio) - 2 * size, HOP):
        part = audio[start : start + 2 * size] - audio[start : start + 2 * size].mean()
        if np.sqrt((part**2).mean()) < 0.02:
            continue
        power = np.abs(np.fft.rfft(part, 4 * size)) ** 2
        same = np.fft.irfft(power)[: RATE // 65]
        low = RATE // 400
        best = low + int(np.argmax(same[low:]))
        if same[best] > 0.5 * same[0]:
            found.append(12 * np.log2(RATE / best / 55))
    return np.array(found)


def main() -> None:
    """Print one row a script, then the word-time errors of all of them together."""
    kokoro = Kokoro(str(timed_model()), str(MODEL / "voices-v1.0.bin"))
    guessed, reported, apart, unclear = [], [], [], 0
    pitch = "--pitch" in sys.argv
    if pitch:
        print("script | pitch spread alone, together (semitones) | words a second alone, together | seconds alone, together")
    for job in [argument for argument in sys.argv[1:] if argument != "--pitch"]:
        voice, speed, path = job.split(":", 2)
        lines = [row.strip() for row in Path(path).read_text(encoding="utf-8").splitlines() if row.strip()]
        alone = []
        for line in lines:
            audio, said = speak(kokoro, [line], voice, float(speed), 0, "en-us", 1)
            alone.append(audio)
            guess = spread(line, 0, len(audio) / RATE)
            apart += [abs(a[1] - b[1]) for a, b in zip(guess, said)]
            after = [i + 1 for i, word in enumerate(line.split()[:-1]) if word[-1] in ",.;:!?"]
            heard = onsets(audio)
            if len(heard) != len(after):
                unclear += bool(after)
                continue
            for word, onset in zip(after, heard):
                guessed.append(guess[word][1] - onset)
                reported.append(said[word][1] - onset)
        if not pitch:
            continue
        row = []
        gap = np.zeros(round(0.14 * RATE), dtype=np.float32)
        bundled, said = speak(kokoro, lines, voice, float(speed), 0.14, "en-us", 200)
        for audio in (np.concatenate([part for line in alone for part in (line, gap)]), bundled):
            talking = np.count_nonzero(~quiet_frames(audio)) * HOP / RATE
            row.append((np.std(pitches(audio)), len(said) / talking, len(audio) / RATE))
        (a, b, c), (d, e, f) = row
        print(f"{Path(path).stem} | {a:.2f}, {d:.2f} | {b:.2f}, {e:.2f} | {c:.1f}, {f:.1f}")
    for name, errors in (("guessed", guessed), ("from the model", reported)):
        signed = np.array(errors) * 1000
        ms = np.abs(signed)
        print(f"{name}: against {len(ms)} onsets heard after a pause, median {np.median(ms):.0f} ms, worst {ms.max():.0f} ms, middle error {np.median(signed):+.0f}")
    print(f"lines with punctuation left out, their pauses not matching it: {unclear}")
    ms = np.array(apart) * 1000
    print(f"the two apart, {len(ms)} words: median {np.median(ms):.0f}, 90th percentile {np.percentile(ms, 90):.0f}, worst {ms.max():.0f} ms")


if __name__ == "__main__":
    main()
