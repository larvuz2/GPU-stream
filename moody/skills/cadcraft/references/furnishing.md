<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# The furnished plan

The first drawing a person sees of their design, in the form the profession hands over: the
plan at real size with its walls cut solid, every door with its leaf and swing, every window,
the furniture and fixtures at their real sizes, each room's name and area, the dimensions, a
north arrow, a scale bar, and a title. It is how an architect proposes an arrangement, and the
person agrees it here, in the drawing, before anything is built in 3D. Everything below was run
on CADCraft 0.20.1's web build, the one the person's tab runs, on a test flat of 10.0 by 8.0 m
with two bedrooms; the commands are the ones a cloud engine takes, which was not run here.

## What it shows

| Element | Drawn as | Layer |
|---|---|---|
| Walls | closed outlines that stop at each opening, filled solid | `A-WALL`, the fill on `A-WALL-PATT` |
| Doors | the leaf standing open at 90° and its swing as a quarter circle; a sliding door as two panels in the wall | `A-DOOR` |
| Windows | the wall's two faces carried across the opening, two lines for the glass, the jambs | `A-GLAZ` |
| Furniture | beds, nightstands, wardrobes, desks, chairs, sofas, armchairs, tables, a TV unit: each at its size | `A-FURN` |
| Fixtures and equipment | the kitchen run as one outline 600 deep, the sink, hob, fridge, washer; the WC, basin, shower, bath | `A-EQPM` |
| Room names and areas | the name over its measured area, in the room's open floor | `A-ANNO-TEXT` |
| Dimensions | a chain of the openings along each front and the overall size outside it, closing on it | `A-ANNO-DIMS` |
| North arrow, scale bar | blocks of the library below | `A-ANNO-SYMB` |
| Title | "FLOOR PLAN - FURNITURE LAYOUT", the scale, the unit | `A-ANNO-TEXT` |

On a sheet it also gets a border and title block in a layout ([drafting.md](drafting.md)).

## Sizes to draw them at

Common sizes; ask the region (bed sizes differ most) and use the person's own pieces where they
name them. The clearances around them are in [checking.md](checking.md).

| Piece | Metric, mm | US | Block |
|---|---|---|---|
| Door leaf | 700 (WC, store), 800, 900 (accessible) | 28, 30, 32, 36 in | `DOOR-700`, `DOOR-800`, `DOOR-900`, `DOOR-1000` |
| Double door, sliding door | 1600 (two 800 leaves); 1800 opening | 60 in | `DOOR-DOUBLE-1600`, `DOOR-SLIDE-1800` |
| Single bed | 900 × 2000 (Europe), 900 × 1900 (UK) | twin 39 × 75 in | `BED-900x2000` |
| Double bed | 1400 × 2000, 1350 × 1900 (UK) | full 54 × 75 in | `BED-1400x2000` |
| Queen, UK king | 1600 × 2000, 1500 × 2000 (UK) | queen 60 × 80 in | `BED-1600x2000` |
| King, UK super king | 1800 × 2000 | king 76 × 80 in | `BED-1800x2000` |
| Nightstand | 450 × 400 | 18 × 16 in | `NIGHTSTAND-450` |
| Wardrobe | 600 deep; 1200 or 1800 wide | 24 in deep | `WARDROBE-1200`, `WARDROBE-1800` |
| Desk and chair | 1200 × 600; chair 450 × 450 | 48 × 24 in | `DESK-1200`, `CHAIR` |
| Sofa, armchair | three seats 2100 × 900, two 1600 × 900; armchair 850 × 850 | 84, 64 in long | `SOFA-3`, `SOFA-2`, `ARMCHAIR` |
| Coffee table, TV unit | 1200 × 600; 1800 × 450 | | `COFFEE-TABLE`, `TV-UNIT-1800` |
| Dining | four: 1200 × 800 table; six: 1800 × 900, chairs pushed 100 under it | 600 mm (24 in) of edge a person | `DINING-4`, `DINING-6` |
| Kitchen | the run 600 deep; sink unit 800, hob 600, fridge 600 × 650, washer 600 × 600 | 24 in deep run | `SINK-800`, `HOB-600`, `FRIDGE-600`, `WASHER-600` |
| Bathroom | WC 400 × 700, basin 500 × 420, shower 900 × 900, bath 1700 × 700 | | `WC`, `BASIN-500`, `SHOWER-900`, `BATH-1700` |

A size between these is the nearest block inserted at a scale: a US queen is `BED-1600x2000` at
`0.953 1.016`. The blocks are in millimeters; an inch drawing inserts them at 1/25.4
(`0.03937`).

