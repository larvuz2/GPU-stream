<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Rendering: a glimpse, a good clip, the full picture

Every picture comes from the machine's toolbox, `selkies-modal-blender-tool`: a small, quick glimpse to
show and judge; for anything that moves, the same command with `--good` for a clip to deliver; and with
`--final`, on a yes, for the full picture. (One full clip has a script instead: "A still camera, and little that moves".) Each tool, flag, output name,
and JSON key here was run on Blender 5.2.4 with no window on a 4-core machine with no GPU. The times are
from real machines and say which; the render the person watches in their window was not run here, since it
needs the window.

## The tools

Run each from the project's folder, as in the first command below. Each renders the file **as last
saved**, in a Blender with no window, never writes the file, and puts what it makes under `renders/`.
`house` stands for the file's name, lowercase with hyphens, and `wide` for the camera's, given with
`--camera`.

| Tool | What it makes | Under `renders/` |
|---|---|---|
| `render house.blend` | a still of the saved frame, or `--frame N` | `house-glimpse.png`, or `house-wide-glimpse.png` |
| `render house.blend --animation` | a clip of the range, or `--from F --to L` | `house-glimpse.mp4`, or `house-wide-glimpse.mp4`; frames: `house-glimpse/` |
| `turntable house.blend Vase` | what is named, turning before the file's camera | `house-turntable-glimpse.mp4` |
| `orbit house.blend --target House` | its own camera circling what is named | `house-orbit-glimpse.mp4` |
| `cameras house.blend` | one glimpse from every camera, labeled, on one sheet | `house-cameras.png` |
| `sheet house.blend --count 12` | frames spread over the range, labeled, on one sheet | `house-sheet.png` |
| `looks house.blend` | one render under several view settings, side by side | `house-looks.png` |
| `health house.blend` | what would spoil a render or an export | `house-health.md` |

With `--good` or `--final`, `glimpse` becomes `good` or `final` in each name. `--name NAME` stands in for the file's name and
the camera's: `--name exterior` writes `exterior-glimpse.png` (a turntable or an orbit,
`exterior-glimpse.mp4`), and `cameras`, `sheet`, and `looks` keep their own ending
(`exterior-cameras.png`). The name is made a file name, lowercase with hyphens; `health` takes none. The
last line printed is one line of JSON; the keys you act on:

```text
picture / video         the file to preview (a full path)
brightness              a still's {mean, clipped, black}: read it before you show the picture
warning                 a sentence to act on: the picture is black, or the window holds unsaved changes
final_render_minutes    a glimpse's estimate of the full render, to tell the person as "about N minutes"
every, odd_frames       a clip: 1, or one frame in N (a flipbook); frames unlike both neighbors
simulation              the unbaked simulation it stepped through first: {stepped_from, to, seconds}
sound                   the clip carries the file's sound strips
device, gpu_peak        what rendered it, and how busy the GPU was ({percent, mib})
```

A refusal is one sentence and exit status 1, with what the file has: `No camera is named 'Nope'. The
file's cameras: Close, Wide.`, `No collection is named 'Nope'.`, `Nothing in the file is named 'Nope':
name an object or a collection.`, `--frame is a still, and --from, --to, and --animation are a clip: ask
for one.`, `A clip from frame 9 to frame 3 has no frames: its first frame comes before its last.`,
`model.blend is not a .blend: import it into Blender and save it as one, then render that.` A refusal
prints no JSON.

**A glimpse keeps everything about the look and changes only its cost:** 640 px on the long side for a
still (633 × 356 from a 1920 × 1080 file), 480 for a clip, 320 for a sheet, never larger than the file
itself; at most 16 samples; and the denoiser on. Light bounces, color management, motion blur, and the
compositor stay the file's, so what the person approves is what the full render shows, larger and cleaner.

## A still

1. Save in the window. Then the glimpse:

   ```bash
   cd "$SELKIES_MODAL_WORKSPACE/${SELKIES_MODAL_PROJECT:-projects/default}" && selkies-modal-blender-tool render house.blend --camera "Exterior south-east"
   ```

2. Read the JSON before you show anything. `brightness.mean` runs from 0 to 1: a daylight exterior came
   out near 0.6, an interior near 0.64, a product on a pale backdrop near 0.73. Under 0.3 is too dark,
   and `clipped` over 0.02 is burnt: an evening room at `--exposure 1.5` read mean 0.935, clipped 0.494,
   and at -2.5 it read 0.60. A `warning` comes first: at `--exposure -9` the glimpse read mean 0.016 and
   said `The picture is all but black: no light reaches what the camera sees, the exposure is far too
   low, or the camera is inside something.` Fix it before the person sees it.
3. Preview `renders/house-exterior-south-east-glimpse.png` (no `step`: the person judges it), say it is a
   glimpse, and ask: "Do you like it? Shall I render it in full? It takes about N minutes.", N being
   `final_render_minutes`. Never mention cost.
