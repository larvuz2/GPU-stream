# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Make a motion-graphics video drawn in code, every piece landing on a word of the voice.

    cutroom motion styles                                   the styles, one line each
    cutroom motion kinds STYLE                              the element kinds a style takes, with their fields
    cutroom motion new STYLE --name NAME [--horizontal] [--from TIMING.json]
                                                            motion/NAME/scene.json: a skeleton, or (words) a first draft
    cutroom motion time motion/NAME --voice FILE --script FILE.txt [--lang en] [--words WORDS.json]
                                                            motion/NAME/timing.json: every script word with its time
    cutroom motion check motion/NAME                        problems, one a line; status 1 on any
    cutroom motion stills motion/NAME [--count 12 | --at F,F,...] [--glimpse]
                                                            motion/NAME/stills.jpg, a labeled contact sheet
    cutroom motion render motion/NAME [--glimpse] [--workers N]
                                                            motion/NAME/NAME.mp4 with the voice and sound mixed;
                                                            refused, with the problems, while `check` finds any
    cutroom motion piece PICTURE --look halftone|paper|silhouette --out FILE.png
                                                            a picture as a cut-out piece for a scene
    cutroom motion preview STYLE [--horizontal] [--at F,F,...] --out FILE.jpg
                                                            a style's built-in demo as a contact sheet
    cutroom motion icons QUERY [--limit 8]                  line icons whose names match, for the sketch style

A video is a folder, `motion/NAME`, holding `scene.json` (the style, the
camera, the beats, and every element with the cue it lands on), the voice,
and `timing.json` (when each word is said). The work goes in this order:

1. `new` makes the scene; `time` hears the voice and aligns it to the
   script, so every written word has a frame (a misheard word still maps;
   `time` lists the words it guessed).
2. Write the beats and the camera plan, then the elements. Every element
   has `at` and `until` cues: `{"word": "harbor", "nth": 0, "off": -2}`
   (`nth` counts repeats from 0, `off` is frames), `{"frame": n}`,
   `{"time": s}`, `"start"`, or `"end"`. Colors are the style's roles.
3. `check` until it prints nothing: unknown words, missing ends, pieces
   that do not draw, numbers out of bounds, unknown sounds and files that
   are not plain audio, text off the frame, within the margin every frame
   keeps (6% of its short side, 65 px at 1080), or in a vertical frame's
   unsafe bands (the top tenth, the bottom fifth), and stretches over
   1.5 s where nothing moves.
4. `stills` and look at the sheet; fix; `render --glimpse` for a quick look
   at half size; then `render`.

There is no length limit: a video lasts as long as its voice plus the
scene's `tail` (1.3 s), and memory does not grow with it. `render` runs
`check` first and, on any problem, prints them as `check` does and ends
with status 1 before it writes anything; otherwise it prints its estimated
minutes, then its progress. The finished file passes `cutroom check FILE
--any-length`.

`kinds STYLE` is the manual of every element kind: read it before writing
a scene. The styles' own guides are in the motion skill's references.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import sys
from pathlib import Path

from motionkit import render as rendering
from motionkit.elements import doc_of, info_of, kinds_for
from motionkit.spec import DEFAULTS, SpecError, confined, load, written
from motionkit.styles import all_styles, failed, get_style

MOTION = Path("motion")


def parse_frames(value: str) -> list[int]:
    """A `--at` argument: frame numbers separated by commas."""
    try:
        return [int(v) for v in value.split(",") if v.strip()]
    except ValueError:
        raise argparse.ArgumentTypeError(f"{value!r} is not frames such as 12,40,96") from None


def style_or_exit(name: str):
    """A style by name, or the script ends naming the styles there are."""
    try:
        return get_style(name)
    except KeyError as e:
        sys.exit(e.args[0])


def scene_folder(value: str) -> Path:
    """A scene folder as given (`motion/NAME`), or `motion/NAME` for a bare name."""
    p = Path(value)
    if not p.exists() and not p.parts[0] == MOTION.name and (MOTION / p).exists():
        return MOTION / p
    return p


def write_json(path: Path, value: object) -> Path:
    """Write JSON as the scene files are kept, one space an indent, through `spec.written`."""
    return written(path, lambda temp: temp.write_text(json.dumps(value, ensure_ascii=False, indent=1) + "\n", encoding="utf-8"))


def cmd_styles(_: argparse.Namespace) -> None:
    """Print every style, one line each, and any that failed to load."""
    for name, style in sorted(all_styles().items()):
        print(f"  {name:8} {style.title}: {style.summary}")
    for name, error in failed().items():
        print(f"  {name:8} FAILED TO LOAD: {error}")


