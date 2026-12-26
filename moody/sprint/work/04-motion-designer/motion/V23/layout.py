# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Write V23's scene beside this file: a fox who sells the wind, a girl with a kite, and the wind that pays her back."""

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
        add(id, "caption", at, until, text=text, **{"size": 76, **more})

    add("meadow", "scene", "start", setting="field", time="day", transition="cut")
    add("mill", "windmill", "start", at_x=285, hub=520, wind=cue("then", 6))
    add("bag", "sack", "start", at_x=0, open=cue("opened", 4))
    add(
        "fox",
        "actor",
        "start",
        who="f",
        place="center+0.62",
        face="left",
        actions=[
            {"at": "start", "do": "jump", "to": "center+0.62"},
            {"at": "start", "expression": "happy"},
            {"at": cue("sold"), "do": "jump", "to": "center+0.62"},
            {"at": cue("opened", -6), "do": "jump", "to": "center+0.46"},
            {"at": cue("ran", -8), "do": "run", "to": "center+2.0"},
            {"at": cue("never", -4), "do": "run", "to": "center+0.66"},
            {"at": cue("never", -2), "face": "left"},
            {"at": cue("open", -2), "do": "sit", "seat": False},
            {"at": cue("never"), "expression": "sad"},
        ],
    )
    add(
        "girl",
        "actor",
        "start",
        who="g",
        place="center-0.38",
        actions=[
            {"at": "start", "expression": "neutral"},
            {"at": cue("paid", -4), "do": "point", "aim": 5},
            {"at": cue("opened", -8), "do": "stand"},
            {"at": cue("opened"), "expression": "happy"},
            {"at": cue("all"), "expression": "surprised"},
            {"at": cue("fell", 4), "expression": "sad"},
            {"at": cue("came", 4), "expression": "surprised"},
            {"at": cue("lifted"), "do": "point", "aim": 55},
            {"at": cue("lifted", 4), "expression": "happy"},
            {"at": cue("back", 0), "do": "jump", "to": "center-0.38"},
        ],
    )
    add(
        "kite",
        "kite",
        "start",
        start=[-285, -170, -28],
        hand=[-135, -240],
        aloft=cue("lifted", -6),
        moves=[
            [cue("fly", -4), 10, -200, -500, -12, 0],
            [cue("fly", 10), 14, -270, -170, -34, 0],
            [cue("puff", 0), 12, -90, -610, 8, 0],
            [cue("all", 4), 14, -240, -130, -75, 0],
            [cue("lifted", -6), 34, -230, -610, -14, 0],
            [cue("hills", -4), 30, -270, -660, -18, 0],
            [cue("back", 0), 22, -5, -465, 14, 150],
            [cue("open", -16), 22, -270, -660, -18, 150],
        ],
    )
    add("little", "puff", cue("puff", -2), cue("puff", 36), at_x=0)
    add("wind", "gusts", cue("came", -18), cue("never", 0))
    add("leaves", "weather", cue("came", -18), type="leaves", density=0.7)
    add(
        "money",
        "coin",
        "start",
        follow="fox",
        taken=cue("opened", -12),
        lost=cue("blew", -2),
        flight=34,
        arc=520,
        home=[-95, -330],
        start=[-118, -218],
        moves=[[cue("coin", -8), 16, 158, -175, 0, 240]],
    )

    say("t1", "start", cue("one", -3), "A fox sold\nthe wind.", arrive="cut", size=104)
    say("t2", cue("one"), cue("opened", -6), "One girl paid a coin\nto fly her kite.")
    say(
        "t3",
        cue("opened", -3),
        cue("her", -5, 1),
        "He opened the bag.\nPuff. That was all.",
    )
    say(
        "t4", cue("her", -2, 1), cue("then", -5), "Her kite fell,\nand the fox ran off."
    )
    say("t5", cue("then", -2), cue("it", -5), "Then the real\nwind came.", size=96)
    say("t6", cue("it", -2), cue("blew", -8), "It lifted her kite\nover the hills,")
    say("t7", cue("blew", -5), cue("wind", -8, 2), "and blew her coin\nright back.")
    say(
        "t8",
        cue("wind", -5, 2),
        cue("open", -5),
        "The wind was never\nhis to sell.",
        italic=True,
    )
    say("t9", cue("open", -2), "end", "Open\nmoody.tools", size=112)

    def view(at, zoom: float, dur: int, x: float = 0.0) -> dict:
        return {
            "at": at,
            "view": {"at": f"center{x:+}" if x else "center", "zoom": zoom},
            "dur": dur,
            "ease": "smoother",
        }

    camera = [
        {"at": "start", "view": {"at": "center+0.41", "zoom": 1.62}},
        view(cue("one", -8), 1.35, 26, -0.02),
        view(cue("opened", -6), 1.5, 24, 0.05),
        view(cue("ran", -10), 1.06, 24, 0.15),
        view(cue("then"), 1.08, 30, 0.1),
        view(cue("back", 2), 1.85, 20, -0.27),
        view(cue("never", -6), 1.12, 30, 0.08),
        view(cue("open"), 1.18, 70, 0.08),
    ]
    return {
        "size": "1080x1920",
        "fps": 30,
        "voice": "voice.wav",
        "timing": "timing.json",
        "voice_start": 0,
        "tail": 1.6,
        "music": None,
        "sounds": "synth",
        "style": "windseller",
        "world": {},
        "cast": {
            "f": {"kind": "fox", "color": "terracotta", "size": 1.2},
            "g": {
                "kind": "person",
                "age": "child",
                "height": 1.05,
                "skin": 3,
                "hair": {"style": "ponytail", "color": "charcoal"},
                "outfit": {"top": "dress", "colors": ["deep-blue", "cream"]},
            },
        },
        "beats": [
            {"at": "start", "title": "Sale"},
            {"at": cue("opened"), "title": "Puff"},
            {"at": cue("then"), "title": "Wind"},
            {"at": cue("wind", 0, 2), "title": "Moral"},
        ],
        "camera": camera,
        "elements": els,
    }


if __name__ == "__main__":
    (HERE / "scene.json").write_text(json.dumps(scene(), indent=1))