4. On yes, the same command with `--final`, as a job (below). It writes `...-final.png`.

**Vary one thing without touching the file.** Each flag changes this render only; the file stays as saved.

| Flag | What it does |
|---|---|
| `--camera NAME` | render from this camera, whatever the file's markers name |
| `--clay` | every surface matte gray (0.8, roughness 0.9); glass is left out, so rooms keep their daylight |
| `--hide PREFIX…` | leave out objects whose names start so; a prefix that matches nothing says nothing |
| `--show COLLECTION…` | render collections the file hides, such as `"Lights evening"` |
| `--exposure STOPS` | the exposure in stops, in place of the file's |
| `--view NAME` | the view transform, such as `"Khronos PBR Neutral"` for a color that has to hold (look.md) |
| `--sun-elevation DEGREES` | the Sky Texture's sun; refused where the world has none |
| `--samples N` | the full render's samples; a glimpse takes at most 16 of them |
| `--format png16\|exr` | a full still for a hand-off (handoff.md); a glimpse is always PNG |
| `--engine BLENDER_EEVEE` | EEVEE in place of Cycles: read "Which engine" first |

`--clay` leaves out objects named `Glass…` and those whose materials all let light through. It is for the
massing, the light, and every camera before materials: the same command without it is the material version
of the same frame. An OpenEXR has no `brightness`. `cameras` is the quick way to show every view at once.

## Motion

**`sheet` first.** Twelve frames across the range on one picture, labeled with their frame numbers, show
the whole move at once, for a fraction of a clip's glimpse. Frames are spread evenly and include both
ends: `--count 4` over 1 to 12 gave 1, 5, 8, and 12. It steps an unbaked simulation first, so a sheet of
falling boxes shows them falling.

**Then a clip's glimpse**: `render house.blend --camera Walk --animation`, or `--from 1 --to 48` for a
part. It has a time budget, 90 s unless `--within SECONDS` says otherwise: a few frames across the range
first, then the frames between, while the next pass still fits. A light scene gives every frame; a heavy
one gives a **flipbook** of evenly spaced frames that plays at the clip's own speed. With `--within 5` on
48 frames at 1920 × 1080, it returned `"frames": 6, "of_frames": 48, "every": 8, "fps": 3.0` and a `note`
saying so. Read `every`: tell the person a flipbook is one frame in N. `--within` longer, or a shorter
`--from`/`--to`, gives more frames.

`odd_frames` names frames unlike both their neighbors where those two are alike: a flash, a frame that
failed, things gone for a frame. Three objects that vanished on frame 6 of a moving 12-frame clip gave
`"odd_frames": [6]`. It compares small gray copies of the frames, so one small or dim thing going
missing can pass: look at the clip all the same.

**`turntable FILE TARGET...`** stands the named objects or collections on a pivot at the middle of their
bounds (an empty that instances a collection counts by what the collection holds) and turns them once, `--seconds 4` unless told, before the file's own camera and lights; it needs
the file to have a camera. **`orbit FILE --target NAME`** brings its own camera (`"camera": "Moody orbit"`)
and circles at `--elevation 15` degrees, at the distance that fits what was named in the frame. Name the
subject: **`orbit` with no `--target` fits everything a render shows**, a large floor included. On the
test file a floor 40 m across put the camera 154 m away (`"radius": 28.302`), and the objects were a
speck. The JSON's `fitted_to` lists what it fitted. Neither turn is saved into the file. A product's turntable reads well
at 3 to 6 seconds; a full turn in under 4 feels rushed.

## The good clip

`render FILE --good` (the whole range; or `--from F --to L`), `turntable … --good`, or `orbit … --good`:
`renders/<name>-good.mp4`, up to 960 px on its long side, every frame of its length at the file's rate
(30 at most), denoised, its frames in about 110 s (`--within`). It renders some frames and makes the
ones between from their depth and motion. The report says `size`, `samples`, `rendered`, `filled`,
`fps`, and `seconds_long`, and `held` where something changes shape (a rig, cloth, particles): then the
rendered frames are held, choppier, and only a full render is smooth. Thin bars and wires can flicker
where the camera moves fast: look at it before you show it.

Sound goes under it in one command, from the ambience you asked for in the same step:

```bash
cd "$SELKIES_MODAL_WORKSPACE/${SELKIES_MODAL_PROJECT:-projects/default}" && ffmpeg -y -loglevel error -i renders/tower-good.mp4 -stream_loop -1 -i library/sounds/ambience.mp3 -map 0:v -map 1:a -c:v copy -c:a aac -shortest renders/tower-good-sound.mp4
```

