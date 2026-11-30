<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# A plan picture, read into meters

A plan from a sales brochure, a scan, a photo of a sketch, a page of a PDF: a picture of a plan
holds sizes the person wants kept, but only once they are measured, never by eye. This is how to
read one into numbers before anything is drawn or built from it. The method follows blueprint
(github.com/Nyxera0x/blueprint, MIT), written again here for Moody's engines; every command below
was run on Blender 5.2.4, the version the engines run, on a test plan of the 4.6 by 4.0 m test
building drawn the way a hand sketch is.

## What to trust

- **A written dimension outranks the pixels.** A sketch, by hand or by an image model, is not
  drawn to one scale: in the courtyard sketch blueprint builds from, a 14 m square is 745 px
  across and 670 px down, ten percent apart. Each axis takes its scale from a span of its own
  whose length is written on the plan or confirmed by the person.
- **A scale bar is exact for a drawing printed to scale**, such as a brochure plan, and for
  that axis alone in a sketch. In the test plan the 2 m bar gave 240 px a meter across, and the
  4.0 m wall ran 900 px down: 225 a meter. Taken from the bar, that wall would read 3.75 m.
- **Read walls on a grid in meters, and each opening by hand.** A door read automatically lands
  across a room (blueprint's own lesson). Look at each door, window, and fixed piece on the grid
  and write its numbers down.
- **A photo taken at an angle is not a plan.** Its scale changes across the page, so a grid fits
  only near the span it was measured on. Ask for a scan or a photo taken straight on.

## The steps

The script runs on a Blender engine, the one the model will be built in. Blender's own Python
has numpy and nothing has to be installed. Bring the picture there first (`engine_import` with
its library tag puts it at `library/<tag>/NN-<name>`). A PDF page becomes a picture first, as the
`cadcraft` skill's `references/starting.md` does it.

Write the script once into the project's `scripts/` (one `engine_exec`: `cat >
"$P/scripts/plan_read.py" <<'PY'`, the script, `PY`):

```python
# Read a plan picture into meters: where things are in its pixels, how many pixels a scale bar or a dimensioned wall
# spans, and the picture again with a grid in meters to read walls, openings, and furniture off. Blender's own Python
# has numpy, so it runs on the Blender engine with nothing installed:
#   blender -b --factory-startup --python-exit-code 1 --python scripts/plan_read.py -- pixels library/plan/01-plan.png
#   ... -- measure library/plan/01-plan.png 280 1240 800 1265        the dark marks inside a box of pixels
#   ... -- meters library/plan/01-plan.png --x 300 1404 0 4.6 --y 200 1100 4.0 0 [--crop 0 -0.3 2.0 1.2]
# Each prints one line starting PLAN; a picture it makes goes to the project's previews/.
import argparse, json, os, sys
import bpy
import numpy as np

parser = argparse.ArgumentParser()
parser.add_argument("mode", choices=["pixels", "measure", "meters"])
parser.add_argument("picture", help="the plan picture, from the project's folder")
parser.add_argument("box", nargs="*", type=float, help="measure: x0 y0 x1 y1 in pixels, y down")
parser.add_argument("--x", nargs=4, type=float, metavar=("PX0", "PX1", "M0", "M1"), help="two pixel columns and their x in meters")
parser.add_argument("--y", nargs=4, type=float, metavar=("PY0", "PY1", "M0", "M1"), help="two pixel rows and their y in meters")
parser.add_argument("--crop", nargs=4, type=float, metavar=("X0", "Y0", "X1", "Y1"), help="meters: only this part of the plan")
parser.add_argument("--dark", type=float, default=0.35, help="measure: how dark a mark is, 0 black to 1 white")
args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
P = os.path.join(os.environ["SELKIES_MODAL_WORKSPACE"], os.environ.get("SELKIES_MODAL_PROJECT", "projects/default"))

source = bpy.data.images.load(os.path.join(P, args.picture))
source.colorspace_settings.name = "Non-Color"   # the file's own values, not light
width, height = source.size
pixels = np.empty(width * height * 4, dtype=np.float32)
source.pixels.foreach_get(pixels)
picture = pixels.reshape(height, width, 4)[::-1, :, :3].copy()    # Blender keeps rows bottom up; y runs down here

# A 3 by 5 font for the grid's numbers: each glyph is five rows of three bits
GLYPHS = {"0": "111101101101111", "1": "010110010010111", "2": "111001111100111", "3": "111001111001111",
          "4": "101101111001001", "5": "111100111001111", "6": "111100111101111", "7": "111001001001001",
          "8": "111101111101111", "9": "111101111001111", ".": "000000000000010", "-": "000000111000000"}


def write(image, text, x, y, color, size=3):
    """Draw text with its top left corner at pixel (x, y), on a white box so it reads over the plan."""
    w, h = (4 * len(text)) * size, 7 * size
    image[max(0, y - size):min(image.shape[0], y + h - size), max(0, x - size):min(image.shape[1], x + w)] = 1.0
    for i, ch in enumerate(text):
        bits = GLYPHS.get(ch, "0" * 15)
        for r in range(5):
            for c in range(3):
                if bits[r * 3 + c] == "1":
                    y0, x0 = y + r * size, x + (i * 4 + c) * size
                    image[y0:y0 + size, x0:x0 + size] = color


def save(image, name):
    out = os.path.join(P, "previews", name)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    made = bpy.data.images.new(name, image.shape[1], image.shape[0], alpha=False)
    made.pixels.foreach_set(np.concatenate([image[::-1], np.ones(image.shape[:2] + (1,), np.float32)], axis=2).ravel())
    made.filepath_raw, made.file_format = out, "PNG"
    made.save()
    return os.path.relpath(out, P)


stem = os.path.splitext(os.path.basename(args.picture))[0]
if args.mode == "pixels":
    # Every 100 px a line, every 500 px a stronger one with its number: enough to name a box for `measure`
    grid = picture.copy()
    for at in range(0, width, 100):
        grid[:, at] = (1.0, 0.2, 0.2) if at % 500 == 0 else grid[:, at] * 0.6 + np.array((1.0, 0.5, 0.5)) * 0.4
    for at in range(0, height, 100):
        grid[at, :] = (0.2, 0.2, 1.0) if at % 500 == 0 else grid[at, :] * 0.6 + np.array((0.5, 0.5, 1.0)) * 0.4
    for at in range(0, width, 100):
        write(grid, str(at), at + 4, 6, (0.8, 0.0, 0.0), 2)
    for at in range(100, height, 100):
        write(grid, str(at), 6, at + 4, (0.0, 0.0, 0.8), 2)
    print("PLAN " + json.dumps({"size_px": [width, height], "picture": save(grid, f"{stem}-pixels.png")}))
elif args.mode == "measure":
    # The extent of what is darker than `dark` inside the box: a scale bar's ends, a wall's outer faces
    x0, y0, x1, y1 = (int(round(v)) for v in args.box)
    ink = picture[y0:y1, x0:x1].max(axis=2) < args.dark
    columns, rows = np.nonzero(ink.any(axis=0))[0], np.nonzero(ink.any(axis=1))[0]
    if not len(columns):
        print("PLAN " + json.dumps({"box": [x0, y0, x1, y1], "found": False}))
    else:
        first_x, last_x, first_y, last_y = x0 + int(columns[0]), x0 + int(columns[-1]) + 1, y0 + int(rows[0]), y0 + int(rows[-1]) + 1
        print("PLAN " + json.dumps({"box": [x0, y0, x1, y1], "found": True, "x": [first_x, last_x], "y": [first_y, last_y],
                                    "width_px": last_x - first_x, "height_px": last_y - first_y, "share_dark": round(float(ink.mean()), 3)}))
else:
    # A grid in meters at the scale two known spans give, each axis its own: lines every 0.1 m, stronger every
    # 0.5 m, and every meter numbered, red across and blue down
    (px0, px1, ax, bx), (py0, py1, ay, by) = args.x, args.y

    def to_px(x):
        return px0 + (x - ax) * (px1 - px0) / (bx - ax)

    def to_py(y):
        return py0 + (y - ay) * (py1 - py0) / (by - ay)

    xs = sorted((ax + (0 - px0) * (bx - ax) / (px1 - px0), ax + (width - px0) * (bx - ax) / (px1 - px0)))
    ys = sorted((ay + (0 - py0) * (by - ay) / (py1 - py0), ay + (height - py0) * (by - ay) / (py1 - py0)))
    if args.crop:
        xs, ys = [max(xs[0], args.crop[0]), min(xs[1], args.crop[2])], [max(ys[0], args.crop[1]), min(ys[1], args.crop[3])]
    left, right = sorted((int(to_px(xs[0])), int(to_px(xs[1]))))
    top, bottom = sorted((int(to_py(ys[0])), int(to_py(ys[1]))))
    grid = picture[max(0, top):min(height, bottom), max(0, left):min(width, right)].copy()
    lift = max(1, int(round(900 / max(grid.shape[:2]))))     # a small crop is enlarged, so a decimeter is a few pixels
    grid = np.repeat(np.repeat(grid, lift, axis=0), lift, axis=1)
    for axis, (m0, m1), to, color in ((1, xs, to_px, (0.85, 0.1, 0.1)), (0, ys, to_py, (0.1, 0.1, 0.85))):
        start = np.ceil(m0 * 10 - 1e-6) / 10
        for k in range(int(round((m1 - start) * 10)) + 1):
            m = round(start + k / 10, 1)
            at = int(round((to(m) - (left if axis == 1 else top)) * lift))
            if not 0 <= at < grid.shape[axis]:
                continue
            strong = abs(m - round(m)) < 1e-6
            half = abs(m * 2 - round(m * 2)) < 1e-6
            line = (slice(None), at) if axis == 1 else (at, slice(None))
            grid[line] = color if strong else grid[line] * (0.45 if half else 0.75) + np.array(color) * (0.55 if half else 0.25)
            if strong or (half and lift > 1):
                label = f"{m:g}"
                if axis == 1:
                    write(grid, label, at + 3, 4, color, 2)
                else:
                    write(grid, label, 4, at + 3, color, 2)
    print("PLAN " + json.dumps({"m_per_px": [round((bx - ax) / (px1 - px0), 5), round((by - ay) / (py1 - py0), 5)],
                                "meters": {"x": [round(v, 2) for v in xs], "y": [round(v, 2) for v in ys]}, "enlarged": lift,
                                "picture": save(grid, f"{stem}-meters.png")}))
```

Each step is one `engine_exec`, run from the project's folder
(`cd "$SELKIES_MODAL_WORKSPACE/${SELKIES_MODAL_PROJECT:-projects/default}" && blender -b
--factory-startup --python-exit-code 1 --python scripts/plan_read.py -- …`), and each picture it
makes is kept to the library (`library_keep`) and looked at there (`library_look`):

1. **Where things are.** `pixels <picture>` draws a line every 100 px and numbers every 500. As
   run: `{"size_px": [1800, 1400], "picture": "previews/01-plan-pixels.png"}`. On it, find the
   scale bar, and the outer faces of two walls whose lengths are written or known.
2. **Measure each span.** `measure <picture> x0 y0 x1 y1` with a box around one thing only: it
   returns how far the dark marks inside run. The bar alone gave `{"x": [300, 780], "width_px":
   480}`: 2 m is 480 px. A box drawn loosely took in the bar's "0" and a dimension's figures too
   and read 554 px, so keep each box tight and check the extent against the picture. A box
   around the plan's walls gave `{"x": [300, 1404], "y": [200, 1100]}`: with the written 4600
   and 4000, that is 4.6 m over 1104 px across and 4.0 m over 900 px down.
3. **The grid in meters.** `meters <picture> --x 300 1404 0 4.6 --y 200 1100 4.0 0` puts 0 m at
   the outer corner and runs y up, as the plan is drawn. It answers `{"m_per_px": [0.00417,
   -0.00444], …, "picture": "previews/01-plan-meters.png"}`. `--crop X0 Y0 X1 Y1` shows one part
   enlarged: `--crop 0 -0.3 2.0 1.2` enlarged it twice, and the door's gap read 0.6 to 1.5 m and
   the walls 0.2 m thick, which is how the plan was drawn.
4. **Write the numbers down**, in meters, as the sizes stage of the skill has them: the outer
   faces, the wall thickness, each room, and each opening with its kind, where it starts and
   ends along its wall, its sill, and its head (a plan has no heights: ask, or say what you
   assumed). Then check one size with the person, as for any drawing they bring.

## Where the numbers go

- **Into the drawing.** In CADCraft the picture goes under the drawing as the `cadcraft` skill
  places it (`imageattach`), and `width` is now a measurement rather than a guess: the
  picture's width in pixels times `m_per_px`, in the drawing's units (1800 × 0.00417 = 7.5 m,
  7500 in millimeters). That holds for a picture drawn to one scale; a sketch whose two axes
  differ keeps one of them true under the drawing, so draw from the numbers, not the underlay.
- **Into the model** where there is no drawing: the `blender` skill's walls and openings
  scripts (`references/archviz.md`) take exactly these numbers: the outer corners, the
  thickness, the height, and each opening's corners, sill, and head.
- **Into the build film**, which lays the same picture on the ground at its real size: its
  `PICTURE` is these same two spans (`references/build-film.md`).
