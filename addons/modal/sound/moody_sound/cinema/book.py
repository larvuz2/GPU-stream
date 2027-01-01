# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""The recipes as objects, how one is found by words, and the sets for a kind of film.

**A recipe** is a table of `recipes/FAMILY.toml`. What an agent chooses by:
`name`, `line` (what it is), `when` (what to take it for), `instead` (when it
is better than its neighbors and than the Score Room's own), `mood`, `words`,
and `see`, what the picture does with it. What it is: `root`, the key it is
written in, absent where it has none; `seconds`, or beats where it is counted in
them; `lands`, whether its `attack`,
its loudest moment (`peak`), or the `end` of its rise belongs on the cut, and
`at`, the second that is; `loop`; `bpm` and `beats` where it is counted in
bars. Then `arc`, a path in decibels over the whole of it, its `layers`, its `settings`, its `bus`, and its `lufs`.

**A layer** has a name (`as`) that begins with its part: `front`, `body`,
`sub`, `air`, `tail`, or another. It begins as one of `play` (an instrument of
`moody-sound instruments`, a `patch` of `patches.toml`, or a `gm` sound of the
score player, with `notes`), `sample` (one recording, or several to draw
from), `tone` (a path in hertz), `noise` (a color), or `of` (another layer as
it came out). `make` bends the clip, `at`, `peak`, or `end` says where it
lies, `fx` works on it there, `level` is its path in decibels, `space` the
rooms it is sent to, and `gain` how loud its loudest moment is beside the
other layers'.

**A setting** goes from -1 or 0 to 1 and moves numbers of the recipe:
`"body.cut" = 1.5` raises the low passes of every layer whose name begins with
`body` by an octave and a half at 1. What can be moved is `gain`, `drive`,
and `send` in decibels, `cut` and `hold` in octaves, `set:NAME` in the unit of
an instrument's parameter, and `decay`, the rooms', in octaves. The ones most
families share are in `families.toml`.
"""

from __future__ import annotations

import json
import re
import tomllib
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path
from typing import Any

from moody_sound.cinema import words
from moody_sound.cli import Wrong

HERE = Path(__file__).resolve().parent
RECIPES = HERE / "recipes"
LANDS = ("attack", "peak", "end", "start")
SOURCES = ("play", "patch", "sample", "tone", "noise", "of")
IDLE = {"a", "an", "and", "the", "with", "of", "for", "in", "to", "on", "at", "is", "it", "when", "sound", "sounds", "some", "like", "that", "this", "his", "her", "my", "we", "i"}
MEANS = {
    "scary": ("horror", "dread", "fear"), "creepy": ("horror", "dread", "uneasy"), "ghost": ("horror", "choir"), "monster": ("huge", "threat", "braam"), "villain": ("threat", "braam", "dark"),
    "explosion": ("hit", "boom"), "explodes": ("hit", "boom"), "bang": ("hit",), "slam": ("hit", "metal"), "door": ("hit", "metal"), "crash": ("hit", "metal"), "punch": ("hit",),
    "buildup": ("riser",), "build": ("riser", "swell"), "rise": ("riser", "swell"), "rises": ("riser",), "drop": ("sub", "fall"), "fall": ("sub", "fall"), "falls": ("sub", "fall"),
    "space": ("scifi", "cosmic", "drone"), "planet": ("cosmic", "drone", "awe"), "ship": ("scifi", "metal"), "robot": ("scifi", "machine"), "machine": ("scifi", "metal", "industrial"), "computer": ("scifi",),
    "sad": ("grief", "sad", "piano", "strings"), "grief": ("sad", "strings", "choir"), "love": ("warm", "tender"), "hope": ("hopeful", "warm", "awe"), "happy": ("bright", "hopeful"), "memory": ("piano", "memory", "tender"),
    "war": ("percussion", "threat", "braam"), "battle": ("percussion", "epic"), "chase": ("pulse", "percussion", "urgent"), "running": ("pulse", "urgent"), "fight": ("percussion", "hit"), "action": ("percussion", "pulse", "hit"),
    "fast": ("whoosh", "urgent"), "passes": ("whoosh",), "flies": ("whoosh",), "camera": ("whoosh",), "cut": ("hit", "whoosh", "reverse"), "transition": ("whoosh", "reverse"), "title": ("braam", "logo", "hit"),
    "logo": ("logo", "sting"), "ending": ("logo", "pad", "strings"), "reveal": ("riser", "braam", "swell", "awe"), "suspense": ("tension", "pulse", "strings"), "tension": ("tension", "horror", "strings"),
    "dark": ("dark", "dread"), "epic": ("epic", "huge"), "big": ("huge", "epic"), "huge": ("huge", "epic"), "soft": ("soft", "tender"), "gentle": ("soft", "tender"), "quiet": ("soft", "still"),
    "church": ("sacred", "choir"), "god": ("sacred", "choir", "awe"), "water": ("water", "glass"), "underwater": ("water", "deep"), "ice": ("glass", "cold"), "snow": ("cold", "glass"), "night": ("dark", "drone"),
    "scifi": ("scifi",), "sci": ("scifi",), "fi": ("scifi",), "trailer": ("braam", "hit", "riser", "epic"), "silence": ("still", "soft"), "slow": ("sub", "drone", "still"), "motion": ("sub", "whoosh"),
}  # fmt: skip
"""Words of a scene, and what they are looked for as."""


@dataclass(frozen=True)
class Layer:
    """One layer of a recipe; the module's docblock says what each field is."""

    name: str
    source: str
    what: Any
    notes: str = ""
    make: tuple[words.Call, ...] = ()
    fx: tuple[words.Call, ...] = ()
    at: float | None = None
    peak: float | None = None
    end: float | None = None
    level: words.Path | None = None
    gain: float = 0.0
    space: tuple[tuple[str, float], ...] = ()
    set: dict[str, str | float] = field(default_factory=dict)
    move: dict[str, words.Path] = field(default_factory=dict)
    ring: float = 3.0
    """The seconds a played clip that is bent afterwards rings on after its last note."""
    fixed: bool = False
    """Whether it keeps its pitch in every key."""
    tuned: bool = False
    """Whether a recording follows the key, by its speed."""
    loose: bool = False
    """Whether its notes come a little apart, as players do."""


@dataclass(frozen=True)
class Setting:
    """A named setting: what it does, its least, and what it moves by how much at 1."""

    name: str
    says: str
    least: float
    moves: dict[str, float]


@dataclass(frozen=True)
class Family:
    """A kind of sound, and what its sounds share."""

    id: str
    name: str
    line: str
    words: tuple[str, ...]
    picture: tuple[dict[str, Any], ...]
    """What of a picture moves with it: `moves`, in words, and `mapping`, whose numbers in braces are filled in from the sound's own measures."""
    lufs: float
    bus: tuple[words.Call, ...]
    bounds: dict[str, float]
    """What its sounds have to measure, where that differs from the rule for all (`quality`)."""


@dataclass(frozen=True)
class Sound:
    """One recipe."""

    id: str
    family: Family
    name: str
    line: str
    when: str
    instead: str
    mood: tuple[str, ...]
    words: tuple[str, ...]
    see: str
    seconds: float
    lands: str
    at: float
    layers: tuple[Layer, ...]
    settings: tuple[Setting, ...]
    bus: tuple[words.Call, ...]
    lufs: float
    arc: words.Path | None = None
    """The loudness of the whole over time, before the bus."""
    root: str = ""
    loop: bool = False
    bpm: float = 0.0
    beats: int = 4
    bounds: dict[str, float] = field(default_factory=dict)

    def measured(self) -> dict[str, Any]:
        """What was measured of it as it stands (`measured.json`), empty before it was."""
        return measures().get(self.id, {})


def picture(sound: Sound) -> list[dict[str, Any]]:
    """What of a picture moves with a sound: `moves`, in words, and the `mapping` with the range this sound has.

    A channel is read from its level in the quiet fifth of the sound to that
    of its loudest fiftieth, as they were measured. A row that waits for a hit
    the sound has none of reads its onsets.
    """
    measured, found = sound.measured(), []
    ranges, events = measured.get("channels", {}), measured.get("events", {})
    for row in sound.family.picture:
        mapping = dict(row["mapping"])
        if events.get(mapping["from"]) == 0:
            mapping["from"] = "onset"
        if mapping["from"] in ranges:
            low, high = ranges[mapping["from"]]
            mapping = {"from": mapping.pop("from"), "low": low, "high": high, **mapping}
        found.append({"moves": row["moves"], "mapping": mapping})
    return [{"moves": sound.see}, *found]


def _calls(rows: Any) -> tuple[words.Call, ...]:
    return tuple(words.call(row) for row in rows)


def _layer(said: dict[str, Any]) -> Layer:
    said = dict(said)
    kinds = [kind for kind in SOURCES if kind in said]
    if len(kinds) != 1:
        raise ValueError(f"a layer begins as one of {', '.join(SOURCES)}")
    what = said.pop(kinds[0])
    sends = tuple((name, float(level)) for name, level in (part.split() for part in said.pop("space", "").split(",") if part.strip()))
    level = words.path(said.pop("level")) if "level" in said else None
    moved = {name: words.path(path) for name, path in said.pop("move", {}).items()}
    return Layer(said.pop("as"), kinds[0], what, make=_calls(said.pop("make", ())), fx=_calls(said.pop("fx", ())), space=sends, level=level, move=moved, **said)


def _settings(asked: dict[str, Any], shared: dict[str, Any]) -> tuple[Setting, ...]:
    found = []
    for name, said in asked.items():
        whole = shared[name] if said is True else {**shared.get(name, {}), **said}
        found.append(Setting(name, whole["says"], float(whole.get("least", -1)), {where: float(by) for where, by in whole["moves"].items()}))
    return tuple(found)


@lru_cache(maxsize=1)
def _shared() -> dict[str, Any]:
    return tomllib.loads((HERE / "families.toml").read_text(encoding="utf-8"))


@lru_cache(maxsize=1)
def families() -> dict[str, Family]:
    """The families, in the order they are listed."""
    return {
        name: Family(name, said["name"], said["line"], tuple(said["words"]), tuple(said["picture"]), said["lufs"], _calls(said["bus"]), said.get("bounds", {}))
        for name, said in _shared()["families"].items()
    }


def read(text: str, family: Family) -> list[Sound]:
    """The recipes of one family's file.

    Raises:
        ValueError: One says what is not understood.
    """
    found = []
    for name, said in tomllib.loads(text).items():
        said = dict(said)
        try:
            layers = tuple(_layer(layer) for layer in said.pop("layers"))
            settings = _settings(said.pop("settings"), _shared()["settings"])
            bus = _calls(said.pop("bus")) if "bus" in said else family.bus
            arc = words.path(said.pop("arc")) if "arc" in said else None
            said["instead"] = _located(said["instead"])
            lists = {part: tuple(said.pop(part)) for part in ("mood", "words")}
            found.append(Sound(name, family, layers=layers, settings=settings, bus=bus, arc=arc, lufs=said.pop("lufs", family.lufs), **lists, **said))
        except (KeyError, TypeError, ValueError) as problem:
            raise ValueError(f"{name}: {problem}") from problem
    return found


@lru_cache(maxsize=1)
def elsewhere() -> frozenset[str]:
    """The ids of the sounds the Score Room makes in the browser (`scoreroom.txt`), which are not made here."""
    return frozenset((HERE / "scoreroom.txt").read_text(encoding="utf-8").split())


def _located(text: str) -> str:
    """A text that names sounds, with a word behind each that is the Score Room's."""
    return re.sub(r"[a-z0-9]+(?:-[a-z0-9]+)+", lambda found: f"{found[0]} (Score Room)" if found[0] in elsewhere() else found[0], text)


@lru_cache(maxsize=1)
def sounds() -> dict[str, Sound]:
    """Every sound by its id, family by family."""
    found = {}
    for name, family in families().items():
        for made in read((RECIPES / f"{name}.toml").read_text(encoding="utf-8"), family):
            found[made.id] = made
    return found


@lru_cache(maxsize=1)
def measures() -> dict[str, dict[str, Any]]:
    """What was measured of every sound."""
    path = HERE / "measured.json"
    return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}


