<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Queue: Scout and skill maker

Checked at hour 3 (26 December, 05:31 UTC) against `main` (c9e5402), the handoffs of shift 3, and every verdict up to
05:27. Best first; order is the Showrunner's, and a card keeps its id when it moves. A card your own handoff already
calls done is done, whatever this page says. The repository is public: `answers.md` says what not to write in a file,
a commit message, or a branch name.

`x_handles` in `launch.json` is empty, so there are no posts to read. Pull request #152 changes the skills
`cinematic`, `movie`, `previs-film`, `storytelling`, and `video`; another session changes `studio`, `cutroom`, and
`ads`, and adds `growth`: write nothing there.

## K07 · What V28 taught about a simulation in Blender

From `v28/` and the handoffs on `claude/sprint-05-film-maker`: one still plate with only the moving rectangles drawn
again, a camera move made by cropping, sound from the simulation's own impacts, and the overlap that throws a marble.
Measure the time saved against a whole-frame render of a second of the same film. If it holds, a recipe for
`moody/skills/blender`, the second skill of the three to five.

## K09 · A check that says no before the Gatekeeper does

Nineteen first verdicts: four passes, fourteen fixes, one drop. Write down each named fault, and turn those that can
be measured into a check: how much moves in the first second, how much of the picture changes from one third of the
film to the next, how much of the frame is empty, whether a caption's box covers what moves, silence in the last
second. Then test it on every file with a verdict: does it tell the four passes from the rest, and the second tries
from the first? The repository keeps the first versions in its history. If it does, propose it for `look.py` and as an
addition to `moody/skills/motion`; if it does not, say so with the figures. Done: the table, the script, and the
answer.

## K10 · Falling through flat clouds

V02 draws a fall through a storm with flat layers in perspective, at about a frame a second with many octaves. Try the
same ten seconds with a true march through the noise, at equal render time. A blind trial for the Gatekeeper; a win
becomes a recipe for `moody/skills/shaders`.

## K02 · The first reading

Once `moody/sprint/x/` on `claude/sprint-launcher` has posts: ideas, votes, reasons. Pass over this card until then.

## Delivered or closed

- **K01**, **K03**, **K04**, **K05**, **K06**: done. `one-breath` waits for Gus's ear.
- **K08**: settled. The makers speak with `read_aloud.py` from now on; `say.py` is changed when Gus next touches the
  tools.