def cmd_kinds(a: argparse.Namespace) -> None:
    """Print a style's kinds with their manuals, its palette roles, and its props."""
    style = style_or_exit(a.style)
    print(f"{style.title} ({style.name}): {style.summary}\n")
    print("Colors: " + ", ".join(f"{r} {style.palette.hex(r)}" for r in style.palette.roles))
    if style.props:
        print("Props: " + ", ".join(sorted(style.props)))
    own = set(style.kinds)
    for name, fn in sorted(kinds_for(style).items(), key=lambda kv: (kv[0] not in own, kv[0])):
        info = info_of(fn)
        where = "this style" if name in own else "shared"
        print(f"\n## {name}  ({where}; arrives: {info.arrive}; sound: {info.sound or 'none'}; {'keeps its screen size' if info.fixed else 'scales with the world'})")
        print(doc_of(fn))


def cmd_new(a: argparse.Namespace) -> None:
    """Write a new scene: the style's draft from a timing, or its skeleton, with the voice that timing was heard from."""
    style = style_or_exit(a.style)
    size = (1920, 1080) if a.horizontal else (1080, 1920)
    folder = confined(MOTION / a.name)
    target = folder / "scene.json"
    if target.exists() and not a.force:
        sys.exit(f"{target} exists; --force replaces it")
    folder.mkdir(parents=True, exist_ok=True)
    if a.source:
        if style.draft is None:
            sys.exit(f"the {style.name} style makes no draft from a timing; start from its skeleton")
        source = confined(a.source)
        timing = json.loads(source.read_text(encoding="utf-8"))
        scene = style.draft(timing, size, a.name)
        if source.parent != folder:
            written(folder / "timing.json", lambda temp: shutil.copyfile(source, temp))
    else:
        scene = {k: v for k, v in DEFAULTS.items()}
        scene.update({"style": style.name, "size": f"{size[0]}x{size[1]}"})
        scene["beats"] = [{"at": "start", "title": "Hook"}]
        scene["elements"] = [
            {"id": "title", "kind": "card", "at": "start", "until": {"frame": 90}, "lines": ["Your title"]},
        ]
        if style.skeleton is not None:
            scene.update(style.skeleton(size))
    scene["style"] = style.name
    said = confined(a.source) if a.source else folder / "timing.json"
    heard_from = json.loads(said.read_text(encoding="utf-8")).get("voice") if said.exists() else None
    if isinstance(heard_from, str):
        scene["voice"] = os.path.relpath(confined(heard_from, said.parent), folder)
    target = write_json(target, scene)
    print(target)
    print(f"{len(scene.get('elements', []))} elements, {len(scene.get('beats', []))} beats; next: cutroom motion check {folder}")


def cmd_time(a: argparse.Namespace) -> None:
    """Hear the voice, align it to the script, and write `timing.json`; list the words it had to guess."""
    from motionkit.timing import make_timing, misheard

    folder = confined(scene_folder(a.folder))
    folder.mkdir(parents=True, exist_ok=True)
    script = confined(a.script).read_text(encoding="utf-8") if a.script else None
    voice = confined(a.voice) if a.voice else None
    if voice is not None and not voice.exists():
        sys.exit(f"{voice} not found")
    timing = make_timing(voice, script, language=a.lang, words_file=a.words, model=a.model)
    if voice is not None:
        timing["voice"] = os.path.relpath(voice, folder)
    out = write_json(folder / "timing.json", timing)
    scene_file = folder / "scene.json"
    if voice is not None and scene_file.exists():
        scene = json.loads(scene_file.read_text(encoding="utf-8"))
        try:
            present = bool(scene.get("voice")) and confined(scene["voice"], folder).exists()
        except SpecError:
            present = False
        if not present:
            scene["voice"] = timing["voice"]
            write_json(scene_file, scene)
            print(f"scene.json: voice set to {timing['voice']}")
    words = timing["words"]
    print(f"{out}: {len(words)} words from {timing['source']}, {timing.get('duration', 0):.1f} s")
    guessed = misheard(timing)
    if guessed:
        print(f"{len(guessed)} words guessed (check cues on them):")
        for line in guessed:
            print("  " + line)


def cmd_check(a: argparse.Namespace) -> None:
    """Print every problem with a scene and exit 1 on any."""
    problems = rendering.check(scene_folder(a.folder))
    for p in problems:
        print(p)
    if problems:
        sys.exit(1)
    print("no problems")


def cmd_stills(a: argparse.Namespace) -> None:
    """Draw a contact sheet of a scene's frames."""
    folder = scene_folder(a.folder)
    scene = load(folder)
    title = f"{folder.name}  {scene.W}x{scene.H}  {scene.frames} frames  {scene.frames / scene.fps:.1f} s"
    width = (rendering.TILE_WIDTH_VERTICAL if scene.H > scene.W else rendering.TILE_WIDTH_HORIZONTAL) // 2 if a.glimpse else None
    print(rendering.stills(scene, a.out or folder / "stills.jpg", a.at, a.count, title, tile_width=width))


