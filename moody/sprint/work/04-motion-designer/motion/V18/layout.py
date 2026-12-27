# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Write V18's scene beside this file: a coyote, the moon, and its reflection."""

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
        add(id, "caption", at, until, text=text, **{"size": 72, **more})

    to_hill, to_pond = cue("so", -8), cue("landed", -14)
    add("night", "scene", "start", setting="desert", time="night", transition="cut")
    add("climb", "scene", to_hill, setting="desert", time="night", seed=1, transition="page", dur=16)
    add("shore", "scene", to_pond, setting="desert", time="night", seed=1, transition="page", dur=16)

    def jump(at, to="center") -> dict:
        return {"at": at, "do": "jump", "to": to}

    add("c1", "actor", "start", to_hill, who="c", place="center", actions=[
        jump("start"), jump(cue("wanted")), jump(cue("every")), jump(cue("jumped", -2)),
        {"at": cue("missed"), "do": "sit", "seat": False}, {"at": cue("missed", 2), "expression": "sad"},
    ])
    add("hill", "hill", to_hill, to_pond)
    add("c2", "actor", to_hill, cue("fell", -6), who="c", place="center+0.0", dy=-605, actions=[
        jump(cue("climbed", -4), "center+0.05"), jump(cue("jumped", -2, 1), "center+0.12"),
    ])
    add("fall", "tumble", cue("fell", -6), to_pond, who="c", place="center", dy=-605,
        actions=[{"at": cue("fell", -6), "do": "fall"}, {"at": cue("fell", -6), "expression": "surprised"}],
        from_point=[610, 790], to_point=[930, 1720], turns=2)
    add("water", "pond", to_pond, broken=cue("broke"), whole=cue("sat", 10))
    add("c3", "actor", to_pond, who="c", place="center-0.55", dy=-135, actions=[
        jump(cue("landed", 0), "center-0.55"),
        {"at": cue("there", -6), "face": "right"}, {"at": cue("there"), "expression": "surprised"}, {"at": cue("paws"), "expression": "happy"},
        jump(cue("grabbed", -4), "center+0.2"), jump(cue("pieces", -2), "center-0.6"),
        {"at": cue("pieces", 14), "face": "right"}, {"at": cue("pieces", 16), "expression": "sad"},
        {"at": cue("sat", -6), "do": "sit", "seat": False}, {"at": cue("still"), "expression": "neutral"},
        {"at": cue("back"), "expression": "happy"},
    ])
    say("t1", "start", cue("every", -3), "A coyote wanted\nthe moon.", arrive="cut")
    say("t2", cue("every"), to_hill, "Every night he jumped\nfor it, and missed.")
    say("t3", cue("so", 6), cue("jumped", -8, 1), "So he climbed\nthe highest hill.")
    say("t4", cue("jumped", -4, 1), to_pond, "He jumped, and he fell.")
    say("t5", cue("landed", -4), cue("there", -8), "He landed beside\na still pond.")
    say("t6", cue("there", -5), cue("grabbed", -8), "And there was the moon,\nright at his paws.", size=64)
    say("t7", cue("grabbed", -4), cue("sat", -14), "He grabbed it.\nIt broke to pieces.")
    say("t8", cue("sat", -10), cue("some", -5), "So he sat very still,\nand it came back.")
    say("t9", cue("some", -2), cue("tell", -5), "Some things stay only\nif you let them be.", italic=True)
    say("t10", cue("tell", -2), "end", "Tell your own fable\nat moody.tools")
    add("flies", "weather", cue("back"), type="fireflies")

    def view(at, zoom: float, dur: int, x: float = 0.0) -> dict:
        return {"at": at, "view": {"at": f"center{x:+}" if x else "center", "zoom": zoom}, "dur": dur, "ease": "smoother"}

    camera = [
        {"at": "start", "view": {"at": "center", "zoom": 1.25}},
        view(cue("every"), 1.1, 40),
        view(cue("missed"), 1.45, 30),
        view(to_hill, 1.0, 1),
    ]
    return {
        "size": "1080x1920", "fps": 30, "voice": "voice.wav", "timing": "timing.json", "voice_start": 0, "tail": 1.0,
        "music": None, "sounds": "synth", "style": "fable", "world": {},
        "cast": {"c": {"kind": "fox", "color": "ochre", "size": 1.1}},
        "beats": [{"at": "start", "title": "Want"}, {"at": to_hill, "title": "Hill"}, {"at": to_pond, "title": "Pond"},
                  {"at": cue("some"), "title": "Turn"}],
        "camera": camera, "elements": els,
    }


if __name__ == "__main__":
    (HERE / "scene.json").write_text(json.dumps(scene(), indent=1))
