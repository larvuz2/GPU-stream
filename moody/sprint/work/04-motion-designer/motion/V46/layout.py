"""Write V46's scene beside this file: one head in profile, the two ways its own voice reaches its ear, and the one way a microphone gets.

World pixels are screen pixels at zoom 1, so the safe area is read straight off the numbers. The head stays on the
board while the paths are drawn and wiped, the camera closes in once on the path through the bone, and the board is
wiped for the comparison with what a friend hears.
"""

import json
import math
from pathlib import Path

E_ = []


def W(word, off=0, nth=0):
    """A cue on a spoken word."""
    d = {"word": word, "off": off}
    if nth:
        d["nth"] = nth
    return d


def add(id, kind, at, until="end", **k):
    E_.append(dict(id=id, kind=kind, at=at, until=until, **k))


def draw(id, at, **k):
    add(id, "draw", at, **k)


def line(id, at, points, color="ink", weight=14, dur=12, shape="line"):
    draw(id, at, shape=shape, points=points, color=color, weight=weight, dur=dur)


def write(id, at, text, place, size, **k):
    add(id, "write", at, text=text, place=place, size=size, align="center", **k)


def smooth(points, steps=6):
    """A Catmull-Rom curve through `points`, as the points of one stroke."""
    p = [points[0], *points, points[-1]]
    out = []
    for a, b, c, d in zip(p, p[1:], p[2:], p[3:]):
        for i in range(steps):
            t = i / steps
            out.append([round(0.5 * (2 * b[j] + (c[j] - a[j]) * t + (2 * a[j] - 5 * b[j] + 4 * c[j] - d[j]) * t * t
                                     + (3 * b[j] - a[j] - 3 * c[j] + d[j]) * t ** 3)) for j in (0, 1)])
    return out + [list(points[-1])]


def wave(a, b, height, turns, count=60):
    """A wavy stroke from `a` to `b`, still at both ends."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    size = math.hypot(dx, dy)
    out = []
    for i in range(count + 1):
        t = i / count
        s = height * math.sin(t * turns * 2 * math.pi) * math.sin(t * math.pi)
        out.append([round(a[0] + dx * t - dy / size * s), round(a[1] + dy * t + dx / size * s)])
    return out


def voice(a, b):
    """The voice's trace, the same shape wherever it is drawn."""
    heights = [0, 25, -40, 70, -95, 60, -30, 85, -110, 75, -50, 40, -65, 90, -55, 30, -15, 0]
    return [[round(a[0] + (b - a[0]) * i / (len(heights) - 1)), a[1] + h] for i, h in enumerate(heights)]


head = smooth([(250, 1500), (262, 1360), (190, 1180), (150, 950), (200, 730), (330, 610), (480, 590), (600, 660),
               (648, 780), (650, 900), (722, 1040), (652, 1062), (668, 1095), (618, 1118), (664, 1142), (640, 1190),
               (648, 1255), (570, 1292), (480, 1280), (462, 1370), (472, 1500)])
draw("head", "start", shape="line", points=head, color="ink", weight=15, dur=1, arrive="cut", sound="none")
add("eye", "shape", "start", shape="circle", w=34, h=34, place=[560, 915], fill="ink", arrive="cut", sound="none")
draw("ear", "start", icon="ear", place=[330, 1000], size=185, dur=1, arrive="cut", sound="none")

for i, (text, y, size, color) in enumerate((("Why does your", 300, 110, "ink"), ("recorded voice", 415, 110, "ink"),
                                            ("sound so strange?", 530, 100, "red"))):
    add(f"t{i}", "text", "start", W("when", -2), text=text, screen=[530 / 1080, y / 1920], size=size, font="marker",
        color=color, arrive="cut", leave="fade", sound="none")
draw("phone", "start", icon="smartphone", place=[830, 1290], size=240, dur=8)
draw("tri", W("your", -2), icon="play", place=[830, 1285], size=100, dur=6)
line("play", W("your", 4), voice((950, 1080), 730), "accent", 11, 14)
add("huh", "text", W("voice", -4), W("when", -2), text="?", screen=[455 / 1080, 790 / 1920], size=240, font="marker",
    color="red", leave="fade", sound="none")
for i, r in enumerate((150, 200)):
    arc = [[round(330 + r * math.cos(math.radians(a))), round(1000 + r * math.sin(math.radians(a)))] for a in range(-55, 46, 10)]
    line(f"in{i}", W("so", -4 + 10 * i), arc, "accent", 12, 10)
