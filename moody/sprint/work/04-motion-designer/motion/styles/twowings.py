# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V156's one kind, `ward`: two patients with one good hand each, and the shadow bird their hands make.

A hand is a list of capsules (`Hand.capsules`), and that one list draws both the hand in front and, scaled away
from the lamp by `cast`, its shadow on the wall, so the bird can do nothing the hands do not. Cues are read from
`motion/V156/cues.json`, which `art.py` writes from the voice; `pose` turns the time into the two hands, and `draw`
composes the ward around them.
"""

import importlib.util
import json
import math
from functools import lru_cache
from pathlib import Path

import cv2
import numpy as np
from motionkit.elements import Ctx, Element, kind

_spec = importlib.util.spec_from_file_location("cutpaper", Path(__file__).with_name("letter.py"))
paper = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(paper)
Sheet, face, span, mix = paper.Sheet, paper.face, paper.span, paper.mix
INK, WHITE, SKIN = paper.INK, paper.WHITE, paper.SKIN

CORAL, SAGE, HAIR, RED = (232, 108, 100), (126, 160, 122), (48, 34, 46), (214, 52, 48)
OLD_SKIN, PLASTER, BLANKET_A, BLANKET_B = (232, 170, 140), (244, 240, 230), (90, 120, 176), (176, 122, 84)
LAMP_AT, CAST_TO, SCALE = (540.0, 1190.0), (540.0, 870.0), 1.85
# How long before the evening line she is gone: her, her arms, and the bird together, then the light changes.
GONE = 0.45


@lru_cache(maxsize=1)
def cues() -> tuple[list[float], list[dict]]:
    """The start of each spoken line, and every word."""
    d = json.loads((Path(__file__).parents[1] / "V156" / "cues.json").read_text())
    return d["lines"], d["words"]


def word(name: str, nth: int = 0) -> float:
    """When the `nth` saying of `name` starts."""
    return [w["s"] for w in cues()[1] if w["w"].strip(".,;:!?").lower() == name][nth]


def polar(p, angle: float, r: float) -> np.ndarray:
    """The point `r` from `p` toward `angle` degrees, 0 to the right and -90 up."""
    a = math.radians(angle)
    return np.array((p[0] + r * math.cos(a), p[1] + r * math.sin(a)))


class Hand:
    """One arm and hand: where its wrist is, where its fingers point, and which way its wing opens (`side`)."""

    def __init__(self, wrist, angle: float, side: int, shoulder, skin=SKIN, sleeve=CORAL, spread: float = 1.0, size: float = 1.0):
        self.wrist, self.angle, self.side, self.shoulder = np.array(wrist, float), angle, side, np.array(shoulder, float)
        self.skin, self.sleeve, self.spread, self.size = skin, sleeve, spread, size

    def capsules(self) -> list[tuple[np.ndarray, np.ndarray, float]]:
        """The hand as round-ended lines: palm, four fingers, and a thumb that hooks toward the other hand."""
        k, w, a, side = self.size, self.wrist, self.angle, self.side
        out = [(w, polar(w, a, 80 * k), 64 * k)]
        root = polar(w, a, 70 * k)
        for i, (off, length) in enumerate(((-8, 140), (-1, 184), (7, 168), (16, 122))):
            start = polar(root, a + 90 * side, (i - 1.5) * 19 * k)
            out.append((start, polar(start, a + side * off * self.spread, length * k), 34 * k))
        base = polar(w, a, 40 * k)
        knuckle = polar(base, -90 - 6 * side, 128 * k)
        out.append((base, knuckle, 40 * k))
        out.append((knuckle, polar(knuckle, -168, 46 * k), 34 * k))
        return out


def cast(p, light: float = 1.0) -> np.ndarray:
    """Where the lamp throws the shadow of the point `p`."""
    return np.array(CAST_TO) + (np.asarray(p, float) - LAMP_AT) * SCALE * light


def shadow(s: Sheet, hands: list[Hand]) -> None:
    """The bird: the same capsules as the hands, thrown on the wall, with a short tail of arm and an eye."""
    mask = np.zeros(s.img.shape[:2], np.uint8)

    def line(a, b, w):
        p = s.pts([cast(a), cast(b)])
        cv2.line(mask, p[0], p[1], 255, max(1, round(w * SCALE * s.z)), cv2.LINE_AA, 3)

    for h in hands:
        for a, b, w in h.capsules():
            line(a, b, w)
        line(h.wrist, mix(h.wrist, h.shoulder, 0.11), 40 * h.size)
    if hands:
        # The thumbs' tips are the bird's head.
        tips = [h.capsules()[-1][0] for h in hands]
        together = len(tips) == 2 and np.linalg.norm(tips[0] - tips[1]) < 90
        for tip in [(tips[0] + tips[1]) / 2] if together else tips:
            line(tip, tip + (0.1, 0), 58 * hands[0].size)
    mask = cv2.GaussianBlur(mask, (0, 0), 3.0)
    m = mask[..., None] * (0.88 / 255)
    s.img[:] = (s.img * (1 - m) + np.array((34, 26, 58)) * m).astype(np.uint8)
    if hands:
        h = min(hands, key=lambda one: one.capsules()[-1][0][1])
        eye = cast(h.capsules()[-1][0])
        s.oval(eye[0], eye[1], 14 * h.size, 14 * h.size, (255, 224, 150), 0)


def palm(s: Sheet, h: Hand, skin) -> None:
    """A hand as one shape: every edge inked first, then every part filled, and the fingers parted by a fine line."""
    parts = h.capsules()
    for a, b, w in parts:
        s.stroke([a, b], INK, w + 9)
    for a, b, w in parts:
        s.stroke([a, b], skin, w)
    for (a, b, _), (c, d, _) in zip(parts[1:4], parts[2:5], strict=True):
        s.stroke([mix((a + c) / 2, (b + d) / 2, 0.25), mix((a + c) / 2, (b + d) / 2, 0.7)], INK, 3.5)


def draw_hand(s: Sheet, h: Hand) -> None:
    """The arm and hand in front of the lamp: a sleeve, then skin with an inked edge."""
    elbow = mix(h.shoulder, h.wrist, 0.5) + (0, 46 * h.size)
    for color, more in ((INK, 12), (h.sleeve, 0)):
        s.stroke([h.shoulder, elbow, mix(elbow, h.wrist, 0.55)], color, 72 * h.size + more)
    for color, more in ((INK, 10), (h.skin, 0)):
        s.stroke([mix(elbow, h.wrist, 0.55), h.wrist], color, 50 * h.size + more)
    palm(s, h, h.skin)


def her_hand(wrist, angle=-28.0, spread=1.0, size=1.0, shoulder=(285, 1400)) -> Hand:
    """Her right hand, whose wing opens to the right."""
    return Hand(wrist, angle, 1, shoulder, spread=spread, size=size)


def his_hand(wrist, angle=-152.0, spread=1.0) -> Hand:
    """His left hand, whose wing opens to the left."""
    return Hand(wrist, angle, -1, (795, 1400), OLD_SKIN, SAGE, spread)


def pose(t: float) -> list[Hand]:
    """The hands in the light at `t`, hers first where she has one in it."""
    L = cues()[0]
    flap = math.sin(t * 7.0)
    if t < L[1]:
        # Half a bird beats, tips over, and drops out of the light.
        fall = span(t, 0.9, 0.9)
        return [her_hand((520 + 40 * fall, 1180 + 300 * fall**2), -24 + 17 * flap * (1 - fall) + 95 * fall)]
    if t < L[2]:
        up = span(t, L[1] + 0.1, 0.5)
        drop = span(t, L[2] - 0.6, 0.5)
        return [her_hand((505, 1500 - 310 * up + 250 * drop), -22 + 16 * flap + 60 * drop)]
    if t < L[3]:
        return [her_hand((470, 1215 + 8 * math.sin(t * 2)), -14, 0.7)]
    if t < L[4]:
        come = span(t, L[3] + 0.3, 0.6) * 0.55 + span(t, L[3] + 1.35, 0.5) * 0.3
        return [her_hand((470, 1215), -18, 0.7), his_hand((880 - 250 * come, 1420 - 190 * come), -150, 0.55)]
    if t < L[5]:
        u = span(t, L[4] + 0.15, 0.55)
        return [her_hand(mix((470, 1215), (532, 1202), u), -18 - 4 * u, 0.7), his_hand(mix((668, 1253), (548, 1202), u), -150 - 8 * u, 0.55)]
    if t < L[6]:
        u = span(t, L[5], 0.3)
        return [her_hand((532, 1202), -28 - 14 * math.sin((t - L[5]) * 6), 0.7 + 0.45 * u), his_hand((548, 1202), -152 + 14 * math.sin((t - L[5]) * 6), 0.55 + 0.6 * u)]
    if t < L[8] - 0.1:
        # Out of step, then counted, then together, and a round over the wall.
        together = span(t, word("count"), 0.5)
        hers = 17 * math.sin((t - L[6]) * 9)
        his = mix(17 * math.sin((t - L[6]) * 6.1 + 2.4), hers, together)
        fly = span(t, word("fly"), 0.4)
        x, y = fly * 62 * math.sin((t - word("fly")) * 2.6), -fly * 36 * (1 - math.cos((t - word("fly")) * 2.6))
        dip = (1 - together) * 24 * math.sin(t * 4)
        return [her_hand((532 + x, 1202 + y + dip), -28 - float(hers), 1.1), his_hand((548 + x, 1202 + y - dip), -152 + float(his), 1.1)]
    if t < L[9]:
        return []
    if t < L[11]:
        # Her two hands: a small whole bird of her own, then let down.
        up = span(t, L[9] + 0.1, 0.6) - span(t, word("lets"), 0.6)
        f = 15 * math.sin((t - L[9]) * 7) * up
        y = 1440 - 300 * up
        # Wrists crossed, so the thumbs meet and make one head.
        left = Hand((500, y), -152 + f, -1, (150, 1410), spread=1.1, size=0.72)
        return [her_hand((448, y), -28 - f, 1.1, 0.72), left]
    if t < walk_start():
        return [his_hand((577, 1215 + 14 * math.sin(t * 2.5)), -150 + 9 * math.sin(t * 2.5), 0.9)]
    come = span(t, L[12] + 0.2, 0.75)
    f = 16 * math.sin(t * 6) * span(t, L[12] + 1.0, 0.3)
    # Over the invitation the two take the bird for a round.
    round_t = max(0.0, t - L[14])
    roam = np.array((55 * math.sin(round_t * 2.0), 14 * (1 - math.cos(round_t * 2.0))))
    wait = (1 - come) * math.sin(t * 2.5)
    his = his_hand(np.array((548 + 29 * (1 - come), 1202 + 13 * (1 - come) + 14 * wait)) + roam, -152 + f + 2 * (1 - come) + 9 * wait, 0.9 + 0.1 * come)
    dx, bob = walk(t)
    hers = mix((362 + dx, 1500 + bob), (532, 1202), come) + roam
    angle = mix(72.0, -28.0, come) - f
    return [her_hand(hers, float(angle), 1.1, float(mix(0.74, 1.0, come)), shoulder=(292 + dx, 1348 + bob)), his]


def walk_start() -> float:
    """When she first shows at the left edge."""
    return cues()[0][12] - 1.0


def walk(t: float) -> tuple[float, float]:
    """Where she is on her way in: how far left of her place, and how high her step lifts her."""
    u = min(1.0, max(0.0, (t - walk_start()) / 1.15))
    return -370.0 * (1 - u) ** 1.5, -16.0 * abs(math.sin(u * math.pi * 3))


def room(s: Sheet, t: float, day: float) -> None:
    """The ward's wall, night or day, and the disc the lamp puts on it."""
    night = mix((44, 52, 96), (150, 176, 190), day)
    s.rect(-600, -600, 1700, 2600, night.tolist(), 0)
    glow = mix((250, 196, 104), (250, 236, 198), day)
    for r, u in ((640, 0.34), (575, 0.62), (515, 1.0)):
        s.oval(540, 850, r, r * 0.95, mix(night, glow, u).tolist(), 0)