@lru_cache(maxsize=1)
def patches() -> dict[str, dict[str, Any]]:
    """Our own patches: a plug-in as it opens, with what is set."""
    return tomllib.loads((HERE / "patches.toml").read_text(encoding="utf-8"))


@lru_cache(maxsize=1)
def palettes() -> dict[str, dict[str, Any]]:
    """The sets for a kind of film."""
    return tomllib.loads((HERE / "palettes.toml").read_text(encoding="utf-8"))


def sound(name: str) -> Sound:
    """A sound by its id.

    Raises:
        Wrong: There is none; what is near it is named.
    """
    found = sounds().get(name.strip().lower())
    if found is None:
        name = name.strip().lower()
        near = [made.id for made in search(name.replace("-", " "))[:6]]
        if name in elsewhere():
            raise Wrong(f'{name} is a sound of the Score Room, which makes it in the browser: sound.add {{"id": "{name}"}} there' + (f"; near it here: {', '.join(near)}" if near else ""))
        raise Wrong(f'there is no sound "{name}"; {"near it: " + ", ".join(near) if near else "`moody-sound cinema list` names them"}')
    return found


def _asked(text: str) -> list[str]:
    return [word for word in re.findall(r"[a-z0-9]+", text.lower()) if word not in IDLE]


def _stem(word: str) -> str:
    """A word without the endings that do not change what is meant."""
    for ending in ("ing", "es", "ed", "s"):
        if len(word) > len(ending) + 3 and word.endswith(ending):
            return word[: -len(ending)].rstrip("e")
    return word.rstrip("e") if len(word) > 4 else word


