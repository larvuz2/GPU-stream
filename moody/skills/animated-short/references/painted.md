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
with a hard cut, up to 43 seconds a take. A single painting coming alive is made from its first
frame. Keep each motion small and readable, as a hand-painted film would, and give the
frame several, each on its own rhythm: a tail flick, lantern light that flickers, steam that
curls, water that ripples, a slow drift of the camera across the picture. Big fast motion is where the paint breaks into 3D.

Every prompt ends with the lock: "Keep the hand-painted look in every frame: the brushstrokes,
the paper texture, and the ink outlines. Never turn into 3D, a render, or a photograph."

## An example

The take, from references (`@cat-cut`, `@cat-turn`, `@harbor-plate`, `@hero`), 20 seconds:

```text
@cat-cut - the orange cat: its shape, markings, and painted look. @cat-turn - the same cat from the side and back.
@harbor-plate - the harbor at dusk, empty: its layout and light. @hero - the look and the paint only.
0-5 s: Wide view of the harbor at dusk from low on the pier. Foreground bottom left, soft: a coil of rope and a
rusted ring. Center: the orange cat @cat-cut on the end of the pier, small, tail curled, facing right. Top: houses
stacked up the hill, windows lighting one by one from left to right. A small boat slides in from the right, its wake
opening behind it; the lantern's light breaks and joins on the water; a gull crosses high from right to left; washing
on a balcony lifts late.
5-11 s: Hard cut, closer, eye level with the cat: its ears turn first, then its head, then it stands and stretches,
front legs first, back arching. Behind it, soft, the boat's lantern swings and the fisherman coils a line; water
glints move left to right; the cat's whiskers stir in the breeze; a moth circles the post at the top right.
11-16 s: Hard cut, from behind the cat: it trots along the pier toward the boat, which fills the right of the frame,
as the fisherman throws a rope that snakes across the top and slaps the planks. The planks' cracks pass under its
paws; the masts rock out of step; smoke curls off a chimney to the left.
16-20 s: Hard cut, close: a small fish slides into the frame from the right and stops by the cat's paw; it looks at
the fish, then sits, tail up, and looks up past the lens's left edge. Behind, out of focus, the rope drips, the
lantern steadies, and the last window on the hill comes on.
Where: the pier runs from bottom left to the right edge; the boat comes from the right.
Camera: a slow drift to the right in the wide view; a slow push-in on the stretch; a follow at the cat's pace; a
barely perceptible push on the last shot.
Look: gouache picture book, crisp dark ink outlines, visible paper grain. Colors: sky #F3C98B, sea #2E5E7E, houses
#E9DCC3, cat #D9772B, shadow #2B2A3A.
Sound: gulls far off, water against wood, the rope slapping the planks, the fish's wet slap. No voice.
Music: 0-11 s, a lone concertina, slow; 11-16 s, plucked strings quicken; 16 s, everything stops; 18-20 s, two soft
rising notes.
Constraints: hard cuts only. The cat is the same in every shot. Keep the hand-painted look in every frame: the
brushstrokes, the paper texture, and the ink outlines. Never turn into 3D, a render, or a photograph. No text, no
subtitles, no logos, no watermark.
```

## What goes wrong

- **The paint turns into 3D** when things move fast or the camera swings: slow it down, and say
  the lock again first in the constraints.
- **Outlines boil** (flicker from frame to frame): smaller and slower motion, a still camera.
- **Faces change between shots**: the cutout and the turnaround first among the references.
