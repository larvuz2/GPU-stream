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

The hero keyframe at the story's strongest moment; the main character cut out and turned
around (sheet.md) when the story has more than one shot of them; each place as a clean plate.

## Making it

A story of several moments is made from references on `cinematic`, each moment a timed beat with a
hard cut, up to 43 seconds a take. A single painting coming alive is made from its first frame. Keep
each motion small and readable, as a hand-painted film would, and give the frame several, each on
its own rhythm: a tail flick, lantern light that flickers, steam that curls, water that ripples, a
slow drift of the camera across the picture. Big fast motion is where the paint breaks into 3D, so
the event of the first three seconds is a small quick thing and a large reaction: a fish that drops,
eyes that fly open.

Every prompt ends with the lock: "Keep the hand-painted look in every frame: the brushstrokes,
the paper texture, and the ink outlines. Never turn into 3D, a render, or a photograph."

## An example

The take, from references (`@cat-cut`, `@cat-turn`, `@harbor-plate`, `@hero`), 20 seconds:

```text
@cat-cut - the orange cat: its shape, markings, and painted look. @cat-turn - the same cat from the side and back.
@harbor-plate - the harbor at dusk, empty: its layout and light. @hero - the look and the paint only.
0-4 s: Close, at plank height, on the orange cat @cat-cut asleep on the end of the pier, nose to the lens. A small
silver fish drops in from the top right, slaps the planks by its nose, slides, and stops against its paw. The cat's
eyes fly open, its ears shoot up, and it stares at the fish. Foreground bottom left, soft: a coil of rope. Behind,
lantern light breaks and joins on the water; a moth circles the post at the top right.
4-10 s: Hard cut, wide view of the harbor at dusk from low on the pier: the cat, small at center, looks left, then
right, and nobody is there. Top: houses stacked up the hill, windows lighting one by one from left to right. A small
boat slides in from the right, its wake opening behind it; a gull crosses high from right to left; washing on a
balcony lifts late.
10-15 s: Hard cut, from behind the cat: it trots along the pier toward the boat, the fish in its mouth, as a rope
snakes across the top and slaps the planks. The boat fills the right of the frame, a second silver tail showing over
its side. The planks' cracks pass under its paws; the masts rock out of step; smoke curls off a chimney to the left.
15-20 s: Hard cut, close: the cat sets its fish down on the planks; a fisherman's weathered hand reaches in from the
right and lays a second one beside it. The cat looks at the two fish, then sits, tail up, and looks up past the
lens's right edge. Behind, out of focus, the rope drips, the lantern steadies, and the last window on the hill comes on.
Where: the pier runs from bottom left to the right edge; the boat and the hand come from the right.
Camera: still for the fish, with a short push as the eyes open; a slow drift to the right in the wide view; a follow
at the cat's pace; a barely perceptible push on the last shot.
Look: gouache picture book, crisp dark ink outlines, visible paper grain. Colors: sky #F3C98B, sea #2E5E7E, houses
#E9DCC3, cat #D9772B, shadow #2B2A3A.
Sound: the fish's wet slap at once, gulls far off, water against wood, the rope slapping the planks. No voice.
Music: 0-4 s, none until one plucked note as the eyes open; 4-10 s, a lone concertina, curious; 10-15 s, plucked
strings quicken; 15 s, everything stops; 18-20 s, two soft rising notes.
Constraints: hard cuts only. The cat is the same in every shot. Keep the hand-painted look in every frame: the
brushstrokes, the paper texture, and the ink outlines. Never turn into 3D, a render, or a photograph. No text, no
subtitles, no logos, no watermark.
```

The fish pays in the first three seconds and asks who threw it; the empty pier, the second tail, and
the second fish each answer a little, and the hand answers last.

## What goes wrong

- **The paint turns into 3D** when things move fast or the camera swings: slow it down, and say
  the lock again first in the constraints.
- **Outlines boil** (flicker from frame to frame): smaller and slower motion, a still camera.
- **Faces change between shots**: the cutout and the turnaround first among the references.
