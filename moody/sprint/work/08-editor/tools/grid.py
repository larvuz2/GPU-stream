# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Put covers side by side as a profile grid shows them, to judge them together.

    /opt/moody-tools/bin/python moody/sprint/work/08-editor/tools/grid.py OUT CARD... [--width 360]

The covers are read from ``media/<card>-cover.jpg`` and laid three wide in the order given, so the
first three cards are the top row, where pinned posts sit. Each tile is the middle 3:4 of the 9:16
cover. That is taken to be what a profile grid shows; it was not checked on a phone.
"""

from __future__ import annotations

import argparse
from pathlib import Path

from PIL import Image

MEDIA = Path(__file__).resolve().parent.parent / "media"
COLUMNS, GAP = 3, 2


def tile(card: str, width: int) -> Image.Image:
    """The middle 3:4 of a card's cover, scaled to `width`."""
    cover = Image.open(MEDIA / f"{card}-cover.jpg").convert("RGB")
    height = cover.width * 4 // 3
    top = (cover.height - height) // 2
    return cover.crop((0, top, cover.width, top + height)).resize((width, width * 4 // 3), Image.Resampling.LANCZOS)


def grid(cards: list[str], width: int) -> Image.Image:
    """The tiles of `cards`, three wide, with a thin white line between them."""
    height = width * 4 // 3
    rows = (len(cards) + COLUMNS - 1) // COLUMNS
    whole = Image.new("RGB", (COLUMNS * (width + GAP) - GAP, rows * (height + GAP) - GAP), "white")
    for index, card in enumerate(cards):
        row, column = divmod(index, COLUMNS)
        whole.paste(tile(card, width), (column * (width + GAP), row * (height + GAP)))
    return whole


def main() -> None:
    """Write the grid the command line names."""
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("out", type=Path)
    parser.add_argument("cards", nargs="+")
    parser.add_argument("--width", type=int, default=360, help="pixels across one tile")
    arguments = parser.parse_args()
    grid(arguments.cards, arguments.width).save(arguments.out, quality=90)


if __name__ == "__main__":
    main()
