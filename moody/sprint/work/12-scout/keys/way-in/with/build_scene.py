# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Writes scene.json from the plan: every time below is a frame, stored as an offset from the word spoken nearest before it."""
import json
import os
here = os.path.dirname(os.path.abspath(__file__))
words = json.load(open(here + "/timing.json"))["words"]
clean = lambda w: "".join(c for c in w.lower() if c.isalnum())
marks, seen = [], {}
for w in words:
    n = clean(w["w"]); k = seen.get(n, 0); seen[n] = k + 1
    marks.append((round(w["s"] * 30) + 4, n, k))

def c(f):
    if f <= 0: return "start"
    m = ([m for m in marks if m[0] <= f + 4] or marks[:1])[-1]
    d = {"word": m[1], "off": f - m[0]}
    if m[2]: d["nth"] = m[2]
    return d

def K(*rows): return [{"at": c(a), "dur": d, **v} for a, d, v in rows]
def H(*rows): return [{"at": c(a), "sound": s, "gain": g} for a, s, g in rows]
E = []
def el(id, kind, at=0, until=None, **k):
    E.append({"id": id, "kind": kind, "at": c(at), "until": "end" if until is None else c(until), **k})

el("room", "cottage")
el("door", "door", knocks=[c(86), c(90), c(95)], keys=K((102, 14, dict(open=104))), hits=H((86, "slap", 1), (90, "slap", 1), (95, "slap", 1), (102, "slide", .5)))
el("fire", "fire")

el("chair", "carried", at=222, thing="chair", by="bear", hold="hand", grip=[40, 200], angle=3, end_angle=0, size=1.15, release=c(274), land=c(285), rise=70, to=[182, 1428], hits=H((285, "slap", 1)))
el("bear", "puppet", at=222, who="bear", indoors=c(262), **{"from": dict(x=-300, y=1396, size=1.1, hx=-96, hy=318, hx2=96, hy2=190, bend=1, nod=-16)},
   keys=K((222, 24, dict(x=225)), (243, 17, dict(x=338, y=1424)), (246, 12, dict(nod=0)), (262, 8, dict(hx2=196, hy2=300, smile=.4, nod=6)), (274, 11, dict(hx=-120, hy=190, hx2=130, hy2=170)),
          (285, 5, dict(nod=0, hx=40, hy=170)), (293, 7, dict(sit=1, x=296, hx=70, hy=190, hx2=130, hy2=190)), (301, 6, dict(smile=1)), (318, 8, dict(smile=.2, nod=-6)),
          (362, 8, dict(wide=1, nod=8)), (376, 10, dict(wide=0, smile=1, hx=120, hy=330, hx2=170, hy2=330, nod=8))),
   hits=H((300, "slap", 1)))

el("bigpot", "pot", which="big", **{"from": dict(x=862, y=1311, ang=180, soup=0)},
   keys=K((342, 9, dict(x=830, y=1130, ang=250)), (351, 10, dict(x=590, y=1200, ang=360)), (361, 3, dict(y=1261)), (378, 20, dict(soup=1)), (382, 1, dict(carrot=1)), (388, 1, dict(onion=1)), (386, 20, dict(steam=1))),
   hits=H((342, "whoosh", .7), (363, "slap", 1)))

el("oldman", "puppet", who="oldman", **{"from": dict(x=862, y=1402, face=-1, sit=1, hx=172, hy=385, hx2=95, hy2=230, ladle=1, la=-42, stir=1, lean=4, nod=-6)},
   keys=K((27, 7, dict(stir=0, hy=440)), (33, 8, dict(hx=172, hy=372, la=172, nod=4)), (46, 8, dict(smile=1, nod=10)), (62, 10, dict(hx=172, hy=385, la=-42, stir=1, nod=-6, smile=0)),
          (87, 5, dict(stir=0, wide=1, nod=8)), (110, 8, dict(wide=0, smile=.5)), (128, 8, dict(nod=0)), (150, 8, dict(smile=1, nod=-8)), (172, 8, dict(nod=4, smile=.4)), (212, 8, dict(nod=-8, smile=1)),
          (232, 7, dict(nod=14, wide=1, smile=0)), (290, 10, dict(nod=4)), (312, 9, dict(wide=0, nod=-14)), (321, 7, dict(nod=8, head=-1)), (329, 6, dict(head=1, nod=-24)),
          (331, 9, dict(sit=0, x=958, lean=10)), (331, 6, dict(ladle=0, hx=96, hy=110, hx2=130, hy2=90, wide=1)), (341, 9, dict(hx=128, hy=270, hx2=150, hy2=250, lean=0, nod=6, wide=0, smile=1)),
          (350, 11, dict(x=862, hx=140, hy=190, hx2=130, hy2=170, lean=14)), (365, 7, dict(hx=176, hy=420, hx2=80, hy2=200, lean=4, nod=6)), (400, 10, dict(hx=90, hy=200, hx2=110, hy2=230, nod=2))))

