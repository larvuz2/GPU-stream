# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Measure a sound into a control track: levels, bands, hits, tempo, and cues over time, in one file every picture can read.

    moody-sound map AUDIO|VIDEO [--out x.control.json] [--sheet x.png]
    moody-sound map music/tide                    a `cutroom score` folder: its tempo, cues, and stems as written
    moody-sound map x.control.json --drop "snare@2.255" --add "hat@2.255, kick@4:0.8"
    moody-sound map mix.wav --stems drums=drums.wav bass=bass.wav --cues "18 whale, 1:02 drop" --tempo 120@0.5

Writes `moody.control/1` JSON, beside the sound as `<name>.control.json`
unless `--out` says where, and prints what is in it: the length, the tempo and
how sure it is, where the piece is loud and quiet, its strongest hits, each
channel's own quiet and loud as a mapping takes them (`low 0.33 high 0.78`),
and its sections. `--sheet` draws all of it as one picture to look at, every
row from 0 to 1.

Read next: `moody-sound bake` turns the file into numbers for a renderer,
`moody-sound react` cuts footage to it, and `moody-sound inline` puts it into
a page.

- **A score's folder** is known by its `score.json`, `mix.wav`, and `stems/`.
  Its tempo, meter, and cues are taken as written and each stem is measured,
  so nothing is estimated. Stems of reverbs are left out.
- `--stems` takes a folder of sounds or `name=file` pairs. A stem has every
  channel and every hit of its own, as `drums.level` and `drums.kick`. A drum
  stem tells a kick from a bass note, which a mix cannot.
- `--tempo` is the beats a minute where you know them, with the second of the
  first bar after an `@` and the beats in a bar after a `/`: `120`,
  `96.5@1.24/3`. Without it the tempo is measured, and may come out at half or
  double.
- A section starts where the sound changes for good, to about a quarter of a
  second, or on the bar line within half a second of it; changes less than
  some four seconds apart may be told as one.
- `--drop` takes out hits that are none and `--add` puts in ones that were
  missed, each as its kind, an `@`, and its second as `react` and the track
  tell it: the nearest of that kind within 0.03 s goes. An added one may say
  its strength after a colon (1). Given a control track in place of a sound,
  `map` measures nothing and mends that file, its cues, and its title.
- Everything is counted from the loudest of the file it is in. A passage cut
  out and measured alone has hits as strong as any; in the whole piece the
  hits of a quieter passage are weaker, and from about 6 dB under the loudest
  most of its snares are missed.
  Measure the whole and give `bake` or `react` its `--start` to keep a quiet
  passage quiet, and measure the passage alone to have its every hit.
- `--rate` is control frames a second (60). `--bands 0` leaves the spectrum
  out, which halves the file.
- It holds the whole sound at once: an hour in stereo at 48 kHz takes about
  3 GB of memory and some minutes, each stem as much again.
