#!/usr/bin/env python3
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Pose a figure from words, or a character like a reference picture, one step a command.

    selkies-modal-pose-tool pose FILE POSE... [--body humanoid|quadruped] [--loop SECONDS] [--materials]
    selkies-modal-pose-tool rig FILE
    selkies-modal-pose-tool poses FILE [OTHER...] [--reference PICTURE] [--points MARKS.json]
    selkies-modal-pose-tool reference PICTURE [--points MARKS.json] [--at hand.L=X,Y ...]
    selkies-modal-pose-tool camera FILE --reference PICTURE [--points MARKS.json] [--fit]
    selkies-modal-pose-tool solve FILE --reference PICTURE --points MARKS.json [--with OTHER...] [--depth PICTURE] [--parts NAME,...] [--start POSE] [--materials]
    selkies-modal-pose-tool compare FILE --reference PICTURE --points MARKS.json [--materials]
    selkies-modal-pose-tool final FILE [--samples N]

FILE is a `.blend`, `.glb`, `.gltf`, or `.fbx`; it is never written. Each
command runs `pose_kit.py` in a Blender without a window, draws a picture to
look at and to show, and prints one line of JSON naming it (`picture`).
Everything goes into `renders/pose/` of the project folder, or `--out`.

The marks file, in the reference picture's pixels, x right and y down:

    {"points": {"head_top": [x, y], "wrist.L": [x, y], ...},   .L and .R are the character's own sides
     "hidden": ["elbow.R"],                                    marks that are a guess
     "faces": {"palm.L": "down", "head": "camera", "toe.R": "picture_left"},
     "in_front": [["hand.L", "shin.L"]],                       the first nearer the camera where they cross
     "fingers": {"L": "fist", "R": "open"},
     "depth_encoding": "srgb",                                 for a depth picture saved through the sRGB curve
     "views": [{"frame": 30, "of": 120, "same_as_reference": 0,
                "picture": "f30.png", "points": {...}}]}       a turntable frame, or {"azimuth": DEGREES, ...}

A file that is only names and places (no `points` key) is read as its points.
A direction is `camera`, `away`, `up`, `down`, `picture_left`, `picture_right`,
or three numbers (right, up, toward the camera).

Each `solve` writes `<name>-pass-N.blend` beside its comparison and never
overwrites one; solving from a pass file starts from the pose in it, is the
pass after it, and moves only what `--parts` or the marks name. Once the marks
are met, `solve` turns the head, hands, and feet (and a camera it fitted) until
their outlines cover the reference's, leaving no mark much farther off than a
mark read by eye is.

