# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""The `.json` of a mixed card: the maker's, marked final, with the mix's credit and remake command.

    python3 deliver.py CARD SEAT REMAKE [MUSIC CREDIT]

The maker's `.json` is read from their fetched branch, so that claims they changed or dropped follow the picture.
A music credit given replaces theirs; without one theirs stand.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path


def main() -> None:
    """Writes `media/<card>.json` beside the mixed video."""
    card, seat, remake = sys.argv[1:4]
    source = f"origin/claude/sprint-{seat}:moody/sprint/work/{seat}/media/{card}.json"
    record = json.loads(subprocess.run(["git", "show", source], check=True, capture_output=True).stdout)
    if len(sys.argv) > 4:
        record["credits"] = [c for c in record.get("credits", []) if not c.startswith("Music")] + [sys.argv[4]]
    record["sound"] = "final"
    record["remake"] = remake
    out = Path(__file__).parent.parent / "media" / f"{card}.json"
    out.write_text(json.dumps(record, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
