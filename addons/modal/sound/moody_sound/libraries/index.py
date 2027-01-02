# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Every patch, preset, and instrument there is, with what was measured of it, and the search through them.

`build` lists them as the image is built: Surge XT's and OB-Xf's patches by
their folders, Dexed's own bank, Cardinal's patches, the SFZ instruments, and
the plug-ins themselves, which are effects or an instrument's plain start. It
has each play one note (`survey`) and writes what came out into `index.json`.

A search is words. A word is looked for in a name, a category, an author, and
a description, and it may be one a measure stands for (`measure.WORDS`) or a
word people use for several of those (`MEANS`), so "dark slow pad with sub"
finds pads that measure dark, slow, and low. What answers the most words comes
first.
"""

from __future__ import annotations

import html
import json
import os
import re
import tempfile
from collections.abc import Iterable, Iterator
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, dataclass, field
from functools import lru_cache
from pathlib import Path
from typing import Any

from moody_sound.cli import Wrong
from moody_sound.libraries import catalog, measure, places, presets

BATCH = 60
"""The patches one process measures before the next takes over."""
CATEGORIES = {
    "pads": "pad", "basses": "bass", "bass": "bass", "leads": "lead", "keys": "keys", "pianos": "keys", "plucks": "pluck", "strings": "strings",
    "brass": "brass", "winds": "winds", "woodwinds": "winds", "voices": "voice", "vox": "voice", "vocals": "voice", "bells": "bells",
    "mallets": "bells", "drums": "drums", "percussion": "drums", "fx": "fx", "sequences": "sequence", "rhythms": "sequence", "arps": "sequence",
    "organs": "organ", "guitars": "guitar", "polysynths": "synth", "synths": "synth", "chords": "chord", "splits": "synth", "mpe": "synth",
    "atmospheres": "atmosphere", "soundscapes": "atmosphere", "ambiance": "atmosphere", "ambiances": "atmosphere", "textures": "atmosphere",
    "drones": "atmosphere", "general midi": "general midi", "templates": "template", "tutorials": "template", "vocoder": "template", "audio in": "template",
}  # fmt: skip
"""The folders patches come in, as the categories a search knows."""
KEYS = {"bass": 36, "drums": 48, "lead": 64, "bells": 72, "atmosphere": 48}
"""The key a category's note is measured at where it is not middle C."""
MEANS = {
    "cinematic": ("slow", "wide", "moving", "held"), "glassy": ("bright", "pure", "glass", "bell"), "glass": ("glass", "glassy", "crystal"),
    "airy": ("noisy", "bright", "air", "breath"), "deep": ("sub", "dark"), "low": ("sub", "dark"), "evolving": ("moving", "slow"),
    "drone": ("drone", "held", "atmosphere"), "soft": ("slow", "dark", "soft", "felt"), "huge": ("wide", "sub", "huge", "big"), "big": ("big", "wide", "sub"),
    "tense": ("tension", "dissonant", "tremolo", "scrape", "moving"), "metallic": ("metal", "bowed", "gong", "bell"), "plucked": ("pluck", "dying", "fast"),
    "ambient": ("atmosphere", "slow", "held", "wide"), "gritty": ("noisy", "distorted", "dirty"), "lush": ("wide", "warm", "slow"), "long": ("ringing", "held"),
    "percussive": ("drums", "fast", "dying"), "choir": ("choir", "voice"), "frozen": ("frozen", "still", "held"), "riser": ("riser", "rise", "swell", "sweep"),
    "impact": ("hit", "impact", "drums", "stab"), "horror": ("horror", "scrape", "dissonant", "bowed"), "vintage": ("vintage", "analog", "tape"),
    "braam": ("brass", "stab", "horn", "low"), "trailer": ("impact", "hit", "stab", "big"), "boom": ("boom", "sub", "impact", "kick"), "texture": ("atmosphere", "texture", "moving"),
    "scary": ("horror", "scrape", "dissonant"), "eerie": ("horror", "ghost", "bowed", "glass"), "creepy": ("horror", "ghost", "scrape"), "ethereal": ("air", "voice", "wide", "slow"),
    "epic": ("epic", "wide", "big", "brass"), "sad": ("slow", "soft", "felt", "cello"), "dreamy": ("slow", "wide", "warm", "dream"), "icy": ("ice", "glass", "bright", "pure"),
    "aggressive": ("distorted", "noisy", "growl", "hard"), "thin": ("mono", "bright"), "thick": ("warm", "wide", "fat"), "whoosh": ("sweep", "wind", "noise"), "pulse": ("pulse", "sequence", "moving"),
    "heartbeat": ("kick", "sub"), "metal": ("metal", "gong", "bell"), "scifi": ("sci", "space", "fx"), "orchestral": ("strings", "brass", "winds", "orchestra"),
}  # fmt: skip
"""Words people use, and what they are looked for as."""
ADDRESS = re.compile(r"\S+@\S+\.\w+|https?://\S+|www\.\S+", re.IGNORECASE)
"""What an author left in a comment to be reached by, which is no word about the sound."""
RACK = {
    "chance bells": "while a key is held, chance picks when a bell is struck and which of five notes over the key",
    "five tides": "the partials of one tone, each coming and going on a wave of its own: it does not repeat for minutes",
    "slow weather": "wind through a resonance that chance moves, no two gusts alike",
    "two that disturb": "two oscillators that bend each other, so a tone breaks and heals over a quarter of a minute",
}
"""What our patches for Cardinal are."""
IDLE = {"a", "an", "and", "the", "with", "of", "for", "in", "to", "sound", "sounds", "very", "some", "like"}