def flower(s: Sheet, x, y, r: float, color) -> None:
    """A drawn flower."""
    for j in range(5):
        p = polar((x, y), 72 * j - 90, r * 0.8)
        s.oval(p[0], p[1], r * 0.62, r * 0.62, color, 0, 2)
    s.oval(x, y, r * 0.5, r * 0.5, (244, 188, 52), 0, 2)


def plaster(s: Sheet, a, b, c, flowers: int = 0) -> None:
    """An arm in plaster, bent at the elbow `b`, with the hand's tips out at `c`."""
    for color, w in ((INK, 92), (PLASTER, 80)):
        s.stroke([a, b, c], color, w)
    s.oval(c[0], c[1], 30, 28, SKIN, 0, 4)
    spots = [mix(a, b, u) for u in (0.45, 0.75, 1.0)] + [mix(b, c, u) for u in (0.22, 0.42, 0.62, 0.78)]
    for i, p in enumerate(spots[:flowers]):
        flower(s, p[0], p[1] - 14 + (i % 2) * 30, 19, (RED, CORAL, (128, 82, 150))[i % 3])


def bed(s: Sheet, x0: float, color) -> None:
    """A bed seen from its foot: headboard, pillow."""
    s.rect(x0, 1110, x0 + 390, 1700, (110, 80, 82), 14, 5, 60)
    s.rect(x0 + 40, 1160, x0 + 350, 1340, (232, 232, 238), 6, 4, 80)