def score(texts: list[tuple[str, float]], asked: list[str]) -> float:
    """How well weighted texts answer words, one that only means the same counting for less."""
    held = [({_stem(word) for word in _asked(text)}, weight) for text, weight in texts]

    def weigh(word: str) -> float:
        return max((weight for known, weight in held if _stem(word) in known), default=0.0)

    return sum(max(weigh(word), 0.6 * max((weigh(other) for other in MEANS.get(word, ())), default=0.0)) for word in asked)


def search(text: str = "", family: str = "") -> list[Sound]:
    """The sounds that answer words, the best first; all of them where there are no words."""
    asked = _asked(text)
    kept = [made for made in sounds().values() if not family or made.family.id == family]
    if not asked:
        return kept
    marks = [
        (score([(f"{made.id} {made.name}", 4), (f"{made.family.id} {made.family.name}", 3), (" ".join((*made.words, *made.mood, *made.family.words)), 3), (made.when, 2), (f"{made.line} {made.see}", 1)], asked), made)
        for made in kept
    ]
    return [made for mark, made in sorted(marks, key=lambda row: -row[0]) if mark > 0]


def palette(text: str) -> tuple[str, dict[str, Any]] | None:
    """The set for a kind of film, by its words; that it is a film says nothing where there are others."""
    asked = _asked(text)
    asked = [word for word in asked if word not in ("film", "movie", "video")] or asked
    marks = [(score([(name.replace("-", " "), 4), (" ".join(said["words"]), 3), (said["line"], 1)], asked), name) for name, said in palettes().items()]
    best = max(marks)
    return (best[1], palettes()[best[1]]) if best[0] > 0 else None
