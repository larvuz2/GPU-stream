# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""The look library: film-like frames that show a kind of light or a palette, which a person picks a scene's look from.

Every frame is Moody's own, made by `looks_build.py` from
`look_frames.source.json`, with invented people and places; none is a still
of a film. The approach follows Framevault (MIT): tagged frames searched by
words, by a color's distance, and by the light they measure as; none of its
code or pictures is here. A **kind** is one way to light or to color a picture (`lt-low-key`,
`cl-teal-orange`), with the name and line the page shows and the sentence a
prompt says it in (`say`), word for word, so every picture of a scene is asked
for the same way. Each kind has a **frame** of a person and one of a place
(`lt-low-key-person`), each with the palette and the light it measures as
(`palettes.py`), which is what a search by color reads.

`look_frames.json` is what this module reads, and the site reads the same
frames, without what only a prompt needs, from
`moody/web/src/looks/frames.json`; the build writes both.

**Finding** (`search`, `suggested`) is a scan of the table in memory. Words
match a frame's kind name and words first, then its tags (mood, setting, shot,
lens, angle) and lines, a rarer word counting more; a word that names a
measure ("dark", "warm", "muted") also favors the frames that measure so; a
color keeps the frames whose palette holds it (`palettes.holds`). An offer
(`suggested`) leads with the kinds the person's words name whole and fills with
a fixed spread, so it is varied before anyone has read the subject.

**A scene's look** is what the person picked for one scene, or for the whole
film (`FILM`), kept as the library entry `@look-<scene>`: its picture (the
light frame's, else the color frame's, or that of the library entry it was made
`like`) and a record in its metadata (`RECORD`) of ids, the person's words, and
a palette. Ids are looked up in the table and never made into paths, the
picture sent is a media item of the entry itself, and words and colors are
bounded and checked as they are read (`Look.read`), so a record edited by hand
sends nothing of another project. A scene takes from `FILM` what it is not
given (`resolved`). The sentences a prompt gains are built here from the ids
(`Look.sentences`), so they are the same words every time, and what an earlier
look said is taken out first (`unsaid`): the frames' own sentences, numbers,
and palettes by their form, and the person's words from the ones each look
remembers having held (`Look.earlier`).

**Which pictures are sent** (`pictures`): the frame the person picked goes with
every picture of the scene, so the film is matched to what they chose. Once a
picture made in the look is approved, that picture goes first, since it shows
the same light and colors on the film's own people and places, and the picked
frame follows it. A light picked together with a color sends both frames, one
for each. A frame's line (`LIGHT_ONLY`, `COLOR_ONLY`, `BOTH`) says what to take
from it and that nothing seen in it may appear; the approved picture's
(`APPROVED`) keeps its place and its people where they appear again, and not its
framing. Where the model has no room, the pictures are dropped last first, and
none ever pushes out what a call names itself. A picture stands for a look only
while the look is the one it was made in (`Look.key`), so a light picked anew is
not argued with by a picture of the old one. A take on the cinematic preset is
sent no picture of the look: it takes the sentences, and its character sheets
and places, which were themselves made in the look.

Naming a look's entry means the first frame of that scene's look, whichever
entry holds the file (`sent_as`), on a take's card and in what is sent alike: a
scene that changed only its colors has its light in the film's entry, whose
newest file may be another.

The rule rests on pictures of one person in one workshop, made with no look,
with the sentences, with the frame, and with both. For a low-key look the
sentences, the frame, and both measured alike (palette distance 6, against 26
with no look), and for a golden-hour one none came near the frame's brightness,
so the words carry the light and the colors, and a frame was not measured to
add to them. A kind whose light or colors did not show in its trial picture has
its sentence rewritten until they do. A frame leaves the room free to change
from picture to picture; an approved picture of the film, sent first, kept the
room, the person, and the light from shot to shot, and in another place gave the
light and the colors without the room. What a frame shows still comes through at
times: the person's clothes changed in one of ten pictures, and a silhouette
takes the frame's outline.