**`cut_off`** (any render) is a sentence such as `the top of the subject is above the picture on 14 of
15 frames`; the subject is everything but wide flat ground. `--whole` widens the lens just enough, for
that render only (a room seen from inside is cut off on every side as it should be: its walls count as subject, so look yourself at the frames where what moves is farthest out); use it on the glimpse, the good clip, and the full render alike. A file with no light
of its own is lent the same light in all three (`fitted`).

**A full clip** is the same command with `--final`, as a job. Run outside a job, one expected to pass
3 minutes stops after its first frame and prints the job command. It carries the sound of the file's sound
strips (`sound` in the JSON; the mp4 held an `aac` stream beside the `h264`); a flipbook, a turntable,
and an orbit are silent, so their sound is laid in the Cut Room where they are delivered. Its frames
stay in `renders/<name>-final/` as `frame_0001.png` and on, for a hand-off. **A stopped full clip
takes up where it left off**: started again, the same command renders only the frames that are
missing. Run twice, a 3-frame clip rendered 3 frames, then none; with one frame deleted, that one. A
frame is under its name only once it is whole, so a render stopped while it wrote one renders that one
again. Save the file, or change the command, and it starts over.

**A loop that goes out and comes back the same way needs half its frames.** For a lamp that swings as a cosine over 48 frames, from one end at frame 1, render 1 to 25 (`--from 1 --to 25
--final`), and copy 24 down to 2 as 26 to 48 before making the clip. Only where everything that moves does so, and never with a simulation.

A moving camera needs fewer samples than a still: `--samples 32` with the denoiser held up in a full
clip. Judge one frame as a still first (`render FILE --camera Walk --frame 48`).

## A still camera, and little that moves

