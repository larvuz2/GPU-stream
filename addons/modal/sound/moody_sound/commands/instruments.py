# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Search every patch, preset, and instrument there is, by what it is called and by what it was measured to sound like.

    moody-sound instruments dark slow pad with sub
    moody-sound instruments glassy --category bells --library dexed
    moody-sound instruments --categories       the categories and libraries, counted
    moody-sound instruments --pattern          a written SFZ instrument to copy and change

Each was played one note as the machine was made. What it measured is shown,
and is searched as words: dark, warm, bright, sub, slow, fast, moving, still,
held, dying, noisy, pure, wide, mono, ringing, short. Words of your own work
too (cinematic, glassy, tense, huge, airy, lush, metallic, riser, impact).
The best answer comes first; `moody-sound play NAME ...` plays one.
"""

from __future__ import annotations

import argparse
import json
from collections import Counter
from dataclasses import asdict

from moody_sound.cli import Wrong

ABOUT = "search every preset and instrument by name and by sound: dark slow pad with sub"


def register(parser: argparse.ArgumentParser) -> None:
    """Adds the parameters."""
    parser.add_argument("words", nargs="*", metavar="WORD", help="what it should be called or sound like")
    parser.add_argument("--library", default="", help="only one library's: surge, cardinal, moody, recorded, freepats, obxf, dexed")
    parser.add_argument("--category", default="", help="only one category's: pad, bass, lead, keys, bells, strings, brass, winds, voice, drums, fx, sequence, atmosphere")
    parser.add_argument("--count", type=int, default=20, help="how many to show (20)")
    parser.add_argument("--json", action="store_true", help="whole entries, with every measure")
    parser.add_argument("--categories", action="store_true", help="count the categories and the libraries")
    parser.add_argument("--pattern", action="store_true", help="print an SFZ instrument to write your own from")


def run(args: argparse.Namespace) -> int:
    """Prints what was found."""
    from moody_sound.libraries import index, places

    if args.pattern:
        try:
            print((places.sfz() / "moody" / "_pattern.sfz").read_text(encoding="utf-8"), end="")
        except OSError as problem:
            raise Wrong(f"the pattern is not on this machine ({problem})") from problem
        return 0
    if args.categories:
        known = [made for made in index.everything() if made.kind == "instrument"]
        for name, count in (("Libraries", Counter(made.library for made in known)), ("Categories", Counter(made.category for made in known if made.category))):
            print(f"{name}: " + ", ".join(f"{what} {number}" for what, number in count.most_common()))
        return 0
    found = index.search(" ".join(args.words), args.library, args.category)
    if args.json:
        print(json.dumps([asdict(made) for made in found[: args.count]], ensure_ascii=False, indent=1))
        return 0
    for made in found[: args.count]:
        print(made.line())
    if not found:
        raise Wrong("nothing answers to that; use fewer words, or see --categories")
    if len(found) > args.count:
        print(f"({len(found)} in all; --count shows more)")
    return 0
