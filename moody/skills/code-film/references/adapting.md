<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Adapting a style to a new subject

A style is a working program. Its look comes from a few mechanisms the recipe names (the way a
headlamp's light is reflected in standing water, the way paper is lit through its cuts, the way
clay takes a thumbprint), and its subject is a smaller part of the code that those mechanisms
are applied to. You change the subject and keep the mechanisms.

## Read before you write

After `cutroom codefilm extract N`, three things say where to work:

- **`keep`** (printed by `extract` and `code`): the mechanism. Do not edit what it names. In the
  wet street it is the matched exposures in `Night::expose` and binding the moving light to the
  same body in both cameras (the street and its mirror image).
- **`change`**: the subject. In the wet street it is `Car::render` in `coach.hpp`, and the light
  and contact patches in `Night::road` that have to match the new vehicle.
- **`recipe.json`**, under `recipe`: `form`, `surface`, `optics`, and `timing` are the look in
  words with measurements; `check` is what must still be true at frame `frame`. Read them once.

Then read the files `change` names, whole, and search the rest of the unit for every place the
old subject's fields are used (`grep -n "car\." *.cpp *.hpp`): the subject is usually read in
two or three places besides where it is drawn (its light on the ground, its shadow, its spray).

## Rewrite the subject, not the scene

- **Keep the interface.** Leave the type's name, constructor, and every field other code reads
  (in the wet street: `t`, `s`, `head`, `forward`, the axis `a`), and give them the new subject's
  values. Other code then keeps working unchanged.
- **Build it from the helpers the file already has**: boxes, rods, balls (`orb`), tubes, a mesh
  of a function, each with its color and gloss. Units are meters, y up. Copy the old subject's
  materials (a glossy paint lit by the scene's own `light` and `glint`) so the new one sits in
  the same light.
- **Size changes everything around it.** A subject much smaller or larger than the old one moves
  its light's height, its footprint on the ground, and how long it is on screen. Shrink or grow
  the contact shadow and the light pool to the new footprint, move the lamp to where it is on the
  new subject, and, for a small subject, slow it or bring its path nearer the camera so it is in
  the frame long enough to read.
- **A light that is now smaller must be brighter** to make the same reflection: the reflection
  is the lamp's image, so a lamp a third the size needs several times the brightness to leave
  the same column on the water.
- **Physics stays true**: wheels turn by the distance travelled over their radius, a two-wheeler
  leans into a curve by `atan(v*v / (9.8 * radius))`, a thing that falls accelerates.
- **Keep the timing beats** the recipe's `timing` gives (the approach, the turn, the change at
  five seconds) unless the person's story needs others; then change them in the one place time
  is read.

## Prove it, then render

1. `cutroom codefilm proof DIR --at 0,30,60,90,120,143` after the first edit: does it build, is
   the subject where you meant, in the light you meant? Look at `out/proof.jpg`.
2. A crop of the hardest frame at full size (`proof --at 76 --width 1024`, then
   `preview(..., look=true)` of `out/proof-076.png`): the subject's shape, the contact with the
   ground, the reflection.
3. The hardest second in motion at 512 wide (`render DIR --width 512 --start 60 --frames 36
   --name test`), its sheet looked at.
4. The film.

## Worked example: a delivery scooter on the wet street (style 503)

The study is a 10-meter tram on rails, sweeping its headlamp across a flooded crossing. The
adaptation keeps the street, the rain, the mirror camera, the exposures, and the signal, and
changes the vehicle:

- `coach.hpp`: `Car::render` draws a scooter instead (two spoked wheels that turn with the
  distance, a glossy leg shield and body lit by the tram's own `light` and `glint`, an orange
  insulated box with reflective piping on the rack, a rider in a rain cape and a white helmet,
  mirrors, a tail lamp, and the headlamp at 0.98 m). The constructor keeps `t`, `s`, `head`,
  `forward`, and the axis, with a 1.24 m wheelbase instead of 6.1 m, a lean into the curve of
  the rails, and a slower path (6.5 m/s instead of 8) so the smaller vehicle stays in frame
  until 4.5 s. The headlamp is three times brighter than the tram's, being a third its size.
- `main.cpp`, `Night::road`: the contact shadow, the light under the body, and the shadow on the
  water are sized to a scooter's footprint instead of a tram's.
- `rain.hpp`: the spray thrown from the wheels comes from the scooter's two contact patches.

`coach.hpp` became 108 lines in place of 196, three lines changed in each of the other two, and
two rounds of proofs to get it right: the first showed the scooter too small and gone by 3.5 s,
with too weak a reflection; slowing it and brightening the lamp fixed both, and a full-size crop
of frame 96 confirmed the rider, the box, and both wheels on the water.

## Longer than six seconds

A study's program draws frames 0 to 143 of its own timeline. For more:

- **Several shots**: adapt the study more than once (another camera, another moment), render
  each, and join them with `cutroom edit` (`add`, then `render`).
- **One longer shot**: write `shot.cpp` in the folder, a C++20 program with
  `main(argc, argv)` taking width, height, first frame, and count, that includes the unit's
  headers by name and writes that many packed RGB frames to standard output, with its own clock.
  `cutroom codefilm proof DIR --solo shot.cpp --at ...` and `render DIR --solo shot.cpp --frames
  288` draw it. The study's own `main` is the model to copy.
- [upstream/printing.md](upstream/printing.md) is upstream's method for a film of several shots
  printed from one program.
