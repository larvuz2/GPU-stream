# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Put the web kit and a control track inside a page, so that it moves with its sound and asks the network for nothing.

    moody-sound inline page.html --control tide.control.json --audio score
    moody-sound inline page.html                       the kit alone, for a page that makes or hears its own sound
    moody-sound inline page.html --control tide.control.json --audio tide.mp3 --embed
    moody-sound inline page.html --control tide.control.json --rate 30 --no-spectrum
    moody-sound inline page.html --remove

It writes between marks of its own (`<!-- moody-sound -->`), so run it again
after the sound or the page changes and only that part is made anew. In the
page:

    const sm = await SoundMap.open();                     // finds the track, and the sound
    sm.bind(mesh, 'scale', { from: 'kick', to: [1, 1.25] });
    button.onclick = () => sm.play();

- A page that loads the kit from beside it, by `<script src="soundmap.js">` or
  `soundmap-maps.js`, has those tags set aside in a comment, since a published
  page has no file beside it; `--remove` puts them back. One that names
  `soundmap-maps.js` gets `--looks` by that.
- `--audio NAME` puts in the sound as `moody-media://NAME`, a name of the
  page's `media`; an address or a path is taken as it is.
- `--embed` writes the sound file `--audio` names into the page itself, so
  that the page is one file and plays by a double click, where a browser lets
  a page read no file beside it. It takes a third more than the file does.
- `--map FILE` puts in mappings by name, for the knobs the page exposes.
- `--looks` adds the kit's second script: the looks, the shader functions, and
  the mappings as functions.
- A published page is at most one megabyte. The command says how large it is
  and what would make it smaller: `--rate 30` halves the track, `--no-spectrum`
  takes out the 32 bands, and `--channels level,bass` keeps those alone.
"""

from __future__ import annotations

import argparse
import base64
import html
import json
import re
from dataclasses import replace
from pathlib import Path
from typing import Any

import numpy as np

from moody_sound import control as ct
from moody_sound import kit, lanes, media
from moody_sound.cli import Wrong
from moody_sound.commands.bake import track_of

ABOUT = "put the web kit and a control track inside a page, for a picture that moves with no network"
LIMIT = 1_000_000
"""The bytes a published page may have."""
KIT_TAG = re.compile(r"""<script\b[^>]*\bsrc\s*=\s*["']?(?:[^"'>\s]*/)?(soundmap(?:-maps)?\.js)["']?[^>]*>\s*</script>""", re.IGNORECASE)
"""A tag that loads one of the kit's scripts from a file."""
PLAYED = {".mp3": "mpeg", ".m4a": "mp4", ".aac": "aac", ".ogg": "ogg", ".oga": "ogg", ".opus": "ogg", ".webm": "webm", ".flac": "flac", ".wav": "wav"}
"""The sounds a browser plays, by their files' endings, with what each is called in an address."""
INERT = re.compile(r"<!--.*?(?:-->|\Z)|<(script|style)\b[^>]*>(.*?)(?:</\1|\Z)", re.IGNORECASE | re.DOTALL)
"""What a browser reads no tag in: a comment, and the inside of a script or a style."""
ASIDE = "<!-- moody-sound has this inside: "
"""What opens the comment such a tag is kept in."""
OPEN, CLOSE = "<!-- moody-sound: written by `moody-sound inline`; run it again to change it -->", "<!-- /moody-sound -->"


def register(parser: argparse.ArgumentParser) -> None:
    """Adds the parameters."""
    parser.add_argument("page", metavar="PAGE.html", help="the page")
    parser.add_argument("--control", metavar="TRACK", help="a control track, or a sound to measure; without one the kit goes in alone")
    parser.add_argument("--audio", metavar="NAME", help="the sound the page plays: its name in the page's media, or an address")
    parser.add_argument("--embed", action="store_true", help="write the sound file --audio names into the page itself")
    parser.add_argument("--map", dest="lanes", metavar="FILE|LOOK|JSON", help="mappings for the knobs the page exposes")
    parser.add_argument("--looks", action="store_true", help="add the kit's looks, shader functions, and mappings")
    parser.add_argument("--rate", type=float, help="control frames a second to keep")
    parser.add_argument("--no-spectrum", action="store_true", help="leave the spectrum out")
    parser.add_argument("--channels", help="the channels to keep: level,bass,flux")
    parser.add_argument("--out", type=Path, help="where to write the page (over itself)")
    parser.add_argument("--remove", action="store_true", help="take out what was put in")


