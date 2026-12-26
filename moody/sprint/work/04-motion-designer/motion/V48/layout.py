# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Write V48's scene beside this file: a giant on a boy's wall, and the candle that shrinks it to a mouse."""

import json
from pathlib import Path

HERE = Path(__file__).parent


def cue(word: str, off: int = 0, nth: int = 0) -> dict:
    """A cue on the `nth` time `word` is said, `off` frames from it."""
    return {"word": word, "off": off, "nth": nth}


def scene() -> dict:
    """The whole scene, every move on the word that names it."""
    els: list[dict] = []

    def add(id: str, kind: str, at, until="end", **more) -> None:
        els.append({"id": id, "kind": kind, "at": at, "until": until, **more})

    def say(id: str, at, until, text: str, **more) -> None:
        add(id, "caption", at, until, text=text, size=78, **more)

    hidden, held = [330, -185], [55, -325]
    light = [
        ["start", hidden],
        [cue("lifted", -3), hidden],
        [cue("lifted", 14), held],
        [cue("shrink", -10), held],
        [cue("shrink", 30), [65, -350]],
    ]
    shadow = [
        ["start", [260, 0, 520, 0.1, 0]],
        [cue("giant", 10), [140, 0, 830, 0.5, 0]],
        [cue("ears", -4), [140, 0, 850, 0.45, 0]],
        [cue("sails", 6), [120, 0, 940, 0.35, 0]],
        [cue("raised", -2), [130, 0, 900, 0.1, 0]],
        [cue("raised", 14), [130, 0, 900, 1.0, 0]],
        [cue("only", -3), [130, 0, 900, 0.7, 0]],
        [cue("grew", 16), [40, 0, 1100, 1.0, 0]],
        [cue("shrink", -6), [40, 0, 1090, 0.9, 0]],
        [cue("door", -8), [140, -10, 790, 0.75, 0]],
        [cue("door", 8), [140, -10, 700, 0.65, 0]],
        [cue("bed", -8), [170, -60, 560, 0.5, 0.15]],
        [cue("bed", 8), [180, -80, 500, 0.45, 0.35]],
        [cue("smaller", -6, 2), [215, -120, 420, 0.35, 0.55]],
        [cue("otto", 10, 2), [250, -195, 330, 0.2, 1]],
        [cue("there", -4, 1), [270, -205, 300, 0, 1]],
    ]
    add(
        "sky", "scene", "start", setting="space", time="night", seed=1, transition="cut"
    )
    add(
        "room",
        "room",
        "start",
        shadow=shadow,
        light=light,
        mouse=cue("there", -2, 1),
        wash=cue("washing", -6),
    )
    add(
        "otto",
        "actor",
        "start",
        who="o",
        place="center-0.46",
        dy=0.55,
        glow=True,
        actions=[
            {"at": "start", "do": "sit", "seat": False},
            {"at": cue("giant"), "expression": "surprised"},
            {"at": cue("pulled", -4), "expression": "scared"},
            {"at": cue("every"), "expression": "surprised"},
        ],
        until=cue("so", -2),
    )
    add(
        "blanket",
        "blanket",
        "start",
        pull=[
            ["start", [50]],
            [cue("pulled", -2), [50]],
            [cue("pulled", 9), [125]],
            [cue("grew"), [150]],
            [cue("every", 0), [110]],
            [cue("so", -8), [110]],
            [cue("so", 2), [30]],
        ],
    )
    add(
        "otto2",
        "actor",
        cue("so", -2),
        who="o",
        place="center-0.40",
        glow=True,
        actions=[
            {"at": cue("so", -2), "do": "walk", "to": "center-0.05"},
            {"at": cue("lifted", -4), "do": "point", "aim": 8},
            {"at": cue("there", 0, 1), "expression": "surprised"},
            {"at": cue("goodnight", -4), "expression": "happy"},
        ],
    )
    add("candle", "candle", "start", light=light, seen=cue("lifted", -3))
    say(
        "t1", "start", cue("it", -4), "There was a giant\non Otto's wall.", arrive="cut"
    )
    say("t2", cue("it", -1), cue("it", -4, 1), "It had ears\nlike sails.")
    say("t3", cue("it", -1, 1), cue("otto", -4), "It raised two\nenormous hands.")
    say("t4", cue("otto", -1), cue("the", -4), "Otto pulled up\nhis blanket.")
    say("t5", cue("the", -1), cue("but", -4), "The giant\nonly grew.")
    say("t6", cue("but", -1), cue("so", -4), "But every shadow\nneeds a light.")
    say(
        "t7",
        cue("so", -1),
        cue("and", -4, 1),
        "So Otto crept out\nand lifted the candle.",
    )
    say("t8", cue("and", -1, 1), cue("smaller", -4), "And the giant\nbegan to shrink.")
    say("t9", cue("smaller", -1), cue("smaller", -4, 1), "Smaller than\nthe door.")
    say("t10", cue("smaller", -1, 1), cue("smaller", -4, 2), "Smaller than\nthe bed.")
    say("t11", cue("smaller", -1, 2), cue("there", -4, 1), "Smaller than\nOtto.")
    say(
        "t12",
        cue("there", -1, 1),
        cue("goodnight", -4),
        "There sat a mouse,\nwashing its face.",
    )
    say(
        "t13",
        cue("goodnight", -1),
        cue("open", -4),
        "“Goodnight,\ngiant.”",
        italic=True,
    )
    say("t14", cue("open", -1), "end", "Open moody.tools\nand tell your own.")

    def view(at, zoom: float, dur: int, place: str = "center") -> dict:
        return {
            "at": at,
            "view": {"at": place, "zoom": zoom},
            "dur": dur,
            "ease": "smoother",
        }

    camera = [
        {"at": "start", "view": {"at": "center+0.06", "zoom": 1.06}},
        view(cue("it"), 1.1, 50, "center+0.1"),
        view(cue("otto", 0), 1.28, 30, "center-0.3"),
        view(cue("the"), 1.0, 30),
        view(cue("so"), 1.08, 40, "center-0.1"),
        view(cue("and", 0, 1), 1.0, 40),
        view(cue("there", -6, 1), 1.75, 24, "center+0.34"),
        view(cue("goodnight", -4), 1.55, 30, "center+0.24"),
        view(cue("open", -4), 1.18, 40, "center+0.06"),
    ]
    return {
        "size": "1080x1920",
        "fps": 30,
        "voice": "voice.wav",
        "timing": "timing.json",
        "voice_start": 0,
        "tail": 1.0,
        "music": None,
        "sounds": "synth",
        "style": "giant",
        "world": {},
        "cast": {
            "o": {
                "kind": "person",
                "age": "child",
                "height": 1.12,
                "hair": {"style": "short"},
                "outfit": {"top": "shirt", "colors": ["cream", "stone"]},
            }
        },
        "beats": [
            {"at": "start", "title": "Giant"},
            {"at": cue("but"), "title": "The light"},
            {"at": cue("smaller"), "title": "Shrinking"},
            {"at": cue("there", 0, 1), "title": "Mouse"},
        ],
        "camera": camera,
        "elements": els,
    }


if __name__ == "__main__":
    (HERE / "scene.json").write_text(json.dumps(scene(), indent=1))
