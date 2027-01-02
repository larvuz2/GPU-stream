<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Any object

A thing to hand over as a `.blend`, from words or a picture: furniture, a vehicle, a building, a
plant, a creature, a prop. Write it with the kit, never with raw `bpy` primitives, run it on your
`workspace`, and show each step:

```bash
selkies-modal-blender-tool run scripts/sofa.py --glimpse
```

The report's `asset` says `size_m`, `parts`, `materials`, the `blend` and `glb` it saved, and what to
fix: `floating` parts (move them until they touch), `unpainted`, `flipped`.

## The order

1. **Break it into parts** in your head: the big masses, what the eye goes to first, what repeats,
   what is cut out, what each thing is made of. Give each size in meters.
2. **Block it out** in one run, under a minute after the request: the big masses, their materials,
   `finish`. Show it.
3. **The focal part**: the face of a watch, the head of a creature, the seat of a chair. Run, look, show.
4. **The rest of the forms, then the details**: seams, stitches, screws, lines, lettering, wear of
   color between like parts. Run, look, show.
5. Before the last step is handed over, `selkies-modal-blender-tool angles FILE`: no hole, nothing
   floating or sunk, no side left blank.

Keep one script per object in `scripts/` and edit it: each run builds the whole model again.

## The verbs

`import asset_kit as k`. Meters, +Z up, the front toward -Y. Every verb takes a name first, `at`
(the middle of the part), `mat`, and returns the object. Modifiers stay live.

| Verb | Makes |
|---|---|
| `box(name, size, at, mat, round, rot, taper)` | rounded slab, panel, leg, brick |
| `cushion(name, size, at, mat, puff, rot, piping)` | soft pad with sewn edges |
| `lathe(name, [(radius, height)…], at, mat, axis, wall, smooth, segments)` | anything turned: cup, vase, wheel, dial, post, dome; `axis="-y"` faces it front (an eye, a headlight) |
| `tube(name, [points], radius or [radii], mat, smooth, closed)` | pipe, rail, handle, branch, horn, lace, cable |
| `loft(name, [(pos, width, low, high[, square[, shift]])…], mat, axis="x", smooth, crease, open_end)` | skin over cross sections: car body, shoe, bottle, hull, blade |
| `shell(name, outline, thickness, at, mat, plane, round)`, `rect(w, h, corner)` | a flat outline with thickness: gable, fin, bracket, sign |
| `membrane(name, [points], thickness, mat)` | skin over points in space: wing, sail, flag |
| `limbs(name, [[(x, y, z, radius)…]…], mat, detail, smooth)` | one organic body over chains of spheres: creature, figure, hand, rock |
| `leaf(name, length, width, mat, at, rot, curl)` | a leaf, petal, feather, grass blade, hair |
| `text(name, words, size, at, mat, depth, rot)` | lettering with depth |
| `screws(name, [places], radius, mat, facing=(0, -1, 0))` | rivets, buttons, knobs, gems, eyelets |
| `stitches(name, [path], mat, gap, radius)` | a row of stitches or dashes |
| `steam(at, height, wisps, width)` | steam or smoke |
| `along(part, count, step)`, `around(part, count, center, axis)` | copies on a line, on a ring |
| `scatter(part, count, on=surface or ball=(center, radius), upright)` | copies over a surface or through a ball: leaves, grass, pebbles |
| `copy(part, at, rot, scale)`, `mirror(part, axis)`, `group(name)` | one more of it, both sides, a named collection |
| `cut(part, cutter, round)` | a window, wheel arch, or hole cut, edge beveled; the cutter stays to move |
| `onto(surface, [points], lift=.002, step=.04, way=None)` | a path laid on a curved form, for `tube` and `stitches` |
| `bring(name, path, faces)` | a GLB, FBX, OBJ, STL, or USD made elsewhere, as parts to edit |
| `finish(name, height or length or width, view=-32, up=17)` | stands it on the floor at that size, checks it, camera and studio light, `.blend` and `.glb` |

What their arguments mean:

- `loft`: each section sits at `pos` along `axis`. `width` is the whole width; `low` and `high` are
  where its bottom and top are, not sizes. Along `x` (the default) width runs along y and low to high
  is z; along `y`, width is x and height z; along `z`, width is x and low to high is y. `square` is 2
  for an ellipse, 6 for nearly a rectangle; `shift` moves it sideways.
- `shell`: `outline` is three or more `(a, b)` points measured from `at`, in `plane` `"xz"` (faces
  front), `"xy"` (lies flat), or `"yz"` (faces the side).
- `screws` `facing` and `onto` `way` are a direction, `(x, y, z)` or `"-y"`, `"z"`. `onto` without
  `way` takes the nearest place; `step` is meters between points.
- `finish` `view` is the camera's degrees round from the front, `up` its degrees above.

**Materials** by name, with a color where wanted (`"leather #7a3b1e"`): `paint`, `steel`,
`brushed`, `chrome`, `gold`, `iron`, `rubber`, `plastic`, `wood` (grain follows the part),
`leather`, `fabric`, `glass`, `tinted` (dark windows), `ceramic`, `skin`, `scales`, `stone`,
`concrete`, `soil`, `foliage`, `liquid`, `water`, `glow`, `steam`. A GLB carries their plain
colors; the grain stays in the `.blend`.

## Two complete objects

A sofa: soft masses, a frame under them, copies.

```python
import asset_kit as k

CLOTH, WOOD = "fabric #7d8a6a", "wood #5a3418"
k.group("Frame")
k.box("Plinth", (2.04, 0.86, 0.2), at=(0, 0, 0.24), mat=CLOTH, round=0.04)
k.box("Back frame", (2.04, 0.18, 0.5), at=(0, 0.36, 0.55), mat=CLOTH, round=0.07, rot=(-6, 0, 0))
arm = k.cushion("Arm", (0.22, 0.92, 0.38), at=(-1.11, 0, 0.45), mat=CLOTH, puff=0.04)
k.copy(arm, at=(1.11, 0, 0.45))
k.group("Cushions")
for x in (-0.665, 0.0, 0.665):
    k.cushion("Seat cushion", (0.655, 0.7, 0.17), at=(x, -0.09, 0.425), mat=CLOTH, puff=0.16)
    k.cushion("Back cushion", (0.65, 0.2, 0.46), at=(x, 0.19, 0.72), mat=CLOTH, puff=0.1, rot=(-10, 0, 0))
k.cushion("Throw pillow", (0.42, 0.15, 0.4), at=(-0.76, 0.0, 0.69), mat="fabric #c9772f", puff=0.55, rot=(-16, 0, 14))
k.group("Legs")
for x in (-0.95, 0.95):
    for y in (-0.34, 0.34):
        k.lathe("Leg", [(0, 0), (0.018, 0), (0.034, 0.14), (0, 0.14)], at=(x, y, 0), mat=WOOD, round=0.004)
k.finish("sofa", width=2.45)
```

A street lamp: turned profiles, swept sections, a ring of copies, light from inside.