"""

from __future__ import annotations

import argparse
import re
from dataclasses import replace
from pathlib import Path

from moody_sound import control as ct
from moody_sound import media, score, story
from moody_sound.analyze import SPECTRUM_BANDS, analyze
from moody_sound.cli import Wrong
from moody_sound.commands.bake import track_of

ABOUT = "measure a sound into a control track: levels, bands, hits, tempo, and cues over time"


def cues_of(text: str) -> list[tuple[float, str]]:
    """`"18 whale, 1:02 drop"` as seconds and names."""
    out = []
    for part in (one.strip() for one in text.split(",") if one.strip()):
        at, _, name = part.partition(" ")
        minutes, _, seconds = at.rpartition(":")
        try:
            out.append((60 * float(minutes or 0) + float(seconds), name.strip() or "cue"))
        except ValueError as problem:
            raise Wrong(f"{part!r} is not a time and a name, such as '18 whale' or '1:02 drop'") from problem
    return out


def tempo_of(text: str) -> ct.Tempo:
    """`120`, `96.5@1.24`, or `96.5@1.24/3` as a tempo that is known."""
    found = re.fullmatch(r"([\d.]+)(?:@([\d.]+))?(?:/(\d+))?", text.strip())
    if found is None or not 1 <= float(found[1]) <= 1000:
        raise Wrong(f"--tempo is beats a minute, as 120 or 96.5@1.24/3 (the first bar's second, the beats in a bar), not {text!r}")
    return ct.Tempo(float(found[1]), float(found[2] or 0), int(found[3] or 4), 1.0)


def stems_of(given: list[str]) -> dict[str, Path]:
    """The stems named on the command line, a folder's by their files' names."""
    out: dict[str, Path] = {}
    for one in given:
        name, equals, path = one.partition("=")
        if equals:
            out[name.strip()] = media.a_file(path)
        elif Path(one).is_dir():
            out |= {made.stem: made for made in sorted(Path(one).iterdir()) if media.kind_of(made) == "sound" and not made.stem.endswith("-return")}
        else:
            raise Wrong(f"--stems takes a folder or name=file, and {one} is neither")
    bad = [name for name in out if not name or "." in name]
    if bad:
        raise Wrong(f"a stem's name has no dot in it: {bad[0]!r}")
    return out


def hits_of(text: str, option: str) -> list[tuple[str, str, float, float]]:
    """`"snare@2.255, drums.kick@1:02.5:0.8"` as stems, kinds, seconds, and strengths."""
    out = []
    for one in (part.strip() for part in text.split(",") if part.strip()):
        found = re.fullmatch(r"(?:([^@]+)\.)?(\w+)@(\d+(?:\.\d+)?)(?::(0?\.\d+|1(?:\.0*)?))?", one)
        if found is None or found[2] not in ct.EVENTS:
            raise Wrong(f"{option} is a kind of hit ({', '.join(ct.EVENTS)}) and its second, as kick@2.5, drums.snare@12.03, or kick@2.5:0.8, not {one!r}")
        out.append((found[1] or "", found[2], float(found[3]), float(found[4] or 1)))
    return out


def mended(control: ct.Control, drop: str, add: str) -> ct.Control:
    """A track without the hits dropped and with those added."""
    parts = {"": control.mix, **control.stems}
    for option, given in (("--drop", hits_of(drop, "--drop")), ("--add", hits_of(add, "--add"))):
        for stem, kind, at, strength in given:
            if stem not in parts:
                raise Wrong(f"this track has no stem {stem}; it has {', '.join(control.stems) or 'none'}")
            part = parts[stem]
            rows = list(part.events.get(kind, []))
            if option == "--add":
                if at > control.seconds:
                    raise Wrong(f"{kind}@{at:g} is past the end, which is at {control.seconds:.2f} s")
                rows = sorted([*rows, (at, strength)])
            else:
                nearest = min(rows, key=lambda hit: abs(hit[0] - at), default=None)
                if nearest is None or abs(nearest[0] - at) > 0.03:
                    raise Wrong(f"there is no {kind} within 0.03 s of {at:g}" + (f"; the nearest is at {nearest[0]:.3f} s" if nearest else ""))
                rows.remove(nearest)
            parts[stem] = replace(part, events={**part.events, kind: rows})
    return replace(control, mix=parts.pop(""), stems=parts)


def register(parser: argparse.ArgumentParser) -> None:
    """Adds the parameters."""
    parser.add_argument("sound", metavar="AUDIO|VIDEO|FOLDER|TRACK", help="a sound, a video, a folder `cutroom score` wrote, or a control track to mend")
    parser.add_argument("--stems", nargs="+", default=[], metavar="FOLDER|name=file", help="parts of the mix, each measured as well")
    parser.add_argument("--cues", default="", help='named moments: "18 whale, 1:02 drop"')
    parser.add_argument("--drop", default="", help='hits that are none: "snare@2.255, hat@3.1"')
    parser.add_argument("--add", default="", help='hits that were missed: "kick@2.0, drums.snare@2.5:0.8"')
    parser.add_argument("--tempo", help="the tempo where it is known: 120, or 96.5@1.24/3")
    parser.add_argument("--rate", type=float, default=ct.RATE, help="control frames a second (60)")
    parser.add_argument("--bands", type=int, default=SPECTRUM_BANDS, help="bands of the spectrum (32), or 0 for none")
    parser.add_argument("--title", help="what the piece is called")
    parser.add_argument("--out", type=Path, help="where to write it (beside the sound, as <name>.control.json)")
    parser.add_argument("--sheet", type=Path, help="draw it as a picture too")


def measured(args: argparse.Namespace) -> tuple[ct.Control, Path]:
    """The control track asked for, and where it goes unless `--out` says."""
    if not 1 <= args.rate <= 1000 or not 0 <= args.bands <= 256:
        raise Wrong("--rate is 1 to 1000 and --bands 0 to 256")
    source, played = Path(args.sound), None
    if source.suffix.lower() == ".json":
        if args.stems or args.tempo:
            raise Wrong("--stems and --tempo need the sound itself, not its control track")
        given = track_of(source)
        return replace(given, title=args.title or given.title, cues=cues_of(args.cues) or given.cues), source
    if source.is_dir():
        played = score.found(source)
        if played is None:
            raise Wrong(f"{source} is not a folder `cutroom score` wrote: it has no mix.wav with a score.json as it was played")
        source = played.mix
    sound, rate = media.native_sound(source)
    if not sound.size:
        raise Wrong(f"{source} has no sound in it")
    stems = stems_of(args.stems) or (played.stems if played else {})
    tempo = tempo_of(args.tempo) if args.tempo else played.tempo if played else None
    made = analyze(
        sound,
        rate,
        title=args.title or (played.title if played else source.stem),
        rate=args.rate,
        bands=args.bands,
        cues=cues_of(args.cues) or (played.cues if played else []),
        tempo=tempo,
        stems={name: media.sound_to_measure(path, rate) for name, path in stems.items()},
    )
    if played and played.beats and not args.tempo:
        made.beats = played.beats
    return made, source.with_suffix(".control.json")


def run(args: argparse.Namespace) -> int:
    """Measures, writes, draws, and says what there is."""
    made, place = measured(args)
    made = mended(made, args.drop, args.add)
    out = args.out or place
    size = ct.write(made, out)
    print(story.summary(made))
    print(f"{out}  {size / 1000:.0f} kB")
    if args.sheet:
        from moody_sound import sheet

        sheet.draw(made, args.sheet)
        print(f"{args.sheet}  the same as a picture")
    return 0