**The check** (`drift`) compares what a new picture measures as with what the
look measures as, and says in one line what differs and what to change. It
advises and never refuses. Brightness is part of a look mostly where the look
is dark or bright: a middle frame's key follows its composition (a golden-hour
frame under an open sky reads far brighter than the same light indoors), so a
middle look takes a wider one. The limits are set so that it seldom speaks
wrongly, and what it does not see is wide: the direction and the softness of a
light are not measured, and of pictures made in one light and held against the
frame of another it speaks of fewer than half. So it says that the brightness,
the contrast, or the colors hold, never that the light does. Reading one still
picture takes about 0.15 s.
"""

from __future__ import annotations

import hashlib
import json
import math
import re
import shutil
from collections.abc import Collection, Iterable, Mapping, Sequence
from dataclasses import dataclass, field, replace
from functools import cache
from pathlib import Path
from typing import Any

import looking
import palettes
import styles
from thumbs import MAX_PIXELS

LIBRARY = Path(__file__).with_name("look_frames.json")
# The frames' pictures: beside this file where the control plane is deployed (`carried` in `app.py`), else the site's
PICTURES = (Path(__file__).with_name("looks"), Path(__file__).parent.parent / "web" / "public" / "media" / "looks")
# What a frame shows: a kind of light, or a palette
LIGHT, COLOR = "light", "color"
ASPECTS = (LIGHT, COLOR)
# What a frame is a picture of
SCENES = ("person", "place")
# The library section a look's entry is kept in, beside the film's style picture
SECTION = "Archive"
# How many of a call's pictures are measured against its look
CHECKED = 4
# The scene that is the whole film, and the word that keeps a call outside every look
FILM, OUTSIDE = "film", "none"
# A look's library entry is tagged this and its scene's name
TAG = "@look-"
# The key of the entry's metadata that holds the look, and the mark a picture made in a look carries on its media item
RECORD, MADE_IN = "look", "look_scene"
SCENE_CHARACTERS = 32
WORDS_CHARACTERS = 400
# How many lines of words a look remembers having held
EARLIER = 8
MOST_COLORS = 5
# A palette holds a color within this distance (`palettes.holds`)
NEAR = 32.0
# How many frames an offer of one aspect holds, and which kinds fill it where the words name fewer
OFFERED = 6
DEFAULTS = {
    LIGHT: ("lt-window", "lt-golden-hour", "lt-low-key", "lt-practicals", "lt-overcast", "lt-neon"),
    COLOR: ("cl-natural", "cl-teal-orange", "cl-amber", "cl-steel", "cl-mono", "cl-pastel"),
}
# Words that ask for a measure, each with the numbers a frame must have to answer it
MEASURED = {
    "dark": lambda r: r.key < 32, "bright": lambda r: r.key > 60, "warm": lambda r: r.warmth > 8,
    "cool": lambda r: r.warmth < 0, "cold": lambda r: r.warmth < 0, "contrasty": lambda r: r.contrast >= 4,
    "hard": lambda r: r.contrast >= 4, "soft": lambda r: r.contrast < 3, "flat": lambda r: r.contrast < 3,
    "colorful": lambda r: r.chroma > 30, "muted": lambda r: r.chroma < 12,
}
# How a word weighs by where it is found
WEIGHTS = {"name": 6.0, "words": 4.0, "tags": 2.0, "line": 1.5, "say": 0.5}
SCENE_NAME = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
# How long reading one picture or video for its numbers may take
MEASURE_SECONDS = 15


@dataclass(frozen=True)
class Frame:
    """One picture of the library: the kind it shows, what it is of, and what it measures as."""

    id: str
    kind: str
    # `LIGHT` or `COLOR`
    aspect: str
    name: str
    line: str
    # The kind's light or color as a prompt says it, word for word
    say: str
    # One of `SCENES`
    scene: str
    reading: palettes.Reading
    words: tuple[str, ...] = ()
    tags: dict[str, Any] = field(default_factory=dict, hash=False)


@cache
def frames() -> tuple[Frame, ...]:
    """Every frame of the library, light first, in the order the page shows them."""
    data = json.loads(LIBRARY.read_text(encoding="utf-8"))
    return tuple(
        Frame(
            id=item["id"], kind=kind["id"], aspect=aspect, name=kind["name"], line=kind["line"], say=kind["say"],
            scene=item["scene"], reading=palettes.Reading.from_data(item["reading"]),
            words=(*kind["words"], *item["words"]), tags=item["tags"],
        )
        for aspect in ASPECTS for kind in data[aspect] for item in kind["frames"]
    )


@cache
def _by_id() -> dict[str, Frame]:
    """The frames by their id."""
    return {frame.id: frame for frame in frames()}


def frame(frame_id: str) -> Frame | None:
    """A frame by its id, or nothing for an id no frame has."""
    return _by_id().get(frame_id)


def offered(ids: Iterable[str], aspect: str, scene: str) -> list[str]:
    """The frames a card offers of one aspect, in the order given, each once.

    An id is a frame's, or a kind's, which stands for its frame of `scene`. An
    id of neither, or of the other aspect, is left out, so what comes back is
    only what the page can show.
    """
    chosen: dict[str, None] = {}
    for one in ids:
        found = frame(one) or frame(f"{one}-{scene}")
        if found is not None and found.aspect == aspect:
            chosen[found.id] = None
    return list(chosen)


def picture(frame_id: str) -> bytes:
    """A frame's picture, a WebP, as the site serves it.

    Raises:
        KeyError: No frame has the id, so a name from outside never reaches the disk.
        FileNotFoundError: The library has the frame and neither place has its picture.
    """
    name = f"{_by_id()[frame_id].id}.webp"
    for folder in PICTURES:
        if (folder / name).is_file():
            return (folder / name).read_bytes()
    raise FileNotFoundError(f"the look library has no picture {name}")


def _places(one: Frame) -> dict[str, str]:
    """A frame's text by where its words are found (`WEIGHTS`); its own prompt is not among them, or a prop would name a light."""
    tags = [str(value) for value in one.tags.get("moods", ())]
    tags += [str(one.tags.get(name, "")) for name in ("shot", "setting", "angle")]
    lens = one.tags.get("lens")
    return {
        "name": one.name, "words": " ".join(one.words), "tags": " ".join([*tags, f"{lens}mm" if lens else "", one.scene]),
        "line": one.line, "say": one.say,
    }


