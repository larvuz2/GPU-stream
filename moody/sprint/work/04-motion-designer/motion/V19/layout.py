# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Write V19's scene beside this file: a girl, her lantern, and a lighthouse that answers, every blink on a cue."""

import json
from pathlib import Path

HERE = Path(__file__).parent


def cue(word: str, off: int = 0, nth: int = 0) -> dict:
    """A cue on the `nth` time `word` is said, `off` frames from it."""
    return {"word": word, "off": off, "nth": nth}


def burst(word: str, count: int, off: int = 0, nth: int = 0, gap: int = 11) -> list[dict]:
    """`count` blinks, `gap` frames apart, the first on a word."""
    return [cue(word, off + i * gap, nth) for i in range(count)]


def scene() -> dict:
    """The whole scene, every move on the word that names it."""
    els: list[dict] = []

    def add(id: str, kind: str, at, until="end", **more) -> None:
        els.append({"id": id, "kind": kind, "at": at, "until": until, **more})

    def say(id: str, at, until, text: str, **more) -> None:
        add(id, "caption", at, until, text=text, size=78, **more)

    add("night", "scene", "start", setting="sea", time="night", seed=2, transition="cut")
    faster = [cue("faster", off) for off in (-4, 6, 14)] + [cue("faster", off, 1) for off in (-4, 3, 9, 15, 21)]
    blinks = [
        cue("empty", 2), *burst("blinked", 2), cue("fun", 4),
        *burst("blinked", 2, 2, 1), *burst("so", 3, 0, 0, 10),
        *faster, *burst("tide", 2, 0, 0, 20), *burst("ran", 3, 4, 0, 18),
        cue("lantern", -2), cue("lantern", 16), cue("sank", 4), cue("under", 8), cue("waves", 2), cue("waves", 20),
        cue("warning", -2), cue("warning", 12), cue("moody", 4),
    ]
    add("lamp", "lantern", "start", x=-110, flashes=[
        cue("the", 0), cue("flashed", 2), *burst("flashed", 2, 0, 1), *burst("flashed", 3, -2, 2, 9),
    ])

    add("sea", "tide", "start", stay=cue("tools", 6), flashes=blinks, hold=5, rise=[
        ["start", 190], [cue("stopped"), 130], [cue("faster"), 80], [cue("turned"), 35],
        [cue("closing"), 0], [cue("ran"), -35], [cue("sank"), -205], [cue("tell"), -220],
    ])
    add("light", "tower", "start", x=290, stay=cue("tools", 6), flashes=blinks, hold=5)

    def reach(at) -> list[dict]:
        return [{"at": at, "do": "point", "aim": -8}]

    add("n1", "actor", "start", cue("only", 2, 1), who="n", place="left+0.04", glow=True, actions=[
        *reach("start"), {"at": cue("blinked"), "expression": "surprised"}, {"at": cue("nell", -2), "do": "stand"},
        *reach(cue("flashed", -2)), {"at": cue("fun"), "expression": "happy"},
        *reach(cue("flashed", -4, 1)), {"at": cue("flashed", 0, 2), "expression": "happy"},
        {"at": cue("stopped", -6), "do": "stand"}, {"at": cue("did", 0, 1), "expression": "surprised"},
        {"at": cue("faster"), "expression": "scared"},
        {"at": cue("turned", -3), "face": "left"}, {"at": cue("tide", 8), "do": "point", "aim": -20},
        {"at": cue("ran", -4), "face": "right"}, {"at": cue("ran", -3), "do": "run", "to": "center+0.06"},
    ])
    add("n2", "actor", cue("only", 2, 1), who="n", place="center+0.06", dy=-62, glow=True, actions=[
        {"at": cue("only", 2, 1), "expression": "scared"},
        {"at": cue("lantern", -6), "face": "left"}, {"at": cue("lantern"), "expression": "sad"},
        {"at": cue("never", -4), "face": "right"}, {"at": cue("warning"), "expression": "surprised"},
        {"at": cue("tell"), "do": "wave"}, {"at": cue("tell"), "expression": "happy"},
    ])
    say("t1", "start", cue("nell", -4), "The empty lighthouse\nblinked back.", arrive="cut")
    say("t2", cue("nell", -1), cue("she", -4), "Nell had only\nflashed at it\nfor fun.")
    say("t3", cue("she", -1), cue("she", -4, 1), "She flashed twice.\nIt blinked twice.")
    say("t4", cue("she", -1, 1), cue("then", -4), "She flashed\nthree times.\nSo did it.")
    say("t5", cue("then", -1), cue("it", -4, 4), "Then Nell stopped.\nIt did not.")
    say("t6", cue("it", -1, 4), cue("so", -4, 1), "It blinked faster\nand faster.")
    say("t7", cue("so", -1, 1), cue("the", -4, 1), "So she turned\naround.")
    say("t8", cue("the", -1, 1), cue("she", -4, 3), "The tide was\nclosing in\nbehind her.")
    say("t9", cue("she", -1, 3), cue("her", -4, 1), "She ran for the\nlighthouse, and\nonly just made it.")
    say("t10", cue("her", -1, 1), cue("it", -4, 6), "Her lantern sank\nunder the waves.")
    say("t11", cue("it", -1, 6), cue("tell", -4), "It was never a game.\nIt was a warning.", italic=True)
    say("t12", cue("tell", -1), "end", "Tell your own\nstory at\nmoody.tools")

    def view(at, zoom: float, dur: int, place: str = "center") -> dict:
        return {"at": at, "view": {"at": place, "zoom": zoom}, "dur": dur, "ease": "smoother"}

    camera = [
        {"at": "start", "view": {"at": "center+0.06", "zoom": 1.12}},
        view(cue("nell"), 1.02, 50, "center"),
        view(cue("she"), 1.1, 60),
        view(cue("then"), 1.14, 50, "center+0.1"),
        view(cue("so", 0, 1), 1.04, 24, "center-0.08"),
        view(cue("ran"), 1.03, 36, "center+0.1"),
        view(cue("lantern"), 1.14, 40, "center"),
        view(cue("never"), 1.04, 30),
        view(cue("warning"), 1.12, 60, "center+0.1"),
    ]
    return {
        "size": "1080x1920", "fps": 30, "voice": "voice.wav", "timing": "timing.json", "voice_start": 0, "tail": 1.1,
        "music": None, "sounds": "synth", "style": "lamp", "world": {},
        "cast": {"n": {"kind": "person", "age": "child", "height": 1.15, "hair": {"style": "ponytail"},
                       "outfit": {"top": "dress", "colors": ["leaf", "cream"]}}},
        "beats": [{"at": "start", "title": "Answer"}, {"at": cue("then"), "title": "It goes on"},
                  {"at": cue("so", 0, 1), "title": "Tide"}, {"at": cue("never"), "title": "Warning"}],
        "camera": camera, "elements": els,
    }


if __name__ == "__main__":
    (HERE / "scene.json").write_text(json.dumps(scene(), indent=1))