add("e1", "erase", W("when", -4), targets=["phone", "tri", "play", "in0", "in1"], dur=14)

add("two", "text", W("two", -8), W("the", -10, 2), text="2 ways", screen=[500 / 1080, 390 / 1920], size=140, font="marker",
    color="ink", leave="fade", sound="none")
air = smooth([(700, 1120), (840, 1010), (870, 780), (760, 560), (480, 505), (230, 560), (115, 760), (135, 930), (250, 985)], 8)
line("air", W("through", -2), air, "accent", 15, 30)
draw("airhead", W("ear", -4), shape="arrow", points=[[180, 955], [262, 990]], color="accent", weight=15, dur=4)
write("airw", W("air", 0), "air", [868, 575], 112, color="accent", per_letter=2)
bone = wave((605, 1120), (398, 1012), 34, 3)
line("bone", W("through", -2, 1), bone, "red", 16, 20)
write("bonew", W("bones", 0), "bone", [420, 750], 125, color="red", per_letter=2)

for i, r in enumerate((135, 185, 235)):
    arc = [[round(330 + r * math.cos(math.radians(a))), round(1000 + r * math.sin(math.radians(a)))] for a in range(35, 146, 10)]
    line(f"low{i}", W("make", -6 + 9 * i), arc, "red", 11 + 4 * i, 8)
write("deep", W("deeper", -6), "deeper", [465, 870], 104, font="marker", color="red", per_letter=1.5)

line("under", W("playback", -4), [[660, 1528], [920, 1528]], "accent", 12, 12)
draw("mic", W("microphone", -4), icon="mic", place=[830, 1330], size=230, dur=14)
line("tomic", W("only", 0), [[705, 1150], [800, 1195]], "accent", 15, 8, "arrow")
write("only", W("gets", 0), "air only", [790, 1500], 96, font="marker", color="accent", per_letter=1.4)

gone = ["bone", "bonew", "deep", "low0", "low1", "low2"]
add("e3", "erase", W("depth", -4), targets=gone, dur=26)

draw("friend", W("friends", -6), icon="user-round", place=[1635, 1180], size=330, dur=12)
line("hears", W("never", -4), voice((1840, 1180), 2320), "accent", 14, 18)
write("fw", W("heard", -4), "friends hear", [2000, 1390], 104, per_letter=1.3)
draw("rec", W("strange", -6, 1), icon="smartphone", place=[1635, 640], size=330, dur=10)
draw("rtri", W("strange", 4, 1), icon="play", place=[1635, 635], size=135, dur=6)
line("recw", W("voice", 0, 1), voice((1840, 640), 2320), "accent", 14, 16)
write("rw", W("is", -4), "the recording", [2000, 470], 104, per_letter=1.0)
for i, y in enumerate((880, 945)):
    line(f"same{i}", W("close", -2 + 6 * i), wave((1910, y), (2170, y), 24, 1.5), "green", 20, 7)

write("cta", W("open", 4), "Open", [3330, 850], 170, font="marker", per_letter=1.5)
write("url", W("moody", -4), "moody.tools", [3330, 1080], 175, font="marker", color="accent", per_letter=1.3)
draw("box", W("tools", 0), shape="box", place=[3330, 1030], w=820, h=220, color="red", weight=14, dur=12)

still = {"at": [540, 960], "zoom": 1.0}
close = {"box": [110, 690, 745, 1310]}
json.dump({
    "size": "1080x1920", "fps": 30, "voice": "voice.wav", "timing": "timing.json", "voice_start": 0, "tail": 0.6,
    "music": None, "sounds": "synth", "style": "sketch", "cast": {}, "world": {},
    "beats": [{"at": "start", "title": "Hook"}, {"at": W("when"), "title": "Two ways"},
              {"at": W("a"), "title": "Microphone"}, {"at": W("but"), "title": "Friends"}],
    "camera": [
        {"at": "start", "view": still},
        {"at": W("the", -6, 2), "view": close, "dur": 22, "ease": "smooth"},
        {"at": W("a", -10), "view": still, "dur": 18, "ease": "smooth"},
        {"at": W("but", -4), "view": {"at": [1940, 960], "zoom": 1.0}, "dur": 20, "ease": "smooth"},
        {"at": W("open", -6), "view": {"at": [3330, 960], "zoom": 1.0}, "dur": 14, "ease": "smooth"},
    ],
    "elements": E_,
}, (Path(__file__).parent / "scene.json").open("w"), indent=1)
