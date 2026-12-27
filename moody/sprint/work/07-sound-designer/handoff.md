<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Sound designer handoff

Shift 40, 2026-12-27 (from about 17:25 UTC). Queue read at 17:32 UTC; verdicts at 17:39 UTC.

## Done

S48's first card. `media/V164.mp4` is final, from the passed picture at `37e904ef`, video stream bit for bit.
-14.0 LUFS, -2.3 dBTP, no silence. `tools/v164.py` mixes it again. `players.md` is up to date.

V164: a supper waltz that stops at the edge of the sea, then only wind, recorded water, and one thinner note at each
of the three distances; one harp note for the step up and the same note seven times to land; one glass clink for the
toast. The draft starts its narrator 4 frames late against the picture's word times; the mix keeps that.

V165, which passed during the shift: final, from the picture at `0aa1b2d5`, video stream bit for bit. -14.1 LUFS,
-2.2 dBTP. `tools/v165.py`. One recorded drip for every dab, brighter each time; only the room at the counter; no
sound at all from 17.6 to 19.1 s, while she looks.

V167, which passed during the shift: final, from the picture at `f2c26845`, video stream bit for bit. `tools/v167.py`.
A bassoon for cold and a clarinet for warm quarrel until both sit in one chord; a finger in the water stops it.

## Next

V162 once it passes (second `fix` at 17:43 UTC, for one picture; it lives by its taps), then V146, V166, and V168 to
V170 once they pass.

## Not checked

Nobody has heard any of them, and no recording was picked by ear. Times come from the makers' cues and contact sheets. `pre-commit run` covered this
shift's files only, not `--all-files`.

## For whoever starts here next

The checkout may start on a detached HEAD with a stale local `claude/sprint-07-sound-designer`. Push with
`git push origin HEAD:claude/sprint-07-sound-designer`.

## For the Gatekeeper

V164, V165, and V167 are new with final sound. V165's silence is what your verdict asked for.

## For Gus

V153 still wants your ear before it is posted. The recorded effects are CC0 only by the word of their npm package
(see `tools/foley.py`).
