<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# One-take motion pieces

One unbroken camera move that travels through places or ideas, each turning into the next: into
a seed and out as a forest, through a window into another season, down a spiral of clocks into
a sea. The pleasure is the transformation, so the joins have to be seamless and each place has
to be clear while the camera is in it.

## The look, in words

Pick one material world and keep it from end to end: polished miniatures, glass and light,
paper craft, soft clay. Name its surfaces and its palette once, with hex values, and repeat
them in every beat: brass `#B08D57`, glass teal `#3FA7A3`, night `#0E1426`.

## The sheet

One keyframe per place the camera passes through, all made from the first as a reference so
they share the light, the lens, and the material (sheet.md); a cutout of the traveler where
something travels with the camera (a paper bird, a drop of water).

## Making it

From references on `cinematic`, one take of up to 43 seconds, the place keyframes in the order
the camera reaches them, at most 9 pictures in all. Give each place its seconds, and say how each join happens: the camera
dives into an object that becomes the next place, or a shape in one place matches a shape in the
next. Each place has something near, something far, and things moving of their own. One kind of
camera move throughout (a forward glide, a slow spiral). A piece longer than
43 seconds is two takes, the second starting from the last frame of the first
(`video_frame(tag, at="last", save_to=...)`), cut in the Cut Room.

## An example

```text
@seed - a seed on dark soil. @roots - roots under the ground, lit from within. @canopy - a forest canopy at dawn.
@bird-cut - a small paper bird.
One continuous shot, 30 seconds, the camera always gliding forward.
0-8 s: Close on a seed @seed on dark soil, grass blades huge and soft at both edges of the foreground, a distant
window of pale sky top right. The paper bird @bird-cut drops in from top left, lands beside the seed, and folds its
wings one then the other; soil grains roll from its feet. A dew drop swells on a blade, an ant crosses the bottom left
to right, the grass sways out of step. The camera glides past the bird into a crack in the seed's shell, its edges
sliding by on both sides.
8-18 s: Inside, the dark opens into glowing roots @roots spreading in every direction, near ones thick and soft, far
ones fine and bright. The bird flies ahead of the camera between them, banking left then right, its shadow sliding
over the roots a beat behind. Light pulses travel up the roots at different speeds; motes of soil sift down; a root
tip curls open.
18-26 s: The roots twist together into a trunk; the camera rises with the bird up through it, rings of wood passing,
beetles of light scattering sideways, and bursts out into the canopy @canopy at dawn, leaves parting top and bottom.
26-30 s: The camera slows above the treetops as the bird circles once in the sunlight. Mist drifts right to left
below, a flock lifts far off, leaves flash on their own rhythms.
Look: polished paper-craft miniatures, soft studio light, shallow depth of field. Colors: soil #2A1E17, root glow
#E8B44A, leaves #5E9C57, dawn #F6D7A7.
Sound: paper wings, a soft rush of air that grows, wood creaking, birds at the end. No voice.
Music: 0-8 s, one low held tone and a few bell notes; 8-18 s, a marimba pattern joins; 18-26 s, it climbs; 26 s,
it opens into warm strings and fades.
Constraints: one continuous shot with no cuts; every place joins the next through the camera's move. No text, no
subtitles, no logos, no watermark.
```

## What goes wrong

- **It cuts instead of flowing**: "one continuous shot with no cuts" first and last, and a join
  written for every change of place.
- **The places blur together**: fewer places, more seconds each.
- **The traveler is lost**: its cutout first among the references, and where it is in every beat.