@dataclass(frozen=True)
class Entry:
    """One thing that can be played, or an effect."""

    name: str
    library: str
    kind: str
    """`instrument` or `effect`."""
    plugin: str
    """The plug-in's file in the folder of plug-ins."""
    shell: str = ""
    """Which plug-in of the file it is, where it holds several."""
    file: str = ""
    """The patch, none for the plug-in as it opens."""
    category: str = ""
    author: str = ""
    about: str = ""
    key: int = 60
    """A key it answers on."""
    low: int = 0
    high: int = 127
    set: dict[str, str] = field(default_factory=dict)
    """Parameters that make the patch, where they and not a file do."""
    press: int = 0
    """How hard its keys are leaned on once they are down, for a patch that is silent without it."""
    measures: dict[str, float] = field(default_factory=dict)
    words: tuple[str, ...] = ()

    def job(self) -> dict[str, Any]:
        """What `host` needs to open it."""
        path = places.plugins() / self.plugin
        if not path.exists():
            raise Wrong(f"{self.plugin} is not on this machine; `moody-sound libraries` says where each library runs")
        return {"plugin": str(path), "name": self.shell or None, "probe": self.key, "sfz": self.file.endswith(".sfz")}

    def state(self) -> bytes:
        """Its patch as a preset, empty where it has none."""
        if not self.file:
            return b""
        if not Path(self.file).is_file():
            raise Wrong(f"the patch {self.file} is not on this machine")
        return presets.of_file(Path(self.file))

    def line(self) -> str:
        """It on one line: its name, where it is from, and what it is like."""
        m = self.measures
        like = f"{' '.join(self.words)}; attack {m['attack']:g} s, centre {m['bright']:.0f} Hz, sub {m['sub'] * 100:.0f}%" if m else ""
        by = f" by {self.author}" if self.author else ""
        return " | ".join(part for part in (self.name, f"{self.library} {self.category}{by}".strip(), like, self.about) if part)


@lru_cache(maxsize=1)
def everything() -> tuple[Entry, ...]:
    """The index, as the image's build wrote it."""
    try:
        rows = json.loads(places.index().read_text(encoding="utf-8"))["entries"]
    except OSError as problem:
        raise Wrong(f"the sound libraries are not on this machine ({problem})") from problem
    return tuple(Entry(**{**row, "words": tuple(row.get("words", ()))}) for row in rows)