def covers(s: Sheet, x0: float, color) -> None:
    """The blanket over whoever lies or sits there."""
    s.rect(x0 - 10, 1490, x0 + 400, 2000, color, 16, 5, 70)
    s.rect(x0 - 10, 1490, x0 + 400, 1545, (240, 236, 226), 0, 4, 24)


def girl_head(s: Sheet, x, y, mood: str, t: float, d: int = 1) -> None:
    """Her: a black bob with a red clip."""
    s.oval(x, y - 6, 112, 108, HAIR, 8, 5)
    s.oval(x, y + 8, 86, 86, SKIN, 0, 4)
    face(s, x, y + 8, 86, mood, t, d)
    s.poly([(x - 90, y - 14), (x - 72, y - 78), (x, y - 102), (x + 78, y - 74), (x + 92, y - 16), (x + 30, y - 54), (x - 30, y - 46)], HAIR, 0, 0)
    s.oval(x - 56 * d, y - 66, 30, 17, RED, 4, 4, -25 * d)
    for side in (-1, 1):
        s.oval(x + side * 54, y + 36, 17, 11, (232, 112, 130), 0)


def girl(s: Sheet, mood: str, t: float, d: int = 1) -> None:
    """Her in bed: pajamas and head."""
    s.poly([(130, 1350), (300, 1350), (350, 1640), (80, 1640)], CORAL, 12, 5)
    girl_head(s, 215, 1245, mood, t, d)


