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
import math
import re
import tomllib
from collections import Counter
from collections.abc import Callable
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
IDLE = frozenset(
    "a an and the with of for in to on at is it when sound sounds some like that this his her my we i he she they him them their our your you its itself himself herself by over into from away as are be was has have "
    "had out up down while then there which who what where one two something somebody someone anything begins begin starts start comes come goes go gets get moves move appears appear breaks shot building".split()
)
"""Words that say nothing of a sound."""
MEANS = {
    word: tuple(means.split())
    for words, means in {
        # Places
        "space cosmos galaxy universe": "scifi cosmic astronaut void orbit drone hangar", "astronaut station satellite shuttle": "cosmic orbit void astronaut space drone", "planet moon earth": "cosmic orbit planet awe",
        "ship spaceship spacecraft starship": "scifi hull hangar engine machine hum", "hull submarine": "hull groan metal hangar engine", "airlock hatch": "door seal scifi metal hangar suck",
        "room hall corridor hallway hospital": "room hum corridor ambience uneasy bed", "basement cellar attic": "basement house haunted dread", "house": "haunted bed home", "prison jail cell": "prison iron metal industrial",
        "factory plant warehouse garage": "industrial machine hum factory", "lab laboratory server datacenter": "machine hum data science scifi", "church temple cathedral chapel": "sacred choir organ", "forest woods jungle": "nature wind organic birds",
        "mountain mountains hills cliff glacier": "mountain landscape wide far ice nature", "valley desert field plain": "landscape wide far wind desert", "sea ocean lake river": "sea water deep", "underwater": "water deep underwater",
        "city street skyline": "city night neon", "castle palace kingdom": "noble epic ancient fanfare", "cave tunnel tomb": "cave underground tomb dark", "school kitchen garden": "warm home family",
        # Things and beings
        "door gate": "door gate metal slam seal bolt", "window mirror": "glass window", "glass crystal": "glass", "logo brand mark": "logo brand sting", "title titles card": "braam logo title hit", "phone message": "quiet tension memory",
        "monster creature beast alien": "creature monster threat growl huge", "ghost spirit demon": "haunted ghost horror choir", "villain enemy killer": "threat dark ominous", "robot android cyborg": "machine scifi robot engine",
        "machine machinery mechanism gears": "machine mechanism gears industrial", "engine motor turbine": "engine machine turbine hum", "computer hacker screen algorithm code ai": "data digital tech scifi", "child baby doll toy": "child toy musicbox",
        "king queen emperor": "noble fanfare throne", "god gods angel heaven": "sacred choir awe", "army soldiers troops": "army war driving", "car truck train bus": "pass fast engine", "plane rocket jet": "pass engine launch", "bomb timer": "ticking countdown clock urgent",
        "heart pulse blood": "heartbeat heart body", "fire flames": "embers fire warm", "insects bugs spiders": "insects swarm crawl", "birds flock": "flock birds nature", "letter photograph diary": "memory flashback piano",
        "sword swords knife blade": "metal battle sharp", "product device": "tech clean product",
        # What happens
        "opens open opening": "opens reveal portal", "closes close shuts shut slams slam locks": "slam final door seal", "explosion explodes explode blast bomb": "boom huge hit violent", "earthquake quake collapse collapses": "rumble fall deep quake",
        "bang crash crashes smash": "hit crash metal", "punch punches kick fight fights": "punch fist percussion action", "breathes breath gasps": "breath inhale", "falls fall falling drops drop": "fall drop descent", "rises rise climbs grows": "riser swell build",
        "buildup build builds": "riser build swell", "reveal reveals discovers discovery": "discovery reveal riser awe", "flies fly flying passes pass races race speeds": "pass fast whoosh travel", "runs running chase chases escape escapes": "chase urgent driving pulse",
        "walks walk walking wanders": "walking journey slow", "marches march marching": "march army driving", "wakes wake awakens": "wakes power ignition", "sinks sink drowns": "descent sunken deep water", "drifts floats drift float": "void orbit still weightless",
        "dies die death dead funeral": "grief loss funeral final", "kiss kisses love lovers wedding": "warm tender love strings", "cries cry tears": "sad grief tender", "wins win victory triumph": "victory triumph epic", "remembers memory dream dreams": "memory dream tender nostalgic",
        "waits waiting watches": "waiting suspense still", "scans scan searches": "scan sweep search", "hacks hacking hack": "data tech digital", "ticks tick ticking clock countdown": "ticking clock countdown", "scare jumpscare stinger": "scare stinger shock horror",
        "cut transition": "whoosh reverse cut", "swells swell": "swell", "battle war attack": "battle war percussion epic",
        # How it feels and looks
        "scary creepy eerie haunted spooky": "horror dread uneasy fear", "suspense tension tense nervous": "tension suspense uneasy", "sad lonely alone melancholy": "sad lonely grief", "grief mourning": "grief loss sad", "happy joy joyful": "bright hopeful warm", "hope hopeful": "hopeful warm awe",
        "calm peaceful gentle": "calm soft still warm", "quiet silent silence": "quiet still soft", "slow slowly": "slow still", "motion": "slow sub drop", "fast quick": "fast urgent", "heavy massive enormous giant big": "huge heavy massive deep", "epic grand heroic": "epic noble huge",
        "dark night": "dark night", "light lights glow sunrise dawn": "light bright sunrise", "rain storm": "rain night city", "snow snowy winter ice frozen": "ice snow cold", "cold": "cold ice", "wide aerial vast": "wide landscape far", "future futuristic": "scifi modern tech",
        "scifi sci fi": "scifi", "trailer teaser": "trailer epic braam hit riser", "luxury elegant fashion": "luxury elegant minimal", "ending end finale credits": "ending final credits logo",
    }.items()
    for word in words.split()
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


def score(texts: list[tuple[str, float]], asked: list[str], rare: Callable[[str], float] = lambda word: 1.0) -> float:
    """How well weighted texts answer words: one that only means the same counts for less, and one that many sounds answer to as well (`rare`)."""
    held = [({_stem(word) for word in _asked(text)}, weight) for text, weight in texts]

    def weigh(word: str) -> float:
        return max((weight for known, weight in held if _stem(word) in known), default=0.0) * rare(_stem(word))

    def meant(word: str) -> float:
        found = sorted((weigh(other) for other in MEANS.get(word, ())), reverse=True)
        return 0.6 * sum(mark / 2**place for place, mark in enumerate(found))

    return sum(max(weigh(word), meant(word)) for word in asked)


def _texts(made: Sound) -> list[tuple[str, float]]:
    """What a sound is found by, and how much each part of it counts."""
    return [(f"{made.id} {made.name}", 4), (f"{made.family.id} {made.family.name}", 3), (" ".join((*made.words, *made.mood, *made.family.words)), 3), (made.when, 2), (f"{made.line} {made.see}", 1)]


@lru_cache(maxsize=1)
def _spread() -> Counter[str]:
    """How many sounds each word stands in."""
    return Counter(word for made in sounds().values() for word in {_stem(word) for text, _ in _texts(made) for word in _asked(text)})


def search(text: str = "", family: str = "") -> list[Sound]:
    """The sounds that answer words, the best first; all of them where there are no words."""
    asked = _asked(text)
    kept = [made for made in sounds().values() if not family or made.family.id == family]
    if not asked:
        return kept

    def rare(word: str) -> float:
        return 1 / (1 + math.log2(1 + _spread()[word] / 3))

    marks = [(score(_texts(made), asked, rare), made) for made in kept]
    return [made for mark, made in sorted(marks, key=lambda row: -row[0]) if mark > 0]


def suited(text: str, family: str = "", most: int = 12) -> list[Sound]:
    """The few sounds for a scene, three of a family at most, since a scene wants a bed, a hit, and what leads to it."""
    taken: Counter[str] = Counter()
    found = []
    for made in search(text, family):
        taken[made.family.id] += 1
        if family or taken[made.family.id] <= 3:
            found.append(made)
    return found[:most]


def palette(text: str) -> tuple[str, dict[str, Any]] | None:
    """The set for a kind of film, by its words; that it is a film says nothing where there are others."""
    asked = _asked(text)
    asked = [word for word in asked if word not in ("film", "movie", "video")] or asked
    marks = [(score([(name.replace("-", " "), 4), (" ".join(said["words"]), 3), (said["line"], 1)], asked), name) for name, said in palettes().items()]
    best = max(marks)
    return (best[1], palettes()[best[1]]) if best[0] > 0 else None
