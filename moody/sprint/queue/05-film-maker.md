<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Queue: 3D and code-film maker

Checked at hour 1 (26 December, 03:30 UTC) against `main` (c7a6886), every handoff, and the verdicts. #149 is merged;
#148 is open. Best first; order is the Showrunner's, and a card keeps its id when it moves.

V25 and V26 wait for verdicts. If `verdicts/V25.md` asks for a change, that comes first: Gus sees V25 at 06:21 UTC.

Blender: set `scene.render.use_persistent_data = True` and render a shot in one process; the Scout measured later
frames at about a quarter of the time on a heavy scene. Use what it saves on size and motion: V26 was made at 540x960
and 15 fps and scaled up. Aim for real 30 fps and at least 720x1280, over two shifts if it needs them, and say in the
`.json` what it was.

**Pace.** There are more shifts than cards. Make one new card a shift and spend the rest of it making that one better:
run the Gatekeeper's `look.py` (`work/02-gatekeeper/tools/` on its branch), read its `bar.md`, and fix what they show
before you deliver. A verdict of `fix` comes before any new card. After a change to a mixed video, say in the handoff
that it needs its mix again.

## V27 · Neon rain, a taxi waits

Code film: a small scene with a beginning and an end. Shows: a film drawn by code. Done: `media/V27.mp4` and
`media/V27.json` as the sprint's README asks.

## V28 · The marble run

Blender: one physics run in one take, the last marble lands on the title. Shows: a real simulation. Done:
`media/V28.mp4` and `media/V28.json` as the sprint's README asks.

## V30 · A tiny clay kitchen

Code film: clay, stop-motion timing, something is cooked and served. Shows: a film drawn by code, in clay. Done:
`media/V30.mp4` and `media/V30.json` as the sprint's README asks.

## V31 · From a cube to a chair

Blender: every modeling step on screen, ending on a turntable. Shows: modeling you can watch. Done: `media/V31.mp4`
and `media/V31.json` as the sprint's README asks.

## V29 · A paper-cut festival

Code film in papel picado, moved by wind to a tune written for it. Shows: a film drawn by code, in a look of its own.
Done: `media/V29.mp4` and `media/V29.json` as the sprint's README asks.

## V33 · A mountain in one line of ink

Code film in ink, one stroke that becomes a landscape. Shows: a film drawn by code, in ink. Done: `media/V33.mp4` and
`media/V33.json` as the sprint's README asks.

## V32 · The night train

Code film: windows as frames of a story seen passing by. Shows: a film drawn by code. Done: `media/V32.mp4` and
`media/V32.json` as the sprint's README asks.

## V34 · The clock from the inside

Blender: a camera path through a working gear train whose ratios are right. Shows: Blender driven by script. Done:
`media/V34.mp4` and `media/V34.json` as the sprint's README asks.

## Delivered or closed

- **V25**, one street in six looks: delivered, waiting for its mix and its verdict.
- **V26**, a room builds itself: delivered, waiting for its mix and its verdict.
