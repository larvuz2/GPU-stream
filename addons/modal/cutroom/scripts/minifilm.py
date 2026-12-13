# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Edit a mini film: a vertical short of generated stills and clips with spoken lines, from its plan to the finished file.

    cutroom minifilm check RUN              the plan's problems, or its timeline and the files still missing
    cutroom minifilm refs RUN               RUN/refs/cast.png cut by the plan's grid into RUN/refs/PERSON.png
    cutroom minifilm stills RUN             bordered stills named; RUN/out/stills.jpg, a labeled sheet of them
    cutroom minifilm build RUN [--preview]  RUN/out/video.mp4 and cover.jpg (--preview: RUN/out/preview.mp4)

A mini film is 1080x1920 at 24 fps, 10 to 90 s: one place, a few people,
shots of a few seconds that move, short spoken lines shown as small
subtitles, hard cuts. The pictures, the takes, and the score are made
elsewhere and laid in the run folder; this command spends nothing.

    RUN/plan.json
    RUN/refs/cast.png             the cast sheet, a grid of faces; `refs` writes refs/PERSON.png
    RUN/shots/s01.png ...         one still per shot
    RUN/clips/s01.mp4 ...         one clip per shot that is not a still
    RUN/vo/s06.wav ...            one take per line, named by its shot
    RUN/music/score.wav           optional, named by the plan
    RUN/out/                      what `stills` and `build` write; out/work keeps the trimmed takes, the mix,
                                  and the subtitles

plan.json:

    {"title": "...", "logline": "...", "style": "the look words every still shares",
     "people": [{"id": "barber", "describe": "...", "marks": "..."}],       up to 4, ids lowercase
     "cast_sheet": {"cols": 2, "rows": 2, "order": ["barber", "boy"]},     the grid, row by row
     "music": {"file": "music/score.wav", "align": "end", "gain_db": -14},  optional
     "mark": "SMALL TEXT",                                                  optional, the whole film
     "asked_for_stills": false,                                             true only where the person asked
     "shots": [{"id": "s01", "image": "...", "motion": "...", "cast": ["boy"], "secs": 3.0,
                "still": false, "move": "push" | "pull" | "drift" | "none",
                "line": {"who": "barber", "text": "First one's free."},     optional
                "card": "twenty-two years later",                           optional
                "title": false,                                             the last shot only
                "amb": "rain" | "room" | "none"}]}

What the plan is held to, each problem named in a sentence by `check` and
refused by `build`: ids unique and `sNN` for shots, lowercase for people;
`secs` 1.5 to 8; a line's speaker one of the people; a card or a title a
line of text, the title on the last shot alone, and no card on the first
shot, since a film opens on its first picture, never on black; the film 10
to 90 s with its cards. A shot with a line plays at least its take plus 0.4 s (the line
starts 0.2 s in): a longer take lengthens the shot, and `check` and `build`
say so. A take is trimmed of the silence around it, as `narrate` trims one,
before it is measured.

The film moves (`motion_problems`): every shot but at most one is a clip
made from its still, the one left a still usually the last picture under
the title. A plan with more stills is refused by `check` and `build`, with
the shots to make clips of named, unless `asked_for_stills` is true, which
the plan says only where the person asked for a film of stills: a picture
with nothing moving in it reads as a slideshow, however the edit's camera
travels over it. A plan of fewer than 5 or more than 16 shots is built, and
`check` and `build` say it is outside the format (`warnings`).

The timeline is counted in frames at 24 fps, each shot its seconds rounded
up to a whole frame, so a film's length is the sum of what `check` prints.
A card is 2 s of black before its shot with the words in italic.

`build` lays the picture in one FFmpeg graph:

- Each shot is filled to the frame (`edit.framing`, which reads a source's
  color by the matrix it names). A clip is slowed by up to 15% to fill its
  shot and then held on its last frame; a longer clip is cut at its shot's
  end. The camera moves slowly over every shot, `push` in, `pull` out, or
  `drift` sideways, eased at both ends; over a still the move is two and a
  half times as wide, since nothing in the picture moves. Without a `move`
  the shots take push, drift, pull, drift in turn, a drift alternating its
  side. The move is a `perspective` warp, which samples between pixels, of
  a picture filled 15% larger and scaled down after, so the slowest drift
  glides instead of stepping a pixel at a time.
- The film look, over the joined shots (`film_look`): blacks lifted and
  soft, highlights warm and rolled off, color a little drained, a warm
  halation bleeding from the brightest parts, a vignette, and a grain that
  moves every frame, coarser than a pixel and heavier in the shadows than
  the highlights, as film's is.
- The words, in IM FELL English, a serif the image installs for the motion
  styles: each line white and small, centered at 78% of the height, a soft
  blurred shadow under it, from its take's start to 0.3 s after its end;
  each card in the italic, centered; the title small and widely spaced in
  the middle of the last shot from 0.6 s into it to the end; the mark
  smaller and fainter at the bottom for the whole film. The film opens on
  its first picture at full brightness, with no fade from black, so its
  first frame is a picture wherever a player shows it as the thumbnail; it
  fades out to black over the last 1.5 s.

The sound is mixed apart, then leveled once:

- Each take is brought to -20 LUFS, high-passed, lightly compressed, and
  given a little room (a few early reflections, `aecho`), starting 0.2 s
  into its shot.
- The score, where the plan names one, at its `gain_db` (-14 dB unless
  given): `align: "end"` lays it so it ends with the film, a longer score
  losing its start, and `"start"` from its first second. Under every line
  it ducks 6 dB, from 0.25 s before the line to 0.25 s after, over 0.3 s
  ramps: a fixed dip, so the score's level between lines is the one set.
- Each shot's `amb` is made here from noise, no recording: `rain`, pink
  noise band-passed into a hiss with sparse soft drops, a different noise
  on each side; `room`, a low brown rumble. A kind runs under its shots and
  crosses a cut into a shot of the same kind without a seam; cards are
  silent but for the score.
- The mix is measured once and brought to -15 LUFS by one gain and a
  limiter at -1.5 dB (`check.leveled`), faded in over 0.3 s, so the first
  sample does not click, and out with the picture.

The film is H.264 and AAC, with its index at the front for streaming.
`cover.jpg` is a frame of the finished film, never black: the middle of the
first shot whose middle is lit (mean brightness over 20 of 255), else the
brightest of them. `--preview` renders at 540x960 with the quickest
encoder, to judge before the full render, and writes no cover.

`stills` names a still with a flat black or white band along an edge, the
letterbox or frame an image model sometimes draws inside its picture, to
be made again full-bleed: a band at least 1.25% of the picture deep, one
flat shade from the edge in, that then steps into the picture. A picture
flat all over is named too. Status 1 on any.

