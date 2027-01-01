# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""What the image's build makes of the recordings: samples for our own instruments, and SFZ files for the score player's.

    python -m moody_sound.libraries.prepare samples INSTRUMENTS RAW OUT
    python -m moody_sound.libraries.prepare recorded OUT
    python -m moody_sound.libraries.prepare used OUT KEEP
    python -m moody_sound.libraries.prepare index

`samples` makes what `instruments/samples.txt` lists, from the files
`sound.lock` names and the recordings `cutroom score` has: trimmed to where
they start, brought to one loudness, and stored as FLAC. Some are run
backward, and some are held still by `stretch`, in a loop without a seam.

`recorded` writes an SFZ file for each instrument of `cutroom score` that was
recorded, so a sampler in SoundCraft or `moody-sound play` plays the same
recordings at the same pitch, loop, and strength; the files are not copied.

`used` copies to KEEP only the recordings the instruments of OUT name, for a
machine that has no score player.
"""

from __future__ import annotations

import json
import math
import os
import re
import shutil
import sys
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import numpy as np

from moody_sound.libraries import index, places, stretch

LOUD = -20.0
"""The level every sample is brought to, over its loudest 0.4 s, in dBFS."""
CEILING = -1.0
REFERENCE = -16.0
"""What a recorded instrument's SFZ file takes off each region, so that a chord stays under full level."""
DEFAULTS = {"start": 0.0, "end": 1e9, "seconds": 16.0, "window": 0.5}


@dataclass(frozen=True)
class Recipe:
    """One line of `samples.txt`."""

    name: str
    how: str
    source: str
    options: dict[str, float] = field(default_factory=dict)


def recipes(path: Path) -> list[Recipe]:
    """Every line of a `samples.txt`.

    Raises:
        ValueError: A line cannot be read.
    """
    found = []
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip() or line.startswith("#"):
            continue
        parts = [part.strip() for part in line.split("|")]
        if len(parts) not in (3, 4) or parts[1] not in ("copy", "reverse", "freeze"):
            raise ValueError(f"{path.name} line {number} is not NAME | HOW | SOURCE | OPTIONS")
        options = dict(option.split("=") for option in (parts[3].split() if len(parts) == 4 else ()))
        if unknown := set(options) - set(DEFAULTS):
            raise ValueError(f"{path.name} line {number} has an option that is not known: {', '.join(unknown)}")
        found.append(Recipe(*parts[:3], {name: float(value) for name, value in options.items()}))
    return found


def onset(sound: np.ndarray, rate: int) -> int:
    """Where a recording starts: 2 ms before it first comes within 40 dB of its loudest."""
    over = np.abs(sound).max(axis=0) > np.abs(sound).max() * 0.01
    return max(0, int(np.argmax(over)) - int(0.002 * rate))


def leveled(sound: np.ndarray, rate: int) -> np.ndarray:
    """A sound at the level every sample has, with no sample over the ceiling."""
    power = np.mean(np.square(sound, dtype=np.float64), axis=0)
    span = min(len(power), int(0.4 * rate))
    running = np.cumsum(np.concatenate([[0.0], power]))
    loudest = math.sqrt(max((running[span:] - running[:-span]).max() / span, 1e-12))
    gain = min(10 ** (LOUD / 20) / loudest, 10 ** (CEILING / 20) / max(float(np.abs(sound).max()), 1e-9))
    return (sound * gain).astype(np.float32)


def made(recipe: Recipe, sound: np.ndarray, rate: int) -> np.ndarray:
    """What a recipe makes of its source."""
    options = {**DEFAULTS, **recipe.options}
    sound = sound[:, onset(sound, rate) :]
    sound = sound[:, int(options["start"] * rate) : int(min(options["end"] * rate, sound.shape[1]))]
    if recipe.how == "freeze":
        return leveled(stretch.stretch(sound, options["seconds"] * rate / sound.shape[1], options["window"], loop=True, rate=rate), rate)
    sound = sound.copy()
    fade = min(sound.shape[1], int((0.3 if options["end"] < 1e9 else 0.02) * rate))
    sound[:, -fade:] *= np.linspace(1, 0, fade, dtype=np.float32) ** 2
    if recipe.how == "reverse":
        sound = sound[:, ::-1]
    return leveled(sound, rate)


def _make(job: tuple[Recipe, str, str]) -> str:
    """Makes one sample's file."""
    recipe, source, out = job
    from pedalboard.io import AudioFile

    with AudioFile(source) as file:
        sound, rate = file.read(file.frames), int(file.samplerate)
    with AudioFile(out, "w", rate, sound.shape[0] if recipe.how != "freeze" else 2, bit_depth=16) as file:
        file.write(made(recipe, sound, rate))
    return out


def samples(listing: Path, raw: Path, out: Path) -> int:
    """Makes every sample `samples.txt` lists, those made of others last; a machine that lacks the recordings is an error."""
    known = recipes(listing)
    names = {recipe.name for recipe in known}
    out.mkdir(parents=True, exist_ok=True)

    def source(recipe: Recipe) -> Path:
        if recipe.source in names:
            return out / f"{recipe.source}.flac"
        if recipe.source.startswith("recorded/"):
            return places.RECORDED / recipe.source.removeprefix("recorded/")
        return raw / recipe.source

    with ProcessPoolExecutor(os.cpu_count()) as pool:
        for of_others in (False, True):
            jobs = [(recipe, str(source(recipe)), str(out / f"{recipe.name}.flac")) for recipe in known if (recipe.source in names) == of_others]
            list(pool.map(_make, jobs))
    return len(known)


