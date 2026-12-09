# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Make a motion-graphics video drawn in code, every piece landing on a word of the voice.

    cutroom motion styles                                   the built-in and the project's styles, one line each
    cutroom motion kinds STYLE                              the element kinds a style takes, with their fields
    cutroom motion style new NAME [--base STYLE] [--code]   motion/styles/NAME.json (and NAME.py): a style to edit
    cutroom motion style from PICTURE [PICTURE ...] --name NAME [--base STYLE]
                                                            motion/styles/NAME.json measured from reference pictures
    cutroom motion style show NAME                          a style as it resolved: palette, fonts, settings, kinds
    cutroom motion directions motion/NAME --styles A,B,C [--at F,F,...] [--count 4] [--out DIR]
                                                            the same scene's frames in each style, to choose a look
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

A style is a built-in (`words`, `board`, `sketch`, `map`, `chart`,
`theater`, `shadow`) or the project's own: `motion/styles/NAME.json`, a
style as data (a base, a palette by role, fonts, grain, motion settings, a
background, defaults per kind), with an optional `NAME.py` beside it for
new kinds or a world (`motionkit.project`). A scene names either the same
way, and every command takes either. `style from` measures a first one
from the person's pictures; `directions` draws one scene in several styles
so the person can choose before the work starts, with made-up timing where
the scene has no voice yet.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import sys
from pathlib import Path

from motionkit import render as rendering
from motionkit.core import FONT_USES
from motionkit.elements import doc_of, info_of, kinds_for
from motionkit.spec import DEFAULTS, SpecError, confined, load, written
from motionkit.styles import builtin_styles, failed, get_style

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
    """Print every style, built-in then the project's, one line each, and any that failed to load.

    A project style is listed from its JSON alone (`project.summary_of`): listing runs no style's Python,
    so a project from elsewhere can be looked at before its code is read.
    """
    from motionkit.project import project_names, summary_of
    from motionkit.spec import SpecError

    for name, style in sorted(builtin_styles().items()):
        print(f"  {name:8} {style.title}: {style.summary}")
    for name, error in failed().items():
        print(f"  {name:8} FAILED TO LOAD: {error}")
    try:
        names = project_names()
    except SpecError as e:
        sys.exit(e.problems[0])
    for name in names:
        try:
            title, summary, code = summary_of(name)
        except KeyError as e:
            print(f"  {name:8} (project) DOES NOT READ: {str(e.args[0]).strip().splitlines()[-1]}  (`cutroom motion style show {name}` gives the whole error)")
            continue
        print(f"  {name:8} (project{', with code' if code else ''}) {title}: {summary}")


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
        print(f"\n## {name}  ({where}; arrives: {info.arrive}; leaves: {info.leave}; sound: {info.sound or 'none'}; {'keeps its screen size' if info.fixed else 'scales with the world'})")
        print(doc_of(fn))


def cmd_new(a: argparse.Namespace) -> None:
    """Write a new scene: the style's draft from a timing, or its skeleton, with the voice that timing was heard from."""
    style = style_or_exit(a.style)
    size = (1920, 1080) if a.horizontal else (1080, 1920)
    if a.name in ("styles", "directions"):
        sys.exit(f"motion/{a.name} holds the project's {'styles' if a.name == 'styles' else 'sheets of directions from several scenes'}; give the scene another name")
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
    """Hear the voice, align it to the script, and write `timing.json`; list the words it had to guess.

    Without a voice the timing is made up from the script at a speaking pace,
    or spread over `--seconds`, so a scene can be drafted to a length first.
    """
    from motionkit.timing import make_timing, misheard

    folder = confined(scene_folder(a.folder))
    folder.mkdir(parents=True, exist_ok=True)
    script = confined(a.script).read_text(encoding="utf-8") if a.script else None
    voice = confined(a.voice) if a.voice else None
    if voice is not None and not voice.exists():
        sys.exit(f"{voice} not found")
    if a.seconds is not None and (voice is not None or a.words):
        sys.exit("--seconds drafts made-up timing; with a voice the timing is what was said")
    if a.seconds is not None and not 1 <= a.seconds <= 600:
        sys.exit("--seconds takes a length from 1 to 600")
    timing = make_timing(voice, script, language=a.lang, words_file=a.words, model=a.model, seconds=a.seconds)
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


