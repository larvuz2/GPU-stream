# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Say whether a cold open cuts a spoken line in two, which no seat can hear for itself.

    /opt/moody-tools/bin/python moody/sprint/work/08-editor/tools/speech.py SPEC ...

Each voiced card's lines are spoken again from its maker's branch, with the voice, speed, and start times the
mix uses, so where each line sounds and where it pauses are known to about a tenth of a second without listening. A cold
open is a slice of the video with its own sound: it is clean when neither of its ends falls inside a stretch of speech.

Needs ``setup.py`` run and the makers' branches fetched. A card with no entry here has no voice. Exits 1 if any
cold open cuts a line.
"""

from __future__ import annotations

import ast
import json
import subprocess
import sys
from pathlib import Path
from typing import Any

import numpy as np
from kokoro_onnx import Kokoro

MODEL = Path("/opt/moody-voice")
NARRATED = {"V13", "V14", "V16", "V17", "V18", "V19", "V43"}
SPLIT = {"V31", "V35", "V36", "V37", "V39", "V41"}
SHADER = {"V01": 1.05, "V02": 1.08}
"""The shader films with a voice, and the speed each one's ``make.py`` speaks at."""
FAINT = 0.01
"""The amplitude under which the voice model's padding counts as silence, as the Demo maker's ``sound.py`` has it."""
PAUSE = 0.25
"""Seconds of quiet inside a line that a cold open may end in: a sentence's end, not a comma's."""
SLACK = 0.04
"""Seconds an end of a cold open may reach into a line's faint edge: its own fade out."""


def shown(seat: str, path: str) -> str:
    """A file of a seat's work, as its branch has it."""
    spec = f"origin/claude/sprint-{seat}:moody/sprint/work/{seat}/{path}"
    return subprocess.run(["git", "show", spec], capture_output=True, text=True, check=True).stdout


def constant(source: str, name: str) -> Any:
    """The literal value a module assigns to `name`, read without running the module."""
    for node in ast.parse(source).body:
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == name for t in node.targets):
            return ast.literal_eval(node.value)
    raise LookupError(name)


def phrases(audio: np.ndarray, rate: int) -> list[tuple[float, float]]:
    """The stretches of sound in a spoken line, parted where it is quiet for `PAUSE` seconds or more."""
    loud = np.nonzero(np.abs(audio) > FAINT)[0]
    breaks = np.nonzero(np.diff(loud) >= PAUSE * rate)[0]
    starts = [loud[0], *loud[breaks + 1]]
    ends = [*loud[breaks], loud[-1]]
    return [(float(first) / rate, float(last) / rate) for first, last in zip(starts, ends)]


def lines(kokoro: Kokoro, card: str) -> list[tuple[float, float, str]]:
    """Each stretch of speech of a card with its times and its line, and nothing for a card with no voice."""
    if card in NARRATED:
        folder = f"motion/{card}"
        script = [row.strip() for row in shown("04-motion-designer", f"{folder}/script.txt").splitlines() if row.strip()]
        voice, speed = shown("04-motion-designer", f"{folder}/voice-name").strip(), float(shown("04-motion-designer", f"{folder}/speed"))
        timed: list[tuple[float | None, str]] = [(None, line) for line in script]
    elif card in SPLIT:
        timed = constant(shown("06-demo-maker", "src/sound.py"), "LINES")[card.lower()]
        voice, speed = "af_heart", 1.05
    elif card in SHADER:
        source = shown("03-shader-artist", f"{card.lower()}/make.py")
        timed = [(entry[0], entry[1]) for entry in constant(source, "LINES")]
        voice, speed = "af_heart", SHADER[card]
    else:
        return []
    spoken, at = [], 0.0
    for start, line in timed:
        audio, rate = kokoro.create(line, voice=voice, speed=speed, lang="en-us")
        parts = phrases(audio, rate)
        lead = parts[0][0]
        if start is None:
            origin, at = at, at + (len(audio) + round(0.14 * rate)) / rate
        else:
            origin = start - lead if card in SPLIT else start
        spoken += [(origin + first, origin + last, line) for first, last in parts]
    return spoken


def cuts(spoken: list[tuple[float, float, str]], start: float, end: float) -> list[str]:
    """What is wrong with a cold open from `start` to `end`: each line one of its ends falls inside."""
    return [
        f"{name} at {moment:.2f} s is inside {text!r} ({first:.2f} to {last:.2f})"
        for name, moment in (("start", start), ("end", end))
        for first, last, text in spoken
        if first + SLACK < moment < last - SLACK
    ]


def main() -> int:
    """Check the cold opens of every spec named, and print each card's lines and faults."""
    kokoro = Kokoro(str(MODEL / "kokoro-v1.0.onnx"), str(MODEL / "voices-v1.0.bin"))
    bad = 0
    for path in sys.argv[1:]:
        spec = json.loads(Path(path).read_text(encoding="utf-8"))
        card = spec["card"]
        spoken = lines(kokoro, card)
        if not spoken:
            print(f"{card}: no voice known")
            continue
        print(f"{card}: " + " | ".join(f"{first:.2f}-{last:.2f} {text}" for first, last, text in spoken))
        for opening in spec["openings"]:
            if cold := opening.get("cold_open"):
                start = float(cold["from"])
                found = cuts(spoken, start, start + float(cold["seconds"]))
                bad += bool(found)
                print(f"  {card}-{opening['id']} {start:.2f}+{cold['seconds']}: {'; '.join(found) or 'clean'}")
    return int(bad > 0)


if __name__ == "__main__":
    sys.exit(main())