```python
import asset_kit as k

IRON = "iron #1d2624"
k.group("Post")
k.lathe("Base", [(0, 0), (0.24, 0), (0.24, 0.05), (0.19, 0.08), (0.2, 0.14), (0.13, 0.2), (0.11, 0.5), (0.14, 0.53), (0, 0.58)], mat=IRON)
k.lathe("Shaft", [(0, 0.55), (0.072, 0.55), (0.058, 1.6), (0.05, 2.7), (0, 2.7)], mat=IRON)
k.around(k.tube("Flute", [(0.069, 0, 0.62), (0.05, 0, 2.6)], 0.009, mat=IRON), 12)
for z in (0.62, 1.5, 2.6, 2.72):
    k.lathe("Collar", [(0.05, -0.04), (0.095, -0.012), (0.095, 0.012), (0.05, 0.04)], at=(0, 0, z), mat=IRON)
k.lathe("Neck", [(0, 2.7), (0.045, 2.7), (0.035, 2.86), (0.11, 2.93), (0.14, 2.96), (0, 2.96)], mat=IRON)
k.group("Lantern")
k.lathe("Glass", [(0.135, 2.97), (0.21, 3.36)], mat="glass #fff1d0", segments=6, round=0)
k.lathe("Flame", [(0, 3.04), (0.05, 3.09), (0.055, 3.16), (0.02, 3.26), (0, 3.29)], mat="glow #ffb347", smooth=2)
k.tube("Wick holder", [(0, 0, 2.95), (0, 0, 3.05)], 0.012, mat=IRON)
k.around(k.tube("Frame bar", [(0.138, 0, 2.95), (0.217, 0, 3.37)], 0.012, mat=IRON), 6)
k.lathe("Lantern floor", [(0, 2.94), (0.15, 2.94), (0.15, 2.975), (0, 2.975)], mat=IRON, segments=6)
k.lathe("Roof", [(0, 3.355), (0.27, 3.37), (0.2, 3.43), (0.09, 3.52), (0.04, 3.56), (0, 3.56)], mat=IRON, segments=6, round=0.008)
k.lathe("Top", [(0, 3.55), (0.03, 3.56), (0.018, 3.59), (0.035, 3.63), (0.008, 3.67), (0, 3.73)], mat=IRON)
for side in (-1, 1):
    scroll = [(side * 0.05, 0, 2.3), (side * 0.2, 0, 2.42), (side * 0.27, 0, 2.58), (side * 0.19, 0, 2.66), (side * 0.13, 0, 2.58)]
    k.tube("Scroll", scroll, 0.013, mat=IRON)
k.finish("lamp", view=-14)
```

## Another route: a model made from a picture

For a one-off organic thing seen whole or from a distance (a statue, a mascot, a rock, their own
toy from a photo), a generated model beats parts: in a game, `catalog.search` then `game_model.prop`;
elsewhere, a picture-to-3D tool where one is offered to you. Then `bring` it, add what must be
crisp with the verbs (a base, lettering, a part that moves), and `finish` it. Without such a tool,
build it with the kit. Never generate a thing with flat faces, moving parts, or stated sizes.

## Parts that move

A door, a lid, a drawer, a wheel is one object with its origin where it turns, so a game turns it:
`k.moving("Front wheel", [tire, rim, spokes], pivot=(0, -.7, .34), axis="x")`, the parts in any
number. `open=` turns it that many degrees about `axis`, right-handed: a lid hinged at its back edge
lifts with a negative `open` about x. Keys, rigs, and joints: [animation.md](animation.md). The
report's `triangles` is the count a game gets.

A character or animal built with the kit says where it bends, before `finish`, with the numbers its
parts were made with (one side; the other is mirrored). Name parts for what they are (`Sleeve`,
`Boot`, `Beard`, `Belt`, `Tail`, `Robe skirt`, `Cape`, `Hair`), so each follows the right bone or
hangs loose. Front is -Y.

```python
k.joints(neck=(0, 0, .66), head=(0, 0, .71), shoulder=(.13, 0, .56), elbow=(.2, 0, .45),
         wrist=(.22, -.02, .35), hip=(.08, 0, .22), knee=(.08, 0, .16), ankle=(.085, 0, .08))
```

A four-legged one: `k.joints("quadruped", neck=…, head=…, shoulder=…, elbow=…, wrist=…, hip=…,
knee=…, ankle=…, chains={"tail": [root, middle, tip]})`. Then
`selkies-modal-pose-tool pose gnome.blend wave sit_chair` ([posing.md](posing.md)).

A person in clothes: a body of `limbs` and, as parts of their own, a skirt or robe (`lathe` with
`wall`), a cape (`membrane`), a belt, boots. Face, hair, and headwear:

- `k.face(at, width, expression="calm")`: eyes, lids, brows, and a mouth. `at` is on the face between
  the eyes, `width` the head's there. `expression`: `calm`, `happy`, `angry` (grumpy, stern),
  `surprised`, `sad`. Calm unless they ask for another. Add the nose yourself.
- `k.hair(at, radius, length)`: hair for the head centered at `at`; `length` is how far below `at` it
  falls, 0 is short.
- `k.wear(crown, [head, hair])`: sets a hat or crown down on them.

## Hand over

The `.blend`, the `.glb` (`library_keep`), one picture, and one line on what they can change:
"Every part is named and editable; the legs, the cloth color, and the size are one number each."
