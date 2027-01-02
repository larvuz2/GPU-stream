# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Whose recordings are in a sound, and the line a published piece has to carry for them.

Most recordings here ask for nothing. Two that `cutroom score` shares with
this package are CC BY: Salamander's piano and the MuldjordKit's drums. `of`
finds what an instrument plays by the files it names, so an SFZ file a person
wrote over those recordings is known too, and one over a sound that `cutroom
sounds` brought in, or that `leave` was told of.

`leave` keeps it beside the sound in the two files `cutroom sounds` keeps in
a folder, `credits.json` and `credits.md`, which `cutroom score` reads: a
render that is laid into a score as a clip brings its credit along. The words
are the source's own, from the list `cutroom score` has of its instruments.
"""

from __future__ import annotations

import json
import re
from functools import lru_cache
from pathlib import Path
from typing import Any

from moody_sound.libraries import places

PLAYED = re.compile(r"(?m)\b(default_path|sample)=(.*?)(?=\s+[\w$#]+=|\s*<|\s*$)")
NAMED = re.compile(rb"/[^\0\"'<>|]+?\.sfz")
"""The instrument a sampler's state names."""
DEEDS = {"CC-BY-3.0": "https://creativecommons.org/licenses/by/3.0/", "CC-BY-4.0": "https://creativecommons.org/licenses/by/4.0/"}

Credit = dict[str, Any]
"""One sound's entry in `credits.json`; `line` is what has to be shown."""


@lru_cache(maxsize=1)
def _recorded() -> dict[str, Credit]:
    """The source of each folder of recordings that has to be credited."""
    try:
        listed = json.loads((places.RECORDED / "index.json").read_text(encoding="utf-8"))
    except OSError:
        return {}
    return {Path(made["file"]).stem: source for made in listed["instruments"].values() if (source := listed["sources"][made["source"]])["required"]}


def _recordings(file: Path) -> list[Path]:
    """Every recording a patch's file names."""
    if file.suffix.lower() != ".sfz":
        return [path for name in NAMED.findall(file.read_bytes()) for path in _recordings(Path(name.decode(errors="replace")))] if file.suffix.lower() == ".vstpreset" else []
    if not file.is_file():
        return []
    folder, found = "", {}
    for word, value in PLAYED.findall(re.sub(r"//.*", "", file.read_text(encoding="utf-8", errors="replace"))):
        if word == "default_path":
            folder = value.replace("\\", "/")
        else:
            found[(file.parent / (folder + value.replace("\\", "/"))).resolve()] = None
    return list(found)


def _brought(sound: Path) -> Credit | None:
    """What the folder of a sound says of it, where it has to be credited."""
    try:
        entries = json.loads((sound.parent / "credits.json").read_text(encoding="utf-8"))
        return next(one for one in entries if one["file"] == sound.name and one["credit_needed"])
    except (OSError, ValueError, TypeError, KeyError, StopIteration):
        return None


def line(credit: Credit) -> str:
    """The words a published piece has to show for an entry."""
    return str(credit.get("line") or f"\"{credit['title']}\" by {credit['author']}, {credit['page']}, {credit['license']} ({credit['license_url']})")


def of_sound(path: str | Path) -> list[Credit]:
    """What a sound file has to be credited with."""
    found = _brought(Path(path).resolve())
    return [found] if found else []


def of(file: str) -> list[Credit]:
    """What a patch's file has to be credited with once it is played, each source once; nothing for a synth's patch."""
    found: dict[str, Credit] = {}
    for path in _recordings(Path(file)) if file else ():
        if source := _recorded().get(path.parent.name) if places.RECORDED.resolve() in path.parents else None:
            found[source["credit"]] = {
                "title": source["title"], "author": source["author"], "license": source["license"], "license_url": DEEDS.get(source["license"], ""),
                "page": source["page"], "line": source["credit"],
            }  # fmt: skip
        elif brought := _brought(path):
            found[line(brought)] = brought
    return list(found.values())


def leave(out: Path, credits: list[Credit]) -> None:
    """Prints what a sound has to be credited with and keeps it beside the sound, in place of what was kept of an earlier one there.

    The files are `cutroom sounds`'s: an entry for each sound in
    `credits.json`, several sources joined in one, and a line in `credits.md`,
    known by the sound's id in it. What a person wrote there stays.
    """
    name = f"moody-sound:{out.name}"
    data, page = out.parent / "credits.json", out.parent / "credits.md"
    entries = json.loads(data.read_text(encoding="utf-8")) if data.is_file() else []
    kept = [one for one in entries if one.get("file") != out.name]
    gone = {name, *(one.get("id") for one in entries if one.get("file") == out.name)}
    if not credits and len(kept) == len(entries):
        return
    written = page.read_text(encoding="utf-8").splitlines() if page.is_file() else [
        "# Sounds", "", "Where each sound in this folder comes from. Those under CC BY must be credited where the work is published.", ""]  # fmt: skip
    written = [row for row in written if not any(f"`{one}`" in row for one in gone)]
    if credits:
        said = [line(one) for one in credits]
        joined = {key: "; ".join(dict.fromkeys(str(one[key]) for one in credits)) for key in ("title", "author", "license", "license_url", "page")}
        kept.append({"id": name, "file": out.name, "original": "", **joined, "credit_needed": True, "normalized": False, "line": "; ".join(said)})
        written.append(f"- `{out.name}`: {'; '.join(said)} `{name}` **credit needed**")
        for one in said:
            print(f"  credit: the finished piece has to show: {one}")
        print(f"  kept in {page}")
    data.write_text(json.dumps(kept, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    page.write_text("\n".join(written) + "\n", encoding="utf-8")