@cache
def _index() -> tuple[dict[str, dict[str, float]], dict[str, float]]:
    """Each frame's words with their weight, and each word's rarity over the library."""
    found: dict[str, dict[str, float]] = {}
    seen: dict[str, int] = {}
    for one in frames():
        weights: dict[str, float] = {}
        for place, text in _places(one).items():
            for word in styles.words(text):
                weights[word] = max(weights.get(word, 0.0), WEIGHTS[place])
        found[one.id] = weights
        for word in weights:
            seen[word] = seen.get(word, 0) + 1
    return found, {word: math.log(1 + len(found) / count) for word, count in seen.items()}


def _named(one: Frame, brief: Collection[str]) -> int:
    """How many words of a frame's kind name and search words a text holds, counting only a phrase it holds whole."""
    total = 0
    for phrase in {one.name, *one.words}:
        terms = set(styles.words(phrase))
        if terms and terms <= set(brief):
            total += len(terms)
    return total


def _score(one: Frame, terms: Sequence[str], brief: Collection[str]) -> float:
    """How well a frame answers a query's words."""
    weights, rarity = _index()
    mine = weights[one.id]
    total = 3.0 * _named(one, brief)
    for term in terms:
        best = mine.get(term, 0.0) * rarity.get(term, 0.0)
        if len(term) >= 4:
            best = max([best, *(0.5 * weight * rarity[word] for word, weight in mine.items() if word.startswith(term))])
        if term in MEASURED and MEASURED[term](one.reading):
            best += 2.0
        total += best
    return total


def search(
    query: str = "", color: str | None = None, aspect: str | None = None, scene: str | None = None, limit: int = OFFERED
) -> list[Frame]:
    """The frames that best answer words and a color, best first, one of each kind, at most `limit`.

    With neither, the library's first frames in order. `aspect` keeps lights or
    colors, `scene` frames of a person or of a place.

    Raises:
        ValueError: An aspect or a scene there is not, or a color not written like `#1a2b3c`.
    """
    if aspect not in (None, "", *ASPECTS):
        raise ValueError(f"aspect is {' or '.join(ASPECTS)}.")
    if scene not in (None, "", *SCENES):
        raise ValueError(f"A frame is of a {' or a '.join(SCENES)}.")
    asked = " ".join(str(query or "").split())[:WORDS_CHARACTERS]
    terms = list(dict.fromkeys(styles.words(asked)))
    ranked = []
    for place, one in enumerate(frames()):
        if (aspect and one.aspect != aspect) or (scene and one.scene != scene):
            continue
        far = palettes.holds(one.reading.palette, color) if color else 0.0
        if far > NEAR:
            continue
        points = _score(one, terms, terms) if terms else 0.0
        if terms and points <= 0:
            continue
        ranked.append((-points, far, place, one))
    ranked.sort(key=lambda item: item[:3])
    kinds: dict[str, Frame] = {}
    for *_, one in ranked:
        kinds.setdefault(one.kind, one)
    return list(kinds.values())[: max(1, limit)]