def man(s: Sheet, mood: str, t: float, turned_away: bool = False) -> None:
    """Him in bed: bald, white brows and mustache, his right arm in plaster; turned away he shows only his back."""
    x, y = 865, 1245
    s.poly([(780, 1350), (950, 1350), (1000, 1640), (730, 1640)], SAGE, 12, 5)
    s.oval(x, y, 88, 94, OLD_SKIN, 8, 5)
    for side in (-1, 1):
        s.oval(x + side * 86, y + 6, 24, 38, WHITE, 0, 4)
    if turned_away:
        # The back of his head, and the blanket pulled over his ears.
        s.oval(x - 16, y - 46, 22, 14, (250, 214, 196), 0, 0, -30)
        s.rect(x - 140, y - 2, x + 140, y + 290, BLANKET_B, 12, 5, 110)
        for k in (-60, 0, 60):
            s.stroke([(x + k, y + 30), (x + k * 1.3, y + 150)], (146, 98, 66), 10)
        return
    face(s, x, y, 88, mood, t, -1)
    for side in (-1, 1):
        s.stroke([(x + side * 56, y - 40), (x + side * 14, y - 30 if mood == "angry" else y - 46)], WHITE, 18)
        s.stroke([(x - 8, y + 28), (x + side * 34, y + 28), (x + side * 60, y + 46)], WHITE, 22)


