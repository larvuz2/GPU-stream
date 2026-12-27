# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Write V61's scene beside this file: a shadow that misses the last bus and waits for its owner."""

import json
from pathlib import Path

HERE = Path(__file__).parent


def scene() -> dict:
    """The scene: one drawn kind for the whole film, its captions on their words, and a slow camera."""
    els: list[dict] = [
        {
            "id": "sky",
            "kind": "scene",
            "at": "start",
            "until": "end",
            "setting": "space",
            "time": "night",
            "seed": 1,
            "transition": "cut",
        },
        {"id": "stop", "kind": "stop", "at": "start", "until": "end"},
    ]
    words = [w["w"] for w in json.loads((HERE / "voice.motion.json").read_text())]
    lines = (HERE / "script.txt").read_text().strip().split("\n")
    firsts, i = [], 0
    for text in lines:
        firsts.append(i)
        i += len(text.split())
    assert i == len(words)

    def cue(k: int, off: int = -3) -> dict:
        word = words[firsts[k]].strip(".,?!").lower()
        nth = sum(w.strip(".,?!").lower() == word for w in words[: firsts[k]])
        return {"word": word, "off": off, "nth": nth}

    shown = [
        "Nell caught\nthe last bus.",
        "Her shadow\nmissed it.",
        "So it waited.",
        "Someone\nsat down.",
        "It did not fit.",
        "Then came\nmorning.",
        "There.\nA perfect fit.",
        "Open moody.tools",
    ]
    for k, text in enumerate(shown):
        els.append(
            {
                "id": f"c{k}",
                "kind": "caption",
                "at": "start" if k == 0 else cue(k),
                "until": "end" if k == len(shown) - 1 else cue(k + 1, -4),
                "text": text,
                "size": 100,
                "screen": [0.46, 0.174],
                "arrive": "cut" if k == 0 else "fade",
            }
        )
    return {
        "size": "1080x1920",
        "fps": 30,
        "voice": "voice.wav",
        "timing": "timing.json",
        "voice_start": 0,
        "tail": 1.0,
        "music": {"file": "bed.wav", "gain": 1.1},
        "sounds": "none",
        "style": "lastbus",
        "world": {},
        "cast": {},
        "beats": [{"at": "start", "title": "The last bus"}],
        "camera": [{"at": "start", "view": {"at": "center", "zoom": 1.0}}],
        "elements": els,
    }


(HERE / "scene.json").write_text(json.dumps(scene(), indent=1))
