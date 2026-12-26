# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Write V16's scene beside this file: one whiteboard diagram, from the noon sun to the sunset."""

import json
import math
from pathlib import Path

E_ = []
def W(word, off=0, nth=0):
    d = {"word": word, "off": off}
    if nth: d["nth"] = nth
    return d
def add(id, kind, at, **k):
    E_.append(dict(id=id, kind=kind, at=at, until="end", **k))
def draw(id, at, **k): add(id, "draw", at, **k)
def write(id, at, text, place, size, **k): add(id, "write", at, text=text, place=place, size=size, align="center", **k)
def arc(r, xs): return [[x, round(2100 - math.sqrt(r*r - (x-700)**2))] for x in xs]
xs = list(range(60, 1041, 70))
def arrow(id, at, a, b, color, weight=10, dur=6, shape="arrow"):
    draw(id, at, shape=shape, points=[a, b], color=color, weight=weight, dur=dur)

write("t1", "start", "Why is the sky blue...", [530, 210], 108, font="marker", color="accent", per_letter=0.6)
write("t2", W("but"), "...but sunsets red?", [530, 340], 108, font="marker", color="red", per_letter=1.1)
draw("ground", W("sunlight", -6), shape="line", points=arc(1050, xs), weight=12, dur=10)
draw("air", W("sunlight", 4), shape="line", points=arc(1250, xs), color="accent", weight=6, dur=8)
draw("you", W("sunlight", 12), icon="person-standing", place=[700, 995], size=120, dur=8)
draw("sun", W("sunlight", 20), icon="sun", place=[700, 560], size=190, dur=14)
for i, (c, x) in enumerate((("accent", 650), ("green", 700), ("red", 750))):
    arrow(f"ray{i}", W("every", -4 + 6*i), [x, 670], [x, 835], c, 14, shape="line")
write("airw", W("air", -2), "air", [190, 860], 84, color="accent")
scat = [([650,860],[480,900]), ([655,850],[505,800]), ([665,880],[570,985]), ([690,865],[830,920]), ([668,855],[900,812])]
for i, (a, b) in enumerate(scat):
    arrow(f"s{i}", W("scatters", -2 + 6*i), a, b, "accent")
arrow("red1", W("red", -4, 1), [750, 845], [730, 920], "red", 14, 8)
back = [([420,930],[625,985]), ([990,930],[780,990]), ([510,830],[655,940]), ([920,830],[755,940])]
for i, (a, b) in enumerate(back):
    arrow(f"b{i}", W("reaches", -4 + 7*i), a, b, "accent", 12)
write("every", W("all", -6), "blue from everywhere", [530, 1215], 88, color="accent", per_letter=1.0)
gone = ["sun", "ray0", "ray1", "ray2", "red1", "every"] + [f"s{i}" for i in range(5)] + [f"b{i}" for i in range(4)]
add("wipe", "erase", W("sunset", -4, 1), targets=gone, dur=20)
draw("low", W("sunset", 16, 1), icon="sun", place=[62, 1000], size=120, color="red", dur=10)
arrow("long", W("light", 0), [130, 1000], [635, 1000], "ink", 8, 16, shape="line")
write("longw", W("much", -2), "a long way", [290, 760], 92, per_letter=1.3)
for i, (a, b) in enumerate((([210,995],[160,900]), ([290,995],[320,885]), ([370,995],[330,1090]), ([450,995],[500,890]), ([540,995],[590,1080]))):
    arrow(f"o{i}", W("blue", -4 + 7*i, 3), a, b, "accent")
arrow("redin", W("red", -4, 2), [130, 1000], [635, 1000], "red", 22, 14)
write("same", W("same", -2), "Same air. Longer trip.", [530, 1295], 100, per_letter=1.1)
write("cta", W("draw", -2), "Draw yours at", [530, 1405], 92, per_letter=1.0)
write("url", W("moody", -10), "moody.tools", [530, 1545], 128, font="marker", color="accent", per_letter=1.4)
draw("box", W("tools", 4), shape="box", place=[530, 1510], w=690, h=160, color="red", weight=11, dur=14)
json.dump({"size":"1080x1920","fps":30,"voice":"voice.wav","timing":"timing.json","voice_start":0,"tail":1.3,"music":None,"sounds":"synth",
  "style":"sketch","cast":{},"world":{},"beats":[{"at":"start","title":"Hook"},{"at":W("sunlight"),"title":"Blue"},{"at":W("sunset",0,1),"title":"Sunset"},{"at":W("same"),"title":"Why"}],
  "camera":[{"at":"start","view":{"box":[30,60,1070,1250]}},{"at":W("sunlight",-6),"view":{"box":[0,40,1060,1600]},"dur":24,"ease":"smooth"},
    {"at":W("sunset",0,1),"view":{"box":[-30,80,1070,1600]},"dur":50,"ease":"smooth"}],
  "elements":E_}, (Path(__file__).parent / "scene.json").open("w"), indent=1)
