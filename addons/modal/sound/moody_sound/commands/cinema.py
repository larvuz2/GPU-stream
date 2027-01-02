# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Produced film sounds with real brass, strings, choir, piano, and metal in them: braams, hits, risers, drones, pulses, horror, logos. Made on the second of the cut.

    moody-sound cinema list --for "she opens the door and the whole city is under water"
    moody-sound cinema show braam-monolith                what it is, its settings, its license, and what of a picture moves with it
    moody-sound cinema make riser-ascent --out r.wav --land 12.5 --total 30 --key F --control
    moody-sound cinema palette "sci-fi trailer"           a set that belongs together, in order
    moody-sound cinema lay cues.json --total 30 --out fx.wav --control --stems

`lay` makes the whole effects track of a film: cues.json is
`[{"id": "drone-abyss", "land": 0, "until": 12.5, "gain": -6}, {"id": "riser-ascent", "land": 12.5}, {"id": "hit-colossus", "land": 12.5, "set": {"weight": 0.5}}]`,
and a row may have `key`, `seconds`, `seed`, `tempo`, and `set` too. `"silence": 0.5`
on a hit leaves nothing for that long before it: beds, tails, and rises stop
there, and so does the hit's own breath. Land the rise where the silence begins.
`"opens": 8` on a hit is what makes a place open up: what is heard before it is
turned down until what follows is that many dB louder (3 is another shot, 8 a
door that opens, 12 a door into space). Without it, a bed before a hit and one
behind it are equally loud.

- A sound lands: `--land` is the second of the film its moment is on, not its
  beginning. A rise that would begin before the film is made shorter.
- `--set tone=-0.5 space=1` moves the named settings, `--seed 2` is another
  take of the same sound, and `--key` moves all of it but what has no pitch.
  One key for the whole film, and the music's if there is music.
