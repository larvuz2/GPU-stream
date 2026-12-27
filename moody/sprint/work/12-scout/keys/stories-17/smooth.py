# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Has the real PhotoCraft take a drawn face apart, spot by spot: `python3 smooth.py <photocraft-cli> <folder>`.

PhotoCraft 0.23.1 (`src/statue/render.sh` of seat 06 fetches it). A face with a mole, a scar, and freckles, on skin
with a soft light and a little grain, gets one dab of the Spot Healing Brush for each; then the same brush goes over
nose, eyebrows, and mouth. Prints how far each healed place is from the same face drawn without it.
"""

import json
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

SIZE = 900
MOLE = (520, 520, 30)
FRECKLES = [
    (330, 520, 11), (365, 545, 9), (310, 560, 10), (350, 585, 11), (390, 575, 8),
    (590, 540, 10), (620, 570, 11), (570, 590, 9), (640, 525, 9), (605, 605, 10),
]  # fmt: skip
SCAR = [(560, 250), (585, 285), (600, 330)]
FEATURES = {
    "nose": ([(450, 440), (450, 480), (450, 520), (450, 545)], 120),
    "eyebrows": ([(290, 345), (330, 330), (370, 330), (400, 345)], 60),
    "mouth": ([(350, 670), (400, 700), (450, 710), (500, 700), (550, 670)], 80),
}


def face(spots: bool) -> Image.Image:
    im = Image.new("RGB", (SIZE, SIZE), "#cfd8e2")
    d = ImageDraw.Draw(im)
    d.ellipse([170, 110, 730, 850], fill="#eebb94")
    y, x = np.mgrid[0:SIZE, 0:SIZE]
    light = 1.06 - 0.16 * np.hypot(x - 380, y - 360) / 500
    im = Image.fromarray(
        (np.asarray(im) * light[..., None]).clip(0, 255).astype("uint8")
    )
    d = ImageDraw.Draw(im)
    for cx in (345, 555):
        d.ellipse([cx - 42, 390, cx + 42, 450], fill="#ffffff")
        d.ellipse([cx - 17, 403, cx + 17, 437], fill="#26221f")
        d.arc([cx - 65, 325, cx + 65, 400], 200, 340, fill="#4a2e1c", width=16)
    d.arc([410, 440, 490, 560], 20, 160, fill="#a8704c", width=9)
    d.arc([350, 600, 550, 710], 20, 160, fill="#9a3a34", width=12)
    if spots:
        for cx, cy, r in [*FRECKLES, MOLE]:
            d.ellipse([cx - r, cy - r, cx + r, cy + r], fill="#8a5232")
        d.line(SCAR, fill="#c8705c", width=9)
    grain = np.random.default_rng(3).normal(0, 2.2, (SIZE, SIZE, 1))
    soft = np.asarray(im.filter(ImageFilter.GaussianBlur(1.2))).astype(float)
    return Image.fromarray((soft + grain).clip(0, 255).astype("uint8"))


def dab(points: list, size: float) -> str:
    """The parameters of one stroke of the brush."""
    return json.dumps({"points": points, "size": size, "hardness": 80})


def heal(cli: str, source: Path, out: Path, dabs: list) -> np.ndarray:
    commands = [
        x for one in dabs for x in ("--cmd", "paint.spotHealing", "--params", one)
    ]
    subprocess.run(
        [cli, "run", str(source), *commands, "--out", str(out)],
        check=True,
        capture_output=True,
        text=True,
    )
    return np.asarray(Image.open(out).convert("RGB")).astype(float)


def main(cli: str, folder: Path) -> None:
    face(True).save(folder / "face.png")
    plain = np.asarray(face(False)).astype(float)
    spotted = np.asarray(face(True)).astype(float)
    small = [dab([[x, y]], 2.8 * r) for x, y, r in [*FRECKLES, MOLE]] + [
        dab([list(p) for p in SCAR], 26)
    ]
    healed = heal(cli, folder / "face.png", folder / "healed.png", small)
    for name, (x, y, r) in {"freckle": FRECKLES[0], "mole": MOLE}.items():
        cut = np.s_[y - r : y + r, x - r : x + r]
        before = np.abs(spotted[cut] - plain[cut]).mean()
        print(
            name,
            f"off by {before:.1f} of 255 before, {np.abs(healed[cut] - plain[cut]).mean():.1f} after",
        )
    more = []
    for name, (points, size) in FEATURES.items():
        strokes = (
            [points]
            if name != "eyebrows"
            else [points, [(x + 210, y) for x, y in points]]
        )
        more += [dab([list(p) for p in one], size) for one in strokes]
    heal(cli, folder / "healed.png", folder / "egg.png", more)
    row = [
        Image.open(folder / f"{n}.png").convert("RGB")
        for n in ("face", "healed", "egg")
    ]
    sheet = Image.new("RGB", (3 * SIZE, SIZE))
    for i, one in enumerate(row):
        sheet.paste(one, (i * SIZE, 0))
    sheet.resize((1500, 500)).save(folder / "row.png")


if __name__ == "__main__":
    main(sys.argv[1], Path(sys.argv[2]))