In place of a full clip (`--final`) only, and after the same yes: the glimpse and the good clip stay the toolbox's. The good clip
makes up frames between the ones it renders; this draws every frame. Where the camera holds still and only small things move
(marbles on a run, a clock's hands, one figure in a wide room), it draws the still part once and then only what changes. It is
worth it where `final_render_minutes` is long (`render FILE --animation` reports it; `run --glimpse` of a moving scene does not). Tell the person how it was made
if they asked for every frame whole: here only what changes is drawn for every frame. Save this as `scripts/moving_parts.py`:

```python
# Render a clip whose camera holds still and in which little moves: the still part once (the plate), then for
# every frame only the rectangles that what moves changes, laid over the plate with a soft edge. A quarter-size
# frame says where those are: shadows and reflections are in it. Three frames are also drawn whole and compared,
# and the script fails where they differ.
import json, os, sys, time
import bpy
import numpy as np

FADE, LIMIT = 8, 6.0        # the soft edge in pixels; the largest difference allowed, of 255, over 8 x 8 pixels
CELL, SEEN = 4, 1.5         # a probe is read in cells of 4 x 4 of its pixels; a cell this far from the still one, of 255, moved


def merge(boxes):
    """Rectangles that touch become one, so no pixel is drawn twice."""
    boxes = [list(b) for b in boxes]
    at = 0
    while at < len(boxes):
        a = boxes[at]
        hit = next((b for b in boxes[at + 1:] if a[0] <= b[2] and b[0] <= a[2] and a[1] <= b[3] and b[1] <= a[3]), None)
        if hit is None:
            at += 1
            continue
        boxes.remove(hit)
        boxes[at] = [min(a[0], hit[0]), min(a[1], hit[1]), max(a[2], hit[2]), max(a[3], hit[3])]
        at = 0
    return boxes


def changed(probe, still, width, height):
    """The rectangles of the full picture that differ between two quarter-size ones, a cell wider on every side."""
    rows, columns = probe.shape[0] // CELL, probe.shape[1] // CELL
    apart = np.abs(probe - still)[: rows * CELL, : columns * CELL, :3].max(2) * 255
    cells = np.argwhere(apart.reshape(rows, CELL, columns, CELL).mean((1, 3)) > SEEN)
    size, last_row, last_column = 4 * CELL, rows - 1, columns - 1
    return merge([[max(0, c - 1) * size, max(0, r - 1) * size, width if c + 1 >= last_column else (c + 2) * size,
                   height if r + 1 >= last_row else (r + 2) * size] for r, c in cells.tolist()])


def border(low, high, size):
    """Two pixel edges as the fractions Blender takes, a hundredth of a pixel inside: it rounds down, and a bare
    edge can come out a pixel off."""
    return (low + 0.01) / size, (high + 0.01) / size


def lay(under, tile, box):
    """`tile` over `under` at `box` (left, bottom, right, top), fading out where its edge is not the picture's."""
    height, width = under.shape[:2]
    left, bottom, right, top = box
    ramp = lambda n, start, end: np.minimum(1, np.minimum(np.arange(1, n + 1) if start else FADE, np.arange(n, 0, -1) if end else FADE) / FADE)
    across, up = ramp(right - left, left > 0, right < width), ramp(top - bottom, bottom > 0, top < height)
    weight = (np.ones(right - left) * across)[None, :, None] * (np.ones(top - bottom) * up)[:, None, None]
    part = under[bottom:top, left:right]
    under[bottom:top, left:right] = part + (tile - part) * weight


def read(path):
    """A picture's stored values, rows from the bottom up."""
    image = bpy.data.images.load(path)
    image.colorspace_settings.name = "Non-Color"
    pixels = np.empty(image.size[0] * image.size[1] * 4, np.float32)
    image.pixels.foreach_get(pixels)
    pixels = pixels.reshape(image.size[1], image.size[0], 4)
    bpy.data.images.remove(image)
    return pixels


def write(path, pixels):
    """The same values back as a PNG."""
    image = bpy.data.images.new("frame", pixels.shape[1], pixels.shape[0], alpha=True)
    image.colorspace_settings.name = "Non-Color"
    image.pixels.foreach_set(pixels.astype(np.float32).ravel())
    image.filepath_raw, image.file_format = path, "PNG"
    image.save()
    bpy.data.images.remove(image)


def like_the_tool(scene):
    """Cycles, at most 128 samples, on the machine's GPU where it has one: what `--final` renders with."""
    scene.render.engine = "CYCLES"
    scene.cycles.samples = min(scene.cycles.samples, 128)
    scene.cycles.device = "CPU"
    preferences = bpy.context.preferences.addons["cycles"].preferences
    for kind in ("OPTIX", "CUDA"):
        try:
            preferences.compute_device_type = kind
            here = [device for device in preferences.get_devices_for_type(kind) if device.type == kind]
        except (TypeError, ValueError):
            continue
        if here:
            for device in preferences.devices:
                device.use = device in here
            scene.cycles.device = "GPU"
            return here[0].name
    return "CPU"


def main(out, first, last, prefixes):
    scene, spent = bpy.context.scene, {"probes": 0.0, "plate": 0.0, "tiles": 0.0, "whole": 0.0}
    settings, camera = scene.render, scene.camera
    width, height = (n * settings.resolution_percentage // 100 for n in (settings.resolution_x, settings.resolution_y))
    settings.resolution_x, settings.resolution_y, settings.resolution_percentage = width, height, 100
    movers = [o for o in scene.objects if o.type not in {"LIGHT", "CAMERA"} and o.name.startswith(tuple(prefixes))]
    if not movers:
        sys.exit(f"Nothing is named {prefixes}.")
    device = like_the_tool(scene)
    settings.use_persistent_data = True
    settings.image_settings.media_type = "IMAGE"                       # first: a file set to video refuses PNG
    settings.image_settings.file_format, settings.image_settings.color_mode = "PNG", "RGBA"
    os.makedirs(f"{out}/parts", exist_ok=True)

    def draw(path, kind, box=None):
        if os.path.exists(path):
            return read(path)
        settings.use_border = settings.use_crop_to_border = box is not None
        if box:
            settings.border_min_x, settings.border_max_x = border(box[0], box[2], width)
            settings.border_min_y, settings.border_max_y = border(box[1], box[3], height)
        settings.filepath, began = path + ".part.png", time.time()
        bpy.ops.render.render(write_still=True)
        os.replace(path + ".part.png", path)
        spent[kind] += time.time() - began
        return read(path)

    def quarter(name):
        settings.resolution_x, settings.resolution_y = width // 4, height // 4
        try:
            return draw(f"{out}/parts/probe_{name}.png", "probes")
        finally:
            settings.resolution_x, settings.resolution_y = width, height

    def still(draws, *asked):
        for thing in movers:
            thing.hide_render = True
        try:
            return draws(*asked)
        finally:
            for thing in movers:
                thing.hide_render = False

    boxes, views = {}, set()
    for frame in range(min(scene.frame_start, first), last + 1):      # from the start, so a simulation is stepped
        scene.frame_set(frame)
        if frame < first:
            continue
        views.add(tuple(round(v, 5) for row in camera.matrix_world for v in row) + (round(camera.data.lens, 4),))
        if len(views) > 1:
            sys.exit("The camera moves: render whole frames.")
        if frame == first:
            bare, plate = still(quarter, "still"), still(draw, f"{out}/plate.png", "plate")
        boxes[frame] = changed(quarter(f"{frame:04d}"), bare, width, height)
    worst, share, began = {}, [], time.time()
    for frame in range(first, last + 1):
        scene.frame_set(frame)
        picture, places = plate.copy(), boxes[frame]
        for index, box in enumerate(places):
            lay(picture, draw(f"{out}/parts/{frame:04d}_{index}.png", "tiles", box), box)
        write(f"{out}/frame_{frame:04d}.png", picture)
        share.append(sum((b[2] - b[0]) * (b[3] - b[1]) for b in places) / width / height)
        if frame in (first, (first + last) // 2, last):
            apart = np.abs(draw(f"{out}/parts/whole_{frame:04d}.png", "whole") - picture)[..., :3].mean(2) * 255
            rows, columns = height // 8, width // 8
            blocks = apart[:rows * 8, :columns * 8].reshape(rows, 8, columns, 8).mean((1, 3))
            row, column = np.unravel_index(blocks.argmax(), blocks.shape)
            worst[frame] = {"mean": round(float(apart.mean()), 2), "worst": round(float(blocks.max()), 1), "at": [int(column * 8 + 4), int(height - row * 8 - 4)]}
        done = frame - first + 1
        print(f"{done} of {last - first + 1} frames, about {(time.time() - began) / done * (last - frame) / 60:.1f} minutes left", flush=True)
    print(json.dumps({"device": device, "frames": last - first + 1, "share": round(float(np.mean(share)), 3), "seconds": {k: round(v, 1) for k, v in spent.items()}, "against_whole": worst}))
    if max(w["worst"] for w in worst.values()) > LIMIT:
        sys.exit("A whole frame differs at the place above (from the top left): render whole frames.")


if __name__ == "__main__":
    folder, start, end, *names = sys.argv[sys.argv.index("--") + 1:]
    main(os.path.abspath(folder), int(start), int(end), names)
```

```bash
cd "$SELKIES_MODAL_WORKSPACE/${SELKIES_MODAL_PROJECT:-projects/default}" && selkies-modal-job start moving -- blender -b run.blend --python-exit-code 1 --python scripts/moving_parts.py -- renders/run-parts 1 240 Marble Stopper
ffmpeg -y -loglevel error -framerate 24 -start_number 1 -i renders/run-parts/frame_%04d.png -c:v libx264 -crf 16 -pix_fmt yuv420p renders/run-parts.mp4   # once the job is done, at the file's rate
```

`selkies-modal-job log moving | grep left | tail -1` says how far it is. It first draws every frame at a quarter of its size, and says nothing until then.

The words after the folder are the first frame, the last, and how the names of **everything that moves** begin. Then make the clip
from `frame_0001.png` and on: it has no sound, and a file with no light of its own is not lent one as the toolbox lends it. The last line is JSON: `share` is how much of the picture was drawn again,
and `against_whole` is how far three whole frames are from the finished ones, of 255 (`worst` is an 8 by 8 pixel patch, `at` its
place from the top left). Over 6 the script fails: something was not named, or changes light too faintly to be found. Look at those three frames
yourself, on a plain dark background most of all, and play a second of the clip before you call it done.

Measured on 4 cores with no GPU, at 12 to 16 samples with the denoiser:

| Scene | A whole frame | A frame this way | The most a patch differed |
|---|---|---|---|
| two balls, 24 frames at 960 × 540, 16% drawn again | 5.2 s | 1.5 s with its share of the plate | 0.8 |
| a clock's hand and a gear on a bench, 72 frames at 540 × 960, 32 samples, on 2 of the 4 cores, 16% drawn again | 34.5 s | 10.7 s with everything: the quarter-size frames, the plate, the checks | 2.3 |
| a marble run at 810 × 1440, rectangles placed by hand, 30 frames | 14.1 s | 2.2 s with its share of the plate | not measured |

In a blind comparison of that marble run a reviewer saw no difference at normal size. The script itself was run on Blender 5.3.1 as a Python
module, not on the workspace's Blender or on a GPU, where a frame's fixed cost may leave less to save: time ten frames each way first.

- **It saves nothing** when what moves lights the room, is seen in a large mirror, or fills the frame: with a glowing ball 96%
  was drawn again. Nor for a short clip of quick frames, since a rectangle costs about half a second however small.
- **The camera cannot move.** Render the plate larger than the film and crop into it in the edit: a slow push or drift, with no parallax.
- **What it keeps, it uses again.** Started again it takes up where it stopped. After any change to the file, give it a new folder.
- **A light, a material, or a compositor that changes** is not in the names: render whole frames.

## `looks` and `health`

**`looks`** renders one frame once, into OpenEXR, and saves it under several view settings, so four looks
cost one render. Without flags it gives `as it is`, `punchy`, `warm`, and `cool`; `--looks` also takes
`soft`, `contrast`, `noir`, and Blender's own looks by name (`"AgX - Base Contrast"`), `--exposures`
stops (`--exposures -1,1`), and `--temperatures` kelvin. Each look in the JSON has `set`, the view
settings to write into the file once the person picks one, and its own `brightness`, to drop a look that
burns or goes dark before it is shown; `own` holds the file's settings. A look the view transform does
not have is reported as `skipped` with the names it does have. Each look's picture is beside the sheet,
in `renders/house-looks/`; a second run replaces the sheet unless `--name` says otherwise. Run it when the
person cannot say what mood they want, or before a final where color matters.

**`health`** reads the file in about 3 s and writes `renders/house-health.md`, with the same findings in
the JSON: `problems`, wrong whatever was meant (`The scene has no camera: nothing renders but an orbit`,
`Nothing lights the scene: no light, a black world, and no material that glows. The render is black.`,
pictures or linked files not on the machine); `notes`, right in some files and not in others (two suns, a
world left at a new file's gray, an unbaked simulation, objects with no material); and `slow` (a file
asking for 4096 samples, heavy meshes, large pictures, volumes). It counts only what a render shows: an
object in a collection hidden from renders is left out. Run it before a long full render, after an
import, and when a picture comes out wrong and the glimpse does not say why.

## The full render: a job

`engine_exec` waits five minutes. A full clip, or anything that could pass four, runs as a job, which also keeps the
engine from ending as unused while it works:

```bash
P="$SELKIES_MODAL_WORKSPACE/${SELKIES_MODAL_PROJECT:-projects/default}"; selkies-modal-job start render-exterior -- selkies-modal-blender-tool render "$P/house.blend" --camera "Exterior south-east" --final
```

```text
selkies-modal-job wait render-exterior --timeout 240     done (exit 0), failed (1), or still running (124)
selkies-modal-job log render-exterior | tail -1          the tool's JSON, once it is done
selkies-modal-job stop render-exterior                   ends it
```

A wait that ends with the job running says how long it has run and shows the end of its log, where a
clip counts its frames (`1 of 3 rendered, 7.1 s`). Tell the person how far it is and wait again. One job
at a time: two renders share the same cores and the same GPU. Preview `renders/<name>-final.png` (or
`.mp4`) once it is done.

## Which engine and which device

**Cycles renders everything the person judges**, whatever engine the file names (a new file names EEVEE,
and `health` notes a file that names another), and the tool picks the device: Cycles is asked which
GPUs are here now, OptiX first, then CUDA, else the processor, and `device` says which (`"OPTIX: Tesla
T4"` on a T4 machine, `"CPU"` without a GPU). Nothing is passed for a GPU. Blender's preferences are kept
in the workspace and remember the GPU of a machine that ran there before; the tool does not trust them.
`gpu_peak` is what the driver reported while it rendered: a GPU render whose `percent` is 0 ran somewhere
else. On the T4 machine the GPU was 98 to 99% busy during full renders. On Moody's `t4` tier the exterior
final took 10.6 s with OptiX, 9.6 s with CUDA, and 114 s on that machine's own processor.

**EEVEE is drawn in software here**, in the window and without it: on Moody's `cpu` and `t4` tiers alike
its `device` named `OPENGL: llvmpipe (LLVM 21.1.8, 256 bits)`, because the display is not drawn by the
GPU. Measured there: 15 s for the exterior at 960 × 540 on `cpu` (Cycles at 64 samples took 23 s), and
50 s at 1920 × 1080 on `t4` (Cycles on its GPU: 11 s). What it leaves out: bounced light (shadows come
out harder and bluer), glass (it shows as a mirror), and the sky's sun (look.md has the Sun light that
stands in). Use it only when the person asks for it by name, and say what it is. The viewport's Material
Preview and Rendered modes run on the same software renderer: show renders, not the viewport.