## The library: one call

`engine_call(engine_id, "cmdline.script", {"text": …})` with the script below defines the 33
blocks, in 0.4 s in the tab (397 to 430 ms measured). `cmdline.script` runs lines as the command
line would; each symbol is drawn far west of the plan (from x = -200 m), made a block with its
own window, and leaves nothing behind. Send it once per drawing, after the layers exist, and
only where `drawing.inspect` lists no `DOOR-900` among its `blocks`: sent a second time, each
`-block` stops at its question whether to redefine, defines nothing, and leaves that symbol's
lines loose far west of the plan (206 objects, measured).

Every symbol's base point and direction is the same rule, so placing one is one line:

- **Doors**: the base is the hinge, on the face of the wall the door opens toward. The opening
  runs along +X, the leaf stands open along +Y. An x scale of -1 hinges it on the other jamb.
- **Pieces against a wall** (beds, wardrobes, sofas, the kitchen and bathroom fixtures): the base
  is the middle of the edge against the wall, and the piece runs along +Y into the room. At a
  rotation of 0 the wall is to its south, 180 north, 90 east, -90 west.
- **Free-standing pieces** (`CHAIR`, `COFFEE-TABLE`, `DINING-4`, `DINING-6`, `NORTH`): the base is
  the middle.
- **`WINDOW`** is one unit square, inserted at the outer face's start with its x scale the
  window's width and its y scale the wall's thickness: `-insert WINDOW 1200,0 2000 200 0`.