def without(page: str) -> str:
    """A page with no part of this command's in it, and the kit's own tags where they were."""
    page = re.sub(re.escape(OPEN) + r".*?" + re.escape(CLOSE) + r"\n?", "", page, flags=re.DOTALL)
    return re.sub(re.escape(ASIDE) + r"(.*?) -->", lambda found: found[1], page, flags=re.DOTALL)


def outside(page: str, tag: str | re.Pattern[str]) -> list[re.Match[str]]:
    """Every place a tag stands in a page where a browser reads it as one: in no comment, and in no script or style."""
    inert = [found.span(2 if found[1] else 0) for found in INERT.finditer(page)]
    return [found for found in re.compile(tag, re.IGNORECASE).finditer(page) if not any(low <= found.start() < high for low, high in inert)]


def aside(page: str) -> tuple[str, set[str]]:
    """A page with the tags that load the kit from a file kept in comments, and the scripts they named."""
    tags = outside(page, KIT_TAG.pattern)
    for found in reversed(tags):
        page = f"{page[: found.start()]}{ASIDE}{found[0]} -->{page[found.end() :]}"
    return page, {found[1].lower() for found in tags}


def slower(control: ct.Control, rate: float) -> ct.Control:
    """A track read at fewer frames a second."""
    if not 1 <= rate <= control.rate:
        raise Wrong(f"--rate is 1 to the track's own {control.rate:g}, not {rate:g}")
    count = int(np.floor(control.seconds * rate + 1e-9)) + 1
    at = np.arange(count) * control.rate / rate

    def read(row: np.ndarray) -> np.ndarray:
        return np.interp(at, np.arange(len(row)), row)

    def part(given: ct.Part) -> ct.Part:
        return replace(given, channels={name: read(row) for name, row in given.channels.items()})

    spectrum = control.spectrum and replace(control.spectrum, levels=np.stack([read(band) for band in control.spectrum.levels.T], axis=1))
    return replace(control, rate=rate, mix=part(control.mix), stems={name: part(stem) for name, stem in control.stems.items()}, spectrum=spectrum)


def kept(control: ct.Control, names: list[str]) -> ct.Control:
    """A track with only the channels named, in the mix and in every stem."""
    strange = [name for name in names if name not in control.mix.channels]
    if strange:
        raise Wrong(f"the track has no channel {strange[0]}; it has {', '.join(control.mix.channels)}")

    def part(given: ct.Part) -> ct.Part:
        return replace(given, channels={name: row for name, row in given.channels.items() if name in names})

    return replace(control, mix=part(control.mix), stems={name: part(stem) for name, stem in control.stems.items()})


def kept_as_asked(args: argparse.Namespace) -> ct.Control:
    """The track, with what was asked to be left out of it left out."""
    control = track_of(args.control)
    if args.channels:
        control = kept(control, [name.strip() for name in args.channels.split(",")])
    if args.no_spectrum:
        control = replace(control, spectrum=None)
    return slower(control, args.rate) if args.rate else control