def plain(name: str) -> str:
    """A name as names are compared."""
    return " ".join(re.sub(r"[\s_-]+", " ", name.lower()).split())


def _named(name: str, kinds: Iterable[Entry], what: str, command: str) -> Entry:
    wanted, known = plain(name), list(kinds)
    for test in (lambda made: plain(made.name) == wanted, lambda made: plain(made.name).startswith(wanted), lambda made: wanted in plain(made.name)):
        same = [made for made in known if test(made)]
        if len(same) == 1:
            return same[0]
        if same:
            if plain(same[0].name) == wanted:
                return same[0]
            raise Wrong(f'several {what}s are called that: {", ".join(made.name for made in same[:10])}')
    raise Wrong(f'there is no {what} "{name}"; {command} finds them')


def instrument(name: str) -> Entry:
    """An instrument by its name, by its library's for the plug-in as it opens, or by the path of a patch or an SFZ file."""
    path = Path(name)
    if path.suffix.lower() in (".sfz", ".fxp", ".vcv", ".vstpreset") and path.is_file():
        return _from_file(path.resolve())
    return _named(name, (made for made in everything() if made.kind == "instrument"), "instrument", "`moody-sound instruments WORDS`")


def plugin(name: str, kind: str = "") -> Entry:
    """A plug-in, or an instrument's patch, by its name; `kind` keeps to effects or to instruments."""
    known = [made for made in everything() if not kind or made.kind == kind]
    shells = [made for made in known if not made.file and not made.set]
    try:
        return _named(catalog.ALIASES.get(plain(name), name), shells, kind or "plug-in", "`moody-sound plugin`")
    except Wrong:
        if kind == "effect":
            raise
        return instrument(name)


def _from_file(path: Path) -> Entry:
    """An entry for a patch of the caller's own."""
    data = path.read_bytes() if path.suffix.lower() == ".sfz" else presets.of_file(path)
    if path.suffix.lower() == ".sfz":
        return _sfz(path, "sfz")
    by_class = {presets.SURGE: "Surge XT.vst3", presets.OBXF: "OB-Xf.vst3", presets.CARDINAL: "CardinalSynth.vst3", presets.SFIZZ: "sfizz.vst3"}
    class_id = presets.parts(data)[0]
    if class_id not in by_class:
        raise Wrong(f"{path.name} is a preset of a plug-in that is not known here ({class_id})")
    shell = "sfizz" if class_id == presets.SFIZZ else ""
    return Entry(path.stem, "own", "instrument", by_class[class_id], shell, str(path))


def search(words: str = "", library: str = "", category: str = "") -> list[Entry]:
    """The instruments that answer more than half of the words, the best first; all of them where there are no words.

    Where no instrument answers that many, those that answer one.
    """
    asked = [word for word in re.findall(r"[a-z0-9#'-]+", words.lower()) if word not in IDLE]
    found: list[tuple[float, Entry]] = []
    some: list[tuple[float, Entry]] = []
    for made in everything():
        if made.kind != "instrument" or library and plain(library) not in plain(made.library) or category and plain(category).rstrip("s") not in made.category:
            continue
        if not asked:
            found.append((0.0, made))
            continue
        marks = [_mark(word, made) for word in asked]
        answered = sum(mark > 0 for mark in marks)
        if answered or plain(words) in plain(made.name):
            rows = found if answered * 2 > len(asked) or plain(words) in plain(made.name) else some
            rows.append((-sum(marks) - 3 * answered - (5 if plain(words) == plain(made.name) else 0), made))
    return [made for _, made in sorted(found or some, key=lambda row: (row[0], row[1].name))]


def _mark(word: str, made: Entry) -> float:
    """How well an instrument answers one word."""
    whole = re.compile(rf"\b{re.escape(word)}")
    if word in made.words or word.rstrip("s") == made.category:
        return 2.0
    if whole.search(made.name.lower()) or whole.search(made.category):
        return 2.0
    if whole.search(f"{made.about} {made.author} {made.library}".lower()):
        return 1.5
    means = MEANS.get(word, ())
    hits = sum(other in made.words or other in made.name.lower() or other == made.category or other in made.about.lower() for other in means)
    return min(1.9, 0.7 * hits) if hits * 3 > len(means) else 0.0


