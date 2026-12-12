<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Painted 2D stories

A small story told in moving paintings: a picture book that breathes, an ink drawing whose
water flows, a watercolor town at dusk. The charm is that it still looks made by hand while it
moves, so the one thing to protect in every take is the paint.

## The look, in words

Choose one medium and say it the same way in every prompt:

| Medium | Say |
|---|---|
| Gouache picture book | flat opaque gouache, crisp dark ink outlines, visible paper grain, soft warm shadows |
| Watercolor | transparent watercolor washes that bloom at the edges, white paper showing through, pencil lines underneath |
| Ink and wash | black ink lines of varying weight, gray washes, one accent color |
| Cut paper | layered paper shapes with soft drop shadows between layers, torn edges, matte color |

Name four to six colors as hex values by role (sky, ground, the hero, the accent, the shadow),
for example a dusk harbor: sky `#F3C98B`, sea `#2E5E7E`, houses `#E9DCC3`, the cat `#D9772B`,
shadow `#2B2A3A`.

## The sheet

The hero keyframe at the story's most typical moment; the main character cut out and turned
around (sheet.md) when the story has more than one shot of them; each place as a clean plate.

## Making it

A story of several moments is made from references on `cinematic`, each moment a timed beat
with a hard cut, up to 45 seconds a take. A single painting coming alive is made from its first
frame. Keep motion small and readable, as a hand-painted film would: a tail flick, lantern
light that flickers, steam that curls, a page of water that ripples, a slow drift of the camera
across the picture. Big fast motion is where the paint breaks into 3D.

Every prompt ends with the lock: "Keep the hand-painted look in every frame: the brushstrokes,
the paper texture, and the ink outlines. Never turn into 3D, a render, or a photograph."

## An example

The take, from references (`@cat-cut`, `@cat-turn`, `@harbor-plate`, `@hero`), 20 seconds:

```text
@cat-cut - the orange cat: its shape, markings, and painted look. @cat-turn - the same cat from the side and back.
@harbor-plate - the harbor at dusk, empty: its layout and light. @hero - the look and the paint only.
0-5 s: Wide view of the harbor at dusk; the orange cat @cat-cut sits on the end of the pier, tail curled, watching a
small boat come in. Lantern light flickers on the water.
5-11 s: Hard cut, closer: the cat's ears turn toward the boat; it stands and stretches, front legs first.
11-16 s: Hard cut, from behind the cat: it trots along the pier toward the boat as the fisherman throws a rope.
16-20 s: Hard cut, close: a small fish lands on the planks in front of the cat; it sits, tail up, and looks up.
Where: the pier runs from bottom left to the right edge; the boat comes from the right.
Camera: a slow drift to the right in the wide view; still in the others.
Look: gouache picture book, crisp dark ink outlines, visible paper grain. Colors: sky #F3C98B, sea #2E5E7E, houses
#E9DCC3, cat #D9772B, shadow #2B2A3A.
Sound: gulls far off, water against wood, a rope thrown on planks. No music, no voice.
Constraints: hard cuts only. The cat is the same in every shot. Keep the hand-painted look in every frame: the
brushstrokes, the paper texture, and the ink outlines. Never turn into 3D, a render, or a photograph. No text, no
subtitles, no logos, no watermark.
```

## What goes wrong

- **The paint turns into 3D** when things move fast or the camera swings: slow it down, and say
  the lock again first in the constraints.
- **Outlines boil** (flicker from frame to frame): fewer moving things, a still camera.
- **Faces change between shots**: the cutout and the turnaround first among the references.
