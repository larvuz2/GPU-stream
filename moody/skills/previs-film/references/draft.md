<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# The draft

The draft is a guide plan: the same plan `cinematic`'s rehearsal renders. It shows where the camera
goes and when things happen, in gray shapes, and nothing about how the film looks. Say that before
it plays.

A plan is JSON: `title`, `fps` 24, `aspect_ratio`, `shots`, `references`, `style`, `continuity`,
`audio`, `exclusions`. Each shot has `id`, `frames` (24 a second), `action`, `reveal`, `movement`
(a word or two, never empty), `camera` keys (`frame`, `eye` and `target` as [x, y, z] in meters,
`lens` 12 to 150 mm, `roll`), and `objects`: `id`, `shape` (person, box, ball, cylinder, tree, car,
plane), `color`, `size` [width, height, depth], and `keys` (`frame`, `position`, `rotation`, `pose`
among stand, walk, run, reach, point, crouch, turn, sit, idle, and `visible`).

- Ground is y 0, the camera looks toward negative z from positive z, so +x is the viewer's right.
- A person is 1.6 to 1.85 tall. A camera 1.5 to 1.6 high is eye level; 0.5 is low.
- Framing comes from distance and lens: on a 35 mm lens in 16:9 a person fills the frame height
  at about 2.9 m and half of it at about 5.8 m.
- Name each object by what it is (`gardener`, `potting_table`); the written camera uses that name,
  and a picture tagged with the same role, or the role followed by a word ("gardener body"), is
  tied to it.
- One or two people and at most a prop or two a shot. Boxes are enough for furniture.
- Keep shots 3 to 6 seconds, one move each, and let the last key be the move's last frame.

Check the shot sheet shot by shot: is the person whole when you meant it, is the entrance from the
side you meant, is the last frame of a move the framing you want to end on?
