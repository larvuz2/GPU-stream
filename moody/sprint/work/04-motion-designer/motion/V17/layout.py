# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Write V17's scene beside this file: a riddle about a spin, the inner planets' years, and Venus."""

import json
from pathlib import Path

SOURCE = "Source: NASA Planetary Fact Sheet (NSSDCA), in Earth days"
GREY, GREEN = [178, 172, 162], [30, 150, 110]


def cue(word: str, off: int = 0, nth: int = 0) -> dict:
    """A cue on the `nth` time `word` is said, `off` frames from it."""
    return {"word": word, "off": off, "nth": nth}


def scene() -> dict:
    """The whole scene, held on one shot so that the drawings and the words share screen pixels."""
    els: list[dict] = []

    def add(id: str, kind: str, at, until="end", **more) -> None:
        els.append({"id": id, "kind": kind, "at": at, "until": until, **more})

    def text(id: str, at, until, words: str, x: int, y: int, size: int, **more) -> None:
        add(id, "text", at, until, text=words, screen=[x / 1080, y / 1920], size=size, arrive="cut", leave="cut", sound="none",
            **{"font": "title", **more})

    days, turn, end = cue("mercury", -8), cue("so", -6), cue("chart", -6)
    named = [cue("mercury"), cue("venus"), cue("earth"), cue("mars")]

    text("hook", "start", days, "On one planet,\na single spin\noutlasts the year.", 515, 440, 82)
    add("riddle", "riddle", "start", days)

    text("title", days, turn, "One trip around the Sun", 495, 310, 66)
    add("sky", "orrery", days, turn, center=[515, 750], named=named)
    rows = (("Mercury", 88, "mercury"), ("Venus", 225, "venus"), ("Earth", 365, "earth"), ("Mars", 687, "mars"))
    for i, (name, value, word) in enumerate(rows):
        y = 1180 + i * 82
        width = round(value / 687 * 520)
        text(f"n{i}", cue(word), turn, name, 170, y + 24, 42)
        add(f"b{i}", "bar", cue(word), turn, x=300, y=y, grow=[[cue(word), width]], color=GREEN if name == "Venus" else GREY)
        text(f"v{i}", cue(word, 14), turn, str(value), 300 + width + 60, y + 24, 48)
    text("source", days, turn, SOURCE, 500, 1525, 25, font="label")

    text("name", turn, end, "Venus", 515, 320, 110)
    add("globe", "venus", turn, end, center=[515, 690], r=270)
    scale = 800 / 243
    year, spin = round(225 * scale), 800
    text("yl", turn, end, "Its year: 225 days", 515, 1040, 58)
    add("yb", "bar", turn, end, x=110, y=1095, h=90, grow=[[cue("venus", 0, 1), year]], color=GREY)
    text("sl", cue("turn", -4), end, "One spin: 243 days", 515, 1255, 58)
    add("sb", "bar", cue("turn", -4), end, x=110, y=1310, h=90, dur=30, color=GREEN,
        grow=[[cue("takes"), year - 40], [cue("eighteen"), spin]])
    add("edge", "mark", cue("eighteen", -6), end, x=110 + year, y0=1075, y1=1420)
    text("plus", cue("eighteen", -2), end, "+18 days", 770, 1450, 72, color="accent")
    text("source2", turn, end, SOURCE, 495, 1520, 24, font="label")

    text("cta", end, "end", "Chart your own\nstory at\nmoody.tools", 515, 500, 104)
    add("sky2", "orrery", end, center=[515, 1140], size=0.95)

    return {
        "size": "1080x1920", "fps": 30, "voice": "voice.wav", "timing": "timing.json", "voice_start": 0, "tail": 1.0,
        "music": None, "sounds": "synth", "style": "orbit", "cast": {}, "world": {"panels": ["one"]},
        "beats": [{"at": "start", "title": "Riddle"}, {"at": cue("mercury"), "title": "Years"},
                  {"at": cue("so"), "title": "Venus"}, {"at": cue("chart"), "title": "Make yours"}],
        "camera": [{"at": "start", "view": "one"}], "elements": els,
    }


if __name__ == "__main__":
    (Path(__file__).parent / "scene.json").write_text(json.dumps(scene(), indent=1))