def suggested(aspect: str, brief: str, scene: str) -> list[str]:
    """The frames of `scene` an offer of one aspect holds: the kinds the person's words name, best first, then the usual spread."""
    terms = set(styles.words(brief[:4000]))
    pool = [one for one in frames() if one.aspect == aspect and one.scene == scene]
    named = sorted(((-_named(one, terms), place, one.kind) for place, one in enumerate(pool)))
    kinds = [*[kind for score, _, kind in named if score < 0][:3], *DEFAULTS[aspect]]
    return offered(list(dict.fromkeys(kinds)), aspect, scene)[:OFFERED]


# A scene's look


class NotFixed(ValueError):
    """Why a call's look cannot be settled, with what to do, in a sentence for the agent."""


def scene_name(given: str | None) -> str:
    """A scene's name as its tag holds it: lowercase words joined by dashes; `FILM` where none is given.

    Raises:
        NotFixed: The name holds no letter or digit of a to z, or is the word that keeps a call outside every look.
    """
    text = "-".join(re.findall(r"[a-z0-9]+", str(given or "").lower()))[:SCENE_CHARACTERS].rstrip("-")
    if not (given or "").strip():
        return FILM
    if not SCENE_NAME.fullmatch(text) or text == OUTSIDE:
        raise NotFixed(f"A scene is a short name in letters and digits, like kitchen or ending; {FILM} is the whole film.")
    return text


def bounded(text: Any) -> str:
    """The person's words about a look, on one line and bounded."""
    return " ".join(str(text or "").split())[:WORDS_CHARACTERS]


def colors(given: Any) -> tuple[str, ...]:
    """The colors of a list that are written like `#1a2b3c`, at most `MOST_COLORS`, as lowercase hex."""
    found = []
    for one in given if isinstance(given, (list, tuple)) else ():
        try:
            found.append("#{:02x}{:02x}{:02x}".format(*palettes.rgb_of(str(one))))
        except ValueError:
            continue
    return tuple(found[:MOST_COLORS])


def _reading(data: Any) -> palettes.Reading | None:
    """A reading a record holds, or nothing where it is not one of finite numbers and colors."""
    try:
        reading = palettes.Reading.from_data(data)
        numbers = (reading.key, reading.contrast, reading.warmth, reading.split, reading.chroma)
        if not all(map(math.isfinite, numbers)) or not all(colors([swatch.hex]) for swatch in reading.palette):
            return None
    except (KeyError, TypeError, ValueError, OverflowError):
        return None
    return reading