`refs` cuts the cast sheet's grid, `cols` by `rows`, in `order` row by
row, each cell inset by 1.5% of its size. The cells are found by the flat
gutters between them (`cells`): an image model often draws the sheet as a
print with a paper margin on a table, or with gutters of uneven width, which
an even division would cut through. Where the gutters cannot be told, the
sheet is divided evenly, and `refs` says so.
"""

from __future__ import annotations

import argparse
import json
import math
import re
import sys
import time
from pathlib import Path
from typing import Any, NamedTuple

from check import leveled, loudness
from common import GLIMPSE_ENCODER, duration, run, subtitles_path, tool
from cut import esc, even, ts
from edit import CLIP, TAGGED, Refusal, framing, source
from explainer import wrap2
from narrate import prepared
from sheet import labeled_grid

FPS = 24
W, H = 1080, 1920
SECS = (1.5, 8.0)
LENGTH = (10.0, 90.0)
# The shot counts of the format, from a 15 s film to a 65 s one; outside them `check` warns
SHOT_COUNT = (5, 16)
MOST_STILLS = 1
MOST_PEOPLE = 4
LINE_LEAD = 0.2
LINE_ROOM = 0.4
LINE_HOLD = 0.3
CARD_SECS = 2.0
TITLE_AFTER = 0.6
FADE_OUT = 1.5
SOUND_FADE_IN = 0.3
# The fade over a score's first sound where it plays from its start
SCORE_ENTRY = 0.05
SLOWEST = 1.15
SUPERSAMPLE = 1.15
MOVES = ("push", "pull", "drift", "none")
DEFAULT_MOVES = ("push", "drift", "pull", "drift")
AMBIENCES = ("rain", "room", "none")
ALIGNS = ("end", "start")
SHOT_ID = re.compile(r"s\d{2}")
PERSON_ID = re.compile(r"[a-z][a-z0-9-]*")
SERIF = "IM FELL English"
VOICE_LUFS = -20.0
FILM_LUFS = -15.0
MUSIC_DB = -14.0
DUCK_DB = -6.0
DUCK_PAD = 0.25
RAMP = 0.3
DARK = 20
REF_INSET = 0.015
# A gutter of the cast sheet: a line whose middle 60% spreads by less than this (0 to 255), and the share of a
# cell's even width a run of picture lines must reach to be a cell
GUTTER_SPREAD = 2.5
# The sheet is read at about this many pixels on its long side, every pixel taken as it is
GUTTER_READ = 1000
GUTTER_SPAN = (0.2, 0.8)
CELL_SHARE = 0.5
# A border: lines flat to within these (spread and drift of the mean, 0 to 255), black or white beyond
# `BAND_SHADES`, at least `BAND_DEPTH` of the side deep, then a step of `BAND_STEP` into the picture
BORDER_READ = (180, 320)
FLAT_SPREAD = 3.0
FLAT_DRIFT = 4.0
BAND_SHADES = (20, 235)
BAND_DEPTH = 0.0125
BAND_STEP = 10.0
SHEET_TILE = (270, 480)
# x264's fast preset: medium took a quarter longer for the same size, which the grain and the rate cap set
FULL_ENCODER = [
    "-c:v",
    "libx264",
    "-preset",
    "fast",
    "-crf",
    "19",
    "-maxrate",
    "10M",
    "-bufsize",
    "20M",
    "-pix_fmt",
    "yuv420p",
]
# A clip's camera travel: the zoom a push or pull adds, and how far a drift moves the center, as a fraction of the width
ZOOM_TRAVEL = 0.035
DRIFT_TRAVEL = 0.012
STILL_FACTOR = 2.5
# The noise each ambience is made of, as an FFmpeg graph from `{d}` seconds and two seeds to one stereo output
AMBIENCE_GRAPHS = {
    "rain": (
        "anoisesrc=d={d}:c=pink:seed={a},highpass=f=450,lowpass=f=6500,volume=-18dB[{o}hl];"
        "anoisesrc=d={d}:c=pink:seed={b},highpass=f=450,lowpass=f=6500,volume=-18dB[{o}hr];"
        "anoisesrc=d={d}:c=velvet:density=0.0004:seed={b},lowpass=f=2600,highpass=f=300,volume=-2dB[{o}dl];"
        "anoisesrc=d={d}:c=velvet:density=0.0004:seed={a},lowpass=f=2600,highpass=f=300,volume=-2dB[{o}dr];"
        "[{o}hl][{o}dl]amix=inputs=2:normalize=0[{o}l];[{o}hr][{o}dr]amix=inputs=2:normalize=0[{o}r];"
        "[{o}l][{o}r]join=inputs=2:channel_layout=stereo"
    ),
    "room": (
        "anoisesrc=d={d}:c=brown:seed={a},lowpass=f=300,highpass=f=35,volume=-28dB[{o}l];"
        "anoisesrc=d={d}:c=brown:seed={b},lowpass=f=300,highpass=f=35,volume=-28dB[{o}r];"
        "[{o}l][{o}r]join=inputs=2:channel_layout=stereo"
    ),
}
VOICE_CHAIN = "highpass=f=90,acompressor=threshold=-24dB:ratio=2.5:attack=8:release=120"
ROOM = "aecho=1:0.9:17|29|43|61:0.20|0.14|0.09|0.05"

Plan = dict[str, Any]


class Shot(NamedTuple):
    """One shot as the film plays it: its first frame and how many it plays, counted from the film's start.

    `planned` is the seconds the plan gave it, `take` its line's take in
    seconds (0 without a line or before the take exists), and `card` the
    first frame of the card before it, where it has one.
    """

    id: str
    first: int
    frames: int
    planned: float
    take: float
    card: int | None


class Timeline(NamedTuple):
    """The film's shots in order, its length in frames, and a sentence for each shot a line lengthened."""

    shots: list[Shot]
    frames: int
    lengthened: list[str]


class Tier(NamedTuple):
    """A render's file name, size, the size its camera moves are drawn at, and its encoder."""

    name: str
    width: int
    height: int
    supersample: float
    encoder: list[str]