el("smallpot", "pot", which="small", into=1176, **{"from": dict(x=590, y=1097, soup=1, steam=.6)},
   keys=K((156, 2, dict(y=1110, carrot=1)), (158, 9, dict(y=1097)), (217, 2, dict(y=1110, onion=1)), (219, 9, dict(y=1097)), (285, 2, dict(ang=9)), (287, 7, dict(ang=-6)), (294, 6, dict(ang=0)), (300, 2, dict(ang=-10)), (302, 7, dict(ang=6)), (309, 8, dict(ang=0)),
          (354, 9, dict(y=955)), (340, 10, dict(steam=0)), (369, 10, dict(ang=112)), (377, 4, dict(pour=1)), (381, 1, dict(carrot=0)), (387, 1, dict(onion=0)), (376, 16, dict(soup=0)), (396, 6, dict(pour=0)), (403, 14, dict(ang=0))),
   hits=H((156, "pop", .9), (217, "pop", .9), (377, "whoosh", .5)))
el("plop1", "splash", 156, 178, place=[575, 1030]); el("plop2", "splash", 217, 239, place=[605, 1030])
el("slosh", "splash", 285, 308, place=[590, 1030], power=420, n=6); el("slosh2", "splash", 300, 324, place=[590, 1030], power=480, n=8)
el("plop3", "splash", 382, 406, place=[600, 1180], n=9)

el("fox", "puppet", at=100, who="fox", indoors=c(150), **{"from": dict(x=-230, y=1397, nod=4, size=0.94)},
   keys=K((102, 18, dict(x=225)), (121, 14, dict(x=325, y=1468)), (128, 7, dict(nod=20, smile=1)), (139, 5, dict(nod=-6)), (144, 5, dict(nod=30)), (156, 8, dict(nod=0)),
          (160, 26, dict(x=775, y=1572)), (184, 9, dict(face=-1)), (188, 10, dict(sit=1)), (190, 8, dict(nod=0)), (212, 7, dict(nod=8)),
          (234, 6, dict(wide=1, smile=0, nod=4)), (285, 3, dict(hop=34)), (288, 5, dict(hop=0)), (300, 3, dict(hop=46)), (303, 5, dict(hop=0)), (308, 7, dict(head=-1, nod=-4, wide=0)), (326, 7, dict(head=1, nod=8)), (364, 6, dict(smile=1, nod=14)), (400, 8, dict(nod=6))))
el("goose", "puppet", at=160, who="goose", indoors=c(214), **{"from": dict(x=-160, y=1397)},
   keys=K((162, 19, dict(x=205)), (182, 14, dict(x=345, y=1470)), (192, 6, dict(nod=16)), (201, 5, dict(nod=-10, reach=-20)), (206, 5, dict(nod=24, reach=20)), (217, 8, dict(nod=0, reach=0, smile=1)),
          (222, 16, dict(x=318, y=1592)), (238, 7, dict(head=-1, smile=0, wide=1, nod=-6)), (285, 3, dict(hop=44)), (288, 5, dict(hop=0)), (300, 3, dict(hop=60)), (303, 5, dict(hop=0)),
          (312, 7, dict(head=1, nod=0, wide=0)), (364, 6, dict(smile=1, nod=12)), (386, 6, dict(reach=16, nod=4)), (398, 8, dict(reach=0, nod=10))))
el("carrot", "carried", at=100, until=157, thing="carrot", by="fox", angle=12, end_angle=-420, release=c(147), land=c(157), rise=200, to=[575, 1040])
el("onion", "carried", at=160, until=218, thing="onion", by="goose", angle=0, end_angle=-300, release=c(208), land=c(218), rise=180, to=[605, 1040], grip=[0, 40])
el("light", "firelight")

for i, (a, b, t) in enumerate([(5, 68, "An old man\nmade soup for one."), (75, 107, "Then came a knock."), (110, 160, "A fox, with a carrot."), (166, 223, "Then a goose,\nwith an onion."),
                               (229, 246, "Then a bear."), (249, 308, "He brought only\nhis own chair."), (314, None, "So the old man\nfound a bigger pot.")]):
    el(f"line{i+1}", "line", a, b, text=t, italic=i == 6)

V = lambda x, y, z: {"at": [x, y], "zoom": z}
cam = [{"at": "start", "view": V(722, 1080, 1.48)}, {"at": c(10), "view": V(716, 1086, 1.56), "dur": 56}, {"at": c(74), "view": V(540, 960, 1.0), "dur": 24},
       {"at": c(116), "view": V(500, 1010, 1.09), "dur": 40}, {"at": c(162), "view": V(540, 960, 1.0), "dur": 20}, {"at": c(188), "view": V(510, 1000, 1.07), "dur": 34}, {"at": c(224), "view": V(540, 960, 1.0), "dur": 16},
       {"at": c(285), "shake": 16}, {"at": c(300), "shake": 24}, {"at": c(316), "view": V(545, 1010, 1.06), "dur": 26}, {"at": c(363), "shake": 14}, {"at": c(398), "view": V(540, 1040, 1.09), "dur": 46}]
beats = [{"at": c(f), "name": n} for f, n in [(0, "one"), (76, "knock"), (111, "fox"), (167, "goose"), (230, "bear"), (315, "bigger pot")]]
json.dump({"style": "stone-soup", "size": "1080x1920", "fps": 30, "voice": "voice.wav", "timing": "timing.json", "tail": 2.4, "sounds": "synth", "camera": cam, "beats": beats, "elements": E}, open(here + "/scene.json", "w"), indent=1)