@dataclass(frozen=True)
class Look:
    """One scene's look as it was fixed, or as `resolved` merged it with the film's."""

    scene: str
    style: str = ""
    light: str = ""
    color: str = ""
    # The library tag whose picture the look was made like, and what that picture measured as
    like: str = ""
    like_reading: palettes.Reading | None = None
    words: str = ""
    palette: tuple[str, ...] = ()
    # The newest card pick this look has taken in (an event's id), so an older pick never replaces a later fix
    picked: int = 0
    # Words said of looks before this one, newest first, which a text written over from an earlier one may still hold:
    # the scene's own as its entry keeps them, and those of every look of the project once `resolved`
    earlier: tuple[str, ...] = ()

    def key(self) -> str:
        """A short name of what the look's pictures show: its light, color, picture, words, and palette.

        Not its style, which a picture of the scene is never sent for.
        """
        shown = [self.light, self.color, self.like, self.words, list(self.palette)]
        return hashlib.sha256(json.dumps(shown).encode()).hexdigest()[:12]

    @property
    def tag(self) -> str:
        """The tag of the library entry that holds it."""
        return f"{TAG}{self.scene}"

    def record(self) -> dict[str, Any]:
        """The look as the entry's metadata keeps it: ids, words, and colors."""
        kept: dict[str, Any] = {
            "scene": self.scene, "style": self.style, "light": self.light, "color": self.color, "like": self.like,
            "words": self.words, "palette": list(self.palette), "picked": self.picked, "earlier": list(self.earlier),
        }
        if self.like_reading is not None:
            kept["reading"] = self.like_reading.as_data()
        return {key: value for key, value in kept.items() if value}

    @classmethod
    def read(cls, row: Mapping[str, Any]) -> Look | None:
        """The look a library entry holds, or nothing for an entry that holds none.

        Everything is checked as it is read: the scene against the entry's own
        tag, a frame's id against the library and its aspect, a style's against
        the catalog. A rejected entry holds no look.
        """
        metadata = row.get("metadata") or {}
        record = metadata.get(RECORD)
        tag = str(row.get("tag") or "")
        if not isinstance(record, Mapping) or not tag.startswith(TAG) or metadata.get("status") == "rejected":
            return None
        scene = tag[len(TAG):]
        if record.get("scene") != scene or not SCENE_NAME.fullmatch(scene):
            return None
        picks = {}
        for name, aspect in (("light", LIGHT), ("color", COLOR)):
            found = frame(str(record.get(name) or ""))
            picks[name] = found.id if found is not None and found.aspect == aspect else ""
        style = str(record.get("style") or "")
        like = str(record.get("like") or "")[:49]
        picked, earlier = record.get("picked"), record.get("earlier")
        return cls(
            scene, style=style if styles.by_id(style) is not None else "", like=like if like.startswith("@") else "",
            like_reading=_reading(record["reading"]) if "reading" in record else None, words=bounded(record.get("words")),
            palette=colors(record.get("palette")), picked=picked if isinstance(picked, int) else 0,
            earlier=tuple(filter(None, map(bounded, earlier[:EARLIER]))) if isinstance(earlier, list) else (), **picks,
        )

    def over(self, film: Look | None) -> Look:
        """This look with what it was not given taken from the film's; a scene made like a picture takes no light or color of the film's."""
        if film is None or film.scene == self.scene:
            return self
        lit = bool(self.light or self.color)
        return replace(
            self, style=self.style or film.style, words=self.words or film.words, palette=self.palette or film.palette,
            light=self.light or ("" if self.like else film.light), color=self.color or ("" if self.like else film.color),
            like=self.like or ("" if lit else film.like), like_reading=self.like_reading or (None if lit else film.like_reading),
        )

    def target(self) -> palettes.Reading | None:
        """What a picture in this look measures as: the light's numbers from the light picked, the colors from the color picked.

        A look made like a picture measures as it. A look of words alone, or
        of colors the person named, has no numbers to compare a light with.
        """
        light, color = frame(self.light), frame(self.color)
        base = light.reading if light else color.reading if color else self.like_reading
        if base is None or color is None:
            return base
        return replace(base, palette=color.reading.palette, warmth=color.reading.warmth, chroma=color.reading.chroma,
                       split=color.reading.split)

    def described(self) -> str:
        """The look in the words the library shows a person."""
        parts = [f"Light: {found.name}." for found in (frame(self.light),) if found]
        parts += [f"Colors: {found.name}." for found in (frame(self.color),) if found]
        parts += [f"Style: {style['name']}." for style in (styles.by_id(self.style),) if style]
        parts += [f"Like {self.like}."] if self.like else []
        parts += [self.words] if self.words else []
        return " ".join(parts)

    def sentences(self) -> str:
        """The light and the palette as every prompt of the scene says them."""
        parts = [found.say for found in (frame(self.light), frame(self.color)) if found is not None]
        if self.like and self.like_reading is not None and not parts:
            parts.append(f"Light and color: {palettes.said(self.like_reading)}.")
        if self.words:
            parts.append(_as_sentence(self.words))
        if self.palette:
            parts.append(f"Palette: {', '.join(self.palette)}.")
        return " ".join(parts)

    def said(self) -> dict[str, Any]:
        """The look as the agent reads it."""
        light, color, style = frame(self.light), frame(self.color), styles.by_id(self.style)
        found = {
            "scene": self.scene, "tag": self.tag,
            "style": {"id": style["id"], "name": style["name"]} if style else None,
            "light": {"id": light.id, "name": light.name} if light else None,
            "color": {"id": color.id, "name": color.name} if color else None,
            "like": self.like, "words": self.words, "palette": list(self.palette),
        }
        return {key: value for key, value in found.items() if value}


# What a look says beside its frames' own sentences: the numbers of a picture it was made like, and its palette, with the
# space before it. The space is tried from where it begins alone, or a long run of it would be read again from each place
MEASURES = re.compile(r"(?<!\s)\s*(?:Light and color: \w+ key \(lightness [^\n]*? color\.|Palette: #[0-9a-f]{6}(?:, #[0-9a-f]{6})*\.)")


def _as_sentence(words: str) -> str:
    """The person's words about a look as a prompt says them, ending as a sentence does."""
    return words if words.endswith((".", "!", "?")) else f"{words}."