def _meta(path: Path) -> dict[str, str]:
    """The `// name: words` lines an SFZ file of ours begins with."""
    found = {}
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        if line.strip() and not line.startswith("//"):
            break
        if said := re.match(r"//\s*([a-z]+):\s*(.+)", line):
            found.setdefault(said[1], said[2].strip())
    return found


def hits(entry: Entry) -> dict[str, int]:
    """The names a kit's sounds have, by their keys, from the `// sounds:` line of its file."""
    if not entry.file.endswith(".sfz"):
        return {}
    pairs = (part.rpartition(" ") for part in _meta(Path(entry.file)).get("sounds", "").split(",") if part.strip())
    return {name.strip(): int(key) for name, _, key in pairs}


def _sfz(path: Path, library: str) -> Entry:
    """An SFZ instrument, by the lines it begins with, or for FreePats' by the catalog."""
    said = {**_meta(path), **catalog.FREEPATS.get(path.parent.name, {})} if library == "freepats" else _meta(path)
    low, _, high = said.get("range", "0-127").partition("-")
    return Entry(
        said.get("name", path.stem.replace("-", " ")), library, "instrument", "sfizz.vst3", "sfizz", str(path), said.get("category", ""),
        said.get("author", ""), said.get("about", ""), int(said.get("key", 60)), int(low), int(high),
    )  # fmt: skip


def _words(said: str) -> str:
    """What an author wrote, out of a patch's XML, where it can be escaped twice and hold control characters."""
    return " ".join("".join(mark if mark.isprintable() else " " for mark in html.unescape(html.unescape(said))).split())


def _surge() -> Iterator[Entry]:
    for folder, mine in (("patches_factory", True), ("patches_3rdparty", False)):
        for path in sorted((places.surge() / folder).rglob("*.fxp")):
            inside = path.relative_to(places.surge() / folder).parts
            author, kind = ("", inside[0]) if mine else (inside[0], inside[1] if len(inside) > 2 else "")
            category = CATEGORIES.get(kind.lower(), kind.lower())
            text = path.read_bytes()[60:].decode("utf-8", errors="replace")
            comment = re.search(r'<meta [^>]*comment="([^"]*)"', text)
            labels = [label for label in re.findall(r'<entry i="\d" bipolar="\d" v="[^"]*" label="([^"]+)"', text) if label != "-"]
            labels = [written for label in labels if (written := _words(label))]
            about = " ".join(ADDRESS.sub("", _words(comment[1] if comment else "")).split())[:160]
            turns = f"macros: {', '.join(labels)}" if labels else ""
            yield Entry(path.stem, "surge", "instrument", "Surge XT.vst3", "", str(path), category, author, "; ".join(part for part in (about, turns) if part), KEYS.get(category, 60))


def _obxf() -> Iterator[Entry]:
    for path in sorted(places.OBXF.rglob("*.fxp")):
        category = CATEGORIES.get(path.parent.name.lower(), path.parent.name.lower())
        yield Entry(path.stem, "obxf", "instrument", "OB-Xf.vst3", "", str(path), category, key=KEYS.get(category, 60))


def _cardinal() -> Iterator[Entry]:
    """Our patches, and those of Cardinal's own that hear a key; the others wait for a host's transport."""
    for path in sorted((places.root() / "rack").glob("*.vcv")):
        yield Entry(path.stem, "cardinal", "instrument", "CardinalSynth.vst3", "", str(path), "synth", key=48, about=RACK[path.stem])
    patches = places.plugins() / "CardinalSynth.vst3/Contents/Resources/patches"
    for path in (*sorted((patches / "examples").glob("*.vcv")), *sorted((patches / "mini").glob("*.vcv"))):
        if b'"HostMIDI"' not in path.read_bytes():
            continue
        author, _, name = path.stem.partition("_-_")
        yield Entry(name.replace("_", " "), "cardinal", "instrument", "CardinalSynth.vst3", "", str(path), "synth", author, key=48)


