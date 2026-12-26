# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Draw V45's objects as cut-out pieces: the coat, its pocket, the three finds, the lockers, the note, train, and sea.

Every drawing is made at twice the size it is saved at, so its edges come out smooth.
"""

import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = Path(__file__).parent
FONTS = Path("/usr/share/fonts/truetype")
BLACK = FONTS / "archivo-black/ArchivoBlack-Regular.ttf"
TYPE = FONTS / "courierprime/CourierPrime-Regular.ttf"
HAND = FONTS / "caveatbrush/CaveatBrush-Regular.ttf"

INK = (34, 28, 26)
RED = (198, 40, 40)
CREAM = (244, 236, 214)
WATERLINE = 1380
"""The row of the sea's drawing below which the water lies in front of the whale."""
BRASS = (222, 170, 58)
BRASS_DARK = (140, 98, 28)
COAT = (38, 74, 92)
COAT_DARK = (24, 49, 63)
STEEL = (116, 140, 150)


def font(path, size):
    """A face at a size."""
    return ImageFont.truetype(str(path), size)


def canvas(w, h, fill=(0, 0, 0, 0)):
    """An image and its pen."""
    image = Image.new("RGBA", (w, h), fill)
    return image, ImageDraw.Draw(image)


def save(image, name, shadow=True, shrink=2):
    """Shrink a drawing, lay a soft shadow under it, and write it beside this script.

    A piece the camera comes close to keeps its full size (`shrink` 1), so it stays sharp.
    """
    image = image.resize((image.width // shrink, image.height // shrink), Image.LANCZOS)
    if shadow:
        pad = 40
        out = Image.new("RGBA", (image.width + 2 * pad, image.height + 2 * pad))
        cast = Image.new("RGBA", out.size)
        cast.paste((20, 10, 0, 130), (pad + 12, pad + 18), image.getchannel("A"))
        out.alpha_composite(cast.filter(ImageFilter.GaussianBlur(14)))
        out.alpha_composite(image, (pad, pad))
        image = out
    image.save(HERE / f"{name}.png")


def coat():
    """A buttoned coat seen from the front."""
    im, d = canvas(1800, 2200)
    d.polygon([(560, 120), (1240, 120), (1560, 330), (1450, 800), (1500, 2120), (300, 2120), (350, 800), (240, 330)], fill=COAT, outline=INK, width=14)
    for side in (-1, 1):
        x = 900 + side * 660
        d.polygon([(900 + side * 640, 320), (x + side * 190, 700), (x + side * 150, 1650), (x - side * 40, 1670), (x - side * 100, 800)], fill=COAT, outline=INK, width=14)
        d.polygon([(900, 560), (900 + side * 340, 120), (900 + side * 420, 420), (900 + side * 250, 470), (900 + side * 330, 600), (900, 980)], fill=COAT_DARK, outline=INK, width=12)
    d.polygon([(660, 120), (1140, 120), (900, 500)], fill=(150, 52, 44), outline=INK, width=10)
    d.line((900, 960, 900, 2120), fill=INK, width=12)
    for y in (1040, 1350, 1660):
        d.ellipse((780, y, 870, y + 90), fill=(196, 160, 110), outline=INK, width=8)
    d.rounded_rectangle((990, 1380, 1400, 1480), 20, fill=(10, 20, 28))
    save(im, "coat")


def pocket():
    """The pocket's front, which covers the lower half of what sticks out of it."""
    im, d = canvas(520, 440)
    d.polygon([(20, 40), (500, 40), (480, 330), (260, 420), (40, 330)], fill=COAT_DARK, outline=INK, width=14)
    for x in range(50, 470, 46):
        d.line((x, 92, x + 24, 92), fill=(196, 160, 110), width=8)
    save(im, "pocket")


def ticket(name, punched):
    """A card train ticket, held tall, with a hole through it once it has been used."""
    im, d = canvas(1000, 1500)
    d.rounded_rectangle((10, 10, 990, 1490), 60, fill=(245, 196, 96), outline=INK, width=14)
    d.rectangle((60, 60, 940, 280), fill=(150, 52, 44))
    d.text((500, 170), "TRAIN TICKET", font=font(BLACK, 100), fill=CREAM, anchor="mm")
    d.text((500, 470), "PELLOW", font=font(BLACK, 195), fill=INK, anchor="mm")
    d.text((500, 690), "BAY", font=font(BLACK, 195), fill=INK, anchor="mm")
    d.text((500, 890), "ONE ADULT", font=font(TYPE, 100), fill=INK, anchor="mm")
    d.text((500, 1000), "ONE WAY", font=font(TYPE, 100), fill=INK, anchor="mm")
    for x in range(60, 920, 60):
        d.line((x, 1110, x + 30, 1110), fill=INK, width=8)
    d.text((500, 1220), "No. 004217", font=font(TYPE, 80), fill=INK, anchor="mm")
    if punched:
        d.ellipse((390, 1280, 610, 1460), fill=(0, 0, 0, 0), outline=INK, width=16)
    save(im, name, shrink=1)


def key():
    """A brass key, standing, with a paper tag that carries its number."""
    im, d = canvas(900, 1500)
    d.line((330, 420, 570, 900), fill=(160, 60, 50), width=18)
    d.rectangle((250, 500, 410, 1420), fill=BRASS, outline=BRASS_DARK, width=20)
    for y0, reach in ((1140, 640), (1300, 560)):
        d.rectangle((405, y0, reach, y0 + 100), fill=BRASS, outline=BRASS_DARK, width=20)
    d.ellipse((60, 30, 600, 570), fill=BRASS, outline=BRASS_DARK, width=22)
    d.ellipse((200, 170, 460, 430), fill=(0, 0, 0, 0), outline=BRASS_DARK, width=22)
    d.line((110, 260, 190, 130), fill=(255, 226, 150), width=30)
    d.polygon([(490, 830), (660, 830), (860, 960), (860, 1330), (290 + 190, 1330), (480, 960)], fill=CREAM, outline=INK, width=14)
    d.ellipse((545, 900, 605, 960), fill=INK)
    d.text((670, 1150), "17", font=font(BLACK, 230), fill=INK, anchor="mm")
    save(im, "key", shrink=1)


def station_map():
    """A hand-drawn plan of a station with a cross on its locker wall."""
    im, d = canvas(1300, 1800)
    d.rectangle((10, 10, 1290, 1790), fill=CREAM, outline=INK, width=12)
    d.line((650, 20, 650, 1780), fill=(214, 202, 176), width=6)
    d.text((650, 150), "OUR STATION", font=font(HAND, 170), fill=INK, anchor="mm")
    for y, label in ((420, "platform 1"), (660, "platform 2")):
        d.line((90, y, 1210, y), fill=INK, width=12)
        d.line((90, y + 80, 1210, y + 80), fill=INK, width=12)
        for x in range(120, 1210, 90):
            d.line((x, y - 14, x, y + 94), fill=INK, width=8)
        d.text((110, y - 70), label, font=font(HAND, 100), fill=INK, anchor="lm")
    d.rectangle((110, 900, 620, 1180), outline=INK, width=12)
    d.text((365, 1040), "ticket hall", font=font(HAND, 100), fill=INK, anchor="mm")
    for i in range(4):
        for j in range(3):
            d.rectangle((560 + i * 160, 1250 + j * 130, 690 + i * 160, 1360 + j * 130), outline=INK, width=10)
    d.text((880, 1710), "lockers", font=font(HAND, 130), fill=INK, anchor="mm")
    d.line((710, 1260, 1050, 1620), fill=RED, width=60)
    d.line((1050, 1260, 710, 1620), fill=RED, width=60)
    save(im, "map", shrink=1)


def binoculars(d, x, y, s):
    """A pair of binoculars, its left top corner at `x, y`, scaled by `s`."""
    def box(a, b, c, e):
        return (x + a * s, y + b * s, x + c * s, y + e * s)

    for left in (0, 260):
        d.rounded_rectangle(box(left + 40, 0, left + 180, 140), 30 * s, fill=(30, 26, 26), outline=BRASS, width=int(10 * s))
        d.rounded_rectangle(box(left, 110, left + 220, 420), 60 * s, fill=(46, 40, 40), outline=INK, width=int(10 * s))
        d.ellipse(box(left + 20, 330, left + 200, 450), fill=(90, 160, 190), outline=BRASS, width=int(14 * s))
        d.line(box(left + 60, 370, left + 100, 355), fill=(225, 245, 250), width=int(16 * s))
    d.rectangle(box(215, 160, 265, 260), fill=BRASS)


def lockers(name, opened):
    """A wall of numbered lockers, seventeen open with what it holds in sight when `opened`."""
    im, d = canvas(1800, 2640)
    d.rectangle((0, 0, 1800, 2640), fill=(62, 76, 84), outline=INK, width=16)
    for number, (col, row) in zip(range(13, 25), [(c, r) for r in range(4) for c in range(3)]):
        x, y = 50 + col * 575, 50 + row * 640
        here = number == 17
        d.rectangle((x, y, x + 550, y + 615), fill=STEEL, outline=INK, width=12)
        if here and opened:
            d.rectangle((x + 12, y + 12, x + 538, y + 603), fill=(22, 24, 28))
            binoculars(d, x + 40, y + 140, 0.98)
            d.polygon([(x + 300, y + 430), (x + 520, y + 410), (x + 535, y + 590), (x + 320, y + 600)], fill=CREAM, outline=INK, width=8)
            for line in range(3):
                d.line((x + 340, y + 462 + line * 40, x + 500, y + 450 + line * 40), fill=INK, width=10)
        else:
            for slot in range(3):
                d.line((x + 150, y + 70 + slot * 40, x + 400, y + 70 + slot * 40), fill=INK, width=14)
            d.text((x + 275, y + 330), str(number), font=font(BLACK, 200), fill=CREAM if here else INK, anchor="mm")
            if here:
                d.rectangle((x + 8, y + 8, x + 542, y + 607), outline=RED, width=28)
            d.ellipse((x + 240, y + 480, x + 310, y + 550), fill=BRASS, outline=INK, width=10)
    save(im, name, shrink=1)


def note():
    """The note from the locker, in handwriting."""
    im, d = canvas(1600, 1500)
    d.polygon([(30, 60), (1560, 20), (1580, 1450), (50, 1480)], fill=CREAM, outline=INK, width=10)
    for y in range(330, 1400, 190):
        d.line((110, y + 80, 1500, y + 62), fill=(170, 190, 205), width=6)
    for i, line in enumerate(["I never got to", "see the whales.", "Please go", "for me."]):
        d.text((800, 290 + i * 280), line, font=font(HAND, 210), fill=(30, 45, 90), anchor="mm")
    save(im, "note")


def train():
    """A small engine and two carriages, running to the right."""
    im, d = canvas(1900, 560)
    for x in (30, 610):
        d.rounded_rectangle((x, 130, x + 550, 420), 40, fill=(150, 52, 44), outline=INK, width=14)
        for window in range(4):
            d.rectangle((x + 40 + window * 125, 180, x + 135 + window * 125, 290), fill=(255, 226, 150), outline=INK, width=10)
    d.polygon([(1200, 90), (1480, 90), (1480, 190), (1780, 190), (1870, 420), (1200, 420)], fill=COAT, outline=INK, width=14)
    d.rectangle((1250, 140, 1420, 260), fill=(255, 226, 150), outline=INK, width=10)
    d.rectangle((1620, 60, 1700, 190), fill=INK)
    for x, y, r in ((1600, 40, 36), (1500, 30, 28)):
        d.ellipse((x - r, y - r, x + r, y + r), fill=CREAM, outline=INK, width=6)
    for x in (130, 450, 710, 1030, 1310, 1520, 1730):
        d.ellipse((x - 65, 390, x + 65, 520), fill=INK, outline=BRASS, width=14)
    save(im, "train")


def sea():
    """Evening sea at Pellow Bay, a whale's back and spout in the distance."""
    im, d = canvas(1600, 2000)
    for y in range(1100):
        t = y / 1100
        d.line((0, y, 1600, y), fill=(int(60 + 190 * t), int(80 + 100 * t), int(140 - 10 * t), 255))
    d.ellipse((980, 720, 1340, 1080), fill=(255, 214, 120))
    for y in range(1000, 2000):
        t = (y - 1000) / 1000
        d.line((0, y, 1600, y), fill=(int(24 - 12 * t), int(96 - 60 * t), int(128 - 60 * t), 255))
    for i, y in enumerate(range(1060, 1960, 80)):
        for x in range((i % 2) * 130 - 100, 1600, 300):
            d.arc((x, y, x + 150, y + 40), 200, 340, fill=(120, 190, 205), width=8)
    d.polygon([(40, 1040), (210, 820), (330, 930), (430, 870), (640, 1040)], fill=(36, 44, 70))
    d.rectangle((24, 24, 1576, 1976), outline=CREAM, width=48)
    front_water(im)
    save(im, "sea")


def front_water(behind):
    """The sea in front of the whale: a row of crests along the waterline and a ring of foam where the flukes break through.

    It keeps the sea's own size, margin included, so both are placed with the same numbers.
    """
    edge = [(x, WATERLINE - 34 * abs(math.sin((x - 48) * math.pi / 188))) for x in range(48, 1553, 4)]
    mask = Image.new("L", (1600, 2000))
    m = ImageDraw.Draw(mask)
    m.polygon([(0, WATERLINE), *edge, (1600, WATERLINE), (1600, 2000), (0, 2000)], fill=255)
    front = Image.new("RGBA", behind.size)
    front.paste(behind, (0, 0), mask)
    d = ImageDraw.Draw(front)
    d.line(edge, fill=(150, 205, 215), width=14)
    d.arc((600, WATERLINE - 60, 1000, WATERLINE + 70), 0, 180, fill=(235, 248, 250), width=26)
    d.arc((520, WATERLINE - 60, 1080, WATERLINE + 140), 25, 155, fill=(235, 248, 250), width=14)
    for x, y, r in ((620, 1340, 22), (668, 1300, 14), (940, 1298, 16), (990, 1345, 24), (1040, 1310, 10), (560, 1310, 10)):
        d.ellipse((x - r, y - r, x + r, y + r), fill=(235, 248, 250))
    out = Image.new("RGBA", (880, 1080))
    out.alpha_composite(front.resize((800, 1000), Image.LANCZOS), (40, 40))
    out.save(HERE / "water.png")


def tail():
    """A whale's flukes, water running off them."""
    im, d = canvas(1400, 1200)
    body = (16, 24, 40)
    d.polygon([(590, 1180), (650, 760), (640, 560), (500, 420), (260, 340), (40, 120), (330, 170), (560, 250), (700, 420),
               (840, 250), (1070, 170), (1360, 120), (1140, 340), (900, 420), (760, 560), (750, 760), (830, 1180)], fill=body, outline=(150, 190, 210), width=12)
    for x, y in ((90, 190), (200, 330), (320, 400), (1100, 390), (1220, 300), (1310, 200), (600, 800), (820, 900)):
        d.ellipse((x, y, x + 24, y + 70), fill=(210, 240, 250))
    save(im, "tail", shadow=False)


if __name__ == "__main__":
    coat()
    pocket()
    ticket("ticket", False)
    ticket("punched", True)
    key()
    station_map()
    lockers("lockers", False)
    lockers("open", True)
    note()
    train()
    sea()
    tail()
