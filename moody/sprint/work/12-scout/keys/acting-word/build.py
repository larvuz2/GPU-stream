# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Write both pairs of scenes: a pair has the same words, places, times, and sounds, and only in one do the large words act."""

import json
from pathlib import Path


def cue(word: str, off: int = 0, nth: int = 0) -> dict:
    """A cue `off` frames from the `nth` time `word` is said."""
    return {"word": word, "off": off, "nth": nth}


def scene(script: int, acting: bool) -> dict:
    """The whole scene of the first or second script."""
    els: list[dict] = []

    def line(name: str, at, until, text: str, top: float, bottom: float, **more) -> None:
        els.append({"id": name, "kind": "phrase", "at": at, "until": until, "text": text, "box": [0.075, top, 0.88, bottom], "size": 150, **more})

    def big(name: str, at, until, text: str, act: str, y: float = 0.44, **more) -> None:
        els.append({"id": name, "kind": "act", "at": at, "until": until, "text": text, "screen": [0.478, y], "act": act if acting else "none", **more})

    if script == 1:
        two, three, four, five = cue("write", -3), cue("now", -3), cue("do", -3), cue("the", -3, 2)
        line("a1", "start", two, "Problems", 0.2, 0.33)
        big("a2", cue("grow", -2), two, "grow", "grow")
        line("a3", cue("in", -2), two, "in the dark.", 0.56, 0.68)
        line("b1", two, three, "Write one down, and it", 0.17, 0.35)
        big("b2", cue("shrinks", -2), three, "shrinks.", "shrink")
        line("c1", three, four, "Now break it in", 0.17, 0.35)
        big("c2", cue("half", -2), four, "half.", "split", wide=740)
        line("d1", four, five, "Do the *easy* half first.", 0.2, 0.7, size=165, punch=True)
        line("e1", five, "end", "The rest will", 0.17, 0.35)
        big("e2", cue("fall", -2), "end", "fall.", "fall")
    else:
        two, three, four, five = cue("your", -3), cue("your", -3, 1), cue("so", -3), cue("and", -3)
        line("a1", "start", two, "The deadline gets", 0.17, 0.35)
        big("a2", cue("bigger", -2), two, "bigger.", "grow")
        line("b1", two, three, "Your plan falls", 0.17, 0.35)
        big("b2", cue("apart", -2), three, "apart.", "split", wide=740)
        line("c1", three, four, "Your courage", 0.17, 0.35)
        big("c2", cue("drops", -2), four, "drops.", "fall")
        line("d1", four, five, "So *start.* Anywhere.", 0.2, 0.7, size=165, box=[0.12, 0.2, 0.84, 0.7], punch=True)
        line("e1", five, "end", "And watch the fear get", 0.17, 0.35)
        big("e2", cue("small", -2), "end", "small.", "shrink")
    return {"size": "1080x1920", "fps": 30, "voice": "voice.wav", "timing": "timing.json", "tail": 1.4, "sounds": "synth", "music": None, "style": "acts",
            "beats": [{"at": at, "title": name} for name, at in (("One", "start"), ("Two", two), ("Three", three), ("Four", four), ("Five", five))], "elements": els}  # fmt: skip


for script in (1, 2):
    for name, acting in (("plain", False), ("acting", True)):
        (Path(__file__).parent / "motion" / f"{name}-{script}" / "scene.json").write_text(json.dumps(scene(script, acting), indent=1) + "\n")
