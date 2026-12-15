# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""A Cut Room edit's timeline as the page draws it, and where on it the person is looking as they write.

The Cut Room's editor (`cutroom edit`, `addons/modal/cutroom/scripts/edit.py`)
writes `edits/NAME/timeline.json` after every command: the edit's shots in
screen frames, their takes and stems, its sound lanes, and whether its full
render (`edits/NAME.mp4`) and its glimpse (`edits/NAME-glimpse.mp4`) were made
from the edit as it stands. A preview of either file carries that timeline on
the file (`Agent.edit_timeline`), read from the engine at that moment as a v2
version's record is (`edits.py`), so the person's Screen draws the shots under
the picture with a playhead and timecode and no engine running.

A preview knows a file is an edit's render by its path and by the timeline's
own word: the path has to be `edits/NAME.mp4` or `edits/NAME-glimpse.mp4` with a
name of the editor's alphabet (`shown_edit`), which is all the engine is asked
about, and the timeline read for that name has to give that very path as its
`render` or its `glimpse` (`timeline_of`). A file under `edits/` that is no
render asks for a timeline that does not name it, and gets none.

The file is one the agent's commands wrote, so what reaches the page is
checked field by field and bounded (`TIMELINE_BYTES`, `SHOTS`, `TAKES`,
`AUDIO`, the lengths of texts, numbers finite and in range) and only the
fields the page draws are kept: source paths stay on the engine. A shot that
is not whole (an id, a place in frames inside the edit, a take in play among
its takes) means no timeline rather than a timeline that misplaces the rest;
a stretch of sound past the edit's end is cut to it, since the engine places
laid sounds by their own clocks. Nothing malformed fails the preview: it is
shown without a timeline.

A stretch of sound carries its own file's bars where the editor measured them
(`lane_bars` in edit.py, ten a second), brought to the density of the bars
of the file's whole sound (`edits.BARS` over the edit's frames), so a lane's
block draws its own waveform at the scale and width the mix's is drawn in
(`bars_of`). Numbers are all that leave the engine; bars that are not numbers
from 0 to 100 are left out, and the page draws that stretch from the mix.

The page says where on that timeline the person is looking when they write
(`screen`, beside the message's words: the edit, the playhead in seconds, and
the shot under it). It is the person's context, not an instruction, so it is
held to the same alphabets (`screen_of`) and the agent reads it as one line
written from those values alone (`screen_line`).
"""

from __future__ import annotations

import json
import math
import re
import shlex
from datetime import datetime
from pathlib import PurePosixPath
from typing import Any

from edits import BARS, LONGEST_SECONDS, words

# The folder of the project the editor keeps its edits in, and its timeline's name inside an edit's folder
EDITS = "edits"
TIMELINE = "timeline.json"
# An edit's name as the editor names its folder (`slug` in edit.py): lowercase letters, digits, and inner dashes
EDIT_NAME = re.compile(r"[a-z0-9](?:[a-z0-9-]{0,62}[a-z0-9])?")
# What the editor appends to a render's name for its glimpse (`common.glimpse_of`)
GLIMPSE = "-glimpse"
# A shot's id (`c7`) and the letter of a laid sound
SHOT_ID = re.compile(r"[A-Za-z0-9_-]{1,32}")
SOUND_LETTER = re.compile(r"[A-Z]")
# A frame rate as the editor writes one: a whole number or a fraction of two
RATE = re.compile(r"([0-9]{1,6})(?:/([0-9]{1,6}))?")
FASTEST = 240
# The most of a timeline that is read from an engine; a longer one is none
TIMELINE_BYTES = 1024 * 1024
# The most shots, takes of a shot, and stretches of sound one timeline keeps
SHOTS = 500
TAKES = 50
AUDIO = 2000
# The longest a shot's label or chunk, a frame's shape, and a text or note may be
LABEL_CHARACTERS = 40
ASPECT_CHARACTERS = 12
TEXT_CHARACTERS = 300
# The largest side of a frame, and the loudest a lane or stem may be set (the editor's `0 to 4`)
LARGEST_SIDE = 16384
LOUDEST = 4.0
# The sound lanes of an edit (`LANES` in edit.py) and the stems a shot may carry (`STEMS`)
LANES = ("footage", "dialogue", "effects", "music")
STEMS = ("dialogue", "effects", "music")
# The most bars the editor may give one stretch of sound: ten a second of the longest edit
STRETCH_BARS = math.ceil(LONGEST_SECONDS * 10)
# The most changes an edit's history counts
HISTORY = 1_000_000
# The keys the page's `screen` may hold
SCREEN_KEYS = frozenset({"timeline", "at", "shot"})


class Malformed(ValueError):
    """A timeline that is not whole, or a field of it that is not what the page may draw."""


def shown_edit(path: str) -> str | None:
    """The name of the edit whose render or glimpse `path` is, from the project's folder, or nothing for any other file."""
    given = PurePosixPath(path)
    if given.parent != PurePosixPath(EDITS):
        return None
    name = given.stem.removesuffix(GLIMPSE)
    return name if EDIT_NAME.fullmatch(name) else None


