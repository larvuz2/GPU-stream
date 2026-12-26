# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Write three pairs of scenes that differ in one thing: whether a drawn mark shows the relation a line claims.

Run beside `motion/`; `-1` folders are without the marks and `-2` with them.
"""

import json
import shutil
from pathlib import Path

from PIL import Image, ImageDraw

HERE = Path(__file__).parent
S = 4  # supersampling of the figures


def figure(path: Path, legs: str = "stand", arms: str = "down", shirt: str = "#2F6FEB") -> None:
    """A flat child, 200 by 400 at 1x: a round head, a shirt, and four thick limbs."""
    im = Image.new("RGBA", (200 * S, 400 * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    ink, skin, width = "#1E1E24", "#C98F62", 26 * S

    def limb(points: list[tuple[int, int]], color: str) -> None:
        pts = [(x * S, y * S) for x, y in points]
        d.line(pts, fill=color, width=width, joint="curve")
        for x, y in pts:
            d.ellipse([x - width / 2, y - width / 2, x + width / 2, y + width / 2], fill=color)

    feet = {"stand": [[(82, 250), (80, 384)], [(118, 250), (120, 384)]], "jump": [[(85, 250), (40, 290), (22, 340)], [(115, 250), (165, 285), (176, 335)]]}[legs]
    for leg in feet:
        limb(leg, ink)
    hands = {"down": [[(66, 160), (44, 250)], [(134, 160), (156, 250)]], "up": [[(66, 160), (22, 105)], [(134, 160), (178, 105)]]}[arms]
    for arm in hands:
        limb(arm, skin)
    d.rounded_rectangle([56 * S, 138 * S, 144 * S, 266 * S], 26 * S, fill=shirt)
    d.ellipse([42 * S, 8 * S, 158 * S, 124 * S], fill=ink)
    d.ellipse([52 * S, 28 * S, 148 * S, 124 * S], fill=skin)
    for x in (82, 118):
        d.ellipse([(x - 6) * S, 70 * S, (x + 6) * S, 84 * S], fill=ink)
    im.resize((400, 800), Image.Resampling.LANCZOS).save(path)


def cue(word: str, off: int = 0, nth: int = 0) -> dict:
    """A cue `off` frames from the `nth` time `word` is said."""
    return {"word": word, "off": off, "nth": nth}


def drift(at: dict, box: list, dur: int) -> dict:
    """A slow move of the camera to `box`, so that nothing stands quite still."""
    return {"at": at, "view": {"box": box}, "dur": dur, "ease": "smooth"}


class Scene:
    """One scene being written; `mark` adds an element in the marked version alone."""

    def __init__(self, marked: bool) -> None:
        """Start empty."""
        self.marked, self.els, self.n = marked, [], 0

    def add(self, kind: str, at, until="end", **more) -> None:
        """Add an element to both versions."""
        self.n += 1
        self.els.append({"id": f"e{self.n}", "kind": kind, "at": at, "until": until, **more})

    def mark(self, at, until, points: list, **more) -> None:
        """Add a red line in the marked version."""
        if self.marked:
            self.add("ink", at, until, shape=more.pop("shape", "path"), points=points, color="red", wobble=0.4, smooth=False, **{"weight": 9, "dur": 12, **more})

    def span(self, at, until, a: list, b: list, tick: float = 20, **more) -> None:
        """A dimension line from `a` to `b`, level or upright, with a tick across each end."""
        level = a[1] == b[1]
        self.mark(at, until, [a, b], **more)
        for x, y in (a, b):
            self.mark(at, until, [[x, y - tick], [x, y + tick]] if level else [[x - tick, y], [x + tick, y]], **{**more, "dur": 4, "sound": "none"})

    def captions(self, lines: list[tuple]) -> None:
        """The spoken lines, one at a time, at the top."""
        for (text, at), after in zip(lines, [*(at for _, at in lines[1:]), "end"]):
            self.add("text", at, after, screen=[0.47, 0.178], text=text, size=70, width=860, align="center", font="title", per_letter=0.4, sound="none")

    def save(self, name: str, beats: list, camera: list) -> None:
        """Write the scene, its voice, and its word times."""
        out = HERE / "motion" / f"{name}-{2 if self.marked else 1}"
        shutil.copy(HERE / f"{name}.wav", out / "voice.wav")
        (out / "script.txt").write_text((HERE / f"{name}.txt").read_text())
        for pose, legs, arms in (("stand", "stand", "down"), ("jump", "jump", "up"), ("cheer", "stand", "up")):
            figure(out / f"{pose}.png", legs, arms, "#D9822B" if name == "door" else "#2F6FEB")
        dot = Image.new("RGBA", (400, 400), (0, 0, 0, 0))
        ImageDraw.Draw(dot).ellipse([4, 4, 396, 396], fill="#8C9099", outline="#1E1E24", width=22)
        dot.save(out / "moon.png")
        ship = Image.new("RGBA", (400, 400), (0, 0, 0, 0))
        ImageDraw.Draw(ship).polygon([(200, 10), (320, 390), (200, 310), (80, 390)], fill="#1E1E24")
        ship.save(out / "ship.png")
        scene = {"size": "1080x1920", "fps": 30, "voice": "voice.wav", "timing": "timing.json", "tail": 1.2, "sounds": "synth", "music": None, "style": "sketch",
                 "world": {"hand": False}, "beats": [{"at": at, "title": f"Line {i + 1}"} for i, at in enumerate(beats)], "camera": camera, "elements": self.els}  # fmt: skip
        (out / "scene.json").write_text(json.dumps(scene, indent=1) + "\n")


def moon(marked: bool) -> None:
    """The distance to the moon, to scale: Earth is 34 across, the moon 9, their centers 30 Earths apart."""
    s, x, ey, my = Scene(marked), 475, 1310, 290
    two, three, four, five = cue("most", -4), cue("the", -4, 2), cue("it", -4), cue("so", -4)
    s.add("shape", "start", shape="circle", place=[x, ey], w=34, h=34, fill="accent", stroke="ink", weight=2)
    s.add("shape", cue("earth", 2), shape="path", place=[x, ey], w=34, h=34, viewbox=[36, 36], fill="green", d="M9 8 L18 5 L21 11 L15 17 L17 23 L12 27 L7 18 Z M24 16 L31 14 L31 23 L26 27 Z", sound="none")
    s.add("piece", cue("moon", -3), three, file="moon.png", place=[x, ey - 50], size=9.3)
    s.add("mover", three, end=cue("wide", 4), file="moon.png", size=9.3, path=[[x, ey - 50], [x, my]], arrive="none")
    for name, y in (("Moon", my), ("Earth", ey)):
        s.add("text", cue("gap"), five, place=[x - 105, y], text=name, size=46, font="title", sound="none")
    s.span(cue("thirty", 2), five, [x + 42, ey], [x + 42, my], 16, dur=22)
    for i in range(1, 30):
        s.mark(cue("thirty", 2 + i // 2), five, [[x + 42, ey - 34 * i], [x + 54, ey - 34 * i]], weight=5, dur=2, sound="none")
    s.add("mover", cue("took", -2), five, end=cue("cross", 14), file="ship.png", size=46, path=[[x - 40, ey - 20], [x - 40, my + 30]], ease="linear")
    s.add("piece", cue("up", -2), file="cheer.png", place=[x, ey - 30], size=28)
    s.captions([("This is the Earth.\nAnd this is the moon.", "start"), ("Most of us draw them this close.", two), ("The real gap is thirty Earths wide.", three),
                ("It took Apollo\nthree days to cross it.", four), ("So look up tonight, and wave.", five)])  # fmt: skip
    near, wide = {"box": [x - 65, ey - 120, x + 65, ey + 45]}, {"box": [0, 0, 950, 1344]}
    s.save("moon", ["start", two, three, four, five], [
        {"at": "start", "view": near}, {"at": two, "view": {"box": [x - 58, ey - 112, x + 58, ey + 40]}, "dur": 50, "ease": "smooth"},
        {"at": cue("real", -2), "view": wide, "dur": 34, "ease": "smooth"}, drift(cue("took"), [0, 0, 950, 1330], 75), {"at": five, "view": near, "dur": 30, "ease": "smooth"}, drift(cue("tonight"), [x - 58, ey - 112, x + 58, ey + 40], 60)])  # fmt: skip


def door(marked: bool) -> None:
    """A child at a door frame twice, 640 tall and then 700: a hand more, at 1.2 m."""
    s, floor, x = Scene(marked), 1310, 600
    two, three, four, five = cue("all", -4), cue("in", -4, 1), cue("she", -4, 4), cue("nobody", -4)
    s.add("shape", "start", shape="rect", place=[x, 850], w=430, h=920, fill="sheet", stroke="ink", weight=14, arrive="none")
    s.add("shape", "start", shape="rect", place=[x, 850], w=340, h=830, fill="wall", stroke="ink", weight=6, arrive="none")
    s.add("shape", "start", shape="circle", place=[x + 140, 880], w=34, h=34, fill="ink", arrive="none")
    s.add("shape", "start", shape="rect", place=[475, floor + 6], w=1000, h=12, fill="ink", arrive="none")
    s.add("piece", cue("she", -4), two, file="stand.png", place=[x, floor - 320], size=640)
    s.add("draw", cue("summer", -2), three, icon="sun", place=[190, 480], size=230, color="red", dur=26)
    s.add("piece", cue("complained", -3), three, file="cheer.png", place=[x - 380, floor - 320], size=640)
    s.add("draw", cue("fall", -2), five, icon="leaf", place=[190, 480], size=200, color="red", dur=26)
    was, now = floor - 640 + 13, floor - 700 + 14
    s.span(cue("door", 2), five, [x - 190, was], [x + 190, was], 0)
    s.add("piece", cue("stood", -4, 1), file="stand.png", place=[x, floor - 350], size=700)
    s.mark(cue("whole", -2), five, [[x - 190, now], [x + 190, now]])
    s.mark(cue("hand", 2), five, [[x - 235, was], [x - 235, now - 4]], shape="arrow", head=26, dur=10)
    s.add("draw", cue("ever", -2), icon="sprout", place=[190, 1200], size=200, color="green", dur=30)
    s.captions([("In spring,\nshe stood against the door.", "start"), ("All summer she complained\nthat she was not growing.", two), ("In the fall, she stood there again.", three),
                ("She was a whole hand taller.", four), ("Nobody ever sees it happen.", five)])  # fmt: skip
    wide = {"box": [0, 0, 950, 1344]}
    s.save("door", ["start", two, three, four, five], [{"at": "start", "view": wide}, drift(cue("stood"), [10, 14, 950, 1344], 50), drift(cue("complained"), [0, 0, 950, 1344], 75), {"at": four, "view": {"box": [20, 28, 950, 1344]}, "dur": 50, "ease": "smooth"}])


def ditch(marked: bool) -> None:
    """Three tries at a ditch drawn 160 to the meter, so 480 wide."""
    s, top, a, b = Scene(marked), 800, 235, 715
    two, three, four, five = cue("on", -4), cue("on", -4, 1), cue("on", -4, 2), cue("he", -4, 3)
    kid = {"size": 300}
    s.add("piece", "start", cue("he", -2), file="stand.png", place=[150, top - 150], arrive="none", **kid)
    s.span(cue("three", -2), two, [a, top - 40], [b, top - 40], dur=16)
    for nth, meters, back in ((0, 2.0, cue("tuesday", 0)), (1, 2.5, None)):
        land = a + 160 * meters
        go, hit = cue("he", -2, nth), cue("two", 0, nth)
        arc = [[150, top - 150], [a, top - 330], [(a + land) / 2 + 20, top - 400], [land - 20, top - 260], [land, top + 165]]
        s.add("ink", hit, three if nth == 0 else four, shape="splash", place=[land, top + 170], r=130, color="accent", weight=10, sound="none")
        s.add("mover", go, three if nth == 0 else four, end=hit, file="jump.png", path=arc, arrive="none", ease="linear", leave="cut", **kid)
        if back:
            s.add("piece", back, cue("he", -2, 1), file="stand.png", place=[150, top - 150], **kid)
    s.add("piece", cue("wednesday"), cue("bridge", -6), file="stand.png", place=[150, top - 150], **kid)
    s.add("shape", "start", shape="rect", place=[(a + b) / 2, 1060], w=480, h=170, fill="accent", arrive="none")
    s.add("shape", "start", shape="path", place=[475, 1060], w=1400, h=520, viewbox=[1400, 520], fill="wall", stroke="ink", weight=9, arrive="none",
          d="M0 0 L460 0 L460 345 L940 345 L940 0 L1400 0 L1400 520 L0 520 Z")  # fmt: skip
    for nth, land, y in ((0, a + 320, top - 90), (1, a + 400, top - 40)):
        s.span(cue("two", 4, nth), four, [a, y], [land, y], dur=12)
    s.add("shape", cue("built"), shape="rect", place=[475, top - 14], w=560, h=30, fill="red", stroke="ink", weight=8)
    s.add("mover", cue("bridge", -6), end=cue("bridge", 30), file="cheer.png", path=[[150, top - 150], [475, top - 178], [815, top - 150]], arrive="none", ease="linear", **kid)
    s.captions([("The ditch was three meters wide.", "start"), ("On Monday he jumped two.", two), ("On Tuesday, he jumped\ntwo and a half.", three),
                ("On Wednesday, he did not\njump at all.", four), ("He built a bridge.", five)])  # fmt: skip
    wide = {"box": [0, 0, 950, 1344]}
    s.save("ditch", ["start", two, three, four, five], [{"at": "start", "view": {"box": [75, 151, 875, 1279]}}, drift(cue("ditch"), [60, 130, 890, 1300], 60), {"at": two, "view": wide, "dur": 40, "ease": "smooth"}, {"at": four, "view": {"box": [60, 130, 890, 1300]}, "dur": 60, "ease": "smooth"}])


for with_marks in (False, True):
    moon(with_marks)
    door(with_marks)
    ditch(with_marks)
