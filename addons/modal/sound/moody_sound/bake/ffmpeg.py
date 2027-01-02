# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""FFmpeg commands at every frame, and the filters they move.

`sendcmd` sets a filter's option at a second. The commands are written a
quarter of a frame early, so each is in force when its own frame comes and
none of the rounding of a file's timestamps moves it by one. A value that
stays is not written again.

A lane goes to one of `KNOWN` by its name or by `--bind`, or to any option
that takes commands (`--bind x=vibrance.intensity`): those `ffmpeg -h
filter=NAME` marks with a T. `zoom` needs the picture's size (`--size`, or
the video given with `--into`). `volume` moves the sound, in a file of its
own for the sound's filters.
"""

from __future__ import annotations

from pathlib import Path
from shlex import quote

import numpy as np

from moody_sound import media
from moody_sound.bake import Baked, Written
from moody_sound.cli import Wrong

ABOUT = "a sendcmd file and its filters: brightness, contrast, saturation, gamma, hue, dim, opacity, zoom, rotate, blur, exposure, warmth, split, volume"
ENDING = ".cmd"
KNOWN = {
    "brightness": "eq.brightness",
    "contrast": "eq.contrast",
    "saturation": "eq.saturation",
    "gamma": "eq.gamma",
    "hue": "hue.h",
    "dim": "colorchannelmixer.rr+gg+bb",
    "opacity": "colorchannelmixer.aa",
    "zoom": "scale.width+height",
    "scale": "scale.width+height",
    "rotate": "rotate.a",
    "blur": "gblur.sigma",
    "exposure": "exposure.exposure",
    "warmth": "colortemperature.temperature",
    "split": "rgbashift.rh-bh",
    "volume": "volume.volume",
}
"""What a lane may be called, and the option it then is; `+` sets several alike, `-` the second the other way."""
WHOLE = ("rgbashift",)
"""The filters whose options are whole pixels."""
ORDER = ("scale", "rotate", "gblur", "rgbashift", "colortemperature", "exposure", "eq", "hue", "colorchannelmixer")
"""The order the filters run in where several are moved."""


def sizes(baked: Baked) -> tuple[int, int]:
    """The picture's size, which a zoom is cut back to."""
    if baked.size:
        return baked.size
    if baked.into:
        video = media.open_video(baked.into)
        return video.width, video.height
    raise Wrong("a zoom is cut back to the picture's size: give --size 1920x1080, or the video as --into FILE")


def settings(place: str, value: float, size: tuple[int, int] | None) -> list[tuple[str, str]]:
    """The options a place has, each with its text for a value."""
    filter_name, _, option = place.partition(".")
    if filter_name == "scale" and size:
        return [("width", str(round(size[0] * value / 2) * 2)), ("height", str(round(size[1] * value / 2) * 2))]
    shown = str(round(value)) if filter_name in WHOLE else f"{value:.5g}"
    other = str(-round(value)) if filter_name in WHOLE else f"{-value:.5g}"
    first, minus, second = option.partition("-")
    return [(one, shown) for one in first.split("+")] + ([(second, other)] if minus else [])


def commands(baked: Baked, lanes: dict[str, str], size: tuple[int, int] | None) -> tuple[str, dict[str, dict[str, str]]]:
    """The commands over time, and each filter with the options it starts with."""
    lines: dict[int, list[str]] = {}
    filters: dict[str, dict[str, str]] = {}
    for name, place in lanes.items():
        filter_name = place.partition(".")[0]
        last: list[tuple[str, str]] = []
        for frame, value in enumerate(baked.values[name].tolist()):
            made = settings(place, value, size)
            if frame == 0:
                taken = filters.setdefault(filter_name, {})
                if twice := [option for option, _ in made if option in taken]:
                    raise Wrong(f"two lanes move {filter_name}.{twice[0]}; put them on one another in one lane")
                taken |= dict(made)
            elif made != last:
                lines.setdefault(frame, []).extend(f"{filter_name}@sound {option} {text}" for option, text in made)
            last = made
    text = "".join(f"{(frame - 0.25) / baked.fps:.6f} {', '.join(lines[frame])};\n" for frame in sorted(lines))
    return text or f"{baked.frames / baked.fps + 3600:.0f} {next(iter(filters))}@sound {' '.join(next(iter(next(iter(filters.values())).items())))};\n", filters


def quoted(path: Path) -> str:
    """A path inside a filter's options."""
    made = "".join("\\" + sign if sign in "\\':" else sign for sign in path.as_posix())
    return "".join("\\" + sign if sign in "\\'[],;" else sign for sign in made)


def chain(filters: dict[str, dict[str, str]], path: Path, size: tuple[int, int] | None, sender: str) -> str:
    """The filters as one chain, the sender of the commands first."""
    parts = [f"{sender}=f={quoted(path)}"]
    for name in sorted(filters, key=lambda name: ORDER.index(name) if name in ORDER else len(ORDER)):
        options = ":".join(f"{option}={text}" for option, text in filters[name].items())
        if name == "colorchannelmixer" and "aa" in filters[name]:
            parts.append("format=rgba")
        if name == "scale" and size:
            parts.append(f"scale@sound={options.replace('width', 'w').replace('height', 'h')}:eval=frame:flags=bicubic,crop={size[0]}:{size[1]},setsar=1")
        else:
            parts.append(f"{name}@sound={options}" + (":eval=frame" if name in ("eq", "volume") else ""))
    return ",".join(parts)


def write(baked: Baked, out: Path) -> Written:
    """Writes the commands and the filters, the sound's apart from the picture's."""
    places = {name: KNOWN.get(baked.place(name), baked.place(name)) for name in baked.values}
    for name, place in places.items():
        if "." not in place:
            raise Wrong(f"FFmpeg has no {place}; call the lane one of {', '.join(KNOWN)}, or --bind {name}=FILTER.OPTION")
    sound = {name: place for name, place in places.items() if place.startswith("volume.")}
    picture = {name: place for name, place in places.items() if name not in sound}
    written: Written = []
    zoomed = [name for name, place in picture.items() if place.startswith("scale.")]
    size = sizes(baked) if zoomed else None
    for name in zoomed:
        if float(np.min(baked.values[name])) < 1:
            raise Wrong(f"{name} goes down to {np.min(baked.values[name]):g}, and a zoom under 1 leaves the picture's edges empty: keep it at 1 or over")
    options = []
    for lanes, path, sender, flag in ((picture, out, "sendcmd", "-vf"), (sound, out.with_name(f"{out.stem}-sound{out.suffix}"), "asendcmd", "-af")):
        if not lanes:
            continue
        text, filters = commands(baked, lanes, size)
        path.write_text(text, encoding="utf-8")
        beside = path.with_suffix(".filter")
        made = chain(filters, path, size, sender)
        beside.write_text(made + "\n", encoding="utf-8")
        written += [(path, f"{text.count(';')} changes over {baked.frames} frames"), (beside, made)]
        options.append(f'{flag} "$(cat {quote(str(beside))})"')
    source = quote(media.address(baked.into)) if baked.into else "IN.mp4"
    from_start = f" -ss {baked.start:g}" if baked.start else ""
    keep = "" if sound else " -c:a copy"
    written.append((out, f"ffmpeg{from_start} -i {source} {' '.join(options)}{keep} -pix_fmt yuv420p OUT.mp4   (run in {Path.cwd()})"))
    return written
