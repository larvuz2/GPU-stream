# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Write V24's scene.json: the cues the picture moves on, where the camera looks, and the captions."""

import json
from pathlib import Path

HERE = Path(__file__).parent


def word(text: str, off: int = 0, nth: int = 0) -> dict:
    """A cue on the `nth` time `text` is said, `off` frames from it."""
    return {"word": text, "off": off, "nth": nth}


def caption(ident: str, text: str, at, until) -> dict:
    """The spoken line, at the top of the frame."""
    return {"id": ident, "kind": "caption", "text": text, "at": at, "until": until, "size": 82, "arrive": "cut", "leave": "cut"}


CUES = {
    "in1": {"frame": -3}, "in2": word("knocking"), "in3": word("inside"),
    "snow": word("ada", -3), "hearth": word("and", -2), "set": word("and", -2),
    "k1": word("knocked"), "k2": word("three"), "k3": word("times", 2), "k4": word("crack", -3),
    "crack": word("crack"), "eye": word("something", -12), "hatch": word("baby", -2), "sneeze": word("sneezed"),
    "laugh": word("laughed", -10), "door1": word("knocked", -2, 1), "door2": word("much", -2),
    "door3": word("much", -1, 1), "door4": word("louder", 2), "mother": word("mother", -6), "end": word("open", -4),
}

CAMERA = [
    ["in3", 560, 1130, 1.75, 1.0],
    ["snow", 520, 1225, 1.45, 0],
    ["snow", 560, 1240, 1.6, 2.2],
    ["hearth", 540, 1190, 1.15, 0],
    ["hearth", 570, 1190, 1.22, 1.7],
    ["k1", 560, 1150, 1.7, 0.3],
    ["crack", 570, 1120, 1.9, 1.0],
    ["eye", 565, 1105, 2.25, 0.9],
    ["hatch", 520, 1030, 1.55, 0.25],
    ["sneeze", 690, 1020, 1.45, 0.4],
    ["laugh", 420, 1080, 1.45, 0.6],
    ["door1", 100, 1090, 1.15, 0.45],
    ["door2", 20, 1070, 1.3, 0.3],
    ["door4", 80, 1070, 1.2, 0.4],
    ["mother", 545, 950, 1.14, 0.6],
    ["end", 545, 970, 1.11, 1.5],
]

SCENE = {
    "size": "1080x1920", "fps": 30, "voice": "voice.wav", "timing": "timing.json", "voice_start": 0, "tail": 1.4,
    "music": None, "sounds": "synth", "style": "knock", "world": {"setting": "room", "time": "night"}, "cast": {},
    "beats": [{"at": "start", "title": "Knock"}, {"at": word("ada"), "title": "Found"},
              {"at": word("crack"), "title": "Hatch"}, {"at": word("then"), "title": "Outside"}],
    "elements": [
        {"id": "story", "kind": "story", "at": "start", "until": "end", "cues": CUES, "camera": CAMERA},
        caption("c1", "Someone is knocking\nfrom inside.", "start", word("ada", -3)),
        caption("c2", "Ada found the egg\nin the snow,", word("ada", -3), word("and", -2)),
        caption("c3", "and set it\nby the fire.", word("and", -2), word("at", -3)),
        caption("c4", "At midnight,\nit knocked\nthree times.", word("at", -3), word("a", -3)),
        caption("c5", "A crack ran\ndown the shell.", word("a", -3), word("something", -12)),
        caption("c6", "Something\nlooked out.", word("something", -12), word("baby", -6)),
        caption("c7", "A baby dragon!", word("baby", -6), word("it", -3, 2)),
        caption("c8", "It sneezed,\nand Ada laughed.", word("it", -3, 2), word("then", -3)),
        caption("c9", "Then someone knocked\nfrom outside.", word("then", -3), word("much", -3)),
        caption("c10", "Much, much louder.", word("much", -3), word("its", -3)),
        caption("c11", "Its mother\nhad come to\ntake it home.", word("its", -3), word("open", -3)),
        caption("c12", "Open moody.tools", word("open", -3), "end"),
    ],
}

if __name__ == "__main__":
    (HERE / "scene.json").write_text(json.dumps(SCENE, indent=1) + "\n")
