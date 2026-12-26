# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Draw V18's hill and pond and write its scene beside this file: a coyote, the moon, and its reflection."""

import json
import random
from pathlib import Path

from PIL import Image, ImageDraw

HERE = Path(__file__).parent
RIM, WATER, MOON, HILL = (196, 214, 222), (29, 47, 82), (246, 238, 214), (128, 100, 86)


def hill() -> None:
    """The highest hill: a torn-paper mound with a flat top to stand on."""
    art = Image.new("RGBA", (1300, 600))
    d = ImageDraw.Draw(art)
    edge = [(0, 600), (260, 330), (450, 90), (560, 20), (760, 25), (880, 130), (1060, 370), (1300, 600)]
    d.polygon(edge, fill=HILL)
    d.line(edge[:-1] + [edge[-1]], fill=RIM, width=6, joint="curve")
    art.save(HERE / "hill.png")


def crescent(size: int) -> Image.Image:
    """The sky's crescent again, as the mask of its reflection."""
    mask = Image.new("L", (size, size))
    d = ImageDraw.Draw(mask)
    d.ellipse((0, 0, size - 1, size - 1), fill=255)
    d.ellipse((size * 0.3, -size * 0.08, size * 1.22, size * 0.82), fill=0)
    return mask


def pond(name: str, broken: bool) -> None:
    """The pond with the moon whole in it, or `broken` into drifting slices."""
    art = Image.new("RGBA", (900, 250))
    d = ImageDraw.Draw(art)
    d.ellipse((4, 4, 896, 246), fill=WATER, outline=RIM, width=9)
    moon = crescent(190).resize((200, 170)).transpose(Image.Transpose.FLIP_TOP_BOTTOM)
    if not broken:
        art.paste(Image.new("RGB", moon.size, MOON), (400, 40), moon)
    else:
        rng = random.Random(4)
        for row in range(0, 170, 24):
            piece = moon.crop((0, row, 200, row + 17))
            art.paste(Image.new("RGB", piece.size, MOON), (400 + rng.randint(-170, 170), 40 + row), piece)
        for r in (130, 250, 370):
            d.ellipse((500 - r, 125 - r * 0.28, 500 + r, 125 + r * 0.28), outline=RIM, width=6)
    art.save(HERE / name)


def cue(word: str, off: int = 0, nth: int = 0) -> dict:
    """A cue on the `nth` time `word` is said, `off` frames from it."""
    return {"word": word, "off": off, "nth": nth}


