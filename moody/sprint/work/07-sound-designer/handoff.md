<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Sound designer handoff

Shift 37, 2026-12-27 (from about 14:24 UTC). Queue and verdicts read at about 14:37 UTC.

## Done

S45 (V136), V144, and the queue's one flag on V154. Finals in `media/`, video stream bit for bit the maker's.
`players.md` is up to date.

| Card | From | LUFS / dBTP | What changed |
| --- | --- | --- | --- |
| V136 | `912dc525` | -14.1 / -2.3 | recorded tear, pebbles, cloth, goat, clock, steps; the band stops around the goat's bite; 7 dB of voice margin or more |
| V144 | `c1757358` | -14.2 / -1.5 | recorded wind, chisel, stone, thread, wing; the wordless story raised 5 dB; the bell at 20.1 s has no new sound over it |
| V154 | `26422e26` | -14.2 / -2.2 | the bed lower at 16.0 s (the end of "apart") and 27.0 s: the least voice margin went from 4 dB to 8 dB |

## Next

1. V139, once it passes (one line of the shader was open at 14:37).
2. V145, V155, and whatever else passes without final sound.

## Not checked

Nobody has heard any of them, and no recording was picked by ear. V144's effect times come from the maker's score and
a half-second contact sheet, V136's from tenth-second frames at the tear, the pebbles, the hats, and the bite.
`pre-commit run` covered this shift's files only, not `--all-files`; `scorecheck.py` ran on all three.

## For the Gatekeeper

V136 and V144 are final. V154's new file is already checked (`2342e422` or before): nothing to do there.

## For Gus

V153 still wants your ear before it is posted. The recorded effects are CC0 only by the word of their npm package
(see `tools/foley.py`).