def cmd_style_new(a: argparse.Namespace) -> None:
    """Write a project style to edit: every field filled in from its base with a note on each, and with `--code` a Python file with one example kind."""
    from motionkit.project import PLAIN, STYLES_FOLDER, completed

    style_name_or_exit(a.name)
    base = style_or_exit(a.base) if a.base else PLAIN
    target = confined(STYLES_FOLDER / f"{a.name}.json")
    code = confined(STYLES_FOLDER / f"{a.name}.py")
    for path in (target, code) if a.code else (target,):
        if path.exists() and not a.force:
            sys.exit(f"{path} exists; --force replaces it")
    palette = completed(base.palette)
    data: dict = {
        "_about": "A project style. Every field may be left out (the base's stands); a key starting with _ is a note. The manual is moody/skills/motion/references/styles.md.",
        "title": a.name.replace("-", " ").replace("_", " ").title(),
        "summary": "One line: what it looks like and what it suits.",
    }
    if a.base:
        data["base"] = a.base
    data["_palette"] = "Roles to #RRGGBB: paper (the field), ink (type and lines), accent (the one thing that matters), sheet (cards, tags, plates), on-sheet (type on a sheet). Add any role and name it in a scene."
    data["palette"] = {role: palette.hex(role) for role in palette.roles}
    data["_fonts"] = "The face each use is set in: a role (heavy, display, type, type-bold, serif, hand, marker, rounded, soft-serif, geometric, geometric-bold, slab, condensed, elegant, pixel, mono) or a .ttf/.otf in motion/styles/fonts."
    data["fonts"] = {use: base.font_role(use) for use in FONT_USES}
    data["_grain"] = "Paper grain and dust over every frame: amount, specks, dark (true on a dark field), seed; false for none."
    data["grain"] = dict(base.grain) if base.grain.get("amount", 0.035) or base.grain.get("specks", 220) else False
    data["_motion"] = "twos: motion on every other frame, as hand animation; boil: [px, degrees] a held drawing trembles; drift: how far the camera breathes, 0 to 0.2."
    data["twos"], data["boil"], data["drift"] = base.twos, list(base.boil), base.drift
    data["_looks"] = "texture: fiber, halftone, scanlines, bloom over every frame (a list, or {name: strength}); ease: snappy, soft, bouncy, linear for every arrival (null keeps each kind's own); stagger: frames between things that land together; type_scale: every shared text kind's type larger or smaller."
    data["texture"] = dict(base.texture) or []
    data["ease"], data["stagger"], data["type_scale"] = base.ease, base.stagger, base.type_scale
    if not a.base:
        data["_background"] = "The field: a role, or {color, gradient, angle, picture, fit, tint, tint_amount, glow, vignette}."
        data["background"] = "paper"
    data["_kinds"] = "Fields laid under every element of a kind: arrive, leave, font, size, and the looks (wobble, rough, torn, texture, shadow, glow, misprint, idle, arrive_ease)."
    data["kinds"] = {"text": {"arrive": "fade"}}
    print(write_json(target, data))
    if a.code:
        print(written(code, lambda temp: temp.write_text(STYLE_CODE.replace("NAME", a.name), encoding="utf-8")))
    print(f"next: edit it, then cutroom motion style show {a.name}; cutroom motion preview {a.name} --out {STYLES_FOLDER}/{a.name}.jpg")


STYLE_CODE = '''"""The NAME style's own code: kinds and hooks its JSON cannot say (motion/styles/NAME.py)."""

from __future__ import annotations

from motionkit import core
from motionkit.elements import Ctx, Element, kind


@kind(arrive="pop", sound="pop", text=True, required=("text",))
def badge(ctx: Ctx, el: Element) -> None:
    """A round badge with a word on it.

    Fields: `text`; `size` (px across, 220); `color` (role of the badge, `accent`); `place`/`screen`, `dx`, `dy`.
    Example: `{"id": "b", "kind": "badge", "at": {"word": "new"}, "until": "end", "screen": [0.5, 0.4], "text": "NEW"}`
    """
    size = int(el.get("size", 220))
    disc = ctx.piece(("badge", el.id), lambda: core.rgba(_disc(size), ctx.color(el.get("color", "accent"))))
    word = ctx.piece(("badge-text", el.id), lambda: core.text_piece(str(el["text"]), ctx.style.font_role("title"), size // 4, ctx.color("paper")))
    x, y = ctx.screen(el)
    tf = ctx.transform(el, x, y)
    ctx.lay(disc, tf)
    ctx.lay(word, tf, el=el, text=True)


def _disc(size: int):
    """A filled circle's mask, `size` px across."""
    import cv2
    import numpy as np

    mask = np.zeros((size, size), np.uint8)
    cv2.circle(mask, (size * 2, size * 2), size * 2 - 8, 255, -1, cv2.LINE_AA, 2)
    return mask


KINDS = {"badge": badge}
'''


