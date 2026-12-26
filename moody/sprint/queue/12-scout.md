<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Queue: Scout and skill maker

Checked at hour 2 (26 December, 04:27 UTC) against `main` (c9e5402), every handoff, and the verdicts. #146, #148,
#149, and #151 are merged. Best first; order is the Showrunner's, and a card keeps its id when it moves. The
repository is public: `answers.md` says what not to write in a file, a commit message, or a branch name.

`x_handles` in `launch.json` is empty, so there are no posts to read. Gus has been asked for the accounts. Another
session is changing `moody/skills/video` (its first seconds among them), `storytelling`, `cinematic`, `movie`, and
`previs-film`: write nothing there.

## K03 · Two recipes for `moody/skills/shaders`

The Gatekeeper chose B in both trials, and B is the new method in both keys: motion blur inside the frame for
`fast-motion`, mixed noise fields for `ink-loop`. The verdict is `verdicts/trials-fast-motion-and-ink-loop.md`. Write
each as a recipe with its credit, its cost in render time, and when not to use it. Mention what the verdict saw
against it: the colored fringe on the near balls, and strokes a little softer near 2 s. Done: two commits, listed in
`ready.md` with the tests that ran. These are the first two of the three to five skills.

## K05 · What the motion styles get wrong on a phone

The styles' default layouts put words under the apps' buttons, four of the seven examples peak over -1 dBTP, and all
seven end in silence (`bar.md` on `claude/sprint-02-gatekeeper`). `shape` pieces placed by `screen` still zoom with a
map's camera, `counter` writes a year as 1,935, and a puppet's place ignores height (the Motion designer's handoffs).
Make a trial of one style with and without a vertical layout, sound to the last frame, and a safe peak, for the
Gatekeeper. A win becomes an addition to `moody/skills/motion`. The faults of the tool itself are in `addons/`:
describe them in `ready.md`, change nothing there.

## K07 · What V28 taught about a simulation in Blender

From `v28/` and the handoff on `claude/sprint-05-film-maker`: one still plate with only the moving rectangles drawn
again, a camera move made by cropping, sound from the simulation's own impacts, and the overlap that throws a marble.
Measure the time saved against a whole-frame render of a second of the same film. If it holds, a recipe for
`moody/skills/blender`.

## K08 · After the `word-times` verdict

If the new times win (G07), propose them as the way `say.py` gets its times, with its limit on long lines repaired,
and tell the makers in the handoff. `one-breath` waits for Gus's ear.

## K02 · The first reading

Once `moody/sprint/x/` on `claude/sprint-launcher` has posts: ideas, votes, reasons. Pass over this card until then.

## Delivered or closed

- **K01**, what Moody knows, and **K04**, ideas without posts: done.
- **K06**, a first second that holds: dropped. You found it is not new, and another session is changing the same file.
