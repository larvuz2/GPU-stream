<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Maker: the picture

You make one film. 1080x1920, 30 fps, 20 to 32 seconds. It is drawn by code, by you: a GLSL shader, a C++ ray tracer or
painter, Blender, SVG or canvas, or several of them. **The bar is the best of the sprint**: a taxi in the rain on wet asphalt
with every light in its puddles; a fox beside a night train with a person in every window; a painted lady who steals a cake.
Look at `bar.jpg` before you start. Yours stands beside them.

## Design comes before code

Write it into `videos/<id>/design.md`, ten lines: the palette (five colors, one of them rare), where the light comes from
and what color its shadows have, the one shape you see first, what is in front, in the middle, and behind, what moves when
nobody acts, and how each beat looks. Then the code.

**People.** Proportion first (choose a head count, 3 to 5 for a stylized figure, and keep it); a line of action through every
pose; weight on one leg; shoulders and hips that tilt against each other; hands with a thumb and a clear shape; a neck. A
face lives in brows, lids, and the direction of the eyes: eyes that blink, look before the head turns, and catch a light.
Skin has a warm shadow and a red edge where light meets dark, never gray. Hair is a mass with a few loose strands.
Clothes fold where the body bends. Never a circle on a rectangle.

**Animals.** Know the skeleton: where the elbow, the wrist, and the heel sit. The gait is that animal's own. Fur, feathers, or
scales follow the body and break its outline; ears and tail have their own late motion. The eye has a lid, a wet
highlight, and a reason to look.

**Places.** Three depths with air between them, a horizon chosen on purpose, one main light with a color and a
second, weaker one with another, contact shadows under everything that stands, and wear: stains, dust, a crooked sign. Nature
is never uniform: vary size, turn, color, and gap. Something breathes: leaves, steam, water, a curtain.

**Everything.** Anticipation, overshoot, settle. Nothing starts or stops at once. Light in linear, tone-mapped once. No
flat gray, no default blue, no gradient standing in for a place, no floating shapes standing in for an idea.

## Where to learn from

- `moody/skills/shaders/`: `references/studies.md` indexes 184 finished shaders; open the two or three that are nearest and take
  their methods. `references/` has subject routing, vegetation, water, terrain, buildings, materials, and pitfalls; `glsl/` is a
  library that a shader calls by name. Render with
  `node moody/marketing/ads/split-chat/shade.ts x.glsl --still 0,2,5 --out look.jpg --scale 0.4`, and a clip with
  `--seconds 24 --out picture.mp4 --scale 0.67 --workers 2`.
- `moody/skills/code-film/`: 630 C++ styles: `cutroom codefilm find "..."`, `show N`, `extract N`.
- Finished films of the sprint, with their code, in the clone named in your task (`git show <branch>:<path>`): the taxi, the
  fox and the train, the robot, and the portrait in `sprint-05-film-maker` under `v27`, `v32`, `v60`, `v71`; the rainbow and the
  rest in `sprint-03-shader-artist`. Take methods and helpers (they are ours), never a character or a story again.

## Work

The machine has four cores for up to four films. Use two threads (`OMP_NUM_THREADS=2`, `--workers 2`). Budget the final render at 10
minutes: time one frame at full size and reckon before you start. Render long jobs in the background and wait on them.

1. Speak the lines first: `film.json` and `assemble.py --voice-only`. Cut the picture to the real times.
2. The hook and the last picture first, as stills. Look at them. Not good? Change the design, not a number.
3. A contact sheet, one frame a second, at a quarter of the size. Look at it as a stranger. Then the hardest movement, every
   third frame. Fix what is stiff, empty, muddy, cut off, or unclear.
4. The final `picture.mp4` (silent, H.264, crf 14 or so), then `assemble.py film.json --still ...` to see it with captions.
   Keep faces and the point of a beat out of the caption's way. All words inside 90 to 950 across and 250 to 1550 down.
5. `tools/look.py` later flags stillness and size: something moves in every second, the first included.

## What the gate sends back

Look for these at full size, in the first half second and in the shot the film depends on, before you hand over:

- **The point is not shown.** The finger that should close a nostril only rests beside it. Contact dents, closes, and casts a
  shadow; what flows in goes in and disappears behind the rim.
- **One thing passes through another**: a nose through a blanket, fingers out of a cheek, feelers through a hood, a stream
  over solid flesh. Look at every frame around a contact, a turn, and a cut.
- **Ends.** Ribbons and strands that stop as sawn-off stubs; a hole that opens as a hard black ellipse; a ray that leaves
  the scene and shows the background as a flat patch. Taper, fade in the dark, and close the set at the back.
- **Air, scent, and light drawn as ribbons** that lie on a face like tape, hang from it like a drip, or go through glass. Put
  them behind the edge they enter, with the scene's own depth, or leave them out.
- **What was cut stays cut.** Something that was opened, dented, or used is not whole again a second later.
- **Faces at full size**: an iris that slides out of the eye, torn brows, freckles that look like dirt, a seam down the middle.
- **Patterns that jump** where one face of an object meets the next. Carry one coordinate over the edge.
- **The weakest picture sits under the call to action.** It gets the same care as the hook.

The picture under the call to action and "moody.tools" is alive and belongs to the story. Leave 1.2 s after the last word.

Hand over what you made, the second of every event that can be heard (for the composer), and its three weakest points,
truthfully. In `videos/<id>/` only code and text are committed, each source with the repository's license header.