def lamp(s: Sheet, on: float) -> None:
    """The lamp on its stool between the beds, which throws the shadow."""
    s.rect(460, 1615, 620, 1640, (110, 80, 82), 8, 4, 8)
    for x in (480, 600):
        s.stroke([(x, 1640), (x, 1760)], INK, 20)
    s.poly([(498, 1520), (582, 1520), (606, 1590), (474, 1590)], mix((150, 92, 70), (250, 206, 96), on).tolist(), 8, 5)
    s.stroke([(540, 1590), (540, 1614)], INK, 14)


def standing_girl(s: Sheet, t: float) -> None:
    """Her on her feet, her back to us and one arm up into the light; the healed hand waits at the small of her back."""
    dx, bob = walk(t)
    # Her legs swing while she walks and stand together once she is there.
    swing = 34 * math.sin((t - walk_start()) / 1.15 * math.pi * 3) * min(1.0, -dx / 60)
    for x, move in ((192, swing), (262, -swing)):
        s.stroke([(x + dx, 1560 + bob), (x + dx + move, 1780)], INK, 40)
        s.stroke([(x + dx + move, 1780), (x + dx + move + 24, 1786)], INK, 34)
    s.poly([(160 + dx, 1310 + bob), (300 + dx, 1310 + bob), (330 + dx, 1620 + bob), (130 + dx, 1620 + bob)], CORAL, 14, 5)
    s.stroke([(230 + dx, 1345 + bob), (230 + dx, 1600 + bob)], (190, 76, 72), 7)
    # Her head from behind, turned just far enough to show a smiling eye and cheek.
    x, y = 232 + dx, 1220 + bob
    s.oval(x + 46, y + 22, 76, 80, SKIN, 6, 5)
    s.oval(x - 6, y - 4, 104, 106, HAIR, 8, 5)
    s.stroke([(x + 98, y + 14), (x + 108, y + 6), (x + 118, y + 14)], INK, 7)
    s.oval(x + 102, y + 44, 14, 10, (232, 112, 130), 0)
    s.oval(x - 50, y - 62, 30, 17, RED, 4, 4, -25)
    # Elbow out, the forearm across her back.
    for color, w in ((INK, 60), (CORAL, 48)):
        s.stroke([(172 + dx, 1350 + bob), (88 + dx, 1475 + bob), (178 + dx, 1500 + bob)], color, w)
    palm(s, Hand((178 + dx, 1500 + bob), 8, 1, (88 + dx, 1475 + bob), size=0.62, spread=0.9), SKIN)


def view_at(t: float) -> tuple[float, float, float]:
    """The camera: a slow push for the hand that comes, and in on the hidden hand at the end."""
    L = cues()[0]
    push = span(t, L[3], 0.8) - span(t, L[6], 0.6)
    look = span(t, L[13] + 0.1, 0.5) - span(t, L[14] - 0.1, 0.5)
    base = mix((540, 960, 1.0), (540, 995, 1.14), push)
    cx, cy, z = mix(base, (515, 945, 1.15), look)
    return float(cx), float(cy), float(z)


def draw(t: float) -> np.ndarray:
    """The whole picture at `t` seconds; as she leaves, the ward with her fades into the ward without her."""
    gone = cues()[0][11] - GONE
    u = span(t, gone - 0.2, 0.2)
    if u <= 0 or t >= gone:
        return scene(t, t < gone)
    return mix(scene(t, True), scene(t, False), u)


