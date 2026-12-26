# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Hold the figures of `measure.py` against the Gatekeeper's verdicts.

    python3 compare.py figures.jsonl

For each figure: the chance that a first version that passed looks better on it than one that did not (0.5 is a
coin), with the exact chance of a split at least that uneven among all ways to name four passes in nineteen; how many second versions
moved the right way; and the chance that a version a verdict blamed for the fault it measures looks worse than one not
blamed. `faults.csv` holds the blame, written before any figure was read.
"""

from __future__ import annotations

import csv
import json
import sys
from itertools import combinations
from pathlib import Path

GOOD = {"open": 1, "dark": 1, "hold": -1, "hold_open": -1, "thirds": 1, "later": 1, "empty": -1, "empty_low": -1, "cover": -1, "tail": -1, "sharp": 1}
FAULT = {"open": "open", "dark": "open", "hold": "wait", "hold_open": "open", "thirds": "same", "later": "same", "empty": "empty",
         "empty_low": "empty", "cover": "cover", "tail": "tail", "sharp": "soft"}


def above(high: list[float], low: list[float]) -> float:
    """The chance that one of `high` is over one of `low`, a tie counting half."""
    return sum((a > b) + (a == b) / 2 for a in high for b in low) / (len(high) * len(low))


def main() -> None:
    """Print the table."""
    figures = {row["version"]: row for row in map(json.loads, Path(sys.argv[1]).read_text().splitlines())}
    judged = list(csv.DictReader(Path(__file__).with_name("faults.csv").open()))
    first = [row for row in judged if row["version"].endswith("-1")]
    second = [row["version"] for row in judged if row["version"].endswith("-2")]
    print(f"{'figure':10}{'pass over not':>15}{'chance':>8}{'2nd better/worse':>18}{'blamed over not':>17}{'blamed':>8}")
    for name, sign in GOOD.items():
        values = [sign * figures[row["version"]][name] for row in first]
        passed = {at for at, row in enumerate(first) if row["verdict"] == "pass"}

        def split(chosen: set[int], values: list[float] = values) -> float:
            return above([values[at] for at in chosen], [value for at, value in enumerate(values) if at not in chosen])

        found = split(passed)
        every = [split(set(chosen)) for chosen in combinations(range(len(first)), len(passed))]
        chance = sum(abs(value - 0.5) >= abs(found - 0.5) - 1e-9 for value in every) / len(every)
        moved = [sign * (figures[version][name] - figures[version[:-1] + "1"][name]) for version in second]
        blamed = [-sign * figures[row["version"]][name] for row in judged if row[FAULT[name]]]
        spared = [-sign * figures[row["version"]][name] for row in judged if not row[FAULT[name]]]
        print(f"{name:10}{found:15.2f}{chance:8.2f}{sum(m > 0 for m in moved):12}/{sum(m < 0 for m in moved):<5}{above(blamed, spared):17.2f}{len(blamed):8}")


if __name__ == "__main__":
    main()
