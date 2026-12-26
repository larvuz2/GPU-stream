# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Writes one ballot per reader: the same seventeen stories, each time in another order.

The orders are one shuffle, turned and mirrored, so that no story sits near the top for every reader.
"""

import json
import pathlib
import random

HERE = pathlib.Path(__file__).parent
READERS = 5


def orders(names: list[str]) -> list[list[str]]:
    """One order for each reader, from a fixed seed."""
    base = sorted(names)
    random.Random(24).shuffle(base)
    out = []
    for i in range(READERS):
        turn = i * len(base) // READERS
        order = base[turn:] + base[:turn]
        out.append(order[::-1] if i % 2 else order)
    return out


def main() -> None:
    """Write `ballot-1.txt` to `ballot-5.txt` and the key that says which number is which story."""
    stories = json.loads((HERE / "stories.json").read_text())
    key = {}
    for i, order in enumerate(orders(list(stories)), 1):
        lines = [f"{n}. {stories[name]}" for n, name in enumerate(order, 1)]
        (HERE / f"ballot-{i}.txt").write_text("\n\n".join(lines) + "\n")
        key[i] = dict(enumerate(order, 1))
    (HERE.parent.parent / "keys" / "stories.json").write_text(
        json.dumps(key, indent=1) + "\n"
    )


main()