def _dexed(names: list[str]) -> Iterator[Entry]:
    for name in names:
        yield Entry(name.strip(), "dexed", "instrument", "Dexed.vst3", category="fm", set={"Program": name}, about="of the bank Dexed opens with")


def _plugins() -> Iterator[Entry]:
    """The plug-ins of the catalog that are on this machine."""
    for made in catalog.PLUGINS:
        if (places.plugins() / made.file).exists():
            yield Entry(made.name, made.library, "instrument" if made.instrument else "effect", made.file, made.shell, category="plug-in")


def listed() -> list[Entry]:
    """Everything that is on the machine, not yet measured, each under a name of its own; the recorded ones have the first choice of it."""
    from moody_sound.libraries import render

    found: list[Entry] = []
    for library in ("moody", "recorded", "freepats"):
        found += (_sfz(path, library) for path in sorted((places.sfz() / library).rglob("*.sfz")) if not path.name.startswith("_"))
    shells = list(_plugins())
    found += shells
    there = {made.plugin for made in shells}
    if "Surge XT.vst3" in there:
        found += _surge()
    if "OB-Xf.vst3" in there:
        found += _obxf()
    if "CardinalSynth.vst3" in there:
        found += _cardinal()
    if "Dexed.vst3" in there:
        programs = render.parameters(next(made for made in shells if made.plugin == "Dexed.vst3"), "Program")["parameters"]
        found += _dexed(next(row["choices"] for row in programs if row["name"] == "Program"))
    taken: set[str] = set()
    out = []
    for made in found:
        tries = (made.name, f"{made.name} ({made.author or made.library})", f"{made.name} ({made.library} {made.category})", *(f"{made.name} {number}" for number in range(2, 99)))
        name = next(name for name in tries if plain(name) not in taken)
        taken.add(plain(name))
        out.append(Entry(**{**asdict(made), "name": name}))
    return out


def build(measured: bool = True) -> dict[str, int]:
    """Writes the index, and says how many entries each library has, and how many of its patches made no sound."""
    from moody_sound.libraries import render

    entries = listed()
    rows = [asdict(made) for made in entries]
    groups: dict[str, list[int]] = {}
    for number, made in enumerate(entries):
        if measured and made.kind == "instrument" and (made.file or made.set) and made.category != "template":
            groups.setdefault(made.plugin, []).append(number)
    batches = [numbers[at : at + BATCH] for numbers in groups.values() for at in range(0, len(numbers), BATCH)]

    def survey(numbers: list[int]) -> None:
        asked = [{"file": entries[number].file, "key": entries[number].key, "set": entries[number].set} for number in numbers]
        try:
            result, _, folder = render.host({**entries[numbers[0]].job(), "rate": render.RATE, "survey": asked})
        except Wrong:
            if len(numbers) > 1:
                for number in numbers:
                    survey([number])
            return
        folder.cleanup()
        for number, found in zip(numbers, result["rows"], strict=True):
            if found:
                rows[number] |= {"press": found.pop("press", 0), "measures": found, "words": measure.words(found)}

    with ThreadPoolExecutor(places.jobs()) as pool:
        list(pool.map(survey, batches))
    count: dict[str, int] = {}
    for row in rows:
        count[row["library"]] = count.get(row["library"], 0) + 1
    silent = [rows[number]["name"] for numbers in groups.values() for number in numbers if not rows[number]["measures"]]
    places.index().parent.mkdir(parents=True, exist_ok=True)
    lean = [{key: value for key, value in row.items() if value not in ("", {}, (), 0) or key == "name"} for row in rows]
    with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=places.index().parent, delete=False) as out:
        json.dump({"entries": lean, "silent": silent}, out, ensure_ascii=False, separators=(",", ":"))
    os.chmod(out.name, 0o644)
    os.replace(out.name, places.index())
    everything.cache_clear()
    return {**count, "silent": len(silent)}