def words_of(held: Mapping[str, Look]) -> tuple[str, ...]:
    """Every line of words the project's looks hold or held before, each once."""
    return tuple(dict.fromkeys(filter(None, (said for look in held.values() for said in (look.words, *look.earlier)))))


def unsaid(text: str, words: Iterable[str] = ()) -> str:
    """A text without what any look says in it: a frame's sentence, a picture's numbers, a palette, and the lines of `words`.

    A take or a prompt written over from an earlier one still holds the look
    that one was made in, and a prompt that says two lights gets neither. A
    line of words goes only where it stands as a sentence of its own, since the
    same few words inside another sentence are that sentence's. A text that
    says no look comes back as it was.
    """
    left = text
    # Before the frames' sentences go, since a line that follows one is known by where that one ends
    for line in sorted(set(filter(None, words)), key=len, reverse=True):
        left = re.sub(rf"(?:^|(?<=[.!?\"'”’])\s+|(?<=\n)){re.escape(_as_sentence(line))}(?=\s|$)", "", left)
    for say in {one.say for one in frames()}:
        left = left.replace(say, "")
    left = MEASURES.sub("", left)
    return text if left == text else re.sub(r"[ \t]{2,}", " ", left).strip()


def said_in(prompt: str, look: Look | None) -> str:
    """A prompt ending with a look's sentences, once, and no other look's; as it was for a call outside every look."""
    if look is None or not (sentences := look.sentences()):
        return prompt
    return "\n\n".join(filter(None, (unsaid(prompt, (look.words, *look.earlier)), sentences)))


def changed(before: Look, given: Mapping[str, Any]) -> Look:
    """A look with the parts given changed and every other kept, the one rule of a card's pick and of `scene_look`'s fix.

    `given` holds `Look`'s fields; an empty one clears its part. A light or a
    color replaces a look made like a picture, and one made like a picture
    replaces both. Words that are replaced or cleared are remembered
    (`Look.earlier`), the last `EARLIER` of them.
    """
    parts = dict(given)
    if before.words and parts.get("words", before.words) != before.words:
        parts["earlier"] = tuple(dict.fromkeys((before.words, *before.earlier)))[:EARLIER]
    if parts.get("like"):
        parts.update(light="", color="")
    elif "like" in parts or parts.get("light") or parts.get("color"):
        parts.update(like="", like_reading=None)
    return replace(before, **parts)


def picked(before: Look, answer: Mapping[str, Any], event: int) -> Look:
    """A scene's look once a card's look picker is taken in (`genui.look_answer`): what it gives replaces, the rest stays."""
    given: dict[str, Any] = {key: answer[key]["id"] for key in ("style", "light", "color") if key in answer}
    if "own" in answer:
        given["words"] = bounded(answer["own"].get("line"))
        given.setdefault("style", "")
    return replace(changed(before, given), picked=event)


def fixed(rows: Iterable[Mapping[str, Any]]) -> dict[str, Look]:
    """Every look a project's library entries hold, by scene."""
    return {found.scene: found for found in map(Look.read, rows) if found is not None}


def resolved(held: Mapping[str, Look], scene: str | None) -> Look | None:
    """The look of a call that names `scene`, or nothing for one outside every look or a project with none.

    With no name, the film's look applies by itself where no scene has one of
    its own; once one has, which scene a call belongs to is never guessed. A
    scene with no look of its own takes the film's, under its own name, so its
    pictures are its own.

    Raises:
        NotFixed: No name while a scene has a look of its own, or a name none of the looks covers.
    """
    if not held or str(scene or "").strip().lower() == OUTSIDE:
        return None
    names = ", ".join(sorted(held))
    film = held.get(FILM)
    if not str(scene or "").strip():
        if film is not None and set(held) == {FILM}:
            return replace(film, earlier=words_of(held))
        raise NotFixed(
            f"The looks fixed here are for {names}: name the scene this belongs to, or scene \"{OUTSIDE}\" for "
            "what is outside the film, such as a logo or a sheet on a plain ground."
        )
    name = scene_name(scene)
    found = held.get(name)
    if found is None and film is None:
        raise NotFixed(
            f"No look is fixed for {name}: fix one with scene_look, name one of {names}, or give scene \"{OUTSIDE}\" to make it in none."
        )
    merged = found.over(film) if found is not None else replace(film, scene=name)
    return replace(merged, earlier=words_of(held))


# What is sent with a picture or a take. A frame's line says what to take and then that nothing seen in it may appear: a
# line that only named what to copy once dressed the film's person in the frame's clothes