def style_name_or_exit(name: str) -> None:
    """End the script with a sentence where a style name is not plain or is a built-in's."""
    from motionkit.project import NAME_PATTERN

    if not NAME_PATTERN.fullmatch(name):
        sys.exit(f"{name!r} is not a style name: lowercase letters, digits, - and _, starting with a letter or digit")
    if name in builtin_styles():
        sys.exit(f"{name!r} is a built-in style's name; give the project's style a name of its own (start from it with --base {name})")


def cmd_style_from(a: argparse.Namespace) -> None:
    """Measure reference pictures and write a first project style from them, printing what was measured and what was not."""
    from motionkit import reference
    from motionkit.project import STYLES_FOLDER

    style_name_or_exit(a.name)
    if a.base:
        style_or_exit(a.base)
    target = confined(STYLES_FOLDER / f"{a.name}.json")
    if target.exists() and not a.force:
        sys.exit(f"{target} exists; --force replaces it")
    pictures = [confined(p) for p in a.pictures]
    for p in pictures:
        if not p.is_file():
            sys.exit(f"{p} not found")
    try:
        found = reference.measure(pictures)
    except (OSError, ValueError) as e:
        sys.exit(f"cannot measure the picture: {e}")
    data = reference.style_data(a.name, [os.path.relpath(p, confined(STYLES_FOLDER)) for p in pictures], found, a.base)
    print(write_json(target, data))
    print("\n".join(reference.report(found, data)))
    print(f"next: cutroom motion style show {a.name}; cutroom motion directions motion/SCENE --styles {a.name},...")


def cmd_style_show(a: argparse.Namespace) -> None:
    """Print a style as it resolved."""
    from motionkit.project import describe

    print(json.dumps(describe(style_or_exit(a.name)), indent=1, ensure_ascii=False))


def cmd_directions(a: argparse.Namespace) -> None:
    """Draw candidate looks side by side: one scene in each of several styles, or several scenes each in its own style; a sheet a row and one combined.

    A style that does not load is said and skipped by `render.directions` rather than ending the command, so one broken candidate
    never costs the others.
    """
    names = [n.strip() for n in (a.styles or "").split(",") if n.strip()]
    if a.styles is not None and not names:
        sys.exit("--styles names one style or more, such as words,board")
    folders = [scene_folder(f) for f in a.folders]
    for path in rendering.directions(folders, names or None, out=a.out, frames=a.at, count=a.count):
        print(path)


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
    p = sub.add_parser("time", help="word times from the voice, aligned to the script (made up from the script without one)")
    p.add_argument("folder")
    p.add_argument("--voice", help="the voice-over")
    p.add_argument("--script", help="the written script, a text file")
    p.add_argument("--lang", default=None, help="the language spoken (en, es, ...)")
    p.add_argument("--words", help="a `cutroom words --out` file to use instead of hearing the voice again")
    p.add_argument("--model", default="medium", choices=["small", "medium"])
    p.add_argument("--seconds", type=float, help="without a voice: spread the script so its last word ends at this many seconds")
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
    p = sub.add_parser("style", help="the project's own styles: make, measure, show")
    styles_sub = p.add_subparsers(dest="action", required=True)
    q = styles_sub.add_parser("new", help="motion/styles/NAME.json to edit")
    q.add_argument("name")
    q.add_argument("--base", help="a built-in or project style to start from")
    q.add_argument("--code", action="store_true", help="also motion/styles/NAME.py, with one example kind")
    q.add_argument("--force", action="store_true", help="replace an existing style")
    q.set_defaults(run=cmd_style_new)
    q = styles_sub.add_parser("from", help="a style measured from reference pictures")
    q.add_argument("pictures", nargs="+")
    q.add_argument("--name", required=True)
    q.add_argument("--base", help="a built-in or project style whose kinds and world it keeps")
    q.add_argument("--force", action="store_true", help="replace an existing style")
    q.set_defaults(run=cmd_style_from)
    q = styles_sub.add_parser("show", help="a style as it resolved")
    q.add_argument("name")
    q.set_defaults(run=cmd_style_show)
    p = sub.add_parser("directions", help="candidate looks side by side: one scene in several styles, or several scenes")
    p.add_argument("folders", nargs="+", help="one scene folder with --styles, or several, each drawn in its own style")
    p.add_argument("--styles", help="styles separated by commas, such as words,board (a project style by its name)")
    p.add_argument("--at", type=parse_frames, help="frames to show, such as 30,90,150")
    p.add_argument("--count", type=int, default=4, help="frames picked when --at is not given (1 to 12)")
    p.add_argument("--out", help="the folder for the sheets (default motion/NAME/directions, or motion/directions for several scenes)")
    p.set_defaults(run=cmd_directions)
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
