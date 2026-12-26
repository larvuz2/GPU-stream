# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Write V45's scene.json: where each find is pinned, when it arrives, and where the camera looks.

The finds first stick out of the coat's pocket, and each leaves it as it is named, for its own place on the board,
so the pull back at "Nobody" shows the coat and all three at once.
"""

import json
from pathlib import Path

HERE = Path(__file__).parent


def word(text, off=0, nth=0):
    """A cue on a spoken word."""
    return {"word": text, "off": off, "nth": nth}


def piece(ident, name, place, size, at="start", until="end", **more):
    """A drawn object on the board."""
    return {"id": ident, "kind": "piece", "file": f"{name}.png", "place": place, "size": size, "at": at, "until": until, **more}


def rising(ident, name, path, size, at, end, until="end"):
    """An object that travels along a path."""
    return {"id": ident, "kind": "mover", "file": f"{name}.png", "path": path, "size": size, "at": at, "end": end,
            "until": until, "ease": "out", "arrive": "cut", "leave": "cut"}


def string(ident, start, finish):
    """Red string from the coat to a find."""
    return {"id": ident, "kind": "string", "from": start, "to": finish, "at": word("nobody", -2), "until": word("cross", -4, 1),
            "dur": 16, "weight": 9}


def caption(ident, text, at, until):
    """The spoken line, at the top of the frame."""
    return {"id": ident, "kind": "text", "text": text, "at": at, "until": until, "screen": [0.47, 0.19], "size": 52,
            "font": "label", "color": "on-sheet", "plate": "sheet", "pad": 26, "radius": 14, "arrive": "cut", "leave": "cut", "per_letter": 0}


def view(at, box, dur=16, **more):
    """A camera move to a box of the board."""
    return {"at": at, "view": {"box": box}, "dur": dur, **more}


SEA = (4200, 620)
TICKET, KEY, MAP = [100, 2050], [1380, 2050], [750, 2300]

finds = [
    rising("t0", "ticket", [[760, 1010], [530, 880]], 440, "start", {"frame": 16}, word("ticket", -4)),
    rising("k0", "key", [[850, 990], [760, 760]], 440, "start", {"frame": 20}, word("key", -4)),
    rising("m0", "map", [[900, 1030], [990, 940]], 440, "start", {"frame": 24}, word("map", -4)),
]

elements = [
    piece("coat", "coat", [750, 900], 1100, arrive="cut"),
    *finds,
    piece("pocket", "pocket", [887, 1170], 360, arrive="cut"),
    piece("ticket", "ticket", TICKET, 900, at=word("ticket", -4), until=word("saturday", -2), angle=-4),
    piece("punched", "punched", TICKET, 900, at=word("saturday", -2), angle=-4, arrive="cut"),
    piece("key", "key", KEY, 880, at=word("key", -4), angle=5),
    piece("map", "map", MAP, 960, at=word("map", -4), angle=-2),
    string("s1", [600, 960], [100, 1640]),
    string("s2", [900, 960], [1360, 1660]),
    string("s3", [750, 1300], [750, 1860]),
    piece("wall", "lockers", [2500, 2000], 1400, at=word("cross", 2), until=word("opens", -2), arrive="cut"),
    piece("open", "open", [2500, 2000], 1400, at=word("opens", -2), arrive="cut"),
    piece("note", "note", [2500, 3900], 900, at=word("note", -4), angle=3),
    rising("train", "train", [[-700, 2670], [620, 2670]], 760, word("so", 8), word("train", 4, 1), until=word("train", 2, 1)),
    piece("sea", "sea", [SEA[0], SEA[1]], 1400, at=word("train", 2, 1), arrive="cut"),
    rising("tail", "tail", [[SEA[0], SEA[1] + 290], [SEA[0], SEA[1] - 40]], 820, word("train", 12, 1), word("made", 6)),
    piece("water", "water", [SEA[0], SEA[1] + 447], 1037, at=word("train", 2, 1), arrive="cut"),
    caption("c1", "My secondhand coat\ncame with three things.", "start", word("a", -2, 0)),
    caption("c2", "A train ticket\nto Pellow Bay.\nNever punched.", word("a", -2, 0), word("a", -2, 1)),
    caption("c3", "A small brass key,\nnumber seventeen.", word("a", -2, 1), word("and", -2)),
    caption("c4", "And a map of our\nown station, with\none red cross.", word("and", -2), word("nobody", -3)),
    caption("c5", "Nobody drops all three\nby accident.", word("nobody", -3), word("the", -3)),
    caption("c6", "The cross marks\na wall of lockers.", word("the", -3), word("locker", -3)),
    caption("c7", "Locker seventeen\nstill opens.", word("locker", -3), word("inside", -3)),
    caption("c8", "Inside are binoculars,\nand a note.", word("inside", -3), word("i", -3)),
    caption("c9", "I never got to\nsee the whales.\nPlease go for me.", word("i", -3), word("so", -3)),
    caption("c10", "So on Saturday,\nI took the train.", word("so", -3), word("this", -3)),
    caption("c11", "This story is made up.", word("this", -3), word("open", -3)),
    caption("c12", "Open moody.tools", word("open", -3), "end"),
]

camera = [
    {"at": "start", "view": {"box": [330, 420, 1210, 1420]}},
    {"at": {"frame": 1}, "punch": 1.1, "dur": 60},
    view(word("ticket", -10), [-240, 1330, 440, 2540]),
    {"at": word("pellow", 0), "punch": 1.08, "dur": 50},
    view(word("key", -10), [1050, 1340, 1710, 2520], arc=0.2),
    {"at": word("number", 0), "punch": 1.08, "dur": 40},
    view(word("map", -10), [380, 1520, 1120, 2800], arc=0.2),
    {"at": word("station", 0), "punch": 1.06, "dur": 40},
    view(word("nobody", -6), [-220, -300, 1720, 2800], dur=18),
    {"at": word("drops", 0), "punch": 1.08, "dur": 70},
    view(word("cross", -6, 1), [620, 2060, 1100, 2800], dur=18),
    view(word("wall", -6), [2030, 920, 2970, 2720], dur=16),
    view(word("locker", -4), [2250, 1340, 2750, 2090], dur=16),
    {"at": word("opens", -2), "punch": 1.1, "dur": 24},
    view(word("inside", -4), [2330, 1510, 2670, 1990], dur=20),
    view(word("note", -6), [2060, 3150, 2940, 4360], dur=18),
    {"at": word("never", 0, 1), "punch": 1.1, "dur": 90},
    view(word("so", -4), [-240, 1340, 440, 2560], dur=18),
    view(word("train", 2, 1), [SEA[0] - 440, SEA[1] - 660, SEA[0] + 440, SEA[1] + 660], dur=1),
    {"at": word("train", 6, 1), "punch": 1.1, "dur": 150},
]

scene = {
    "size": "1080x1920", "fps": 30, "voice": "voice.wav", "timing": "timing.json", "voice_start": 0, "tail": 1.0,
    "music": None, "sounds": "synth", "world": {}, "cast": {}, "style": "board", "camera": camera,
    "beats": [{"at": "start", "title": "Hook"}, {"at": word("nobody"), "title": "Web"},
              {"at": word("locker"), "title": "Locker"}, {"at": word("so"), "title": "Answer"}],
    "elements": elements,
}

if __name__ == "__main__":
    (HERE / "scene.json").write_text(json.dumps(scene, indent=1) + "\n")