NOTHING_SEEN = "Nothing seen in it may appear here: not its people, their clothes, its objects, its place, or its framing"
LIGHT_ONLY = (
    f"Take from it only how it is lit: the direction, softness, contrast, and color temperature of its light. {NOTHING_SEEN}, "
    "and not its palette."
)
COLOR_ONLY = f"Take from it only its colors and its grade. {NOTHING_SEEN}, and not its light."
BOTH = f"Take from it only how it is lit and graded: the direction, softness, contrast, and color of its light. {NOTHING_SEEN}."
# The film's own picture is the one whose place and people are meant to come back
APPROVED = (
    "An approved picture of this film in the same light: match its light and its colors exactly. Where its place or its "
    "people appear here too, keep them as they are. Do not repeat its framing or its action."
)
# A reference with one of these is there for a look, and goes when the look does (`takes.in_look`)
LINES = (LIGHT_ONLY, COLOR_ONLY, BOTH, APPROVED)


# What a file of a look's entry is marked with: the frame it is a copy of, or the entry whose picture it is
FRAME_MARK, LIKE_MARK = "look_frame", "look_like"
# What a generated file is marked with beside its scene (`MADE_IN`): which look of the scene it was made in
KEY_MARK = "look_key"


@dataclass(frozen=True)
class Picture:
    """One reference a look sends: the library entry, the file of it, and the line that says what to take from it."""

    tag: str
    path: str
    line: str


def approved_picture(rows: Iterable[Mapping[str, Any]], scene: str, key: str) -> tuple[str, str] | None:
    """The first picture made in a scene's look as it is now (`Look.key`) and approved: its entry's tag and the file's path.

    The oldest such entry, so the film is matched to one picture and does not
    drift with each new one.
    """
    for row in rows:
        metadata = row.get("metadata") or {}
        tag = str(row.get("tag") or "")
        # A character's sheet is made on a plain ground and shows no light of the scene
        sheet = "variant_of" in metadata or metadata.get("view") == "sheet"
        if sheet or not tag or tag.startswith(TAG) or metadata.get("status") not in ("approved", "selected"):
            continue
        item = next((item for item in row.get("media") or [] if item.get("kind") == "image"), None)
        if item is not None and item.get(MADE_IN) == scene and item.get(KEY_MARK) == key:
            return tag, str(item["path"])
    return None


def _held(look: Look, rows: Iterable[Mapping[str, Any]], mark: str, value: str) -> tuple[str, str] | None:
    """The file of a look's entry that carries a mark, as its entry's tag and its path: the scene's own entry first, then the film's."""
    entries = (row for row in rows if value and str(row.get("tag") or "").startswith(TAG))
    for row in sorted(entries, key=lambda row: (row["tag"] != look.tag, row["tag"] != f"{TAG}{FILM}")):
        for item in row.get("media") or []:
            if item.get(mark) == value and item.get("kind") == "image":
                return str(row["tag"]), str(item["path"])
    return None


def pictures(look: Look, rows: Sequence[Mapping[str, Any]]) -> list[Picture]:
    """What a look sends as references, in the order they are kept where the model has room for fewer (the module's docblock)."""
    approved = approved_picture(rows, look.scene, look.key())
    first = [Picture(*approved, APPROVED)] if approved is not None else []
    return [*first, *_picked_frames(look, rows)]


def _picked_frames(look: Look, rows: Sequence[Mapping[str, Any]]) -> list[Picture]:
    """The pictures of what was picked, as the look's own entry keeps them."""
    if look.like:
        found = _held(look, rows, LIKE_MARK, look.like)
        return [Picture(*found, BOTH)] if found else []
    light, color = (_held(look, rows, FRAME_MARK, one) for one in (look.light, look.color))
    if light and color:
        return [Picture(*light, LIGHT_ONLY), Picture(*color, COLOR_ONLY)]
    found = light or color
    return [Picture(*found, BOTH)] if found else []


def entry_of(look: Look, held: Collection[str]) -> str:
    """The tag a take lists a `resolved` look by: the scene's own entry, or the film's for a scene with none among `held`."""
    return look.tag if look.scene in held else f"{TAG}{FILM}"


def sent_as(rows: Sequence[Mapping[str, Any]]) -> dict[str, dict[str, Any]]:
    """What naming each look's entry sends, by its tag: the entry that holds the first frame of that scene's look, with that file alone.

    `look_line` is what the prompt says to take from it. An entry whose look
    has no picture is not here, and is sent as any entry is.
    """
    held = fixed(rows)
    by_tag = {row.get("tag"): row for row in rows}
    found = {}
    for look in held.values():
        for first in _picked_frames(look.over(held.get(FILM)), rows)[:1]:
            holder = by_tag[first.tag]
            media = [item for item in holder["media"] if item["path"] == first.path]
            found[look.tag] = {**holder, "media": media, "look_line": first.line}
    return found