def timeline_command(folder: str, name: str) -> str:
    """The command that prints an edit's timeline, at most `TIMELINE_BYTES` of it, or nothing where there is none.

    `name` has to be one `shown_edit` gave, which is what makes it safe in a
    path; the file is read from the project's `folder` by `./`, never above it.
    """
    if not EDIT_NAME.fullmatch(name):
        raise ValueError(f"{name!r} is no edit's name")
    target = shlex.quote(f"./{EDITS}/{name}/{TIMELINE}")
    return f"cd {shlex.quote(folder)} && head -c {TIMELINE_BYTES} {target} 2>/dev/null"


def number(given: Any, low: float, high: float) -> float:
    """A finite number from `low` to `high`, to the millisecond.

    Raises:
        Malformed: anything else, a boolean included.
    """
    if isinstance(given, bool) or not isinstance(given, (int, float)) or not math.isfinite(given) or not low <= given <= high:
        raise Malformed(f"{given!r} is no number from {low:g} to {high:g}")
    return round(float(given), 3)


def whole(given: Any, low: int, high: int) -> int:
    """A whole number from `low` to `high`.

    Raises:
        Malformed: anything else, a boolean or a float included.
    """
    if isinstance(given, bool) or not isinstance(given, int) or not low <= given <= high:
        raise Malformed(f"{given!r} is no whole number from {low} to {high}")
    return given


def identifier(given: Any) -> str:
    """A shot's id.

    Raises:
        Malformed: anything that is not one.
    """
    if not isinstance(given, str) or not SHOT_ID.fullmatch(given):
        raise Malformed(f"{given!r} is no shot's id")
    return given


def rate_of(given: Any) -> tuple[str, float]:
    """A frame rate as the editor writes it, and its value: above nothing and at most `FASTEST`.

    Raises:
        Malformed: a rate that is none.
    """
    text = str(given) if isinstance(given, int) and not isinstance(given, bool) else given
    found = RATE.fullmatch(text) if isinstance(text, str) else None
    if found is None:
        raise Malformed(f"{given!r} is no frame rate")
    value = int(found[1]) / int(found[2] or 1) if int(found[2] or 1) else 0.0
    if not 0 < value <= FASTEST:
        raise Malformed(f"{given!r} is no frame rate")
    return text, value


def handle(given: Any) -> float | None:
    """The room at one end of a shot, in screen seconds, or nothing, which the editor writes for any."""
    return None if given is None else number(given, 0, LONGEST_SECONDS)


def take_of(given: Any) -> dict[str, Any]:
    """A take as the page draws it: its number, its note, and when it was made where that is a time; never its source."""
    if not isinstance(given, dict):
        raise Malformed("a take is no object")
    take: dict[str, Any] = {"k": whole(given.get("k"), 0, TAKES), "note": words(given.get("note"), TEXT_CHARACTERS)}
    when = words(given.get("when"), 40)
    try:
        take["when"] = datetime.fromisoformat(when.replace("Z", "+00:00")).isoformat().replace("+00:00", "Z")
    except ValueError:
        pass
    return take


