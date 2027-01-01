# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Look up how a thing in sound and a thing in picture are the same operation, and the ready-made looks.

    moody-sound maps                     the families
    moody-sound maps echo                every mapping and look a word finds
    moody-sound maps 21                  one mapping: what to do, its formula, its knobs, where it breaks, and its code
    moody-sound maps --family time       a family's
    moody-sound maps --looks             the ready-made looks: what each does, suits, and needs
    moody-sound maps WORD --json         the same as data

There are 78 in 13 families. Each says how close the two sides are: `same`
is one formula on both, `model` the same idea with a formula of its own on
each, and `role` a likeness in what the two do to a person. A mapping the
machine can run says so: `moody-sound apply 21 IN OUT`, with the same knobs
on a sound and on a picture. In a page its function is on `SoundMap.maps`.
"""

from __future__ import annotations

import argparse
import json
import re
from typing import Any

from moody_sound import kit
from moody_sound.cli import Wrong
from moody_sound.operations import operation

SMALL = frozenset("a an and as at be by do for from how i in is it its like make more my of on or so that the then this to when with".split())
"""Words that say nothing of what is looked for."""
MANY = 10
"""The most rows a search prints."""
ABOUT = "look up the 78 mappings between sound and picture, and the ready-made looks, by a word or a number"


def register(parser: argparse.ArgumentParser) -> None:
    """Adds the parameters."""
    parser.add_argument("word", nargs="*", help="a word, or a mapping's number")
    parser.add_argument("--family", help="a family by its name")
    parser.add_argument("--looks", action="store_true", help="the ready-made looks")
    parser.add_argument("--json", action="store_true", help="as data")


def stem(word: str) -> str:
    """A word without its ending, so that `brighter` finds bright and `echoes` echo."""
    short = re.sub(r"(ings?|ers?|ed|es|ly|s)$", "", word.lower())
    return short if len(short) >= 3 else word.lower()


def score(row: dict[str, Any], words: list[str]) -> int:
    """How well a row answers to the words: its name best, then its two sides, then what it says, and a row with more of the words over one with fewer."""
    total = 0
    for word in words:
        made = re.compile(r"\b" + re.escape(stem(word)))
        places = [
            (8, " ".join(str(row.get(key, "")) for key in ("slug", "name", "title"))),
            (5, " ".join(str(row.get(key, "")) for key in ("sound", "picture", "fn", "family"))),
            (2, " ".join(str(row.get(key, "")) for key in ("soundDoes", "pictureDoes", "when", "about", "suits"))),
            (1, json.dumps(row, ensure_ascii=False)),
        ]
        best = max((weight for weight, text in places if made.search(text.replace("-", " ").lower())), default=0)
        total += best + 20 if best else 0
    return total


def line(row: dict[str, Any]) -> str:
    """One mapping in a line."""
    return f"{row['id']:2d} {row['slug']}: {row['sound']} = {row['picture']} ({row['match']})"


def whole(row: dict[str, Any]) -> str:
    """One mapping with all an agent needs to use it."""
    out = [line(row), f"sound:   {row['soundDoes']}", f"picture: {row['pictureDoes']}", f"formula: {row['formula']}"]
    out.append(f"use it:  {row['when']}")
    out += [f"  {knob['name']}: {knob['typical']}  {knob['does']}" for knob in row["knobs"]]
    out.append(f"breaks:  {row['breaks']}")
    if run := operation(str(row["id"])):
        knobs = "".join(f" [--{name} {knob.default if isinstance(knob.default, str) else format(knob.default, 'g')}]" for name, knob in run.knobs.items())
        out.append(f"here:    moody-sound apply {row['id']} IN OUT{knobs}{' --with SECOND' if run.second else ''}")
    out.append(f"page:    {row['use']['js']}")
    if row["use"].get("glsl"):
        out.append(f"shader:  {row['use']['glsl']}")
    return "\n".join(out)


def look(row: dict[str, Any]) -> str:
    """One look with what it drives."""
    drives = ", ".join(dict.fromkeys(lane["drives"] for lane in row["lanes"]))
    needs = f"; needs {', '.join(row['needs'])}" if row.get("needs") else ""
    return f"{row['name']}: {row['about']} For {row['suits'][:1].lower()}{row['suits'][1:]} Drives {drives}{needs}{'; flashes, held to three a second' if row.get('flashes') else ''}"


def family_of(name: str, families: list[dict[str, Any]]) -> dict[str, Any]:
    """A family by its name or a part of it."""
    wanted = name.lower()
    for made in families:
        if made["slug"] == wanted:
            return made
    for made in families:
        if wanted in made["slug"] or wanted in made["title"].lower():
            return made
    raise Wrong(f"no family {name}; there are {', '.join(made['slug'] for made in families)}")


def shown(args: argparse.Namespace, rows: list[dict[str, Any]], looks: list[dict[str, Any]]) -> None:
    """Prints what was found: one whole, a few with what they do, many as a line each."""
    if args.json:
        print(json.dumps({"mappings": rows, "looks": looks}, ensure_ascii=False, indent=1))
        return
    if len(rows) == 1:
        print(whole(rows[0]))
    else:
        for row in rows if args.family else rows[:MANY]:
            print(line(row) + (f"\n   {row['pictureDoes']}" if len(rows) <= 6 else ""))
        if len(rows) > MANY and not args.family:
            print(f"and {len(rows) - MANY} more that say it in passing")
    for row in looks:
        print(("look " if rows else "") + look(row))
    if len(rows) > 1:
        print(f"moody-sound maps {rows[0]['id']} has the formula, the knobs, and where it breaks")


def run(args: argparse.Namespace) -> int:
    """Finds and prints."""
    mappings, families = kit.mappings(), kit.families()
    words = " ".join(args.word).split()
    words = [word for word in words if word.lower() not in SMALL] or words
    if args.looks:
        every = kit.looks()
        shown(args, [], [row for row in every if score(row, words)] if words else every)
        return 0
    if args.family:
        made = family_of(args.family, families)
        rows = [row for row in mappings if row["family"] == made["slug"] and (not words or score(row, words))]
        if not args.json:
            print(f"{made['title']}, {made['first']} to {made['last']}")
        shown(args, rows, [])
        return 0
    if not words:
        if args.json:
            shown(args, mappings, kit.looks())
            return 0
        print("usage: moody-sound maps WORD|NUMBER   (--family NAME, --looks, --json)")
        for made in families:
            print(f"  {made['slug']:12s} {made['first']:2d} to {made['last']:2d}  {made['title']}")
        return 0
    if len(words) == 1 and words[0].isdigit():
        rows, looks = [row for row in mappings if row["id"] == int(words[0])], []
    else:
        exact = [row for row in mappings if row["slug"] == "-".join(words).lower()]
        ranked = sorted(((score(row, words), row["id"], row) for row in mappings), key=lambda made: (-made[0], made[1]))
        best = ranked[0][0] if ranked else 0
        rows = exact or [row for points, _, row in ranked if points and points // 20 == best // 20 and (points % 20) * 3 >= best % 20]
        looks = [] if exact else [row for row in kit.looks() if score(row, words) // 20 >= max(best // 20, 1)]
    if not rows and not looks:
        raise Wrong(f"nothing here answers to {' '.join(words)!r}; `moody-sound maps` lists the families")
    shown(args, rows, looks)
    return 0
