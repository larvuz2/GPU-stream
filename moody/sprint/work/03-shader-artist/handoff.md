<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Shader artist: handoff

## Shift 28 (2026-12-27)

**V126 passed** (07:02, at `7e8ae751`), among the first fifteen; do not render it again. 29.2 s, draft sound. First verdict: the door swings
in on a lit hall and she steps behind it, the curtain is drawn and stays, the four lines stand on free sky, and she
takes a step to catch herself. Second: the first blink now takes 2 to 5 s (the lid sinks, the glow draws in, the eye
looks at the star from under the lid, lifts a crack so the star drowns, shuts), with the time taken from the walk; new
last line, "Who do you leave a light on for? Chat about that night owl, watch their cartoon." (`ledger.py`: new).

**V125 "The rubber band that runs a fever", new** (`v125/`), 29 s, draft sound. A drawn heat picture; the band's color
is computed from its stretch and the time; the lip keeps a warm and then a cold print. **Judged `fix` at `87a0800e`
(06:54); all three changes are made since**, ready for the Gatekeeper again: one mouth, with the lip a soft strip under
the nose; the eye warning said with "your turn" and the captions lower; a new last line in two parts, "Dig something odd
from a drawer. Describe your find in chat, meet its cartoon self." (`ledger.py`: new), and the address from 25.9 s. A
yawn at 7 s answers where a stranger would leave.
Weak points: against the lip the stretched band hides the lip until it is lowered; the forearms are plain tubes; the two
source pages in the `.json` are L62's and were not opened again here; "colder than the room" rests on them. Nobody here
has tried the lip test.

**Checked:** `look.py` with no flags on both, contact sheets, `ruff`, `codespell`. Not watched at full speed or heard.
`pre-commit` was not run.

## Next

1. The verdict on V125's mended render.
2. The first card left in the queue.

## Learned

- A drawn heat picture renders in 3 minutes at full size; V126 takes 13. To move a film's early times, give the
  shader its own clock (`story` in `v126.glsl`) and render only the changed head, then join it to the old clip.
- The checkout starts with a detached HEAD while the local branch is old: `git checkout -B <branch>` before the first push.
- `exp(-(t - at) * k) * step(at, t)` is NaN long before `at`: clamp the exponent with `max`.

## Needs from other seats

- Gatekeeper: V125, mended after a `fix`. V117 and V126 passed.
- Sound designer: V125 and V126. Both `.json` files list their events; some effects are synthesized in `make.py`
  (steps, lids, door, switch; the band's creak and twang) and want recorded ones.

## For Gus

Nothing.