## Size, samples, denoising

The full render is the file's own size, samples, and denoiser, so set them **in the file**, by script,
and save. The tool caps only the samples: a file that asks for more than 128 (a new file asks for 4096)
renders 128 unless `--samples` says more. A glimpse always denoises; the full render does only if the file
does: a file saved with its denoiser off reported `"final": {..., "denoiser": null}`, a clean glimpse and
a grainy final.

```python
# Set what the full render is made of, in the file: its size, its samples, and its denoiser. The tools read
# these from the saved file, so save after.
import bpy, json

scene = bpy.context.scene
WIDTH, HEIGHT, SAMPLES = 1920, 1080, 128

scene.render.engine = "CYCLES"
scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage = WIDTH, HEIGHT, 100
scene.cycles.samples = SAMPLES
scene.cycles.use_adaptive_sampling, scene.cycles.adaptive_threshold = True, 0.01
scene.cycles.use_denoising, scene.cycles.denoiser = True, "OPENIMAGEDENOISE"
bpy.ops.wm.save_mainfile()
print(json.dumps({"size": [scene.render.resolution_x, scene.render.resolution_y], "samples": scene.cycles.samples,
                  "denoiser": scene.cycles.denoiser if scene.cycles.use_denoising else None, "saved": not bpy.data.is_dirty}))
```