def scene(t: float, here: bool) -> np.ndarray:
    """The ward at `t` seconds; `here` is whether she is still in her bed with her hands and bird."""
    L = cues()[0]
    gone = L[11] - GONE
    day = span(t, L[8] - 0.1, 0.25) - span(t, gone, 0.25)
    night = L[7] <= t < L[8]
    s = Sheet(view_at(t), (44, 52, 96))
    room(s, t, day)
    hands = pose(t) if here or t >= L[11] else []
    if night:
        # Each night the lamp goes down and comes up again, and one more flower is on her plaster.
        dim = math.sin(min(1.0, (t - L[7]) / (L[8] - 0.1 - L[7])) * math.pi) ** 2
    else:
        dim = 0.0
    if hands:
        shadow(s, hands)
    standing = t >= walk_start()
    bed(s, 20, BLANKET_A)
    bed(s, 670, BLANKET_B)
    nights = 1 + int(min(6.0, max(0.0, (t - L[7]) / (L[8] - L[7]) * 7)))
    flowers = nights if t >= L[7] else (1 if t >= L[5] else 0)

    hooked = word("thumb")
    her = "angry" if t < L[3] else "soft" if t < L[3] + 1.2 else "shock" if t < hooked + 0.3 else "happy"
    if L[6] <= t < word("fly"):
        her = "flat"
    if L[9] <= t < L[10]:
        her = "happy"
    if L[10] <= t < L[11]:
        her = "bliss" if t < word("lets") else "soft"
    him = "angry" if t < L[4] else "soft" if t < L[5] else "shock" if t < L[6] else "flat" if t < word("fly") else "happy"
    if L[8] <= t < L[11]:
        him = "soft" if t < L[10] else "tired"
    if L[11] <= t:
        him = "tired" if t < L[12] + 0.3 else "shock" if t < L[13] else "happy"

    if here and t < L[11]:
        girl(s, her, t)
    man(s, him, t, turned_away=L[2] - 0.1 <= t < L[3] + 0.15)
    covers(s, 20, BLANKET_A)
    covers(s, 670, BLANKET_B)
    if not (L[2] - 0.1 <= t < L[3] + 0.15):
        # His plaster lies on the blanket.
        plaster(s, (945, 1400), (975, 1500), (850, 1515))
    if here and t < L[11]:
        if t < L[8] - 0.1:
            plaster(s, (135, 1400), (105, 1500), (235, 1515), flowers)
        else:
            # Sawn off: the two halves and the saw on her blanket.
            for x, a in ((70, -18), (250, 24)):
                s.oval(x + 40, 1640, 92, 38, PLASTER, 8, 5, a)
                flower(s, x + 30, 1636, 15, RED)
            s.poly([(90, 1710), (300, 1690), (300, 1722), (90, 1742)], (170, 178, 190), 8, 4)
            s.rect(290, 1668, 356, 1730, (168, 108, 70), 8, 4, 18)
            if t < L[9]:
                # Her left arm, free again, held up to look at.
                for color, w in ((INK, 62), (CORAL, 50)):
                    s.stroke([(150, 1390), (110, 1480), (170, 1520)], color, w)
                palm(s, Hand((170, 1520), -70, 1, (110, 1480), size=0.6), SKIN)
    lamp(s, 1 - day - dim * 0.9)
    if standing:
        standing_girl(s, t)
    for h in hands:
        draw_hand(s, h)
    if L[6] <= t < word("fly") and t >= word("count"):
        n = 1 + int((t - word("count")) / 0.22) % 3
        s.text(str(n), 540, 1400, 130, WHITE)
    if night:
        s.img[:] = (s.img * (1 - 0.45 * dim)).astype(np.uint8)
    return np.clip(s.img * paper.grain(), 0, 255)


@kind(arrive="cut", sound="none", moves=True)
def ward(ctx: Ctx, el: Element) -> None:
    """V156's picture."""
    ctx.canvas[:] = draw(ctx.f / ctx.fps)


KINDS = {"ward": ward}