Exit status: 0 done, 1 refused (in a sentence on standard error), 3 Blender
ended without doing it.
"""

from __future__ import annotations

import argparse
import collections
import json
import os
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = ["/usr/local/share/selkies-modal", str(HERE.parent)]

from render_kit import RESULT_PREFIX, contact_sheet, fail, font, renders  # noqa: E402

INSIDE = next((path for path in (Path("/usr/local/share/selkies-modal/blender/pose_kit.py"), HERE / "pose_kit.py") if path.exists()), None)
PASS_SUFFIX = re.compile(r"(-pass-\d+|-posed)$")
# A part whose joints miss by more than this share of the picture's height, or whose silhouette differs
# by more than this percentage, is labeled as off, as is one that runs into another or hides what the
# reference shows
OFF = 0.025
OUTLINE_OFF = 30
CELL = 256
# The widest a picture drawn to be read is: what the agent is handed of a picture is no wider, so none of it shrinks
PAGE = 1280
BACKDROP = (74, 76, 82)


def blender(request: dict) -> dict:
    """Run one request of `pose_kit.py`.

    Raises:
        SystemExit: 1 where the request is refused or the machine has no Blender, 3 where Blender ended without an answer.
    """
    command = [
        os.environ.get("BLENDER") or "blender", "-b", "--factory-startup", "--python-exit-code", "1",
        "--python", str(INSIDE), "--", json.dumps(request),
    ]
    try:
        process = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors="replace")
    except FileNotFoundError:
        fail(1, "This machine has no Blender.")
    answer, said = None, collections.deque(maxlen=40)
    for line in process.stdout:
        if line.startswith(RESULT_PREFIX):
            answer = json.loads(line[len(RESULT_PREFIX) :])
        else:
            said.append(line.rstrip())
    status = process.wait()
    if answer is None:
        raised = [line for line in said if re.match(r"\w+(\.\w+)*(Error|Exception)\b", line)]
        fail(3, f"Blender ended with status {status} and no answer: {(raised or list(said) or ['it said nothing'])[-1][:400]}")
    if "error" in answer:
        fail(1, answer["error"])
    return answer


def stem_of(file: Path) -> str:
    """A file's name as its results are named, without a pass's suffix."""
    return PASS_SUFFIX.sub("", file.stem)


def read_marks(path: str | None) -> dict:
    """The marks file, or nothing; a file that is only names and places (no `points` key) is its points.

    Raises:
        SystemExit: 1 where it is not a JSON object.
    """
    if not path:
        return {}
    try:
        marks = json.loads(Path(path).read_text())
        if not isinstance(marks, dict):
            raise ValueError("it is not an object")
    except (OSError, ValueError) as error:
        fail(1, f"The marks file {path} could not be read: {error}")
    if marks and "points" not in marks and all(
        isinstance(place, list) and len(place) == 2 and all(isinstance(v, (int, float)) for v in place) for place in marks.values()
    ):
        return {"points": marks}
    return marks


def picture_size(path: str | None) -> list[int] | None:
    """A picture's size, where one is given."""
    if not path:
        return None
    from PIL import Image

    try:
        with Image.open(path) as opened:
            return list(opened.size)
    except OSError as error:
        fail(1, f"The picture {path} could not be read: {error}")


def absolute(path: str | None) -> str | None:
    """A path as Blender must be given it."""
    return str(Path(path).resolve()) if path else None


def request(args: argparse.Namespace, work: str) -> dict:
    """What every tool that reads a character is asked with: the file, the other files, the marks, the picture's size, and the camera kept for it."""
    marks = read_marks(getattr(args, "points", None))
    file = Path(args.file).resolve()
    for view in marks.get("views") or []:
        if view.get("picture"):
            view["picture"] = str((Path(args.points).resolve().parent / view["picture"]))
    camera = getattr(args, "camera", None) or str(args.out / f"{stem_of(file)}-camera.json")
    return {
        **{key: marks[key] for key in ("points", "hidden", "faces", "fingers", "parts", "views", "depth_encoding", "in_front") if key in marks},
        "file": str(file), "work": work, "camera": absolute(camera), "reference": absolute(getattr(args, "reference", None)),
        "size": picture_size(getattr(args, "reference", None)) or marks.get("size"),
        "others": [absolute(path) for path in getattr(args, "others", None) or []],
    }


def over_backdrop(path: str):
    """A render with a transparent background, laid over a plain gray."""
    from PIL import Image

    with Image.open(path) as opened:
        picture = opened.convert("RGBA")
    return Image.alpha_composite(Image.new("RGBA", picture.size, (*BACKDROP, 255)), picture).convert("RGB")


