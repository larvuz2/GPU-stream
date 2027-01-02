#!/usr/bin/env python3
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Makes the Score Room's bank of recordings: film sounds with real players in them, as files for the browser.

    python3 moody/scoreroom/bank/build.py [--pin] [--jobs 2] [--only ID ...]

It runs where `moody-sound` and its libraries are (`addons/modal/sound/install.sh`,
which takes every archive by the hash in `sound.lock`), and renders the sounds
`bank.toml` names with their own recipes, first takes, and keys. It writes

- `moody/web/engines/archives/scoreroom-bank-<version>.zip`, which
  `npm run engines` unpacks into `public/engines/scoreroom-bank/`: an MP3 for
  each sound, named after what is in it, and `NOTICES.txt`;
- `moody/web/src/engines/scoreroom/sounds/bank.json`, what the page knows of
  them before one is loaded: the entry, the licenses, the credit, and what was
  measured of the file as it is decoded again, not of what went into it;
- with `--pin`, the archive's SHA-256 in `moody/catalog.json`.

MP3 is the one small format that the decoders of Chrome, Firefox, and every
Safari read. The encoder puts some silence in front and writes how much, and
one browser takes all of it off again, another a part; so the entry says where
in the file the sound's front is (`front`), by which the page finds what is
left of it. An encoder knows nothing of what is before a file and after it, which
is heard as a click where a loop goes round, so a loop's file goes on around it
for `AROUND` on both sides, and the page cuts it out. A hit, whose front is gone
in a few milliseconds, gets more bits than a bed.

The same take is rendered each time, and mostly the same bytes come out. A
synthesizer whose oscillators drift starts each run elsewhere, though, so a
second build may differ in a few files that are as good: the archive is carried
in the repository and pinned, and not built again by the site.

A sound is taken only if all it is made of may be given to anybody, in a piece
that is sold as well. A file that breaks the rules of `quality` after it was
decoded, or an archive over ten megabytes, stops the build.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
import tempfile
import tomllib
import zipfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
MOODY = HERE.parents[1]
CATALOG = MOODY / "catalog.json"
ARCHIVES = MOODY / "web" / "engines" / "archives"
INDEX = MOODY / "web" / "src" / "engines" / "scoreroom" / "sounds" / "bank.json"
sys.path.insert(0, str(MOODY.parent / "addons" / "modal" / "sound"))

LIMIT = 10_000_000
"""The most bytes the archive may have."""
FREE = ("ours", "CC0-1.0", "MIT", "CC-BY-3.0", "CC-BY-4.0")
"""The licenses under which a sound may be handed to anybody, and its piece sold."""
OVER = -0.5
"""The true peak a decoded file may reach: the encoder moves peaks by half a decibel or so."""
FRONT = -40.0
"""How far under its peak a decoded file may begin: the encoder spreads the front of a hit over the few milliseconds before it."""
AROUND = 0.1
"""The seconds of itself a loop has on both sides in its file."""
QUALITY = {"attack": 3, "peak": 4, "end": 4, "start": 5}
"""The encoder's variable quality by what of a sound lands, 0 the best."""
ROLES = {"attack": "hit", "peak": "rise", "end": "rise", "start": "bed"}
SCALE = ("C", "C#", "D", "Eb", "E", "F", "F#", "G", "Ab", "A", "Bb", "B")


def listed() -> dict[str, Any]:
    """What `bank.toml` says."""
    return tomllib.loads((HERE / "bank.toml").read_text(encoding="utf-8"))


def encoded(sound: Any, quality: int) -> bytes:
    """A sound as an MP3, the same bytes for the same samples."""
    from moody_sound import media

    with tempfile.TemporaryDirectory() as folder:
        wav, out = Path(folder) / "x.wav", Path(folder) / "x.mp3"
        media.write_sound(wav, sound)
        command = ["ffmpeg", "-v", "error", "-i", str(wav), "-map_metadata", "-1", "-fflags", "+bitexact", "-flags:a", "+bitexact", "-id3v2_version", "0"]
        subprocess.run([*command, "-c:a", "libmp3lame", "-q:a", str(quality), str(out)], check=True)
        return out.read_bytes()


def heard(data: bytes) -> Any:
    """An MP3 as a decoder gives it."""
    from moody_sound import media

    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "x.mp3"
        path.write_bytes(data)
        return media.read_sound(path)


def front(sound: Any) -> int:
    """The first sample on the left that is over half the loudest, which `bank.ts` looks for in what a browser decoded."""
    import numpy as np

    left = np.abs(sound[0])
    return int((left > left.max() / 2).argmax())


