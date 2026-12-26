# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Write V17's scene beside this file: the planets' years as charts that build, ending on Venus."""

import json
from pathlib import Path

SOURCE = "NASA Planetary Fact Sheet (NSSDCA)"
# Inset from the top and the right of the panel, which the apps' own buttons and bars cover.
AREA = [0.02, 0.07, 0.89, 0.89]


def cue(word: str, off: int = 0, nth: int = 0) -> dict:
    """A cue on the `nth` time `word` is said, `off` frames from it."""
    return {"word": word, "off": off, "nth": nth}


def chart(id: str, kind: str, at, place: str, **more) -> dict:
    """One chart that stays on its panel to the end."""
    return {"id": id, "kind": kind, "at": at, "until": "end", "place": place, "area": AREA, **more}


def scene() -> dict:
    """The whole scene."""

    def row(label: str, value: float, at: dict) -> dict:
        return {"label": label, "value": value, "at": at}

    def move(at: dict, view: str) -> dict:
        return {"at": at, "view": view, "dur": 16, "ease": "smoother"}

    def drift(at: dict, panel: str, dur: int) -> dict:
        """A slow push into a panel, so it never stands still while a number is heard."""
        return {"at": at, "view": {"at": panel, "zoom": 1.04}, "dur": dur, "ease": "linear"}

    elements = [
        chart("q", "headline", "start", "hook", kicker="The riddle", per_letter=0.3,
              text="On one planet, a single *spin* outlasts the *whole year.*"),
        chart("days", "bars", cue("mercury", -10), "days", kicker="One trip around the Sun", title="A year, in days",
              source=SOURCE, delay=2, data=[
                  row("Mercury", 88, cue("mercury")), row("Venus", 225, cue("venus")),
                  row("Earth", 365, cue("earth")), row("Mars", 687, cue("mars"))]),
        chart("years", "bars", cue("now", -4), "years", kicker="Farther out", title="A year, in Earth years",
              source=SOURCE, highlight="Neptune", delay=2, data=[
                  row("Earth", 1, cue("years", -4)), row("Jupiter", 12, cue("jupiter")),
                  row("Saturn", 29, cue("saturn")), row("Uranus", 84, cue("uranus")),
                  row("Neptune", 165, cue("neptune"))]),
        chart("spin", "compare", cue("slow", -12), "venus", title="Venus", deck="In Earth days", source=SOURCE,
              change="+18 days",
              left={"label": "Its year", "value": 225, "at": cue("venus", 0, 1)},
              right={"label": "One spin", "value": 243, "at": cue("turn", -2)}),
        chart("end", "headline", cue("chart", -4), "end", kicker="Your turn", per_letter=0.4,
              text="Chart your own story at *moody.tools*"),
    ]
    camera = [
        {"at": "start", "view": "hook"},
        drift(cue("on", 8), "hook", 70),
        move(cue("mercury", -16), "days"),
        drift(cue("mercury", 2), "days", 210),
        move(cue("now", -8), "years"),
        drift(cue("now", 10), "years", 220),
        move(cue("slow", -16), "venus"),
        drift(cue("slow", 2), "venus", 100),
        move(cue("chart", -12), "end"),
        drift(cue("chart", 6), "end", 120),
    ]
    return {
        "size": "1080x1920", "fps": 30, "voice": "voice.wav", "timing": "timing.json", "voice_start": 0, "tail": 1.3,
        "music": None, "sounds": "synth", "style": "chart", "cast": {},
        "world": {"panels": ["hook", "days", "years", "venus", "end"]},
        "beats": [{"at": "start", "title": "Riddle"}, {"at": cue("mercury"), "title": "Days"},
                  {"at": cue("now"), "title": "Years"}, {"at": cue("slow"), "title": "Venus"},
                  {"at": cue("chart"), "title": "Make yours"}],
        "camera": camera, "elements": elements,
    }


if __name__ == "__main__":
    (Path(__file__).parent / "scene.json").write_text(json.dumps(scene(), indent=1))