def _region(zone: dict[str, Any], made: dict[str, Any], keys: tuple[int, int], speeds: tuple[int, int], gain: float) -> str:
    """One zone of a recorded instrument as an SFZ region."""
    center = round(zone["pitch"])
    words = [f"sample={zone['file']}", f"lokey={keys[0]} hikey={keys[1]}", f"lovel={speeds[0]} hivel={speeds[1]}", f"pitch_keycenter={center}"]
    if tune := round((center - zone["pitch"]) * 100):
        words.append(f"tune={tune}")
    if not zone.get("tracking", 1):
        words.append("pitch_keytrack=0")
    words.append(f"volume={gain + REFERENCE:.1f}")
    if zone["onset"]:
        words.append(f"offset={zone['onset']}")
    rings = keys[0] >= made.get("undamped", 128) or made.get("hits") and keys[0] not in made.get("rolls", ())
    if "loop" in zone:
        words.append(f"loop_mode=loop_continuous loop_start={zone['loop'][0]} loop_end={zone['loop'][1] - 1}")
    elif rings:
        words.append("loop_mode=one_shot")
    return "<region> " + " ".join(words)


def recorded(out: Path) -> int:
    """Writes the SFZ files of the recorded instruments, and says how many there are."""
    instruments = json.loads((places.RECORDED / "index.json").read_text(encoding="utf-8"))["instruments"]
    out.mkdir(parents=True, exist_ok=True)
    count = 0
    for name, made in instruments.items():
        if made.get("program") is not None:
            continue
        parts = json.loads((places.RECORDED / made["file"]).read_text(encoding="utf-8"))
        runs: dict[tuple[int, int, int], list[tuple[int, float]]] = {}
        for key, rows in parts["keys"].items():
            for soft, loud, zone, gain in rows:
                runs.setdefault((zone, soft, loud), []).append((int(key), gain))
        regions = []
        for (zone, soft, loud), keys in runs.items():
            for first, last, gain in _spans(sorted(keys), made.get("undamped", 128)):
                regions.append((first, soft, _region(parts["zones"][zone], made, (first, last), (soft, loud), gain)))
        folder = os.path.relpath(places.RECORDED, out)
        curve = " ".join(f"amp_velcurve_{speed}={(speed / 127) ** (made['dynamics'] / 20):.3f}" for speed in (1, 32, 64, 96, 127))
        head = [f"// name: {name}", f"// category: {made['family']}", f"// range: {made['low']}-{made['high']}", f"// key: {_middle(made)}", f"// about: {made['about']}"]
        if made.get("hits"):
            head.append("// sounds: " + ", ".join(f"{hit} {key}" for hit, key in made["hits"].items()))
        body = [f"<control> default_path={folder}/", f"<global> {curve}", f"ampeg_release={made['release']:g}"]
        lines = [line for *_, line in sorted(regions)]
        (out / f"{name.replace(' ', '-')}.sfz").write_text("\n".join([*head, "", *body, "", *lines, ""]), encoding="utf-8")
        count += 1
    return count


def _middle(made: dict[str, Any]) -> int:
    """A key an instrument sounds on: middle C, the nearest it has, or the first sound of a kit."""
    return next(iter(made["hits"].values())) if made.get("hits") else min(max(60, made["low"]), made["high"])


def _spans(keys: list[tuple[int, float]], undamped: int) -> list[tuple[int, int, float]]:
    """Neighboring keys as one span with their mean gain, parted where the dampers of a piano end."""
    spans: list[list[tuple[int, float]]] = []
    for key, gain in keys:
        if spans and key == spans[-1][-1][0] + 1 and key != undamped:
            spans[-1].append((key, gain))
        else:
            spans.append([(key, gain)])
    return [(span[0][0], span[-1][0], sum(gain for _, gain in span) / len(span)) for span in spans]


def used(out: Path, keep: Path) -> int:
    """Copies the recordings that the instruments in a folder name, and the notices they came with."""
    files = set()
    for path in sorted(out.glob("*.sfz")):
        text = path.read_text(encoding="utf-8")
        base = re.search(r"default_path=(\S+)", text)
        files |= {((path.parent / (base[1] if base else "")) / name).resolve() for name in re.findall(r"sample=(\S+\.(?:flac|ogg))", text)}
    root = places.RECORDED.resolve()
    wanted = [file for file in files if file.is_relative_to(root)]
    wanted += [file for file in (root / "licenses").rglob("*") if file.is_file()]
    for file in wanted:
        target = keep / file.relative_to(root)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(file, target)
    return len(wanted)


def main(argv: list[str]) -> int:
    """Runs one step of the build, and says what it made."""
    step, rest = argv[0], [Path(word) for word in argv[1:]]
    if step == "samples":
        print(f"{samples(rest[0], rest[1], rest[2])} samples")
    elif step == "recorded":
        print(f"{recorded(rest[0])} recorded instruments")
    elif step == "used":
        print(f"{used(rest[0], rest[1])} recordings kept")
    elif step == "index":
        print(json.dumps(index.build()))
    else:
        print(f"no step named {step}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