```text
-layer m 0

rectang f 0 -200000,0 -199960,700
arc c -200000,0 -199300,0 -200000,700
-block
DOOR-700
-200000,0
w -200800,-800 -199200,800

rectang f 0 -210000,0 -209960,800
arc c -210000,0 -209200,0 -210000,800
-block
DOOR-800
-210000,0
w -210900,-900 -209100,900

rectang f 0 -220000,0 -219960,900
arc c -220000,0 -219100,0 -220000,900
-block
DOOR-900
-220000,0
w -221000,-1000 -219000,1000

rectang f 0 -230000,0 -229960,1000
arc c -230000,0 -229000,0 -230000,1000
-block
DOOR-1000
-230000,0
w -231100,-1100 -228900,1100

rectang f 0 -240000,0 -239960,800
arc c -240000,0 -239200,0 -240000,800
rectang f 0 -238440,0 -238400,800
arc c -238400,0 -238400,800 -239200,0
-block
DOOR-DOUBLE-1600
-240000,0
w -240900,-900 -237500,900

rectang f 0 -250000,-35 -249050,-5
rectang f 0 -249150,5 -248200,35
-block
DOOR-SLIDE-1800
-250000,0
w -250100,-135 -248100,135

line -260000,0 -259999,0

line -260000,1 -259999,1

line -260000,0.45 -259999,0.45

line -260000,0.55 -259999,0.55

line -260000,0 -260000,1

line -259999,0 -259999,1

-block
WINDOW
-260000,0
w -260100,-100 -259899,101

rectang f 0 -270450,0 -269550,2000
rectang f 60 -270330,60 -269670,460
line -270450,700 -269550,700

line -270450,700 -270190,960

-block
BED-900x2000
-270000,0
w -270550,-100 -269450,2100

rectang f 0 -280700,0 -279300,2000
rectang f 60 -280620,60 -280040,460
rectang f 60 -279960,60 -279380,460
line -280700,700 -279300,700

line -280700,700 -280440,960

-block
BED-1400x2000
-280000,0
w -280800,-100 -279200,2100

rectang f 0 -290800,0 -289200,2000
rectang f 60 -290720,60 -290040,460
rectang f 60 -289960,60 -289280,460
line -290800,700 -289200,700

line -290800,700 -290540,960

-block
BED-1600x2000
-290000,0
w -290900,-100 -289100,2100

rectang f 0 -300900,0 -299100,2000
rectang f 60 -300820,60 -300040,460
rectang f 60 -299960,60 -299180,460
line -300900,700 -299100,700

line -300900,700 -300640,960

-block
BED-1800x2000
-300000,0
w -301000,-100 -299000,2100

rectang f 0 -310225,0 -309775,400
circle -310000,200 110
-block
NIGHTSTAND-450
-310000,0
w -310325,-100 -309675,500

rectang f 0 -320600,0 -319400,600
line -320550,300 -319450,300

line -320450,240 -320450,360

line -320300,240 -320300,360

line -320150,240 -320150,360

line -320000,240 -320000,360

line -319850,240 -319850,360

line -319700,240 -319700,360

line -319550,240 -319550,360

-block
WARDROBE-1200
-320000,0
w -320700,-100 -319300,700

rectang f 0 -330900,0 -329100,600
line -330850,300 -329150,300

line -330750,240 -330750,360

line -330600,240 -330600,360

line -330450,240 -330450,360

line -330300,240 -330300,360

line -330150,240 -330150,360

line -330000,240 -330000,360

line -329850,240 -329850,360

line -329700,240 -329700,360

line -329550,240 -329550,360

line -329400,240 -329400,360

line -329250,240 -329250,360

-block
WARDROBE-1800
-330000,0
w -331000,-100 -329000,700

rectang f 0 -340600,0 -339400,600
-block
DESK-1200
-340000,0
w -340700,-100 -339300,700

rectang f 40 -350225,-225 -349775,225
line -350225,165 -349775,165

-block
CHAIR
-350000,0
w -350325,-325 -349675,325

rectang f 40 -360800,0 -359200,900
line -360800,220 -359200,220

line -360600,220 -360600,900

line -359400,220 -359400,900

line -360000,220 -360000,880

-block
SOFA-2
-360000,0
w -360900,-100 -359100,1000

rectang f 40 -371050,0 -368950,900
line -371050,220 -368950,220

line -370850,220 -370850,900

line -369150,220 -369150,900

line -370283,220 -370283,880

line -369717,220 -369717,880

-block
SOFA-3
-370000,0
w -371150,-100 -368850,1000

rectang f 40 -380425,0 -379575,850
line -380425,200 -379575,200

line -380225,200 -380225,850

line -379775,200 -379775,850

-block
ARMCHAIR
-380000,0
w -380525,-100 -379475,950

rectang f 30 -390600,-300 -389400,300
-block
COFFEE-TABLE
-390000,0
w -390700,-400 -389300,400

rectang f 0 -400900,0 -399100,450
line -400700,120 -399300,120

-block
TV-UNIT-1800
-400000,0
w -401000,-100 -399000,550

rectang f 0 -410600,-400 -409400,400
rectang f 40 -410525,300 -410075,750
line -410525,690 -410075,690

rectang f 40 -410525,-750 -410075,-300
line -410525,-690 -410075,-690

rectang f 40 -409925,300 -409475,750
line -409925,690 -409475,690

rectang f 40 -409925,-750 -409475,-300
line -409925,-690 -409475,-690

-block
DINING-4
-410000,0
w -410700,-850 -409300,850

rectang f 0 -420900,-450 -419100,450
rectang f 40 -420825,350 -420375,800
line -420825,740 -420375,740

rectang f 40 -420825,-800 -420375,-350
line -420825,-740 -420375,-740

rectang f 40 -420225,350 -419775,800
line -420225,740 -419775,740

rectang f 40 -420225,-800 -419775,-350
line -420225,-740 -419775,-740

rectang f 40 -419625,350 -419175,800
line -419625,740 -419175,740

rectang f 40 -419625,-800 -419175,-350
line -419625,-740 -419175,-740

-block
DINING-6
-420000,0
w -421000,-900 -419000,900

rectang f 0 -430400,0 -429600,600
rectang f 60 -430330,120 -429670,520
circle -430000,320 35
circle -430000,60 30
-block
SINK-800
-430000,0
w -430500,-100 -429500,700

rectang f 0 -440300,0 -439700,600
circle -440140,170 90
circle -439860,170 70
circle -440140,430 70
circle -439860,430 90
-block
HOB-600
-440000,0
w -440400,-100 -439600,700

rectang f 0 -450300,0 -449700,650
line -450300,600 -449700,600

line -450300,0 -449700,600

-block
FRIDGE-600
-450000,0
w -450400,-100 -449600,750

rectang f 0 -460300,0 -459700,600
circle -460000,300 220
-block
WASHER-600
-460000,0
w -460400,-100 -459600,700

rectang f 30 -470200,0 -469800,180
ellipse c -470000,430 -470000,700 180
-block
WC
-470000,0
w -470370,-100 -469630,800

rectang f 40 -480250,0 -479750,420
ellipse c -480000,220 -480000,370 170
circle -480000,60 20
-block
BASIN-500
-480000,0
w -480350,-100 -479650,520

rectang f 0 -490450,0 -489550,900
line -490450,0 -489550,900

line -489550,0 -490450,900

circle -490000,450 40
-block
SHOWER-900
-490000,0
w -490550,-100 -489450,1000

rectang f 0 -500850,0 -499150,700
rectang f 200 -500780,70 -499220,630
circle -500620,350 30
-block
BATH-1700
-500000,0
w -500950,-100 -499050,800

circle -510000,0 450
line -510000,420 -510200,-300

line -510200,-300 -510000,-150

line -510000,-150 -509800,-300

line -509800,-300 -510000,420

solid -510000,420 -510000,-150 -509800,-300


text -510055,520 150 0 N

-block
NORTH
-510000,0
w -510550,-550 -509450,845

rectang f 0 -520000,0 -519000,100
rectang f 0 -519000,0 -518000,100
rectang f 0 -518000,0 -517000,100
rectang f 0 -517000,0 -516000,100
rectang f 0 -516000,0 -515000,100
solid -520000,0 -519000,0 -520000,100 -519000,100

solid -518000,0 -517000,0 -518000,100 -517000,100

solid -516000,0 -515000,0 -516000,100 -515000,100

text -520030,160 125 0 0

text -519050,160 125 0 1

text -518050,160 125 0 2

text -515150,160 125 0 5

text -514850,0 125 0 m

-block
SCALEBAR-5M
-520000,0
w -520130,-100 -514625,447.5

```