def shot_of(given: Any, frames: int) -> dict[str, Any]:
    """One shot as the page draws it, inside an edit of `frames` frames.

    Raises:
        Malformed: a shot that is not whole: no id, a place outside the edit, or a take in play it does not have.
    """
    if not isinstance(given, dict):
        raise Malformed("a shot is no object")
    start = whole(given.get("start"), 0, frames)
    length = whole(given.get("frames"), 0, frames - start)
    takes = given.get("takes") if isinstance(given.get("takes"), list) else []
    if len(takes) > TAKES:
        raise Malformed(f"a shot has more than {TAKES} takes")
    kept = [take_of(one) for one in takes]
    handles = given.get("handles") if isinstance(given.get("handles"), list) and len(given["handles"]) == 2 else [None, None]
    stems = given.get("stems") if isinstance(given.get("stems"), dict) else {}
    cut_in = number(given.get("in", 0.0), 0, LONGEST_SECONDS)
    return {
        "id": identifier(given.get("id")),
        "n": whole(given.get("n"), 1, SHOTS),
        "label": words(given.get("label"), LABEL_CHARACTERS),
        "chunk": words(given.get("chunk"), LABEL_CHARACTERS),
        "start": start,
        "frames": length,
        "in": cut_in,
        "out": number(given.get("out", cut_in), 0, LONGEST_SECONDS),
        "handles": [handle(one) for one in handles],
        "dissolve": whole(given.get("dissolve", 0), 0, frames),
        "text": words(given.get("text"), TEXT_CHARACTERS),
        "note": words(given.get("note"), TEXT_CHARACTERS),
        "takes": kept,
        "active": whole(given.get("active", 0), 0, max(0, len(kept) - 1)),
        "stems": {lane: stems.get(lane) is True for lane in STEMS},
    }


def audio_of(given: Any, frames: int) -> dict[str, Any] | None:
    """One stretch of sound as the page draws it, cut to the edit's `frames`, or nothing where it falls past the end.

    Raises:
        Malformed: a stretch in no lane, or with no place in frames.
    """
    if not isinstance(given, dict) or given.get("lane") not in LANES:
        raise Malformed("a stretch of sound is in no lane")
    start = whole(given.get("start"), 0, 2**31)
    length = whole(given.get("frames"), 0, 2**31)
    if start >= frames and frames:
        return None
    shot = given.get("shot")
    found: dict[str, Any] = {
        "lane": given["lane"],
        "start": start,
        "frames": min(length, max(0, frames - start)),
        "shot": shot if isinstance(shot, str) and SHOT_ID.fullmatch(shot) else None,
        "volume": number(given.get("volume", 1.0), 0, LOUDEST),
    }
    if isinstance(given.get("sound"), str) and SOUND_LETTER.fullmatch(given["sound"]):
        found["sound"] = given["sound"]
    bars = bars_of(given.get("bars"), round(BARS * found["frames"] / frames) if frames else 0)
    if bars:
        found["bars"] = bars
    return found


