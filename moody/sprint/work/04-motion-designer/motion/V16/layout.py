# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Write V16's scene beside this file: one large sky that is washed blue at noon and orange and red at sunset.

The camera holds one shot at zoom 1, so world pixels are screen pixels and the safe area is read straight off
the numbers. The washes come first in the scene, under every line drawn over them.
"""

import json
import math
from pathlib import Path

E_ = []
def W(word, off=0, nth=0):
    d = {"word": word, "off": off}
    if nth: d["nth"] = nth
    return d
def add(id, kind, at, until="end", **k):
    E_.append(dict(id=id, kind=kind, at=at, until=until, **k))
def draw(id, at, **k): add(id, "draw", at, **k)
def write(id, at, text, place, size, **k): add(id, "write", at, text=text, place=place, size=size, align="center", **k)
xs = [40 + 50 * i for i in range(21)]
def arc(r): return [[x, round(2950 - math.sqrt(r*r - (x-600)**2))] for x in xs]
def band(id, at, until, inner, outer, color, dur):
    pts = arc(outer) + arc(inner)[::-1]
    x0, y0 = min(p[0] for p in pts), min(p[1] for p in pts)
    w, h = max(p[0] for p in pts) - x0, max(p[1] for p in pts) - y0
    add(id, "shape", at, until, shape="polygon", points=[[x - x0, y - y0] for x, y in pts], w=w, h=h,
        place=[x0 + w / 2, y0 + h / 2], fill=color, arrive="wipe", arrive_ease="linear", leave="fade", dur=dur, sound="none",
        texture="crayon")
def arrow(id, at, a, b, color, weight=12, dur=6, shape="arrow"):
    draw(id, at, shape=shape, points=[a, b], color=color, weight=weight, dur=dur)

end = W("same", -6)
ground, air = 1575, 1875
band("bluesky", W("reaches", -6), W("sunset", -4, 1), ground, air, "skywash", 30)
band("orangesky", W("light", -4), end, ground, air, "orange", 30)
band("redsky", W("red", 6, 2), end, ground, ground + 130, "dusk", 14)

add("t1", "text", "start", end, text="Why is the sky blue...", screen=[530/1080, 320/1920], size=96, font="marker",
    color="accent", arrive="cut", leave="fade", sound="none")
write("t2", "start", "...but the sunset red?", [530, 455], 98, font="marker", color="red", per_letter=1.3)
draw("ground", W("but", 8), shape="line", points=arc(ground), weight=14, dur=10)
draw("air", W("sunset", 4), shape="line", points=arc(air), color="accent", weight=8, dur=8)
draw("you", W("red", 6), icon="person-standing", place=[600, 1292], size=180, dur=8)
draw("sun", W("sunlight", 0), icon="sun", place=[600, 650], size=270, dur=14)
for i, (c, x) in enumerate((("accent", 525), ("green", 600), ("red", 675))):
    arrow(f"ray{i}", W("every", -4 + 6*i), [x, 815], [x, 1050], c, 18, shape="line")
write("airw", W("air", -2), "air", [120, 1090], 120, color="accent")
scat = [([525,1090],[270,1150]), ([535,1075],[300,1005]), ([550,1110],[405,1250]), ([590,1110],[800,1185]), ([555,1085],[900,1020])]
for i, (a, b) in enumerate(scat):
    arrow(f"s{i}", W("scatters", -2 + 6*i), a, b, "accent")
arrow("red1", W("red", -4, 1), [675, 1065], [645, 1190], "red", 18, 8)
back = [([180,1170],[485,1250]), ([1010,1170],[715,1270]), ([300,1040],[520,1185]), ([920,1040],[690,1190])]
for i, (a, b) in enumerate(back):
    arrow(f"b{i}", W("reaches", -4 + 7*i), a, b, "accent", 14)
write("every", W("all", -6), "blue from everywhere", [530, 1510], 96, color="accent", per_letter=1.0)
gone = ["sun", "ray0", "ray1", "ray2", "red1", "every"] + [f"s{i}" for i in range(5)] + [f"b{i}" for i in range(4)]
add("wipe", "erase", W("sunset", -4, 1), targets=gone, dur=20)
draw("low", W("sunset", 16, 1), icon="sun", place=[135, 1265], size=190, color="red", dur=10)
arrow("long", W("light", 0), [245, 1265], [520, 1265], "ink", 10, 16, shape="line")
write("longw", W("much", -2), "a long way", [360, 960], 110, per_letter=1.3)
for i, (a, b) in enumerate((([285,1255],[190,1110]), ([345,1255],[380,1085]), ([400,1275],[350,1430]), ([455,1255],[520,1110]), ([500,1275],[560,1420]))):
    arrow(f"o{i}", W("blue", -4 + 7*i, 3), a, b, "accent")
arrow("redin", W("red", -4, 2), [245, 1265], [520, 1265], "red", 26, 14)
page = ["t2", "ground", "air", "you", "airw", "low", "long", "longw", "redin"] + [f"o{i}" for i in range(5)]
add("clear", "erase", end, targets=page, dur=12)
write("same", W("same", 4), "Same air.", [530, 660], 170, per_letter=1.0)
write("trip", W("longer", -2), "Longer trip.", [530, 860], 170, per_letter=1.0)
write("cta", W("draw", -2), "Draw yours at", [530, 1150], 110, per_letter=1.0)
write("url", W("moody", -10), "moody.tools", [530, 1340], 160, font="marker", color="accent", per_letter=1.4)
draw("box", W("tools", 4), shape="box", place=[530, 1297], w=760, h=200, color="red", weight=13, dur=14)
json.dump({"size":"1080x1920","fps":30,"voice":"voice.wav","timing":"timing.json","voice_start":0,"tail":1.0,"music":None,"sounds":"synth",
  "style":"dome","cast":{},"world":{},"beats":[{"at":"start","title":"Hook"},{"at":W("sunlight"),"title":"Blue"},{"at":W("sunset",0,1),"title":"Sunset"},{"at":W("same"),"title":"Why"}],
  "camera":[{"at":"start","view":{"at":[540,960],"zoom":1.0}}],
  "elements":E_}, (Path(__file__).parent / "scene.json").open("w"), indent=1)