## Placing everything

A second `cmdline.script` draws the walls and places every piece: `-layer m <layer>` and a blank
line make a layer current, `-insert <block> <x>,<y> <x scale> <y scale> <rotation>` places one
piece. The test flat's, in full:

```text
-layer m A-WALL

rectang f 0 0,0 1200,200
rectang f 0 3200,0 4600,200
rectang f 0 6200,0 10000,200
rectang f 0 0,7800 900,8000
rectang f 0 2500,7800 4200,8000
rectang f 0 4900,7800 6800,8000
rectang f 0 8800,7800 10000,8000
rectang f 0 0,200 200,2300
rectang f 0 0,3500 200,7800
rectang f 0 9800,200 10000,3000
rectang f 0 9800,3900 10000,7800
rectang f 0 200,4400 2400,4500
rectang f 0 3200,4400 3700,4500
rectang f 0 4400,4400 5900,4500
rectang f 0 6800,4400 9800,4500
rectang f 0 3400,4500 3500,7800
rectang f 0 5600,4500 5700,7800
-layer m A-GLAZ

-insert WINDOW 1200,0 2000 200 0
-insert WINDOW 4600,0 1600 200 0
-insert WINDOW 900,7800 1600 200 0
-insert WINDOW 4200,7800 700 200 0
-insert WINDOW 6800,7800 2000 200 0
-insert WINDOW 200,2300 1200 200 90
-layer m A-EQPM

rectang f 0 200,1300 800,3750
-layer m A-DOOR

-insert DOOR-900 9800,3000 1 1 90
-insert DOOR-900 5900,4500 1 1 0
-insert DOOR-700 3700,4500 1 1 0
-insert DOOR-800 3200,4500 -1 1 0
-layer m A-FURN

-insert BED-1600x2000 9800,6150 1 1 90
-insert NIGHTSTAND-450 9800,7225 1 1 90
-insert NIGHTSTAND-450 9800,5075 1 1 90
-insert WARDROBE-1800 5700,6600 1 1 -90
-insert BED-900x2000 200,6600 1 1 -90
-insert NIGHTSTAND-450 200,5850 1 1 -90
-insert DESK-1200 2600,7800 1 1 180
-insert CHAIR 2550,6950 1 1 0
-insert WARDROBE-1200 3400,6300 1 1 90
-layer m A-EQPM

-insert BATH-1700 4550,7800 1 1 180
-insert WC 5600,5600 1 1 90
-insert BASIN-500 5600,6500 1 1 90
-insert FRIDGE-600 200,4075 1 1 -90
-insert SINK-800 200,2900 1 1 -90
-insert HOB-600 200,1800 1 1 -90
-layer m A-FURN

-insert DINING-6 2800,2850 1 1 0
-insert SOFA-3 7400,3700 1 1 180
-insert COFFEE-TABLE 7400,2200 1 1 0
-insert TV-UNIT-1800 7400,200 1 1 0
-insert ARMCHAIR 5300,2200 1 1 -90
-layer m A-ANNO-SYMB

-insert NORTH 11600,7300 1 1 0
-insert SCALEBAR-5M 0,-2900 1 1 0
```

Then, each an `engine.execute`:

```text
layer.current {"name": "A-WALL-PATT"}
hatch {"handles": [the A-WALL handles], "pattern": "SOLID"}      the walls filled, as a plan is cut
area {"points": [[200, 4500], [3400, 4500], [3400, 7800], [200, 7800]]}     → 10560000: 10.56 m2
layer.current {"name": "A-ANNO-TEXT"}
mtext {"at": [1600, 5000], "text": "BEDROOM 2\\P10.56 m2", "height": 150, "width": 2400, "attach": 5}
text {"at": [0, -1900], "text": "FLOOR PLAN - FURNITURE LAYOUT", "height": 250}
layer.current {"name": "A-ANNO-DIMS"}
dimstyle {"name": "PLAN-50", "current": true, "DIMSCALE": 50, "DIMDEC": 0, "DIMBLK": "_ARCHTICK", "DIMTAD": 1}
dimlinear {"p1": [0, 0], "p2": [1200, 0], "at": [600, -700], "rotation": 0}
dimcontinue {"points": [[3200, 0], [4600, 0], [6200, 0], [10000, 0]]}
dimlinear {"p1": [0, 0], "p2": [10000, 0], "at": [5000, -1250], "rotation": 0}
```

The A-WALL handles come from `drawing.inspect {"entities": true}`, filtered by layer. Text and
dimensions are sized for 1:50 here; [starting.md](starting.md) has the sizes for other scales.
On the test flat: 17 wall outlines, all closed; 32 blocks placed; four rooms of 40.32, 13.53,
10.56, and 6.93 m2 read back with `area`; 13 dimensions; one solid fill.

## Before you show it

- **Every door sweeps free.** A door's sweep is the square of its leaf from the hinge; nothing
  may stand in it. Work it out from the footprints below. On the test flat all four sweeps were
  clear; a wardrobe first set at 5000 to 6200 in bedroom 2 stood in that door's sweep (it
  reached 5300), and moving it to 5700 cleared it.
- **The clearances of [checking.md](checking.md)**: beside a bed, in front of a wardrobe, the
  kitchen's work aisle, in front of a WC. The test kitchen's aisle, counter front to table end,
  was 1100 against the 1065 it needs.
- **`count {}` is the furniture schedule**: each block by name with how many, which is the list
  the person or a supplier reads.

Footprints, in each block's own coordinates (x across, y into the room), to compute sweeps and
clearances: beds ±width/2 by 0 to 2000; `NIGHTSTAND-450` ±225 by 0 to 400; wardrobes ±width/2
by 0 to 600; `DESK-1200` ±600 by 0 to 600; `CHAIR` ±225 by ±225; `SOFA-3` ±1050 and `SOFA-2`
±800, by 0 to 900; `ARMCHAIR` ±425 by 0 to 850; `COFFEE-TABLE` ±600 by ±300; `TV-UNIT-1800` ±900
by 0 to 450; `DINING-4` ±600 by ±750 and `DINING-6` ±900 by ±800 with their chairs; `SINK-800`
±400, `HOB-600` ±300, `WASHER-600` ±300, by 0 to 600; `FRIDGE-600` ±300 by 0 to 650; `WC` ±200
by 0 to 700; `BASIN-500` ±250 by 0 to 420; `SHOWER-900` ±450 by 0 to 900; `BATH-1700` ±850 by 0
to 700.

Then show it as it prints (`ui.render` with `"background": "white", "plot_style":
"monochrome.ctb"`, then `preview`), with each room's area in your message, and ask the one
question: is this the arrangement to build on? The model in Blender follows the plan they
approve.

## Into 3D

The `handoff.md` import gives each of these blocks its own height: the outline rises (a bed to
0.5 m, a wardrobe 2.1, a dining table 0.75 with its chairs at 0.45, a fridge 1.8), the details
inside it stay lines, and the kitchen run on `A-EQPM` rises to the 0.9 of a worktop. On the
test flat that made the furniture 440 faces from 0.4 to 2.1 m high, the fixtures 122.

## Traps, each seen

- **`new {}` is an inch drawing**: its dimension text is 0.18 units, so at building size the
  figures were too small to see. Start a plan with `new {"metric": true}`, as
  [starting.md](starting.md) says, and check `units {}` (`insunits` 4).
- **There is no ² in CADCraft's lettering**: `m²`, `\\U+00B2`, and a style naming "DejaVu Sans"
  all drew a box after the m. Write areas as `m2`.
- **In a script, TEXT asks for another line until it gets a blank one**: without the blank line
  the next lines of the script became text. LINE ends on a blank line too.
- **RECTANG keeps the last fillet**: every rectangle in a script says its own, `rectang f 0` for
  square corners.
- **A block made with `-block` takes what lies wholly inside its window** (`w x0,y0 x1,y1`) and
  deletes it from the drawing: keep each symbol alone in its window.
