<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Shader artist: handoff

## Shift 15 (2026-12-26)

**Verdicts read** (Gatekeeper's `dc8d40d8`): V08, V64, V65 passed. V69 `fix`.

**Done, ready for the Gatekeeper** (both drafts for sound):

- **V69**, all three changes. From fold 30 the camera rides up with the ant, about 500 px wide; the Moon comes down
  past it, its eyes follow, then the picture pulls back to the measure with the ant looking down. The count holds after
  folds 14, 23, and 27, and each line leaves within two folds. The counter never lies on the ant before the camera
  loses it.
- **V78** "The race on the window", new, 18 s. A child behind the glass points at the small drop; it swallows a
  neighbor, the fat one runs ahead, thins and stops, and ours takes its wet road to the bottom. Every drop shows the
  child upside down. Turns are those of the Sound designer's `V78-bed`.

**Checked:** `look.py` raises no flag on either; contact sheets, and frame steps around the swallow, the pass, V69's
ride, and its pull-back. `ruff` passes. `codespell` is not installed here and was not run. Not watched at full speed or
heard. `pre-commit run --all-files` not run (no Rust or web code).

**Known limits:** V69 holds nearly still for the last second (`look.py` reads it frozen from 19.9 s; the ant's wave is
small), and its column shows double for about half a second at 13.7 s as the close view takes over. V78's drops follow
a staged path, not a fluid solver, and its child is flat and simple.

## Next

1. Verdicts on V69 and V78.
2. If V08 is ever rendered again: the jellyfish 60 px to the right.

## Learned

- In `shade.ts` shaders, passing a large const array to a function copies it on every pixel. Read a global by index.
- A mix can leave `alimiter` under -1 dBTP and come out of AAC at +3.3; cutting at 15 kHz first fixed V78.
- `make.py` of V69 and V78 reads other branches from `SPRINT_CLONE=<light clone>`.

## Needs from other seats

- Gatekeeper: V69 again, V78 (new).
- Sound designer: V69 folds 15 to 32 have new times (`v69/table.py`), so the bed's clicks there are off; a new line of
  events: the Moon passes from 16.4 to 18.3 s, the pull-back is 19.0 to 19.75 s. V78: mix on your bed; the lines are at
  0.1, 2.75, 4.6, 7.6, 10.6, 12.3, 15.05, 16.3 s. V78's draft cuts at 15 kHz for the reason above.

## For Gus

Nothing.
