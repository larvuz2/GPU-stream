# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""What the factory has made, and whether a new call to action is really new.

    python3 ledger.py titles                       # subjects already in the public feed, newest first
    python3 ledger.py angles                       # how often each angle was used
    python3 ledger.py check "Your grandmother's recipe would look good like this. Tell the chat."

`check` refuses a line that shares four words in a row, or most of its words, with an earlier one, and one that says
something Moody may not promise.
"""

from __future__ import annotations

import json
import re
import sys
import urllib.request
from collections import Counter
from pathlib import Path

LEDGER = Path(__file__).resolve().parent.parent / "ledger.json"
FEED = "https://homrieizokosubvmegkr.supabase.co/storage/v1/object/public/vertical-videos/videos.json"
ANGLES = ("callback", "reveal", "swap", "dare", "question", "first-line")
FORBIDDEN = r"\b(free|best|first ever|easy|easily|instant|instantly|one prompt|single prompt|no\.? ?1|seconds|trial|discount|unlimited)\b"


def words(line: str) -> list[str]:
    """The words of a line, without the address that every film ends on."""
    return re.findall(r"[a-z']+", re.sub(r"moody(\.| dot )tools", "", line.lower()))


def check(line: str, earlier: list[str]) -> list[str]:
    """Why a call to action cannot be used, or nothing."""
    mine, faults = words(line), []
    if not 6 <= len(mine) <= 16:
        faults.append(f"{len(mine)} words, not 6 to 16")
    if found := re.search(FORBIDDEN, line.lower()):
        faults.append(f"says {found.group(0)!r}")
    runs = {tuple(mine[i : i + 4]) for i in range(len(mine) - 3)}
    for old in earlier:
        theirs = words(old)
        if runs & {tuple(theirs[i : i + 4]) for i in range(len(theirs) - 3)} or len(set(mine) & set(theirs)) > 0.6 * min(len(set(mine)), len(set(theirs))):
            faults.append(f"too close to {old!r}")
    return faults


def main() -> int:
    """Answer the one question named on the command line."""
    films = json.loads(LEDGER.read_text(encoding="utf-8"))["films"]
    if sys.argv[1:2] == ["titles"]:
        with urllib.request.urlopen(FEED, timeout=20) as answer:
            print("\n".join(f"{video['title']}: {(video.get('about') or '')[:110]}" for video in json.load(answer)["videos"]))
    elif sys.argv[1:2] == ["angles"]:
        used = Counter(film["cta"]["angle"] for film in films)
        print("\n".join(f"{used[angle]} {angle}" for angle in sorted(ANGLES, key=lambda a: used[a])))
    elif sys.argv[1:2] == ["check"] and len(sys.argv) == 3:
        faults = check(sys.argv[2], [film["cta"]["words"] for film in films])
        print("\n".join(faults) or "new")
        return bool(faults)
    else:
        print(__doc__)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
