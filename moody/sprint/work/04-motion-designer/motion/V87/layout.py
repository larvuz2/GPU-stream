# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Write V87's scene beside this file: one drawn kind for the picture, and a paper caption for every spoken line."""

import json
from pathlib import Path

HERE = Path(__file__).parent

CUES = {
    "grew": ("grew", 0), "so": ("so", 0), "gently": ("gently", 0), "now": ("now", 0), "sighed": ("sighed", 0),
    "worse": ("worse", 0), "then": ("then", 0), "looked": ("looked", 0), "lifted": ("lifted", 0), "blew": ("blew", 1),
    "sword2": ("sword", 1), "perfect": ("perfect", 0), "cake": ("cake", 0), "who": ("who", 0),
}
LINES = [
    (None, "A dragon tried to blow out his candles."),
    (("they", 0), "They grew twice as tall."),
    (("so", 0), "So he blew very, very gently."),
    (("now", 0), "Now they touched the roof."),
    (("he", 1), "He sighed. That was worse."),
    (("then", 0), "Then a knight came in, sword drawn."),
    (("he", 2), "He looked at the candles."),
    (("he", 3), "He lifted his visor, and blew."),
    (("and", 1), "And the sword was perfect for cake."),
    (("who", 0), "Who has a birthday coming? Chat their party into a film like this."),
    (("open", 0), "Open moody.tools"),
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
        "tail": 0.35,
        "music": {"file": "bed.wav", "gain": 1.0},
        "sounds": "none",
        "style": "dragon",
        "world": {"setting": "space"},
        "cast": {},
        "beats": [{"at": "start", "title": "The dragon's birthday"}],
        "camera": [{"at": "start", "view": {"at": "center", "zoom": 1.0}}],
        "elements": [
            {"id": "party", "kind": "party", "at": "start", "until": "end", "cues": {k: cue(v) for k, v in CUES.items()}},
            *captions,
        ],
    }


(HERE / "scene.json").write_text(json.dumps(scene(), indent=1))