def data(name: str, value: Any) -> str:
    """JSON a page holds without running it."""
    text = json.dumps(value, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    return f'<script type="application/json" id="{name}">{text}</script>\n'


def script(name: str) -> str:
    """One of the kit's scripts, as a page can hold it."""
    text = kit.file(name).read_text(encoding="utf-8").strip()
    return "<script>" + re.sub(r"</(?=script)", r"<\\/", text, flags=re.IGNORECASE) + "</script>\n"


def embedded(given: str | None) -> str:
    """A sound file as an address that has the whole of it."""
    if not given:
        raise Wrong("--embed writes a sound file into the page: give it with --audio tide.mp3")
    path = media.a_file(given)
    if path.suffix.lower() not in PLAYED:
        raise Wrong(f"{path.name} is not a sound every page can play; make it an mp3 first: ffmpeg -i {path.name} -b:a 128k {path.stem}.mp3")
    return f"data:audio/{PLAYED[path.suffix.lower()]};base64,{base64.b64encode(path.read_bytes()).decode()}"


def put(page: str, block: str, after: list[str]) -> str:
    """A block right after the first of these tags a page has, else before everything but its doctype."""
    block = f"{OPEN}\n{block}{CLOSE}\n"
    for tag in [*after, r"<!doctype[^>]*>"]:
        for found in outside(page, tag + r"\n?")[:1]:
            return page[: found.end()] + block + page[found.end() :]
    return block + page


def run(args: argparse.Namespace) -> int:
    """Writes the page."""
    path = media.a_file(args.page)
    try:
        page = without(path.read_text(encoding="utf-8"))
    except UnicodeDecodeError as problem:
        raise Wrong(f"{path} is not UTF-8 text, which a page with the kit in it is; turn it over first, as with: iconv -f latin1 -t utf-8") from problem
    out = args.out or path
    if args.remove:
        out.write_text(page, encoding="utf-8")
        print(f"{out}  {len(page.encode()) / 1000:.0f} kB, with nothing of moody-sound in it")
        return 0
    page, named = aside(page)
    control, track = None, ""
    if args.control is not None:
        control = kept_as_asked(args)
        track = data("soundmap-control", ct.to_json(control))
    elif args.rate or args.no_spectrum or args.channels:
        raise Wrong("--rate, --no-spectrum, and --channels make a track smaller: give it with --control")
    block = track
    if args.lanes:
        known = lanes.read(args.lanes)
        if many := [lane.name for lane in known if len(lane.maps) > 1]:
            raise Wrong(f"{many[0]} has several mappings, and a page's knob takes one")
        for line in lanes.notes(known, control) if control else []:
            print(line)
        block += data("soundmap-bindings", {lane.name: lane.maps[0] for lane in known})
    kits = script("soundmap.js") + (script("soundmap-maps.js") if args.looks or "soundmap-maps.js" in named else "")
    source = ""
    if args.embed:
        source = embedded(args.audio)
    elif args.audio:
        source = args.audio if re.match(r"[a-z-]+:|[./]", args.audio) or "." in args.audio else f"moody-media://{args.audio}"
    if source:
        tag = f'<audio id="soundmap-audio" src="{html.escape(source, quote=True)}" crossorigin="anonymous" preload="auto"></audio>\n'
        page = put(page, tag, [r"<body(?=[\s>/])[^>]*>", r"</head\s*>"])
    page = put(page, block + kits, [r"<head(?=[\s>/])[^>]*>", r"<html(?=[\s>/])[^>]*>"])
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(page, encoding="utf-8")
    size = len(page.encode())
    print(f"{out}  {size / 1000:.0f} kB of the 1,000 a published page may have: {f'the track {len(track.encode()) / 1000:.0f}, ' if track else ''}the kit {len(kits.encode()) / 1000:.0f}{f', the sound {len(source) / 1000:.0f}' if args.embed else ''}")
    opened = "" if track else "{ live: node }"
    print(f"in the page: const sm = await SoundMap.open({opened}); sm.bind(target, 'property', {{ from: 'kick', to: [1, 1.2] }})")
    if size > LIMIT:
        ways = ["smaller pictures and data in the page itself"]
        if control is not None:
            ways = [*(["--rate 30"] if control.rate > 30 else []), *(["--no-spectrum"] if control.spectrum is not None else []), "--channels with those you read"]
        if args.embed:
            ways.insert(0, "a smaller sound (an mp3 of 64 kbit/s is 11 kB a second in a page), or --audio with its name in the page's media")
            print(f"NOTE: it plays by a double click, and is {(size - LIMIT) / 1000:.0f} kB too large to publish; for that, try {', '.join(ways)}")
            return 0
        print(f"ERROR: it is {(size - LIMIT) / 1000:.0f} kB too large to publish; try {', '.join(ways)}")
        return 1
    return 0