def bars_of(given: Any, count: int) -> list[int]:
    """A stretch's bars as `count` of them, each the loudest of those it spans, or none where the editor gave no list of levels.

    The editor measures at its own density, and the page draws a stretch's
    bars across its block as it draws the whole file's across the picture,
    so each kept bar is the peak of the measured ones under it, or repeats
    one where there were fewer.
    """
    if (
        count < 1
        or not isinstance(given, list)
        or not 0 < len(given) <= STRETCH_BARS
        or not all(isinstance(one, int) and not isinstance(one, bool) and 0 <= one <= 100 for one in given)
    ):
        return []
    size = len(given)
    return [max(given[index * size // count : max(index * size // count + 1, (index + 1) * size // count)]) for index in range(count)]


def lanes_of(given: Any) -> dict[str, dict[str, Any]]:
    """Each lane's level and whether it is muted, for the lanes the editor has; a lane it does not name is at full level."""
    lanes = given if isinstance(given, dict) else {}
    found = {}
    for lane in LANES:
        held = lanes.get(lane) if isinstance(lanes.get(lane), dict) else {}
        found[lane] = {"volume": number(held.get("volume", 1.0), 0, LOUDEST), "muted": held.get("muted") is True}
    return found


def timeline_of(text: str, shown: str) -> dict[str, Any] | None:
    """What a preview of the file `shown` carries of an edit's timeline, or nothing where the text gives none for it.

    `shown` is the previewed path from the project's folder. The timeline has
    to name it as its render or its glimpse, so the frames it places are that
    file's; `shown` says which, and `current` whether that file was made from
    the edit as it stands. Fields the page does not draw (sources, paths) are
    left out, and anything malformed gives nothing (`Malformed`).
    """
    try:
        given = json.loads(text)
    except ValueError:
        return None
    if not isinstance(given, dict) or given.get("schema") != 1:
        return None
    path = PurePosixPath(shown).as_posix()
    named = {key: PurePosixPath(given[key]).as_posix() for key in ("render", "glimpse") if isinstance(given.get(key), str) and given[key]}
    which = next((key for key, found in named.items() if found == path), None)
    if which is None:
        return None
    try:
        return checked(given, which)
    except Malformed:
        return None


def checked(given: dict[str, Any], which: str) -> dict[str, Any]:
    """The timeline as the page takes it, of the file `which` names (`render` or `glimpse`).

    Raises:
        Malformed: as `shot_of` and `audio_of` do, and for an edit with no name, rate, size, or length.
    """
    name = given.get("edit")
    if not isinstance(name, str) or not EDIT_NAME.fullmatch(name):
        raise Malformed("the edit has no name")
    fps, rate = rate_of(given.get("fps"))
    size = given.get("size")
    if not isinstance(size, list) or len(size) != 2:
        raise Malformed("the edit has no size")
    seconds = number(given.get("seconds"), 0, LONGEST_SECONDS)
    frames = whole(given.get("frames"), 0, math.ceil(LONGEST_SECONDS * rate))
    shots, audio = given.get("shots"), given.get("audio", [])
    if not isinstance(shots, list) or len(shots) > SHOTS or not isinstance(audio, list) or len(audio) > AUDIO:
        raise Malformed("the edit holds more than a timeline keeps")
    fade = given.get("fade") if isinstance(given.get("fade"), list) and len(given["fade"]) == 2 else [0.0, 0.0]
    aspect = given.get("aspect")
    current = given.get("current" if which == "render" else "glimpse_current")
    return {
        "schema": 1,
        "edit": name,
        "shown": which,
        "current": current is True,
        "fps": fps,
        "size": [whole(side, 1, LARGEST_SIDE) for side in size],
        "aspect": aspect if isinstance(aspect, str) and re.fullmatch(r"[0-9]{1,5}:[0-9]{1,5}", aspect) and len(aspect) <= ASPECT_CHARACTERS else "",
        "seconds": seconds,
        "frames": frames,
        "fade": [number(one, 0, LONGEST_SECONDS) for one in fade],
        "shots": [shot_of(one, frames) for one in shots],
        "audio": [found for found in (audio_of(one, frames) for one in audio) if found is not None],
        "lanes": lanes_of(given.get("lanes")),
        "history": whole(given.get("history", 0), 0, HISTORY),
    }


def clock(seconds: float) -> str:
    """A time on the Screen as its timecode reads: `0:43.2`, or `1:02:10.0` past an hour."""
    tenths = round(seconds * 10)
    minutes, tenth_seconds = divmod(tenths, 600)
    hours, minutes = divmod(minutes, 60)
    shown = f"{tenth_seconds // 10:02d}.{tenth_seconds % 10}"
    return f"{hours}:{minutes:02d}:{shown}" if hours else f"{minutes}:{shown}"


def screen_of(given: Any) -> dict[str, Any]:
    """Where on an edit's timeline the person was looking as they wrote, as the message keeps it.

    `timeline` is the edit's name, `at` the playhead in seconds, and `shot` the
    shot under it, or nothing.

    Raises:
        ValueError: anything else, in a sentence the page shows.
    """
    if not isinstance(given, dict) or not set(given) <= SCREEN_KEYS:
        raise ValueError(f"screen holds only {', '.join(sorted(SCREEN_KEYS))}.")
    name = given.get("timeline")
    if not isinstance(name, str) or not EDIT_NAME.fullmatch(name):
        raise ValueError("screen's timeline is an edit's name: lowercase letters, digits, and dashes, at most 64.")
    try:
        at = number(given.get("at"), 0, LONGEST_SECONDS)
    except Malformed:
        raise ValueError(f"screen's at is the playhead in seconds, from 0 to {LONGEST_SECONDS:g}.") from None
    shot = given.get("shot")
    if shot is not None and (not isinstance(shot, str) or not SHOT_ID.fullmatch(shot)):
        raise ValueError("screen's shot is a shot's id, like c7, or null.")
    return {"timeline": name, "at": at, "shot": shot}


def screen_line(screen: Any) -> str:
    """The line the agent reads after the person's words, of where they were looking; nothing for no `screen` or one that is not one."""
    try:
        found = screen_of(screen)
    except ValueError:
        return ""
    shot = f", shot {found['shot']}" if found["shot"] else ""
    return f'[On the Screen as they wrote: the movie "{found["timeline"]}", playhead {clock(found["at"])}{shot}]'
