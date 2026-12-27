# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""A bed for V108, the Friday that was skipped: oboe, nylon guitar, and dulcimer, written before the picture.

    /opt/moody-tools/bin/python v108bed.py <factory tools folder> <out.flac> [calendar map turn end seconds]

The tune is one of four notes. While the Friday is missing, the fourth note does not come and the guitar stops with
it. In 1892 a day was lived twice, so at the turn the three notes and then all four are heard two times over. Only
on the last chord is the fourth note held. The four times are the second of the empty calendar's answer (the child
looks), of the map, of the turn to 1892, and of the address, then the film's length; give the picture's own and the
sections stretch to them. The players stay above C6 or below E4 where a line is likely to be spoken.
"""

from __future__ import annotations

import sys

import soundfile

# the tune, and the guitar's figure under each of its chords
TUNE = ("D6", "F#6", "E6", "A6")
CHORDS = (("D3", "A3", "D4"), ("B2", "F#3", "D4"), ("G2", "D3", "B3"), ("A2", "E3", "C#4"))


def main(factory: str, out: str, *times: str) -> None:
    """Write the bed, `seconds` long, with its sections at the given times."""
    sys.path.insert(0, factory)
    import band

    calendar, chart, turn, address, seconds = [float(t) for t in times] or [2.0, 7.0, 17.0, 25.0, 29.0]
    b = band.Band(bpm=60, seed=108, room=0.4, loose=0.8)
    # `play` loads the instrument set each time, so every part is gathered and played with one call
    parts: dict[tuple[str, float, float], list] = {}

    def add(who: str, note: tuple, pan: float, gain: float = 0.0) -> None:
        """Keep a note for its instrument's part."""
        parts.setdefault((who, pan, gain), []).append(note)

    def tune(start: float, notes: int, step: float, strength: float, who: str = "oboe") -> None:
        """The first `notes` notes of the tune, `step` seconds apart."""
        for i, note in enumerate(TUNE[:notes]):
            add(who, (start + i * step, step * 0.9, note, strength * (1.0, 1.1, 0.95, 1.05)[i]), 0.25, -6)

    def walk(start: float, end: float, step: float, strength: float) -> None:
        """The guitar's broken chords, one chord to three steps, until `end`."""
        i = 0
        while start + i * step < end - step:
            note = CHORDS[(i // 3) % len(CHORDS)][i % 3]
            add("nylon guitar", (start + i * step, step * 1.6, note, strength * (1.15, 0.85, 0.95)[i % 3]), -0.25)
            i += 1

    # the sheet is pulled: the tune starts and its fourth note is not there
    tune(0.05, 3, 0.42, 0.42)
    add("nylon guitar", (calendar, chart - calendar, "D2", 0.4), -0.25)
    tune(calendar + 0.6, 3, 0.75, 0.32)
    # the map: the line swings, the walk goes, and stops short of the turn
    walk(chart, turn - 1.6, 0.5, 0.4)
    for at in (chart + 1.0, chart + 4.5):
        if at + 2.0 < turn - 1.6:
            tune(at, 3, 0.6, 0.3, "dulcimer")
    for i, n in enumerate(("A5", "F#5", "D5", "A4", "F#4", "D4")):
        add("dulcimer", (turn - 1.4 + 0.14 * i, 0.5, n, 0.36 - 0.04 * i), 0.0)
    # 1892, one day twice: the same bar two times, the second a little fuller
    half = (address - turn) / 2
    for again in (0, 1):
        start = turn + again * half
        walk(start, start + half + 0.4, 0.55, 0.38 + 0.08 * again)
        tune(start + 0.5, 3, 0.55, 0.34 + 0.06 * again)
        tune(start + half - 1.9, 4, 0.4, 0.3 + 0.06 * again, "dulcimer")
    # the address: the chord, and at last the fourth note, held
    add("nylon guitar", (address, seconds - address - 0.2, ["D2", "A2", "D3", "F#3"], 0.5), -0.25)
    tune(address + 0.1, 3, 0.45, 0.4)
    b.play("oboe", [(address + 1.45, seconds - address - 1.7, TUNE[3], 0.42)], pan=0.25, gain=-6, swell=0.3)
    for (who, pan, gain), notes in parts.items():
        b.play(who, notes, pan=pan, gain=gain)
    soundfile.write(out, b.render(seconds), band.RATE, subtype="PCM_24")


if __name__ == "__main__":
    main(*sys.argv[1:])