def measured(sound: Any, lands: float, lead: str) -> dict[str, Any]:
    """What the page reads of a sound, by the names and with the meanings `measure.ts` gives them; `lead` is its stem's name."""
    import numpy as np

    from moody_sound import analyze
    from moody_sound.cinema import quality
    from moody_sound.cinema.signal import RATE, dsp

    hop = RATE // 200
    power = np.square(sound[:, : sound.shape[1] // hop * hop], dtype=np.float64).mean(axis=0).reshape(-1, hop).mean(axis=1)
    wide = np.convolve(power, np.ones(10) / 10, "same")
    peak = int(wide.argmax())
    quiet = np.flatnonzero(wide[:peak] < wide[peak] / 100)
    fallen = np.flatnonzero(wide[peak:] < wide[peak] / 100)
    mono = np.abs(np.fft.rfft(sound.mean(axis=0))) ** 2
    hertz = np.fft.rfftfreq(sound.shape[1], 1 / RATE)
    middle, side = (float(np.square(sound[0] + sign * sound[1], dtype=np.float64).sum()) for sign in (1, -1))
    said = quality.measure(sound, lands, "start", False)
    channels = {}
    for channel, values in analyze.analyze(sound, RATE).mix.channels.items():
        low, high = np.percentile(np.asarray(values, dtype=np.float64), [20, 98])
        channels[channel] = [round(float(low), 2), round(float(high), 2)]
    return {
        "seconds": round(sound.shape[1] / RATE, 6),
        "landSec": round(lands, 3),
        "riseSec": round((peak - (int(quiet[-1]) if len(quiet) else 0)) * hop / RATE, 3),
        "fallSec": round((int(fallen[0]) if len(fallen) else len(power) - peak) * hop / RATE / 2.3, 3),
        "lufs": round(said["lufs"], 1),
        "momentary": round(float(dsp.lufs(dsp.weighted_power(sound, RATE, 0.4, 0.1).max())), 1),
        "truePeak": round(said["true_peak"], 1),
        "centerHz": round(said["center"]),
        "subShare": round(float(mono[hertz < 60].sum() / max(mono.sum(), 1e-20)), 2),
        "width": round(side / max(middle + side, 1e-20), 2),
        "lead": lead,
        "channels": channels,
    }


def made(job: tuple[str, str]) -> tuple[dict[str, Any], bytes, list[str]]:
    """One sound: its entry, its file, and what is wrong with it."""
    import numpy as np

    from moody_sound.cinema import book, credits, make, quality
    from moody_sound.cinema.signal import RATE

    name, family = job
    sound = book.sound(name)
    done = make.make(sound)
    extra = round(AROUND * RATE) if sound.loop else 0
    whole = np.concatenate([done.sound[:, -extra:], done.sound, done.sound[:, :extra]], axis=1) if extra else done.sound
    data = encoded(whole, QUALITY[sound.lands])
    back = heard(data)
    if back.shape[1] != whole.shape[1]:
        raise SystemExit(f"{name} was {whole.shape[1]} samples long, and comes back as {back.shape[1]}")
    begins = front(back)
    back = back[:, extra : back.shape[1] - extra]
    own = {**sound.family.bounds, **sound.bounds, "max_true_peak": OVER, "max_edge": FRONT}
    faults = quality.faults(quality.measure(back, done.lands, sound.lands, sound.loop), sound.lands, sound.loop, own)
    sources = credits.of(sound)
    faults += [f"{source.title} is {source.license}, which may not be handed on" for source in sources if source.license not in FREE]
    counted = bool(sound.bpm) and sound.loop and not sound.root
    tempo = f" It goes at {sound.bpm:g} beats a minute in its own key." if sound.bpm and not counted else ""
    entry = {
        "id": name,
        "name": sound.name,
        "family": family,
        "line": sound.line,
        "when": f"{sound.when} {sound.instead}".replace(" (Score Room)", "") + tempo,
        "words": list(dict.fromkeys((*sound.words, *sound.mood, "real", "recorded"))),
        "see": sound.see,
        "role": "pulse" if counted else ROLES[sound.lands],
        "lands": sound.lands,
        "pitched": bool(sound.root),
        "mode": None,
        "fixed": [],
        "loop": sound.loop,
        "bpm": sound.bpm if counted else None,
        "beats": sound.beats if counted else None,
        "row": 0,
        "settings": [],
        "recording": {
            "file": f"{name}-{hashlib.sha256(data).hexdigest()[:8]}.mp3",
            "bytes": len(data),
            "around": AROUND if sound.loop else 0,
            "front": begins,
            "root": SCALE.index(sound.root) if sound.root else None,
            "sources": [f"{source.title} ({source.license})" for source in sources],
            "credit": [source.credit for source in sources if source.credit],
        },
        "measured": measured(back, done.lands, f"{sound.name} {'wav' if sound.loop else 'mp3'}"),
        "steps": [],
    }
    return entry, data, faults


def notices(names: list[str]) -> str:
    """Whose material is in the archive, and what goes along with it."""
    from moody_sound.cinema import book, credits

    used: dict[str, list[str]] = {}
    for name in names:
        for source in credits.of(book.sound(name)):
            used.setdefault(source.id, []).append(name)
    rows = ["These film sounds were made by Moody from the material below. They may be used in any piece, sold or not, and changed."]
    for key, ids in used.items():
        source = credits.sources()[key]
        said = [line for line in (source.page, source.credit and f"A piece with one of them in it has to show: {source.credit}", source.notice) if line]
        rows.append("\n".join([f"{source.title}: {source.license}", *said, f"In {', '.join(ids)}."]))
    return "\n\n".join([*rows, (HERE / "MIT.txt").read_text(encoding="utf-8").strip()]) + "\n"


def archive(path: Path, files: dict[str, bytes]) -> str:
    """Writes a zip with sorted names and one fixed time, and gives its SHA-256."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(path, "w", zipfile.ZIP_STORED) as out:
        for name in sorted(files):
            out.writestr(zipfile.ZipInfo(name, (1980, 1, 1, 0, 0, 0)), files[name])
    return hashlib.sha256(path.read_bytes()).hexdigest()


def written(entries: list[dict[str, Any]]) -> str:
    """The entries as the page's own lists are laid out, a line for each field."""
    rows = [",\n".join(f"    {json.dumps(key)}: {json.dumps(value, ensure_ascii=False)}" for key, value in entry.items()) for entry in entries]
    return "[\n" + ",\n".join(f"  {{\n{row}\n  }}" for row in rows) + "\n]\n"


def pin(version: str, sha256: str) -> None:
    """Names the archive in the catalog, before the app's own build, and changes nothing else of the file."""
    text = CATALOG.read_text(encoding="utf-8")
    app = next(app for app in json.loads(text)["apps"] if app["id"] == "scoreroom")
    held = app.get("bank")
    if held is not None:
        text = text.replace(held["sha256"], sha256)
    if held is None or held["version"] != version:
        start = text.index('"id": "scoreroom"')
        place = text.index('"browser"', start)
        row = f'"bank": {{\n        "version": "{version}",\n        "sha256": "{sha256}"\n      }},\n      '
        first = text.index('"bank"', start) if held is not None else place
        text = text[:first] + row + text[place:]
    if next(app for app in json.loads(text)["apps"] if app["id"] == "scoreroom")["bank"] != {"version": version, "sha256": sha256}:
        raise SystemExit("moody/catalog.json is not laid out as this expects: write the pin by hand")
    CATALOG.write_text(text, encoding="utf-8")


def main() -> int:
    """Builds the bank."""
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n", 1)[0])
    parser.add_argument("--pin", action="store_true", help="write the archive's hash into the catalog")
    parser.add_argument("--jobs", type=int, default=2, help="how many sounds are made at once")
    parser.add_argument("--only", nargs="+", default=[], metavar="ID", help="try these, and write nothing")
    args = parser.parse_args()
    said = listed()
    jobs = [(name, family) for family, names in said["families"].items() for name in names if not args.only or name in args.only]
    entries: list[dict[str, Any]] = []
    files: dict[str, bytes] = {}
    wrong = 0
    with ProcessPoolExecutor(args.jobs) as pool:
        for entry, data, faults in pool.map(made, jobs):
            print(f"{entry['id']:20s} {len(data) / 1000:6.0f} kB  {entry['measured']['seconds']:5.1f} s  {'; '.join(faults) or 'no fault'}", flush=True)
            entries.append(entry)
            files[entry["recording"]["file"]] = data
            wrong += bool(faults)
    if args.only:
        return 1 if wrong else 0
    files["NOTICES.txt"] = notices([entry["id"] for entry in entries]).encode()
    size = sum(map(len, files.values()))
    if wrong or size > LIMIT:
        print(f"{wrong} sounds are at fault" if wrong else f"{size} bytes are over the {LIMIT} the bank may have", file=sys.stderr)
        return 1
    name = f"scoreroom-bank-{said['version']}.zip"
    sha256 = archive(ARCHIVES / name, files)
    INDEX.write_text(written(entries), encoding="utf-8")
    if args.pin:
        pin(said["version"], sha256)
    print(f"{len(entries)} sounds, {size / 1e6:.2f} MB: {name}, SHA-256 {sha256}{', pinned' if args.pin else ''}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