It answers `{"size": [1920, 1080], "samples": 128, "denoiser": "OPENIMAGEDENOISE", "saved": true}`, and
the next glimpse reports the same in its `final`. Run it in the person's Blender
(`selkies-modal-blender`), where the file is open; it was run here with no window.

- **128 samples** for an exterior, a product, and an interior with portals; the denoiser takes the rest
  of the grain. 256 doubled an interior's time (24 s to 46 s on `t4`): reach for it only when a 128
  shows blotches in the corners.
- **Time follows the work.** 128 samples at 1920 × 1080 took 7.9 times 64 samples at 960 × 540 on the
  exterior: four times for the pixels, twice for the samples.
- **1920 × 1080** for a building, **1600 × 1200** for a product.

## A render the person watches

To show a render filling in on the Screen, start it in their Blender, and only after a yes to its
glimpse: it is a full render like any other. Through the bridge:

```python
# Start a render in the Blender the person sees and return at once: they watch it fill in, in a render
# window, and the bridge stays free. Ask the script after this one whether it has finished.
import bpy, json

scene = bpy.context.scene
CAMERA, OUT, SAMPLES, PERCENT = "Exterior south-east", "//renders/exterior-live.png", 64, 100

scene.camera = bpy.data.objects[CAMERA]
scene.render.engine = "CYCLES"
scene.cycles.samples, scene.render.resolution_percentage = SAMPLES, PERCENT
scene.render.filepath = OUT                         # "//" is the folder of the saved .blend
result = bpy.ops.render.render("INVOKE_DEFAULT", write_still=True)
print(json.dumps({"started": sorted(result), "rendering": bpy.app.is_job_running("RENDER")}))
```

