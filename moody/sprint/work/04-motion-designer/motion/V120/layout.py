# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Write V120's scene beside this file: one drawn kind for the picture, and a paper caption for every spoken line."""

import json
from pathlib import Path

HERE = Path(__file__).parent

CUES = {
    "mask": ("mask", 0), "pillow": ("pillow", 0), "slippers": ("slippers", 0), "now": ("now", 0), "sandwich": ("sandwich", 0),
    "too": ("too", 0), "papa": ("papa", 0), "orkney": ("orkney", 0), "westray": ("westray", 0), "shortest": ("shortest", 0),
    "luckily": ("luckily", 0), "back": ("back", 0), "did": ("did", 0), "ask": ("ask", 0), "open": ("open", 0),
}
LINES = [
    (None, "Get comfortable. This flight is 1.7 miles."),
    (("mask", 0), "Mask down. Pillow on. Slippers."),
    (("and", 0), "And now, a nice sandwich."),
    (("too", 0), "Too late. You have landed, after about a minute in the air."),
    (("westray", 0), "Westray to Papa Westray, in Orkney: the shortest scheduled flight there is."),
    (("luckily", 0), "Luckily, there is a way back."),
    (("did", 0), "Did your snack outlast your trip? Ask a chat for a cartoon."),
]


def cue(word: tuple[str, int] | None, off: int = 0):
    """A word cue of the scene, or its start."""
    return "start" if word is None else {"word": word[0], "nth": word[1], "off": off}


def scene() -> dict:
    """The scene: the picture, then the captions, each held until the next arrives."""
    captions = []
    for i, (word, text) in enumerate(LINES):
        until = cue(LINES[i + 1][0], -5) if i + 1 < len(LINES) else "end"
        captions.append({"id": f"c{i}", "kind": "caption", "at": cue(word, -2), "until": until, "text": text})
    return {
        "size": "1080x1920",
        "fps": 30,
        "voice": "voice.wav",
        "timing": "timing.json",
        "voice_start": 0,
        "tail": 1.6,
        "music": {"file": "bed.wav", "gain": 1.0},
        "sounds": "none",
        "style": "hop",
        "world": {"setting": "space"},
        "cast": {},
        "beats": [{"at": "start", "title": "The flight that is over before the sandwich"}],
        "camera": [{"at": "start", "view": {"at": "center", "zoom": 1.0}}],
        "elements": [
            {"id": "show", "kind": "shorthop", "at": "start", "until": "end", "cues": {**{k: cue(v) for k, v in CUES.items()}, "landed": cue(("too", 0), -7)}},
            *captions,
        ],
    }


(HERE / "scene.json").write_text(json.dumps(scene(), indent=1))