FULL = Tier("video.mp4", W, H, SUPERSAMPLE, FULL_ENCODER)
PREVIEW = Tier("preview.mp4", W // 2, H // 2, 1.0, GLIMPSE_ENCODER)


def seconds(frames: int) -> float:
    """A count of frames as seconds."""
    return frames / FPS


def frames_of(secs: float) -> int:
    """Seconds as whole frames, rounded up, so a shot never plays shorter than asked."""
    return math.ceil(secs * FPS - 1e-6)


def load_plan(folder: Path) -> Plan:
    """The run folder's plan; the script ends, saying why, where there is none or it is not a JSON object."""
    path = folder / "plan.json"
    if not path.is_file():
        sys.exit(f"{path} is not there: a run folder holds its plan as plan.json.")
    try:
        plan = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        sys.exit(f"{path} is not JSON: {error}")
    if not isinstance(plan, dict):
        sys.exit(f"{path} is not a JSON object.")
    return plan


def number(value: Any) -> bool:
    """Whether a plan's value is a number (a JSON `true` is not one)."""
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def text(value: Any) -> bool:
    """Whether a plan's value is a line of text with something in it."""
    return isinstance(value, str) and bool(value.strip())


def people_problems(plan: Plan) -> list[str]:
    """What is wrong with the plan's people and its cast sheet, a sentence each."""
    found = []
    people = plan.get("people", [])
    if not isinstance(people, list):
        return ["`people` is a list of the film's people."]
    if len(people) > MOST_PEOPLE:
        found.append(
            f"The plan has {len(people)} people; a mini film has at most {MOST_PEOPLE}."
        )
    ids = [person.get("id") if isinstance(person, dict) else None for person in people]
    for index, person_id in enumerate(ids, 1):
        if not isinstance(person_id, str) or not PERSON_ID.fullmatch(person_id):
            found.append(
                f"Person {index} has the id {person_id!r}; an id is lowercase letters, digits, and dashes, starting with a letter."
            )
        elif ids.index(person_id) != index - 1:
            found.append(f"The id {person_id} names two people.")
    sheet = plan.get("cast_sheet")
    if sheet is None:
        return found
    if not isinstance(sheet, dict):
        return [*found, "`cast_sheet` is an object with cols, rows, and order."]
    cols, rows, order = sheet.get("cols"), sheet.get("rows"), sheet.get("order", [])
    if not all(
        isinstance(n, int) and not isinstance(n, bool) and n > 0 for n in (cols, rows)
    ):
        found.append("The cast sheet's cols and rows are whole numbers above 0.")
    elif not isinstance(order, list) or len(order) > cols * rows:
        found.append(
            f"The cast sheet's order names more faces than its {cols}x{rows} grid holds."
        )
    for name in order if isinstance(order, list) else []:
        if name not in ids:
            found.append(
                f"The cast sheet's order names {name!r}, who is not one of the people."
            )
    return found


def music_problems(plan: Plan) -> list[str]:
    """What is wrong with the plan's music, a sentence each."""
    music = plan.get("music")
    if music is None:
        return []
    if not isinstance(music, dict) or not text(music.get("file")):
        return ['`music` names its file: {"file": "music/score.wav"}.']
    found = []
    if music.get("align", "end") not in ALIGNS:
        found.append(
            f"The music's align is {music.get('align')!r}; it is end or start."
        )
    if not number(music.get("gain_db", MUSIC_DB)):
        found.append("The music's gain_db is a number of decibels, such as -14.")
    return found


def shot_problems(plan: Plan) -> list[str]:
    """What is wrong with the plan's shots, a sentence each."""
    shots = plan.get("shots")
    if not isinstance(shots, list) or not shots:
        return ["The plan has no shots."]
    people = {
        person.get("id")
        for person in plan.get("people", [])
        if isinstance(person, dict)
    }
    found = []
    seen: set[str] = set()
    for index, shot in enumerate(shots, 1):
        if not isinstance(shot, dict):
            found.append(f"Shot {index} is not an object.")
            continue
        name = shot.get("id")
        if not isinstance(name, str) or not SHOT_ID.fullmatch(name):
            found.append(
                f"Shot {index} has the id {name!r}; a shot's id is s and two digits, such as s01."
            )
            name = f"{index}"
        elif name in seen:
            found.append(f"The id {name} names two shots.")
        seen.add(name)
        secs = shot.get("secs")
        if not number(secs):
            found.append(f"Shot {name} has no secs: the seconds it plays.")
        elif not SECS[0] <= secs <= SECS[1]:
            found.append(
                f"Shot {name} is {secs:g} s; a shot is {SECS[0]:g} to {SECS[1]:g} s."
            )
        if not isinstance(shot.get("still", False), bool):
            found.append(f"Shot {name}'s still is true or false.")
        if shot.get("move", "push") not in MOVES:
            found.append(
                f"Shot {name}'s move is {shot.get('move')!r}; it is one of {', '.join(MOVES)}."
            )
        if shot.get("amb", "none") not in AMBIENCES:
            found.append(
                f"Shot {name}'s amb is {shot.get('amb')!r}; it is one of {', '.join(AMBIENCES)}."
            )
        for person in (
            shot.get("cast", []) if isinstance(shot.get("cast", []), list) else [None]
        ):
            if person not in people:
                found.append(
                    f"Shot {name}'s cast names {person!r}, who is not one of the people."
                )
        line = shot.get("line")
        if line is not None:
            if not isinstance(line, dict) or not text(line.get("text")):
                found.append(f"Shot {name}'s line has no text.")
            elif line.get("who") not in people:
                found.append(
                    f"Shot {name}'s line is spoken by {line.get('who')!r}, who is not one of the people."
                )
        if "card" in shot and not text(shot["card"]):
            found.append(f"Shot {name}'s card has no words.")
        if index == 1 and "card" in shot:
            found.append(
                f"Shot {name} has a card, and a film opens on its first picture, never on a card's black: move the card to a later shot."
            )
        if shot.get("title") and index != len(shots):
            found.append(f"Shot {name} carries the title; only the last shot does.")
    if any(isinstance(shot, dict) and shot.get("title") for shot in shots) and not text(
        plan.get("title")
    ):
        found.append("The last shot carries the title, and the plan has no title.")
    return found


def motion_problems(plan: Plan) -> list[str]:
    """Why the plan's film would not move, as one sentence that names the shots to make clips of, or nothing.

    Every shot but `MOST_STILLS` is a clip. The still kept is the last
    shot where it is a still, else the last still, so the sentence names
    the others; `asked_for_stills` set true lifts the rule.
    """
    asked = plan.get("asked_for_stills", False)
    if not isinstance(asked, bool):
        return ["The plan's asked_for_stills is true or false."]
    shots = [shot for shot in plan["shots"] if isinstance(shot, dict)]
    stills = [shot["id"] for shot in shots if shot.get("still")]
    if asked or len(stills) <= MOST_STILLS:
        return []
    kept = shots[-1]["id"] if shots[-1].get("still") else stills[-1]
    to_clip = [name for name in stills if name != kept]
    return [
        f"{len(stills)} of the {len(shots)} shots are stills, and a mini film moves: every shot but one, "
        f"the last picture, is a clip made from its still. Make the clips of {', '.join(to_clip)} in one step, each "
        "from its still, and set their still to false. A film of stills is made only where the person asked "
        'for one, with "asked_for_stills": true in the plan.'
    ]


def warnings(plan: Plan) -> list[str]:
    """What is outside the format but still builds, a sentence each: a shot count outside `SHOT_COUNT`."""
    count = len(plan["shots"])
    if SHOT_COUNT[0] <= count <= SHOT_COUNT[1]:
        return []
    return [
        f"The film has {count} shots; a mini film has {SHOT_COUNT[0]} to {SHOT_COUNT[1]}: "
        "5 or 6 for about 15 s, 9 to 11 for about 30 s, 12 to 16 for a minute."
    ]


def problems(plan: Plan, takes: dict[str, float]) -> list[str]:
    """Everything wrong with a plan, a sentence each; nothing where it can be built once its files are there.

    `takes` is the length of each line's take by shot id, so the film's
    length is checked as it will play, each shot lengthened for its line.
    """
    found = people_problems(plan) + music_problems(plan) + shot_problems(plan)
    if plan.get("mark") is not None and not text(plan.get("mark")):
        found.append("The mark is a line of text, or left out.")
    if found:
        return found
    found = motion_problems(plan)
    total = seconds(timeline(plan, takes).frames)
    if not LENGTH[0] <= total <= LENGTH[1]:
        found.append(
            f"The film is {total:.1f} s with its cards; a mini film is {LENGTH[0]:g} to {LENGTH[1]:g} s."
        )
    return found


def timeline(plan: Plan, takes: dict[str, float]) -> Timeline:
    """Where each shot and card falls, in frames, each shot with a line held for its take plus `LINE_ROOM`."""
    shots, lengthened, at = [], [], 0
    for shot in plan["shots"]:
        card = None
        if shot.get("card"):
            card, at = at, at + frames_of(CARD_SECS)
        planned = float(shot["secs"])
        take = takes.get(shot["id"], 0.0) if shot.get("line") else 0.0
        count = frames_of(planned)
        if take and take + LINE_ROOM > seconds(count):
            count = frames_of(take + LINE_ROOM)
            lengthened.append(
                f"{shot['id']} plays {seconds(count):.2f} s, not {planned:g}, to hold its line's {take:.2f} s take."
            )
        shots.append(Shot(shot["id"], at, count, planned, take, card))
        at += count
    return Timeline(shots, at, lengthened)


def source_of(folder: Path, shot: dict[str, Any]) -> Path:
    """The file a shot plays: its still, or its clip."""
    if shot.get("still"):
        return folder / "shots" / f"{shot['id']}.png"
    return folder / "clips" / f"{shot['id']}.mp4"


def take_of(folder: Path, shot_id: str) -> Path:
    """Where a shot's line's take is kept."""
    return folder / "vo" / f"{shot_id}.wav"


def missing(plan: Plan, folder: Path) -> list[str]:
    """The files the plan needs that are not in the run folder, relative to it."""
    need = []
    for shot in plan["shots"]:
        need.append(source_of(folder, shot))
        if shot.get("line"):
            need.append(take_of(folder, shot["id"]))
    if plan.get("music"):
        need.append(folder / plan["music"]["file"])
    return [
        str(path.relative_to(folder) if path.is_relative_to(folder) else path)
        for path in need
        if not path.is_file()
    ]


def prepared_takes(plan: Plan, folder: Path) -> dict[str, Path]:
    """Each line's take that is there, trimmed of its silence and at 48 kHz mono, by shot id (`narrate.prepared`)."""
    cache = folder / "out" / "work" / "takes"
    found = {}
    for shot in plan.get("shots", []):
        if (
            isinstance(shot, dict)
            and shot.get("line")
            and isinstance(shot.get("id"), str)
        ):
            path = take_of(folder, shot["id"])
            if path.is_file():
                cache.mkdir(parents=True, exist_ok=True)
                found[shot["id"]] = prepared(path, cache)
    return found


def checked(folder: Path) -> tuple[Plan, dict[str, Path], dict[str, float]]:
    """A run's plan, its prepared takes, and their lengths; the script ends with the plan's problems where it has any."""
    plan = load_plan(folder)
    shots = plan.get("shots")
    takes = prepared_takes(plan, folder) if isinstance(shots, list) else {}
    lengths = {name: duration(path) for name, path in takes.items()}
    found = problems(plan, lengths)
    if found:
        print("\n".join(found))
        sys.exit(1)
    return plan, takes, lengths


def cmd_check(a: argparse.Namespace) -> None:
    """Print the plan's problems, or its timeline, what a line lengthened, and the files still missing."""
    folder = Path(a.run)
    plan, _, lengths = checked(folder)
    line = timeline(plan, lengths)
    print(f"{'shot':<6}{'at':>7}{'secs':>7}  line")
    for shot, planned in zip(line.shots, plan["shots"]):
        if shot.card is not None:
            print(
                f"{'card':<6}{seconds(shot.card):>7.2f}{CARD_SECS:>7.2f}  ({planned['card']})"
            )
        said = ""
        if planned.get("line"):
            take = f"take {shot.take:.2f} s" if shot.take else "no take yet"
            said = f"{planned['line']['who']}: {planned['line']['text']}  ({take})"
        print(
            f"{shot.id:<6}{seconds(shot.first):>7.2f}{seconds(shot.frames):>7.2f}  {said}"
        )
    cards = sum(shot.card is not None for shot in line.shots)
    print(
        f"{seconds(line.frames):.2f} s, {len(line.shots)} shots, {cards} card{'' if cards == 1 else 's'}"
    )
    for sentence in line.lengthened + warnings(plan):
        print(sentence)
    gone = missing(plan, folder)
    print(f"missing: {', '.join(gone)}" if gone else "every file is there")


def cmd_refs(a: argparse.Namespace) -> None:
    """Cut the cast sheet into one picture per person, by the plan's grid."""
    from PIL import Image

    folder = Path(a.run)
    plan = load_plan(folder)
    found = people_problems(plan)
    sheet = plan.get("cast_sheet")
    if not found and not sheet:
        found = ['The plan has no cast_sheet: {"cols": 2, "rows": 2, "order": [...]}.']
    if found:
        print("\n".join(found))
        sys.exit(1)
    cast = folder / "refs" / "cast.png"
    if not cast.is_file():
        sys.exit(f"{cast} is not there: the cast sheet is made first, then cut.")
    with Image.open(cast) as picture:
        whole = picture.convert("RGB")
    written, found_cells = cut_refs(
        whole, sheet["cols"], sheet["rows"], sheet["order"], folder / "refs"
    )
    print(
        "the cells found by their gutters"
        if found_cells
        else "no gutters found between the cells: the sheet is divided evenly; look at each piece for its neighbor's edge"
    )
    for path in written:
        print(path)


def cells(gray: Any, count: int, across: bool) -> list[tuple[int, int]] | None:
    """The spans of a grid picture's `count` cells along one axis, found by its gutters, or nothing where they cannot be.

    Each line across the axis (a column where `across`, else a row) is a
    gutter where its middle (`GUTTER_SPAN` of the other side) is flat, its
    pixels spreading by less than `GUTTER_SPREAD`; the runs of lines between
    gutters are pictures. The `count` widest runs are the cells, which
    leaves out a margin around the grid, a paper edge or a table, narrower
    than any cell. Nothing where fewer runs than `count` are found, or one
    is under `CELL_SHARE` of an even cell: cells drawn touching, or a cell
    whose plain backdrop reads as a gutter.
    """
    from PIL import ImageStat

    width, height = gray.size
    lines, side = (width, height) if across else (height, width)
    low, high = round(side * GUTTER_SPAN[0]), round(side * GUTTER_SPAN[1])

    def flat(index: int) -> bool:
        box = (index, low, index + 1, high) if across else (low, index, high, index + 1)
        return ImageStat.Stat(gray.crop(box)).stddev[0] < GUTTER_SPREAD

    runs, start = [], None
    for index in range(lines + 1):
        if index < lines and not flat(index):
            start = index if start is None else start
        elif start is not None:
            runs.append((start, index))
            start = None
    widest = sorted(sorted(runs, key=lambda run: run[1] - run[0])[-count:])
    if len(widest) < count or any(
        end - begin < lines / count * CELL_SHARE for begin, end in widest
    ):
        return None
    return widest


def cut_refs(
    whole: Any, cols: int, rows: int, order: list[str], out: Path
) -> tuple[list[Path], bool]:
    """Save each cell of a grid picture, row by row, as `out/NAME.png` for the names in `order`, each inset by `REF_INSET`.

    The cells are those `cells` finds on each axis, else an even division
    of the picture; the second value says whether they were found.
    """
    width, height = whole.size
    step = max(1, max(width, height) // GUTTER_READ)
    gray = whole.convert("L").resize((width // step, height // step), resample=0)
    spans = [cells(gray, cols, True), cells(gray, rows, False)]
    found = all(span is not None for span in spans)
    if found:
        xs = [(begin * step, end * step) for begin, end in spans[0] or []]
        ys = [(begin * step, end * step) for begin, end in spans[1] or []]
    else:
        xs = [(width * col / cols, width * (col + 1) / cols) for col in range(cols)]
        ys = [(height * row / rows, height * (row + 1) / rows) for row in range(rows)]
    written = []
    for index, name in enumerate(order):
        row, col = divmod(index, cols)
        (left, right), (top, bottom) = xs[col], ys[row]
        dx, dy = (right - left) * REF_INSET, (bottom - top) * REF_INSET
        box = (round(left + dx), round(top + dy), round(right - dx), round(bottom - dy))
        path = out / f"{name}.png"
        whole.crop(box).save(path)
        written.append(path)
    return written, found


def flat_depth(gray: Any, side: str) -> int:
    """How many lines of a grayscale picture, from one side in, are one flat black or white shade that ends in a step.

    A line is flat where its pixels spread by less than `FLAT_SPREAD` and
    its mean stays within `FLAT_DRIFT` of the edge's. The band counts only
    where the line after it steps away by `BAND_STEP` or more, in its mean
    or its spread, as the picture inside a letterbox does: a sky that
    darkens smoothly to black at the edge goes on past its flat lines
    without a step, and is not a band.
    """
    from PIL import ImageStat

    width, height = gray.size
    lines = height if side in ("top", "bottom") else width
    boxes = {
        "top": lambda i: (0, i, width, i + 1),
        "bottom": lambda i: (0, height - 1 - i, width, height - i),
        "left": lambda i: (i, 0, i + 1, height),
        "right": lambda i: (width - 1 - i, 0, width - i, height),
    }

    def line(index: int) -> Any:
        return ImageStat.Stat(gray.crop(boxes[side](index)))

    shade = line(0).mean[0]
    if line(0).stddev[0] >= FLAT_SPREAD or BAND_SHADES[0] <= shade <= BAND_SHADES[1]:
        return 0
    depth = 0
    while depth < lines:
        stat = line(depth)
        if stat.stddev[0] >= FLAT_SPREAD or abs(stat.mean[0] - shade) >= FLAT_DRIFT:
            break
        depth += 1
    if depth < lines:
        after = line(depth)
        if abs(after.mean[0] - shade) < BAND_STEP and after.stddev[0] < BAND_STEP:
            return 0
    return depth


def border(path: Path) -> str | None:
    """How a still is bordered, as a few words, or nothing where it is full-bleed.

    The picture is read in gray at `BORDER_READ`, every pixel taken as it is
    rather than averaged, so a band keeps its flatness and a dark picture
    its texture. A band is flagged `BAND_DEPTH` of its side or deeper.
    """
    from PIL import Image

    with Image.open(path) as picture:
        gray = picture.convert("L").resize(BORDER_READ, Image.Resampling.NEAREST)
    for side in ("top", "bottom", "left", "right"):
        depth = flat_depth(gray, side)
        whole = gray.size[1] if side in ("top", "bottom") else gray.size[0]
        if depth >= whole:
            return "flat all over"
        if depth >= math.ceil(whole * BAND_DEPTH):
            return f"a flat band along the {side}, {depth / whole:.0%} deep"
    return None


def cmd_stills(a: argparse.Namespace) -> None:
    """Name the bordered and missing stills and write a labeled sheet of those there."""
    folder = Path(a.run)
    plan = load_plan(folder)
    found = shot_problems(plan)
    if found:
        print("\n".join(found))
        sys.exit(1)
    frames, flagged = [], 0
    for shot in plan["shots"]:
        path = folder / "shots" / f"{shot['id']}.png"
        if not path.is_file():
            print(f"{shot['id']}: no still")
            continue
        bordered = border(path)
        flagged += bordered is not None
        print(
            f"{shot['id']}: {bordered}; make it again full-bleed"
            if bordered
            else f"{shot['id']}: ok"
        )
        frames.append((str(path), 0.0, shot["id"] + (" border" if bordered else "")))
    if frames:
        out = folder / "out"
        out.mkdir(parents=True, exist_ok=True)
        print(f"sheet: {labeled_grid(frames, out / 'stills.jpg', *SHEET_TILE)}")
    if flagged:
        sys.exit(1)


def eased(count: int) -> str:
    """The expression of a move's progress at input frame `in`, 0 to 1 over `count` frames: eased in and out, never at rest mid-way."""
    p = f"(in/{max(1, count - 1)})"
    return f"(0.75*(0.5-0.5*cos(PI*{p}))+0.25*{p})"


def camera(move: str, still: bool, count: int, side: int) -> str:
    """The `perspective` filter that moves the camera over a shot of `count` frames, or nothing for `none`.

    The filter takes a rectangle of the source to the whole frame: a
    window `1/z` of the source's size around the center `cx`, both
    expressions of the frame number. `side` is 1 or -1, the way a drift
    goes. A drift's zoom leaves the window room to travel without reaching
    the source's edge.
    """
    if move == "none":
        return ""
    factor = STILL_FACTOR if still else 1.0
    zoom, drift, e = ZOOM_TRAVEL * factor, DRIFT_TRAVEL * factor, eased(count)
    cx = "0.5"
    if move == "push":
        z = f"(1+{zoom:g}*{e})"
    elif move == "pull":
        z = f"(1+{zoom:g}*(1-{e}))"
    else:
        z = f"{1 / (1 - 2 * drift) + 0.004:.4f}"
        cx = f"(0.5+{side * drift:g}*(2*{e}-1))"
    left, right = f"W*({cx}-0.5/{z})", f"W*({cx}+0.5/{z})"
    top, bottom = f"H*(0.5-0.5/{z})", f"H*(0.5+0.5/{z})"
    return (
        f"perspective=x0={left}:y0={top}:x1={right}:y1={top}:x2={left}:y2={bottom}:x3={right}:y3={bottom}"
        ":interpolation=linear:eval=frame"
    )


def shot_chain(
    index: int, shot: Shot, planned: dict[str, Any], path: Path, tier: Tier, order: int
) -> str:
    """The graph that makes one shot's frames from input `index`, ending in `[p{order}]` at the tier's size.

    Raises:
        SystemExit: The file is not a picture FFmpeg can read.
    """
    try:
        found = source(str(path))
    except Refusal as refusal:
        sys.exit(str(refusal))
    if found is None:
        sys.exit(f"{path} is not there.")
    big = (even(tier.width * tier.supersample), even(tier.height * tier.supersample))
    fill = ",".join(framing(*big, {**CLIP, "frame": "fill"}, found.matrix))
    still = bool(planned.get("still"))
    move = planned.get("move") or DEFAULT_MOVES[order % len(DEFAULT_MOVES)]
    moved = camera(move, still, shot.frames, 1 if order % 4 < 2 else -1)
    count = shot.frames
    if found.kind == "picture":
        steps = [fill, f"loop=loop={count - 1}:size=1"]
    else:
        slower = min(SLOWEST, max(1.0, seconds(count) / found.length))
        steps = [
            f"setpts={slower:.5f}*PTS",
            f"fps={FPS}",
            fill,
            f"tpad=stop_mode=clone:stop={count}",
        ]
    steps += [f"trim=end_frame={count}", f"settb=1/{FPS}", "setpts=N"]
    steps += [moved] if moved else []
    steps += [f"scale={tier.width}:{tier.height}", "setsar=1"]
    return f"[{index}:v]{','.join(steps)}[p{order}]"


def card_chain(order: int, tier: Tier) -> str:
    """The graph of a card's black, ending in `[c{order}]`."""
    return (
        f"color=c=black:s={tier.width}x{tier.height}:r={FPS},format=yuv420p,"
        f"trim=end_frame={frames_of(CARD_SECS)},settb=1/{FPS},setpts=N,setsar=1[c{order}]"
    )


def film_look(width: int, height: int) -> str:
    """The film look as a chain from `[cut]` to `[look]`, in Rec. 709 at limited range throughout.

    RGB here is packed (`rgb24`), never planar: FFmpeg 8's conversion from
    `yuv420p` to `gbrp` leaves the columns past the last multiple of 16
    unwritten on the image's processors, which at 1080 wide is a band of 8
    at the right edge that the tone then lifts to a flat color.

    - Tone, in RGB (`curves`): each channel's black lifted to about 5%, its
      white rolled off below full, red's highlights kept higher and blue's
      pulled down, so the light is warm and the shadows soft.
    - Color drained by 14% (`eq`).
    - Halation: the brightest parts, found on a copy a quarter the size,
      blurred, tinted orange, and screened back over the picture (`blend`,
      its color planes added around their middle).
    - A vignette.
    - Grain: a plate of moving noise, drawn at half the size so a grain is
      larger than a pixel, laid over the picture by `grainmerge`, then let
      through by a mask of the picture's inverted brightness
      (`maskedmerge`), so shadows take nearly all of it and highlights
      about two fifths.

    Each step was timed at 1080x1920: the whole look runs at about 43
    frames a second on four cores, the halation the dearest, done small.
    """
    quarter = f"{even(width / 4)}:{even(height / 4)}"
    half = f"{even(width / 2)}x{even(height / 2)}"
    to_rgb = "scale=in_color_matrix=bt709:in_range=tv,format=rgb24"
    to_yuv = "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p"
    return (
        f"[cut]{to_rgb},"
        "curves=r='0/0.05 0.25/0.27 0.75/0.79 1/0.97':g='0/0.045 0.25/0.255 0.75/0.765 1/0.95'"
        ":b='0/0.055 0.25/0.25 0.75/0.73 1/0.9',"
        f"{to_yuv},eq=saturation=0.86,split[base][bright];"
        f"[bright]scale={quarter},lutyuv=y='clip((val-185)*3.5,0,255)':u=128:v=128,"
        f"gblur=sigma={9 * width / W:.1f},{to_rgb},colorchannelmixer=rr=1:gg=0.55:bb=0.25,{to_yuv},"
        f"scale={width}:{height}[glow];"
        "[base][glow]blend=c0_mode=screen:c1_mode=grainmerge:c2_mode=grainmerge:all_opacity=0.45,"
        "vignette=angle=0.55,split=3[clean][toned][shade];"
        f"color=c=gray:s={half}:r={FPS},format=yuv420p,lutyuv=y=128:u=128:v=128,noise=c0s=12:c0f=t,"
        f"scale={width}:{height}[plate];"
        "[toned][plate]blend=all_mode=grainmerge:shortest=1[grained];"
        "[shade]lutyuv=y='255-0.65*val':u=0:v=0[mask];"
        "[clean][grained][mask]maskedmerge[look]"
    )


def ass_header() -> str:
    """The subtitle file's header: a 1080x1920 canvas, which libass scales to the tier, and the four styles.

    Every style is white IM FELL English with no outline, centered on its
    `\\pos`: `Line` for a spoken line, `Card` its italic, `Title` smaller
    and spaced 14 px, `Mark` smallest, spaced 8 px, and two thirds opaque.
    """
    fields = "&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000"
    return f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Line,{SERIF},54,{fields},0,0,0,0,100,100,0,0,1,0,0,5,0,0,0,1
Style: Card,{SERIF},54,{fields},0,-1,0,0,100,100,0,0,1,0,0,5,0,0,0,1
Style: Title,{SERIF},46,{fields},0,0,0,0,100,100,14,0,1,0,0,5,0,0,0,1
Style: Mark,{SERIF},24,&H55FFFFFF,&H55FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,8,0,1,0,0,5,0,0,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""


def soft(
    style: str,
    start: float,
    end: float,
    y: int,
    words: str,
    fade: tuple[int, int],
    shade: str = "50",
) -> list[str]:
    """Two events that show `words` centered at height `y` with a soft shadow: a blurred black copy under the white.

    libass blurs a glyph's fill where it has no outline, so the copy is the
    shadow, 3 px lower; `shade` is its alpha (00 opaque, FF clear).
    """
    timing = f"{ts(start)},{ts(end)},{style},,0,0,0,"
    fading = f"\\fad({fade[0]},{fade[1]})"
    return [
        f"Dialogue: 0,{timing},{{\\pos({W // 2},{y + 3}){fading}\\1c&H000000&\\1a&H{shade}&\\blur7}}{words}",
        f"Dialogue: 1,{timing},{{\\pos({W // 2},{y}){fading}}}{words}",
    ]


def build_ass(plan: Plan, line: Timeline) -> str:
    """The film's subtitle file: each line, each card, the title, and the mark, at their times on the timeline."""
    events = []
    total = seconds(line.frames)
    for shot, planned in zip(line.shots, plan["shots"]):
        if shot.card is not None:
            start = seconds(shot.card)
            events += soft(
                "Card",
                start + 0.25,
                start + CARD_SECS - 0.2,
                H // 2,
                esc(planned["card"]),
                (350, 300),
            )
        begins, ends = seconds(shot.first), seconds(shot.first + shot.frames)
        if planned.get("line"):
            spoken = begins + LINE_LEAD
            until = min(ends, spoken + shot.take + LINE_HOLD) if shot.take else ends
            words = wrap2(esc(planned["line"]["text"]), 30)
            events += soft(
                "Line", spoken - 0.05, until, round(H * 0.78), words, (80, 120)
            )
        if planned.get("title"):
            events += soft(
                "Title",
                begins + TITLE_AFTER,
                total,
                H // 2,
                esc(plan["title"]),
                (600, 0),
            )
    if plan.get("mark"):
        events += soft(
            "Mark", 0, total, round(H * 0.94), esc(plan["mark"]), (0, 0), "90"
        )
    return ass_header() + "\n".join(events) + "\n"


def window(start: float, end: float, ramp: float = RAMP) -> str:
    """An expression of `t` that is 1 between two seconds and 0 outside, ramping over `ramp` across each edge.

    Each ramp crosses one half at its edge, so two windows that meet sum to
    1 through the meeting: a sound crosses a cut without a dip.
    """
    return f"clip(min((t-{start:.3f})/{ramp}+0.5,({end:.3f}-t)/{ramp}+0.5),0,1)"


def ambience_graph(
    kind: str, spans: list[tuple[float, float]], total: float, label: str
) -> str:
    """The graph of one ambience under its shots' spans, `total` seconds long, ending in `[label]`."""
    seed = AMBIENCES.index(kind) * 10 + 7
    noise = AMBIENCE_GRAPHS[kind].format(d=f"{total:.3f}", a=seed, b=seed + 1, o=label)
    gate = "+".join(window(start, end) for start, end in spans)
    return f"{noise},volume='{gate}':eval=frame[{label}]"


def music_graph(
    index: int, path: Path, plan: Plan, line: Timeline, total: float
) -> str:
    """The score from input `index` laid, set to its gain, and ducked under the lines, as `[music]`.

    The score stays at `gain_db` between lines; under one it dips by
    `DUCK_DB` (`window`), from `DUCK_PAD` before the line to `DUCK_PAD`
    after it. Where it starts is faded in before it is laid: over 1 s where
    a longer score loses its start, and over `SCORE_ENTRY` where it plays
    from its first sample, since a generated piece can open on a click.
    """
    music = plan["music"]
    length = duration(path)
    offset = delay = 0.0
    if music.get("align", "end") == "end":
        offset, delay = max(0.0, length - total), max(0.0, total - length)
    steps = [
        "aresample=48000",
        "aformat=channel_layouts=stereo",
        f"atrim=start={offset:.3f}",
        "asetpts=PTS-STARTPTS",
        f"afade=t=in:d={1 if offset else SCORE_ENTRY}",
        f"adelay={round(delay * 1000)}:all=1",
        f"volume={float(music.get('gain_db', MUSIC_DB)):g}dB",
    ]
    lines = [
        window(
            seconds(shot.first) + LINE_LEAD - DUCK_PAD,
            seconds(shot.first) + LINE_LEAD + shot.take + DUCK_PAD,
        )
        for shot in line.shots
        if shot.take
    ]
    if lines:
        dip = 1 - 10 ** (DUCK_DB / 20)
        steps.append(f"volume='1-{dip:.4f}*min(1,{'+'.join(lines)})':eval=frame")
    steps += ["apad", f"atrim=end={total:.3f}"]
    return f"[{index}:a]{','.join(steps)}[music]"


def mix_sound(
    plan: Plan, folder: Path, line: Timeline, takes: dict[str, Path], out: Path
) -> float | None:
    """Mix the voices, the score, and the ambience to `out`, a float WAV of the film's length, and return its LUFS.

    The takes are inputs in shot order, the score after them; the
    ambience is made inside the graph.
    """
    total = seconds(line.frames)
    inputs, chains, voices = [], [], []
    for shot in line.shots:
        if shot.id not in takes:
            continue
        index = len(inputs) // 2
        inputs += ["-i", str(takes[shot.id])]
        measured = loudness(takes[shot.id])
        gain = 0.0 if measured is None else max(-20.0, min(20.0, VOICE_LUFS - measured))
        start = round((seconds(shot.first) + LINE_LEAD) * 1000)
        chains.append(
            f"[{index}:a]volume={gain:.2f}dB,{VOICE_CHAIN},adelay={start}:all=1[t{index}]"
        )
        voices.append(f"[t{index}]")
    if voices:
        chains.append(
            f"{''.join(voices)}amix=inputs={len(voices)}:normalize=0:duration=longest,{ROOM},"
            f"apad,atrim=end={total:.3f},pan=stereo|c0=c0|c1=c0[voice]"
        )
    else:
        chains.append(f"anullsrc=r=48000:cl=stereo,atrim=end={total:.3f}[voice]")
    beds = ["[voice]"]
    if plan.get("music"):
        chains.append(
            music_graph(
                len(inputs) // 2, folder / plan["music"]["file"], plan, line, total
            )
        )
        inputs += ["-i", str(folder / plan["music"]["file"])]
        beds.append("[music]")
    for kind in ("rain", "room"):
        spans = [
            (seconds(shot.first), seconds(shot.first + shot.frames))
            for shot, planned in zip(line.shots, plan["shots"])
            if planned.get("amb") == kind
        ]
        if spans:
            chains.append(ambience_graph(kind, spans, total, kind))
            beds.append(f"[{kind}]")
    chains.append(
        f"{''.join(beds)}amix=inputs={len(beds)}:normalize=0:duration=first,"
        f"afade=t=in:d={SOUND_FADE_IN},afade=t=out:st={total - FADE_OUT:.3f}:d={FADE_OUT}[mix]"
    )
    run(
        [
            tool("ffmpeg"),
            "-y",
            "-v",
            "error",
            *inputs,
            "-filter_complex",
            ";".join(chains),
            "-map",
            "[mix]",
            "-ar",
            "48000",
            "-c:a",
            "pcm_f32le",
            str(out),
        ],
        capture=True,
    )
    return loudness(out)


def render(
    plan: Plan,
    folder: Path,
    line: Timeline,
    ass: Path,
    mix: Path,
    lufs: float | None,
    tier: Tier,
) -> Path:
    """Render the film at a tier: every shot and card joined, the look, the words, the fades, and the leveled mix."""
    inputs, chains, parts = [], [], []
    for order, (shot, planned) in enumerate(zip(line.shots, plan["shots"])):
        if shot.card is not None:
            chains.append(card_chain(order, tier))
            parts.append(f"[c{order}]")
        path = source_of(folder, planned)
        index = len(inputs) // 2
        inputs += ["-i", str(path)]
        chains.append(shot_chain(index, shot, planned, path, tier, order))
        parts.append(f"[p{order}]")
    total = seconds(line.frames)
    chains.append(f"{''.join(parts)}concat=n={len(parts)}:v=1:a=0[cut]")
    chains.append(film_look(tier.width, tier.height))
    chains.append(
        f"[look]subtitles='{subtitles_path(ass)}',"
        f"fade=t=out:st={total - FADE_OUT:.3f}:d={FADE_OUT},{TAGGED}[vo]"
    )
    chains.append(f"[{len(inputs) // 2}:a]{leveled(lufs, FILM_LUFS)}[ao]")
    inputs += ["-i", str(mix)]
    out = folder / "out" / tier.name
    run(
        [
            tool("ffmpeg"),
            "-y",
            "-v",
            "error",
            *inputs,
            "-filter_complex",
            ";".join(chains),
            "-map",
            "[vo]",
            "-map",
            "[ao]",
            *tier.encoder,
            "-r",
            str(FPS),
            "-frames:v",
            str(line.frames),
            "-c:a",
            "aac",
            "-b:a",
            "192k",
            "-ar",
            "48000",
            "-movflags",
            "+faststart",
            str(out),
        ],
        capture=True,
    )
    return out


def brightness(path: Path) -> float:
    """A picture's mean brightness, 0 to 255."""
    from PIL import Image, ImageStat

    with Image.open(path) as picture:
        return ImageStat.Stat(picture.convert("L")).mean[0]


def make_cover(video: Path, line: Timeline, out: Path) -> tuple[float, float]:
    """Write the film's cover, a lit frame of it, and return the second it was taken at and its brightness.

    The candidates are each shot's middle in order; the first whose
    brightness is over `DARK` is kept, else the brightest of them.
    """
    best: tuple[float, float] = (-1.0, 0.0)
    trial = out.with_name("cover-trial.jpg")
    for shot in line.shots:
        at = seconds(shot.first) + seconds(shot.frames) / 2
        run(
            [
                tool("ffmpeg"),
                "-y",
                "-v",
                "error",
                "-ss",
                f"{at:.3f}",
                "-i",
                str(video),
                "-frames:v",
                "1",
                "-q:v",
                "2",
                str(trial),
            ],
            capture=True,
        )
        lit = brightness(trial)
        if lit > best[0]:
            best = (lit, at)
            trial.replace(out)
        if lit > DARK:
            break
    trial.unlink(missing_ok=True)
    return best[1], best[0]


def cmd_build(a: argparse.Namespace) -> None:
    """Check the plan and its files, mix the sound, write the subtitles, render, and make the cover."""
    started = time.monotonic()
    folder = Path(a.run)
    plan, takes, lengths = checked(folder)
    gone = missing(plan, folder)
    if gone:
        sys.exit(f"missing: {', '.join(gone)}")
    line = timeline(plan, lengths)
    for sentence in line.lengthened + warnings(plan):
        print(sentence)
    work = folder / "out" / "work"
    work.mkdir(parents=True, exist_ok=True)
    ass = work / "film.ass"
    ass.write_text(build_ass(plan, line), encoding="utf-8")
    mix = work / "mix.wav"
    lufs = mix_sound(plan, folder, line, takes, mix)
    tier = PREVIEW if a.preview else FULL
    video = render(plan, folder, line, ass, mix, lufs, tier)
    took = time.monotonic() - started
    print(
        f"{video}: {tier.width}x{tier.height}, {FPS} fps, {seconds(line.frames):.2f} s, "
        f"{len(line.shots)} shots, mix {lufs if lufs is None else round(lufs, 1)} LUFS before leveling to {FILM_LUFS:g}, "
        f"rendered in {took:.0f} s"
    )
    if a.preview:
        return
    at, lit = make_cover(video, line, folder / "out" / "cover.jpg")
    print(
        f"{folder / 'out' / 'cover.jpg'}: the frame at {at:.2f} s, brightness {lit:.0f} of 255"
    )


def main() -> None:
    """Parse the subcommand and run it."""
    ap = argparse.ArgumentParser(
        prog="cutroom minifilm", description=__doc__.splitlines()[0]
    )
    sub = ap.add_subparsers(dest="command", required=True)
    for name, run_it, about in (
        (
            "check",
            cmd_check,
            "the plan's problems, or its timeline and the files missing",
        ),
        ("refs", cmd_refs, "refs/cast.png cut into one picture per person"),
        ("stills", cmd_stills, "bordered stills named, and a sheet of them"),
        (
            "build",
            cmd_build,
            "the film, its cover, or with --preview a quick half-size copy",
        ),
    ):
        p = sub.add_parser(name, help=about)
        p.add_argument("run", help="the run folder, which holds plan.json")
        p.set_defaults(run_it=run_it)
        if name == "build":
            p.add_argument(
                "--preview",
                action="store_true",
                help="540x960 from the quickest encoder, as out/preview.mp4",
            )
    a = ap.parse_args()
    a.run_it(a)


if __name__ == "__main__":
    main()