def scene() -> dict:
    """The whole scene, every move on the word that names it."""
    els: list[dict] = []

    def add(id: str, kind: str, at, until="end", **more) -> None:
        els.append({"id": id, "kind": kind, "at": at, "until": until, **more})

    def say(id: str, at, until, text: str, **more) -> None:
        add(id, "caption", at, until, text=text, **more)

    to_hill, to_pond = cue("so", -8), cue("landed", -14)
    add("night", "scene", "start", setting="desert", time="night", transition="cut")
    add("climb", "scene", to_hill, setting="desert", time="night", seed=1, transition="page", dur=16)
    add("water", "scene", to_pond, setting="desert", time="night", seed=1, transition="page", dur=16)

    def jump(at, to="center") -> dict:
        return {"at": at, "do": "jump", "to": to}

    add("c1", "actor", "start", to_hill, who="c", place="center", actions=[
        jump("start"), jump(cue("wanted")), jump(cue("every")), jump(cue("jumped", -2)),
        {"at": cue("missed"), "do": "sit", "seat": False}, {"at": cue("missed", 2), "expression": "sad"},
    ])
    add("hill", "prop", to_hill, to_pond, file="hill.png", height=1.15, place="center", arrive="cut", sound="none")
    add("c2", "actor", to_hill, cue("fell", -1), who="c", place="center", dy=-330, actions=[
        jump(cue("climbed", -4)), jump(cue("jumped", -2, 1)),
    ])
    # A four-legged puppet's own fall barely reads, so the tumble is stepped down the hillside in cut positions.
    steps = [(-2, "center+0.1", -290), (1, "center+0.25", -210), (4, "center+0.4", -120), (7, "center+0.5", 0)]
    for i, (off, place, dy) in enumerate(steps):
        end = cue("fell", steps[i + 1][0]) if i + 1 < len(steps) else to_pond
        add(f"fall{i}", "actor", cue("fell", off), end, who="c", place=place, dy=dy,
            actions=[{"at": cue("fell", off), "do": "fall"}, {"at": cue("fell", off), "expression": "surprised"}])
    add("p1", "prop", to_pond, cue("broke"), file="pond.png", height=1.3, place="center+0.35", dy=-0.3, arrive="cut", sound="none")
    add("p2", "prop", cue("broke"), cue("came", -4), file="broken.png", height=1.3, place="center+0.35", dy=-0.3, arrive="cut", sound="pop")
    add("p3", "prop", cue("came", -4), file="pond.png", height=1.3, place="center+0.35", dy=-0.3, arrive="cut", sound="pop")
    add("c3", "actor", to_pond, who="c", place=[1200, 800], actions=[
        jump(cue("landed", 0), "center-0.4"),
        {"at": cue("there"), "expression": "surprised"}, {"at": cue("paws"), "expression": "happy"},
        jump(cue("grabbed", -4), "center+0.25"), jump(cue("pieces", -2), "center-0.4"),
        {"at": cue("pieces", 16), "expression": "sad"},
        {"at": cue("sat", -6), "do": "sit", "seat": False}, {"at": cue("still"), "expression": "neutral"},
        {"at": cue("back"), "expression": "happy"},
    ])
    say("t1", "start", cue("every", -3), "A coyote wanted the moon.")
    say("t2", cue("every"), to_hill, "Every night he jumped for it, and missed.")
    say("t3", cue("so", 6), cue("jumped", -8, 1), "So he climbed the highest hill.")
    say("t4", cue("jumped", -4, 1), to_pond, "He jumped, and he fell.")
    say("t5", cue("landed", -4), cue("there", -8), "He landed beside a still pond.")
    say("t6", cue("there", -5), cue("grabbed", -8), "And there was the moon, right at his paws.")
    say("t7", cue("grabbed", -4), cue("sat", -14), "He grabbed it. It broke to pieces.")
    say("t8", cue("sat", -10), cue("some", -5), "So he sat very still, and it came back.")
    say("t9", cue("some", -2), cue("tell", -5), "Some things stay only if you let them be.", italic=True)
    say("t10", cue("tell", -2), "end", "Tell your own fable at moody.tools")
    add("flies", "weather", cue("back"), type="fireflies")

    def view(at, zoom: float, dur: int, x: float = 0.0) -> dict:
        return {"at": at, "view": {"at": f"center{x:+}" if x else "center", "zoom": zoom}, "dur": dur, "ease": "smoother"}

    camera = [
        {"at": "start", "view": {"at": "center", "zoom": 1.25}},
        view(cue("every"), 1.1, 40),
        view(cue("missed"), 1.45, 30),
        view(to_hill, 1.1, 1),
        view(to_pond, 1.1, 1, -0.05),
        view(cue("there"), 1.22, 50, 0.05),
        view(cue("pieces"), 1.12, 24),
        view(cue("sat"), 1.3, 70, 0.02),
        view(cue("some"), 1.12, 60),
        view(cue("tell"), 1.2, 40),
        view(cue("dot"), 1.34, 55),
    ]
    return {
        "size": "1080x1920", "fps": 30, "voice": "voice.wav", "timing": "timing.json", "voice_start": 0, "tail": 1.3,
        "music": None, "sounds": "synth", "style": "theater", "world": {},
        "cast": {"c": {"kind": "fox", "color": "ochre", "size": 1.1}},
        "beats": [{"at": "start", "title": "Want"}, {"at": to_hill, "title": "Hill"}, {"at": to_pond, "title": "Pond"},
                  {"at": cue("some"), "title": "Turn"}],
        "camera": camera, "elements": els,
    }


if __name__ == "__main__":
    hill()
    pond("pond.png", False)
    pond("broken.png", True)
    (HERE / "scene.json").write_text(json.dumps(scene(), indent=1))