def cmd_render(a: argparse.Namespace) -> None:
    """Render the video."""
    print(rendering.render(scene_folder(a.folder), glimpse=a.glimpse, workers=a.workers))


def cmd_piece(a: argparse.Namespace) -> None:
    """Make a picture a cut-out piece."""
    from motionkit.pictures import PictureError, make_piece

    try:
        out = make_piece(a.picture, a.look, a.out, size=a.size)
    except PictureError as e:
        sys.exit(str(e))
    print(out)


def cmd_preview(a: argparse.Namespace) -> None:
    """Render a style's demo as a contact sheet."""
    style = style_or_exit(a.style)
    out = rendering.preview(style, a.out, horizontal=a.horizontal, frames=a.at, count=a.count)
    print(out)


def cmd_icons(a: argparse.Namespace) -> None:
    """List the line icons whose names best match a query."""
    from motionkit.icons import find_icons

    found = find_icons(a.query, a.limit)
    if not found:
        sys.exit(f"no icon matches {a.query!r}")
    for name in found:
        print(name)


def main() -> None:
    """Parse the subcommand and run it."""
    ap = argparse.ArgumentParser(prog="cutroom motion", description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="command", required=True)
    sub.add_parser("styles", help="the styles").set_defaults(run=cmd_styles)
    p = sub.add_parser("kinds", help="a style's element kinds and their fields")
    p.add_argument("style")
    p.set_defaults(run=cmd_kinds)
    p = sub.add_parser("new", help="a new scene")
    p.add_argument("style")
    p.add_argument("--name", required=True)
    p.add_argument("--horizontal", action="store_true", help="1920x1080 instead of 1080x1920")
    p.add_argument("--from", dest="source", help="a timing.json to draft the whole scene from (words)")
    p.add_argument("--force", action="store_true", help="replace an existing scene")
    p.set_defaults(run=cmd_new)
    p = sub.add_parser("time", help="word times from the voice, aligned to the script")
    p.add_argument("folder")
    p.add_argument("--voice", help="the voice-over")
    p.add_argument("--script", help="the written script, a text file")
    p.add_argument("--lang", default=None, help="the language spoken (en, es, ...)")
    p.add_argument("--words", help="a `cutroom words --out` file to use instead of hearing the voice again")
    p.add_argument("--model", default="medium", choices=["small", "medium"])
    p.set_defaults(run=cmd_time)
    p = sub.add_parser("check", help="problems with a scene")
    p.add_argument("folder")
    p.set_defaults(run=cmd_check)
    p = sub.add_parser("stills", help="a contact sheet of a scene")
    p.add_argument("folder")
    p.add_argument("--count", type=int, default=12)
    p.add_argument("--at", type=parse_frames, help="frames to show, such as 12,40,96")
    p.add_argument("--glimpse", action="store_true", help="smaller tiles")
    p.add_argument("--out", help="where to write the sheet (default motion/NAME/stills.jpg)")
    p.set_defaults(run=cmd_stills)
    p = sub.add_parser("render", help="the video, once check finds no problem")
    p.add_argument("folder")
    p.add_argument("--glimpse", action="store_true", help="half size, quickest encoder")
    p.add_argument("--workers", type=int, default=None, help="processes (default and most: the CPUs this process may use, and what its free memory holds)")
    p.set_defaults(run=cmd_render)
    p = sub.add_parser("piece", help="a picture as a cut-out piece")
    p.add_argument("picture")
    p.add_argument("--look", choices=["halftone", "paper", "silhouette"], default="halftone")
    p.add_argument("--out", required=True)
    p.add_argument("--size", type=int, default=None, help="px of the longer side")
    p.set_defaults(run=cmd_piece)
    p = sub.add_parser("preview", help="a style's demo as a contact sheet")
    p.add_argument("style")
    p.add_argument("--horizontal", action="store_true")
    p.add_argument("--at", type=parse_frames, help="frames to show")
    p.add_argument("--count", type=int, default=12)
    p.add_argument("--out", required=True)
    p.set_defaults(run=cmd_preview)
    p = sub.add_parser("icons", help="line icons matching a query")
    p.add_argument("query")
    p.add_argument("--limit", type=int, default=8)
    p.set_defaults(run=cmd_icons)
    a = ap.parse_args()
    try:
        a.run(a)
    except rendering.RenderError as e:
        sys.exit(f"render failed: {e}")
    except SpecError as e:
        print("\n".join(e.problems))
        sys.exit(1)


if __name__ == "__main__":
    main()