# The check


def reading_of(data: bytes, kind: str) -> palettes.Reading:
    """What a picture, or a video at its middle, measures as, read as a look's frames were read.

    The file is parsed as `thumbs.py` parses one: by ffmpeg in a directory of
    its own, as an account that is not the worker's, with a frame of more than
    `thumbs.MAX_PIXELS` declined before it is decoded, and for
    `MEASURE_SECONDS` at most.

    Raises:
        looking.NoPicture: No ffmpeg, no frame could be read of the file, or it took too long.
    """
    ffmpeg = shutil.which("ffmpeg")
    if ffmpeg is None:
        raise looking.NoPicture("the machine this turn runs on has no ffmpeg")
    with looking.holding(data) as folder:
        seconds = looking.length(folder) if kind == "video" else 0.0
        ran = looking.run(folder, [
            ffmpeg, "-nostdin", "-loglevel", "error", "-protocol_whitelist", "file", "-y", "-max_pixels", str(MAX_PIXELS),
            *(["-ss", f"{seconds / 2:.3f}"] if seconds > 0 else []), "-i", looking.SOURCE,
            "-vf", palettes.SAMPLE_FILTER, "-frames:v", "1", "-f", "rawvideo", "pixels",
        ], MEASURE_SECONDS)
        pixels = folder / "pixels"
        if ran.returncode != 0 or not pixels.is_file() or pixels.is_symlink() or not pixels.stat().st_size:
            raise looking.NoPicture(ran.stderr.strip()[-200:] or "no frame could be read of it")
        return palettes.measure(pixels.read_bytes())


# How far a picture may be from its look before it is said to differ, in what each measures as (`palettes.Reading`). A
# look whose key is between `DARK_KEY` and `BRIGHT_KEY` takes `KEY_FAR_MIDDLE` (the module docblock)
PALETTE_FAR = 26.0
KEY_FAR = 16.0
KEY_FAR_MIDDLE = 25.0
DARK_KEY = 30.0
BRIGHT_KEY = 70.0
CONTRAST_FAR = 3.0
WARMTH_FAR = 11.0


def drift(made: palettes.Reading, look: Look) -> str | None:
    """How a picture differs from its look and what to change, in one line, or nothing where the look has nothing to compare.

    The light (key, contrast) is compared where a light was fixed, the colors
    (palette, warmth) where a color was, and both where the look is made like a
    picture. The thresholds are wider than the spread of pictures that do
    follow a look, since a frame's numbers move with what is in it.
    """
    wanted = look.target()
    if wanted is None:
        return None
    light = bool(look.light or look.like)
    color = bool(look.color or look.like)
    found = []
    key_far = KEY_FAR_MIDDLE if DARK_KEY < wanted.key < BRIGHT_KEY else KEY_FAR
    if light and abs(made.key - wanted.key) > key_far:
        brighter = made.key > wanted.key
        found.append(f"it is {'brighter' if brighter else 'darker'} (key {made.key:.0f} against {wanted.key:.0f}): ask for "
                     f"{'less fill and a darker ground' if brighter else 'more light on the subject and lifted shadows'}")
    if light and abs(made.contrast - wanted.contrast) > CONTRAST_FAR:
        flatter = made.contrast < wanted.contrast
        found.append(f"its contrast is {'lower' if flatter else 'higher'} ({made.contrast:.1f} stops against "
                     f"{wanted.contrast:.1f}): ask for {'a harder source and less fill' if flatter else 'a softer source and more fill'}")
    if color and abs(made.warmth - wanted.warmth) > WARMTH_FAR:
        warmer = made.warmth > wanted.warmth
        found.append(f"it is {'warmer' if warmer else 'cooler'} overall: ask for {'cooler' if warmer else 'warmer'} light and grade")
    if color and palettes.apart(made.palette, wanted.palette) > PALETTE_FAR:
        found.append("its colors are far from the look's: name the palette's colors, and what wears them")
    if not found:
        held = "brightness, contrast, and colors" if light and color else "colors" if color else "brightness and contrast"
        return f"Measured against the look: its {held} hold."
    return "Measured against the look: " + "; ".join(found) + "."