It answers `{"started": ["RUNNING_MODAL"], "rendering": true}` at once. A render window opens
over Blender's and shows the frame, the time, and the sample count as it goes (`Sample 8/64`,
`Remaining: 01:27`), and the bridge keeps answering. Ask whether it is done, which also clears
the window away:

```python
# Has the render in the person's Blender finished? Once it has, close every window but the main one, so the
# render window no longer covers the viewport on the Screen.
import bpy, json, os

running = bpy.app.is_job_running("RENDER")
path = bpy.path.abspath(bpy.context.scene.render.filepath)
if not running:
    for window in list(bpy.context.window_manager.windows)[1:]:
        with bpy.context.temp_override(window=window):
            bpy.ops.wm.window_close()
print(json.dumps({"rendering": running, "file": path, "written": os.path.exists(path), "windows": len(bpy.context.window_manager.windows)}))
```

`{"rendering": false, "written": true, "windows": 1}` when it is. On `cpu` this exterior took
about 100 s at full size. On a GPU tier, name the device first, or the window renders on the
processor:

```python
# The same render in the person's Blender, on the machine's GPU: ask Cycles which devices are here now, turn
# those on in Blender's preferences, tell the scene to use them, then start the render as the first script does.
import bpy, json

scene = bpy.context.scene
CAMERA, OUT, SAMPLES, PERCENT, KIND = "Exterior south-east", "//renders/exterior-live.png", 128, 100, "OPTIX"

prefs = bpy.context.preferences.addons["cycles"].preferences
prefs.compute_device_type = KIND
here = [device for device in prefs.get_devices_for_type(KIND) if device.type == KIND]
for device in prefs.devices:                           # the list also keeps devices of engines that ran before
    device.use = False
for device in here:
    device.use = True
used = [device.name for device in here]
scene.camera = bpy.data.objects[CAMERA]
scene.render.engine = "CYCLES"
scene.cycles.device, scene.cycles.denoising_use_gpu = ("GPU", True) if used else ("CPU", False)
scene.cycles.samples, scene.render.resolution_percentage = SAMPLES, PERCENT
scene.render.filepath = OUT
result = bpy.ops.render.render("INVOKE_DEFAULT", write_still=True)
print(json.dumps({"started": sorted(result), "device": used or ["CPU: this machine has no " + KIND + " device"], "rendering": bpy.app.is_job_running("RENDER")}))
```

It answered `{"started": ["RUNNING_MODAL"], "device": ["Tesla T4"], "rendering": true}`, and the
window showed 25 of 128 samples after 2.8 s. A render window that is left open is saved with
the file and covers the viewport in the next session too: always ask the second script. For a
measured or a long render use the toolbox: it leaves the person's Blender free.

## Measured times

**With the toolbox**, measured on 2026-12-03 on a T4 machine (Tesla T4, 18 cores) and on a machine with
no GPU (18 cores): a test file of a few objects on a floor at 1920 × 1080 and 128 samples, and a 48-frame
rigid-body file at 1280 × 720. Each time is the tool's `render_seconds`: Blender's whole run, its start
included. Moody's `cpu` tier has fewer cores and was not measured with the toolbox.

