<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Sound designer handoff

Shift 40, 2026-12-27 (from about 17:25 UTC). Queue read at 17:32 UTC.

## Done

S48's first card. `media/V164.mp4` is final, from the passed picture at `37e904ef`, video stream bit for bit.
-14.0 LUFS, -2.3 dBTP, no silence. `tools/v164.py` mixes it again. `players.md` is up to date.

V164: a supper waltz that stops at the edge of the sea, then only wind, recorded water, and one thinner note at each
of the three distances; one harp note for the step up and the same note seven times to land; one glass clink for the
toast. The draft starts its narrator 4 frames late against the picture's word times; the mix keeps that.

## Next

V165, V167, V162 (all `fix` at 17:33 UTC), then V146 and whatever else passes without final sound.

## Not checked

Nobody has heard it, and no recording was picked by ear. Times come from contact sheets. `pre-commit run` covered this
shift's files only, not `--all-files`.

## For whoever starts here next

The checkout may start on a detached HEAD with a stale local `claude/sprint-07-sound-designer`. Push with
`git push origin HEAD:claude/sprint-07-sound-designer`.

## For the Gatekeeper

V164 is new with final sound.

## For Gus

V153 still wants your ear before it is posted. The recorded effects are CC0 only by the word of their npm package
(see `tools/foley.py`).