def silhouette(picture):
    """The mask of the figure in a picture: its alpha where it has one, else what differs from a plain background; `None` for a busy background."""
    from PIL import Image, ImageChops

    rgba = picture.convert("RGBA")
    alpha = rgba.getchannel("A")
    if alpha.getextrema()[0] < 16:
        return alpha.point(lambda value: 255 if value > 127 else 0)
    rgb = rgba.convert("RGB")
    corner = rgb.getpixel((0, 0))
    red, green, blue = ImageChops.difference(rgb, Image.new("RGB", rgb.size, corner)).split()
    mask = ImageChops.lighter(ImageChops.lighter(red, green), blue).point(lambda value: 255 if value > 10 else 0)
    width, height = mask.size
    border = [mask.getpixel((x, y)) for x in range(0, width, max(1, width // 50)) for y in (0, height - 1)]
    border += [mask.getpixel((x, y)) for y in range(0, height, max(1, height // 50)) for x in (0, width - 1)]
    return mask if sum(1 for value in border if value) < 0.25 * len(border) else None


def mismatch(first, second, box: tuple[int, int, int, int]) -> int | None:
    """How much two silhouettes differ inside a box, as a percentage of what either covers."""
    from PIL import ImageChops

    if first is None or second is None:
        return None
    a, b = first.crop(box), second.crop(box)
    either = ImageChops.lighter(a, b).histogram()[255]
    return round(100 * ImageChops.difference(a, b).histogram()[255] / either) if either else 0


def window(picture, box: tuple[int, int, int, int]):
    """A box of a picture, the backdrop's gray where the box reaches past its edge."""
    from PIL import Image

    page = Image.new("RGB", (box[2] - box[0], box[3] - box[1]), BACKDROP)
    page.paste(picture, (-box[0], -box[1]))
    return page


def comparison(reference: str, render: str, marks: dict, result: dict, sheet: Path, title: str) -> dict:
    """Draw reference, render, and overlay, whole and at the head, each hand, and each foot; returns each zoom's silhouette mismatch."""
    from PIL import Image, ImageChops, ImageDraw, ImageFilter

    size = tuple(result["size"])
    with Image.open(reference) as opened:
        source = opened.convert("RGBA")
    theirs = silhouette(source)
    base = Image.alpha_composite(Image.new("RGBA", size, (*BACKDROP, 255)), source.resize(size)).convert("RGB")
    with Image.open(render) as opened:
        posed = opened.convert("RGBA").resize(size)
    mine = posed.getchannel("A").point(lambda value: 255 if value > 127 else 0)
    shown = Image.alpha_composite(Image.new("RGBA", size, (*BACKDROP, 255)), posed).convert("RGB")
    overlay = base.copy()
    stroke = max(3, size[1] // 500) | 1
    outline = ImageChops.difference(mine.filter(ImageFilter.MaxFilter(stroke)), mine.filter(ImageFilter.MinFilter(stroke)))
    overlay.paste((255, 70, 40), mask=outline)
    draw = ImageDraw.Draw(overlay)
    dot = max(3, size[1] // 220)
    model = result.get("model_points", {})
    for name, point in marks.items():
        if name in model:
            draw.line([tuple(point[:2]), tuple(model[name])], fill=(255, 220, 0), width=max(1, dot // 2))
            for place, color in ((point, (40, 220, 90)), (model[name], (255, 40, 40))):
                draw.ellipse([place[0] - dot, place[1] - dot, place[0] + dot, place[1] + dot], fill=color)

    width = CELL * 5
    third = width // 3
    tall = round(third * size[1] / size[0])
    if tall > 800:
        tall = 800
    label = 30
    page = Image.new("RGB", (width, label * 3 + tall + 3 * CELL), (18, 18, 20))
    pen = ImageDraw.Draw(page)
    lettering = font(14)
    for column, (name, picture) in enumerate((("REFERENCE", base), (title, shown), ("OVERLAY: red pose, green marks", overlay))):
        fitted = picture.copy()
        fitted.thumbnail((third, tall))
        page.paste(fitted, (column * third + (third - fitted.width) // 2, label))
        pen.text((column * third + 8, 6), name, fill=(235, 235, 235), font=lettering)
    silhouettes = {}
    top = label + tall
    for column, zoom in enumerate(result.get("zooms", [])):
        name, box = zoom["name"], tuple(zoom["box"])
        miss = result.get("per_part_px", {}).get(zoom["part"])
        differs = mismatch(theirs.resize(size) if theirs is not None else None, mine, box)
        silhouettes[name] = differs
        said = f"{name.upper().replace('_', ' ')}  {'no marks' if miss is None else f'{miss:.0f} px'}" + ("" if differs is None else f", outline {differs}%")
        wrong = zoom["wrong"] or (miss is not None and miss > OFF * size[1]) or (differs is not None and differs > OUTLINE_OFF)
        color = (255, 110, 90) if wrong else ((170, 170, 170) if miss is None else (110, 220, 130))
        pen.text((column * CELL + 8, top + 6), said, fill=color, font=lettering)
        if zoom["wrong"]:
            why = "; ".join(zoom["wrong"])
            while pen.textlength(why, font=lettering) > CELL - 12:
                why = why[:-4] + "..."
            pen.text((column * CELL + 8, top + label), why, fill=color, font=lettering)
        for row, picture in enumerate((base, shown, overlay)):
            page.paste(window(picture, box).resize((CELL - 4, CELL - 4), Image.Resampling.LANCZOS), (column * CELL + 2, top + label * 2 + row * CELL))
    views = result.get("views") or []
    if views:
        cells = []
        for view in views:
            if view["reference"] and Path(view["reference"]).is_file():
                cells.append((f"REFERENCE VIEW {view['azimuth']:.0f}°", over_backdrop(view["reference"])))
            cells.append((f"THE POSE FROM {view['azimuth']:.0f}°", over_backdrop(view["render"])))
        each = width // max(3, len(cells))
        for _, picture in cells:
            picture.thumbnail((each - 8, 440))
        taller = Image.new("RGB", (width, page.height + label + max(picture.height for _, picture in cells) + 4), (18, 18, 20))
        taller.paste(page, (0, 0))
        pen = ImageDraw.Draw(taller)
        for column, (name, picture) in enumerate(cells):
            taller.paste(picture, (column * each + 4, page.height + label))
            pen.text((column * each + 8, page.height + 6), name, fill=(235, 235, 235), font=lettering)
        page = taller
    page.save(sheet)
    return silhouettes


def progress(out: Path, stem: str, reference: str, start: str) -> Path | None:
    """The reference, where the work began, and every pass so far, side by side."""
    passes = sorted(out.glob(f"{stem}-pass-*-render.png"), key=lambda path: int(path.stem.split("-")[-2]))
    entries = [{"name": "reference", "picture": reference}]
    if Path(start).is_file():
        entries.append({"name": "where it began", "picture": start})
    entries += [{"name": f"pass {path.stem.split('-')[-2]}", "picture": str(path)} for path in passes]
    from PIL import Image

    with Image.open(reference) as opened:
        cell = (360, round(360 * opened.height / opened.width))
    return contact_sheet(entries, out / f"{stem}-progress.png", cell=cell, columns=len(entries))


def said(args: argparse.Namespace, result: dict) -> None:
    """Print the one line of what was done."""
    for key in ("model_points", "points", "render", "start_render", "views", "zooms"):
        if key in result and not (args.tool == "rig" and key == "points"):
            result.pop(key)
    print(json.dumps(result))


def run_rig(args: argparse.Namespace, work: str) -> None:
    """The rig in words, and a front view with its joints named."""
    from PIL import ImageDraw

    picture = os.path.join(work, "rig.png")
    result = blender({**request(args, work), "tool": "rig", "picture": picture})
    front = over_backdrop(picture)
    draw = ImageDraw.Draw(front)
    lettering = font(14)
    for name, point in result.pop("points").items():
        if not re.match(r"(wrist|elbow|shoulder|knee|ankle|toe|hip)\.|head_top|neck|pelvis", name):
            continue
        draw.ellipse([point[0] - 4, point[1] - 4, point[0] + 4, point[1] + 4], fill=(255, 210, 0))
        draw.text((point[0] + 6, point[1] - 8), name, fill=(255, 255, 255), font=lettering)
    sheet = args.out / f"{stem_of(Path(args.file))}-rig.png"
    front.save(sheet)
    print(json.dumps({**result, "picture": str(sheet)}))


def run_poses(args: argparse.Namespace, work: str) -> None:
    """A numbered sheet of the poses the files hold, the reference first."""
    result = blender({**request(args, work), "tool": "poses"})
    entries = []
    if args.reference:
        flat = os.path.join(work, "flat-reference.png")
        over_backdrop(args.reference).save(flat)
        entries.append({"name": "REFERENCE", "picture": flat})
    for pose in result["poses"]:
        flat = os.path.join(work, f"flat-{pose['number']}.png")
        over_backdrop(pose.pop("picture")).save(flat)
        off = "" if pose["error_px"] is None else f" ({pose['error_px']:.0f} px)"
        short = pose["label"].split(": ", 1)[-1].replace("as the file renders now", "as saved")
        entries.append({"name": f"{pose['number']}. {short[-26 + len(off):]}{off}", "picture": flat})
    size = picture_size(args.reference)
    from PIL import Image

    with Image.open(entries[-1]["picture"]) as opened:
        ratio = (size[1] / size[0]) if size else opened.height / opened.width
    sheet = contact_sheet(entries, args.out / f"{stem_of(Path(args.file))}-poses.png", cell=(360, round(360 * ratio)), columns=4)
    said(args, {**result, "picture": str(sheet)})


def nice_step(length: float) -> int:
    """A round spacing that puts about a dozen grid lines across a length."""
    return next((step for step in (10, 20, 25, 50, 100, 200, 250, 500, 1000) if length / step <= 14), 2000)


def gridded(picture, box: tuple[int, int, int, int], side: int):
    """A box of a picture at `side` pixels on its long side, under a grid labeled in the whole picture's pixels."""
    from PIL import Image, ImageDraw

    left, top, right, bottom = box
    scale = side / max(right - left, bottom - top)
    shown = picture.crop(box).resize((round((right - left) * scale), round((bottom - top) * scale)), Image.Resampling.LANCZOS)
    draw = ImageDraw.Draw(shown)
    lettering = font(13)
    step = nice_step(max(right - left, bottom - top))
    for x in range((left // step + 1) * step, right, step):
        at = (x - left) * scale
        draw.line([(at, 0), (at, shown.height)], fill=(0, 190, 230), width=1)
        draw.text((at + 2, 2), str(x), fill=(255, 255, 0), font=lettering, stroke_width=2, stroke_fill=(0, 0, 0))
    for y in range((top // step + 1) * step, bottom, step):
        at = (y - top) * scale
        draw.line([(0, at), (shown.width, at)], fill=(0, 190, 230), width=1)
        draw.text((2, at + 2), str(y), fill=(255, 255, 0), font=lettering, stroke_width=2, stroke_fill=(0, 0, 0))
    return shown


def run_reference(args: argparse.Namespace) -> None:
    """The reference under a labeled grid, and large crops of the head, hands, and feet, to read coordinates from."""
    from PIL import Image, ImageDraw

    size = picture_size(args.reference)
    with Image.open(args.reference) as opened:
        source = opened.convert("RGBA")
    base = Image.alpha_composite(Image.new("RGBA", source.size, (*BACKDROP, 255)), source).convert("RGB")
    name = Path(args.reference).stem
    grid = args.out / f"{name}-grid.png"
    gridded(base, (0, 0, *size), PAGE).save(grid)
    marks = dict(read_marks(args.points).get("points", {}))
    asked: list[str] = []
    for given in [place for places in args.at or [] for place in places]:
        found = re.fullmatch(r"(?:([\w.]+)=)?(\d+),(\d+)", given)
        if not found:
            fail(1, f"A place is written NAME=X,Y or X,Y, not {given!r}.")
        unnamed = 1 + sum(name.startswith("spot") for name in asked)
        asked.append(found[1] or ("spot" if unnamed == 1 else f"spot{unnamed}"))
        marks[asked[-1]] = [int(found[2]), int(found[3])]
    around = {"head": ("head", "head_top", "nose", "chin"), "left hand": ("hand.L", "wrist.L"), "right hand": ("hand.R", "wrist.R"),
              "left foot": ("foot.L", "ankle.L", "toe.L"), "right foot": ("foot.R", "ankle.R", "toe.R")}
    boxes = []
    for part, names in around.items():
        here = [marks[key] for key in names if key in marks]
        if here:
            x, y = sum(point[0] for point in here) / len(here), sum(point[1] for point in here) / len(here)
            half = round(size[1] * (0.11 if part == "head" else 0.08))
            boxes.append((part, (round(x) - half, round(y) - half, round(x) + half, round(y) + half)))
    for name in asked:
        if not any(name in names for names in around.values()):
            x, y = marks[name]
            half = round(size[1] * 0.08)
            boxes.append((name, (x - half, y - half, x + half, y + half)))
    if not boxes:
        mask = silhouette(source)
        left, top, right, bottom = (mask.getbbox() if mask is not None else None) or (0, 0, *size)
        wide, high = (right - left) / 2, (bottom - top) / 3
        for row, row_name in enumerate(("top", "middle", "bottom")):
            for column, column_name in enumerate(("left", "right")):
                box = (left + column * wide - wide * 0.1, top + row * high - high * 0.1, left + (column + 1) * wide + wide * 0.1, top + (row + 1) * high + high * 0.1)
                boxes.append((f"{row_name} {column_name} of the figure", tuple(round(v) for v in box)))
    cell = 640
    columns = min(PAGE // cell, len(boxes))
    page = Image.new("RGB", (columns * cell, -(-len(boxes) // columns) * (cell + 28)), (18, 18, 20))
    pen = ImageDraw.Draw(page)
    for index, (part, box) in enumerate(boxes):
        row, column = divmod(index, columns)
        page.paste(gridded(base, box, cell), (column * cell, row * (cell + 28) + 28))
        pen.text((column * cell + 8, row * (cell + 28) + 5), part, fill=(235, 235, 235), font=font(17))
    crops = args.out / f"{name}-crops.png"
    page.save(crops)
    print(json.dumps({"size": size, "grid_step": nice_step(max(size)), "picture": str(grid), "crops": str(crops), "parts": [part for part, _ in boxes]}))


def run_camera(args: argparse.Namespace, work: str) -> None:
    """Find the reference's camera and keep it."""
    from PIL import Image

    asked = request(args, work)
    keep = str(args.out / f"{stem_of(Path(args.file))}-camera.json")
    result = blender({**asked, "tool": "camera", "keep": keep, "fit": args.fit, "start": args.start, "camera": None})
    sheet = args.out / f"{stem_of(Path(args.file))}-camera.png"
    render = over_backdrop(result["render"])
    with Image.open(args.reference) as opened:
        reference = opened.convert("RGB").resize(render.size)
    page = Image.new("RGB", (render.width * 3, render.height))
    for column, picture in enumerate((reference, render, Image.blend(reference, render, 0.5))):
        page.paste(picture, (column * render.width, 0))
    page.thumbnail((1800, 1800))
    page.save(sheet)
    said(args, {**result, "picture": str(sheet)})


def run_solve(args: argparse.Namespace, work: str) -> None:
    """Solve a pass, and show it against the reference and against the passes before it."""
    began = time.monotonic()
    file = Path(args.file).resolve()
    stem = stem_of(file)
    # A pass solved from a pass file follows it, wherever its results go
    passes = [int(path.stem.split("-")[-1]) for path in args.out.glob(f"{stem}-pass-*.blend")]
    followed = re.search(r"-pass-(\d+)$", file.stem)
    number = 1 + max([*passes, int(followed[1]) if followed else 0])
    posed = args.out / f"{stem}-pass-{number}.blend"
    asked = {**request(args, work), "tool": "solve", "out": str(posed), "depth": absolute(args.depth), "materials": args.materials}
    if args.parts:
        asked["parts"] = [part.strip() for part in args.parts.split(",") if part.strip()]
    asked["start"] = args.start or ("saved" if re.search(r"-pass-\d+$", file.stem) else "best")
    if not asked["size"]:
        fail(1, "The marks are in a picture's pixels: give --reference, or \"size\" in the marks file.")
    result = blender(asked)
    render = args.out / f"{stem}-pass-{number}-render.png"
    over_backdrop(result["render"]).save(render)
    start = args.out / f"{stem}-start-render.png"
    if not passes or not start.is_file():
        over_backdrop(result["start_render"]).save(start)
    if args.reference:
        sheet = args.out / f"{stem}-pass-{number}-compare.png"
        differs = comparison(args.reference, result["render"], asked.get("points", {}), result, sheet, f"PASS {number}")
        result.update({"silhouette_differs_percent": differs, "picture": str(sheet), "progress": str(progress(args.out, stem, args.reference, str(start)))})
    else:
        result["picture"] = str(render)
    said(args, {"pass": number, **result, "seconds": round(time.monotonic() - began, 1)})


def run_compare(args: argparse.Namespace, work: str) -> None:
    """Show a file's pose against the reference."""
    asked = {**request(args, work), "tool": "compare", "materials": args.materials}
    result = blender(asked)
    sheet = args.out / f"{Path(args.file).stem}-check.png"
    differs = comparison(args.reference, result["render"], asked.get("points", {}), result, sheet, Path(args.file).stem)
    said(args, {**result, "silhouette_differs_percent": differs, "picture": str(sheet)})


def run_final(args: argparse.Namespace, work: str) -> None:
    """Render the transparent picture to hand over."""
    picture = args.out / f"{stem_of(Path(args.file))}-final.png"
    result = blender({**request(args, work), "tool": "final", "picture": str(picture), "samples": args.samples})
    said(args, {**result, "file": str(Path(args.file).resolve())})


def read_poses(given: list[str]) -> list:
    """The poses asked for: names, tables written inline, and files holding a table or a list of them.

    Raises:
        SystemExit: 1 where a table or a file is not JSON.
    """
    out: list = []
    for one in given:
        try:
            if one.lstrip().startswith(("{", "[")):
                value = json.loads(one)
            elif one.endswith(".json"):
                value = json.loads(Path(one).read_text())
            else:
                value = one
        except (OSError, ValueError) as error:
            fail(1, f"The pose {one[:60]} could not be read: {error}")
        out += value if isinstance(value, list) else [value]
    return out


def run_pose(args: argparse.Namespace, work: str) -> None:
    """Pose the figure in words, and lay every pose out from the front and from three quarters."""
    poses = read_poses(args.poses)
    labels = [one if isinstance(one, str) else one.get("pose", f"pose {number + 1}") for number, one in enumerate(poses)]
    stem = re.sub(r"[^A-Za-z0-9_-]+", "-", f"{stem_of(Path(args.file))}-{labels[0] if len(labels) == 1 else 'poses'}")
    posed = args.out / f"{stem}.blend"
    if posed.resolve() == Path(args.file).resolve():
        fail(1, "The posed file is a copy: name another folder with --out.")
    result = blender({**request(args, work), "tool": "pose", "poses": poses, "body": args.body, "loop": args.loop, "materials": args.materials, "out": str(posed),
                      "seat": args.seat, "hold": args.hold})
    entries = []
    for shot in result.pop("shots"):
        flat = os.path.join(work, f"flat-{shot['pose']}-{shot['view']}.png")
        over_backdrop(shot["picture"]).save(flat)
        entries.append({"name": f"{labels[shot['pose']]}: {shot['view']}", "picture": flat})
    sheet = contact_sheet(entries, args.out / f"{stem}.png", cell=(320, 400), columns=2 if len(poses) == 1 else 4 if len(poses) < 5 else 6)
    result["poses"] = [{"pose": label, **checks} for label, checks in zip(labels, result["poses"])]
    print(json.dumps({**result, "picture": str(sheet)}))


# Each command in a line, in the order they are used
COMMANDS = {
    "pose": "pose a figure from words, on any humanoid or four-legged model, rigged or not: hero.blend sit_chair",
    "poses": "look for the pose the files already hold: hero.blend anim.glb --reference target.png",
    "rig": "say which bone is what and what each mark means: hero.blend",
    "reference": "draw the picture under a grid, then crops to read places off: target.png --at hand.L=1300,990",
    "camera": "find the reference's camera, only where the file's is not it: hero.blend --reference target.png --points marks.json --fit",
    "solve": "pose from the marks: hero.blend --reference target.png --points marks.json",
    "compare": "measure a file's pose as it stands: hero-pass-1.blend --reference target.png --points marks.json",
    "final": "the transparent picture to hand over: hero-pass-2.blend",
}
ORDER = "Order: poses, rig, reference, (write marks.json), camera if needed, solve (again from a pass file with --parts), final."
MARKS = 'marks.json: {"points": {"wrist.L": [x, y], ...}, "hidden": ["knee.L"], "in_front": [["hand.L", "shin.L"]]}, in the reference\'s pixels'
# What each argument's value looks like
VALUES = {
    "poses": "names (stand, wave, sit_chair, sprint, ...), tables as JSON, or .json files; several make a sheet",
    "--seat": "what the figure sits on: stump.blend, or a part's or group's name in the file",
    "--hold": "what it holds, once each: book.blend, sword.blend:right, shield.blend:left, or a part's name",
    "--body": "say which kind of body it is, only where it was taken for the other",
    "--loop": "play the poses as a loop of this many seconds, and write it as a .glb too",
    "file": "the character, never written: hero.blend, .glb, .gltf, or .fbx",
    "picture": "the reference picture: target.png",
    "--out": "folder for the results (default renders/pose)",
    "--camera": "a kept camera: renders/pose/hero-camera.json",
    "--points": MARKS,
    "--reference": "the picture to match: target.png",
    "--at": "places to crop: hand.L=1300,990 head=1100,200, or 1095,230 for a crop named spot",
    "others": "more files holding poses: anim.glb walk.fbx",
    "--with": "more files holding poses: anim.glb walk.fbx",
    "--start": "best (default), saved, rest, or a label `poses` lists: \"strike @ 40\"",
    "--fit": "fit the camera to the marks although the file has one",
    "--depth": "a depth picture of the reference: depth.png",
    "--parts": "move only these: head,right_arm (torso, head, left_arm, right_arm, left_leg, right_leg)",
    "--materials": "render the file's own materials instead of clay",
    "--samples": "render samples: 48",
}


def main() -> None:
    """Read the command line and run the tool it names."""
    parser = argparse.ArgumentParser(prog="selkies-modal-pose-tool", description="Pose a figure from words or like a reference picture.", epilog=ORDER)
    tools = parser.add_subparsers(dest="tool", required=True)
    for name, line in COMMANDS.items():
        tool = tools.add_parser(name, help=line, description=line, epilog=ORDER)

        def add(flag: str, tool: argparse.ArgumentParser = tool, **options) -> None:
            tool.add_argument(flag, help=VALUES.get(options.get("dest", flag), VALUES.get(flag)), **options)

        add("--out", type=Path)
        if name == "reference":
            add("reference", metavar="picture")
            add("--points")
            add("--at", action="append", nargs="+")
            continue
        add("file")
        if name == "pose":
            add("poses", nargs="+")
            add("--body", choices=("humanoid", "quadruped"))
            add("--loop", type=float)
            add("--materials", action="store_true")
            add("--seat")
            add("--hold", action="append")
            continue
        add("--camera")
        if name in ("poses", "camera", "solve", "compare"):
            add("--points", required=name in ("solve", "compare"))
            add("--reference", required=name in ("camera", "compare"))
        if name == "poses":
            add("others", nargs="*")
        if name in ("camera", "solve"):
            tool.add_argument("--with", dest="others", nargs="*", help=VALUES["--with"])
            add("--start")
        if name == "camera":
            add("--fit", action="store_true")
        if name == "solve":
            add("--depth")
            add("--parts")
        if name in ("solve", "compare"):
            add("--materials", action="store_true")
        if name == "final":
            add("--samples", type=int)
    args = parser.parse_args()
    args.out = (args.out or renders() / "pose").resolve()
    args.out.mkdir(parents=True, exist_ok=True)
    for given in ("reference", "depth"):
        path = getattr(args, given, None)
        if path and not Path(path).is_file():
            fail(1, f"There is no picture at {path}.")
    for path in getattr(args, "others", None) or []:
        if not Path(path).is_file():
            fail(1, f"There is no file at {path}.")
    if args.tool == "reference":
        run_reference(args)
        return
    with tempfile.TemporaryDirectory() as work:
        {"pose": run_pose, "rig": run_rig, "poses": run_poses, "camera": run_camera, "solve": run_solve, "compare": run_compare, "final": run_final}[args.tool](args, work)


if __name__ == "__main__":
    main()