| What | T4 machine | No-GPU machine |
|---|---|---|
| `health` | 3.2 s | 2.3 s |
| a still's glimpse (with its timing frame) | 6.5 to 6.8 s | 5.6 to 7.1 s |
| the full still, 1920 × 1080, 128 samples | 10.2 to 10.6 s | 25 to 28 s |
| a close view through glass, full | 13.7 to 14.1 s | 40 s |
| `cameras`, two cameras | 4.6 s | 3.4 s |
| `sheet`, 12 frames | 5.8 s | 5.2 s |
| `looks`, four looks | 4.6 s | 3.8 s |
| a clip's glimpse, 12 frames (with its timing frame) | 7.8 s | 9.2 s |
| a clip's glimpse, 48 frames with a simulation (before the timing frame) | 10.4 s | 19.3 s |
| `turntable` glimpse, 96 frames (before the timing frame) | 15.9 s | 38.0 s |
| `orbit` glimpse, 96 frames, no target (before the timing frame) | 12.6 s | 27.6 s |
| a full clip, 12 frames at 1920 × 1080 | 76.7 s | 294 s |
| a full clip, 6 frames at 1920 × 1080 | 42 s | 142 s |
| the timing frame inside a glimpse | 1.4 to 2.0 s | 2.3 to 3.8 s |

The timing frame is a frame of the full render cut short after a second of sampling, at the end of every
glimpse; `final_render_minutes` comes from it. The three rows marked so were measured before the tool
took it, so they run that much longer now. `final_render_seconds`, which the minutes round up, was 0.98 to
1.24 times the full render's measured time over seven cases on the T4, and 0.97 to 1.36 times over six on
the no-GPU machine; the high ones were a first run after the machine started and a scene whose picture is
largely empty background, which adaptive sampling finishes early. A seventh case on the no-GPU machine
came out low, 0.70: six frames in full took 215 s where another start of the same machine had rendered
them in 140 s. So tell the person "about N minutes"; on a GPU expect that long or a little less, and on
the processor, where the cores are shared, sometimes more.

**Cycles on Moody's own tiers**, on the house and the product of archviz.md and objects.md, with the
denoiser; `t4` on OptiX. Two `cpu` machines are not the same: the product at 64 samples took 24 s on one
start and 15 s on another.

| Render | Size | Samples | `cpu` | `t4` |
|---|---|---|---|---|
| Exterior, clay | 960 × 540 | 64 | 18 s | 2.3 s |
| Exterior, materials | 960 × 540 | 64 | 23 s | 2.6 s |
| Interior, materials | 960 × 540 | 64 | 60 s | 4.2 s |
| Product | 800 × 600 | 64 | 24 s | 2.8 s |
| Exterior, clay | 1920 × 1080 | 64 | 74 s | 5.5 s |
| Exterior, final | 1920 × 1080 | 128 | 177 s | 10.6 s |
| Interior, clay | 1920 × 1080 | 64 | 174 s | 11.1 s |
| Interior, final | 1920 × 1080 | 128 | 461 s | 24.1 s |
| Interior, evening, lamps on | 1920 × 1080 | 128 | 124 s at half size | 25.2 s |
| Product, final | 1600 × 1200 | 128 | 181 s | 10.2 s |
| Orbit, a frame | 960 × 540 | 32 | 11.9 s | 0.66 s |
| Turntable, a frame | 800 × 600 | 32 | 12.4 s | 0.73 s |
| Orbit, 96 frames | 960 × 540 | 32 | about 19 min (24 frames took 285 s) | 63 s |
| Turntable, 72 frames | 800 × 600 | 32 | about 15 min (12 frames took 149 s) | 53 s |

## Traps, each seen

- **The tools render the file as saved.** A change made in the window and not saved is not in the
  picture. Where the Blender on the Screen holds unsaved changes to that file, the tool says so in
  `warning` (this check asks the windowed Blender, and was not run here).
- **A marker that names a camera** makes it the scene's at every frame change and every render, so a
  camera set by hand does not last. A file with a marker naming `Close` rendered from `Close` with no
  `--camera`; with `--camera Wide` it rendered from `Wide`. Pass `--camera`; `orbit`'s own camera holds too.
- **An unbaked simulation reached by a jump** shows its start: rigid bodies where they began, cloth fallen
  through what should catch it, and no error. The tools step it from its start first (`simulation` in
  the JSON); a script of your own that sets one frame does not. Bake it before a long full render, so a
  render that stops does not simulate again.
- **A black picture** is caught: a still or clip whose mean is under 0.02 carries a `warning`. Read it
  before you show anything.
- **A material or a world that nothing uses is gone after a save**, and a script that asks for it by name
  then fails with `KeyError`. Set `use_fake_user = True` on anything kept for later.
- **A render called the plain way from the bridge** (`bpy.ops.render.render(write_still=True)`) returns
  only when the picture is done, and holds the person's Blender and the bridge until then: a long one runs
  the bridge's wait out and ends it (SKILL.md, recipe 2).
- **A ground that ends in sight** shows a dark band under the horizon. Make it reach: 300 m to each side
  put its edge on the horizon from eye height.
- **Two solids that share a face flicker or show black** where they overlap: window frame bars that ran
  through each other at the corners rendered as black squares. Butt parts, never overlap them, and give
  nested things different heights (archviz.md).