- `--control` writes x.control.json beside x.wav, with the landing as the cue
  `land` (each sound's id as its cue from `lay`), for the mappings `show`
  prints, `moody-sound react`, and the browser.
- `--stems` writes the parts: the front, body, sub, air, and tail layers and
  the rooms of one sound, or each cue's of a list (`--stems family`: each
  family's).
- The loudness is a film's: a braam is loud and a texture quiet. Mix by
  `gain` under it. Nobody has listened to what you made: `sheet` draws it, and
  `check` measures it for faults.

- All of it may be used in a film that is sold. `show` and `lay` say what the
  finished piece has to credit, if anything; `make` and `lay` keep it beside the
  file too, in `credits.md` and `credits.json`, where `cutroom score` finds it.

Where the picture is made in the browser and the sound is not its point, the
Score Room's own sounds are quicker (`sound.list`, `sound.add`); the best of
these are there too.
"""

from __future__ import annotations

import argparse
import io
import json
import textwrap
from concurrent.futures import ProcessPoolExecutor
from contextlib import redirect_stdout
from pathlib import Path
from typing import Any

from moody_sound import media
from moody_sound.cli import Wrong

ABOUT = "film sounds with real instruments, landed on the cut: braams, hits, risers, drones, horror, logos"
LANDS = {"attack": "hits", "peak": "peaks", "end": "its rise ends", "start": "starts"}
SHORTEST, LOOPS = 0.1, 0.3
"""The fewest seconds a file is measured with, and those a loop is, whose seam is compared with what is around it."""


def register(parser: argparse.ArgumentParser) -> None:
    """Adds the parameters."""
    does = parser.add_subparsers(dest="does", required=True, metavar="list|show|make|lay|palette|sheet|check")
    listed = does.add_parser("list", help="what there is, by words, by family, or for a scene")
    listed.add_argument("words", nargs="*", metavar="WORD")
    listed.add_argument("--family", default="", help="only one family's")
    listed.add_argument("--for", dest="scene", default="", metavar="SCENE", help="the few that suit a scene told in words, with when to take each")
    listed.add_argument("--json", action="store_true", help="whole entries")
    shown = does.add_parser("show", help="everything about one")
    shown.add_argument("id")
    shown.add_argument("--json", action="store_true")
    made = does.add_parser("make", help="makes one")
    made.add_argument("id")
    made.add_argument("--out", required=True, type=Path, help="the sound file to write")
    made.add_argument("--land", type=float, metavar="SECOND", help="the second of the film its moment lands on")
    made.add_argument("--total", type=float, metavar="SECONDS", help="the film's length, which the file then has")
    made.add_argument("--key", default="", help="the key's note: C, F#, Bb")
    made.add_argument("--seconds", type=float, help="how long it is")
    made.add_argument("--tempo", type=float, help="for one that is counted in bars")
    made.add_argument("--seed", type=int, default=0, help="another take")
    made.add_argument("--set", nargs="+", default=[], metavar="NAME=VALUE", help="its settings, -1 or 0 to 1")
    laid = does.add_parser("lay", help="a whole list of them as one track")
    laid.add_argument("cues", metavar="CUES.json")
    laid.add_argument("--total", type=float, required=True, metavar="SECONDS", help="the film's length")
    laid.add_argument("--key", default="", help="the key of all that have one")
    laid.add_argument("--out", required=True, type=Path)
    made.add_argument("--stems", action="store_true", help="write its parts beside it, in a folder of its name")
    laid.add_argument("--stems", nargs="?", const="cue", choices=("cue", "family"), help="write every cue's sound beside it, or each family's")
    for one in (made, laid):
        one.add_argument("--control", action="store_true", help="write its control track beside it")
    palette = does.add_parser("palette", help="a set for a kind of film")
    palette.add_argument("words", nargs="*", metavar="WORD")
    sheet = does.add_parser("sheet", help="a picture of waveforms and spectra")
    sheet.add_argument("what", nargs="+", metavar="ID|FILE")
    sheet.add_argument("--out", required=True, type=Path)
    check = does.add_parser("check", help="measures sounds of any kind, and names their faults")
    check.add_argument("what", nargs="+", metavar="ID|FILE")
    check.add_argument("--land", type=float, help="the second the files' hit is at")
    check.add_argument("--loop", action="store_true", help="it goes round")
    measured = does.add_parser("measure", help="for the builders of these sounds: renders all and writes what was measured")
    measured.add_argument("ids", nargs="*", metavar="ID")
    measured.add_argument("--out", required=True, type=Path, help="measured.json; what is in it is kept where it is not measured again")
    measured.add_argument("--jobs", type=int, default=2)


def _row(made: Any) -> str:
    length = made.measured().get("seconds", made.seconds)
    lands = "loop" if made.loop else f"{LANDS[made.lands]} {made.measured().get('lands', made.at):.2f}" if made.lands != "start" else ""
    return f"{made.id:24s} {length:5.1f} s  {lands:19s} {made.line}"


def _told(text: str, by: str = "  ") -> str:
    return textwrap.fill(text, 110, initial_indent=by, subsequent_indent=" " * len(by))


def _entry(made: Any) -> dict[str, Any]:
    """Everything about a sound as data."""
    from moody_sound.cinema import book, credits

    measured = made.measured()
    return {
        "id": made.id, "family": made.family.id, "name": made.name, "line": made.line, "when": made.when, "instead": made.instead,
        "mood": list(made.mood), "seconds": measured.get("seconds", made.seconds), "lands": made.lands, "land": measured.get("lands", made.at),
        "loop": made.loop, "key": made.root, "bpm": made.bpm, "lufs": measured.get("lufs", made.lufs),
        "settings": {setting.name: {"does": setting.says, "min": setting.least, "max": 1, "default": 0} for setting in made.settings},
        "picture": book.picture(made),
        "sources": [{"title": one.title, "license": one.license} for one in credits.of(made)],
        "credit": credits.needed([made]),
        "measured": measured,
    }  # fmt: skip


def _list(args: argparse.Namespace) -> None:
    from moody_sound.cinema import book

    text = args.scene or " ".join(args.words)
    if args.family and args.family not in book.families():
        raise Wrong(f"there is no family {args.family}; there are {', '.join(book.families())}")
    found = book.search(text, args.family)
    if text and not found:
        raise Wrong("nothing answers to that; say what is seen or felt, or see `moody-sound cinema list`")
    if args.scene:
        found = book.suited(text, args.family)
    if args.json:
        print(json.dumps([_entry(made) for made in found], ensure_ascii=False, indent=1))
    elif args.scene:
        for made in found:
            print(f"{_row(made)}\n{_told(made.when, '    when     ')}\n{_told(made.instead, '    instead  ')}")
    elif text:
        print("\n".join(_row(made) for made in found[:20]))
    else:
        for family in book.families().values():
            rows = [made for made in found if made.family is family]
            if rows:
                print(f"\n{family.id}: {family.line}")
                print("\n".join(_row(made) for made in rows))


def _show(args: argparse.Namespace) -> None:
    from moody_sound.cinema import book

    made = book.sound(args.id)
    entry = _entry(made)
    if args.json:
        print(json.dumps(entry, ensure_ascii=False, indent=1))
        return
    measured = entry["measured"]
    print(f"{made.id}  {made.name}  ({made.family.name})\n{_told(made.line)}\n{_told(made.when, '  when      ')}\n{_told(made.instead, '  instead   ')}")
    print(f"  mood      {', '.join(made.mood)}")
    how = f"goes round every {entry['seconds']:.1f} s" + (f", {made.bpm:g} beats a minute (--tempo)" if made.bpm else "") if made.loop else f"{entry['seconds']:.1f} s, {LANDS[made.lands]} at {entry['land']:.2f} s"
    print(f"  time      {how}\n  key       {made.root or 'none'}")
    if again := measured.get("again"):
        print(_told("strikes again " + ", ".join(f"{late:g}" for late in again[:8]) + (", ..." if len(again) > 8 else "") + " s after that", "            "))
    if measured:
        print(f"  measured  {measured['lufs']:.1f} LUFS, true peak {measured['true_peak']:.1f} dB, the middle of its spectrum {measured['center']:.0f} Hz")
    for name, setting in entry["settings"].items():
        print(f"  --set {name + '=' + format(setting['min'], 'g') + '..1':17s} {setting['does']}")
    print("  picture")
    for row in entry["picture"]:
        print(_told(row["moves"], "    - "))
        if "mapping" in row:
            print(f"      {json.dumps(row['mapping'])}")
    for source in entry["sources"]:
        print(f"  from      {source['title']} ({source['license']})")
    _credit([made])


def _credit(sounds: list[Any], out: str | Path = "") -> None:
    """Says what a finished piece has to credit for these sounds, and keeps it beside a file that was written."""
    from moody_sound.cinema import credits
    from moody_sound.libraries import credits as kept

    if out:
        kept.leave(Path(out), credits.entries(sounds))
        if credits.needed(sounds):
            return

    lines = credits.needed(sounds)
    print("  credit    none: a film with it may be sold and shown without naming anybody" if not lines else "  credit    the finished piece has to show:")
    for line in lines:
        print(_told(line, "            "))


def _settings(given: list[str]) -> dict[str, float]:
    found = {}
    for one in given:
        name, equals, value = one.partition("=")
        try:
            found[name] = float(value)
        except ValueError:
            equals = ""
        if not equals:
            raise Wrong(f"--set takes NAME=NUMBER, and {one} is not that")
    return found


def _beside(
    args: argparse.Namespace, sound: Any, parts: dict[str, Any], whose: dict[str, list[Any]], cues: list[tuple[float, str]], tempo: Any = None, title: str = ""
) -> None:  # fmt: skip
    """Writes a sound, and its parts and its control track where they are asked for.

    `whose` names the film sounds in each part. Their credits are kept beside
    the part's file as well, so that one that is laid alone keeps its line.
    """
    from moody_sound import analyze, control
    from moody_sound.cinema import credits, quality
    from moody_sound.cinema.signal import RATE
    from moody_sound.libraries import credits as kept
    from moody_sound.libraries import words

    out = words.output(str(args.out))
    out.parent.mkdir(parents=True, exist_ok=True)
    media.write_sound(out, sound)
    said = quality.measure(sound, cues[0][0], "start", False)
    print(f"{out}: {said['seconds']:.2f} s, {said['lufs']:.1f} LUFS, true peak {said['true_peak']:.1f} dB")
    if args.stems:
        folder = out.with_suffix("")
        folder.mkdir(exist_ok=True)
        for name, part in parts.items():
            media.write_sound(folder / f"{name}.wav", part)
            with redirect_stdout(io.StringIO()):
                kept.leave(folder / f"{name}.wav", credits.entries(whose[name]))
        print(f"{folder}/: {', '.join(parts)}, before the bus")
    if args.control:
        path = out.with_suffix(".control.json")
        made = analyze.analyze(sound, RATE, title=title or out.stem, cues=cues, tempo=tempo, stems=parts if args.stems else None)
        control.write(made, path)
        print(f"{path}: cues {', '.join(f'{name} at {at:.2f}' for at, name in made.cues)}")


def _make(args: argparse.Namespace) -> None:
    from moody_sound.cinema import book, lay, make
    from moody_sound.control import Tempo

    sound = book.sound(args.id)
    if args.total is not None and not 0.2 <= args.total <= 600:
        raise Wrong("a film is 0.2 to 600 s long")
    asked = make.Asked(args.key, args.seconds, args.seed, _settings(args.set), args.tempo)
    done = lay.made_for(sound, asked, args.land)
    mix, lands = done.sound, done.lands
    parts: dict[str, Any] = {}
    for name, part in done.stems.items():
        kind = "rooms" if name.startswith("space-") else name.partition("-")[0]
        parts[kind] = parts[kind] + part if kind in parts else part
    if args.land is not None or args.total is not None:
        land = lands if args.land is None else args.land
        total = args.total if args.total is not None else land + (done.seconds if sound.loop else done.seconds - lands)
        begins = land - (0 if sound.loop else lands)
        if begins < -0.02:
            print(f"it would begin {-begins:.2f} s before the film, and begins late")
        parts = {name: lay.placed(part, lands, land, total, sound.loop) for name, part in parts.items()}
        mix, lands = lay.placed(mix, lands, land, total, sound.loop), land
    bpm = args.tempo or sound.bpm
    _beside(args, mix, parts, dict.fromkeys(parts, [sound]), [(lands, "land")], Tempo(bpm, lands, sound.beats) if bpm else None, sound.name)
    print(f"{sound.id} {LANDS[sound.lands]} at {lands:.3f} s" + (f", in {done.key}" if done.key else f", and has no key: {args.key} changes nothing" if args.key else ""))
    _credit([sound], args.out)


def _lay(args: argparse.Namespace) -> None:
    from moody_sound.cinema import book, lay

    if not 0.2 <= args.total <= 600:
        raise Wrong("a film is 0.2 to 600 s long")
    try:
        rows = json.loads(Path(args.cues).read_text(encoding="utf-8"))
    except (OSError, ValueError) as problem:
        raise Wrong(f"{args.cues}: {problem}") from problem
    cues = sorted(lay.read(rows, args.key), key=lambda cue: cue.land)
    mix, parts = lay.laid(cues, args.total, print, args.stems == "family")
    silences = [(cue.land - cue.silence, "silence") for cue in cues if cue.silence]
    whose: dict[str, list[Any]] = {}
    for name, cue in zip(lay.names(cues, args.stems == "family"), cues, strict=True):
        whose.setdefault(name, []).append(book.sound(cue.id))
    _beside(args, mix, dict(parts) if args.stems else {}, whose, sorted([(cue.land, cue.id) for cue in cues] + silences))
    _credit([book.sound(cue.id) for cue in cues], args.out)


def _palette(args: argparse.Namespace) -> None:
    from moody_sound.cinema import book

    if not args.words:
        print("\n".join(f"{name:16s} {said['line']}" for name, said in book.palettes().items()))
        return
    found = book.palette(" ".join(args.words))
    if found is None:
        raise Wrong(f"no set is for that; there are {', '.join(book.palettes())}")
    name, said = found
    print(f"{name}: {said['line']}")
    for one, use in said["sounds"].items():
        made = book.sound(one)
        print(f"  {one:24s} {use}{f' (in {made.root})' if made.root and made.root != 'D' else ''}")
    print(_told(said["tip"]))


def _heard(what: str) -> tuple[Any, float | None, str, bool, dict[str, Any], str]:
    """A sound by its id or from a file: itself, where it lands, how, whether it loops, its own bounds, and its name."""
    import numpy as np

    from moody_sound.cinema import book, make
    from moody_sound.cinema.signal import RATE

    if Path(what).is_file():
        sound, name = media.read_sound(what), Path(what).name
        if sound.shape[1] < SHORTEST * RATE:
            raise Wrong(f"{name} is {sound.shape[1] / RATE:.3f} s long, and nothing can be measured of less than {SHORTEST:g} s")
        if not np.isfinite(sound).all():
            raise Wrong(f"{name} is broken: some of its samples are no numbers")
        return sound, None, "start", False, {}, name
    sound = book.sound(what)
    done = make.make(sound)
    return done.sound, done.lands, sound.lands, sound.loop, {**sound.family.bounds, **sound.bounds}, sound.id


def _sheet(args: argparse.Namespace) -> None:
    from moody_sound.cinema import quality, sheet

    rows = []
    for what in args.what:
        sound, lands, kind, loop, own, name = _heard(what)
        measured = quality.measure(sound, lands or 0.0, kind, loop)
        said = f"{measured['lufs']:.1f} LUFS  {measured['true_peak']:.1f} dBTP  crest {measured['crest']:.0f}  middle {measured['center']:.0f} Hz  width {measured['width']:.2f}  moves {measured['movement']:.1f} dB"
        rows.append(sheet.Shown(name, sound, lands, said, quality.faults(measured, kind, loop, own)))
    args.out.parent.mkdir(parents=True, exist_ok=True)
    sheet.draw(rows).save(args.out)
    print(f"{args.out}: {len(rows)} sounds, low notes at the bottom, a line where each lands")


def _check(args: argparse.Namespace) -> None:
    from moody_sound.cinema import quality
    from moody_sound.cinema.signal import RATE

    for what in args.what:
        sound, lands, kind, loop, own, name = _heard(what)
        seconds = sound.shape[1] / RATE
        if args.land is not None:
            if not 0 <= args.land < seconds:
                raise Wrong(f"{name} is {seconds:.2f} s long, so nothing lands in it at {args.land:g} s")
            lands, kind = args.land, "attack"
        loop = loop or args.loop
        if loop and seconds < LOOPS:
            raise Wrong(f"{name} is {seconds:.2f} s long, and how it goes round is measured from {LOOPS:g} s on")
        measured = quality.measure(sound, lands or 0.0, kind, loop)
        print(f"{name}: " + ", ".join(f"{what} {value:g}" for what, value in measured.items()))
        found = quality.faults(measured, kind, loop, own)
        print("\n".join(f"  {one}" for one in found) or "  no fault by these numbers, which is not to say that it is good")


def _one(name: str) -> tuple[str, dict[str, Any], list[str]]:
    """Everything measured of one sound as it stands."""
    import numpy as np

    from moody_sound import analyze
    from moody_sound.cinema import book, make, quality
    from moody_sound.cinema.signal import RATE

    sound = book.sound(name)
    done = make.make(sound)
    measured: dict[str, Any] = quality.measure(done.sound, done.lands, sound.lands, sound.loop)
    found = quality.faults(measured, sound.lands, sound.loop, {**sound.family.bounds, **sound.bounds})
    mix = analyze.analyze(done.sound, RATE).mix
    measured["channels"] = {part: [round(float(np.percentile(row, 20)), 3), round(float(np.percentile(row, 98)), 3)] for part, row in mix.channels.items()}
    measured["again"] = [] if sound.loop or sound.lands == "start" else quality.again(done.sound, done.lands)
    measured["events"] = {part: len(hits) for part, hits in mix.events.items()}
    return sound.id, measured, found


def _measure(args: argparse.Namespace) -> int:
    from moody_sound.cinema import book

    kept = json.loads(args.out.read_text(encoding="utf-8")) if args.out.is_file() else {}
    faulty = 0
    with ProcessPoolExecutor(args.jobs) as pool:
        for name, measured, found in pool.map(_one, args.ids or list(book.sounds())):
            kept[name] = measured
            faulty += bool(found)
            print(f"{name}: {'; '.join(found) or 'no fault'}", flush=True)
    rows = ",\n".join(f"{json.dumps(name)}: {json.dumps(kept[name])}" for name in book.sounds() if name in kept)
    args.out.write_text(f"{{\n{rows}\n}}\n", encoding="utf-8")
    return 1 if faulty else 0


def run(args: argparse.Namespace) -> int:
    """Does what was asked for."""
    does = {"list": _list, "show": _show, "make": _make, "lay": _lay, "palette": _palette, "sheet": _sheet, "check": _check, "measure": _measure}
    return does[args.does](args) or 0
